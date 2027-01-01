'use strict';
const $=id=>document.getElementById(id);
let catalog=[], build=new Map(), busy=false, connected=false, connecting=false, seenBridge=false;
let updateInfo=null, updatePolling=false;
let unloaded=false, restoredBuild=false;
let connectionTimer, updateTimer;
// Fusion's Qt web view can inject adsk after this script has executed. Never
// cache its absence at startup or permanently label a live Fusion palette a preview.
function findBridge(){
  try{const bridge=window.adsk||(typeof adsk!=='undefined'?adsk:null);return bridge&&typeof bridge.fusionSendData==='function'?bridge:null;}catch(e){return null;}
}
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const grams=g=>g==null?'—':Number(g).toFixed(2);
const evidence=p=>p.evidence==='measured'?'Physically measured':p.grams==null?'Mass pending':({manufacturer:'Manufacturer reference',cad:'CAD calculated',reported:'Reported mass'}[p.evidence]||'Mass reference');
async function api(action,data={},timeout=120000) {
  if(unloaded)throw new Error("Picker unloaded.");
  const bridge=findBridge();if(!bridge){connected=false;seenBridge=false;updateConnection();throw new Error('Fusion API bridge not connected. Click Reconnect Fusion.');}
  let timer;
  const request=Promise.resolve().then(()=>bridge.fusionSendData(action,JSON.stringify(data)));
  const expiry=new Promise((_,reject)=>{timer=setTimeout(()=>reject(new Error(action==='insert'?'Fusion did not return an insertion result in time. Check the design before trying again.':'Fusion did not respond; reconnect and retry.')),timeout)});
  let result;try{result=await Promise.race([request,expiry]);}finally{clearTimeout(timer);}
  const payload=typeof result==='string'?JSON.parse(result):result;
  if(!payload||!payload.ok)throw new Error(payload?.message||'3DPP request failed.');
  return payload;
}
function el(tag,cls,value){const item=document.createElement(tag);if(cls)item.className=cls;if(value!=null)item.textContent=value;return item;}
function button(label,cls,fn){const b=el('button','btn '+(cls||''),label);b.type='button';b.addEventListener('click',fn);return b;}
function status(message,error=false){$('operationStatus').textContent=message;$('operationStatus').classList.toggle('error',error);}
function updateConnection(){
  $('connectionStatus').textContent=connected?'Fusion bridge: Connected ✓':connecting?'Fusion bridge: Connecting…':'Fusion bridge: Not connected';
  $('connectionStatus').classList.toggle('warn',!connected);$('connectFusion').textContent=connecting?'Connecting…':connected?'Reconnect Fusion':'Connect Fusion';
  $('connectFusion').disabled=connecting||busy;$('refresh').disabled=!connected||busy;
  $('dockRight').disabled=!connected||busy;$('floatPalette').disabled=!connected||busy;
  renderUpdate();
  document.querySelectorAll('[data-link]').forEach(b=>b.disabled=!connected||busy);
  render();
}
async function connect(){
  if(unloaded||connecting||busy)return;connecting=true;connected=false;updateConnection();status('Waiting for Fusion to initialize its add-in bridge…');
  let lastError='Fusion API bridge was not available.';
  try{
    // The webview's JS bridge and native handler may become ready at different times.
    const until=Date.now()+18000;
    while(!unloaded&&Date.now()<until){
      if(findBridge()){
        seenBridge=true;
        try{const data=await api('catalog',{},3000);if(unloaded)return;connected=true;if(!restoredBuild){for(const [id,qty] of data.buildDraft||[]){if(!build.has(id))build.set(id,qty);}restoredBuild=true;}applyCatalog(data);persistBuild();status('Connected to Fusion. Insert CAD is ready.');updateInfo=null;return;}
        catch(err){lastError=err.message||String(err);}
      }
      await pause(300);
    }
    if(!unloaded)status(lastError+' Click Connect Fusion to retry. Your local catalog and build list remain available.',true);
  }finally{connecting=false;updateConnection();}
}
function renderUpdate(){
  const state=updateInfo?.state;
  $('updateStatus').textContent=updateInfo?.message||'Plugin update status pending.';
  $('updateStatus').classList.toggle('available',state==='available');
  $('checkUpdates').disabled=!connected||busy||updatePolling||state==='checking';
  $('downloadUpdate').hidden=state!=='available';
  $('downloadUpdate').disabled=!connected||busy||state!=='available';
  $('downloadUpdate').textContent=state==='available'?'Download v'+updateInfo.latest:'Download update';
  $('releaseNotes').disabled=!connected||busy;
}
async function pollUpdate(check=false){
  if(unloaded||!connected||busy||updatePolling)return;
  updatePolling=true;renderUpdate();
  try{
    const info=await api(check?'checkUpdates':'updateStatus',{},5000);
    if(typeof info.state!=='string')throw new Error('Invalid update response.');
    updateInfo=info;
  }catch(e){updateInfo={state:'error',message:'Plugin update check unavailable. Try again later.'};}
  finally{updatePolling=false;renderUpdate();}
}
function filterRows(){const query=$('search').value.trim().toLowerCase();const category=$('category').value;const filter=$('filter').value;return catalog.filter(p=>(!query||[p.name,p.category,p.part_number,p.model,p.details].join(' ').toLowerCase().includes(query))&&(!category||p.category===category)&&(!filter||(filter==='measured'&&p.evidence==='measured')||(filter==='cad'&&p.available)||(filter==='pending'&&p.grams==null)));}
function render(){
  const rows=filterRows();$('records').replaceChildren();$('matches').textContent=`${rows.length} of ${catalog.length} parts`;
  if(!rows.length){$('records').append(el('p','empty','No matching components.'));return;}
  for(const part of rows){
    const card=el('article','card'), line=el('div','part'), thumb=el('div','thumb',part.available?'F3D':'PART');
    if(part.thumbnail){const img=el('img');img.alt='';img.src=part.thumbnail;img.onerror=()=>{img.remove();thumb.textContent='F3D'};thumb.replaceChildren(img);}
    const info=el('div','part-info');info.append(el('h2','',part.name),el('div','meta',[part.category,evidence(part),part.part_number].filter(Boolean).join(' · ')));
    const mass=el('div','mass'+(part.grams==null?' pending':''),grams(part.grams));if(part.grams!=null)mass.append(el('small','',' g'));
    line.append(thumb,info,mass);card.append(line);
    const actions=el('div','card-actions');
    if(part.grams!=null)actions.append(button('Add to list','soft',()=>addPart(part.id)));
    if(part.available){const f3d=part.model.toLowerCase().endsWith('.f3d');const b=button(f3d?'Insert CAD':'Open archive','primary',()=>perform(f3d?'insert':'archive',{id:part.id},f3d?'Downloading and importing '+part.name+'…':'Opening archive…'));b.disabled=busy||!connected;actions.append(b);if(f3d){const open=button('Archive ↗','',()=>perform('archive',{id:part.id},'Opening archive…'));open.disabled=busy||!connected;actions.append(open);}}
    else actions.append(el('span','model-pending','Native model not linked'));
    card.append(actions);$('records').append(card);
  }
}
function persistBuild(){if(connected&&!unloaded)api('saveBuild',{items:[...build]},5000).catch(()=>{});}
function addPart(id){const part=catalog.find(p=>p.id===id);if(!part||part.grams==null)return;build.set(id,Math.min(9999,(build.get(id)||0)+1));renderBuild();persistBuild();status('Added '+part.name+' to the build list.');}
function renderBuild(){
  const list=$('buildItems');list.replaceChildren();let total=0,count=0;
  for(const [id,qty] of build){const part=catalog.find(p=>p.id===id);count+=qty;if(part&&part.grams!=null)total+=qty*part.grams;
    const row=el('div','build-item'),amount=el('input');amount.type='number';amount.min='1';amount.max='9999';amount.value=String(qty);amount.setAttribute('aria-label','Quantity: '+(part?.name||id));amount.addEventListener('change',()=>{const n=Number(amount.value);if(Number.isFinite(n)&&n>=1){build.set(id,Math.min(9999,Math.floor(n)));}renderBuild();persistBuild();});
    row.append(el('span','',part?.name||'Saved part - refresh library'),amount,el('span','',part&&part.grams!=null?grams(qty*part.grams)+' g':'Mass pending'),button('Remove','',()=>{build.delete(id);renderBuild();persistBuild()}));list.append(row);
  }
  if(!count)list.append(el('p','minor','Choose measured components above to start your list.'));
  $('total').replaceChildren(document.createTextNode(grams(total)+' '),el('small','','g'));$('toggleBuild').textContent=`Build list (${count})`;$('clearBuild').disabled=!count;
}
function applyCatalog(data){catalog=data.parts||[];const categories=[...new Set(catalog.map(p=>p.category))].sort((a,b)=>a.localeCompare(b));const old=$('category').value;$('category').replaceChildren(new Option('All categories',''));for(const c of categories)$('category').append(new Option(c,c));if(categories.includes(old))$('category').value=old;
  $('databaseStatus').textContent=`${data.source} · ${data.nativeCount} CAD archives · ${data.measuredCount} measured masses. ${data.note}`;$('databaseStatus').classList.toggle('warn',data.source!=='Live GitHub catalog');renderBuild();render();}
async function perform(action,data,loading){if(busy||!connected)return;busy=true;updateConnection();status(loading);try{const result=await api(action,data);if(action==='refresh')applyCatalog(result);status(result.message||(action==='refresh'?'Catalog refresh finished.':''));}catch(error){status(error.message||String(error),true);}finally{busy=false;updateConnection();}}
$('search').addEventListener('input',render);$('category').addEventListener('change',render);$('filter').addEventListener('change',render);
$('toggleBuild').addEventListener('click',()=>{$('build').hidden=!$('build').hidden;$('toggleBuild').setAttribute('aria-expanded',String(!$('build').hidden));});$('clearBuild').addEventListener('click',()=>{build.clear();renderBuild();persistBuild()});$('refresh').addEventListener('click',()=>perform('refresh',{},'Checking COM-Construct and weights.csv…'));
document.querySelectorAll('[data-link]').forEach(b=>b.addEventListener('click',()=>perform('openLink',{key:b.dataset.link},'Opening link…')));
$('connectFusion').addEventListener('click',()=>connect());
$('dockRight').addEventListener('click',()=>perform('dock',{mode:'right'},'Docking palette to the right.'));
$('floatPalette').addEventListener('click',()=>perform('dock',{mode:'float'},'Undocking palette.'));
$('checkUpdates').addEventListener('click',()=>pollUpdate(true));
$('downloadUpdate').addEventListener('click',()=>perform('downloadUpdate',{},'Opening the official GitHub download.'));
$('releaseNotes').addEventListener('click',()=>perform('releaseNotes',{},'Opening release notes.'));
window.fusionJavaScriptHandler={handle(action,data){if(action==='3dppShutdown'){unloaded=true;connected=false;clearInterval(connectionTimer);clearInterval(updateTimer);}else if(action==='3dppBridgeReady'&&!unloaded&&!connected&&!connecting)connect();return 'OK';}};
if(window.previewCatalog)applyCatalog(window.previewCatalog);
updateConnection();connect();
// Keep checking after the initial timeout in case an unusually slow Fusion webview
// injects its bridge even later. Only the read-only handshake is ever retried.
connectionTimer=setInterval(()=>{if(!unloaded&&!connected&&!connecting&&!busy&&!seenBridge&&findBridge())connect();},1500);
// Native worker checks only when the picker opens; this reads its cached status.
updateTimer=setInterval(()=>{if(!unloaded&&(!updateInfo||updateInfo.state==='idle'||updateInfo.state==='checking'))pollUpdate();},1500);
