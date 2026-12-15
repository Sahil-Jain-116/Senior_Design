import {CameraDecoder, PacketParser} from '/camera/protocol.js';
import {requestPhone, connectUsb} from '/camera/usb.bundle.js';

const $=id=>document.getElementById(id), bridge='http://127.0.0.1:8767';
const profiles={'720p30':{size:'1280x720',fps:30,bitrate:4000000},'1080p30':{size:'1920x1080',fps:30,bitrate:8000000},'1080p60':{size:'1920x1080',fps:60,bitrate:10000000},'4k30':{size:'3840x2160',fps:30,bitrate:20000000}};
let mode='usb',active=null,decoder=null,busy=false,token='',generation=0,lastFrames=0,lastBytes=0,lastTime=performance.now();
function log(message){const el=$('log');if(el.textContent==='No connection yet.')el.textContent='';el.textContent=(`${el.textContent}\n${new Date().toLocaleTimeString()}  ${String(message)}`).split('\n').slice(-65).join('\n');el.scrollTop=el.scrollHeight;}
function notice(message=''){ $('notice').textContent=message;$('notice').hidden=!message; }
function state(text){$('status').textContent=text;$('status').classList.toggle('live',text==='Live');$('status').classList.toggle('error',text==='Connection error');$('live-dot').classList.toggle('live',text==='Live');}
function controls(){
  $('connect').disabled=busy||!!active;
  $('disconnect').disabled=!active;
  for(const id of ['mode-usb','mode-wifi','camera','profile','ip','port','enable-wifi'])$(id).disabled=busy||!!active;
  $('connect').textContent=busy?'Connecting…':mode==='usb'?'Connect USB phone ↗':'Connect Wi-Fi phone ↗';
}
function save(){try{localStorage.setItem('ece445-camera-options',JSON.stringify({ip:$('ip').value,port:$('port').value,camera:$('camera').value,profile:$('profile').value}));}catch{}}
try{const saved=JSON.parse(localStorage.getItem('ece445-camera-options')||'{}');for(const id of ['ip','port','camera','profile'])if(saved[id])$(id).value=saved[id];}catch{}
if(!profiles[$('profile').value])$('profile').value='720p30';
function chooseMode(value){mode=value;for(const m of ['usb','wifi']){$('mode-'+m).classList.toggle('active',m===mode);$('mode-'+m).setAttribute('aria-pressed',String(m===mode));$(m+'-fields').hidden=m!==mode;}notice();controls();}
for(const m of ['usb','wifi'])$('mode-'+m).onclick=()=>chooseMode(m);
function clearVideo(){
  decoder?.close();decoder=null;$('video').hidden=true;$('empty').hidden=false;$('snapshot').disabled=true;
  for(const id of ['resolution','fps','bitrate','device'])$(id).textContent='—';
  lastFrames=lastBytes=0;lastTime=performance.now();
}
async function api(path,body,signal){
  if(!token){
    const response=await fetch(bridge+'/api/session',{signal:AbortSignal.timeout(5000),targetAddressSpace:'loopback'});
    if(!response.ok)throw new Error('The camera bridge did not respond. Start Camera Bridge.cmd and try again.');
    token=(await response.json()).token;
  }
  const response=await fetch(bridge+path,{method:body===undefined?'GET':'POST',headers:{'X-Camera-Token':token,...(body===undefined?{}:{'Content-Type':'application/json'})},body:body===undefined?undefined:JSON.stringify(body),signal:signal??AbortSignal.timeout(25000),targetAddressSpace:'loopback'});
  if(!response.ok){if(response.status===403)token='';let error;try{error=(await response.json()).error;}catch{}throw new Error(error||'Bridge request failed ('+response.status+').');}
  return path.startsWith('/api/stream')?response:response.json();
}
async function stop(){
  generation++;const old=active;active=null;busy=true;controls();clearVideo();state('Disconnected');
  try{await old?.close();}catch(error){log(error.message);}finally{busy=false;controls();}
}
function report(error){
  let message=error?.message||String(error);
  if(mode==='usb'&&/claim|busy|access denied|Unable to open|LIBUSB/.test(message))message+=' Close scrcpy and other ADB tools, then run Stop ADB for Browser USB.cmd from the bridge download. Reconnect the cable and try again.';
  if(mode==='wifi'&&/fetch|network|timeout/i.test(message))message+=' Start the Windows bridge and allow local-network access in Chrome or Edge. Keep both devices on the same Wi-Fi.';
  notice(message);log(message);state('Connection error');
}
async function connect(){
  // The chooser must open directly in the click gesture, before any network wait.
  let selection;
  try{
    if(!('VideoDecoder' in window))throw new Error('Video decoding requires a current desktop Chrome or Edge browser.');
    if(mode==='usb')selection=requestPhone();
  }catch(error){report(error);return;}
  const current=++generation;busy=true;notice();clearVideo();state('Connecting');controls();save();
  decoder=new CameraDecoder($('video'),d=>{
    if(current!==generation)return;
    $('video').hidden=false;$('empty').hidden=true;$('snapshot').disabled=false;state('Live');$('resolution').textContent=`${d.canvas.width} × ${d.canvas.height}`;
  },error=>{if(current===generation){stop().then(()=>report(error));}});
  try{
    if(mode==='usb'){
      const device=await selection;
      if(!device)throw new Error('No phone selected. Click Connect USB phone to try again.');
      const session=await connectUsb(device,{...profiles[$('profile').value],camera:$('camera').value},{log,device:name=>$('device').textContent=name,packet:p=>decoder?.accept(p)});
      active=session;
      session.finished.then(()=>{if(current===generation)stop().then(()=>notice('Phone disconnected. Reconnect to resume.'));},error=>{if(current===generation)stop().then(()=>report(error));});
    }else{
      log('Connecting through the local Windows bridge.');
      const session=await api('/api/connect',{mode:'wifi',ip:$('ip').value.trim(),port:$('port').value,camera:$('camera').value,profile:$('profile').value});
      const controller=new AbortController();
      active={close:async()=>{controller.abort();await api('/api/disconnect',{});}};
      const response=await api('/api/stream?id='+encodeURIComponent(session.id),undefined,controller.signal);
      const parser=new PacketParser(packet=>decoder?.accept(packet));
      (async()=>{
        try{
          const reader=response.body.getReader();
          while(current===generation){const {done,value}=await reader.read();if(done)break;parser.push(value);}
          if(current===generation){const status=await api('/api/status');for(const entry of status.logs||[])log(entry.text);throw new Error(status.error||'The phone video stream ended. Reconnect to resume.');}
        }catch(error){if(current===generation)await stop().then(()=>report(error));}
      })();
      const status=await api('/api/status');$('device').textContent=status.model||status.serial||session.options.address;
      for(const entry of status.logs||[])log(entry.text);
    }
    busy=false;controls();
  }catch(error){await stop();report(error);}
}
$('connect').onclick=connect;$('disconnect').onclick=stop;
$('enable-wifi').onclick=async()=>{
  busy=true;controls();notice();
  try{const result=await api('/api/enable-wifi',{});$('ip').value=result.ip;$('port').value=result.port;save();log(result.message);notice('Wi-Fi debugging enabled. You can unplug the cable and click Connect Wi-Fi phone.');}
  catch(error){report(error);}finally{busy=false;controls();}
};
$('snapshot').onclick=()=>{$('video').toBlob(blob=>{if(!blob)return;const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='camera-'+new Date().toISOString().replace(/[:.]/g,'-')+'.png';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});};
$('fullscreen').onclick=()=>{const promise=document.fullscreenElement?document.exitFullscreen():$('viewer').requestFullscreen();promise?.catch(report);};
setInterval(()=>{
  const now=performance.now(),seconds=(now-lastTime)/1000;
  if(decoder){$('fps').textContent=((decoder.frames-lastFrames)/seconds).toFixed(1);$('bitrate').textContent=((decoder.bytes-lastBytes)*8/seconds/1e6).toFixed(2)+' Mbps';lastFrames=decoder.frames;lastBytes=decoder.bytes;}
  lastTime=now;
},1000);
window.addEventListener('pagehide',()=>{active?.close().catch(()=>{});decoder?.close();});
chooseMode(new URLSearchParams(location.search).get('mode')==='wifi'?'wifi':'usb');
