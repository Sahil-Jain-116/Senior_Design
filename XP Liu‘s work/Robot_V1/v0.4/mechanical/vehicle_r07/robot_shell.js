// R07: flat-print panels and planar equipment ribs. Units mm.
// Raw 1.75 mm filament pins are assembly stock, never printed cylinders.
const {Manifold:M,CrossSection:CS}=globalThis.robotManifold;
const B=(s,c)=>M.cube(s,true).translate(c),C=(d,h,c)=>M.cylinder(h,d/2,d/2,32,true).translate(c);
const HX=(d,h,c)=>C(d,h,[0,0,0]).rotate([0,90,0]).translate(c),HY=(d,h,c)=>C(d,h,[0,0,0]).rotate([90,0,0]).translate(c);
const U=(...s)=>M.union(s.flat()),D=(...s)=>M.difference(s.flat());
const yz=(points,t,x)=>new CS([points]).extrude(t).rotate([90,0,90]).translate([x-t/2,0,0]);
function tenon(x,y,z0,z1,w,l,clear=0){return U(B([w+2*clear,l/2+2*clear,z1-z0],[x,y-l/4,(z0+z1)/2]),B([w-6+2*clear,l/2+2*clear,z1-z0],[x,y+l/4,(z0+z1)/2]));}
function build(){
 const old=require('./r06_components').build(),get=n=>old.parts.find(p=>p.name===n).shape;
 const replaced=/^(01_chassis|03_power_cassette|05_phone_strap_bridge|16_front_sensor_bridge|KEY_front_sensors|17_uwb_chassis_tower_|20_lift_off_body|21_locating_roof|26_locating_hood|KEY_phone$|KEY_uwb_|FIT_latch_shell_section)/;
 const parts=old.parts.filter(p=>!replaced.test(p.name)).map(p=>({...p})),pins=[];
 const add=(name,shape,group,printShape=shape,note='R07 PLA fit prototype; test the mating coupon first.')=>parts.push({name,shape,group,printShape,qty:1,rotation:[0,0,0],note});
 const pin=(name,c,axis,len,retention)=>{const shape=(axis==='X'?HX:axis==='Y'?HY:C)(1.75,len,c);add('STOCK_'+name,shape,'filament_pin');pins.push({name,center_mm:c,axis,cut_length_mm:len,diameter_mm:1.75,retention});};
 let base=get('01_chassis');
 // Detachable guards print inverted on their flat roofs instead of bridging 35 mm.
 for(const s of [-1,1]){
  const x=s*107;
  const oldArch=U(B([35,80,3],[s*91,-52,24]),B([3,80,20],[x,-52,14]),B([10,14,12],[s*110,-25,30]));
  base=D(base,oldArch);
  let guard=U(B([35,80,3],[s*91,-52,24]),B([3,80,20],[x,-52,14]));
  guard=D(guard,HX(3.5,10,[x,-25,17]));
  for(const y of [-84,-20]){
   base=D(base,B([3.6,8.6,12],[x,y,2]));guard=U(guard,B([3,8,10],[x,y,-1]));guard=D(guard,HY(2,18,[x,y,-2.3]));
   pin('guard_'+s+'_'+y,[x,y,-2.3],'Y',14,'Form heads after guard fit; feet bear on chassis.');
  }
  add('02_flat_wheel_guard_'+s,guard,'running',guard.rotate([180,0,0]),'Flat guard roof down; wall and two feet grow upward. Tie hole replaces overhanging cable lug.');
 }
 // Flat power tray and two separate feet: retained battery/DFR0946 elevations.
 let power=get('03_power_cassette').intersect(B([400,400,100],[0,0,58.3]));
 for(const x of [-88,74]){
  const tx=x===74?76.5:x;
  let foot=U(tenon(x,77,-6,4,14,10),M.hull([tenon(x,77,4,4.02,14,10),B([16.6,16,.02],[x,77,8.29])]),B([4,8,5.72],[tx,77,11.14]));
  foot=D(foot,B([44,3.5,4.5],[x,77,-2.3]),HY(2,20,[tx,77,11.8]));
  power=D(power,B([4.6,8.6,16],[tx,77,10]));
  add('04_power_foot_'+x,foot,'power',foot,'T foot down. Taper grows no faster than 45 degrees. Retain original chassis cross-key; filament pin holds tray tongue.');
  pin('power_tray_'+x,[tx,77,11.8],'Y',14,'Head ends after trial; battery and converter use independent straps.');
 }
 add('03_flat_power_tray',power,'power',power,'Flat floor down; feet printed separately. Hardware heights and side-by-side arrangement unchanged.');
 function receiver(x,y,w,l,t,depth){base=U(base,tenon(x,y,0,4,w,l,.3));base=D(base,B([t+.6,depth+.6,16],[x,y,2]));}
 // Front optical module: flat common strap plate and one planar rib.
 receiver(0,-119,22,10,6,10);
 let frontRib=U(B([6,10,86],[0,-119,37]),B([6,18,4],[0,-119,6]),B([6,26.3,6],[0,-127.15,24]),B([6,26.3,6],[0,-127.15,78]));
 frontRib=D(frontRib,HX(2,16,[0,-119,-2.3]));
 let sensorPlate=U(B([39,3,66],[0,-141.8,51]),B([79,3,8],[0,-141.8,16]));
 for(const x of [-28,28]){sensorPlate=U(sensorPlate,B([23,3,35],[x,-141.8,-4.5]));for(const dx of [-7.5,7.5])sensorPlate=D(sensorPlate,B([3,12,12],[x+dx,-141.8,-8]));}
 for(const x of [-16,16])sensorPlate=D(sensorPlate,B([3,12,16],[x,-141.8,50]));
 for(const z of [24,78]){frontRib=U(frontRib,B([6,6.5,6],[0,-143.55,z]));frontRib=D(frontRib,HX(2,16,[0,-144.4,z]));sensorPlate=D(sensorPlate,B([6.6,10,6.6],[0,-141.8,z]));pin('front_plate_'+z,[0,-144.4,z],'X',16,'Form ends after fit.');}
 pin('front_rib',[0,-119,-2.3],'X',14,'Form ends after fit; shoulder carries module weight.');
 add('16_front_planar_rib',frontRib,'sensors',frontRib.rotate([0,90,0]),'Broad X face down; sensor plate plugs into two tongues.');
 add('16_front_flat_plate',sensorPlate,'sensors',sensorPlate.rotate([-90,0,0]),'Rear face down. ESP reference position retained; use 2.2 mm foam spacers behind ToF boards to retain their optical planes. Verify actual boards.');
 // Residual small keyed fittings retain local support; choose broad contact faces.
 for(const p of parts){
  if(p.name==='16_rear_esp_bridge'){p.printShape=p.shape.rotate([-90,0,0]);p.note='Broad seat face down; local support only under rear keyed foot. Keep support away from strap holes.';}
  if(p.name==='16_switch_cradle'){p.printShape=p.shape.rotate([0,90,0]);p.note='Broad side down; inspect small local support below keyed foot.';}
  if(p.name.startsWith('19_shell_latch_')){p.printShape=p.shape.rotate([-90,0,0]);p.note='Broad side down to keep flexure length in the layer plane. Local support at keyed base; remove without nicking flexure.';}
 }
 // Phone: planar 8 mm rib on its broad side; tray on its rear face.
 receiver(0,-97,22,10,8,12);
 let rib=yz([[-103,-6],[-91,-6],[-91,4],[-87,4],[-87,8],[-91,8],[-91,49],[-52.5,49],[-52.5,125],[-60.5,125],[-60.5,53],[-103,53],[-103,8],[-107,8],[-107,4],[-103,4]],8,0);
 rib=D(rib,HX(2,18,[0,-97,-2.3]));
 let tray=U(B([174,4,58],[-34.18,-62.5,82]),B([170,26,4],[-34.18,-73.5,55]));
 for(const x of [-99.18,30.82])tray=D(tray,B([5,16,20],[x,-66,90]),B([5,20,8],[x,-74.5,55]));
 for(const z of [71,103]){rib=U(rib,B([8,7.7,8],[0,-64.35,z]));rib=D(rib,HX(2,20,[0,-65.6,z]));tray=D(tray,B([8.6,14,8.6],[0,-62.5,z]));pin('phone_tray_'+z,[0,-65.6,z],'X',20,'Form small heads on both ends after fit; cut pin for disassembly.');}
 pin('phone_base',[0,-97,-2.3],'X',16,'Form heads after fit; shoulder bears weight, pin prevents withdrawal.');
 add('05_phone_planar_rib',rib,'phone',rib.rotate([0,90,0]),'Broad X face down. Two tray tongues; chassis shoulder bears phone load. Raw filament pins retain joints; use two soft straps.');
 add('06_phone_flat_tray',tray,'phone',tray.rotate([-90,0,0]),'Rear face down. No front lip overhang. Pad and strap phone; keep camera and USB clear.');
 // UWB: planar braced ribs plus separate flat seats; RF position unchanged.
 for(const s of [-1,1]){
  const x=s*106,bx=s*95;receiver(x,125,14,10,6,8);
  let r=yz([[121,-6],[129,-6],[129,4],[133,4],[133,8],[129,8],[129,108],[76.5,108],[76.5,102],[95,102],[121,85],[121,8],[117,8],[117,4],[121,4]],6,x);
  r=U(r,B([6,6,6],[x,73.5,105]));r=D(r,HX(2,16,[x,71,105]),HX(2,16,[x,125,-2.3]));
  let seat=B([39,4,39],[bx,74,119.5]);
  for(const dx of [-18,18])seat=U(seat,B([3,5,32],[bx+dx,73.3,123]));
  for(const dx of [-12.5,12.5]){seat=U(seat,HY(7,1.4,[bx+dx,71.5,113]));seat=D(seat,HY(3.6,16,[bx+dx,74,113]));}
  seat=D(seat,B([6.6,12,6.6],[x,74,105]));
  add('17_uwb_planar_rib_'+s,r,'uwb',r.rotate([0,90,0]),'Broad X face down. Triangular brace is permanent structure, not sacrificial slicer support.');
  add('18_uwb_flat_seat_'+s,seat,'uwb',seat.rotate([-90,0,0]),'Rear face down. Tie through carrier holes; antenna extension stays clear.');
  pin('uwb_base_'+s,[x,125,-2.3],'X',14,'Form heads after fit; shoulder carries load.');pin('uwb_seat_'+s,[x,71,105],'X',18,'Form heads after fit.');
 }
 // Preserve tag rails and every carrier dimension; divide passive tub into panels.
 const oldBody=get('20_lift_off_body'),slope=yz([[-110,92],[-75,138],[-77.4,138],[-112.4,92]],245.2,0);
 let clean=D(oldBody,slope,B([260,4.2,12],[0,-155.3,-19]));
 const faces=[{a:0,o:[80,-151,50],size:50},{a:0,o:[-80,-151,50],size:50},{a:270,o:[-122.6,61,80],size:80},{a:180,o:[-60,139,80],size:80},{a:180,o:[60,139,80],size:80},{a:90,o:[122.6,61,80],size:80}];
 // Chamfer only the back retaining lips. Tag front plane/size and slide width stay fixed.
 for(const f of faces){const half=(f.size*1.25+6)/2,inside=half+.25,ledge=half-2,bottom=-half-1.5,top=f.size===50?42:58;
  for(const s of [-1,1]){
   let cut=new CS([[[ledge,-3.39],[inside,-3.39],[ledge,-5.65]]],'EvenOdd').extrude(top-bottom+.2).rotate([90,0,0]).translate([0,top+.1,0]);
   if(s<0)cut=cut.mirror([1,0,0]);clean=D(clean,cut.rotate([90,0,0]).rotate([0,0,f.a]).translate(f.o));
  }
 }
 let front=U(clean.intersect(B([245.2,20,200],[0,-153,50])),B([250,2.4,124],[0,-152.2,30]));
 front=D(front,B([26,24,22],[0,-151,50]));
 for(const x of [-28,28])front=D(front,B([13,24,13],[x,-151,-8]));
 for(const x of [-80,80])front=D(front,B([64.5,24,64.5],[x,-151,50]));
 for(const x of [-20,20])front=D(front,B([14,24,6.4],[x,-151,75.2]));
 let rear=U(clean.intersect(B([245.2,20,200],[0,142,53])),B([250,2.4,170],[0,140.2,53]));
 rear=D(rear,B([26,24,22],[0,139,8]));for(const x of [-60,60])rear=D(rear,B([102,24,102],[x,139,80]));
 let hood=get('26_locating_hood');
 // Inverted roof integrates a ~37-degree windshield without a separate fastener.
 let roof=get('21_locating_roof').intersect(B([400,500,300],[0,0,-8]));
 const opticalHole=new CS([[[10,130],[10,124],[30,104],[50,124],[50,130]]]).extrude(70).rotate([90,0,0]).translate([0,-55,0]);
 roof=U(roof,D(slope.intersect(B([244.6,500,500],[0,0,0])),opticalHole));
 for(const s of [-1,1]){
  let side=clean.intersect(B([12.6,289.4,220],[s*118.7,-6,60]));
  for(const y of [-125,125])side=D(side,B([2.2,12.2,10.2],[s*114.7,y,15.9]));
  for(const end of ['front','rear']){
   const y=end==='front'?-137:129,z0=end==='front'?17:10,levels=end==='front'?[17,47,77]:[10,40,70,100],x=s*117.5;
   for(const z of levels)side=U(side,B([10,6,10],[s*119.5,y,z+5]));
   let panel=end==='front'?front:rear;
   const levels2=end==='front'?[[27.3,46.7],[57.3,76.7]]:[[20.3,39.7],[50.3,69.7],[80.3,99.7],[110.3,129.7]];
   for(const [a,b]of levels2){const wall=end==='front'?-151:139;panel=U(panel,B([6,Math.abs(wall-y)+3,b-a],[x,(wall+y)/2+(end==='front'?1.5:-1.5),(a+b)/2]));}
   const stop=z0+2,endZ=end==='front'?89:133;
   side=D(side,C(2.1,endZ-stop+3,[x,y,(endZ+stop+3)/2]));panel=D(panel,C(2.1,160,[x,y,80]));
   pin('corner_'+end+'_'+s,[x,y,(stop+endZ)/2],'Z',endZ-stop,'Blind lower stop and closed lid capture ends; remove lid before withdrawing pin.');
   if(end==='front'){front=panel;hood=U(hood,B([6,6,2.5],[x,y,90.75]));}else{rear=panel;roof=U(roof,B([6,6,4.5],[x,y,135.75]));}
  }
  add('20_side_panel_'+s,side,'shell',side.rotate([0,s>0?90:-90,0]),'Exterior flat face down. Inside knuckles accept raw 1.75 mm pins. Pinned shell remains passive and lifts off as one assembly.');
 }
 for(const s of [-1,1]){const p=parts.find(p=>p.name==='20_side_panel_'+s);p.shape=D(p.shape,front,rear);p.printShape=p.shape.rotate([0,s>0?90:-90,0]);}
 add('22_front_panel',front,'shell',front.rotate([90,0,0]),'Exterior flat face down. Existing tag rails and lens windows.');
 add('23_rear_panel',rear,'shell',rear.rotate([-90,0,0]),'Exterior flat face down. Rear tags retain size and position.');
 // Separate inverted-print cups, with 45-degree internal rim transitions.
 for(const x of [-95,95]){
  roof=D(roof,B([44,42,10],[x,70,141]));
  const outer=M.hull([B([43.4,41.4,.02],[x,70,142]),B([48,46,.02],[x,70,144])]),inner=M.hull([B([40,38,.02],[x,70,142]),B([44,42,.02],[x,70,144])]);
  let cap=U(D(B([48,46,22],[x,70,155]),B([44,42,24],[x,70,152])),D(outer,inner),D(B([43.4,41.4,8],[x,70,138]),B([40,38,12],[x,70,138])));
  for(const y of [53.5,84]){cap=D(cap,HX(2,60,[x,y,136.8]));pin('pod_'+x+'_'+y,[x,y,136.8],'X',52,'Form heads after fit; pins cross the two side walls and bear under roof to retain cap.');}
  add('24_uwb_cap_'+x,cap,'roof',cap.rotate([180,0,0]),'Closed top down. Open cup prints upward; filament cross-pins retain it in roof.');
 }
 add('21_flat_roof_windshield',roof,'roof',roof.rotate([180,0,0]),'Flat roof exterior down. Windshield grows at a self-supporting slope; optical opening tapers at 45 degrees. Verify phone field of view physically.');
 // Lid pin-end keepers share space with former locating ledges: trim mating pockets.
 for(const s of [-1,1]){const p=parts.find(p=>p.name==='20_side_panel_'+s);p.shape=D(p.shape,roof);p.printShape=p.shape.rotate([0,s>0?90:-90,0]);}
 {const p=parts.find(p=>p.name==='23_rear_panel');p.shape=D(p.shape,roof);p.printShape=p.shape.rotate([-90,0,0]);}
 add('26_flat_hood',hood,'shell',hood.rotate([180,0,0]),'Top down; closes front corner pin ends.');
 add('01_chassis',base,'structure',base,'Flat base down. Separate inverted-print wheel guards eliminate roof bridges. Phone/UWB use planar rib slots.');
 const cornerSide=parts.find(p=>p.name==='20_side_panel_1').shape.intersect(B([18,28,76],[118,-137,53]));
 const cornerFront=front.intersect(B([18,24,76],[118,-143,53]));
 add('FIT_corner_side',cornerSide,'coupon',cornerSide.rotate([0,90,0]),'Actual front corner knuckles; use a 70 mm filament pin with FIT_corner_front.');
 add('FIT_corner_front',cornerFront,'coupon',cornerFront.rotate([90,0,0]),'Actual mating front corner; pin holes print horizontally as on full panels.');
 const slide=parts.find(p=>p.name==='20_side_panel_1').shape.intersect(B([14,16,50],[120,117,80]));
 add('FIT_chamfered_tag_rail',slide,'coupon',slide.rotate([0,90,0]),'Actual revised large-tag rail excerpt. Check with an already printed 106 mm carrier edge.');
 for(const d of [1.9,2,2.1,2.2])add('FIT_filament_horizontal_'+Math.round(d*100),D(B([16,12,6],[0,0,3]),HX(d,20,[0,0,3])),'coupon');
 add('FIT_planar_tab',B([8,10,4],[0,0,2]),'coupon');
 for(const gap of [.2,.3,.4])add('FIT_planar_socket_'+Math.round(gap*100),D(B([20,22,4],[0,0,2]),B([8+2*gap,10+2*gap,8],[0,0,2])),'coupon');
 for(const p of parts){p.shape=U(p.shape.decompose().filter(s=>s.volume()>1e-5));if(p.printShape)p.printShape=U(p.printShape.decompose().filter(s=>s.volume()>1e-5));}
 const parameters={...old.parameters,revision:'R07 flat-print panels / raw-filament pins',body_mm:[250,294.8,213.5],power_carrier:'flat side-by-side tray plus two removable feet; hardware heights retained',raw_filament_pin_mm:1.75,pin_hole_mm:2,corner_pin_hole_mm:2.1,structural_slot_clearance_per_side_mm:.3,windshield_side_clearance_mm:.3,pin_stock:pins,tag_geometry_unchanged:true,phone_and_uwb_flat_split:true,shell_panels:4,roof_windshield_integrated:true,printability_physically_verified:false,body_removal:'Release two chassis latches and lift pinned passive shell; no wiring disconnect',short_pin_retention:'Head short stock pins after fit; cut for disassembly. Long corner pins are captured by lids.'};
 return {parameters,parts,tagLayout:old.tagLayout};
}
module.exports={build};
