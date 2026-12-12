from pathlib import Path
import sys

path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/app/web/index.html")
html = path.read_text(encoding="utf-8")


def replace_exact(label: str, old: str, new: str) -> None:
    global html
    count = html.count(old)
    if count != 1:
        raise SystemExit(
            f"{label}: expected exactly one patch target, found {count}. "
            "The pinned upstream UI may have changed."
        )
    html = html.replace(old, new, 1)


replace_exact(
    "state",
    "let deviceAliases = {};",
    "let deviceAliases = {};\nlet haDevices = [];",
)

replace_exact(
    "ingress-safe fetch",
    "let cfg = {};",
    """let cfg = {};
/* Ingress-safe fetch: relative API base + CSRF header for state-changing calls. */
(function(){
  const nativeFetch=window.fetch.bind(window);
  window.fetch=function(input,init){
    if(typeof input==='string'&&input.charAt(0)==='/')input='.'+input;
    if(init&&init.method&&String(init.method).toUpperCase()!=='GET'){
      const h=init.headers;
      if(h&&typeof h.set==='function'){h.set('X-Requested-With','xiaoai-bridge');}
      else{init.headers=Object.assign({},h||{},{'X-Requested-With':'xiaoai-bridge'});}
    }
    return nativeFetch(input,init).then(function(r){
      if(r.status===401&&(!r.headers||r.headers.get('X-Bridge-Auth')!=='xiaomi')&&!window.__bridgeAuthReloaded){
        window.__bridgeAuthReloaded=true;
        document.documentElement.innerHTML='<body style="font-family:system-ui;padding:40px;color:#111">会话已失效，正在返回登录页…</body>';
        setTimeout(function(){location.reload()},600);
      }
      return r;
    });
  };
})();""",
)

replace_exact(
    "clear login credentials button",
    '<button class="btn btn-primary" onclick="saveXiaomi()">&darr;保存</button>',
    '<button class="btn" onclick="clearXiaomiLogin()">&#128465; 清除登录凭据</button>\n      '
    '<button class="btn btn-primary" onclick="saveXiaomi()">&darr;保存</button>',
)

replace_exact(
    "clear login credentials function",
    "// ═══════════ Save ═══════════",
    r"""// ═══════════ Save ═══════════
async function clearXiaomiLogin(){
  if(!confirm('确定要清除已保存的小米登录凭据吗？\n将删除 auth.json、.mi.token 与配置中的 Cookie，之后需要重新扫码登录。'))return;
  const a=document.getElementById('xiaomi-alert');
  try{
    const r=await fetch('/api/xiaomi/clear-login',{method:'POST'});
    const d=await r.json();
    showAlert(a,d.ok?'ok':'err',(d.ok?'✓ ':'✗ ')+(d.msg||''));
    if(d.ok){
      /* 清除登录后，旧账号在途的刷新请求必须作废，否则迟到的列表会写回一个已清空的账号。 */
      miScopeInvalidate();
      globalThis.miScopeDevices=[];renderMiScope([]);
      miScopeNotice('已清除登录凭据，请重新登录后刷新音箱列表。','muted');
      const devCard=document.getElementById('mi-device-list');if(devCard)devCard.style.display='none';
      const devList=document.getElementById('mi-devices');if(devList)devList.innerHTML='';
      try{
        const fresh=await (await fetch('/api/config')).json();
        cfg.xiaomi=(fresh&&fresh.xiaomi)||{};
        // 清除凭据会改写 xiaomi 分区，服务端版本随之变化；必须同步到 saveCfg 真正读取的
        // sectionRevisions，否则下一次保存会被 CAS 判成「另一窗口修改」并 409。
        const revision=fresh&&fresh._section_revisions&&fresh._section_revisions.xiaomi;
        if(revision)sectionRevisions.xiaomi=revision;
        safeSet('mi-username',(cfg.xiaomi||{}).username||'');
        safeSet('mi-password',(cfg.xiaomi||{}).password||'');
        safeSet('mi-cookie-text',(cfg.xiaomi||{}).cookie_text||'');
      }catch(e){}
    }
  }catch(e){showAlert(a,'err','✗ '+e.message);}
}""",
)

replace_exact(
    "initial entity load",
    "await loadConfig();\n  renderRules();",
    "await loadConfig();\n  renderRules();\n  bindRulesDirty();\n  loadRuleDevices().then(syncRuleEntityOptions);",
)

replace_exact(
    "rules page refresh",
    "if(name==='logs')fetchLogs();if(name==='devices')loadDevices();if(name==='schedules')loadSchedules();",
    "if(name==='logs')fetchLogs();if(name==='devices')loadDevices();if(name==='schedules')loadSchedules();else stopScheduleClock();if(name==='rules')loadRuleDevices().then(syncRuleEntityOptions);if(name==='xiaomi')refreshMiSpeakers();",
)

replace_exact(
    "compact rule list styling",
    "/* ── Rule List ── */",
    """/* ── Rule List ── */
.rule-item.collapsed .rule-grid{display:none}
.rule-item.collapsed .rule-head{margin-bottom:0}
.rule-head{gap:10px}
.rule-summary{flex:1;min-width:0;line-height:1.5}
.rule-summary-pattern{font-size:13px;font-weight:600;color:var(--txt-primary);overflow-wrap:anywhere}
.rule-summary-meta{font-size:11px;color:var(--txt-muted);margin-top:3px}
.rule-summary-targets{font-size:11px;color:var(--txt-secondary);margin-top:4px;overflow-wrap:anywhere}
.rule-expand{background:var(--surface-bg);border:1px solid var(--border-default);border-radius:var(--r-sm);color:var(--txt-secondary);cursor:pointer;padding:4px 9px;white-space:nowrap}
.rule-expand:hover{border-color:var(--border-accent);color:var(--txt-primary)}
""",
)

replace_exact(
    "rule search control",
    '<div class="rule-list" id="rule-list"></div>',
    '<div class="test-row"><input type="search" id="rule-filter" placeholder="搜索语句或设备" oninput="filterRules()"><span id="rule-count" style="white-space:nowrap;color:var(--txt-muted);font-size:12px"></span></div>\n      <div class="rule-list" id="rule-list"></div>',
)

replace_exact(
    "unsaved edit indicator",
    '<button class="btn btn-primary" onclick="saveRules()">&darr;保存</button>',
    '<button class="btn btn-primary" onclick="saveRules()">&darr;保存全部</button>'
    '<span id="rules-dirty" style="display:none;color:var(--orange);font-size:12px;align-self:center">&#9679; 有未保存修改</span>',
)

replace_exact(
    'rule picker styles',
    r'''</style>''',
    r""".entity-picker{border:1px solid var(--border-default);border-radius:var(--r-sm);background:var(--surface-bg);padding:8px;display:flex;flex-direction:column;gap:6px}
.entity-toolbar{display:flex;gap:6px;align-items:center;flex-wrap:wrap}
.entity-toolbar input[type=search]{flex:1 1 140px;min-width:120px}
.entity-count{font-size:11px;color:var(--txt-muted);white-space:nowrap}
.entity-options{max-height:168px;overflow:auto;display:flex;flex-direction:column;gap:2px;padding-right:2px}
.entity-option{display:flex;align-items:center;gap:6px;padding:3px 4px;border-radius:var(--r-sm);cursor:pointer;font-size:12px;line-height:1.5}
.entity-option:hover{background:var(--hover-bg)}
.entity-option input[type=checkbox]{margin:0;flex:none}
.entity-option .entity-name{color:var(--txt-primary);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.entity-option .entity-id{color:var(--txt-muted);font-size:10px;margin-left:auto;white-space:nowrap}
.entity-option.stale .entity-name{color:var(--txt-muted)}
.entity-empty{font-size:11px;color:var(--txt-muted);padding:2px 4px}
.rule-actions{display:flex;gap:6px;align-items:center;white-space:nowrap}
.rule-actions .rule-expand,.rule-actions .rule-save,.rule-actions .rule-del{background:var(--surface-bg);border:1px solid var(--border-default);border-radius:var(--r-sm);color:var(--txt-secondary);cursor:pointer;padding:4px 9px;white-space:nowrap;font-size:12px}
.rule-actions .rule-save{border-color:var(--border-accent);color:var(--accent)}
.rule-actions .rule-save:hover{background:var(--accent);border-color:var(--accent);color:#fff}
.rule-actions .rule-expand:hover{border-color:var(--border-accent);color:var(--txt-primary)}
.rule-chip{font-size:10px;color:var(--orange);border:1px solid var(--orange);border-radius:999px;padding:1px 7px;white-space:nowrap}
.btn-mini{font-size:11px;padding:3px 8px}
</style>""",
)

replace_exact(
    'rule helpers',
    r'''// ═══════════ DOMAIN INFO ═══════════''',
    r"""// ═══════════ Rule entities (checkbox picker) ═══════════
async function loadRuleDevices(){
  try{
    const r=await fetch('/api/devices');
    const d=await r.json();
    haDevices=d.ok&&Array.isArray(d.devices)?d.devices:[];
  }catch(e){
    haDevices=[];
  }
}
function ruleEntityIds(rule){
  const value=((rule||{}).action||{}).entity_id;
  return Array.isArray(value)?value.filter(Boolean):(value?[value]:[]);
}
function ruleTargetNames(rule){
  return ruleEntityIds(rule).map(id=>{
    const device=haDevices.find(item=>item.entity_id===id);
    return deviceAliases[id]||(device&&device.name)||id;
  });
}
function ruleName(rule){
  const value=(rule||{}).name;
  return typeof value==='string'?value.trim():'';
}
function ruleTitle(rule,index){
  const named=ruleName(rule);
  if(named)return named;
  const pattern=String((rule||{}).pattern||'').trim();
  if(pattern)return pattern;
  return '新规则 #'+(index+1);
}
function ruleSearchText(rule){
  return [ruleName(rule),rule.pattern||'',...ruleEntityIds(rule),...ruleTargetNames(rule)].join(' ').toLowerCase();
}
function ruleSummaryHtml(rule){
  const action=(rule||{}).action||{};
  const info=DINFO[action.domain]||{};
  const operation=(info.s||{})[action.service]||action.service||'未设置操作';
  const targets=ruleTargetNames(rule);
  const pattern=String(rule.pattern||'').trim();
  const shownPattern=pattern||'未填写触发语句';
  return '<div class="rule-summary-pattern">'+escHtml(shownPattern)+'</div>'+
    '<div class="rule-summary-meta">'+escHtml(info.name||action.domain||'设备')+' · '+escHtml(operation)+' · '+targets.length+' 个设备</div>'+
    '<div class="rule-summary-targets">'+escHtml(targets.join('、')||'尚未选择设备')+'</div>';
}
function entityOptionItems(domain,current){
  const selected=new Set((current||[]).filter(Boolean));
  const list=(haDevices||[]).filter(d=>d.domain===domain)
    .slice()
    .sort((a,b)=>String(deviceAliases[a.entity_id]||a.name||a.entity_id).localeCompare(String(deviceAliases[b.entity_id]||b.name||b.entity_id),'zh-CN'));
  const rows=list.map(d=>({
    id:d.entity_id,
    label:deviceAliases[d.entity_id]||d.name||d.entity_id,
    stale:false,
  }));
  for(const id of selected){
    if(!rows.some(row=>row.id===id))rows.push({id,label:id,stale:true});
  }
  return rows;
}
function entityRowHtml(row,checked){
  const search=(String(row.label||'')+' '+row.id).toLowerCase();
  return '<label class="entity-option'+(row.stale?' stale':'')+'" data-search="'+escHtml(search)+'">'+
    '<input type="checkbox" class="r-e" value="'+escHtml(row.id)+'"'+(checked?' checked':'')+'>'+
    '<span class="entity-name">'+escHtml(row.label)+(row.stale?'（当前，未在设备列表）':'')+'</span>'+
    '<code class="entity-id">'+escHtml(row.id)+'</code></label>';
}
function entityPickerHtml(domain,current){
  const selected=new Set((current||[]).filter(Boolean));
  const rows=entityOptionItems(domain,current);
  let h='<div class="entity-picker" data-domain="'+escHtml(domain)+'">'+
    '<div class="entity-toolbar">'+
      '<input type="search" class="entity-search" placeholder="搜索名称或 entity_id" oninput="filterEntityOptions(this)">'+
      '<button type="button" class="btn btn-mini" onclick="selectAllEntities(this)">全选</button>'+
      '<button type="button" class="btn btn-mini" onclick="clearEntities(this)">清空</button>'+
      '<span class="entity-count">已选择 '+selected.size+' 个设备</span>'+
    '</div>'+
    '<div class="entity-options">'+rows.map(row=>entityRowHtml(row,selected.has(row.id))).join('')+'</div>'+
    '<div class="entity-empty"'+(rows.length?' style="display:none"':'')+'>未读取到可用设备（HA 离线时可先保存已选实体）</div>'+
  '</div>';
  return h;
}
function entityPickerOf(scope){
  return scope?(scope.closest?scope.closest('.entity-picker'):null)||(scope.querySelector?scope.querySelector('.entity-picker'):null)||scope:null;
}
function entityIdsOf(scope){
  const picker=entityPickerOf(scope);
  if(!picker)return [];
  return Array.from(picker.querySelectorAll('.r-e')).filter(box=>box.checked).map(box=>box.value).filter(Boolean);
}
function setEntitySelection(scope,ids){
  const picker=entityPickerOf(scope);
  if(!picker)return;
  const chosen=new Set((ids||[]).filter(Boolean));
  picker.querySelectorAll('.r-e').forEach(box=>{box.checked=chosen.has(box.value)});
  updateEntityCount(picker);
}
function updateEntityCount(picker){
  if(!picker)return 0;
  const count=picker.querySelector('.entity-count');
  const total=Array.from(picker.querySelectorAll('.r-e')).filter(box=>box.checked).length;
  if(count)count.textContent='已选择 '+total+' 个设备';
  return total;
}
function filterEntityOptions(input){
  const picker=input?input.closest('.entity-picker'):null;
  if(!picker)return 0;
  const query=String(input.value||'').trim().toLowerCase();
  let shown=0;
  picker.querySelectorAll('.entity-option').forEach(row=>{
    const hit=!query||String(row.dataset.search||'').includes(query);
    row.style.display=hit?'':'none';
    if(hit)shown++;
  });
  return shown;
}
function visibleEntityOptions(picker){
  return picker?Array.from(picker.querySelectorAll('.entity-option')).filter(row=>row.style.display!=='none'):[];
}
function selectAllEntities(btn){
  const picker=entityPickerOf(btn);
  if(!picker)return 0;
  const rows=visibleEntityOptions(picker);
  rows.forEach(row=>{const box=row.querySelector('.r-e');if(box)box.checked=true});
  return updateEntityCount(picker);
}
function clearEntities(btn){
  const picker=entityPickerOf(btn);
  if(!picker)return 0;
  visibleEntityOptions(picker).forEach(row=>{const box=row.querySelector('.r-e');if(box)box.checked=false});
  return updateEntityCount(picker);
}
function parseRuleExtra(raw){
  // "其他(JSON)" is merged into the action. A typo used to be swallowed silently
  // and a JSON key could even override the visible form fields; both are refused
  // here so a rule can never be saved with a different action than the UI shows.
  const reserved=['domain','service','entity_id','reply'];
  const value=String(raw||'').trim();
  if(!value)return {ok:true,value:{}};
  let parsed;
  try{parsed=JSON.parse(value)}catch(e){return {ok:false,error:'不是合法 JSON：'+e.message}}
  if(!parsed||typeof parsed!=='object'||Array.isArray(parsed))return {ok:false,error:'必须是 JSON 对象'};
  const conflicts=Object.keys(parsed).filter(key=>reserved.indexOf(key)>=0);
  if(conflicts.length)return {ok:false,error:'不能覆盖界面字段：'+conflicts.join(', ')};
  return {ok:true,value:parsed};
}
function ruleExtraIssue(row){
  return (row&&row.dataset&&row.dataset.extraError)?row.dataset.extraError:'';
}
function firstRuleExtraIssue(){
  const rows=document.querySelectorAll('#rule-list .rule-item');
  for(const row of rows){const issue=ruleExtraIssue(row);if(issue)return {row:row,issue:issue}}
  return null;
}
function ruleSignature(draft){try{return JSON.stringify(draft||{})}catch(e){return String(Date.now())}}
function ruleDraftFromRow(row){
  const ids=entityIdsOf(row);
  const action={
    domain:(row.querySelector('.r-d')||{}).value||'light',
    service:(row.querySelector('.r-s')||{}).value||'turn_on',
    entity_id:ids.length===1?ids[0]:(ids.length?ids:''),
    reply:((row.querySelector('.r-r')||{}).value||'').trim()||'好的',
  };
  row.querySelectorAll('.r-xk').forEach(inp=>{const v=(inp.value||'').trim();if(v)action[inp.dataset.key]=v});
  const extra=((row.querySelector('.r-j')||{}).value||'').trim();
  const parsedExtra=parseRuleExtra(extra);
  if(parsedExtra.ok){Object.assign(action,parsedExtra.value);delete row.dataset.extraError}
  else{row.dataset.extraError=parsedExtra.error}
  const rule={pattern:((row.querySelector('.r-p')||{}).value||'').trim(),action};
  const name=((row.querySelector('.r-n')||{}).value||'').trim();
  if(name)rule.name=name;
  return rule;
}
function collectRuleDrafts(){const rows=document.querySelectorAll('#rule-list .rule-item');rows.forEach((row,index)=>{const state=ruleState[index];if(state)state.draft=ruleDraftFromRow(row)});return ruleState.map(state=>cloneRule(state.draft))}
function collectRulesFromUI(){
  const items=document.querySelectorAll('#rule-list .rule-item');
  cfg.intent_rules=Array.from(items).map(row=>ruleDraftFromRow(row));
  return cfg.intent_rules;
}
function filterRules(){
  const query=((document.getElementById('rule-filter')||{}).value||'').trim().toLowerCase();
  const rows=document.querySelectorAll('#rule-list .rule-item');
  let shown=0;
  rows.forEach(row=>{
    const visible=!query||String(row.dataset.search||'').includes(query);
    row.style.display=visible?'':'none';
    if(visible)shown++;
  });
  const count=document.getElementById('rule-count');
  if(count)count.textContent=shown+'/'+rows.length+' 条';
}
function toggleRule(button){
  const row=button.closest('.rule-item');
  if(!row)return;
  const collapsed=row.classList.toggle('collapsed');
  button.textContent=collapsed?'编辑':'收起';
  const index=Number(row.dataset.idx);
  if(!Number.isNaN(index)&&ruleState[index])ruleState[index].open=!collapsed;
}
function setRulesDirty(on){
  const flag=document.getElementById('rules-dirty');
  if(flag)flag.style.display=on?'':'none';
}
function anyRuleDirty(){
  return ruleState.some(state=>state.dirty)||ruleDeleted.length>0||ruleBulkPending;
}
function markRulesDirty(){setRulesDirty(anyRuleDirty())}
function bindRulesDirty(){
  const list=document.getElementById('rule-list');
  if(!list||list.dataset.dirtyBound)return;
  list.dataset.dirtyBound='1';
  list.addEventListener('input',onRuleEdited);
  list.addEventListener('change',onRuleEdited);
}
function onRuleEdited(event){
  const target=event&&event.target;
  const row=target&&target.closest?target.closest('.rule-item'):null;
  if(!row)return;
  const index=Number(row.dataset.idx);
  if(Number.isNaN(index)||!ruleState[index])return;
  ruleState[index].dirty=true;
  ruleState[index].draft=ruleDraftFromRow(row);
  renderRuleHead(row,ruleState[index],index);
  setRulesDirty(anyRuleDirty());
}
function renderRuleHead(row,state,index){
  if(!row||!state)return;
  const title=row.querySelector('.rule-title');
  if(title)title.textContent=ruleTitle(state.draft,index);
  const summary=row.querySelector('.rule-summary');
  if(summary)summary.innerHTML=ruleSummaryHtml(state.draft);
  const chip=row.querySelector('.rule-chip');
  if(chip)chip.style.display=state.dirty?'':'none';
  row.dataset.search=ruleSearchText(state.draft);
}
function entityOptionsSig(domain){
  const rows=entityOptionItems(domain,[]);
  return String(domain)+'|'+rows.map(row=>row.id+'='+row.label).join('|');
}
function entityPickerMarkup(domain,current,sig){
  return entityPickerHtml(domain,current).replace('<div class="entity-picker"',
    '<div class="entity-picker" data-sig="'+escHtml(sig)+'"');
}
function syncRuleEntityOptions(){
  const rows=document.querySelectorAll('#rule-list .rule-item');
  rows.forEach(row=>{
    const picker=row.querySelector('.entity-picker');
    if(!picker)return;
    const domain=(row.querySelector('.r-d')||{}).value||'light';
    const sig=entityOptionsSig(domain);
    if(picker.dataset.sig===sig)return;
    const current=entityIdsOf(row);
    picker.outerHTML=entityPickerMarkup(domain,current,sig);
  });
  return rows.length;
}
let ruleState=[];
let ruleBaseline=[];
let ruleDeleted=[];
let ruleBulkPending=false;
let ruleSeq=0;
let ruleStateReady=false;
function nextRuleUid(){ruleSeq+=1;return 'rule-'+ruleSeq}
function cloneRule(rule){
  try{return JSON.parse(JSON.stringify(rule||{}))}catch(e){return {pattern:'',action:{domain:'light',service:'turn_on',entity_id:'',reply:'好的'}}}
}
function ruleStateInit(rules){
  ruleBaseline=[];
  ruleState=(rules||[]).map(rule=>{
    const uid=nextRuleUid();
    ruleBaseline.push({uid,rule:cloneRule(rule)});
    return {uid,base:true,draft:cloneRule(rule),dirty:false,open:false};
  });
  ruleDeleted=[];
  ruleBulkPending=false;
  ruleStateReady=true;
}
function ruleIndexByUid(uid){
  return ruleState.findIndex(state=>state.uid===uid);
}
function persistRules(mergedRules){
  cfg.intent_rules=mergedRules;
  return saveCfg('rules');
}

async function saveOneRule(i){
  if(!ruleStateReady)ruleStateInit(cfg.intent_rules||[]);
  const alerts=document.getElementById('rules-alert');
  if(ruleBulkPending){showAlert(alerts,'err','✗ 已导入新的规则列表，请先点「保存全部」');return false}
  if(ruleDeleted.length>0){showAlert(alerts,'err','✗ 有规则等待删除，请先点「保存全部」');return false}
  const rows=document.querySelectorAll('#rule-list .rule-item');
  const row=rows[i];const state=ruleState[i];
  if(!row||!state)return false;
  const extraIssue=ruleExtraIssue(row);
  if(extraIssue){showAlert(alerts,'err','✗ 其他(JSON) 有误：'+escHtml(extraIssue));return false}
  state.draft=ruleDraftFromRow(row);
  const snapshot=cloneRule(state.draft);
  const signature=ruleSignature(snapshot);
  const merged=ruleBaseline.map(entry=>cloneRule(entry.rule));
  const pos=ruleBaseline.findIndex(entry=>entry.uid===state.uid);
  if(pos>=0)merged[pos]=cloneRule(snapshot);else merged.push(cloneRule(snapshot));
  const ok=await persistRules(merged);
  if(!ok){state.dirty=true;setRulesDirty(true);return false}
  if(pos>=0)ruleBaseline[pos].rule=cloneRule(snapshot);
  else ruleBaseline.push({uid:state.uid,rule:cloneRule(snapshot)});
  state.base=true;state.open=true;
  const live=row.isConnected?ruleDraftFromRow(row):state.draft;
  state.draft=live;
  state.dirty=ruleSignature(live)!==signature;
  cfg.intent_rules=merged;
  if(row.isConnected)renderRuleHead(row,state,i);
  setRulesDirty(anyRuleDirty());
  if(state.dirty)showAlert(alerts,'ok','✓ 已保存，但保存期间产生的新修改尚未保存');
  else showAlert(alerts,'ok','✓ 已保存：'+escHtml(ruleName(state.draft)||state.draft.pattern||('规则 #'+(i+1))));
  return true;
}


// ═══════════ DOMAIN INFO ═══════════""",
)

replace_exact(
    'rules render from drafts',
    r'''function renderRules(){const rules=cfg.intent_rules||[];const list=document.getElementById('rule-list');list.innerHTML='';rules.forEach((r,i)=>{list.appendChild(buildRule(r,i))})}''',
    r"""function renderRules(){const rules=cfg.intent_rules||[];if(!ruleStateReady)ruleStateInit(rules);const list=document.getElementById('rule-list');if(!list)return;list.innerHTML='';ruleState.forEach((state,index)=>{list.appendChild(buildRule(state.draft,index,state))});if(!ruleState.length)list.innerHTML='<div class="empty-state">暂无规则，点「+新增」添加</div>';filterRules()}""",
)

replace_exact(
    'rule row with checkbox picker and per-rule save',
    r'''function buildRule(rule,i){const a=rule.action||{};const d=a.domain||'light';const info=DINFO[d]||DINFO.light;const skip=new Set(['domain','service','entity_id','reply','temperature','brightness_pct','delay_minutes','hvac_mode']);const div=document.createElement('div');div.className='rule-item';div.dataset.idx=i;let h='<div class="rule-head"><span class="rule-num">#'+(i+1)+'</span><button class="rule-del" onclick="deleteRule('+i+')">✕</button></div><div class="rule-grid"><div class="field full"><label>你说的话</label><input type="text" class="r-p" value="'+escHtml(rule.pattern||'')+'" placeholder="打开客厅灯"></div><div class="field" style="grid-column:1/-1"><label>设备类型</label><div class="domain-select">';Object.entries(DINFO).forEach(([k,v])=>{h+='<button class="domain-btn '+(k===d?'active':'')+'" onclick="switchD(this,\''+k+'\')"><span class="domain-icon">'+v.icon+'</span>'+v.name+'</button>'});h+='</div><input type="hidden" class="r-d" value="'+escHtml(d)+'"></div><div class="field"><label>操作</label><select class="r-s" onchange="updX(this)">';Object.entries(info.s).forEach(([k,v])=>{h+='<option value="'+k+'" '+(a.service===k?'selected':'')+'>'+v+'</option>'});h+='</select></div><div class="field"><label>实体ID</label><input type="text" class="r-e" value="'+escHtml(a.entity_id||'')+'" placeholder="climate.xxx"></div><div class="extra-fields">';info.x.forEach(x=>{h+='<div class="field"><label>'+x.l+'</label><input type="text" class="r-xk" data-key="'+x.k+'" value="'+escHtml(a[x.k]||'')+'" placeholder="'+(x.p||'')+'"></div>'});h+='</div><div class="field full"><label>回复</label><input type="text" class="r-r" value="'+escHtml(a.reply||'好的')+'" placeholder="好的"></div><div class="field full"><label>其他(JSON)</label><input type="text" class="r-j" value="'+escHtml(extraJ(a,skip))+'" placeholder=\'{"brightness_pct":"{0}"}\'></div></div>';div.innerHTML=h;return div}''',
    r"""function buildRule(rule,index,state){const a=(rule||{}).action||{};const d=a.domain||'light';const info=DINFO[d]||DINFO.light;const skip=new Set(['domain','service','entity_id','reply','temperature','brightness_pct','delay_minutes','hvac_mode']);const ids=ruleEntityIds(rule);const div=document.createElement('div');div.className='rule-item'+(state&&state.open?'':' collapsed');div.dataset.idx=index;if(state)div.dataset.uid=state.uid;div.dataset.search=ruleSearchText(rule);let h='<div class="rule-head"><span class="rule-num">#'+(index+1)+'</span><div class="rule-summary-wrap"><div class="rule-title">'+escHtml(ruleTitle(rule,index))+'</div><div class="rule-summary">'+ruleSummaryHtml(rule)+'</div></div><span class="rule-chip"'+(state&&state.dirty?'':' style="display:none"')+'>未保存</span><span class="rule-actions"><button class="rule-expand" onclick="toggleRule(this)">'+(state&&state.open?'收起':'编辑')+'</button><button class="rule-save" onclick="saveOneRule('+index+')">保存</button><button class="rule-del" onclick="deleteRule('+index+')">删除</button></span></div><div class="rule-grid"><div class="field full"><label>规则名称（可选）</label><input type="text" class="r-n" value="'+escHtml(ruleName(rule))+'" placeholder="客厅灯组开灯"></div><div class="field full"><label>触发语句（支持匹配表达式）</label><input type="text" class="r-p" value="'+escHtml((rule||{}).pattern||'')+'" placeholder="打开客厅灯"></div><div class="field" style="grid-column:1/-1"><label>设备类型</label><div class="domain-select">';Object.entries(DINFO).forEach(([k,v])=>{h+='<button class="domain-btn '+(k===d?'active':'')+'" onclick="switchD(this,\''+k+'\')"><span class="domain-icon">'+v.icon+'</span>'+v.name+'</button>'});h+='</div><input type="hidden" class="r-d" value="'+escHtml(d)+'"></div><div class="field"><label>操作</label><select class="r-s" onchange="updX(this)">';Object.entries(info.s).forEach(([k,v])=>{h+='<option value="'+k+'" '+(a.service===k?'selected':'')+'>'+v+'</option>'});h+='</select></div><div class="field full"><label>实体 ID（可多选）</label>'+entityPickerHtml(d,ids)+'</div><div class="extra-fields">';info.x.forEach(x=>{h+='<div class="field"><label>'+x.l+'</label><input type="text" class="r-xk" data-key="'+x.k+'" value="'+escHtml(a[x.k]||'')+'" placeholder="'+(x.p||'')+'"></div>'});h+='</div><div class="field full"><label>回复</label><input type="text" class="r-r" value="'+escHtml(a.reply||'好的')+'" placeholder="好的"></div><div class="field full"><label>其他(JSON)</label><input type="text" class="r-j" value="'+escHtml(extraJ(a,skip))+'"></div></div>';div.innerHTML=h;return div}""",
)

replace_exact(
    'domain switch keeps drafts',
    r'''function switchD(btn,d){btn.parentElement.querySelectorAll('.domain-btn').forEach(b=>b.classList.remove('active'));btn.classList.add('active');const item=btn.closest('.rule-item');item.querySelector('.r-d').value=d;const info=DINFO[d];const sel=item.querySelector('.r-s');sel.innerHTML=Object.entries(info.s).map(([k,v])=>'<option value="'+k+'">'+v+'</option>').join('');item.querySelector('.extra-fields').innerHTML=info.x.length?info.x.map(x=>'<div class="field"><label>'+x.l+'</label><input type="text" class="r-xk" data-key="'+x.k+'" value="" placeholder="'+(x.p||'')+'"></div>').join(''):''}''',
    r"""function switchD(btn,d){const item=btn?btn.closest('.rule-item'):null;if(!item)return;const hidden=item.querySelector('.r-d');const prev=hidden?hidden.value:'';if(prev===d)return;btn.parentElement.querySelectorAll('.domain-btn').forEach(b=>b.classList.remove('active'));btn.classList.add('active');if(hidden)hidden.value=d;const info=DINFO[d];const current=entityIdsOf(item).filter(id=>String(id).split('.')[0]===d);const picker=item.querySelector('.entity-picker');if(picker){picker.outerHTML=entityPickerHtml(d,current)}const sel=item.querySelector('.r-s');if(sel){sel.innerHTML=Object.entries(info.s).map(([k,v])=>'<option value="'+k+'">'+v+'</option>').join('');sel.value=Object.keys(info.s)[0]}const extra=item.querySelector('.extra-fields');if(extra){extra.innerHTML=info.x.length?info.x.map(x=>'<div class="field"><label>'+x.l+'</label><input type="text" class="r-xk" data-key="'+x.k+'" value="" placeholder="'+(x.p||'')+'"></div>').join(''):''}const index=Number(item.dataset.idx);if(!Number.isNaN(index)&&ruleState[index]){ruleState[index].draft=ruleDraftFromRow(item);ruleState[index].dirty=true;renderRuleHead(item,ruleState[index],index)}setRulesDirty(anyRuleDirty());return current.length}""",
)

replace_exact(
    'collect rules from checkbox picker',
    r'''function collectRulesFromUI(){const items=document.querySelectorAll('.rule-item');cfg.intent_rules=Array.from(items).map(el=>{const a={domain:el.querySelector('.r-d').value,service:el.querySelector('.r-s').value,entity_id:el.querySelector('.r-e').value.trim(),reply:el.querySelector('.r-r').value.trim()||'好的'};el.querySelectorAll('.r-xk').forEach(inp=>{const v=inp.value.trim();if(v)a[inp.dataset.key]=v});const j=el.querySelector('.r-j').value.trim();if(j){try{Object.assign(a,JSON.parse(j))}catch{}}return{pattern:el.querySelector('.r-p').value.trim(),action:a}})}''',
    r"""function collectRulesFromUI(){const items=document.querySelectorAll('#rule-list .rule-item');cfg.intent_rules=Array.from(items).map(row=>ruleDraftFromRow(row));return cfg.intent_rules}""",
)

replace_exact(
    'add rule as a draft',
    r'''function addRule(){collectRulesFromUI();cfg.intent_rules=cfg.intent_rules||[];cfg.intent_rules.push({pattern:'',action:{domain:'light',service:'turn_on',entity_id:'',reply:'好的'}});renderRules();const last=document.querySelector('.rule-list')?.lastElementChild;if(last)last.scrollIntoView({behavior:'smooth'})}''',
    r"""function addRule(){if(!ruleStateReady)ruleStateInit(cfg.intent_rules||[]);else collectRuleDrafts();ruleState.push({uid:nextRuleUid(),base:false,draft:{pattern:'',action:{domain:'light',service:'turn_on',entity_id:'',reply:'好的'}},dirty:true,open:true});renderRules();markRulesDirty();const last=document.querySelector('#rule-list .rule-item:last-child');if(last)last.scrollIntoView({behavior:'smooth'})}""",
)

replace_exact(
    'delete rule keeps other drafts',
    r'''function deleteRule(i){collectRulesFromUI();cfg.intent_rules.splice(i,1);renderRules()}''',
    r"""function deleteRule(i){collectRuleDrafts();const state=ruleState[i];if(!state)return;if(state.base)ruleDeleted.push(state.uid);ruleState.splice(i,1);renderRules();markRulesDirty()}""",
)

replace_exact(
    'save all rules from drafts',
    r'''async function saveRules(){collectRulesFromUI();await saveCfg('rules')}''',
    r"""async function saveRules(){
  if(!ruleStateReady)ruleStateInit(cfg.intent_rules||[]);
  const alerts=document.getElementById('rules-alert');
  const issue=firstRuleExtraIssue();
  if(issue){showAlert(alerts,'err','✗ 其他(JSON) 有误：'+escHtml(issue.issue));return false}
  collectRuleDrafts();
  const savedUids=[];
  const snapshot=[];
  ruleBaseline.forEach(entry=>{
    if(ruleDeleted.indexOf(entry.uid)>=0)return;
    const state=ruleState[ruleIndexByUid(entry.uid)];
    savedUids.push(entry.uid);
    snapshot.push(cloneRule(state?state.draft:entry.rule));
  });
  ruleState.forEach(state=>{
    if(!state.base){savedUids.push(state.uid);snapshot.push(cloneRule(state.draft))}
  });
  const ok=await persistRules(snapshot);
  if(!ok){setRulesDirty(true);return false}
  ruleBaseline=savedUids.map((uid,index)=>({uid:uid,rule:cloneRule(snapshot[index])}));
  ruleDeleted=[];ruleBulkPending=false;
  ruleState.forEach(state=>{
    const saved=ruleBaseline.find(entry=>entry.uid===state.uid);
    state.base=!!saved;
    state.dirty=!saved||ruleSignature(state.draft)!==ruleSignature(saved.rule);
  });
  cfg.intent_rules=snapshot;
  document.querySelectorAll('#rule-list .rule-item').forEach((row,index)=>{
    if(ruleState[index])renderRuleHead(row,ruleState[index],index);
  });
  const pending=anyRuleDirty();
  setRulesDirty(pending);
  showAlert(alerts,'ok',pending?'✓ 已保存，但保存期间产生的新修改尚未保存':'✓ 已保存全部规则');
  return true;
}
""",
)

replace_exact(
    'export rules from drafts',
    r'''function exportRules(){collectRulesFromUI();const b=new Blob([JSON.stringify(cfg.intent_rules,null,2)],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='rules-'+(new Date().toISOString().slice(0,10))+'.json';a.click();URL.revokeObjectURL(a.href);showAlert(document.getElementById('rules-alert'),'ok','✓ 已导出')}''',
    r"""function exportRules(){collectRuleDrafts();const rules=ruleState.map(state=>cloneRule(state.draft));const b=new Blob([JSON.stringify(rules,null,2)],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='rules-'+(new Date().toISOString().slice(0,10))+'.json';a.click();URL.revokeObjectURL(a.href);showAlert(document.getElementById('rules-alert'),'ok','✓ 已导出')}""",
)

replace_exact(
    'import rules as pending drafts',
    r'''function importRules(){const inp=document.createElement('input');inp.type='file';inp.accept='.json';inp.onchange=async()=>{try{const t=await inp.files[0].text();const r=JSON.parse(t);if(!Array.isArray(r))throw Error('需JSON数组');cfg.intent_rules=r;renderRules();showAlert(document.getElementById('rules-alert'),'ok','✓ 导入'+r.length+'条')}catch(e){showAlert(document.getElementById('rules-alert'),'err','✗ '+e.message)}};inp.click()}''',
    r"""function importRules(){const inp=document.createElement('input');inp.type='file';inp.accept='.json';inp.onchange=async()=>{try{const text=await inp.files[0].text();const rules=JSON.parse(text);if(!Array.isArray(rules))throw Error('需JSON数组');ruleState=rules.map(rule=>({uid:nextRuleUid(),base:false,draft:cloneRule(rule),dirty:true,open:false}));ruleBaseline=[];ruleDeleted=[];ruleBulkPending=true;ruleStateReady=true;cfg.intent_rules=rules;renderRules();markRulesDirty();showAlert(document.getElementById('rules-alert'),'ok','✓ 导入'+rules.length+'条，点「保存全部」生效')}catch(e){showAlert(document.getElementById('rules-alert'),'err','✗ '+e.message)}};inp.click()}""",
)

replace_exact(
    "save result must report failure and be awaitable",
    "showAlert(a,d.ok?'ok':'err',(d.ok?'✓ ':'✗ ')+(d.ok?'保存成功':'保存失败'))}catch(e){showAlert(a,'err','✗ '+e.message)}setTimeout(()=>a.classList.remove('show'),3000)}",
    "const ok=!!(d&&d.ok);showAlert(a,ok?'ok':'err',(ok?'✓ ':'✗ ')+(ok?'保存成功':(d.msg||'保存失败')));setTimeout(()=>a.classList.remove('show'),3000);return ok}catch(e){showAlert(a,'err','✗ '+e.message);setTimeout(()=>a.classList.remove('show'),3000);return false}}",
)

replace_exact(
    "allow QR-only Xiaomi connection test",
    "if(!gv('mi-username')&&!(cfg.xiaomi||{}).username){showAlert(a,'err','✗ 先填写账号');return}",
    "",
)

replace_exact(
    "QR success reads speakers with the saved service token",
    "showAlert(a,'ok','✓ '+d.msg);const r2=await fetch('/api/test/xiaomi',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:gv('mi-username'),password:gv('mi-password'),use_saved:true})});const d2=await r2.json();if(d2.ok&&d2.devices&&d2.devices.length>0)renderDeviceList(d2.devices)",
    "showAlert(a,d.ok?'ok':'err',(d.ok?'✓ ':'✗ ')+d.msg);if(!d.ok)return;miScopeInvalidate();await refreshXiaomiRevision();await refreshMiSpeakers()",
)

replace_exact(
    "reveal direct access token button",
    '<button class="btn btn-primary" onclick="saveAdvanced()">&darr;保存</button>',
    '<button class="btn" onclick="revealDirectToken()">&#128273; 显示直连令牌</button>\n'
    '      <button class="btn btn-primary" onclick="saveAdvanced()">&darr;保存</button>',
)

replace_exact(
    "reveal direct access token function",
    "function toggleAISettings(){",
    """function revealDirectToken(){
  const a=document.getElementById('adv-alert');
  fetch('/api/auth/token').then(r=>r.json()).then(d=>{
    if(!d.ok){showAlert(a,'err','✗ '+(d.msg||'无法获取直连令牌'));return;}
    showAlert(a,'ok','直连令牌：'+d.token);
    if(navigator.clipboard&&navigator.clipboard.writeText){
      navigator.clipboard.writeText(d.token).catch(()=>{});
    }
  }).catch(e=>showAlert(a,'err','✗ '+e.message));
}

function toggleAISettings(){""",
)

# ════════════════ Xiaomi 页面重构（1.0.12）：扫码 / 账号密码+验证码 / 高级 Cookie ════════════════
replace_exact(
    "xiaomi login: three entries (QR / password + code / advanced cookie)",
    r'''      <div class="card">
        <div class="card-head"><div class="card-title"><span>&#9673;</span>登录信息</div></div>
        <div class="form-grid">
          <div class="field"><label>账号（手机号/邮箱）</label><input type="text" id="mi-username" placeholder="your@email.com"></div>
          <div class="field"><label>密码</label><div class="input-row"><input type="password" id="mi-password" placeholder="&bull;&bull;&bull;&bull;&bull;&bull;&bull;&bull;"><button class="btn" onclick="testXiaomi()">&#9889;测试</button><button class="btn btn-primary" onclick="qrLogin()">&#128247;扫码</button></div></div>
        </div>
      </div>
      <div class="card">
        <div class="card-head"><div class="card-title"><span>&#9673;</span>Cookie登录 <span style="color:var(--green);text-transform:none;font-weight:400;font-size:10px;letter-spacing:0">免短信</span></div></div>
        <div style="font-size:12px;color:var(--txt-muted);line-height:1.8;margin-bottom:10px">
          浏览器已登录小米时直接复制 Cookie 跳过短信。<br>
          ① 打开 <a href="https://account.xiaomi.com" target="_blank" style="color:var(--accent)">account.xiaomi.com</a><br>
          ② <b style="color:var(--txt-secondary)">F12</b> &rarr; <b style="color:var(--txt-secondary)">Application</b> &rarr; <b style="color:var(--txt-secondary)">Cookies</b><br>
          ③ 复制所有 Cookie（含 userId / passToken / serviceToken）<br>
          ④ 粘贴下方 &rarr; 点「测试」
        </div>
        <div class="field"><label>Cookie 文本</label><textarea id="mi-cookie-text" rows="2" placeholder="userId=xxx; passToken=xxx; serviceToken=xxx; ..."></textarea></div>
      </div>
      <div id="mi-sts-card" class="card" style="display:none"><div class="card-head"><div class="card-title"><span>&#128241;</span>短信验证</div></div><div style="font-size:12px;color:var(--txt-muted);line-height:1.8">① 点击上方链接验证<br>② 成功后复制 Cookie 到上方输入框 &rarr; 测试</div></div>
''',
    r"""      <div class="card" id="mi-qr-card">
        <div class="card-head"><div class="card-title"><span>&#128247;</span>扫码登录（推荐）</div></div>
        <div style="font-size:12px;color:var(--txt-muted);line-height:1.8;margin-bottom:10px">
          用米家 App 扫码，不需要密码、也不涉及短信验证码，是最稳妥的登录方式。
        </div>
        <div class="input-row">
          <button class="btn btn-primary" id="mi-qr-start" onclick="qrLogin()">&#128247; 扫码登录</button>
          <button class="btn" onclick="clearXiaomiLogin()">&#128465; 清除登录凭据</button>
        </div>
        <div class="qr-box" id="qr-area" style="display:none;margin-top:12px">
          <div style="font-size:12px;color:var(--txt-muted);margin-bottom:8px" id="qr-msg">用米家App扫码</div>
          <img id="qr-img" src="" style="width:170px;height:170px;border:2px solid var(--border-default);border-radius:var(--r-lg);background:#fff" alt="QR">
          <div style="margin-top:6px;font-size:11px;color:var(--txt-dim)" id="qr-status"></div>
        </div>
      </div>
      <div class="card" id="mi-password-card">
        <div class="card-head"><div class="card-title"><span>&#9673;</span>账号密码登录</div></div>
        <div style="font-size:12px;color:var(--txt-muted);line-height:1.8;margin-bottom:10px">
          小米要求二次验证时，验证码直接在这里提交，不需要打开浏览器。
        </div>
        <div class="form-grid">
          <div class="field"><label>账号（手机号/邮箱）</label><input type="text" id="mi-username" placeholder="your@email.com" autocomplete="username"></div>
          <div class="field"><label>密码</label><input type="password" id="mi-password" placeholder="&bull;&bull;&bull;&bull;&bull;&bull;&bull;&bull;" autocomplete="current-password"></div>
        </div>
        <div class="input-row" style="margin-top:10px">
          <button class="btn btn-primary" id="mi-login-submit" onclick="startPasswordLogin()">&#128273; 登录</button>
          <span id="mi-login-status" style="font-size:11px;color:var(--txt-muted)"></span>
        </div>
        <div id="mi-otp-panel" style="display:none;margin-top:12px;padding:12px;background:var(--page-bg);border:1px solid var(--border-default);border-radius:var(--r-md)">
          <div style="font-size:12px;color:var(--txt-secondary);line-height:1.8" id="mi-otp-method"></div>
          <div class="input-row" style="margin-top:8px">
            <button class="btn" id="mi-otp-send" onclick="sendOtp()">获取验证码</button>
            <span id="mi-otp-cooldown" style="font-size:11px;color:var(--txt-muted)"></span>
          </div>
          <div class="field" style="margin-top:8px"><label>验证码</label><input id="mi-otp-code" type="text" inputmode="numeric" maxlength="8" autocomplete="one-time-code" placeholder="4-8 位数字"></div>
          <div class="input-row" style="margin-top:8px">
            <button class="btn btn-primary" id="mi-otp-verify" onclick="verifyOtp()">提交验证码</button>
            <button class="btn" id="mi-otp-restart" onclick="restartOtp()">重新开始</button>
          </div>
          <div id="mi-otp-status" style="font-size:12px;color:var(--txt-muted);margin-top:8px"></div>
        </div>
      </div>
      <details class="card" id="mi-advanced-card">
        <summary class="card-title"><span>&#9881;</span>高级选项：手动 Cookie 登录</summary>
        <div style="font-size:12px;color:var(--txt-muted);line-height:1.8;margin:10px 0">
          仅在扫码与账号密码都不可用时使用：浏览器已登录小米时，可以复制 Cookie 手动登录。<br>
          ① 打开 <a href="https://account.xiaomi.com" target="_blank" style="color:var(--accent)">account.xiaomi.com</a> 并登录<br>
          ② <b style="color:var(--txt-secondary)">F12</b> &rarr; <b style="color:var(--txt-secondary)">Application</b> &rarr; <b style="color:var(--txt-secondary)">Cookies</b><br>
          ③ 从同一登录会话复制 <b style="color:var(--txt-secondary)">userId</b> 与 <b style="color:var(--txt-secondary)">passToken</b>；若有 <b>deviceId</b>，一起填写。普通网页登录的 serviceToken 不保证能用于音箱接口。<br>
          ④ 分别填入下方（不用写 userId= 这种前缀）&rarr; 点「验证 Cookie」。小米拒绝换票时请改用扫码登录，不必反复提交同一凭据。
        </div>
        <div class="field"><label>userId</label><input id="mi-cookie-userid" placeholder="数字，例如 1234567890" autocomplete="off" oninput="syncCookieText()"></div>
        <div class="field" style="margin-top:8px"><label>passToken</label><input type="password" id="mi-cookie-passtoken" placeholder="V1: 开头的那一串" autocomplete="off" oninput="syncCookieText()"></div>
        <div class="field" style="margin-top:8px"><label>deviceId（可选，同一浏览器会话）</label><input id="mi-cookie-deviceid" autocomplete="off" oninput="syncCookieText()"></div>
        <textarea id="mi-cookie-text" style="display:none"></textarea>
        <div class="input-row" style="margin-top:8px">
          <button class="btn btn-primary" id="mi-cookie-submit" onclick="verifyCookieLogin()">&#10003; 验证 Cookie</button>
          <span id="mi-cookie-status" style="font-size:11px;color:var(--txt-muted)"></span>
        </div>
        <details id="mi-ticket-card" style="margin-top:14px;padding-top:12px;border-top:1px dashed var(--border-default)">
          <summary class="card-title" style="font-size:12px;cursor:pointer">&#128273; 浏览器代签（推荐，绕开换票）</summary>
          <div style="font-size:12px;color:var(--txt-muted);line-height:1.8;margin:8px 0">
            换票被小米拒绝（70016）时用这个：让已经登录的浏览器把票签好，插件只做签名交换，换票请求不再由加载项发出。<br>
            ① 在<b style="color:var(--txt-secondary)">已登录小米</b>的浏览器打开
            <a href="https://account.xiaomi.com/pass/serviceLogin?sid=micoapi&amp;_json=true" target="_blank" style="color:var(--accent)">serviceLogin?sid=micoapi&amp;_json=true</a><br>
            ② 把页面上那一整段（形如 <b>&amp;&amp;&amp;START&amp;&amp;&amp;{...}</b>）全选复制<br>
            ③ 粘到下面 &rarr; 点「代签登录」；只有校验通过才会保存凭据
          </div>
          <div class="field"><label>登录响应</label><textarea id="mi-ticket-text" rows="3" placeholder="&amp;&amp;&amp;START&amp;&amp;&amp;{...}"></textarea></div>
          <div class="input-row" style="margin-top:8px">
            <button class="btn btn-primary" id="mi-ticket-submit" onclick="verifyCookieTicket()">&#10003; 代签登录</button>
            <span id="mi-ticket-status" style="font-size:11px;color:var(--txt-muted)"></span>
          </div>
          <pre id="mi-ticket-detail" style="display:none;font-size:11px;color:var(--txt-muted);white-space:pre-wrap;word-break:break-all;margin-top:8px"></pre>
        </details>
        <div id="mi-sts-card" style="margin-top:14px;padding-top:12px;border-top:1px dashed var(--border-default)">
          <div style="font-size:12px;color:var(--txt-muted);line-height:1.8;margin-bottom:8px">
            兼容：粘贴浏览器跳转地址（可能因会话绑定返回 401，不推荐）
          </div>
          <div class="field"><label>验证完成后的跳转地址</label><input id="mi-sts-url" placeholder="https://api2.mina.mi.com/sts?..."></div>
          <div class="input-row" style="margin-top:8px">
            <button class="btn" id="mi-sts-submit" onclick="completeSmsVerify()">&#10003;完成验证</button>
            <span id="mi-sts-status" style="font-size:11px;color:var(--txt-muted)"></span>
          </div>
        </div>
      </details>
""",
)

replace_exact(
    "xiaomi login: drop the standalone QR card (now inside the recommended entry)",
    r'''      <div class="card" id="qr-area" style="display:none"><div class="card-head"><div class="card-title"><span>&#128247;</span>扫码登录</div></div><div class="qr-box"><div style="font-size:12px;color:var(--txt-muted);margin-bottom:8px" id="qr-msg">用米家App扫码</div><img id="qr-img" src="" style="width:170px;height:170px;border:2px solid var(--border-default);border-radius:var(--r-lg);background:#fff" alt="QR"><div style="margin-top:6px;font-size:11px;color:var(--txt-dim)" id="qr-status"></div></div></div>
''',
    "",
)

replace_exact(
    "xiaomi login: collapsed advanced card styling",
    '.qr-box{text-align:center;padding:16px;background:var(--page-bg);border-radius:var(--r-lg);border:1px dashed var(--border-default)}',
    """.qr-box{text-align:center;padding:16px;background:var(--page-bg);border-radius:var(--r-lg);border:1px dashed var(--border-default)}
/* Xiaomi login (1.0.12): advanced entry stays collapsed, OTP code is spaced out */
#mi-advanced-card>summary{list-style:none;cursor:pointer;display:flex;align-items:center;gap:8px}
#mi-advanced-card>summary::-webkit-details-marker{display:none}
#mi-otp-panel input{letter-spacing:2px;font-variant-numeric:tabular-nums}
""",
)

# ════════════════ Xiaomi 登录脚本（1.0.12） ════════════════
replace_exact(
    "xiaomi login: OTP + cookie handlers",
    "async function qrLogin(){",
    r"""// ═══════════ Xiaomi account/password + verification code (1.0.12) ═══════════
/* One shared state object: the panel only ever reflects what the backend said. */
let _otp={state:'idle',sent:false,cooldown:0,timer:null};
function otpEl(id){return document.getElementById(id);}
function otpText(id,text){const el=otpEl(id);if(el)el.textContent=text==null?'':String(text);}
function otpShow(show){const panel=otpEl('mi-otp-panel');if(panel)panel.style.display=show?'':'none';}
function otpReset(){
  if(_otp.timer){clearInterval(_otp.timer);_otp.timer=null;}
  _otp.state='idle';_otp.sent=false;_otp.cooldown=0;
  const code=otpEl('mi-otp-code');if(code)code.value='';
  otpText('mi-otp-method','');otpText('mi-otp-cooldown','');otpText('mi-otp-status','');
  const send=otpEl('mi-otp-send');if(send){send.disabled=false;send.textContent='获取验证码';}
  otpShow(false);
}
function otpSetCooldown(seconds){
  if(_otp.timer){clearInterval(_otp.timer);_otp.timer=null;}
  _otp.cooldown=Math.max(0,Math.round(Number(seconds)||0));
  const paint=function(){
    const send=otpEl('mi-otp-send');
    if(_otp.cooldown>0){
      if(send){send.disabled=true;send.textContent='获取验证码（'+_otp.cooldown+'s）';}
      otpText('mi-otp-cooldown','请 '+_otp.cooldown+' 秒后再获取');
    }else{
      if(send){send.disabled=false;send.textContent=_otp.sent?'重新获取验证码':'获取验证码';}
      otpText('mi-otp-cooldown','');
    }
  };
  paint();
  if(_otp.cooldown>0){
    _otp.timer=setInterval(function(){
      _otp.cooldown=Math.max(0,_otp.cooldown-1);
      if(_otp.cooldown<=0){clearInterval(_otp.timer);_otp.timer=null;}
      paint();
    },1000);
  }
}
async function startPasswordLogin(){
  const alertBox=otpEl('xiaomi-alert');
  const username=String((otpEl('mi-username')||{}).value||'').trim();
  const password=String((otpEl('mi-password')||{}).value||'');
  if(!username||!password){showAlert(alertBox,'err','✗ 先填写小米账号和密码');return;}
  otpReset();
  otpText('mi-login-status','⟳ 正在登录小米账号...');
  showAlert(alertBox,'warn','⟳ 正在登录小米账号...');
  const btn=otpEl('mi-login-submit');if(btn)btn.disabled=true;
  try{
    const r=await fetch('/api/test/xiaomi/otp/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:username,password:password,use_saved:false})});
    const d=await r.json();
    if(d&&d.ok&&d.need_otp){
      _otp.state='pending';_otp.sent=false;
      otpShow(true);
      const method=d.method==='Email'?'邮箱':'手机短信';
      otpText('mi-otp-method','验证方式：'+method+(d.phone_hint?'（'+d.phone_hint+'）':''));
      otpText('mi-otp-status','');
      otpText('mi-login-status','');
      otpSetCooldown(d.can_resend_in||0);
      showAlert(alertBox,'warn','📱 '+(d.msg||'需要验证码'));
      return;
    }
    if(d&&d.ok){
      otpReset();
      otpText('mi-login-status','');
      showAlert(alertBox,'ok','✓ '+(d.msg||'登录成功'));
      if(d.devices&&d.devices.length>0)renderDeviceList(d.devices);
      return;
    }
    otpText('mi-login-status','');
    showAlert(alertBox,'err','✗ '+((d&&d.msg)||'登录失败'));
  }catch(e){
    otpText('mi-login-status','');
    showAlert(alertBox,'err','✗ '+e.message);
  }finally{
    if(btn)btn.disabled=false;
  }
}
async function sendOtp(){
  const alertBox=otpEl('xiaomi-alert');
  if(_otp.state!=='pending'){showAlert(alertBox,'err','✗ 请先点击「登录」');return;}
  if(_otp.cooldown>0){otpText('mi-otp-cooldown','请 '+_otp.cooldown+' 秒后再获取');return;}
  otpText('mi-otp-status','⟳ 正在发送验证码...');
  try{
    const r=await fetch('/api/test/xiaomi/otp/send',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({})});
    const d=await r.json();
    if(d&&d.ok&&d.sent){
      _otp.sent=true;
      otpText('mi-otp-status',d.msg||'验证码已发送');
      otpSetCooldown(d.can_resend_in||60);
      return;
    }
    if(d&&d.action==='wait'){
      otpSetCooldown(d.retry_after||60);
      otpText('mi-otp-status',d.msg||'请稍后再试');
      return;
    }
    if(d&&d.action==='restart'){
      otpReset();
      showAlert(alertBox,'err','✗ '+((d&&d.msg)||'验证会话已失效，请重新点击「登录」'));
      return;
    }
    otpText('mi-otp-status','✗ '+((d&&d.msg)||'发送失败'));
  }catch(e){
    otpText('mi-otp-status','✗ '+e.message);
  }
}
async function verifyOtp(){
  const alertBox=otpEl('xiaomi-alert');
  const codeInput=otpEl('mi-otp-code');
  const code=String((codeInput&&codeInput.value)||'').replace(/\s+/g,'');
  if(!/^\d{4,8}$/.test(code)){otpText('mi-otp-status','✗ 请输入 4-8 位数字验证码');return;}
  otpText('mi-otp-status','⟳ 正在提交验证码...');
  const btn=otpEl('mi-otp-verify');if(btn)btn.disabled=true;
  try{
    const r=await fetch('/api/test/xiaomi/otp/verify',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:code})});
    const d=await r.json();
    if(d&&d.ok){
      otpReset();
      showAlert(alertBox,'ok','✓ '+(d.msg||'登录成功'));
      if(d.devices&&d.devices.length>0)renderDeviceList(d.devices);
      return;
    }
    if(d&&d.action==='retry_code'){
      const left=(typeof d.attempts_left==='number')?d.attempts_left:null;
      otpText('mi-otp-status','✗ '+((d.msg)||'验证码不正确')+(left===null?'':'（还可尝试 '+left+' 次）'));
      return;
    }
    if(d&&d.action==='restart'){
      otpReset();
      showAlert(alertBox,'err','✗ '+((d&&d.msg)||'验证会话已失效，请重新点击「登录」'));
      return;
    }
    otpText('mi-otp-status','✗ '+((d&&d.msg)||'验证失败'));
    if(d&&d.action==='unsupported'){showAlert(alertBox,'err','✗ '+(d.msg||'当前流程暂不支持'));}
  }catch(e){
    otpText('mi-otp-status','✗ '+e.message);
  }finally{
    if(btn)btn.disabled=false;
  }
}
async function restartOtp(){
  const alertBox=otpEl('xiaomi-alert');
  try{
    await fetch('/api/test/xiaomi/otp/restart',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({})});
  }catch(e){}
  otpReset();
  const password=otpEl('mi-password');if(password)password.value='';
  showAlert(alertBox,'warn','已重新开始，请重新点击「登录」获取新的验证码');
}
function cookieFieldValue(id,key){
  const el=otpEl(id);let v=String((el&&el.value)||'').trim();
  if(!v)return '';
  const m=v.match(new RegExp(key+'\\s*=\\s*([^;\\s]+)','i'));
  if(m)v=m[1];
  return v.replace(/^["']|["']$/g,'').trim();
}
function syncCookieText(){
  const user=cookieFieldValue('mi-cookie-userid','userId');
  const token=cookieFieldValue('mi-cookie-passtoken','passToken');
  const device=cookieFieldValue('mi-cookie-deviceid','deviceId');
  const box=otpEl('mi-cookie-text');
  if(box)box.value=(user&&token)?('userId='+user+'; passToken='+token+(device?'; deviceId='+device:'')):'';
}
function prefillCookieFields(){
  try{
    const box=otpEl('mi-cookie-text');
    if(!box)return;
    const text=String(box.value||'');
    const user=(text.match(/userId\s*=\s*([^;\s]+)/)||[])[1]||'';
    const token=(text.match(/passToken\s*=\s*([^;\s]+)/)||[])[1]||'';
    const device=(text.match(/deviceId\s*=\s*([^;\s]+)/)||[])[1]||'';
    const userInput=otpEl('mi-cookie-userid');
    const tokenInput=otpEl('mi-cookie-passtoken');
    const deviceInput=otpEl('mi-cookie-deviceid');
    if(userInput&&!userInput.value)userInput.value=user;
    if(tokenInput&&!tokenInput.value)tokenInput.value=token;
    if(deviceInput&&!deviceInput.value)deviceInput.value=device;
  }catch(e){}
}
function bindCookiePrefill(){
  try{
    const card=otpEl('mi-advanced-card');
    if(card&&typeof card.addEventListener==='function')card.addEventListener('toggle',prefillCookieFields);
    prefillCookieFields();
  }catch(e){}
}
if(typeof document!=='undefined')bindCookiePrefill();
async function verifyCookieLogin(){
  const alertBox=otpEl('xiaomi-alert');
  const user=cookieFieldValue('mi-cookie-userid','userId');
  const token=cookieFieldValue('mi-cookie-passtoken','passToken');
  if(!user||!token){
    otpText('mi-cookie-status','✗ 请检查 userId 与 passToken 两个输入框');
    showAlert(alertBox,'err','✗ 请分别填写 userId 与 passToken（userId 与 passToken 都是必需的）');
    return;
  }
  const device=cookieFieldValue('mi-cookie-deviceid','deviceId');
  const text='userId='+user+'; passToken='+token+(device?'; deviceId='+device:'');
  otpText('mi-cookie-status','⟳ 正在校验 Cookie...');
  const btn=otpEl('mi-cookie-submit');if(btn)btn.disabled=true;
  try{
    const r=await fetch('/api/test/xiaomi/cookie-login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({cookie_text:text})});
    const d=await r.json();
    if(d&&d.ok){
      otpReset();
      const userInput=otpEl('mi-cookie-userid');if(userInput)userInput.value='';
      const tokenInput=otpEl('mi-cookie-passtoken');if(tokenInput)tokenInput.value='';
      const deviceInput=otpEl('mi-cookie-deviceid');if(deviceInput)deviceInput.value='';
      const box=otpEl('mi-cookie-text');if(box)box.value='';
      otpText('mi-cookie-status','');
      showAlert(alertBox,'ok','✓ '+(d.msg||'Cookie 登录成功'));
      if(d.devices&&d.devices.length>0)renderDeviceList(d.devices);
      return;
    }
    otpText('mi-cookie-status','✗ '+((d&&(d.msg||d.detail))||'Cookie 登录失败，请查看加载项日志'));
    showAlert(alertBox,'err','✗ '+((d&&d.msg)||'Cookie 登录失败'));
    if(d&&d.action==='exchange_failed'){const card=otpEl('mi-ticket-card');if(card)card.open=true;}
  }catch(e){
    otpText('mi-cookie-status','✗ '+e.message);
    showAlert(alertBox,'err','✗ '+e.message);
  }finally{
    if(btn)btn.disabled=false;
  }
}
async function qrLogin(){""",
)

# ════════════════ 兼容：旧的「粘贴浏览器跳转地址」处理函数 ════════════════
replace_exact(
    "sms verify: finish-verification request handler",
    "async function qrLogin(){",
    """async function completeSmsVerify(){
  const a=document.getElementById('xiaomi-alert');
  const st=document.getElementById('mi-sts-status');
  const box=document.getElementById('mi-sts-url');
  const btn=document.getElementById('mi-sts-submit');
  const url=((box&&box.value)||'').trim();
  if(!url){showAlert(a,'err','✗ 先粘贴短信验证完成后的跳转地址');return;}
  if(st)st.textContent='⟳ 验证中，请稍候...';
  if(btn)btn.disabled=true;
  showAlert(a,'warn','⟳ 正在完成短信验证（兼容路径，可能失败）...');
  try{
    const r=await fetch('/api/test/xiaomi/verify',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({cookie_text:url})});
    const d=await r.json();
    if(d.ok){
      showAlert(a,'ok','✓ '+(d.msg||'短信验证完成'));
      const card=document.getElementById('mi-sts-card');
      if(card)card.style.display='none';
      if(box)box.value='';
      if(st)st.textContent='';
      if(d.devices&&d.devices.length>0)renderDeviceList(d.devices);
    }else{
      showAlert(a,'err','✗ '+(d.msg||'验证失败'));
      if(st)st.textContent=(d.retry===false?'请重新点击「登录」':'可重试');
    }
  }catch(e){
    showAlert(a,'err','✗ '+e.message);
    if(st)st.textContent='可重试';
  }finally{
    if(btn)btn.disabled=false;
  }
}
async function qrLogin(){""",
)

# ──────────────── Section-scoped saves and safe rule testing ────────────────
replace_exact(
    "send the active config section, not a stale whole-config overwrite",
    "body:JSON.stringify({config:cfg})",
    "body:JSON.stringify({config:cfg,section:sec})",
)

replace_exact(
    "show rule-test execution choice",
    '<div class="test-result" id="test-result">点击测试查看匹配</div>',
    '<label style="display:flex;align-items:center;gap:8px;font-size:12px;margin:8px 0"><input type="checkbox" id="test-execute"> 实际执行此规则（可能操作真实设备或创建自动化）</label><div class="test-result" id="test-result">默认只预览匹配，不执行设备操作</div>',
)

replace_exact(
    "require confirmation for live test execution",
    "const r=await fetch('/api/test/rule',{method:'POST'",
    "const execute=!!((document.getElementById('test-execute')||{}).checked);if(execute&&!confirm('将实际调用 Home Assistant，可能开关设备或创建自动化。确定继续？'))return;const r=await fetch('/api/test/rule',{method:'POST'",
)

replace_exact(
    "pass explicit execute flag to the rule-test endpoint",
    "body:JSON.stringify({text:t,rules:cfg.intent_rules||[]})",
    "body:JSON.stringify({text:t,rules:cfg.intent_rules||[],execute:execute})",
)

# ──────────────── CAS: per-section versioned UI writes ────────────────
replace_exact(
    "remember revision tokens per section",
    "let cfg = {};\n/* Ingress-safe fetch:",
    "let cfg = {};\nlet sectionRevisions = {};\n/* Ingress-safe fetch:",
)

replace_exact(
    "separate revision metadata from editable config",
    "cfg=await r.json();applyConfigToUI()",
    "cfg=await r.json();sectionRevisions=cfg._section_revisions||{};delete cfg._section_revisions;applyConfigToUI()",
)

replace_exact(
    "save only after CAS precondition and preserve unsaved drafts on conflict",
    """async function saveCfg(sec){const map={xiaomi:'xiaomi-alert',ha:'ha-alert',rules:'rules-alert',adv:'adv-alert'};const a=document.getElementById(map[sec]||'dash-alert');try{const r=await fetch('/api/config',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({config:cfg,section:sec})});const d=await r.json();const ok=!!(d&&d.ok);showAlert(a,ok?'ok':'err',(ok?'✓ ':'✗ ')+(ok?'保存成功':(d.msg||'保存失败')));setTimeout(()=>a.classList.remove('show'),3000);return ok}catch(e){showAlert(a,'err','✗ '+e.message);setTimeout(()=>a.classList.remove('show'),3000);return false}}""",
    """async function saveCfg(sec){
  const map={xiaomi:'xiaomi-alert',ha:'ha-alert',rules:'rules-alert',adv:'adv-alert'};
  const a=document.getElementById(map[sec]||'dash-alert');
  const revision=sectionRevisions[sec];
  if(!revision){
    showAlert(a,'err','✗ 未获取到配置版本，保存已取消。请备份编辑内容后刷新页面');
    return false;
  }
  try{
    const r=await fetch('/api/config',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({config:cfg,section:sec,revision:revision})});
    const d=await r.json();
    if(r.status===409||d.code==='config_conflict'){
      showAlert(a,'err','⚠ 此分区已在另一窗口修改，服务器拒绝覆盖。你当前未保存的编辑仍在页面中；请先备份，再刷新页面处理冲突。');
      return false;
    }
    if(!r.ok||!d.ok){
      showAlert(a,'err','✗ '+(d.msg||'保存失败'));
      return false;
    }
    if(!d.revision){
      showAlert(a,'err','✗ 服务器未返回新的配置版本，请刷新页面确认保存结果');
      return false;
    }
    sectionRevisions[sec]=d.revision;
    showAlert(a,'ok','✓ 保存成功');
    return true;
  }catch(e){
    showAlert(a,'err','✗ '+e.message);
    return false;
  }
}""",
)

# Refresh the Xiaomi CAS token after a successful server-side credential write,
# but never reload the whole form: other tabs can contain unsaved edits.
replace_exact(
    "Xiaomi-only revision refresh helper",
    "async function startPasswordLogin(){",
    """async function refreshXiaomiRevision(){
  try{
    const r=await fetch('/api/config');
    if(!r.ok)return false;
    const d=await r.json();
    const revision=d&&d._section_revisions&&d._section_revisions.xiaomi;
    if(!revision)return false;
    sectionRevisions.xiaomi=revision;
    return true;
  }catch(e){return false;}
}
async function startPasswordLogin(){""",
)
replace_exact(
    "successful password login refreshes Xiaomi CAS only",
    """    if(d&&d.ok){
      otpReset();
      otpText('mi-login-status','');""",
    """    if(d&&d.ok){
      otpReset();
      await refreshXiaomiRevision();
      otpText('mi-login-status','');""",
)
replace_exact(
    "successful OTP verification refreshes Xiaomi CAS only",
    """    if(d&&d.ok){
      otpReset();
      showAlert(alertBox,'ok','✓ '+(d.msg||'登录成功'));""",
    """    if(d&&d.ok){
      otpReset();
      await refreshXiaomiRevision();
      showAlert(alertBox,'ok','✓ '+(d.msg||'登录成功'));""",
)
replace_exact(
    "successful Cookie login refreshes Xiaomi CAS only",
    """    if(d&&d.ok){
      otpReset();
      const userInput=otpEl('mi-cookie-userid');if(userInput)userInput.value='';""",
    """    if(d&&d.ok){
      otpReset();
      await refreshXiaomiRevision();
      const userInput=otpEl('mi-cookie-userid');if(userInput)userInput.value='';""",
)
replace_exact(
    "successful legacy SMS completion refreshes Xiaomi CAS only",
    """      showAlert(a,'ok','✓ '+(d.msg||'短信验证完成'));
      const card=""",
    """      await refreshXiaomiRevision();
      showAlert(a,'ok','✓ '+(d.msg||'短信验证完成'));
      const card=""",
)

replace_exact(
    "manual Xiaomi test also refreshes CAS after success",
    "if(d.ok&&d.devices&&d.devices.length>0)renderDeviceList(d.devices)}catch(e){showAlert(a,'err','✗ '+e.message)}}",
    "if(d.ok&&!d.need_verify)await refreshXiaomiRevision();if(d.ok&&d.devices&&d.devices.length>0)renderDeviceList(d.devices)}catch(e){showAlert(a,'err','✗ '+e.message)}}",
)

replace_exact(
    "device management explains its schedule entry",
    'HA 设备别名设置',
    '设置 HA 设备别名，或管理设备的定时任务',
)
replace_exact(
    "device row schedule entry",
    r'''onchange="saveAlias(\''+escAttr(d.entity_id)+'\',this.value)"></div></div>''',
    r'''onchange="saveAlias(\''+escAttr(d.entity_id)+'\',this.value)">'+(isScheduleDevice(d)?'<button type="button" class="btn btn-mini" data-entity="'+escHtml(d.entity_id)+'" onclick="openDeviceSchedules(this.dataset.entity)">定时</button>':'')+'</div></div>''',
)
replace_exact(
    "normalize the upstream schedule list anchor",
    "const id=s.entity_id.replace('automation.','');",
    "const id=(s.config_id||'').trim()||s.entity_id.replace('automation.','');",
)
replace_exact(
    "schedule deletion or countdown cancellation",
    r'''async function deleteSchedule(id){if(!confirm('确定删除？'))return;const a=document.getElementById('schedules-alert');try{const r=await fetch('/api/automations/'+encodeURIComponent(id),{method:'DELETE'});const d=await r.json();if(d.ok){showAlert(a,'ok','已删除');loadSchedules()}else showAlert(a,'err',d.detail||'失败')}catch(e){showAlert(a,'err','失败: '+e.message)}}''',
    r'''async function deleteSchedule(id,label='删除'){
  if(!confirm('确定'+label+'？'))return;
  const a=scheduleEl('schedules-alert');
  try{
    const r=await fetch('/api/automations/'+encodeURIComponent(id),{method:'DELETE'});
    const d=await readScheduleResponse(r);
    if(!r.ok||!d.ok)throw new Error(d.detail||d.msg||'结果无法确认');
    const partial=d.registry_updated===false||d.reloaded===false;
    showAlert(a,partial?'warn':'ok',partial?('⚠ '+(d.msg||(d.registry_updated===false?'HA 配置已删除，但本地登记清理失败':'配置已删除，但 HA 重新加载失败，请手动重载自动化'))):(label==='取消倒计时'?'已取消倒计时':'已删除'));
    await loadSchedules();
  }catch(e){showAlert(a,'err',label+'失败: '+e.message);}
}''',
)
replace_exact(
    "schedules empty state mentions the new-task form",
    '<span style="font-size:11px">对小爱说「每天七点半打开热水器」</span>',
    '<span style="font-size:11px">对小爱说「每天七点半打开热水器」，或点上方「＋ 新建定时任务」</span>',
)

# ════════════════ 定时任务：页面表单创建（与语音路径共用 _create_ha_automation） ════════════════
replace_exact(
    "schedules page: new-task form",
    r'''      <div class="btn-group"><button class="btn btn-primary" onclick="loadSchedules()">&#128260;刷新</button><span style="color:var(--txt-muted);font-size:12px;margin-left:8px" id="schedule-count"></span></div>''',
    r'''      <p style="font-size:12px;color:var(--txt-muted)">管理小爱桥接在 Home Assistant 中创建的定时任务，不同步米家 App 的定时。</p>
      <div class="field"><label for="schedule-device-filter">按设备查看任务</label><select id="schedule-device-filter" onchange="setScheduleDevice(this.value)"><option value="">全部设备</option></select></div>
      <div class="btn-group"><button class="btn btn-primary" onclick="scheduleFormToggle()">&#43; 新建定时任务</button><button class="btn btn-primary" onclick="loadSchedules()">&#128260;刷新</button><button class="btn" onclick="cleanupSchedules()">清理已完成任务</button><span style="color:var(--txt-muted);font-size:12px;margin-left:8px" id="schedule-count"></span></div>
      <div id="schedule-form" style="display:none;margin:12px 0;padding:14px;background:var(--page-bg);border:1px solid var(--border-default);border-radius:var(--r-md)">
        <div style="font-size:14px;font-weight:600;color:var(--txt-primary);margin-bottom:10px">新建定时任务</div>
        <div class="field"><label>选择设备</label>
          <input id="sch-search" placeholder="搜索设备名称…" oninput="scheduleDeviceFilter()" style="margin-bottom:6px">
          <select id="sch-device" onchange="scheduleDeviceChanged()"><option value="">正在读取设备…</option></select>
          <div id="sch-device-hint" style="font-size:11px;color:var(--txt-dim);margin-top:4px">设备列表来自 Home Assistant，只显示可以开关或切换的实体。</div>
        </div>
        <div class="field"><label for="sch-kind">任务类型</label><select id="sch-kind" onchange="scheduleKindChanged()"><option value="point">定时执行</option><option value="window">开关时段</option><option value="countdown">倒计时</option></select></div>
        <div class="field" id="sch-action-field"><label>执行操作</label><div id="sch-action-wrap" style="display:flex;flex-wrap:wrap;gap:14px"></div></div>
        <div id="sch-window-hint" style="display:none;font-size:12px;color:var(--txt-muted)">开始时打开，结束时关闭；结束时间早于开始时间时，次日关闭。</div>
        <div class="field" id="sch-duration-wrap" style="display:none"><label for="sch-duration">倒计时（分钟，1–10080）</label><input id="sch-duration" type="number" min="1" max="10080" step="1" oninput="schedulePreview()"><small id="sch-countdown-edit" style="display:none">保存后将按新填写的分钟数重新开始倒计时。</small></div>
        <div class="form-grid" id="sch-clock-fields">
          <div class="field"><label id="sch-time-label" for="sch-time">执行时间（24 小时制）</label><input type="time" id="sch-time" step="1" value="07:30" onchange="schedulePreview()"></div>
          <div class="field" id="sch-end-wrap" style="display:none"><label for="sch-end-time">关闭时间（24 小时制）</label><input type="time" id="sch-end-time" step="1" onchange="schedulePreview()"></div>
          <div class="field"><label>重复方式</label><select id="sch-days" onchange="scheduleDaysChanged()"><option value="daily">每天</option><option value="weekdays">工作日</option><option value="weekends">周末</option><option value="custom">自定义星期</option></select></div>
        </div>
        <div class="field" id="sch-days-custom-wrap" style="display:none"><label>选择星期</label>
          <div id="sch-weekdays" style="display:flex;gap:12px;flex-wrap:wrap"></div>
          <input id="sch-days-custom" type="hidden" value="">
        </div>
        <div style="margin:12px 0;padding:10px 12px;background:var(--card-bg);border:1px dashed var(--border-default);border-radius:var(--r-md)">
          <div style="font-size:11px;color:var(--txt-muted);margin-bottom:4px">任务预览</div>
          <div id="sch-preview" style="font-size:13px;color:var(--txt-primary)">先选择设备</div>
        </div>
        <div class="input-row" style="margin-top:8px"><button class="btn btn-primary" id="sch-create" onclick="createSchedule()">&#10003; 创建</button><button class="btn" onclick="scheduleCheck()">检查任务配置</button><button class="btn" onclick="scheduleFormToggle()">取消</button><span id="sch-status" style="font-size:11px;color:var(--txt-muted)"></span></div>
        <details id="sch-advanced" style="margin-top:12px">
          <summary style="cursor:pointer;font-size:12px;color:var(--txt-muted)">高级模式（直接指定 domain / service / entity_id / JSON，熟悉 HA 的用户使用）</summary>
          <div class="form-grid" style="margin-top:8px">
            <div class="field"><label>域 domain</label><input id="sch-domain" value="light" placeholder="light"></div>
            <div class="field"><label>服务 service</label><input id="sch-service" value="turn_on" placeholder="turn_on"></div>
          </div>
          <div class="field"><label>实体 entity_id（多个用逗号分隔）</label><input id="sch-entity" placeholder="light.xiaomi_xxx"></div>
          <div class="field"><label>服务参数（JSON，可留空；如 select.select_option 需要 option）</label><input id="sch-data" placeholder='{"option": "Heat"}'></div>
        </details>
        <div style="font-size:11px;color:var(--txt-dim);margin-top:6px">时间以 Home Assistant 配置的时区为准。任务会显示在下方列表；也可以用语音「每天七点半打开热水器」创建。</div>
      </div>''',
)

replace_exact(
    "schedules page: form handlers",
    "async function deleteSchedule(id,label='删除'){",
    r'''// 设备域 → 可执行的操作。普通用户只看到中文，不接触 domain/service。
var SCHEDULE_ACTIONS={
  light:[['turn_on','打开'],['turn_off','关闭'],['toggle','切换']],
  switch:[['turn_on','打开'],['turn_off','关闭'],['toggle','切换']],
  fan:[['turn_on','打开'],['turn_off','关闭'],['toggle','切换']],
  input_boolean:[['turn_on','打开'],['turn_off','关闭'],['toggle','切换']],
  automation:[['turn_on','启用'],['turn_off','停用'],['toggle','切换']],
  climate:[['turn_on','打开'],['turn_off','关闭']],
  cover:[['open_cover','打开'],['close_cover','关闭'],['stop_cover','停止']],
  media_player:[['media_play','播放'],['media_pause','暂停'],['turn_off','关闭']],
  scene:[['turn_on','激活']],
  script:[['turn_on','运行']],
  vacuum:[['start','开始清扫'],['return_to_base','回充'],['stop','停止']]
};
var SCHEDULE_WEEKDAYS=[['1','一'],['2','二'],['3','三'],['4','四'],['5','五'],['6','六'],['7','日']];
var scheduleDaysDraft=[];
var scheduleDeviceIds=[];
var haServiceCache={};
function scheduleActionsFor(domain){
  var base=SCHEDULE_ACTIONS[domain]||[['turn_on','打开'],['turn_off','关闭']];
  var known=haServiceCache[domain];
  if(Array.isArray(known)&&known.length){
    var only=base.filter(function(p){return known.indexOf(p[0])>=0;});
    return only;
  }
  return base;
}
function loadHaServices(){
  return fetch('/api/ha/services').then(function(r){return r.json()}).then(function(d){
    if(d&&d.ok&&d.services)haServiceCache=d.services;
    return haServiceCache;
  }).catch(function(){return haServiceCache});
}
function scheduleDeviceList(){
  var list=(typeof haDevices!=='undefined'&&Array.isArray(haDevices))?haDevices:[];
  return list.filter(function(d){
    var domain=String((d&&d.domain)||String((d&&d.entity_id)||'').split('.')[0]);
    return Object.prototype.hasOwnProperty.call(SCHEDULE_ACTIONS,domain);
  });
}
function scheduleDeviceFilter(){
  var box=document.getElementById('sch-search');var q=box?String(box.value||'').trim().toLowerCase():'';
  scheduleRenderDevices(q);
}
function scheduleRenderDevices(query){
  var box=document.getElementById('sch-device');if(!box)return;
  var rows=scheduleDeviceList();
  if(!scheduleAreaValue()){
    var known=scheduleDevices;
    scheduleSelectedDevices().forEach(function(d){if(!known.some(function(k){return k.entity_id===d.entity_id;}))rows.push({entity_id:d.entity_id,name:d.entity_id+'（当前未发现）'});});
  }
  if(query){rows=rows.filter(function(d){return (String(d.name||'')+' '+String(d.entity_id||'')).toLowerCase().indexOf(query)>=0;});}
  box.innerHTML=rows.map(function(d){
    var id=String(d.entity_id||'');
    var name=String(d.name||id);
    var state=d.state?'（'+(d.state==='on'?'开':'关')+'）':'';
    return '<label style="display:flex;align-items:center;gap:8px;padding:8px;cursor:pointer"><input type="checkbox" class="sch-device-box" value="'+escAttr(id)+'"'+(scheduleDeviceIds.indexOf(id)>=0?' checked':'')+' onchange="scheduleDeviceChanged(this.value,this.checked)"><span>'+escHtml(name+state)+'</span></label>';
  }).join('')||'<div style="padding:8px">没有匹配的设备</div>';
  var hint=document.getElementById('sch-device-hint');
  if(hint)hint.textContent='当前显示 '+rows.length+' 台，已选 '+scheduleDeviceIds.length+' 台。切换房间或搜索不会清除已选设备。';
  var picked=document.getElementById('sch-device-selected');
  if(picked)picked.textContent=scheduleSelectedDevices().map(function(d){return d.name||d.entity_id;}).join('、')||'尚未选择设备';
}
function scheduleSelectedDevices(){
  var all=scheduleDevices;
  return scheduleDeviceIds.map(function(id){return all.find(function(d){return d.entity_id===id;})||{entity_id:id,name:id,domain:id.split('.')[0]};});
}
function scheduleSelectedDevice(){
  var devices=scheduleSelectedDevices();if(!devices.length)return null;
  var domain=devices[0].domain||devices[0].entity_id.split('.')[0];
  var common=scheduleActionsFor(domain).filter(function(action){return devices.every(function(d){return scheduleActionsFor(d.domain||d.entity_id.split('.')[0]).some(function(a){return a[0]===action[0];});});});
  var same=devices.every(function(d){return (d.domain||d.entity_id.split('.')[0])===domain;});
  return {entity_id:scheduleDeviceIds.join(','),entity_ids:scheduleDeviceIds.slice(),name:devices.map(function(d){return d.name||d.entity_id;}).join('、'),domain:same?domain:'homeassistant',actions:common};
}
function scheduleDeviceChanged(id,on){
  if(id){var i=scheduleDeviceIds.indexOf(id);if(on&&i<0)scheduleDeviceIds.push(id);if(!on&&i>=0)scheduleDeviceIds.splice(i,1);}
  var search=document.getElementById('sch-search');scheduleRenderDevices(search?search.value:'');
  scheduleRenderActions();schedulePreview();
}
function scheduleSelectVisible(){scheduleDeviceList().forEach(function(d){var query=String((document.getElementById('sch-search')||{}).value||'').toLowerCase();if((!query||(String(d.name||'')+' '+d.entity_id).toLowerCase().indexOf(query)>=0)&&scheduleDeviceIds.indexOf(d.entity_id)<0)scheduleDeviceIds.push(d.entity_id);});scheduleDeviceChanged();}
function scheduleClearDevices(){scheduleDeviceIds=[];scheduleDeviceChanged();}
function scheduleRenderActions(){
  var wrap=document.getElementById('sch-action-wrap');if(!wrap)return;
  var dev=scheduleSelectedDevice();
  var actions=dev?dev.actions:[];
  if(!actions.length){wrap.setAttribute('data-service','');wrap.textContent=dev?'所选设备没有共同操作，请分组创建任务':'请先选择设备';return;}
  var picked=wrap.getAttribute('data-service')||'';
  if(!actions.some(function(a){return a[0]===picked;}))picked=actions[0][0];
  wrap.setAttribute('data-service',picked);
  wrap.innerHTML=actions.map(function(a){
    var checked=a[0]===picked?' checked':'';
    return '<label class="toggle-label"><input type="radio" name="sch-action" value="'+escAttr(a[0])+'"'+checked+' onchange="scheduleActionChanged(this.value)"> '+escHtml(a[1])+'</label>';
  }).join('');
}
function scheduleActionChanged(service){
  var wrap=document.getElementById('sch-action-wrap');
  if(wrap){
    wrap.setAttribute('data-service',String(service||''));
    wrap.querySelectorAll('input').forEach(function(input){input.checked=input.value===service;});
  }
  schedulePreview();
}
function scheduleCurrentService(){
  var wrap=document.getElementById('sch-action-wrap');
  return wrap?String(wrap.getAttribute('data-service')||''):'';
}
function scheduleDaysChanged(){
  var sel=document.getElementById('sch-days');var wrap=document.getElementById('sch-days-custom-wrap');
  if(!wrap||!sel)return;
  wrap.style.display=sel.value==='custom'?'block':'none';
  if(sel.value==='custom')scheduleRenderWeekdays();
  schedulePreview();
}
function scheduleRenderWeekdays(){
  var box=document.getElementById('sch-weekdays');if(!box)return;
  box.innerHTML=SCHEDULE_WEEKDAYS.map(function(d){
    var checked=scheduleDaysDraft.indexOf(d[0])>=0?' checked':'';
    return '<label class="toggle-label"><input type="checkbox" class="sch-wd" value="'+d[0]+'"'+checked+' onchange="scheduleWeekdayChanged(this.value,this.checked)"> 周'+d[1]+'</label>';
  }).join('');
  scheduleSyncWeekdayValue();
}
function scheduleWeekdayChanged(day,on){
  var value=String(day||'');
  var i=scheduleDaysDraft.indexOf(value);
  if(on&&i<0)scheduleDaysDraft.push(value);
  if(!on&&i>=0)scheduleDaysDraft.splice(i,1);
  scheduleDaysDraft.sort();
  scheduleSyncWeekdayValue();
  schedulePreview();
}
function scheduleSyncWeekdayValue(){
  var custom=document.getElementById('sch-days-custom');
  if(custom)custom.value=scheduleDaysDraft.join(',');
}
function scheduleDaysText(days){
  if(days==='daily')return '每天';
  if(days==='weekdays')return '工作日';
  if(days==='weekends')return '周末';
  var map={'1':'一','2':'二','3':'三','4':'四','5':'五','6':'六','7':'日'};
  var parts=String(days||'').split(',').map(function(x){return String(x).trim();}).filter(Boolean);
  if(!parts.length)return '自定义星期';
  return '每周'+parts.map(function(x){return map[x]||x;}).join('、');
}
function schedulePreview(){
  var box=document.getElementById('sch-preview');if(!box)return;
  var dev=scheduleSelectedDevice();
  var timeEl=document.getElementById('sch-time');
  var time=timeEl?String(timeEl.value||''):'';
  var days=scheduleDaysValue();
  var service=scheduleCurrentService();
  var label='';
  var actions=dev?dev.actions:[];
  actions.forEach(function(a){if(a[0]===service)label=a[1];});
  if(!dev){box.textContent='先选择设备';return;}
  box.textContent=scheduleDaysText(days)+' '+(time||'--:--')+'，'+(label||service)+'「'+(dev.name||dev.entity_id)+'」';
}
function scheduleFormToggle(){loadHaServices().then(scheduleRenderActions);
  var f=document.getElementById('schedule-form');if(!f)return;
  var show=f.style.display==='none';
  f.style.display=show?'block':'none';
  if(!show)return;
  scheduleDaysDraft=[];
  if(typeof loadRuleDevices==='function'){Promise.resolve(loadRuleDevices()).then(function(){scheduleRenderDevices('');scheduleRenderActions();schedulePreview();});}
  else{scheduleRenderDevices('');scheduleRenderActions();schedulePreview();}
  var t=document.getElementById('sch-time');if(t)t.focus();
}
function scheduleDaysValue(){
  var sel=document.getElementById('sch-days');
  var custom=document.getElementById('sch-days-custom');
  var v=(sel&&sel.value)||'daily';
  if(v!=='custom')return v;
  var manual=((custom&&custom.value)||'').trim();
  return manual||scheduleDaysDraft.join(',');
}
function scheduleAdvancedOpen(){
  var box=document.getElementById('sch-advanced');
  return !!(box&&box.open);
}
function scheduleCheck(){
  var a=document.getElementById('schedules-alert');var st=document.getElementById('sch-status');
  var problem=scheduleValidate();
  if(st)st.textContent=problem?'✗ '+problem:'✓ 配置可用';
  if(a)showAlert(a,problem?'err':'ok',problem?('✗ '+problem):('✓ '+schedulePreviewText()));
  return !problem;
}
function schedulePreviewText(){
  var box=document.getElementById('sch-preview');
  return box?String(box.textContent||''):'';
}
function scheduleValidate(){
  var timeEl=document.getElementById('sch-time');
  var time=timeEl?String(timeEl.value||'').trim():'';
  if(!/^\d{1,2}:\d{2}(:\d{2})?$/.test(time))return '时间格式无效，请用 HH:MM（24 小时制）';
  var days=scheduleDaysValue();
  if(days==='custom'||!days)return '自定义重复至少要选一天';
  if(scheduleAdvancedOpen()){
    var domain=String((document.getElementById('sch-domain')||{}).value||'').trim();
    if(!domain)return '高级模式需要填写 domain';
    return '';
  }
  var dev=scheduleSelectedDevice();
  if(!dev)return '请先选择设备';
  if(!scheduleCurrentService())return '请选择执行操作';
  return '';
}
async function createSchedule(){
  const a=document.getElementById('schedules-alert');const st=document.getElementById('sch-status');const btn=document.getElementById('sch-create');
  const val=function(id){const el=document.getElementById(id);return el?String(el.value||'').trim():'';};
  let time=val('sch-time');let domain=val('sch-domain');let service=val('sch-service');let entity=val('sch-entity');
  if(!scheduleAdvancedOpen()){
    const dev=scheduleSelectedDevice();
    if(!dev){showAlert(a,'err','✗ 请先选择设备');return;}
    domain=String(dev.domain||String(dev.entity_id||'').split('.')[0]);
    service=scheduleCurrentService();
    entity=String(dev.entity_id||'');
  }
  const daysSel=document.getElementById('sch-days');const daysRaw=scheduleDaysValue();
  const dataRaw=val('sch-data');let extra={};
  if(dataRaw){try{extra=JSON.parse(dataRaw)}catch(e){showAlert(a,'err','✗ 服务参数不是合法 JSON');return;}}
  if(daysSel&&daysSel.value==='custom'&&!daysRaw){showAlert(a,'err','✗ 自定义重复必须填写星期（如 1,3,5 或 mon,wed）');return;}
  if(!/^\d{1,2}:\d{2}(:\d{2})?$/.test(time)){showAlert(a,'err','✗ 时间格式无效，请用 HH:MM（24 小时制）');return;}
  if(!entity&&['light','switch','climate','fan','cover','media_player','scene','script','input_boolean'].indexOf(domain)>=0){showAlert(a,'err','✗ 这个服务必须填写实体 entity_id');return;}
  if(btn)btn.disabled=true;if(st)st.textContent='⟳ 正在创建...';
  try{
    const r=await fetch('/api/automations',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({time:time,days:daysRaw,domain:domain,service:service,entity_id:entity,data:extra})});
    const d=await r.json().catch(function(){return {};});
    if(!r.ok){
      if(r.status===504){if(st)st.textContent='';showAlert(a,'warn','⚠ '+(d&&d.detail||'创建结果待确认，请先去 HA 核对，不要直接重复提交'));return;}
      throw new Error((d&&d.detail)||('HTTP '+r.status));
    }
    if(st)st.textContent='';
    showAlert(a,d.reloaded===false?'warn':'ok',(d.reloaded===false?'⚠ ':'✓ ')+(d.msg||'已创建定时任务'));
    scheduleFormToggle();loadSchedules();
  }catch(e){if(st)st.textContent='✗ '+e.message;showAlert(a,'err','✗ 创建失败: '+e.message);}
  finally{if(btn)btn.disabled=false;}
}
async function deleteSchedule(id,label='删除'){''',
)

# 日志页原来固定只要 80 行（约几分钟），而「登录态续期是否每天成功」要回看数天。
# 后端 /api/logs 已改为读磁盘日志尾部（最多 1000 行），这里把页面请求量提到 500。
replace_exact(
    "log page reads more than 80 lines",
    "fetch('/api/logs?n=80')",
    "fetch('/api/logs?n=500')",
)

replace_exact(
    "listening scope card",
    '''<div id="mi-device-list" class="card" style="display:none"><div class="card-head"><div class="card-title"><span>&#9670;</span>发现设备 <span id="mi-device-count" style="text-transform:none;font-weight:400;font-size:10px"></span></div></div><div id="mi-devices"></div></div>''',
    '''<div id="mi-device-list" class="card" style="display:none"><div class="card-head"><div class="card-title"><span>&#9670;</span>发现设备 <span id="mi-device-count" style="text-transform:none;font-weight:400;font-size:10px"></span></div></div><div id="mi-devices"></div></div>
      <div id="mi-scope-card" class="card" style="display:none">
        <div class="card-head"><div class="card-title"><span>&#127911;</span>接收语音的小爱音箱 <span id="mi-scope-count" style="text-transform:none;font-weight:400;font-size:10px"></span></div></div>
        <div style="font-size:12px;color:var(--txt-muted);line-height:1.7;margin-bottom:8px">只影响“听哪几台音箱说话”，与“设备管理”页里的 Home Assistant 实体无关。修改后需要重启桥接器才会生效。</div>
        <div class="field"><label class="toggle-label"><input type="radio" name="mi-scope-mode" id="mi-scope-mode-all" value="all" onchange="setMiScopeMode('all')"> 监听全部小爱音箱（含以后新加的）</label></div>
        <div class="field"><label class="toggle-label"><input type="radio" name="mi-scope-mode" id="mi-scope-mode-selected" value="selected" onchange="setMiScopeMode('selected')"> 仅监听所选音箱</label></div>
        <div id="mi-scope-list" style="margin:8px 0"></div>
        <div id="mi-scope-status" style="font-size:12px;color:var(--txt-muted);line-height:1.7"></div>
        <div id="mi-scope-notice" style="font-size:12px;line-height:1.7;min-height:18px"></div>
        <div class="input-row" style="margin-top:8px"><button type="button" class="btn btn-mini" id="mi-scope-refresh" onclick="refreshMiSpeakers()">&#8635; 刷新音箱列表</button></div>
      </div>''',
)

replace_exact(
    "listening scope state and rendering",
    '''if(devices.length>0){const f=devices[0];selectDevice(f.hardware||f.model||'',f.deviceID||f.did||'')}''',
    '''renderMiScope(devices)''',
)

replace_exact(
    "login success invalidates in-flight speaker refreshes",
    '''function renderDeviceList(devices){const box=document.getElementById('mi-device-list');''',
    '''function renderDeviceList(devices){
/* 登录成功 / 切换账号 / 浏览器代签都会走到这里：让上一个账号在途的刷新请求失效，
   否则旧账号迟到的列表会覆盖刚渲染的新账号列表，用户可能把旧账号的 ID 存进新账号。 */
miScopeInvalidate();const box=document.getElementById('mi-device-list');''',
)

replace_exact(
    "listening scope helpers",
    '''function selectDevice(hw,did){if(hw)document.getElementById('mi-hardware').value=hw;if(did)document.getElementById('mi-did').value=did}''',
    '''function selectDevice(hw,did){if(hw)document.getElementById('mi-hardware').value=hw;if(did)document.getElementById('mi-did').value=did}

/* 刷新代次：登录成功、切换账号、清除登录都会让在途的刷新请求失效。
   没有它，旧账号迟到的 /api/xiaomi/speakers 响应会覆盖新账号刚渲染的列表，
   用户就可能把旧账号的设备 ID 存进新账号的监听范围。 */
function miScopeEpochNow(){return Number(globalThis.miScopeEpoch||0)}
function miScopeInvalidate(){
  var active=!!globalThis.miScopeRefreshing;
  globalThis.miScopeEpoch=miScopeEpochNow()+1;
  globalThis.miScopeRefreshing=false;
  var btn=document.getElementById('mi-scope-refresh');
  if(btn){btn.disabled=false;btn.textContent='↻ 刷新音箱列表'}
  if(active)miScopeNotice('账号或登录状态已变化，上一次刷新已作废。','muted');
}

async function refreshMiSpeakers(){
  /* 页面刷新/切换回来时：先按已保存的选择把卡片显示出来，再向小米要一次实时列表。
     后端用 /data 里保存的登录态调用 device_list，所以桥接器没运行时也能刷新。
     任何失败都只改提示文字，绝不清空已保存或未保存的勾选。 */
  renderMiScope();
  if(globalThis.miScopeRefreshing)return;
  globalThis.miScopeRefreshing=true;
  var epoch=miScopeEpochNow();
  /* 响应回来时代次已经变了（登录成功 / 切换账号 / 清除登录）⇒ 这是旧账号的迟到响应。 */
  var stale=function(){return miScopeEpochNow()!==epoch};
  var btn=document.getElementById('mi-scope-refresh');
  var had=Array.isArray(globalThis.miScopeDevices)?globalThis.miScopeDevices.length:0;
  if(btn){btn.disabled=true;btn.textContent='⟳ 正在获取…'}
  miScopeNotice('正在向小米获取音箱列表…','muted');
  try{
    var r=await fetch('/api/xiaomi/speakers');
    var d={};try{d=await r.json()}catch(e){}
    if(stale())return;
    if(r.ok&&d&&d.ok&&Array.isArray(d.devices)){
      var list=miScopeDeviceList(d.devices);
      renderMiScope(list);
      miScopeNotice(list.length?('已从小米获取 '+list.length+' 台音箱。'):'小米账号下没有发现音箱；已保存的选择会标为「当前未发现」。',list.length?'ok':'warn');
    }else if(d&&d.code==='account_changed'){
      /* 后端发现这次刷新拿的是另一个账号的登录态：只提示，保留当前列表与勾选。 */
      miScopeNotice('账号已切换，本次刷新结果已丢弃，请重新刷新获取当前账号的音箱列表。','warn');
    }else if(d&&Array.isArray(d.devices)&&d.devices.length&&!had){
      renderMiScope(miScopeDeviceList(d.devices));
      miScopeNotice('刷新失败，先显示上次缓存的音箱列表。'+(d.msg||''),'warn');
    }else{
      var why=(d&&(d.msg||d.detail))?String(d.msg||d.detail):('HTTP '+r.status);
      miScopeNotice('刷新失败：'+why+'；已保留当前列表与选择。','err');
    }
  }catch(e){
    if(stale())return;
    miScopeNotice('无法连接桥接器，已保留当前列表与选择。','err');
  }finally{
    globalThis.miScopeRefreshDone=(globalThis.miScopeRefreshDone||0)+1;
    if(!stale()){globalThis.miScopeRefreshing=false;if(btn){btn.disabled=false;btn.textContent='↻ 刷新音箱列表'}}
  }
}
function miScopeDeviceList(devices){var out=[];(Array.isArray(devices)?devices:[]).forEach(function(dev){if(!dev||typeof dev!=='object')return;var id=String(dev.deviceID||dev.did||'').trim();if(!id)return;out.push({deviceID:id,name:String(dev.name||'未知音箱'),hardware:String(dev.hardware||dev.model||'')})});return out}
function miScopeNotice(text,kind){var box=document.getElementById('mi-scope-notice');if(!box)return;box.textContent=text||'';box.style.color=kind==='err'?'var(--red)':(kind==='warn'?'var(--orange)':'var(--txt-muted)')}

function miScopeNormIds(raw){var out=[];if(raw==null)return out;if(typeof raw==='string'){raw=raw.split(',');}if(!Array.isArray(raw))return out;raw.forEach(function(v){if(typeof v!=='string')return;var s=v.trim();if(!s)return;if(out.indexOf(s)<0)out.push(s);});return out}
function miScopeSaved(){var mi=(cfg&&cfg.xiaomi)||{};var ids=miScopeNormIds(mi.device_ids);if(mi.device_scope==='all')return{mode:'all',ids:[]};if(mi.device_scope==='selected')return{mode:'selected',ids:ids};var single=String(mi.device_id||mi.device_did||'').trim();if(ids.length)return{mode:'selected',ids:ids};if(single)return{mode:'selected',ids:[single],legacy:true};return{mode:'all',ids:[]}}
function miScopeInit(){if(globalThis.miScopeDraft)return globalThis.miScopeDraft;var s=miScopeSaved();globalThis.miScopeDraft={mode:s.mode,ids:s.ids.slice(),legacy:!!s.legacy};return globalThis.miScopeDraft}
function miScopeReset(){globalThis.miScopeDraft=null}
function miScopeRows(){var d=miScopeInit();var seen={};var rows=[];(globalThis.miScopeDevices||[]).forEach(function(dev){if(!dev||typeof dev!=='object')return;var id=String(dev.deviceID||dev.did||'').trim();if(!id||seen[id])return;seen[id]=1;rows.push({id:id,name:String(dev.name||'未知音箱'),hw:String(dev.hardware||dev.model||''),missing:false})});d.ids.forEach(function(id){if(seen[id])return;seen[id]=1;rows.push({id:id,name:'（当前未发现）',hw:'',missing:true})});return rows}
function setMiScopeMode(mode){if(mode!=='all'&&mode!=='selected')return;var d=miScopeInit();d.mode=mode;d.legacy=false;renderMiScope();miScopeStatus()}
function toggleMiScopeIndex(index,on){var rows=miScopeRows();var row=rows[index];if(!row)return;var d=miScopeInit();if(d.mode!=='selected')return;var i=d.ids.indexOf(row.id);if(on&&i<0)d.ids.push(row.id);if(!on&&i>=0)d.ids.splice(i,1);d.legacy=false;renderMiScope();miScopeStatus()}
function miScopeSelectAll(){var d=miScopeInit();d.mode='selected';d.legacy=false;d.ids=miScopeRows().filter(function(r){return!r.missing}).map(function(r){return r.id});renderMiScope();miScopeStatus()}
function miScopeClearAll(){var d=miScopeInit();d.mode='selected';d.legacy=false;d.ids=[];renderMiScope();miScopeStatus()}
function miScopeCollect(){var d=miScopeInit();if(d.mode==='all')return{ok:true,mode:'all',ids:[]};if(!d.ids.length)return{ok:false,mode:'selected',ids:[],msg:'“仅监听所选”至少要选一台音箱'};return{ok:true,mode:'selected',ids:d.ids.slice()}}
function miScopeDirty(){var s=miScopeSaved();var d=miScopeInit();if(s.mode!==d.mode)return true;if(s.mode==='all')return false;if(s.ids.length!==d.ids.length)return true;for(var i=0;i<s.ids.length;i++){if(d.ids.indexOf(s.ids[i])<0)return true}return false}
function miScopeStatus(){var box=document.getElementById('mi-scope-status');var cnt=document.getElementById('mi-scope-count');var d=miScopeInit();var rows=miScopeRows();var missing=rows.filter(function(r){return r.missing}).length;if(cnt)cnt.textContent='('+(d.mode==='all'?'全部':d.ids.length+' 台')+')';if(!box)return;var text='';if(d.mode==='all'){text='当前监听：全部小爱音箱，下面已全部勾选。要逐台选择，请先切换到「仅监听所选音箱」。新发现的音箱会自动纳入。'}else if(!d.ids.length){text='当前监听：未选择任何音箱，保存会被拒绝。'}else{text='当前监听：已选 '+d.ids.length+' 台。'}if(missing>0)text+=' 其中 '+missing+' 台当前未发现，已保留配置。';if(d.legacy)text+=' 这是旧版单台配置，保存后会转为“仅监听所选”。';text+=miScopeDirty()?' 有未保存的修改。':' 已保存。';box.textContent=text}
function renderMiScope(devices){if(devices!==undefined)globalThis.miScopeDevices=devices||[];var card=document.getElementById('mi-scope-card');var list=document.getElementById('mi-scope-list');if(!card||!list)return;card.style.display='';var d=miScopeInit();var all=document.getElementById('mi-scope-mode-all');var sel=document.getElementById('mi-scope-mode-selected');if(all)all.checked=d.mode==='all';if(sel)sel.checked=d.mode==='selected';var rows=miScopeRows();list.innerHTML=rows.map(function(r,i){var checked=(d.mode==='all'||d.ids.indexOf(r.id)>=0)?' checked':'';var disabled=(d.mode==='all')?' disabled':'';return'<label class="rule-item" style="display:flex;align-items:center;gap:8px;cursor:pointer"><input type="checkbox" class="mi-scope-box" data-index="'+i+'" data-id="'+escAttr(r.id)+'"'+checked+disabled+' onchange="toggleMiScopeIndex('+i+',this.checked)"><span style="color:var(--txt-primary);font-size:14px">'+escHtml(r.name)+'</span><span style="color:var(--txt-muted);font-size:11px">'+escHtml(r.hw)+'</span><span style="color:var(--txt-dim);font-size:10px;font-family:JetBrains Mono,monospace">'+escHtml(r.id.length>12?r.id.substring(0,12)+'...':r.id)+'</span></label>'}).join('');if(!rows.length){list.innerHTML='<div class="entity-empty" style="padding:6px">还没拿到音箱列表：先到仪表盘点「启动」，或点下方「刷新音箱列表」。</div>'}miScopeStatus()}''',
)

replace_exact(
    "save the listening scope with the xiaomi section",
    '''async function saveXiaomi(){const o=cfg.xiaomi||{};cfg.xiaomi={username:gv('mi-username'),password:gv('mi-password'),hardware:gv('mi-hardware'),device_did:gv('mi-did'),tts_reply:document.getElementById('mi-tts').checked,cookie_text:o.cookie_text||''};await saveCfg('xiaomi')}''',
    '''async function saveXiaomi(){var o=cfg.xiaomi||{};var scope=miScopeCollect();if(!scope.ok){showAlert(document.getElementById('mi-scope-status')||document.getElementById('xiaomi-alert'),'err','✗ '+scope.msg);return false}var next={username:gv('mi-username'),password:gv('mi-password'),hardware:gv('mi-hardware'),tts_reply:document.getElementById('mi-tts').checked,cookie_text:o.cookie_text||''};next.device_scope=scope.mode;next.device_ids=(scope.mode==='all')?[]:scope.ids;next.device_id='';next.device_did='';cfg.xiaomi=next;var ok=await saveCfg('xiaomi');if(ok){miScopeReset();renderMiScope();}else{cfg.xiaomi=o;miScopeStatus();var st=document.getElementById('mi-scope-status');if(st)st.textContent='✗ 保存失败，修改仍保留。'+(st.textContent||'');}return ok}''',
)

replace_exact(
    "initialise the listening scope draft from the saved config",
    '''  safeSet('mi-did',mi.device_did||'');safeCheck('mi-tts',mi.tts_reply!==false);''',
    '''  safeSet('mi-did',mi.device_did||'');safeCheck('mi-tts',mi.tts_reply!==false);miScopeReset();''',
)

replace_exact(
    "schedules list shows next run, source, HA-not-loaded and can pause",
    'async function loadSchedules(){const a=document.getElementById(\'schedules-alert\');try{const r=await fetch(\'/api/automations\');const d=await r.json();if(!d.ok){showAlert(a,\'err\',d.msg);return}document.getElementById(\'schedule-count\').textContent=d.count+\'个\';const list=document.getElementById(\'schedule-list\');if(!d.automations.length){list.innerHTML=\'<div class="empty-state">暂无<br><span style="font-size:11px">对小爱说「每天七点半打开热水器」，或点上方「＋ 新建定时任务」</span></div>\';return}list.innerHTML=d.automations.map(s=>{const name=escHtml(s.alias||s.entity_id);const eid=escHtml(s.entity_id);const id=(s.config_id||\'\').trim()||s.entity_id.replace(\'automation.\',\'\');const st=s.state===\'on\';const last=s.last_triggered?new Date(s.last_triggered).toLocaleString(\'zh-CN\'):\'从未\';return\'<div class="rule-item"><div class="device-item"><div class="device-info"><div class="device-name">\'+name+\'</div><div class="device-meta">\'+eid+\'</div><div style="font-size:10px;color:var(--txt-dim);margin-top:2px">上次: \'+last+\'</div></div><div style="display:flex;align-items:center;gap:10px"><span class="schedule-state \'+(st?\'on\':\'off\')+\'">\'+(st?\'启用\':\'禁用\')+\'</span><button class="rule-del" onclick="deleteSchedule(\\\'\'+escAttr(id)+\'\\\')">✕</button></div></div></div>\'}).join(\'\')}catch(e){showAlert(a,\'err\',\'加载失败: \'+e.message)}}\n',
    "async function toggleSchedule(id,enabled){\n  const a=document.getElementById('schedules-alert');\n  try{\n    const r=await fetch('/api/automations/'+encodeURIComponent(id)+'/toggle',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({enabled:enabled===true||enabled==='true'})});\n    const d=await r.json().catch(function(){return {}});\n    if(d&&d.ok){showAlert(a,'ok',d.msg||'已切换');loadSchedules()}\n    else{showAlert(a,'err',(d&&d.detail)||'切换失败')}\n  }catch(e){showAlert(a,'err','切换失败: '+e.message)}\n}\n",
)

# ════════════════ 定时任务 v2：房间筛选 + 一次性任务 + 编辑 ════════════════
# 这里追加的是「覆盖层」：同名函数在 script 末尾重新声明，后声明者生效。
# 这样不用改动上游内联 HTML 里的大段函数，避免把字符串字面量切断。
replace_exact(
    "schedules form: edit banner and title id",
    '''      <div id="schedule-form" style="display:none;margin:12px 0;padding:14px;background:var(--page-bg);border:1px solid var(--border-default);border-radius:var(--r-md)">
        <div style="font-size:14px;font-weight:600;color:var(--txt-primary);margin-bottom:10px">新建定时任务</div>''',
    '''      <div id="schedule-form" style="display:none;margin:12px 0;padding:14px;background:var(--page-bg);border:1px solid var(--border-default);border-radius:var(--r-md)">
        <div id="sch-edit-banner" style="display:none;margin-bottom:10px;padding:8px 10px;background:var(--card-bg);border:1px solid var(--border-default);border-radius:var(--r-md);font-size:12px;color:var(--txt-primary)">正在修改：<span id="sch-edit-name"></span> <button class="btn" style="margin-left:8px;padding:2px 8px" onclick="cancelScheduleEdit()">取消修改</button></div>
        <div id="sch-form-title" style="font-size:14px;font-weight:600;color:var(--txt-primary);margin-bottom:10px">新建定时任务</div>''',
)

replace_exact(
    "schedules form: room filter above the device picker",
    '''        <div class="field"><label>选择设备</label>
          <input id="sch-search" placeholder="搜索设备名称…" oninput="scheduleDeviceFilter()" style="margin-bottom:6px">
          <select id="sch-device" onchange="scheduleDeviceChanged()"><option value="">正在读取设备…</option></select>''',
    '''        <div class="field"><label>选择设备</label>
          <div class="form-grid" style="margin-bottom:6px">
            <select id="sch-area" onchange="scheduleDeviceFilter()"><option value="">全部房间</option></select>
            <input id="sch-search" placeholder="搜索设备名称…" oninput="scheduleDeviceFilter()">
          </div>
          <select id="sch-device" onchange="scheduleDeviceChanged()"><option value="">正在读取设备…</option></select>''',
)

replace_exact(
    "schedules form: one-shot repeat option and date field",
    '''          <div class="field"><label>重复方式</label><select id="sch-days" onchange="scheduleDaysChanged()"><option value="daily">每天</option><option value="weekdays">工作日</option><option value="weekends">周末</option><option value="custom">自定义星期</option></select></div>
        </div>''',
    '''          <div class="field"><label for="sch-days">重复方式</label><select id="sch-days" onchange="scheduleDaysChanged()"><option value="daily">每天</option><option value="weekdays">周一至周五</option><option value="weekends">周末</option><option value="custom">自定义星期</option><option value="once">仅一次（指定日期）</option></select></div>
          <div class="field" id="sch-date-wrap" style="display:none"><label>执行日期</label><input type="date" id="sch-date" onchange="schedulePreview()"></div>
        </div>''',
)

replace_exact(
    "schedules page v2 overrides (areas, one-shot, edit)",
    "\ninit();",
    r'''
// ════════════════ 定时任务 v2：房间筛选 / 一次性任务 / 编辑 ════════════════
// 同名函数在脚本末尾重新声明：后声明者生效（不改上游内联 HTML 的大段函数）。
var scheduleItems = [];
var scheduleEditId = '';
var scheduleContextDevice = '';
var scheduleDevices = [];
var scheduleDeviceLoad = null;
var scheduleListError = false;
var scheduleListGeneration = 0;
var scheduleDraftGeneration = 0;
var scheduleClock = null;
var haAreas = null;

function scheduleEl(id){return document.getElementById(id);}
function scheduleValue(id){return String(scheduleEl(id).value||'').trim();}
function scheduleTargetIds(value){
  return (Array.isArray(value)?value:String(value||'').split(',')).map(function(id){return String(id).trim();}).filter(Boolean);
}
function isScheduleDevice(device){
  return !!device.entity_id&&Object.prototype.hasOwnProperty.call(SCHEDULE_ACTIONS,device.domain||device.entity_id.split('.')[0]);
}
function loadScheduleDevices(){
  if(scheduleDeviceLoad)return scheduleDeviceLoad;
  scheduleDeviceLoad=fetch('/api/devices').then(async function(r){
    const d=await r.json();
    if(r.ok&&d.ok&&Array.isArray(d.devices))scheduleDevices=d.devices;
  }).catch(function(){}).finally(function(){scheduleDeviceLoad=null;});
  return scheduleDeviceLoad;
}
function scheduleDeviceName(id){
  const dev=scheduleDevices.find(function(d){return d.entity_id===id;});
  return (dev&&dev.name)||id;
}
function openDeviceSchedules(id){
  scheduleContextDevice=id;
  if(!scheduleEl('sch-create').disabled)closeScheduleForm();
  showPage('schedules');
}
function setScheduleDevice(id){
  scheduleContextDevice=id;
  renderSchedules();
}

function scheduleAreaValue(){
  var sel=document.getElementById('sch-area');
  return sel?String(sel.value||''):'';
}

function loadHaAreas(){
  if(haAreas!==null)return Promise.resolve(haAreas);
  return fetch('/api/ha/areas').then(function(r){return r.json()}).then(function(d){
    var sel=document.getElementById('sch-area');
    if(d&&d.ok&&d.supported&&Array.isArray(d.areas)&&d.areas.length){
      haAreas=d.areas;
      if(sel){
        sel.innerHTML='<option value="">全部房间</option>'+d.areas.map(function(a){
          return '<option value="'+escAttr(a.id)+'">'+escHtml(a.name)+'（'+((a.entities||[]).length)+'）</option>';
        }).join('');
        sel.style.display='';
      }
    }else{
      haAreas=[];
      if(sel)sel.style.display='none';
    }
    return haAreas;
  }).catch(function(){
    haAreas=[];
    var sel=document.getElementById('sch-area');
    if(sel)sel.style.display='none';
    return haAreas;
  });
}

function scheduleDeviceList(){
  var rows=scheduleDevices.filter(isScheduleDevice);
  var area=scheduleAreaValue();
  if(area&&haAreas&&haAreas.length){
    var allowed={};
    haAreas.forEach(function(a){
      if(a.id===area)(a.entities||[]).forEach(function(entity){allowed[String(entity)]=1;});
    });
    rows=rows.filter(function(d){return allowed[String((d&&d.entity_id)||'')];});
  }
  return rows;
}

function scheduleDaysText(days){
  if(days==='once')return '仅一次';
  if(days==='daily')return '每天';
  if(days==='weekdays')return '周一至周五';
  if(days==='weekends')return '周末';
  var map={'1':'一','2':'二','3':'三','4':'四','5':'五','6':'六','7':'日'};
  var parts=String(days||'').split(',').map(function(x){return String(x).trim();}).filter(Boolean);
  if(!parts.length)return '自定义星期';
  return '每周'+parts.map(function(x){return map[x]||x;}).join('、');
}

function scheduleDaysChanged(){
  var sel=document.getElementById('sch-days');
  var wrap=document.getElementById('sch-days-custom-wrap');
  var dateWrap=document.getElementById('sch-date-wrap');
  if(!sel)return;
  var calendar=scheduleKind()!=='countdown';
  var once=calendar&&sel.value==='once';
  if(wrap)wrap.style.display=calendar&&sel.value==='custom'?'block':'none';
  if(dateWrap)dateWrap.style.display=once?'block':'none';
  if(calendar&&sel.value==='custom')scheduleRenderWeekdays();
  if(once){
    var d=document.getElementById('sch-date');
    if(d&&!d.value){
      var t=new Date(Date.now()+86400000);
      d.value=t.getFullYear()+'-'+('0'+(t.getMonth()+1)).slice(-2)+'-'+('0'+t.getDate()).slice(-2);
    }
  }
  schedulePreview();
}

function schedulePreview(){
  var box=document.getElementById('sch-preview');if(!box)return;
  var dev=scheduleSelectedDevice();
  var timeEl=document.getElementById('sch-time');
  var time=timeEl?String(timeEl.value||''):'';
  var days=scheduleDaysValue();
  const kind=scheduleKind();
  if(kind==='window'){
    box.textContent=!dev?'先选择设备':!scheduleCanWindow(dev)?'开关时段要求所有设备同时支持打开和关闭':scheduleDaysText(days)+' '+scheduleWindowLabel(time,scheduleValue('sch-end-time'))+'「'+dev.name+'」';
    return;
  }
  const advanced=scheduleAdvancedOpen();
  if(!dev&&!advanced){box.textContent='先选择设备';return;}
  if(!advanced&&!dev.actions.length){box.textContent='所选设备没有共同操作，请分组创建任务';return;}
  const service=scheduleCurrentService();
  const picked=dev&&dev.actions.find(function(a){return a[0]===service;});
  const action=advanced?scheduleValue('sch-domain')+'.'+scheduleValue('sch-service'):(picked?picked[1]:service);
  const target=advanced?scheduleValue('sch-entity'):dev.name;
  if(kind==='countdown'){
    box.textContent=(scheduleValue('sch-duration')||'—')+' 分钟后，'+action+'「'+target+'」';
    return;
  }
  var when=time;
  if(days==='once'){
    var dateEl=document.getElementById('sch-date');
    when=((dateEl&&String(dateEl.value||''))||'未选日期')+' '+(time||'--:--');
  }
  box.textContent=scheduleDaysText(days)+' '+(when||'--:--')+'，'+action+'「'+target+'」';
}

function scheduleKind(){return scheduleValue('sch-kind');}
function scheduleKindChanged(){
  const kind=scheduleKind(),windowMode=kind==='window',countdown=kind==='countdown';
  scheduleEl('sch-clock-fields').style.display=countdown?'none':'';
  scheduleEl('sch-duration-wrap').style.display=countdown?'':'none';
  scheduleEl('sch-countdown-edit').style.display=countdown&&scheduleEditId?'':'none';
  scheduleEl('sch-action-field').style.display=windowMode?'none':'';
  scheduleEl('sch-window-hint').style.display=windowMode?'':'none';
  scheduleEl('sch-end-wrap').style.display=windowMode?'':'none';
  scheduleEl('sch-time-label').textContent=windowMode?'打开时间（24 小时制）':'执行时间（24 小时制）';
  scheduleEl('sch-days').querySelector('[value="once"]').disabled=windowMode;
  if(windowMode&&scheduleValue('sch-days')==='once')scheduleEl('sch-days').value='daily';
  const advanced=scheduleEl('sch-advanced');
  if(windowMode)advanced.open=false;
  advanced.style.display=windowMode?'none':'';
  scheduleDaysChanged();
}
function scheduleClockSeconds(time){
  if(!/^\d{1,2}:\d{2}(:\d{2})?$/.test(time))return NaN;
  const parts=time.split(':').map(Number);
  return parts[0]*3600+parts[1]*60+(parts[2]||0);
}
function scheduleWindowLabel(time,end){
  return (time||'--:--')+' 打开 → '+(scheduleClockSeconds(end)<scheduleClockSeconds(time)?'次日 ':'')+(end||'--:--')+' 关闭';
}
function scheduleCanWindow(dev){
  return dev&&['turn_on','turn_off'].every(function(service){return dev.actions.some(function(a){return a[0]===service;});});
}

function scheduleValidate(){
  try{schedulePayload();return '';}catch(e){return e.message;}
}

function closeScheduleForm(){
  ++scheduleDraftGeneration;
  scheduleEditId='';
  scheduleEl('schedule-form').style.display='none';
}
function cancelScheduleEdit(){if(!scheduleEl('sch-create').disabled)closeScheduleForm();}
function scheduleFormToggle(){
  if(scheduleEl('sch-create').disabled)return;
  if(scheduleEl('schedule-form').style.display==='none')return openScheduleForm();
  closeScheduleForm();
}
function scheduleRepeat(item){
  const wd=Array.isArray(item.weekdays)?item.weekdays:[];
  if(item.once)return 'once';
  if(!wd.length)return 'daily';
  if(wd.join(',')==='mon,tue,wed,thu,fri')return 'weekdays';
  if(wd.join(',')==='sat,sun')return 'weekends';
  const map={mon:1,tue:2,wed:3,thu:4,fri:5,sat:6,sun:7};
  return wd.map(function(day){return map[day]||day;}).join(',');
}
function scheduleItemKind(item){return item.kind==='window'||item.kind==='countdown'?item.kind:'point';}
function scheduleInputTime(value){return String(value||'').replace(/^(\d{2}:\d{2}):00$/,'$1');}
function openScheduleForm(item){
  const generation=++scheduleDraftGeneration;
  const kind=item?scheduleItemKind(item):'point';
  scheduleEditId=item?scheduleConfigId(item):'';
  scheduleDeviceIds=item?scheduleTargetIds(item.entity):(scheduleContextDevice?[scheduleContextDevice]:[]);
  const repeat=item&&kind!=='countdown'?scheduleRepeat(item):'daily';
  scheduleDaysDraft=/^\d/.test(repeat)?repeat.split(','):[];
  scheduleSyncWeekdayValue();
  const fields={'sch-area':'','sch-search':'','sch-kind':kind,'sch-time':item?scheduleInputTime(item.time):'07:30',
    'sch-end-time':item?scheduleInputTime(item.end_time):'','sch-duration':'','sch-days':scheduleDaysDraft.length?'custom':repeat,
    'sch-date':item&&item.once_at?String(item.once_at).slice(0,10):'',
    'sch-domain':item&&item.domain||'light','sch-service':item&&item.service||'turn_on',
    'sch-entity':scheduleDeviceIds.join(','),'sch-data':item&&item.data&&Object.keys(item.data).length?JSON.stringify(item.data):''};
  Object.keys(fields).forEach(function(id){scheduleEl(id).value=fields[id];});
  scheduleEl('sch-edit-banner').style.display=item?'':'none';
  scheduleEl('sch-edit-name').textContent=item?(item.alias||scheduleEditId):'';
  scheduleEl('sch-form-title').textContent=item?'修改定时任务':'新建定时任务';
  scheduleEl('sch-create').textContent=item?'✓ 保存修改':'✓ 创建';
  scheduleEl('sch-status').textContent='';
  scheduleEl('sch-action-wrap').setAttribute('data-service',item&&item.service||'');
  scheduleEl('sch-advanced').open=false;
  scheduleEl('schedule-form').style.display='block';
  scheduleDeviceChanged();
  scheduleKindChanged();
  const button=scheduleEl('sch-create');
  button.disabled=true;
  return Promise.all([loadHaServices(),loadHaAreas(),loadScheduleDevices()]).then(function(){
    if(generation!==scheduleDraftGeneration)return;
    button.disabled=false;
    scheduleDeviceChanged();
    if(item&&kind!=='window'){
      const dev=scheduleSelectedDevice();
      scheduleEl('sch-advanced').open=!dev||!dev.actions.some(function(a){return a[0]===item.service;})||dev.domain!==item.domain;
      scheduleActionChanged(item.service);
    }
    scheduleKindChanged();
    scheduleEl('schedule-form').scrollIntoView({block:'nearest'});
  });
}

function editSchedule(id){
  if(scheduleEl('sch-create').disabled)return;
  const item=scheduleItems.find(function(s){return scheduleConfigId(s)===String(id);});
  if(item)return openScheduleForm(item);
}

function schedulePayload(){
  const kind=scheduleKind(),dev=scheduleSelectedDevice(),advanced=scheduleAdvancedOpen()&&kind!=='window';
  if(!advanced&&!dev)throw new Error('请先选择设备');
  if(kind==='window'&&!scheduleCanWindow(dev))throw new Error('开关时段要求所有设备同时支持打开和关闭');
  if(!advanced&&!dev.actions.length)throw new Error('所选设备没有共同操作，请分组创建任务');
  const domain=advanced?scheduleValue('sch-domain'):dev.domain;
  const service=kind==='window'?'turn_on':advanced?scheduleValue('sch-service'):scheduleCurrentService();
  const entity=advanced?scheduleValue('sch-entity'):dev.entity_ids.length===1?dev.entity_ids[0]:dev.entity_ids;
  if(!domain||!service)throw new Error(advanced?'高级模式需要填写 domain 和 service':'请选择执行操作');
  if(!entity&&Object.prototype.hasOwnProperty.call(SCHEDULE_ACTIONS,domain))throw new Error('这个服务必须填写实体 entity_id');
  const payload={kind:kind,domain:domain,service:service,entity_id:entity};
  if(kind!=='window'){
    const raw=scheduleValue('sch-data');let extra={};
    if(raw){try{extra=JSON.parse(raw);}catch(e){throw new Error('服务参数不是合法 JSON');}}
    if(!extra||typeof extra!=='object'||Array.isArray(extra))throw new Error('服务参数必须是一个 JSON 对象');
    payload.data=extra;
  }
  if(kind==='countdown'){
    const raw=scheduleValue('sch-duration'),minutes=Number(raw);
    if(!/^\d+$/.test(raw)||minutes<1||minutes>10080)throw new Error('倒计时请输入 1–10080 之间的整数分钟');
    payload.duration_minutes=minutes;
    return payload;
  }
  const time=scheduleValue('sch-time'),days=scheduleDaysValue();
  if(!Number.isFinite(scheduleClockSeconds(time)))throw new Error('时间格式无效，请用 HH:MM（24 小时制）');
  if(!days||days==='custom')throw new Error('自定义重复必须填写星期');
  payload.time=time;
  payload.days=days;
  if(kind==='window'){
    const end=scheduleValue('sch-end-time');
    if(!Number.isFinite(scheduleClockSeconds(end)))throw new Error('请选择关闭时间');
    if(scheduleClockSeconds(time)===scheduleClockSeconds(end))throw new Error('打开时间和关闭时间不能相同');
    if(days==='once')throw new Error('开关时段需要选择重复方式');
    payload.end_time=end;
  }else{
    payload.once=days==='once';
    if(payload.once){
      const date=scheduleValue('sch-date');
      if(!/^\d{4}-\d{2}-\d{2}$/.test(date))throw new Error('一次性任务需要选择日期');
      payload.days='daily';payload.date=date;
    }
  }
  return payload;
}

async function createSchedule(){
  const a=document.getElementById('schedules-alert');
  const st=document.getElementById('sch-status');
  const btn=document.getElementById('sch-create');
  if(btn.disabled)return;
  let payload;
  try{payload=schedulePayload();}catch(e){showAlert(a,'err','✗ '+e.message);st.textContent='✗ '+e.message;return;}
  const editing=scheduleEditId;
  if(btn)btn.disabled=true;if(st)st.textContent=editing?'⟳ 正在保存...':'⟳ 正在创建...';
  try{
    const url=editing?('/api/automations/'+encodeURIComponent(editing)):'/api/automations';
    const r=await fetch(url,{method:editing?'PUT':'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
    if(r.status===504){const d=await r.json().catch(function(){return {};});st.textContent='';showAlert(a,'warn','⚠ '+(d&&d.detail||'结果待确认，请先去 HA 核对，不要直接重复提交'));return;}
    const d=await readScheduleResponse(r);
    if(!r.ok||!d.ok)throw new Error(d.detail||d.msg||('HTTP '+r.status));
    if(st)st.textContent='';
    showAlert(a,d.reloaded===false?'warn':'ok',(d.reloaded===false?'⚠ ':'✓ ')+(d.msg||(editing?'已保存修改':'已创建定时任务')));
    closeScheduleForm();
    loadSchedules();
  }catch(e){if(st)st.textContent='✗ '+e.message;showAlert(a,'err','✗ '+(editing?'保存失败':'创建失败')+': '+e.message);}
  finally{if(btn)btn.disabled=false;}
}

async function readScheduleResponse(r){
  let d;
  try{d=await r.json()}catch(e){
    throw new Error((r.status>=500?'服务内部错误':'服务响应格式异常')+'（HTTP '+r.status+'），请查看加载项日志');
  }
  if(!d||typeof d!=='object'||Array.isArray(d))throw new Error('服务响应格式异常（HTTP '+r.status+'），请查看加载项日志');
  return d;
}
async function cleanupSchedules(){
  const a=document.getElementById('schedules-alert');
  try{
    const r=await fetch('/api/automations/cleanup',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});
    const d=await readScheduleResponse(r);
    if(!r.ok||!d.ok)throw new Error(d.detail||d.msg||'清理失败');
    showAlert(a,d.registry_pending?'warn':'ok',d.registry_pending?d.msg:('已清理 '+d.removed+' 个已完成任务'));
    await loadSchedules();
  }catch(e){showAlert(a,'err','清理失败: '+e.message);}
}

function scheduleConfigId(item){return String(item.config_id||'').trim()||String(item.entity_id||'').replace(/^automation\./,'');}
function stopScheduleClock(){
  if(scheduleClock!==null){clearInterval(scheduleClock);scheduleClock=null;}
}
function updateScheduleClock(){
  const now=Date.now();
  scheduleEl('schedule-list').querySelectorAll('[data-deadline]').forEach(function(el){
    const deadline=Date.parse(el.dataset.deadline);
    if(!Number.isFinite(deadline)){el.textContent='剩余时间未知';return;}
    const seconds=Math.ceil((deadline-now)/1000);
    if(seconds<=0){el.textContent='已到期，刷新核对执行结果';return;}
    const two=function(n){return String(n).padStart(2,'0');};
    el.textContent='剩余 '+two(Math.floor(seconds/3600))+':'+two(Math.floor(seconds/60)%60)+':'+two(seconds%60);
  });
}
function renderSchedules(){
  stopScheduleClock();
  const list=scheduleEl('schedule-list'),count=scheduleEl('schedule-count'),filter=scheduleEl('schedule-device-filter');
  const entities=new Set(scheduleDevices.filter(isScheduleDevice).map(function(d){return d.entity_id;}));
  scheduleItems.forEach(function(item){scheduleTargetIds(item.entity).forEach(function(id){entities.add(id);});});
  if(scheduleContextDevice)entities.add(scheduleContextDevice);
  filter.innerHTML='<option value="">全部设备</option>'+[...entities].sort(function(a,b){return scheduleDeviceName(a).localeCompare(scheduleDeviceName(b),'zh-CN');}).map(function(id){return '<option value="'+escHtml(id)+'">'+escHtml(scheduleDeviceName(id))+'</option>';}).join('');
  filter.value=scheduleContextDevice;
  if(scheduleListError){
    list.innerHTML='<div class="empty-state">任务状态暂时未知，请稍后刷新重试</div>';
    count.textContent='状态未知';
    return;
  }
  const visible=scheduleContextDevice?scheduleItems.filter(function(item){return scheduleTargetIds(item.entity).includes(scheduleContextDevice);}):scheduleItems;
  count.textContent=visible.length+'个';
  if(!visible.length){
    list.innerHTML=scheduleContextDevice?'<div class="empty-state">此设备暂无定时任务</div>':'<div class="empty-state">暂无定时任务，可点「＋ 新建定时任务」或用语音创建</div>';
    return;
  }
  list.innerHTML=visible.map(function(s){
      const name=escHtml(s.alias||s.entity_id||'（未命名任务）');
      const eid=escHtml(s.entity_id||'');
      const id=escHtml(scheduleConfigId(s));
      const on=s.state==='on';
      const last=s.last_triggered?new Date(s.last_triggered).toLocaleString('zh-CN'):'从未';
      const next=s.next_run?escHtml(s.next_run):'—';
      const missing=s.status==='not_loaded';
      const done=s.status==='done';
      const expired=s.status==='expired';
      const unconfirmed=s.status==='unconfirmed';
      const src=s.source==='voice'?'语音':(s.source==='form'?'面板':'');
      const kind=scheduleItemKind(s);
      const countdown=kind==='countdown',windowMode=kind==='window';
      const active=on&&!missing&&!done&&!expired&&!unconfirmed;
      const onceTag=!countdown&&s.once?' · 一次性':'';
      const label=done?'已完成':unconfirmed?'待核对':expired?'已过期':on?'启用':windowMode?'暂停':'禁用';
      const badge=missing?'<span class="schedule-state off" style="margin-left:6px">HA 未加载</span>':(unconfirmed?'<span class="schedule-state off" style="margin-left:6px">执行记录接近计划时刻，需核对</span>':(expired?'<span class="schedule-state off" style="margin-left:6px">已过期未执行</span>':''));
      const pause=(!id||countdown||missing||done||expired||unconfirmed)?'':'<button class="rule-del" title="暂停/启用" data-id="'+id+'" data-on="'+(on?'false':'true')+'" onclick="toggleSchedule(this.dataset.id,this.dataset.on)">'+(on?'⏸':'▶')+'</button>';
      const edit=(!id||done||(!s.time&&!countdown))?'':'<button class="rule-del" title="修改任务" data-id="'+id+'" onclick="editSchedule(this.dataset.id)">✎</button>';
      const cancel=countdown&&!done&&!expired&&!unconfirmed;
      const deleteLabel=cancel?'取消倒计时':windowMode?'删除开关时段':'删除';
      const remove=id?'<button class="rule-del" title="'+deleteLabel+'" data-id="'+id+'" data-label="'+deleteLabel+'" onclick="deleteSchedule(this.dataset.id,this.dataset.label)">'+(cancel?deleteLabel:'✕')+'</button>':'';
      const targets=scheduleTargetIds(s.entity).map(scheduleDeviceName).join('、');
      const summary=windowMode?'开关时段 · '+scheduleDaysText(scheduleRepeat(s))+' · '+scheduleWindowLabel(s.time,s.end_time):countdown?'倒计时'+(s.duration_minutes?' · '+s.duration_minutes+' 分钟':''):'';
      const remaining=countdown&&active?'<span data-deadline="'+escHtml(s.deadline||'')+'"></span>':'';
      return '<div class="rule-item"><div class="device-item"><div class="device-info">'
        +'<div class="device-name">'+name+badge+'</div>'
        +'<div class="device-meta">'+(eid||'（配置已写入，HA 尚未加载）')+'</div>'
        +(summary||targets?'<div class="device-meta">'+escHtml([summary,targets].filter(Boolean).join(' · '))+' '+remaining+'</div>':'')
        +'<div style="font-size:10px;color:var(--txt-dim);margin-top:2px">下次: '+next+' · 上次: '+last+(src?' · 来源: '+src:'')+onceTag+'</div>'
        +'</div><div style="display:flex;align-items:center;gap:10px">'
        +'<span class="schedule-state '+(active?'on':'off')+'">'+label+'</span>'+pause+edit+remove
        +'</div></div></div>';
  }).join('');
  if(scheduleEl('page-schedules').classList.contains('active')&&list.querySelector('[data-deadline]')){
    updateScheduleClock();
    scheduleClock=setInterval(updateScheduleClock,1000);
  }
}

async function loadSchedules(){
  const generation=++scheduleListGeneration;
  const a=scheduleEl('schedules-alert');
  const devices=loadScheduleDevices();
  try{
    const r=await fetch('/api/automations');
    const d=await readScheduleResponse(r);
    if(!r.ok||!d.ok||!Array.isArray(d.automations))throw new Error(d.detail||d.msg||'读取任务状态失败');
    if(generation!==scheduleListGeneration)return;
    if(scheduleListError&&a.textContent.startsWith('加载失败:'))a.classList.remove('show');
    scheduleListError=false;
    scheduleItems=d.automations;
  }catch(e){
    if(generation!==scheduleListGeneration)return;
    scheduleListError=true;
    scheduleItems=[];
    showAlert(a,'err','加载失败: '+e.message);
  }
  renderSchedules();
  await devices;
  if(generation===scheduleListGeneration)renderSchedules();
}

init();''',
)

replace_exact(
    "schedule targets use a persistent checkbox list",
    '<select id="sch-device" onchange="scheduleDeviceChanged()"><option value="">正在读取设备…</option></select>',
    '<div style="display:flex;gap:8px;margin-bottom:6px"><button type="button" class="btn" onclick="scheduleSelectVisible()">全选当前结果</button><button type="button" class="btn" onclick="scheduleClearDevices()">清空已选</button></div>'
    '<div id="sch-device" style="max-height:200px;overflow:auto;border:1px solid var(--border-default);border-radius:6px">正在读取设备…</div>'
    '<div id="sch-device-selected" style="font-size:12px;color:var(--txt-secondary);margin-top:6px"></div>',
)

# ════════════════ 浏览器代签：绕开「服务器换票被小米拒绝」（1.0.19） ════════════════
replace_exact(
    "xiaomi login: browser-signed ticket handler",
    "async function qrLogin(){",
    r"""// ═══════════ 浏览器代签：绕开「服务器换票被小米拒绝」 (1.0.19) ═══════════
async function verifyCookieTicket(){
  const alertBox=otpEl('xiaomi-alert');
  const box=otpEl('mi-ticket-text');
  const text=String((box&&box.value)||'').trim();
  const detailBox=otpEl('mi-ticket-detail');
  const btn=otpEl('mi-ticket-submit');
  if(detailBox){detailBox.style.display='none';detailBox.textContent='';}
  if(!text){
    otpText('mi-ticket-status','✗ 先粘贴浏览器返回的整段内容');
    showAlert(alertBox,'err','✗ 先粘贴浏览器返回的整段内容');
    return;
  }
  otpText('mi-ticket-status','⟳ 正在校验票据...');
  if(btn)btn.disabled=true;
  try{
    const r=await fetch('/api/test/xiaomi/cookie-ticket',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:text})});
    const d=await r.json();
    if(d&&d.ok){
      if(box)box.value='';
      otpText('mi-ticket-status','');
      otpReset();
      showAlert(alertBox,'ok','✓ '+(d.msg||'代签登录成功'));
      if(d.devices&&d.devices.length>0)renderDeviceList(d.devices);
      return;
    }
    const why=(d&&d.msg)||'代签失败';
    otpText('mi-ticket-status','✗ '+why);
    showAlert(alertBox,'err','✗ '+why);
    if(detailBox&&d&&d.detail){detailBox.style.display='block';detailBox.textContent=JSON.stringify(d.detail,null,2);}
  }catch(e){
    otpText('mi-ticket-status','✗ '+e.message);
    showAlert(alertBox,'err','✗ '+e.message);
  }finally{
    if(btn)btn.disabled=false;
  }
}
async function qrLogin(){""",
)

# ──────────────── 自动续期异常要在面板上可见 ────────────────
# bridge_state["renewal"] 一直只写不读：文档承诺「面板提示自动续期异常」，
# 实际只有日志里有。小米拒绝凭据时这条比 error 更该被看到。
replace_exact(
    "show the renewal warning on the dashboard",
    """  if(s.error){showAlert(a,'err','✗ '+s.error)}else{a.classList.remove('show')}
""",
    """  if(s.error){showAlert(a,'err','✗ '+s.error)}
  else if(s.renewal){showAlert(a,'warn','⚠ '+s.renewal)}
  else{a.classList.remove('show')}
""",
)

replace_exact(
    "offer explicit local AI mode",
    '<option value="custom">自定义</option></select></div>\n            <div class="field" id="ai-base-field">',
    '<option value="local">本地 AI（局域网）</option><option value="custom">自定义</option></select></div>\n            <div class="field" id="ai-base-field">',
)
replace_exact(
    "AI connection status and on-demand probe",
    '<div style="font-size:12px;color:var(--txt-muted);margin-bottom:10px">开启后未匹配指令由 AI 解析</div>',
    '''<div style="font-size:12px;color:var(--txt-muted);margin-bottom:10px">开启后未匹配指令由 AI 解析</div>
          <div id="ai-connection-status" role="status" aria-live="polite" class="alert warn show">正在读取 AI 配置…</div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px">
            <button id="ai-check-btn" class="btn" type="button" onclick="checkAIConnection()">检测当前连接</button>
            <button id="ai-discover-btn" class="btn" type="button" onclick="discoverAIModels()">自动检测局域网模型</button>
          </div>
          <div id="ai-discover-results" style="display:flex;flex-direction:column;gap:6px"></div>''',
)
replace_exact(
    "populate the AI form without overwriting saved model names",
    '''  const oai=cfg.openai||{};safeSet('adv-ai-key',oai.api_key||'');safeSet('adv-ai-model',oai.model||'gpt-4o-mini');
  const base=oai.api_base||'https://api.openai.com';safeSet('adv-ai-base',base);
  const sel=document.getElementById('adv-ai-provider');const known={'https://api.openai.com':0,'https://api.deepseek.com':1,'https://api.siliconflow.cn':2};
  sel.selectedIndex=known[base]!==undefined?known[base]:3;
  if(sel.selectedIndex>=3)document.getElementById('adv-ai-base').value=base;
  safeCheck('adv-ai-mode',cfg.ai_mode||false);toggleAISettings();onProviderChange();''',
    '''  const oai=cfg.openai||{};
  const base=oai.api_base??(oai.local?'':'https://api.openai.com');
  const sel=document.getElementById('adv-ai-provider');
  sel.value=oai.local?'local':(Array.from(sel.options).some(o=>o.value===base&&o.value!=='local')?base:'custom');
  safeSet('adv-ai-base',base);safeSet('adv-ai-key',oai.api_key||'');
  safeSet('adv-ai-model',oai.model||(oai.local?'':'gpt-4o-mini'));
  safeCheck('adv-ai-mode',cfg.ai_mode||false);toggleAISettings();onProviderChange(false);
  showSavedAIState(!!cfg.ai_mode);''',
)
replace_exact(
    "AI form and status presentation",
    "function onProviderChange(){const sel=document.getElementById('adv-ai-provider');const bf=document.getElementById('ai-base-field');const bi=document.getElementById('adv-ai-base');const mi=document.getElementById('adv-ai-model');const def={'https://api.openai.com':'gpt-4o-mini','https://api.deepseek.com':'deepseek-chat','https://api.siliconflow.cn':'deepseek-ai/DeepSeek-V3'};if(sel.value==='custom'){bf.style.display=''}else{bf.style.display='none';bi.value=sel.value;if(def[sel.value])mi.value=def[sel.value]}}",
    '''function onProviderChange(change=true){
  const provider=gv('adv-ai-provider');
  const local=provider==='local';
  const custom=provider==='custom';
  const base=document.getElementById('adv-ai-base');
  const key=document.getElementById('adv-ai-key');
  document.getElementById('ai-base-field').style.display=local||custom?'':'none';
  base.placeholder=local?'http://192.168.x.x:8080/v1':'https://example.com/v1';
  key.placeholder=local?'可留空；服务要求鉴权时填写':'API Key';
  if(!change)return;
  const defaults={'https://api.openai.com':'gpt-4o-mini','https://api.deepseek.com':'deepseek-chat','https://api.siliconflow.cn':'deepseek-ai/DeepSeek-V3',local:'local'};
  if(!local&&!custom)base.value=provider;
  if(local)base.value=(cfg.openai?.local&&cfg.openai.api_base)||'';
  if(defaults[provider])safeSet('adv-ai-model',defaults[provider]);
  key.value='';
}
function showSavedAIState(enabled){
  ++aiProbeGeneration;
  showAlert(document.getElementById('ai-connection-status'),'warn',enabled?'AI 托管已启用，连接尚未检测':'AI 托管未开启');
  document.getElementById('ai-check-btn').disabled=!enabled;
}
let aiProbeGeneration=0;
function formAiSettings(){
  const provider=gv('adv-ai-provider');
  const local=provider==='local';
  const custom=provider==='custom';
  return {local:local,api_base:local||custom?gv('adv-ai-base'):provider,
          model:gv('adv-ai-model'),api_key:gv('adv-ai-key')};
}
async function discoverAIModels(){
  const box=document.getElementById('ai-connection-status');
  const list=document.getElementById('ai-discover-results');
  const button=document.getElementById('ai-discover-btn');
  button.disabled=true;
  list.innerHTML='';
  showAlert(box,'warn','正在扫描局域网内的 OpenAI 兼容服务，最多十几秒…');
  try{
    const r=await fetch('/api/ai/discover',{method:'POST'});
    if(!r.ok)throw Error();
    const d=await r.json();
    if(!d.ok){showAlert(box,'err',d.msg||'扫描失败');return;}
    if(!d.found.length){
      showAlert(box,'err','没有发现可用的模型服务（扫描了 '+d.hosts+' 个地址，用时 '+d.seconds+' 秒）');
      return;
    }
    showAlert(box,'ok','发现 '+d.found.length+' 个模型服务，点一项自动填入');
    d.found.forEach(function(item){
      const btn=document.createElement('button');
      btn.type='button';
      btn.className='btn';
      btn.textContent=item.base_url+' · '+item.models.join(', ');
      btn.onclick=function(){applyDiscovered(item);};
      list.appendChild(btn);
    });
  }catch(e){showAlert(box,'err','扫描请求失败，请查看加载项日志');}
  finally{button.disabled=false;}
}
function applyDiscovered(item){
  document.getElementById('adv-ai-provider').value='local';
  onProviderChange(false);
  safeSet('adv-ai-base',item.base_url);
  safeSet('adv-ai-model',item.models[0]);
  safeCheck('adv-ai-mode',true);
  toggleAISettings();
  showAlert(document.getElementById('ai-connection-status'),'ok',
    '已填入 '+item.base_url+'（模型 '+item.models[0]+'），点保存后生效');
}
async function checkAIConnection(){
  const generation=++aiProbeGeneration;
  const box=document.getElementById('ai-connection-status');
  const button=document.getElementById('ai-check-btn');
  button.disabled=true;
  showAlert(box,'warn','正在从加载项检测连接…');
  try{
    const r=await fetch('/api/ai/status',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({openai:formAiSettings(),ai_mode:document.getElementById('adv-ai-mode').checked})});
    if(!r.ok)throw Error();
    const d=await r.json();
    if(generation!==aiProbeGeneration)return;
    const messages={disabled:'AI 托管未开启',missing_config:'请填写 Base URL 和模型名',invalid_url:'Base URL 无效，请填写 HTTP(S) 接口根地址',loopback:'localhost 指向加载项容器，请填写模型电脑的局域网 IP',lan_address_required:'本地 AI 需要填写模型电脑的私有局域网 IP',missing_key:'此提供商需要 API Key',auth_error:'服务可达，但拒绝了鉴权，请核对 API Key',unreachable:'加载项无法连接模型服务，请核对 IP、监听地址、端口和防火墙',invalid_response:'服务未返回 OpenAI 兼容模型列表',model_not_found:'服务可达，但模型列表中没有已配置的模型',model_available:'服务可达，已找到模型（未运行推理）'};
    const message=d.state==='http_error'?'模型接口返回 HTTP '+d.http_status:messages[d.state];
    showAlert(box,d.state==='model_available'?'ok':d.state==='disabled'?'warn':'err',message||'无法识别的连接状态');
  }catch(e){if(generation===aiProbeGeneration)showAlert(box,'err','无法读取加载项的 AI 连接状态');}
  finally{if(generation===aiProbeGeneration)button.disabled=!cfg.ai_mode;}
}''',
)
replace_exact(
    "save AI provider mode and refresh status",
    "async function saveAdvanced(){cfg.poll_interval_seconds=parseInt(gv('adv-interval'))||2;cfg.ai_mode=document.getElementById('adv-ai-mode').checked;cfg.openai={api_base:gv('adv-ai-base')||'https://api.openai.com',api_key:gv('adv-ai-key'),model:gv('adv-ai-model')||'gpt-4o-mini'};await saveCfg('adv')}",
    '''async function saveAdvanced(){
  const previous={poll_interval_seconds:cfg.poll_interval_seconds,ai_mode:cfg.ai_mode,openai:cfg.openai};
  const provider=gv('adv-ai-provider');
  const local=provider==='local';
  const custom=provider==='custom';
  cfg.poll_interval_seconds=parseInt(gv('adv-interval'))||2;
  cfg.ai_mode=document.getElementById('adv-ai-mode').checked;
  cfg.openai={local:local,api_base:local||custom?gv('adv-ai-base'):provider,api_key:gv('adv-ai-key'),model:gv('adv-ai-model')};
  if(!await saveCfg('adv')){Object.assign(cfg,previous);return;}
  if(cfg.openai.api_key && cfg.openai.api_key!=='••••••••'){
    cfg.openai.api_key='••••••••';safeSet('adv-ai-key',cfg.openai.api_key);
  }
  showSavedAIState(cfg.ai_mode);
  if(cfg.ai_mode)await checkAIConnection();
}''',
)

path.write_text(html, encoding="utf-8")
print("Patched web/index.html with HA entity dropdowns")
print("Patched web/index.html with ingress-safe fetch, clear-login button and rule edit guards")
print("Patched web/index.html with a 500-line log page")
