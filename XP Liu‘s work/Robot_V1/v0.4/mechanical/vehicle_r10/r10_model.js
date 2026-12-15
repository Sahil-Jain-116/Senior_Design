// R10: broad keyed load paths and chassis-carried equipment. Units mm.
const {Manifold:M,CrossSection:CS}=globalThis.robotManifold;
const B=(s,c)=>M.cube(s,true).translate(c),C=(d,h,c)=>M.cylinder(h,d/2,d/2,32,true).translate(c);
const HX=(d,h,c)=>C(d,h,[0,0,0]).rotate([0,90,0]).translate(c),HY=(d,h,c)=>C(d,h,[0,0,0]).rotate([90,0,0]).translate(c);
const U=(...s)=>M.union(s.flat()),D=(...s)=>M.difference(s.flat());
const yz=(p,t,x)=>new CS([p],'EvenOdd').extrude(t).rotate([90,0,90]).translate([x-t/2,0,0]);
function build(){
 const old=require('./r07_components').build(),omit=/^(05_phone|06_phone|17_uwb|18_uwb|FIT_|STOCK_(phone|uwb|corner|power_tray|guard|front_plate|front_rib))/;
 if(globalThis.r08RecipeStart)globalThis.r08RecipeStart();
 const parts=old.parts.filter(p=>!omit.test(p.name)).map(p=>({...p})),get=n=>parts.find(p=>p.name===n);
 const pins=old.parameters.pin_stock.filter(p=>! /^(phone|uwb|corner|power_tray|guard|front_plate|front_rib)/.test(p.name));
 for(const p of pins)if(p.name.startsWith('pod_'))p.retention='Pin traverses roof socket cheeks and both cap walls. Secure ends after fit; see assembly guide.';
 const add=(name,shape,group,rot=[0,0,0],note='R10 fit prototype. Validate real hardware and loads.')=>{let p={name,shape,group,printShape:shape.rotate(rot),rotation:[0,0,0],qty:1,note};parts.push(p);return p;};
 const pin=(name,c,axis,len)=>{add('STOCK_'+name,(axis==='X'?HX:axis==='Y'?HY:C)(1.75,len,c),'filament_pin');pins.push({name,center_mm:c,axis,cut_length_mm:len,diameter_mm:1.75,retention:'Pin traverses both mating members; capture ends with a tie or lid.'});};
 let base=U(get('01_chassis').shape,B([8.6,12.6,4],[0,-97,2]),B([12.6,10.6,4],[-107,80,2]));
 for(const x of [-106,106])base=U(base,B([6.6,8.6,4],[x,125,2]));
 for(const p of parts)if(/switch/.test(p.name)){p.shape=p.shape.translate([0,-70,0]);if(p.printShape)p.printShape=p.printShape.translate([0,-70,0]);}
 // No chassis switch mount or new switch-root openings in R10.
 function socket(x,y,tx,ty,top,margin=10){
  base=U(base,B([tx+margin,ty+10,4],[x,y,2]));
  let collar=D(B([tx+margin,ty+10,top-4],[x,y,(top+4)/2]),B([tx+.6,ty+.6,top-3.9],[x,y,(top+4.1)/2]),HX(2.1,tx+18,[x,y,(top+4)/2]));
  // A shallow belt groove locates a 2.5 mm tie over the two flush pin ends.
  for(const s of [-1,1])collar=D(collar,B([1,ty+12,3.5],[x+s*(tx+margin)/2,y,(top+4)/2]),B([tx+margin+2,1,3.5],[x,y+s*(ty+10)/2,(top+4)/2]));
  base=U(base,collar);
  for(const d of [-1,1])base=D(base,B([3.5,5,12],[x+d*(tx/2+7),y,2]));
 }
 // The lowered phone moves ahead of the mainboard so both supports reach the base directly.
 for(const p of parts)if(/REF_phone|CLEAR_phone|REF_camera_lens/.test(p.name))p.shape=p.shape.translate([0,-29,-25]);
 const px=-34.18;
 let tray=U(B([174,6,64],[px,-93.6,68]),B([174,23.4,4],[px,-102.3,38]),yz([[-114,39.95],[-108,39.95],[-114,46]],174,px));
 for(const x of [px-85,px+85])tray=U(tray,B([4,22.4,16],[x,-101.8,48]));
 for(const x of [-106,12])tray=D(tray,B([4,14,12],[x,-93.6,78]),B([4,14,10],[x,-103,38]));
 for(const x of [px-86,px+86])tray=D(tray,B([3,10,4],[x,-93.6,87]));
 // Full-width cradle joins the chassis; no clevis ears or phone pins remain.
 for(const x of [-94,30]){
  base=U(base,B([18,34.4,8],[x,-97.8,4]));
  let cheek=yz([[-115,12],[-107,12],[-107,4],[-89,4],[-89,12],[-80.6,12],[-80.6,92],[-90.6,92],[-90.6,28],[-105,28],[-115,18]],8,x);
  if(x<0)cheek=D(cheek,B([40,80.6,3.6],[-91,-52,24]));
  add('05_phone_wide_cheek_'+x,cheek,'phone');
 }
 tray=D(tray,B([10,60,100],[-124.8,-100,70])).translate([0,0,-8]);
 // Continuous 45-degree shelf underside avoids a 124 mm unsupported phone-floor span.
 let phoneWeb=yz([[-98.6,4],[-94.6,4],[-94.6,24],[-90.6,28.1],[-114,28.1],[-98.6,12.7]],172.62,-33.49);
 for(const x of [-80,-40,0,40]){
  const arch=new CS([[[x-9,3.8],[x+9,3.8],[x+9,11],[x,20],[x-9,11]]],'EvenOdd').extrude(42).rotate([90,0,0]).translate([0,-78,0]);
  phoneWeb=D(phoneWeb,arch);
 }
 tray=U(tray,phoneWeb);
 // Band holes continue through the permanent underfloor supports.
 for(const x of [-106,12])tray=D(tray,B([4,14,44],[x,-103,14]));
 add('06_phone_band_cradle',tray,'phone');
 for(const s of [-1,1]){
  const x=s*107.5,bx=s*95;socket(x,76,14,8,14,6);
  let post=U(B([14,8,96],[x,76,52]),B([20,8,8],[x,76,18]),B([39,8,39],[bx,76,119.5]));
  post=D(post,HX(2.1,34,[x,76,9]),B([30,5,3.5],[x,76,25]));
  for(const dx of [-12.5,12.5])post=D(U(post,HY(7,1.4,[bx+dx,71.5,113])),HY(3.6,18,[bx+dx,76,113]));
  for(const z of [45,75])post=D(post,B([4,16,8],[x,76,z]));
  add('17_uwb_straight_post_'+s,post,'uwb',[-90,0,0],'Rear face down. One-piece straight stem and carrier seat. Board ties through mounting holes; no wires/ties across the antenna extension.');
  pin('uwb_socket_'+s,[x,76,9],'X',19);
 }
 // One continuous L-section, with two broad rear gussets, printed on the base.
 const sensorZ=34;
 for(const p of parts)if(/^REF_esp32cam_front/.test(p.name))p.shape=p.shape.translate([0,0,-16]);
 for(let i=parts.length-1;i>=0;i--)if(/^REF_tof/.test(parts[i].name))parts.splice(i,1);
 let sensorMount=U(B([112,5,64],[0,-140.8,32]),B([120,32.4,6],[0,-127.1,3]));
 for(const x of [-50,50])sensorMount=U(sensorMount,yz([[-138.3,5.95],[-138.3,56],[-132.3,56],[-110.9,6]],8,x));
 // Adafruit 5396 is rotated in its plane: long edge vertical, JST ports up/down.
 // CAD PCB dimensions 25.4 x 17.78, optical centre 12.7/8.89, holes +/-10.16/6.35.
 for(const x of [-28,28]){
  const opening=new CS([[[x-7.85,13],[x+7.85,13],[x+7.85,47],[x,54.85],[x-7.85,47]]],'EvenOdd').extrude(22).rotate([90,0,0]).translate([0,-130,0]);
  sensorMount=D(sensorMount,opening);
  for(const dx of [-6.35,6.35])for(const dz of [-10.16,10.16]){
   const z=34+dz,side=Math.sign(dx);
   let seat=U(B([5.2,7.25,4.8],[x+side*7.55,-141.875,z]),yz([[-145.5,z-2.35],[-143.25,z-4.6],[-138.3,z-4.6],[-138.3,z-2.35]],5.2,x+side*7.55));
   seat=D(seat,HY(2.7,18,[x+dx,-142,z]));sensorMount=U(sensorMount,seat);
  }
  // Lower corner stops leave the central downward JST cable exit open.
  for(const dx of [-8,8])sensorMount=U(sensorMount,yz([[-148,19.3],[-148,21.3],[-143.25,21.3],[-143.25,14.55]],2.3,x+dx));
  const pcb=B([17.78,1.6,25.4],[x,-146.3,34]);
  const sensor=B([2.4,1,4.4],[x,-147.6,34]);
  let board=U(pcb,sensor);
  for(const z of [23.967,44.033])board=U(board,B([6,3,5],[x,-148.6,z]));
  for(const dx of [-6.35,6.35])for(const dz of [-10.16,10.16])board=D(board,HY(2.5,10,[x+dx,-146.3,34+dz]));
  add('REF_tof_Adafruit5396_'+x,board,'reference',[],'Vendor board envelope. Optical centre and mounting holes from vendor Eagle file; component envelopes simplified.');
  // Provisional 20 mm straight-header/plug depth, plus rear bending room to phone lip.
  sensorMount=D(sensorMount,B([3.5,20.2,15.7],[x+Math.sign(x)*6.35,-135.4,34]));
  add('CLEAR_tof_rear_header_'+x,B([3.1,20,15.3],[x+Math.sign(x)*6.35,-135.5,34]),'clearance',[],'Unmeasured reserve: board back Y=-145.5 to Y=-125.5. Confirm actual cable length before full-base print.');
 }
 sensorMount=U(sensorMount,yz([[-146.5,11.75],[-146.5,13.75],[-143.25,13.75],[-143.25,8.5]],27,0));
 // Camera rear header rows open through the wall; centre backbone remains.
 for(const x of [-11,11])sensorMount=D(sensorMount,B([5,16,34],[x,-140.8,34]));
 for(const x of [-40,-16,16,40])for(const z of [25,43])sensorMount=D(sensorMount,B([3.5,18,5.5],[x,-142,z]));
 for(const x of [-40,0,40])sensorMount=D(sensorMount,B([3.5,7,12],[x,-120,3]));
 base=U(base,sensorMount,B([24,18,4],[0,-119,2]));
 parts.splice(parts.findIndex(p=>p.name==='16_front_flat_plate'),1);
 parts.splice(parts.findIndex(p=>p.name==='16_front_planar_rib'),1);
 for(const p of parts)if(/^(03_flat_power_tray|04_power_foot|02_flat_wheel_guard)/.test(p.name))p.note='Use broad keyed shoulders with nylon ties through passages. Obsolete exposed filament retaining pins are omitted.';
 for(const x of [-88,76.5]){let p=get('03_flat_power_tray');for(const dx of [-8,8]){p.shape=D(p.shape,B([3.5,6,14],[x+dx,77,10]));base=D(base,B([3.5,6,12],[x+dx,77,2]));}p.printShape=p.shape;}
 for(const s of [-1,1]){const p=get('02_flat_wheel_guard_'+s);for(const y of [-79,-25]){p.shape=D(p.shape,HX(3.5,12,[s*107,y,17]));base=U(base,B([10,12,4],[s*110,y,2]));base=D(base,B([3.5,6,12],[s*110,y,2]));}p.printShape=p.shape.rotate([180,0,0]);p.note='Roof down. Two ties link wall bores to chassis ear slots; keyed feet and shoulders carry loads.';for(const y of [-84,-20])base=D(base,B([3.6,8.6,12],[s*107,y,2]));}
 for(const x of [-97,97])for(const y of [20,40,105])base=D(base,B([3.5,7,12],[x,y,2]));
 const oldSlope=yz([[-110,92],[-75,138],[-77.4,138],[-112.4,92]],245.2,0),newSlope=yz([[-126,92],[-91,138],[-93.4,138],[-128.4,92]],244.6,0);
 let roof=U(D(get('21_flat_roof_windshield').shape,oldSlope),B([244.6,18.5,4],[0,-84.25,140]),D(newSlope,B([32,60,43],[30,-118,104.5])));
 // Cap pins now traverse roof socket cheeks as well as both cap walls.
 for(const x of [-95,95])for(const y of [53.5,84]){for(const dx of [-24,24])roof=U(roof,B([4,6,5.2],[x+dx,y,137.4]));roof=D(roof,HX(2.1,56,[x,y,136.8]));}
 get('21_flat_roof_windshield').shape=roof;get('21_flat_roof_windshield').printShape=roof.rotate([180,0,0]);
 let hood=D(get('26_flat_hood').shape,B([260,22,60],[0,-117,110]));get('26_flat_hood').shape=hood;get('26_flat_hood').printShape=hood.rotate([180,0,0]);
 let front=get('22_front_panel').shape,rear=get('23_rear_panel').shape;
 for(const s of [-1,1]){
  const p=get('20_side_panel_'+s);let side=U(p.shape,yz([[-128.4,92],[-93.4,138],[-77.4,138],[-112.4,92]],2.4,s*123.8));
  if(s<0)side=D(U(side,B([2.4,24,20],[-123.8,80,16])),B([12,14,16],[-123.8,10,16]));
  for(const end of ['front','rear']){
   const y=end==='front'?-137:129,x=s*119.5,levels=end==='front'?[25,65]:[30,80,120],lo=end==='front'?14:19,hi=end==='front'?89:133;
   side=D(side,B([10,8,150],[s*117.5,y,70]));let panel=end==='front'?front:rear;
   panel=D(panel,B([6.2,end==='front'?21:19,160],[s*117.5,end==='front'?-140:129.5,72]));
   for(const z of levels){side=U(side,B([5.7,10,16],[s*119.85,y,z]));panel=U(panel,D(B([7.7,end==='front'?20:15,22],[s*118.45,end==='front'?-141:131.5,z]),B([6.3,10.6,16.6],[s*119.85,y,z])));}
   const bore=C(2.1,hi-lo,[x,y,(lo+hi)/2]);side=D(side,bore);panel=D(panel,bore);pin('corner_'+end+'_'+s,[x,y,(lo+hi)/2],'Z',hi-lo);
   if(end==='front')front=panel;else rear=panel;
  }
  p.shape=D(side,front,rear,roof,hood);p.printShape=p.shape.rotate([0,s>0?90:-90,0]);p.note='Exterior face down. Wide tenons and enclosing mortises set corner angle and carry loads; filament passes through both. Lid captures ends.';
 }
 for(const s of [-1,1])front=U(front,B([5,4,1.5],[s*114.5,-147.4,14.75]));
 rear=D(rear,roof);hood=D(hood,roof);get('26_flat_hood').shape=hood;get('26_flat_hood').printShape=hood.rotate([180,0,0]);
 get('22_front_panel').shape=front;get('22_front_panel').printShape=front.rotate([90,0,0]);get('23_rear_panel').shape=rear;get('23_rear_panel').printShape=rear.rotate([-90,0,0]);get('01_chassis').shape=base;get('01_chassis').printShape=base;
 // Lower only the nose. Rear roof and antenna positions stay unchanged.
 for(const p of parts)if(p.tagId!==undefined && p.tagId%6<2)p.shape=p.shape.translate([0,0,-8]);
 const tagLayout=old.tagLayout.map(t=>t.face.startsWith('front')?{...t,center_CAD_m:[t.center_CAD_m[0],t.center_CAD_m[1],t.center_CAD_m[2]-.008]}:t);
 let lowFront=get('22_front_panel').shape;
 // Close all superseded camera, ToF and high latch apertures in the flat fascia.
 lowFront=U(lowFront,B([26.2,2.4,22.2],[0,-152.2,50]));
 for(const x of [-28,28])lowFront=U(lowFront,B([13.2,2.4,13.2],[x,-152.2,-8]));
 lowFront=lowFront.translate([0,0,-8]).intersect(B([500,500,400],[0,0,168]));
 lowFront=D(lowFront,B([26,24,22],[0,-151,sensorZ]));
 for(const x of [-28,28])lowFront=D(lowFront,B([13,24,13],[x,-151,sensorZ]));
 get('22_front_panel').shape=lowFront;get('22_front_panel').printShape=lowFront.rotate([90,0,0]);
 const slopeCut=yz([[-128.4,92],[-93.4,138],[-91,138],[-126,92]],244.6,0);
 const lowSlope=yz([[-128.4,84],[-93.4,138],[-91,138],[-126,84]],244.6,0);
 let lowRoof=U(D(get('21_flat_roof_windshield').shape,slopeCut),D(lowSlope,B([32,60,43],[30,-118,96.5])));
 get('21_flat_roof_windshield').shape=lowRoof;get('21_flat_roof_windshield').printShape=lowRoof.rotate([180,0,0]);
 let lowHood=D(get('26_flat_hood').shape.translate([0,0,-8]),lowRoof);
 get('26_flat_hood').shape=lowHood;get('26_flat_hood').printShape=lowHood.rotate([180,0,0]);
 const forwardBox=B([300,50,400],[0,-156,100]);
 const upperTrim=yz([[-180,84],[-128.4,84],[-93.4,138],[-93.4,250],[-180,250]],300,0);
 for(const side of [-1,1]){
  const p=get('20_side_panel_'+side),frontBit=p.shape.intersect(forwardBox);
  p.shape=U(D(p.shape,forwardBox),frontBit.translate([0,0,-8]));
  p.shape=D(p.shape,upperTrim,lowFront,lowHood,lowRoof).intersect(B([500,500,400],[0,0,168]));
  p.printShape=p.shape.rotate([0,side>0?90:-90,0]);
 }
 for(const p of parts)if(p.name.startsWith('STOCK_corner_front'))p.shape=p.shape.translate([0,0,-8]);
 for(const p of pins)if(p.name.startsWith('corner_front'))p.center_mm[2]-=8;
 // Phone lower supports and power bay are continuous with the flat-bottom chassis.
 for(const x of [-94,30])base=U(base,get('05_phone_wide_cheek_'+x).shape);
 base=U(base,get('06_phone_band_cradle').shape);
 const power=get('03_flat_power_tray').shape;
 base=U(base,power,power.slice(8.4).extrude(8.35));
 base=D(base,get('16_rear_esp_bridge').shape);
 base=D(base,B([40,86,20],[-91,-42,9]));
 for(const x of [-40,0,40])base=D(base,B([3.5,7,24],[x,-120,6]));
 base=D(base,lowFront); 
 // Open battery/module straps through the whole integrated floor.
 for(const x of [-14,76])for(const y of [65,89])base=D(base,B([3,15,30],[x,y,5]));
 for(const x of [-84,-38])for(const y of [60,93])base=D(base,B([3.5,14,30],[x,y,5]));
 // Integral PCB corner shoulders locate the board; existing posts and tie holes retain it.
 for(const x of [-70.8,70.8])for(const y of [-76,36])base=U(base,B([1.6,10,14],[x,y,7]));
 for(let i=parts.length-1;i>=0;i--)if(/^(05_phone_wide_cheek_|06_phone_band_cradle|03_flat_power_tray|04_power_foot_|KEY_power_)/.test(parts[i].name))parts.splice(i,1);
 // Switch and shell latch roots also grow directly from the flat chassis.
 // Switch mounting is deferred to the shell after the real switch is selected.
 for(const side of [-1,1])base=U(base,B([12.6,12.6,8],[side*115,-107,4]),get('19_shell_latch_'+side).shape.intersect(B([500,500,400],[0,0,200])));
 for(let i=parts.length-1;i>=0;i--)if(/^(KEY_switch|16_switch_cradle|REF_switch|REF_master_switch|KEY_shell_latch_|19_shell_latch_)/.test(parts[i].name))parts.splice(i,1);
 get('01_chassis').shape=base;get('01_chassis').printShape=base;
 get('01_chassis').note='Flat underside. Integral phone legs, PCB posts/stops, power bay and front L sensor wall with two gussets. Print upright; tie hardware to the chassis.';
 // Roof and four sides form one inverted-print shell. Keep the purchased tag fits.
 const fullSlope=yz([[-153.4,84],[-99.4,138],[-97,138],[-151,84]],244.6,0);
 let mainRoof=U(D(lowRoof,lowSlope),B([244.6,6.2,4],[0,-96.4,140]));
 let body=U(mainRoof,get('20_side_panel_-1').shape,get('20_side_panel_1').shape,lowFront,get('23_rear_panel').shape);
 for(const side of [-1,1])body=U(body,B([8,18.8,70],[side*121,-144,49]),B([8,14.8,116],[side*121,134,80]),B([2.4,6,.5],[side*123.8,-150,83.8]));
 // Enlarge the windshield to a single continuous plane and extend the side silhouette.
 for(const side of [-1,1])body=U(body,yz([[-153.4,83.9],[-99.3,138.05],[-128.4,83.9]],2.4,side*123.8));
 // Backing skins eliminate the 100 mm tag-window bridge; rail clearances are unchanged.
 for(const side of [-1,1])body=U(body,B([1.6,108,112.2],[side*118.3,61,82.1]),B([108,1.6,112.2],[side*60,134.7,82.1]),B([70.5,1.6,84],[side*80,-146.7,49]));
 body=U(body,fullSlope);
 // Taper the lower edge of the phone aperture so its closure grows inward at 45 degrees.
 const cameraAperture=new CS([[[14,118],[46,118],[46,96],[30,79.6],[14,96]]],'EvenOdd').extrude(100).rotate([90,0,0]).translate([0,-80,0]);
 body=D(body,cameraAperture);
 // Two front tag ports share one narrow retaining cap. Its original latch hooks remain.
 let frontCap=B([242,6,2],[0,-149.4,93]);
 for(const side of [-1,1]){
  body=D(body,B([69.1,3.8,30],[side*80,-149.4,90]));
  frontCap=U(frontCap,B([68.1,2.8,15],[side*80,-149.4,84.5]),B([8,1.2,14],[side*20,-149.2,87]),lowHood.intersect(B([14,8,24],[side*20,-149,74])));
 }
 // Dip the continuous cap below the phone ray, retaining both latch stems.
 frontCap=D(frontCap,B([40,20,30],[30,-149.4,93]));
 frontCap=U(frontCap,B([48,6,2],[30,-149.4,79]),B([4,6,16],[8,-149.4,86]),B([4,6,16],[52,-149.4,86]));
 body=D(body,frontCap,frontCap.translate([0,0,-.2]));
 // Top loading ports preserve the original upward-slide tag installation.
 for(const side of [-1,1])body=D(body,B([3.8,106.6,24],[side*121,61,142]));
 body=D(body,B([226.6,3.8,24],[0,137.4,142]));
 for(const x of [-95,95])for(const y of [53.5,84])body=D(body,HX(2.1,56,[x,y,136.8]));
 let cap=U(B([6,135,2],[122.1,74.5,143]),B([6,135,2],[-122.1,74.5,143]),B([250.2,6,2],[0,139.1,143]));
 for(const side of [-1,1]){
  cap=U(cap,B([2.8,106,8.7],[side*121,61,137.65]));
  // Existing cap pins also retain this single service strip; remove them for tag service.
  for(const y of [53.5,84])cap=D(cap,HX(2.1,260,[0,y,136.8]));
 }
 cap=U(cap,B([226,2.8,8.7],[0,137.4,137.65]));
 for(let i=parts.length-1;i>=0;i--)if(/^(20_side_panel_|21_flat_roof_windshield|22_front_panel|23_rear_panel|26_flat_hood|STOCK_corner_)/.test(parts[i].name))parts.splice(i,1);
 for(let i=pins.length-1;i>=0;i--)if(pins[i].name.startsWith('corner_'))pins.splice(i,1);
 add('20_integrated_shell',body,'shell',[180,0,0],'Roof face down. Four sides and roof are one body. Backed tag rails retain original carrier fits; loading ports are covered by one U strip.');
 add('26_front_tag_cap',frontCap,'shell',[180,0,0],'One narrow cap closes both front tag ports. Original two shallow front latch hooks retain it. Print flat cap face down.');
 add('27_tag_service_strip',cap,'roof',[180,0,0],'One U-shaped cap closes the four large-tag loading ports. Existing UWB cap pins pass through its side plugs. Remove strip and those pins before sliding tags.');
 add('FIT_tag_loading_port',body.intersect(B([10,16,25],[120,110,134.5])),'coupon',[180,0,0]);
 let gauge=B([60,18,6],[0,0,3]);for(const [i,d]of [1.9,2,2.1,2.2].entries())gauge=D(gauge,C(d,12,[-22.5+i*15,-4,3]),HY(d,24,[-22.5+i*15,0,3]));add('FIT_pin_bore_gauge',gauge,'coupon');
 add('FIT_tof_frame',base.intersect(B([24,14,64],[28,-143,32])),'coupon',[0,0,0],'Print upright. Test real Adafruit 5396, backward straight header, nylon ties and inserted cable before full chassis.');
 add('FIT_integral_latch',base.intersect(B([20,18,45],[115,-107,22.5])),'coupon',[0,0,0],'Actual integral PLA latch. Print upright as on the chassis; test release and repeated use before the full base.');
 return {...old,parts,tagLayout,parameters:{...old.parameters,revision:'R10 integrated chassis / horizontal front sensors',phone_center_y_mm:-103,phone_bottom_z_mm:32,phone_camera_nominal_mm:[30,-108,92.145],front_sensor_lens_z_mm:34,front_sensor_x_mm:[-28,0,28],nose_lowered_from_R08_mm:8,phone_retention:'Entire cradle and supporting web are one chassis solid; soft pads and two bands',power_carrier:'Integral side-by-side chassis bays; independent straps',uwb_support:'Separate straight 8 mm plate; original board positions',switch_mount:'Removed from chassis; future shell mount after switch selection',tof_rear_plug_reserve_mm:20,tof_plug_measured:false,tof_mount_variant:'Adafruit 5396 vertical; Pololu 3692 needs its own adapter before installation',pin_stock:pins,structural_joint:'Integral chassis and roof/four-side shell; remaining UWB mortises carry loads, pins traverse both members.',shell_panels:1,windshield_separate:false,roof_windshield_integrated:true,tag_geometry_unchanged:true,printability_physically_verified:false}};
}
module.exports={build};
