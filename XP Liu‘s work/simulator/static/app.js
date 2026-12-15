"use strict";
const $=id=>document.getElementById(id);
const colors={a:'#2563eb',b:'#b45309',estimate:'#7c3aed',target:'#15803d',grid:'#e5e7eb',text:'#4b5563'};
let state=null, defaults=null, running=false, busy=false, timer=null;
let inputSource="native", resetting=false;
const keyboardKeys=new Set();
let gamepad=null, previousButtons=null, freshRun=true, stopping=false, pauseHint='';
const groups=[
 ['Gamepad tuning',false,[['gamepad_deadzone','Stick dead zone','0–0.5',.01],['gamepad_turn_rate','Maximum turn rate','rad/s',.05],['gamepad_slot','XInput slot','0–3',1]]],
 ['Spacing & geometry',true,[['drive_distance','Initial center spacing','m',.05],['park_gap','Park shell gap','m',.01],['shell_length','Shell length','m',.01],['shell_width','Shell width','m',.01],['footprint_length','Collision length','m',.01],['footprint_width','Collision width','m',.01],['track','Wheel track','m',.01],['wheel_diameter','Wheel diameter','m',.001],['uwb_baseline','UWB separation','m',.01],['tof_baseline','ToF separation','m',.01],['plate_width','Rear plate width','m',.01]]],
 ['Camera / AprilTag',false,[['camera_sigma','Position noise σ','m',.001],['camera_angle_sigma','Yaw noise σ','°',.1],['camera_bias','Range bias','m',.001],['camera_hz','Update rate','Hz',1],['camera_delay','Total delay','s',.01],['camera_drop','Drop probability','0–1',.01],['camera_fov','Horizontal FOV','°',1],['camera_range','Maximum range','m',.1],['camera_offset','Camera forward offset','m',.01],['tag_width','Tag width','m',.01]]],
 ['UWB ranging',false,[['uwb_sigma','Range noise σ','m',.005],['uwb_bias','Fixed bias','m',.005],['uwb_nlos_bias','NLOS extra bias','m',.01],['uwb_hz','Update rate / link','Hz',1],['uwb_delay','Total delay','s',.01],['uwb_drop','Drop probability','0–1',.01]]],
 ['ToF ranging',false,[['tof_sigma','Range noise σ','m',.001],['tof_bias','Fixed bias','m',.001],['tof_hz','Update rate','Hz',1],['tof_delay','Total delay','s',.01],['tof_drop','Drop probability','0–1',.01]]],
 ['Encoders & drivetrain',false,[['encoder_counts','Counts / wheel rev','count',1],['encoder_sigma','Speed noise σ','m/s',.001],['encoder_scale','Scale error','fraction',.01],['encoder_hz','Telemetry rate','Hz',1],['encoder_delay','Total delay','s',.01],['encoder_drop','Drop probability','0–1',.01],['slip','Asymmetric slip','fraction',.01],['motor_tau','Motor response τ','s',.01],['max_wheel_speed','Wheel speed limit','m/s',.01]]],
 ['Control & timing',false,[['leader_speed','Leader speed','m/s',.01],['drive_time','Leader drive time','s',1],['kp_distance','Position gain','1/s',.1],['kp_heading','Heading gain','1/s',.1],['prediction_timeout','Encoder-only timeout','s',.1],['uncertainty_limit','2σ position limit','m',.01],['wifi_delay','Command delay','s',.01],['wifi_drop','Command drop','0–1',.01]]],
 ['Initial state & faults',false,[['initial_lateral','B lateral offset','m',.01],['initial_yaw','B heading offset','°',1],['fault_start','Fault start','s',.5],['fault_duration','Fault duration','s',.1],['seed','Random seed','integer',1]]]
];
function buildForm(){
 for(const [title,open,fields] of groups){
  const detail=document.createElement('details');
  const summary=document.createElement('summary');summary.dataset.i18n=title;summary.textContent=t(title);detail.append(summary);
  const grid=document.createElement('div');grid.className='field-grid';
  for(const [key,label,unit,step] of fields){
   const wrap=document.createElement('label');wrap.className='field';
   const name=document.createElement('span');name.dataset.i18n=label;name.textContent=t(label);
   const units=document.createElement('span');units.dataset.i18n=unit;units.textContent=t(unit);
   const caption=document.createElement('span');caption.append(name,document.createTextNode(' ('),units,document.createTextNode(')'));wrap.append(caption);
   const input=document.createElement('input');input.type='number';input.step=step;input.id=key;input.dataset.config='1';input.required=true;
   wrap.append(input);grid.append(wrap);
  }detail.append(grid);
  if(title==='UWB ranging'){
   const box=document.createElement('div');box.className='link-controls';
   ['A left / B left','A left / B right','A right / B left','A right / B right'].forEach((name,i)=>{const label=document.createElement('label');const input=document.createElement('input');input.type='checkbox';input.id=`link${i}`;const caption=document.createElement('span');caption.dataset.i18n=name;caption.textContent=t(name);label.append(input,caption);box.append(label)});detail.append(box);
  }$('settings-fields').append(detail);
 }
}
function setForm(config){for(const [k,v] of Object.entries(config)){if($(k))$(k).value=v}for(let i=0;i<4;i++)$(`link${i}`).checked=!!(config.uwb_links&(1<<i))}
function getForm(){const c={...state.config,scenario:$('scenario').value,policy:$('policy').value};document.querySelectorAll('[data-config]').forEach(el=>{if(el.value.trim()===''||!Number.isFinite(Number(el.value)))throw Error(`Enter a number for ${el.id}`);c[el.id]=Number(el.value)});c.uwb_links=[0,1,2,3].reduce((n,i)=>n+($(`link${i}`).checked?(1<<i):0),0);return c}
let errorMessage='';
function translatedMessage(message){
 if(!message)return '';
 if(keyboardMode()&&message==='Following disabled; press A to start')return t('Follower stopped; press F to follow');
 const field=key=>t(groups.flatMap(g=>g[2]).find(f=>f[0]===key)?.[1]||key);
 let m;
 if((m=message.match(/^Enter a number for (\w+)$/)))return t('Enter a number for {field}',{field:field(m[1])});
 if((m=message.match(/^Invalid (\w+)$/)))return t('Invalid {field}',{field:field(m[1])});
 if((m=message.match(/^(\w+) (cannot be negative|must be positive)$/)))return t('{field} '+m[2],{field:field(m[1])});
 if((m=message.match(/^(\w+) must be between (.+)$/)))return t('{field} must be between {range}',{field:field(m[1]),range:m[2].replace(' and ','–').replace(' (simulation tick limit)',language==='zh'?'（仿真频率上限）':' (simulation tick limit)')});
 if((m=message.match(/^(vision|nlos|wifi|obstacle): (True|False)$/))){const names={vision:'Visual occlusion',nlos:'UWB NLOS',wifi:'Wi-Fi loss',obstacle:'Obstacle'};return t(names[m[1]])+': '+t(m[2]==='True'?'on':'off')}
 return t(message);
}
function showError(message){errorMessage=message||'';$('error').hidden=!message;$('error').textContent=translatedMessage(errorMessage)}
async function api(path,data){const res=await fetch('/api/'+path,data===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const result=await res.json();if(!res.ok)throw Error(result.error||res.statusText);return result}
function keyboardMode(){return state?.config.scenario==='keyboard'}
function manualMode(){return ['gamepad','keyboard'].includes(state?.config.scenario)}
function renderRunState(){$('run').textContent=t(running?'Pause':'Run');$('state').textContent=t(running?'Running':'Paused')+' · '+t(state?.state||'WAIT')}
function pause(hint=''){keyboardKeys.clear();running=false;pauseHint=hint;freshRun=true;clearTimeout(timer);renderRunState();renderGamepad();if(manualMode())api('disarm',{}).catch(()=>{})}
function toggleRun(){if(resetting)return;if(running){pause();return}if(manualMode()&&!keyboardMode()&&!gamepad?.connected){showError('No controller connected. Check the USB/Bluetooth connection and XInput slot.');return}if(state?.control?.latched||state?.state==='SAFE_STOP'){showError('Stop is latched. Select Reset before starting a new run.');return}freshRun=true;running=true;pauseHint='';renderRunState();showError('');loop()}
async function advance(steps){if(busy)return;busy=true;try{const resume=freshRun;freshRun=false;state=await api('step',{steps,resume,...(manualMode()&&(keyboardMode()||inputSource==='browser')?{gamepad:keyboardMode()?readKeyboard(resume?new Set():keyboardKeys):readBrowserGamepad(state.config.gamepad_slot)}:{})});render();if(state.state==='SAFE_STOP'){pause();showError(state.reason)}else if(state.collision||(!manualMode()&&state.time>=120))pause()}catch(e){showError(e.message);pause()}finally{busy=false}}
async function loop(){if(!running)return;const started=performance.now(),manual=manualMode();await advance(manual?2:5*Number($('speed').value));if(running)timer=setTimeout(loop,manual?Math.max(0,40-(performance.now()-started)):100)}
async function reset(config){if(resetting)return false;resetting=true;pause();while(busy)await new Promise(resolve=>setTimeout(resolve,10));busy=true;try{state=await api('reset',config);setForm(state.config);showError('');render();return true}catch(e){showError(e.message);return false}finally{busy=false;resetting=false}}
function fmt(v,d=1,suffix=''){return v===null||v===undefined?'—':Number(v).toFixed(d)+suffix}
function sensorRows(){
 const s=state.sensors;const rows=[];
 rows.push([t('AprilTag x / y / yaw'),s.camera,s.camera?`${fmt(s.camera.value[0],3)} / ${fmt(s.camera.value[1],3)} m / ${fmt(s.camera.value[2]*180/Math.PI,1)}°`:'—']);
 s.uwb.forEach((p,i)=>rows.push([t(['UWB LL','UWB LR','UWB RL','UWB RR'][i]),p,p?fmt(p.value,3,' m'):'—']));
 s.tof.forEach((p,i)=>rows.push([t('ToF '+(i?'right':'left')),p,p?(p.value===null?t('No return'):fmt(p.value*100,1,' cm')):'—']));
 rows.push([t('Encoder latest L / R'),s.encoder,s.encoder?`${fmt(s.encoder.value[0],3)} / ${fmt(s.encoder.value[1],3)} m/s`:'—']);
 $('sensor-rows').replaceChildren(...rows.map(([name,p,value])=>{const tr=document.createElement('tr');const age=p?state.time-p.time:null;for(const text of [name,value,age===null?'—':fmt(age*1000,0,' ms')]){const td=document.createElement('td');td.textContent=text;tr.append(td)}if(age>.25)tr.lastChild.style.color='#a11825';return tr}));
}
function render(){
 const m=state.metrics,c=state.config;
 $('speed').disabled=manualMode();if(manualMode())$('speed').value='1';$('second').disabled=manualMode();$('step').disabled=manualMode();$('gamepad-bar').hidden=!manualMode();renderGamepad();
 $('follow-toggle').hidden=!manualMode();$('follow-toggle').textContent=t(keyboardMode()?(state.following_enabled?'Stop following (F)':'Start following (F)'):(state.following_enabled?'Stop following (A)':'Start following (A)'));$('follow-toggle').disabled=state.state==='SAFE_STOP';
 renderRunState();$('clock').textContent=fmt(state.time,2,' s');
 $('reason').textContent=translatedMessage(state.reason);$('gap').textContent=fmt(m.shell_gap*100,1,' cm');$('gap-target').textContent='('+t('Target {gap} cm',{gap:(c.park_gap*100).toFixed(1)})+')';
 $('position').textContent=fmt(m.position_error*100,1,' cm');$('angle').textContent=fmt(m.heading_error,1,'°');
 if(!state.time){$('gap').textContent=$('position').textContent=$('angle').textContent='—'}
 $('score').textContent=t(state.collision?'COLLISION':state.state==='SAFE_STOP'?'SAFE_STOP':m.parking_pass?'PASS':m.stop_elapsed>30?'TIMEOUT':m.stop_elapsed!==null&&m.stop_elapsed!==undefined?'Evaluating':'Waiting');
 $('score').style.color=m.parking_pass?colors.target:state.collision?'#a11825':'#202124';
 $('score-detail').textContent=['WAIT','IDLE'].includes(state.state)?'':state.state==='SAFE_STOP'?t('Stopped · Reset required'):m.parking_pass?t('Reached in {time} s',{time:fmt(m.parking_time,1)}):m.stop_elapsed!=null?t('{elapsed} / 30 s · hold {hold} s',{elapsed:fmt(m.stop_elapsed,1),hold:fmt(m.stopped_hold,1)}):t('A must stop first');
 $('uncertainty').textContent=t('Position uncertainty 2σ: {value}',{value:fmt(m.uncertainty_2sigma==null?null:m.uncertainty_2sigma*100,1,' cm')});
 $('filter-stats').textContent=t('{accepted} accepted / {rejected} rejected',{accepted:state.accepted,rejected:state.rejected});$('tof-count').textContent=t('ToF updates {count}',{count:state.tof_updates});
 document.querySelectorAll('[data-fault]').forEach(b=>b.setAttribute('aria-pressed',String(state.active_faults[b.dataset.fault])));
 $('events').replaceChildren(...state.events.slice().reverse().map(e=>{const div=document.createElement('div');div.className='event';const stamp=document.createElement('time');stamp.textContent=e.time.toFixed(2);const b=document.createElement('b');b.textContent=t(e.state);const text=document.createElement('span');text.textContent=translatedMessage(e.message);div.append(stamp,b,text);return div}));
 sensorRows();drawWorld();drawPlots();
}
function canvas(id){const el=$(id),r=el.getBoundingClientRect(),dpr=window.devicePixelRatio||1;el.width=Math.round(r.width*dpr);el.height=Math.round(r.height*dpr);const ctx=el.getContext('2d');ctx.scale(dpr,dpr);return [ctx,r.width,r.height]}
function drawWorld(){
 if(!state)return;const [ctx,W,H]=canvas('world'),c=state.config,overlays=$('overlays').checked;$('estimate-legend').hidden=!overlays;$('route-legend').hidden=!state.planned_path?.length;
 const points=[...(state.planned_path||[]),...state.paths.flat(),...state.robots.map(p=>p.slice(0,2))];
 const minX=Math.min(-1,...points.map(p=>p[0]))-.35,maxX=Math.max(.4,...points.map(p=>p[0]))+.4;
 const minY=Math.min(-.65,...points.map(p=>p[1]))-.3,maxY=Math.max(.65,...points.map(p=>p[1]))+.3;
 const scale=Math.min((W-65)/(maxX-minX),(H-45)/(maxY-minY));
 const cx=(minX+maxX)/2,cy=(minY+maxY)/2;
 const xy=p=>[W/2+(p[0]-cx)*scale,H/2-(p[1]-cy)*scale];
 function line(points,color,width=1,dash=[]){ctx.beginPath();points.forEach((p,i)=>{const [x,y]=xy(p);i?ctx.lineTo(x,y):ctx.moveTo(x,y)});ctx.strokeStyle=color;ctx.lineWidth=width;ctx.setLineDash(dash);ctx.stroke();ctx.setLineDash([])}
 ctx.font='10px system-ui';ctx.fillStyle=colors.text;
 for(let x=Math.ceil(minX/.25)*.25;x<=maxX;x+=.25){line([[x,minY],[x,maxY]],colors.grid);const p=xy([x,minY]);if(x.toFixed(2).endsWith('00')||x.toFixed(2).endsWith('50'))ctx.fillText(x.toFixed(1),p[0]-6,H-8)}
 for(let y=Math.ceil(minY/.25)*.25;y<=maxY;y+=.25){line([[minX,y],[maxX,y]],colors.grid);const p=xy([minX,y]);if(y.toFixed(2).endsWith('00')||y.toFixed(2).endsWith('50'))ctx.fillText(y.toFixed(1),8,p[1]+3)}
 if(state.planned_path?.length)line(state.planned_path,'#94a3b8',1.2,[5,5]);
 state.paths.forEach((p,i)=>line(p,i?colors.b:colors.a,1.6));
 const A=state.robots[0],B=state.robots[1];
 const transform=(pose,x,y)=>[pose[0]+Math.cos(pose[2])*x-Math.sin(pose[2])*y,pose[1]+Math.sin(pose[2])*x+Math.cos(pose[2])*y];
 const park=transform(A,-c.shell_length-c.park_gap,0),guide=state.guidance_target?transform(B,...state.guidance_target):null;
 function cross(p,color){const [x,y]=xy(p);ctx.strokeStyle=color;ctx.lineWidth=1.4;ctx.beginPath();ctx.arc(x,y,8,0,2*Math.PI);ctx.moveTo(x-12,y);ctx.lineTo(x+12,y);ctx.moveTo(x,y-12);ctx.lineTo(x,y+12);ctx.stroke()}
 if(guide)cross(guide,colors.target);if(overlays)line([park,transform(A,-c.shell_length-c.park_gap,.06)],colors.target,1,[3,3]);
 const view=[transform(B,c.camera_offset,0),transform(B,c.camera_offset+.8,Math.tan(c.camera_fov*Math.PI/360)*.8),transform(B,c.camera_offset+.8,-Math.tan(c.camera_fov*Math.PI/360)*.8)];
 if(overlays){ctx.beginPath();view.forEach((p,i)=>{const [x,y]=xy(p);i?ctx.lineTo(x,y):ctx.moveTo(x,y)});ctx.closePath();ctx.fillStyle='#b4530909';ctx.fill();}
 for(let i=0;i<4;i++){if(!overlays||!(c.uwb_links&(1<<i)))continue;const ap=transform(A,0,(i<2?1:-1)*c.uwb_baseline/2),bp=transform(B,0,(i%2===0?1:-1)*c.uwb_baseline/2);line([ap,bp],state.active_faults.nlos?'#a1182555':'#7c3aed38',1,[3,5])}
 state.obstacles.forEach(p=>{ctx.beginPath();p.forEach((v,i)=>{const a=xy(v);i?ctx.lineTo(...a):ctx.moveTo(...a)});ctx.closePath();ctx.fillStyle='#ff858b88';ctx.fill()});
 function robot(pose,color,label,ghost=false){const [x,y]=xy(pose);ctx.save();ctx.translate(x,y);ctx.rotate(-pose[2]);const l=c.shell_length*scale,w=c.shell_width*scale;ctx.strokeStyle=color;ctx.lineWidth=ghost?1.3:2;if(ghost){ctx.setLineDash([4,3]);ctx.strokeRect(-l/2,-w/2,l,w)}else{ctx.setLineDash([3,4]);ctx.strokeStyle=color+'55';ctx.strokeRect(-c.footprint_length*scale/2,-c.footprint_width*scale/2,c.footprint_length*scale,c.footprint_width*scale);ctx.setLineDash([]);ctx.fillStyle=color+'22';ctx.fillRect(-l/2,-w/2,l,w);ctx.strokeStyle=color;ctx.strokeRect(-l/2,-w/2,l,w);ctx.fillStyle=color;ctx.fillRect(-l*.28,-c.track*scale/2-3,l*.56,6);ctx.fillRect(-l*.28,c.track*scale/2-3,l*.56,6);ctx.beginPath();ctx.moveTo(l*.55,0);ctx.lineTo(l*.2,-4);ctx.lineTo(l*.2,4);ctx.closePath();ctx.fill()}ctx.restore();ctx.fillStyle=color;ctx.font='12px system-ui';ctx.fillText(label,x-4,y-c.footprint_width*scale/2-11)}
 robot(A,colors.a,'A');robot(B,colors.b,'B');
 if(overlays&&state.estimate){const estimate=transform(B,state.estimate[0],state.estimate[1]);robot([...estimate,B[2]+state.estimate[2]],colors.estimate,'',true);
  const P=state.covariance,xx=P[0][0],yy=P[1][1],off=P[0][1],d=Math.sqrt((xx-yy)**2+4*off*off),l1=Math.max(0,(xx+yy+d)/2),l2=Math.max(0,(xx+yy-d)/2),angle=.5*Math.atan2(2*off,xx-yy)+B[2];
  ctx.beginPath();const ep=xy(estimate);ctx.ellipse(ep[0],ep[1],2*Math.sqrt(l1)*scale,2*Math.sqrt(l2)*scale,-angle,0,Math.PI*2);ctx.fillStyle='#a8a2ff20';ctx.fill();ctx.strokeStyle='#a8a2ff99';ctx.stroke();
 }
 if(overlays)state.sensors.tof.forEach((p,i)=>{if(p&&p.value!==null&&state.time-p.time<.2)line([transform(B,c.shell_length/2,(i?-1:1)*c.tof_baseline/2),transform(B,c.shell_length/2+p.value,(i?-1:1)*c.tof_baseline/2)],colors.target,2)});
 ctx.fillStyle=colors.text;ctx.font='11px system-ui';ctx.fillText(t('Dashed outline = collision footprint'),14,18);
}
function plot(id,series,threshold=null,min=-Infinity,max=Infinity){const [ctx,W,H]=canvas(id),hist=state.history;const l=38,r=10,top=12,bottom=24,pw=W-l-r,ph=H-top-bottom;const end=Math.max(10,state.time),start=Math.max(0,end-30),samples=hist.filter(s=>s.time>=start);let values=samples.flatMap(s=>series.map(k=>k.value(s))).filter(Number.isFinite);if(threshold!==null)values.push(threshold);let lo=Math.max(min,Math.min(0,...values)),hi=Math.min(max,Math.max(.01,...values));if(hi<=lo)hi=lo+.1;const pad=(hi-lo)*.12;lo-=pad;hi+=pad;const px=t=>l+(t-start)/(end-start)*pw,py=v=>top+(hi-v)/(hi-lo)*ph;ctx.font='9px system-ui';ctx.fillStyle=colors.text;for(let i=0;i<3;i++){const v=lo+(hi-lo)*i/2,y=py(v);ctx.strokeStyle=colors.grid;ctx.beginPath();ctx.moveTo(l,y);ctx.lineTo(W-r,y);ctx.stroke();ctx.fillText(Math.abs(v)<1?v.toFixed(2):v.toFixed(0),1,y+3)}for(let i=0;i<4;i++){const t=start+(end-start)*i/3;ctx.fillText(t.toFixed(0)+'s',px(t)-5,H-5)}if(threshold!==null){ctx.setLineDash([3,3]);ctx.strokeStyle=colors.target;ctx.beginPath();ctx.moveTo(l,py(threshold));ctx.lineTo(W-r,py(threshold));ctx.stroke();ctx.setLineDash([])}for(const s of series){ctx.beginPath();let first=true;for(const row of samples){const value=s.value(row);if(!Number.isFinite(value)){first=true;continue}if(first){ctx.moveTo(px(row.time),py(value));first=false}else ctx.lineTo(px(row.time),py(value))}ctx.strokeStyle=s.color;ctx.lineWidth=1.7;ctx.stroke()}}
function drawPlots(){if(!$('debug').open)return;plot('gap-chart',[{value:s=>s.shell_gap*100,color:colors.b}],state.config.park_gap*100);plot('angle-chart',[{value:s=>s.heading_error,color:colors.estimate}],5);plot('wheel-chart',[{value:s=>s.left_speed,color:colors.a},{value:s=>s.right_speed,color:colors.b}])}
async function download(path,name){try{const response=await fetch('/api/'+path);if(!response.ok)throw Error('Export failed');save(await response.blob(),name)}catch(e){showError(e.message)}}
function save(blob,name){const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}
buildForm();
localizeStatic();
$('language').onclick=()=>{language=language==='zh'?'en':'zh';try{localStorage.setItem('convoy-language',language)}catch{}localizeStatic();showError(errorMessage);if(state)render();else renderGamepad()};
$('scenario').onchange=()=>{const scenario=$('scenario').value;$('scenario').blur();reset({...state.config,scenario})};
$('overlays').onchange=drawWorld;
$('debug').addEventListener('toggle',()=>{if(state)drawPlots()});
$('run').onclick=toggleRun;
$('step').onclick=()=>{pause();advance(1)};$('second').onclick=()=>{pause();advance(50)};
$('reset').onclick=()=>reset(state.config);$('apply').onclick=()=>{try{reset(getForm())}catch(e){showError(e.message)}};
$('defaults').onclick=()=>reset(defaults);
document.querySelectorAll('[data-fault]').forEach(b=>b.onclick=async()=>{try{state=await api('fault',{name:b.dataset.fault,enabled:!state.faults[b.dataset.fault]});render()}catch(e){showError(e.message)}});
$('export-csv').onclick=()=>download('csv','convoy-run.csv');$('export-json').onclick=()=>download('export','convoy-run.json');
$('save-config').onclick=()=>{try{save(new Blob([JSON.stringify(getForm(),null,2)],{type:'application/json'}),'convoy-setup.json')}catch(e){showError(e.message)}};
$('load-config').onclick=()=>$('config-file').click();$('config-file').onchange=async e=>{try{const file=e.target.files[0];if(file)await reset(JSON.parse(await file.text()))}catch(err){showError(err.message)}e.target.value=''};
new ResizeObserver(()=>{if(state){drawWorld();drawPlots()}}).observe($('world'));
Promise.all([api('capabilities'),api('state')]).then(([caps,s])=>{inputSource=caps.input_source;state=s;defaults=structuredClone(s.config);setForm(s.config);render();pollGamepad()}).catch(e=>showError(e.message));

function renderGamepad(){
 const p=gamepad,connected=!!p?.connected;
 $('input-help').textContent=t(keyboardMode()?'W/S or ↑/↓: drive/brake/reverse · A/D or ←/→: steer/pivot · F: follow · Space: stop · P: pause':'RT: throttle · LT: brake/reverse · Left stick: steer/pivot · A: follow · B: stop · Start: run/pause');
 $('stop-all').textContent=t(keyboardMode()?'Stop both (Space)':'Stop both (B)');
 $('pad-device').textContent=keyboardMode()?t('Keyboard'):inputSource==='browser'?t('Browser controller {slot}',{slot:(p?.slot||0)+1}):p?.supported?t('Controller {slot} (Windows XInput)',{slot:p.slot+1}):t('Windows XInput is unavailable on this host');
 $('pad-status').textContent=t(keyboardMode()?'Keyboard ready':connected?'Connected':'Not connected');
 $('pad-status').style.color=connected?colors.target:'#a11825';
 const [x]=p?.axes||[0];const [lt,rt]=p?.triggers||[0,0];
 $('pad-values').textContent=t('Throttle {gas}% · Brake {brake}% · Steering {turn}%',{gas:Math.round(rt*100),brake:Math.round(lt*100),turn:Math.round(x*100)});
 $('pad-hint').textContent=keyboardMode()?t(state?.state==='SAFE_STOP'?'Stopped · Reset required':!running?'Press a movement key to drive.':state.following_enabled?'Follower enabled':'Follower stopped; press F to follow'):!manualMode()?'':t(state?.state==='SAFE_STOP'?'Stopped · Reset required':!connected?(inputSource==='browser'?'Connect a controller and press a button, or select an automatic mode.':'Connect an XInput-compatible controller.'):!running?(pauseHint||'Press Start or Run to drive.'):state?.manual?.ready===false?'Release triggers and center steering to drive':state.following_enabled?'Follower enabled':'Follower stopped; press A to follow');
}
async function stopBoth(){if(stopping)return;keyboardKeys.clear();pause();stopping=true;try{while(busy)await new Promise(r=>setTimeout(r,10));state=await api('stop',{});render()}catch(e){showError(e.message)}finally{stopping=false}}
async function pollGamepad(){
 try{
  const p=keyboardMode()?readKeyboard(keyboardKeys):inputSource==='browser'?readBrowserGamepad(state?.config.gamepad_slot||0):await api('gamepad'),was=gamepad;gamepad=p;renderGamepad();
  const focused=!document.hidden;
  if(manualMode()&&!keyboardMode()&&focused&&previousButtons){
   if(p.buttons.b&&!previousButtons.b)await stopBoth();
   else if(p.buttons.start&&!previousButtons.start)toggleRun();
   else if(p.buttons.a&&!previousButtons.a)await toggleFollowing();
  }
  if(manualMode()&&!keyboardMode()&&was?.connected&&!p.connected&&running){await stopBoth();pause();showError('Controller disconnected. Reconnect and reset before driving.');}
  previousButtons=focused?p.buttons:null;
 }catch(e){gamepad=null;renderGamepad();if(manualMode()&&running){pause();showError('Controller connection unavailable. Check the simulator server.')}}
 setTimeout(pollGamepad,80);
}
async function toggleFollowing(){try{while(busy)await new Promise(r=>setTimeout(r,10));state=await api('following',{enabled:!state.following_enabled});render()}catch(e){showError(e.message)}}
$('follow-toggle').onclick=toggleFollowing;
$('stop-all').onclick=stopBoth;

document.addEventListener('visibilitychange',()=>{if(document.hidden){keyboardKeys.clear();previousButtons=null;if(manualMode())pause('Page hidden: press Run or Start to continue.')}});

function freshSeed(previous){const value=new Uint32Array(1);crypto.getRandomValues(value);return (previous+1+value[0]%9999999)%10000000}
$('random-start').onclick=()=>{if(state)reset({...state.config,random_start:true,start_seed:freshSeed(state.config.start_seed)})};
$('random-path').onclick=async()=>{if(state&&await reset({...state.config,scenario:'random_path',path_seed:freshSeed(state.config.path_seed)}))toggleRun()};
const movementKeys=new Set(['KeyW','KeyS','KeyA','KeyD','ArrowUp','ArrowDown','ArrowLeft','ArrowRight']);
document.addEventListener('keydown',event=>{
 if(event.ctrlKey||event.metaKey||event.altKey||keyboardEditing(event.target)||document.hidden)return;
 if(event.code==='Space'){event.preventDefault();if(!event.repeat)stopBoth();return}
 if(!keyboardMode()||resetting)return;
 if(movementKeys.has(event.code)){event.preventDefault();keyboardKeys.add(event.code);if(!running&&!event.repeat)toggleRun()}
 else if(event.code==='KeyF'){event.preventDefault();if(!event.repeat)toggleFollowing()}
 else if(event.code==='KeyP'){event.preventDefault();if(!event.repeat)toggleRun()}
});
document.addEventListener('keyup',event=>{keyboardKeys.delete(event.code)});
window.addEventListener('blur',()=>{keyboardKeys.clear();if(keyboardMode())pause('Window lost focus: press a movement key to continue.')});
document.addEventListener('focusin',event=>{if(keyboardMode()&&keyboardEditing(event.target)){keyboardKeys.clear();if(running)pause()}});
