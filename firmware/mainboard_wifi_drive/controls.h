#pragma once
const char controlPage[] PROGMEM = R"CAR(<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Group55 car</title>
<style>
*{box-sizing:border-box}body{max-width:430px;margin:8vh auto;padding:20px;background:#f6f7f4;color:#17362c;font:18px "Segoe UI",sans-serif}h1{margin-bottom:.4em}p{line-height:1.4}.pad{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:26px 0}button{padding:18px 4px;border:1px solid #a8beb2;border-radius:10px;background:white;color:#17362c;font:inherit;touch-action:none;user-select:none;-webkit-user-select:none}button:active{background:#bfe4ca}button[data-dir=forward],button[data-dir=reverse]{grid-column:2}button[data-dir=left]{grid-column:1}.stop{background:#80352d;color:white}output{font-size:16px}
</style><main><h1>Group55 car</h1><p>Hold a direction to drive. Release to stop.</p>
<div class="pad"><button data-dir="forward">Forward</button><button data-dir="left">Left</button><button class="stop">Stop</button><button data-dir="right">Right</button><button data-dir="reverse">Reverse</button></div>
<output aria-live="polite">Connecting…</output></main>
<script>
const out=document.querySelector('output');
let generation=0, held=false, pendingStop=Promise.resolve();
async function post(path,fields={},keepalive=false){
  const r=await fetch(path,{method:'POST',headers:{'X-Car-Control':'1'},body:new URLSearchParams(fields),cache:'no-store',keepalive});
  if(!r.ok)throw Error(await r.text());
  return r.text();
}
function release(force=false){
  if(!held&&!force)return;
  held=false;generation++;
  pendingStop=post('/stop',{},true).catch(()=>{});
}
async function press(direction){
  if(held)return;
  held=true;
  const current=++generation;
  try{
    await pendingStop;
    if(current!==generation)return;
    const token=await post('/arm');
    while(current===generation){
      await post('/drive',{token,direction});
      await new Promise(resolve=>setTimeout(resolve,110));
    }
  }catch(e){if(current===generation){release();out.textContent=e.message;}}
}
for(const btn of document.querySelectorAll('[data-dir]')){
  btn.onpointerdown=e=>{if(e.button!==0||!e.isPrimary)return;e.preventDefault();btn.setPointerCapture(e.pointerId);press(btn.dataset.dir);};
  btn.onpointerup=btn.onpointercancel=btn.onlostpointercapture=()=>release();
  btn.onkeydown=e=>{if(e.key===' '||e.key==='Enter'){e.preventDefault();if(!e.repeat)press(btn.dataset.dir);}};
  btn.onkeyup=e=>{if(e.key===' '||e.key==='Enter')release();};
  btn.oncontextmenu=e=>e.preventDefault();
}
document.querySelector('.stop').onclick=()=>release(true);
window.onblur=window.onpagehide=()=>release();
document.onvisibilitychange=()=>{if(document.hidden)release();};
async function refresh(){
  try{const s=await (await fetch('/status',{cache:'no-store'})).json();
    out.textContent=s.motion+' · '+(s.battery_mv/1000).toFixed(2)+' V · encoders '+s.encoders.join(' / ');
  }catch{out.textContent='Disconnected';release();}
  setTimeout(refresh,500);
}
refresh();
</script></html>)CAR";
