"""Expose the loopback-only llama-server to the HAOS host.

Two launch flags keep the model private: ``--host 127.0.0.1`` (no LAN socket)
and ``--cors-origins localhost`` (rejects any request whose Host is not local).
The add-on container lives on another machine, so it trips both. This relay
listens on the LAN, forwards to the loopback port, and normalises each request
head so the model sees a local Host. Only allow-listed peers get a connection.

One request per connection: the forwarded head always asks for
``Connection: close``, which keeps the rewrite stateless and leaves streaming
(SSE) replies untouched.
"""

from __future__ import annotations

import argparse
import asyncio
import errno
import socket
import sys
from pathlib import Path

UPSTREAM = ("127.0.0.1", 8080)
DEFAULT_PORT = 8091
ALLOW_FILE = "relay.allow"
BUFFER = 65536
HEAD_LIMIT = 32768
IDLE_SECONDS = 300


def _port_in_use(port: int) -> bool:
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        probe.bind(("0.0.0.0", port))
        return False
    except OSError as exc:
        return exc.errno in (errno.EADDRINUSE, errno.EACCES)
    finally:
        probe.close()


def _allowed(peer: str, allow: tuple[str, ...]) -> bool:
    return peer.startswith("127.") or peer in allow


def _load_allow(here: Path, cli_value: str) -> tuple[str, ...]:
    """Peers allowed in, from --allow or a relay.allow file beside the script.

    The file keeps machine addresses out of version control: the shipped copy
    carries no LAN address, the machine that runs it keeps one line in
    relay.allow.
    """
    raw = [part.strip() for part in (cli_value or "").replace(";", ",").split(",")]
    raw = [part for part in raw if part]
    if not raw:
        candidate = here / ALLOW_FILE
        if candidate.exists():
            text = candidate.read_text(encoding="utf-8", errors="replace")
            raw = [line.strip() for line in text.replace(",", "\n").splitlines()]
            raw = [line for line in raw if line and not line.startswith("#")]
    return tuple(raw)


def _rewrite_head(head: bytes) -> bytes:
    """Drop client Host/Connection headers and pin the upstream ones."""
    lines = head.split(b"\r\n")
    kept = [lines[0]]
    for line in lines[1:]:
        if not line:
            continue
        name = line.split(b":", 1)[0].strip().lower()
        if name in (b"host", b"connection", b"proxy-connection", b"keep-alive"):
            continue
        kept.append(line)
    kept.append(b"Host: 127.0.0.1:%d" % UPSTREAM[1])
    kept.append(b"Connection: close")
    return b"\r\n".join(kept) + b"\r\n\r\n"


async def _read_head(reader: asyncio.StreamReader) -> tuple[bytes, bytes]:
    """Read the request head; return (head, body bytes read along with it)."""
    data = bytearray()
    while b"\r\n\r\n" not in data:
        chunk = await asyncio.wait_for(reader.read(BUFFER), timeout=15)
        if not chunk:
            return b"", b""
        data.extend(chunk)
        if len(data) > HEAD_LIMIT:
            return b"", b""
    end = data.index(b"\r\n\r\n") + 4
    return bytes(data[:end]), bytes(data[end:])


async def _pipe(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        while True:
            chunk = await asyncio.wait_for(reader.read(BUFFER), timeout=IDLE_SECONDS)
            if not chunk:
                break
            writer.write(chunk)
            await writer.drain()
    except (ConnectionResetError, BrokenPipeError, asyncio.IncompleteReadError,
            asyncio.TimeoutError):
        pass
    finally:
        if not writer.is_closing():
            writer.close()


async def _handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter,
                  allow: tuple[str, ...]) -> None:
    peer = writer.get_extra_info("peername") or ("", 0)
    if not _allowed(str(peer[0]), allow):
        writer.close()
        return
    try:
        head, leftover = await _read_head(reader)
    except (ConnectionResetError, asyncio.TimeoutError):
        writer.close()
        return
    if not head:
        writer.close()
        return
    try:
        up_reader, up_writer = await asyncio.wait_for(
            asyncio.open_connection(*UPSTREAM), timeout=5)
    except (OSError, asyncio.TimeoutError):
        writer.close()
        return
    try:
        up_writer.write(_rewrite_head(head))
        if leftover:
            # A POST body often arrives in the same burst as its head.
            up_writer.write(leftover)
        await up_writer.drain()
    except (ConnectionResetError, BrokenPipeError):
        writer.close()
        up_writer.close()
        return
    await asyncio.gather(_pipe(reader, up_writer), _pipe(up_reader, writer))


async def serve(port: int, allow: tuple[str, ...]) -> None:
    server = await asyncio.start_server(
        lambda r, w: _handle(r, w, allow), "0.0.0.0", port, backlog=64)
    print("relay listening on 0.0.0.0:%d -> %s:%d; allowed=%s"
          % (port, UPSTREAM[0], UPSTREAM[1], ",".join(allow)), flush=True)
    async with server:
        await server.serve_forever()


def main() -> int:
    parser = argparse.ArgumentParser(description="LAN relay for llama-server")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--allow", default="",
                        help="comma separated peer IPs; falls back to relay.allow")
    args = parser.parse_args()
    allow = _load_allow(Path(__file__).resolve().parent, args.allow)
    if not allow:
        print("no peer allow-list: only 127.* may connect "
              "(pass --allow or create %s)" % ALLOW_FILE, file=sys.stderr)
    if _port_in_use(args.port):
        print("port %d is already served; nothing to do" % args.port)
        return 0
    try:
        asyncio.run(serve(args.port, allow))
    except KeyboardInterrupt:
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
