// R06: passive lift-off body, chassis-carried equipment, printed keys and straps.
// Units mm. PLA fit prototype: no fatigue, strength or physical fit qualification.
const {Manifold:M,CrossSection:CS}=globalThis.robotManifold;
const B=(s,c)=>M.cube(s,true).translate(c),C=(d,h,c)=>M.cylinder(h,d/2,d/2,32,true).translate(c);
const HY=(d,h,c)=>C(d,h,[0,0,0]).rotate([90,0,0]).translate(c);
const HX=(d,h,c)=>C(d,h,[0,0,0]).rotate([0,90,0]).translate(c);
const U=(...s)=>M.union(s.flat()),D=(...s)=>M.difference(s.flat());
const pose=(s,a,o)=>s.rotate([90,0,0]).rotate([0,0,a]).translate(o);
const parts=[];
const add=(name,shape,group,extra={})=>{parts.push({name,shape,group,qty:1,rotation:[0,0,0],note:'R06 PLA trial. Retention and fit require physical testing.',...extra});return shape;};
const faces=[{a:0,origin:[80,-151,50],size:50},{a:0,origin:[-80,-151,50],size:50},{a:270,origin:[-122.6,61,80],size:80},{a:180,origin:[-60,139,80],size:80},{a:180,origin:[60,139,80],size:80},{a:90,origin:[122.6,61,80],size:80}];
function rail(size,top){
 const half=(size*1.25+6)/2,inside=half+.25,outside=inside+6.25,ledge=half-2,bottom=-half-1.5,a=[];
 for(const s of [-1,1])a.push(B([6.25,top-bottom,5.8],[s*(inside+outside)/2,(top+bottom)/2,-.5]),B([outside-ledge,top-bottom,2.2],[s*(outside+ledge)/2,(top+bottom)/2,-4.5]));
 return U(a,B([2*outside,1.25,8],[0,bottom+.625,-1.6]));
}
// Asymmetric T profile prevents reversal. Insert vertically, then cross-key below base.
function tenon(x,y,z0,z1,w=16,l=10,clear=0){
 return U(B([w+2*clear,l/2+2*clear,z1-z0],[x,y-l/4,(z0+z1)/2]),B([w-6+2*clear,l/2+2*clear,z1-z0],[x,y+l/4,(z0+z1)/2]));
}
function crossKey(x,y,z,w,name,axisY=false){
 let k=B([w+10,3,4],[0,0,z]);
 k=U(k,B([3,9,6],[(w+13)/2,0,z+(z>0?1:-1)]));
 // Tie-hole can tether the key against vibration until interference fit is tested.
 k=D(k,C(2.2,12,[(w+13)/2,0,z]));
 if(axisY)k=k.rotate([0,0,90]);k=k.translate([x,y,0]);
 return add(name,k,'key',{printShape:k,note:'Slide key horizontally. Tether through pull-tab hole with cord or narrow tie; friction alone is unqualified.'});
}
function build(){
 parts.length=0;
 const previous=require('./r05_components').build();
 const old=previous.parts,get=n=>old.find(p=>p.name===n).shape;
 for(const p of old){
  if(p.group.startsWith('tag_')||p.name.startsWith('FIT_'))parts.push({...p});
  else if(p.group==='reference'||p.group==='clearance'){
   let shape=p.shape;
   if(/battery|DFR0946/.test(p.name))shape=shape.translate([0,0,4.3]);
   if(/REF_uwb/.test(p.name))for(const dx of [-12.5,12.5]){
    const x=p.name.endsWith('_-95')?-95:95;shape=D(shape,HY(3.2,8,[x+dx,70,113]));
   }
   parts.push({...p,shape});
  }
 }
 let base=B([224,254,4],[0,0,2]);
 for(const s of [-1,1]){
  base=D(base,B([31.5,76,20],[s*90.25,-52,2]),B([34,6,20],[s*54,-83,4]));
  for(const y of [-125,125])base=U(base,B([24,18,4],[s*108,y,2]),B([4,12,4],[s*119,y,6]));
  base=U(base,B([16,24,4],[s*113.8,-107,2]));
  let arch=U(B([35,80,3],[s*91,-52,24]),B([3,80,20],[s*107,-52,14]),B([10,14,12],[s*110,-25,30]));
  arch=D(arch,B([14,5,4],[s*110,-25,31]));base=U(base,arch);
 }
 // Mainboard uses its four existing holes, insulating support posts and narrow ties.
 for(const x of [-66,66])for(const y of [-76,36]){
  base=U(base,C(9,10,[x,y,9]));base=D(base,C(3.5,24,[x,y,8]),C(3.5,16,[Math.sign(x)*75,y,2]));
 }
 // Caster spacer and caster are clamped by ties through the published 40 mm pattern.
 let spacer=get('11_caster_spacer');
 for(const x of [-20,20])base=D(base,C(4.5,14,[x,99,2]),B([3.5,8,14],[Math.sign(x)*30,99,2]));
 add('11_caster_tie_spacer',spacer,'running',{note:'Use narrow nylon ties through caster flange holes, spacer and base; inspect flange fit. Retain existing 23.5 mm height. Not load-tested.'});
 // Common removable equipment anchoring; all receivers are on the chassis.
 function attach(shape,x,y,name,w=16,l=10,top=4){
  base=D(base,tenon(x,y,-10,16,w,l,.3));
  let foot=tenon(x,y,-6,top,w,l);
  const axisY=/shell_latch|switch/.test(name);
  foot=D(foot,B(axisY?[3.5,l+30,4.5]:[w+30,3.5,4.5],[x,y,-2.3]));
  crossKey(x,y,-2.3,axisY?l:w,'KEY_'+name,axisY);
  return U(shape,foot);
 }
 // Original motor saddles now lock from below with two printed transverse keys.
 for(const s of [-1,1]){
  let saddle=get(s<0?'09_motor_saddle_left':'10_motor_saddle_right');
  for(const [x,y]of [[s*62,-90],[s*54,-8]]){
   base=D(base,tenon(x,y,-4,14,16,8,.3));
   let foot=tenon(x,y,-1,10,16,8);foot=D(foot,B([46,3.5,4.5],[x,y,6.3]));
   saddle=U(saddle,foot);crossKey(x,y,6.3,16,`KEY_motor_${s}_${y}`);
  }
  add('09_motor_saddle_'+s,saddle,'running',{note:'Two positive cross keys secure each saddle to base. Strap actual motor in cradle; retain purchased hub locking hardware if needed.'});
 }
 // Raised power floor leaves room for caster tie heads and lift-out access.
 let power=get('03_power_cassette').translate([0,0,4.3]);
 for(const x of [-88,74]){
  power=U(power,B([18,16,4.3],[x,77,6.15]));power=attach(power,x,77,'power_'+x,14,10,8.4);
 }
 add('03_power_cassette',power,'power',{note:'Two keyed chassis feet; battery and converter use independent hook-and-loop straps. Hardware references raised 4.3 mm; measured battery assembly remains 71 mm high.'});
 // Single phone tray/bridge, with soft padding and straps instead of jaw screws.
 const px=-34.18;
 let phone=U(B([32,12,4],[0,-97,6]),B([28,8,45],[0,-97,30.5]),B([28,48.5,4],[0,-76.75,51]),B([28,8,72],[0,-56.5,89]),B([174,4,56],[px,-62.5,83]),B([170,24,4],[px,-74.5,55]),B([170,2,5],[px,-82,59.5]));
 for(const x of [px-65,px+65])phone=D(phone,B([5,16,20],[x,-66,90]),B([5,20,8],[x,-74.5,55]));
 phone=attach(phone,0,-97,'phone',22,10);
 add('05_phone_strap_bridge',phone,'phone',{printShape:phone.rotate([-90,0,0]),note:'Fixed nominal offset, open ends accommodate padding/case adjustment. Use two straps and non-slip padding. No screw-adjustable jaws.'});
 // Front equipment module: all optical seats carried by a keyed bridge from base.
 let frontMount=U(B([70,22,4],[0,-128,6]),B([26,18,4],[0,-119,6]),B([39,3,46],[0,-141.8,50]));
 for(const s of [-1,1])frontMount=U(frontMount,B([6,12,50],[s*17,-136,29]));
 for(const x of [-28,28]){
  frontMount=U(frontMount,B([23,3,34],[x,-142.5,-5]),B([23,15,4],[x,-136.5,-20]),B([8,10,29],[x,-132.3, -6.5]));
  for(const dx of [-7.5,7.5])frontMount=D(frontMount,B([3,12,12],[x+dx,-142.5,-8]));
 }
 for(const x of [-16,16])frontMount=D(frontMount,B([3,16,16],[x,-141.8,50]));
 frontMount=attach(frontMount,0,-119,'front_sensors',22,10);
 add('16_front_sensor_bridge',frontMount,'sensors',{printShape:frontMount.rotate([-90,0,0]),note:'Front ESP and both ToFs use soft straps. Entire module stays on chassis when body lifts. Verify actual boards and lens clearance.'});
 let rearMount=U(B([32,12,4],[0,119,6]),B([32,9,4],[0,125.2,6]),B([39,3,46],[0,129.8,8]));
 for(const x of [-16,16])rearMount=D(rearMount,B([3,12,16],[x,129.8,8]));
 rearMount=attach(rearMount,0,119,'rear_esp',22,10);
 add('16_rear_esp_bridge',rearMount,'sensors',{printShape:rearMount.rotate([90,0,0]),note:'Rear ESP fixed to keyed chassis bridge with straps; no shell attachment.'});
 // Chassis towers replace roof-carried UWB fixtures. Only passive hoods remain on roof.
 for(const s of [-1,1]){
  const x=s*95;
  let tower=U(B([20,16,4],[s*106,125,6]),B([10,8,104],[s*106,125,56]),B([10,55,6],[s*106,101.5,105]),B([34,5,12],[x,74,113]));
  tower=U(tower,B([34,12,6],[s*100,78,105]));
  for(const dx of [-12.5,12.5]){
   tower=U(tower,HY(7,1.4,[x+dx,71.5,113]));tower=D(tower,HY(3.6,16,[x+dx,74,113]));
  }
  // Two guides touch only the bare carrier edges below the antenna extension.
  for(const dx of [-18,18])tower=U(tower,B([3,5,32],[x+dx,73.3,123]));
  tower=attach(tower,s*106,125,'uwb_'+s,14,10);
  add('17_uwb_chassis_tower_'+s,tower,'uwb',{printShape:tower.rotate([90,0,0]),note:'Nylon ties through the two existing carrier holes and support bores. Antenna is untouched. Lift-off roof has clearance around this fixed assembly.'});
 }
 // Switch body held by a cradle and strap; existing bushing nut is unnecessary here.
 let sw=U(B([22,24,3],[-110,80,8.5]),B([3,24,18],[-99.5,80,16]),B([22,3,18],[-110,69.5,16]),B([22,3,18],[-110,90.5,16]));
 for(const y of [69.5,90.5])sw=D(sw,B([6,6,3],[-110,y,16]));
 sw=U(sw,B([18,14,4],[-107,80,6]));sw=attach(sw,-107,80,'switch',12,10);
 add('16_switch_cradle',sw,'sensors',{note:'Strap actual switch body into cradle. Shell access is an open-bottom notch so any protruding toggle clears during lifting.'});
 // Replaceable PLA shell latches: long flexure, shallow engagement; test before fleet printing.
 for(const s of [-1,1]){
  let latch=U(B([12,12,4],[s*115,-107,6]),B([1.2,10,32],[s*120.8,-107,23]),B([4,10,3],[s*119.4,-107,8]));
  const hook=new CS([[[120.2,34],[123.3,34],[123.3,36],[121.4,39],[120.2,39]]]).extrude(8).rotate([90,0,0]).translate([0,-103,0]);
  latch=U(latch,s>0?hook:hook.mirror([1,0,0]));
  latch=attach(latch,s*115,-107,'shell_latch_'+s,10,8);
  add('19_shell_latch_'+s,latch,'latch',{printShape:latch.rotate([0,90,0]),note:'PLA replaceable flexure: 32 mm length, 1.2 thickness, ~0.7 mm nominal hook overlap. Press inward through side window before lifting; no fatigue rating.'});
 }
 add('01_chassis',base,'structure',{printShape:base,note:'Flat base down; review support under wheel-guard roofs. All equipment receivers and wire guards are chassis features. No metal assembly screws.'});
 // Passive body tub: walls, sloped cabin and bumper permanently printed together.
 const profile=[[-153.4,-32],[141.4,-32],[141.4,138],[-77.4,138],[-112.4,92],[-153.4,92]];
 const sheet=new CS([profile]).extrude(2.4).rotate([90,0,90]);
 let body=U(sheet.translate([122.6,0,0]),sheet.translate([-125,0,0]),B([245.2,2.4,170],[0,140.2,53]),B([245.2,2.4,124],[0,-152.2,30]));
 for(const p of faces){
  body=D(body,pose(B([p.size*1.25+2,p.size*1.25+2,24],[0,0,0]),p.a,p.origin));
  body=U(body,pose(rail(p.size,p.size===50?42:58),p.a,p.origin));
 }
 for(const s of [-1,1]){
  body=D(body,HX(71,30,[s*123,-52,-15]),B([24,20,12],[s*123,-107,36]));
  for(const y of [-125,125])body=U(body,B([7.2,12,3],[s*119.2,y,9.5]),B([2,12,10.2],[s*114.7,y,15.9]));
 }
 body=D(body,B([26,24,22],[0,-151,50]),B([26,24,22],[0,139,8]),B([28,24,74],[-123,80,5]));
 for(const x of [-28,28])body=D(body,B([13,24,13],[x,-151,-8]));
 const slope=new CS([[[-110,92],[-75,138],[-77.4,138],[-112.4,92]]]).extrude(245.2).rotate([90,0,90]).translate([-122.6,0,0]);
 body=U(body,D(slope,B([40,60,26],[30,-95,117.145])),B([240,4.2,12],[0,-155.3,-19]));
 // Roof/hood locating ledges. Panels lift off for tag service without screw fasteners.
 for(const s of [-1,1])for(const y of [-45,125])body=U(body,B([4,y===125?6:16,4],[s*120.6,y,136]));
 body=U(body,B([28,12.4,4],[0,-145,90]));
 for(const x of [-85,85])body=U(body,B([14,10,4],[x,-116,90]));
 for(const s of [-1,1])body=D(body,B([24,14,6.4],[s*123,-20,121.2]));
 for(const x of [-20,20])body=D(body,B([14,24,6.4],[x,-151,75.2]));
 add('20_lift_off_body',body,'shell',{note:'Passive one-piece tub; press two side latches and lift vertically. No wires attach to it. Roof and hood are separate locating lids for tag access.'});
 let roof=B([250,218.8,4],[0,32,140]);
 for(const x of [-95,95]){
  roof=D(roof,B([40,38,22],[x,70,140]));
  const cap=D(B([44,42,24],[x,70,154]),B([40,38,26],[x,70,151]));roof=U(roof,cap);
 }
 for(const s of [-1,1])for(const y of [-45,125])roof=U(roof,B([1.6,y===125?6:14,9],[s*117.5,y,133.5]));
 for(const s of [-1,1]){
  let hook=new CS([[[120.2,118],[121.4,118],[123.3,121],[123.3,124],[120.2,124]]]).extrude(8).rotate([90,0,0]).translate([0,-16,0]);
  if(s<0)hook=hook.mirror([1,0,0]);
  roof=U(roof,hook,B([1.2,8,20.2],[s*120.8,-20,128.1]));
 }
 for(const x of [-40,-25,-10,10,25,40])roof=D(roof,B([4,65,14],[x,15,140]));
 for(const p of faces.slice(2))roof=U(roof,pose(B([12,4.6,3.2],[0,55.7,-1.6]),p.a,p.origin));
 add('21_locating_roof',roof,'roof',{printShape:roof.rotate([90,0,0]),note:'Print on straight front edge with brim and reviewed local supports under pods. Passive roof; press side windows at Y=-20 and lift. No electronic device is attached.'});
 let hood=new CS([[[-153.4,92],[-113,92],[-110,96],[-153.4,96]]]).extrude(250).rotate([90,0,90]).translate([-125,0,0]);
 hood=D(hood,slope);
 for(const p of faces.slice(0,2))hood=U(hood,pose(U(B([12,7.55,3.2],[0,38.425,-1.6]),B([12,2,5.6],[0,43,-.4])),p.a,p.origin));
 for(const x of [-85,85])hood=U(hood,B([1.6,18,7],[x,-132,88.5]));
 for(const x of [-20,20]){
  const hook=new CS([[[-2.4,72],[-1.2,72],[.7,75],[.7,78],[-2.4,78]]]).extrude(8).rotate([90,0,0]).translate([0,4,0]).rotate([0,0,-90]).translate([x,-151,0]);
  hood=U(hood,hook,B([8,1.2,20.2],[x,-149.2,82.1]));
 }
 add('26_locating_hood',hood,'shell',{printShape:hood.rotate([180,0,0]),note:'Passive hood with two shallow front latches. Press inward and lift for front tag service.'});
 // Standalone clearance/retention samples. Do not print a whole shell to tune a latch.
 const finger=U(B([8,8,3],[0,0,1.5]),B([1.2,8,32],[0,0,19]),B([2.5,8,3],[.65,0,33.5]));
 add('FIT_PLA_flexure',finger,'coupon',{printShape:finger.rotate([90,0,0]),note:'Screen flexure behavior in actual PLA; small sample is not a fatigue or load qualification.'});
 for(const g of [.2,.3,.4])add('FIT_T_socket_'+Math.round(g*100),D(B([28,24,4],[0,0,2]),tenon(0,0,-2,8,16,10,g)),'coupon');
 add('FIT_T_tenon',tenon(0,0,-6,4,16,10),'coupon');
 add('FIT_latch_chassis_section',base.intersect(B([30,50,4],[112,-115,2])),'coupon',{note:'Use with actual right-hand body latch, its key, and the mating shell section.'});
 const shellSample=body.intersect(B([14,50,60],[119,-115,22]));
 add('FIT_latch_shell_section',shellSample,'coupon',{printShape:shellSample.rotate([0,90,0]),note:'Actual right-side shell interface: place on chassis sample, click latch, press through window to remove.'});
 const parameters={...previous.parameters,revision:'R06 PLA keyed chassis / passive shell prototype',material:'PLA',new_metal_assembly_screws:0,existing_hub_fasteners_excluded:true,body_latch_count:2,lid_latch_count:4,all_electronics_on_chassis:true,power_height_offset_from_R05_mm:4.3,uwb_front_rear_reversal_not_supported_in_R06:true,latch_tested:false,body_removal:'Release two lower side flexures; lift vertically; no wiring disconnect',roof_hood_retention:'locating ribs plus two shallow latches per lid',joint_clearance_per_side_mm:.3};
 return {parameters,parts,tagLayout:previous.tagLayout};
}
module.exports={build};
