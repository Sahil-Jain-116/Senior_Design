// ECE445 three identical robots. Units: mm. +Y rear, +Z up, X across axle.
// Editable JSCAD source. Prototype R01: fit checks required before fleet printing.
const j = require(process.env.JSCAD_MODELING || '@jscad/modeling');
const {cuboid,cylinder,roundedRectangle,sphere}=j.primitives;
const {extrudeLinear}=j.extrusions;
const {translate,rotateX,rotateY,rotateZ}=j.transforms;
const {union,subtract}=j.booleans;
const P={wheel_d:65,wheel_w:25,base_w:190,base_l:240,base_t:4,
  axle_y:-52,axle_z:-15,wheel_x:111,pcb_y:-40,pcb_z:14,
  battery_x:31,battery_y:73,battery_w:104,battery_l:82,
  phone_w:74.29,phone_h:163.64,phone_t:8.87,phone_shift:23,
  phone_bottom:76,phone_y:-30,phone_clear_w:80,phone_clear_t:14,
  m3:3.5,m4:4.5,bed:[330,320,325]};
const B=(size,center)=>cuboid({size,center});
const C=(d,h,center)=>cylinder({radius:d/2,height:h,center,segments:40});
const R=(w,l,t,r=4,center=[0,0,0])=>translate([center[0],center[1],center[2]-t/2],extrudeLinear({height:t},roundedRectangle({size:[w,l],roundRadius:r,segments:24})));
const hx=(d,l,p)=>translate(p,rotateY(Math.PI/2,C(d,l,[0,0,0])));
const hy=(d,l,p)=>translate(p,rotateX(Math.PI/2,C(d,l,[0,0,0])));
const slot=(len,d,h,p,axis='x')=>{
  const s=union(B([len-d,d,h],[0,0,0]),C(d,h,[-(len-d)/2,0,0]),C(d,h,[(len-d)/2,0,0]));
  return translate(p,axis==='y'?rotateZ(Math.PI/2,s):s);
};
const slotY=(len,d,depth,p)=>translate(p,rotateX(Math.PI/2,slot(len,d,depth,[0,0,0])));
const parts=[];
const add=(name,shape,group,qty=1,rotation=[0,0,0],note='')=>{
  parts.push({name,shape,group,qty,rotation,note}); return shape;
};
const pcbholes=[[-66,-96],[66,-96],[-66,16],[66,16]];
const coverholes=[[-84,-103],[84,-103],[-84,19],[84,19]];

function build(){
 parts.length=0;
 let base=R(P.base_w,P.base_l,P.base_t,9,[0,0,2]);
 // Side ribs and open rear battery bay; the battery is removable from above.
 base=union(base,B([4,214,8],[-92,0,7]),B([4,214,8],[92,0,7]));
 const holes=[];
 for(const [x,y] of [...pcbholes,...coverholes]) holes.push(C(P.m3,40,[x,y,5]));
 // Two parallel slots per motor saddle permit lateral positioning.
 for(const side of [-1,1]){
   holes.push(slot(8,P.m3,16,[side*82,-90,2]),slot(16,P.m3,16,[side*74,-8,2]));
   holes.push(B([34,6,22],[side*74,-83,4]));
 }
 // Caster and motor height adjustment are separate from the PCB support geometry.
 for(const x of [-20,20])holes.push(C(P.m4,20,[x,99,0]));
 // Rear battery retention straps, 20 mm nominal webbing.
 for(const x of [-20,82]) for(const y of [49,80])holes.push(B([4,23,18],[x,y,2]));
 // Regulator straps and front sensor/camera mounting grid.
 for(const x of [-84,-38])for(const y of [56,89])holes.push(B([3.5,14,15],[x,y,2]));
 for(const x of [-52,52])for(const dx of [-10,10])holes.push(C(P.m3,18,[x+dx,-111,2]));
 for(const x of [-10,10])holes.push(C(P.m3,18,[x,-111,2]));
 for(const x of [-73,-53])holes.push(C(P.m3,18,[x,114,2]));
 // UWB mast feet; leave the antenna above and outboard of the electronics.
 // Wire passages remain inboard of the protective side ribs.
 for(const x of [-77,77])holes.push(slot(22,7,18,[x,-6,2],'y'));
 base=subtract(base,...holes);
 add('01_base',base,'structure',1,[0,0,0],'190 x 240 mm. Print bottom down. Wheel track is provisional.');
 // PCB supports are separate, allowing access to mounting fasteners.
 for(let i=0;i<pcbholes.length;i++){
  const [x,y]=pcbholes[i];
  add('02_pcb_standoff_'+(i+1),subtract(C(9,10,[x,y,9]),C(P.m3,14,[x,y,9])),'structure');
 }
 // Open rear bay boundary; exact battery/plate dimensions have not been measured.
 const bx=P.battery_x,by=P.battery_y;
 let tray=union(R(110,88,2.4,5,[bx,by,5.2]),B([3,82,6],[bx-53.5,by,9]),B([3,82,6],[bx+53.5,by,9]),B([110,3,6],[bx,by+42.5,9]));
 for(const x of [-20,82])for(const y of [49,80])tray=subtract(tray,B([5,23,20],[x,y,7]));
 // Four bolts hold the removable tray; their corresponding base holes are added below.
 const trayholes=[[bx-43,by-33],[bx+43,by-33],[bx-43,by+33],[bx+43,by+33]];
 for(const [x,y]of trayholes){tray=subtract(tray,C(P.m3,24,[x,y,5]));base=subtract(base,C(P.m3,20,[x,y,2]));}
 for(const x of [-20,20])tray=subtract(tray,C(10,12,[x,99,5]));
 parts[0].shape=base;
 add('03_battery_tray',tray,'structure',1,[0,0,0],'104 x 82 mm usable region. Verify the plate fits. Use two straps and a non-slip pad.');
 // Cover is an inverted tray with an open back for wiring and battery service.
 let cover=subtract(R(170,132,49,6,[0,-40,34.5]),R(164.4,126.4,49,3,[0,-40,30.5]));
 cover=union(cover,B([164.4,6,6],[0,-34,54]),B([8,126.4,6],[0,-40,54]));
 // Four mm roof with crossed ribs carries the phone load to the outer walls.
 cover=subtract(cover,B([120,12,34],[0,26,27]));
 for(const side of [-1,1])for(const y of [-82,-62,-42,-22])cover=subtract(cover,B([12,13,19],[side*84,y,30]));
 // Front apertures for ToF and camera wiring; sensors mount externally.
 for(const x of [-52,0,52])cover=subtract(cover,B([30,12,25],[x,-105,29]));
 // Screw tabs have 49 mm long compression posts; loads bypass the PCB.
 for(const [x,y]of coverholes){
   let post=union(C(11,55,[x,y,31.5]),B([10,12,5],[x,y,56.5]));
   post=subtract(post,C(P.m3,70,[x,y,30]));cover=union(cover,post);
 }
 for(const [x,y]of coverholes)cover=subtract(cover,C(P.m3,74,[x,y,30]));
 // Top vents stay clear of the phone pivot and locking screw.
 for(const x of [-58,-46,46,58])cover=subtract(cover,slot(34,4,10,[x,-60,58],'y'));
 cover=subtract(cover,C(5.5,15,[0,-34,58]));
 for(const x of [-62,62])for(const dx of [-8,8])cover=subtract(cover,C(P.m3,12,[x+dx,12,58]));
 // Two curved yaw locking slots, +/-25 degrees, centered on the optical-axis target.
 for(const sign of [-1,1]){
   const cuts=[];
   for(let a=-25;a<=25;a+=2.5){const r=a*Math.PI/180;cuts.push(C(3.6,15,[sign*24*Math.cos(r),-34+sign*24*Math.sin(r),58]));}
   cover=subtract(cover,union(cuts));
 }
 add('04_electronics_cover',cover,'cover',1,[Math.PI,0,0],'Print roof down; supports may be needed at post/tab features. Fit all connectors before use.');
 // Portrait phone keeps the camera central without a large lateral phone overhang.
 let mast=union(C(62,5,[0,-34,61.5]),B([28,12,119],[0,-11,121]),B([28,40,6],[0,-4,65]));
 // Broad triangular gussets produced by a hull-like extruded polygon.
 const gusset=extrudeLinear({height:5},j.primitives.polygon({points:[[-5,65],[15,65],[-5,115]]}));
 for(const x of [-14,9])mast=union(mast,translate([x,0,0],rotateZ(Math.PI/2,rotateX(Math.PI/2,gusset))));
 for(const x of [-24,24])mast=subtract(mast,C(P.m3,16,[x,-34,62]));
 mast=subtract(mast,C(5.5,18,[0,-34,62]));
 for(const z of [108,165])mast=subtract(mast,hy(P.m3,26,[0,-11,z]));
 add('05_phone_mast',mast,'phone',1,[0,0,0],'Print disk down; support the rear brace-foot overhang. M5 pivot plus two M3 yaw locks.');
 const shift=P.phone_shift;
 let cradle=union(B([100,4,120],[shift,-19,136]),B([90,21,4],[shift,-29.5,76]),B([90,3,6],[shift,-38.5,80]));
 // Lateral lens centering range +/-35 mm (two bolts prevent rotation).
 for(const z of [108,165])cradle=subtract(cradle,slotY(74,P.m3,20,[shift,-19,z]));
 // Jaw positions adjust independently of the carriage-to-mast offset.
 for(const z of [95,126])for(const side of [-1,1])cradle=subtract(cradle,slotY(19,P.m3,20,[shift+side*37,-19,z]));
 // Screen pads and strap routes remain below the camera cluster.
 for(const x of [-43,43])cradle=subtract(cradle,B([6,15,22],[shift+x,-19,144]));
 add('06_phone_cradle',cradle,'phone',1,[-Math.PI/2,0,0],'Print back flat. Use soft pads. Lens offset 23 mm is a preview assumption, not a measured camera location.');
 for(const side of [-1,1]){
  const x=shift+side*(P.phone_clear_w/2+2);
  let jaw=union(B([5,18,49],[x,-30,110.5]),B([17,4,49],[x-side*6,-23,110.5]),B([8,3,49],[x-side*1.5,-40.5,110.5]));
  for(const z of [95,126])jaw=subtract(jaw,hy(P.m3,14,[shift+side*37,-23,z]));
  add(side<0?'07_phone_jaw_left':'08_phone_jaw_right',jaw,'phone',1,[-Math.PI/2,0,0],'Pad contact faces. Do not tighten onto phone buttons or directly onto glass.');
 }
 // Motor cradles are intentionally isolated fit parts; gearbox dimensions require dry fit.
 for(const side of [-1,1]){
  const x=side*74;
  let saddle=union(B([40,90,3],[x,-49,-28.5]),B([3.8,90,26],[x-18.1,-49,-14]),B([3.8,90,26],[x+18.1,-49,-14]),B([20,40,2.7],[x,-42,-25.65]));
  // Ends form feet against base underside; M3 bolts and nuts clamp the assembly.
  for(const y of [-90,-8]){
    saddle=union(saddle,B([40,8,27],[x,y,-13.5]));
    saddle=subtract(saddle,C(P.m3,40,[x+(y===-90?side*8:0),y,-14]));
  }
  // Remove actual motor envelope from the supports; straps supply retention.
  for(const y of [-61,-37])saddle=subtract(saddle,B([32,4,3.2],[x,y,-28.5]));
  add(side<0?'09_motor_saddle_left':'10_motor_saddle_right',saddle,'running',1,[0,0,0],'PROVISIONAL 32.4 mm wide strap cradle. Verify encoder clearance and axle location before printing the base.');
 }
 // Ball caster: 24 mm published total height. Wheel-ground level is -47.5 mm.
 const spacerH=P.wheel_d/2-P.axle_z-24;
 let spacer=R(54,28,spacerH,4,[0,99,-spacerH/2]);
 for(const x of [-20,20])spacer=subtract(spacer,C(P.m4,spacerH+8,[x,99,-spacerH/2]));
 add('11_caster_spacer',spacer,'running',1,[0,0,0],'Nominal 23.5 mm. Adjust after measuring the motor axle below the chassis.');
 // UWB mounts: holes at x +/-12.5, two fixing points below the antenna region.
 for(const side of [-1,1]){
   const x=side*62;
   let uwb=union(B([34,23,4],[x,12,61]),B([34,4,76],[x,21.5,99]));
   for(const dx of [-8,8])uwb=subtract(uwb,C(P.m3,14,[x+dx,12,60]));
   for(const dx of [-12.5,12.5])uwb=subtract(uwb,hy(P.m3,14,[x+dx,21.5,131]));
   // Central opening reduces material below the fixing bar; no metal near antenna.
   uwb=subtract(uwb,B([19,14,46],[x,21.5,93]));
   add(side<0?'12_uwb_mount_left':'13_uwb_mount_right',uwb,'sensors',1,[-Math.PI/2,0,0]);
 }
 // Universal strap-backed front modules: no false interchangeable ToF hole claim.
 for(const x of [-52,52,0]){
   const w=x===0?39:30;
   let mount=union(B([w,18,3],[x,-111,5.5]),B([w,3,30],[x,-116,20.5]));
   for(const dx of [-10,10])mount=subtract(mount,C(P.m3,12,[x+dx,-111,5]));
   for(const dx of [-w/2+4,w/2-4])mount=subtract(mount,B([3.2,10,15],[x+dx,-116,21]));
   mount=subtract(mount,B([w-12,10,12],[x,-116,26]));
   add(x===0?'16_camera_mount':x<0?'14_tof_mount_left':'15_tof_mount_right',mount,'sensors',1,[0,0,0],'Universal strap mounting; optical aperture stays exposed.');
 }
 let switchStand=union(B([32,12,3],[-63,114,5.5]),B([32,3,60],[-63,118,34]));
 for(const x of [-73,-53])switchStand=subtract(switchStand,C(P.m3,12,[x,114,5]));
 switchStand=subtract(switchStand,hy(6.8,12,[-63,118,50]));
 add('17_power_switch_mount',switchStand,'sensors',1,[0,0,0],'6.8 mm clearance hole for the recorded 6.35 mm toggle-switch bushing. Verify body and terminals.');
 // Reference-only shapes are NOT included in print STL exports.
 let pcb=B([140,120,1.6],[0,P.pcb_y,P.pcb_z+.8]);
 for(const [x,y]of pcbholes)pcb=subtract(pcb,C(3.2,8,[x,y,P.pcb_z]));
 add('REF_mainboard_v04',pcb,'reference');
 add('REF_component_clearance',B([130,110,29],[0,-40,30.1]),'clearance');
 add('REF_battery_and_plate_envelope',B([90,72,78],[31,73,46]),'reference');
 add('REF_DFR0946_envelope',B([39,70,32],[-63,73,20]),'reference');
 add('REF_master_switch_envelope',B([18,20,14],[-63,108,50]),'reference');
 for(const side of [-1,1]){
   add('REF_wheel_'+side,hx(P.wheel_d,P.wheel_w,[side*P.wheel_x,P.axle_y,P.axle_z]),'reference');
   add('REF_motor_'+side,B([20,70.35,18.6],[side*74,-49,-15]),'reference');
   add('REF_motor_encoder_'+side,B([29.86,2,25],[side*74,-83,0]),'reference');
   add('REF_uwb_'+side,B([32,1.6,50.5],[side*62,26.3,152.75]),'reference');
 }
 add('REF_caster',union(C(29,20,[0,99,-spacerH-10]),translate([0,99,-spacerH-16.5],sphere({radius:7.5,segments:24}))), 'reference');
 add('REF_phone',B([P.phone_w,P.phone_t,P.phone_h],[shift,P.phone_y,78+P.phone_h/2]),'reference');
 // The optical center is deliberately schematic; actual offset is user-adjustable.
 add('REF_phone_main_lens',hy(12,4,[0,-34,224]),'reference');
 return {parameters:P,parts};
}
const main=()=>build().parts.filter(p=>p.group!=='clearance').map(p=>p.shape);
module.exports={main,build};
