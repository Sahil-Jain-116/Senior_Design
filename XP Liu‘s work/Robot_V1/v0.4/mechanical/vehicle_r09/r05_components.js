// R05 short-nose utility vehicle, six mixed-size tags. Millimeters; +Y rear, +Z up.
const {Manifold:M,CrossSection:CS}=globalThis.robotManifold;
const B=(s,c)=>M.cube(s,true).translate(c);
const C=(d,h,c)=>M.cylinder(h,d/2,d/2,40,true).translate(c);
const HY=(d,h,c)=>C(d,h,[0,0,0]).rotate([90,0,0]).translate(c);
const HX=(d,h,c)=>C(d,h,[0,0,0]).rotate([0,90,0]).translate(c);
const U=(...p)=>M.union(p.flat()),D=(...p)=>M.difference(p.flat());
const parts=[];
const add=(name,shape,group,extra={})=>{parts.push({name,shape,group,qty:1,rotation:[0,0,0],note:'R05 fit prototype; verify physical hardware and supports.',...extra});return shape;};
const pose=(s,a,o)=>s.rotate([90,0,0]).rotate([0,0,a]).translate(o);
// ID order per robot: front-left, front-right, right, rear-right, rear-left, left.
const placements=[
 {face:'front_left',size:50,a:0,origin:[80,-151,50]},
 {face:'front_right',size:50,a:0,origin:[-80,-151,50]},
 {face:'right',size:80,a:270,origin:[-122.6,61,80]},
 {face:'rear_right',size:80,a:180,origin:[-60,139,80]},
 {face:'rear_left',size:80,a:180,origin:[60,139,80]},
 {face:'left',size:80,a:90,origin:[122.6,61,80]}
];
const patterns=require('./tag_patterns.json');
const tagPose=(s,p)=>pose(s,p.a,p.origin);
// u,v,n in the local cassette frame. All tags remain flat and vertical.
function rail(size,top){
 const field=size*1.25,half=(field+6)/2,inside=half+.25,outside=inside+6.25,ledge=half-2,bottom=-half-1.5;
 let rail=[];
 for(const sign of [-1,1])rail.push(B([6.25,top-bottom,5.8],[sign*(inside+outside)/2,(top+bottom)/2,-.5]),B([outside-ledge,top-bottom,2.2],[sign*(outside+ledge)/2,(top+bottom)/2,-4.5]));
 rail.push(B([2*outside,1.25,8],[0,bottom+.625,-1.6]));return U(rail);
}
function slotCut(size){return B([size*1.25+2,size*1.25+2,24],[0,0,0]);}
function tongue(u,depth){return U(B([12,8,depth+2],[u,0,1-depth/2]),B([16,4,depth+2],[u,6,1-depth/2]));}
function build(){
 parts.length=0;
 const old=require('./r02_components').build().parts;
 for(const p of old){
  if(['shell','roof','tag_white','tag_black','coupon','phone'].includes(p.group)||/tof_|master_switch|REF_phone|04_corner|REF_uwb|03_battery|REF_battery/.test(p.name))continue;
  const delta=/esp32cam/.test(p.name)?[0,12,-25]:/DFR0946/.test(p.name)?[0,0,5.4]:[0,0,0];
  parts.push({...p,shape:p.shape.translate(delta)});
 }
 // One removable power cassette: NP-F plate bay and separately ventilated 6V module bay.
 let power=B([98,57,2.4],[31,77,5.2]);
 for(const x of [-12,74])for(const y of [44,110]){
  power=U(power,B([12,16,2.4],[x,y,5.2]));power=D(power,C(3.5,20,[x,y,5]));
 }
 for(const x of [-14,76])for(const y of [52,102])power=U(power,B([4,4,5],[x,y,8.9]));
 for(const x of [-14,76])for(const y of [65,89]){
  power=D(power,B([3,15,20],[x,y,5]));
  const base=parts.find(p=>p.name==='01_base');base.shape=D(base.shape,B([3,15,20],[x,y,2]));
 }
 power=U(power,B([60,88,2.4],[-63,77,5.2]),B([22,12,2.4],[-24.5,60,5.2]),B([22,12,2.4],[-24.5,94,5.2]));
 for(const x of [-91.5,-34.5])power=U(power,B([3,70,6],[x,77,9.4]));
 for(const x of [-77,-49])for(const y of [50,104])power=U(power,C(6,3,[x,y,7.9]));
 for(const x of [-84,-38])for(const y of [60,93])power=D(power,B([3.5,14,20],[x,y,5]));
 for(const x of [-66,66])power=D(power,C(10.5,20,[x,36,5]));
 power=D(power,B([18,10,20],[-87,123,8]));
 const baseForRear=parts.find(p=>p.name==='01_base');baseForRear.shape=D(baseForRear.shape,B([54,4,20],[0,127,2]));
 for(const y of [37,114]){
  power=D(power,C(3.5,20,[-88,y,5]));
  const base=parts.find(p=>p.name==='01_base');base.shape=D(base.shape,C(3.5,20,[-88,y,2]));
 }
 add('03_power_cassette',power,'power',{note:'Measured plate 84 x 43; battery 71 x 38 x 65; assembled height 71. Six base bolts, independent hook-and-loop straps; module air gap 3. Plate screw pattern and plug protrusion unmeasured.'});
 add('REF_battery_plate_installed',B([84,43,6],[31,77,9.4]),'reference',{note:'6 mm effective installed rise inferred from 71 total minus 65 battery; not standalone plate thickness.'});
 add('REF_battery_measured',B([71,38,65],[31,77,44.9]),'reference');
 // Shorter corner posts and moved UWB brackets keep antennas clear of the battery envelope.
 for(const sx of [-1,1])for(const sy of [-1,1]){
  const x=sx*102,y=sy*117,top=sy<0?92:138;let post=B([12,12,top-4],[x,y,(top+4)/2]);
  for(const z of [9,top-5])post=D(post,M.cylinder(2.8,7.05/2,7.05/2,6,true).translate([x,y,z]),B([7,6.3,2.8],[x-sx*3.5,y,z]));
  post=D(post,C(3.5,150,[x,y,71]));
  add(`04_corner_${sx}_${sy}`,post,'structure',{printShape:post.rotate([90,0,0])});
 }
 // Landscape phone, deliberately offset: front/rear ESP cameras establish centered views.
 let spine=U(B([32,12,4],[0,-97,6]),B([28,8,45],[0,-97,30.5]),B([28,48.5,4],[0,-76.75,51]),B([28,8,72],[0,-56.5,89]));
 for(const x of [-9,9])spine=D(spine,C(3.5,16,[x,-97,6]));
 for(const z of [76,102])spine=D(spine,HY(3.5,18,[0,-56.5,z]));
 add('05_landscape_bridge',spine,'phone',{printShape:spine.rotate([-90,0,0]),note:'Bridge clears the modeled mainboard envelope; verify populated connector and cable heights.'});
 const phoneX=-34.18;
 let cradle=U(B([174,4,56],[phoneX,-62.5,83]),B([170,24,4],[phoneX,-74.5,55]),B([170,2,5],[phoneX,-82,59.5]));
 const slot=(x,z,w)=>U(B([w-3.5,18,3.5],[x,-66,z]),HY(3.5,18,[x-(w-3.5)/2,-66,z]),HY(3.5,18,[x+(w-3.5)/2,-66,z]));
 for(const z of [76,102]){cradle=D(cradle,slot(0,z,60));for(const side of [-1,1])cradle=D(cradle,slot(phoneX+side*77,z,14));}
 for(const x of [phoneX-65,phoneX+65])cradle=D(cradle,B([5,16,18],[x,-66,91]));
 add('06_landscape_cradle',cradle,'phone',{printShape:cradle.rotate([-90,0,0]),note:'Phone body reference 163.64 x 74.29 x 8.87 landscape. Offset lens is intentional; pad and strap actual case.'});
 for(const side of [-1,1]){
  const x=phoneX+side*85;let jaw=U(B([5,10,50],[x,-73,90]),B([17,4,50],[x-side*6,-66.5,90]));
  for(const z of [76,102])jaw=D(jaw,HY(3.5,18,[phoneX+side*77,-70,z]),M.cylinder(2,1.75,3.2,40,true).rotate([90,0,0]).translate([phoneX+side*77,-67.5,z]));
  add(side<0?'07_landscape_jaw_negative_x':'08_landscape_jaw_positive_x',jaw,'phone',{printShape:jaw.rotate([-90,0,0]),note:'M3 countersunk heads must sit flush on phone side; pad contacts and use an independent strap.'});
 }
 add('REF_phone',B([163.64,8.87,74.29],[phoneX,-74,94.145]),'reference');
 add('REF_phone_main_lens',HY(12,4,[30,-79,117.145]),'reference');
 // Side silhouette: low bumper nose, sloping opaque windshield, straight service roof.
 // Extrude Y/Z profile through X. A y-axis rotation maps local (u,v,n) to (n,u,v).
 const profile=[[-153.4,-32],[141.4,-32],[141.4,138],[-77.4,138],[-112.4,92],[-153.4,92]];
 const sideSheet=new CS([profile]).extrude(2.4).rotate([90,0,90]);
 for(const side of [-1,1]){
  let s=side>0?sideSheet.translate([122.6,0,0]):sideSheet.translate([-125,0,0]);
  const p=placements[side>0?5:2];
  s=D(s,tagPose(slotCut(80),p),HX(71,30,[side*123,-52,-15]));
  s=U(s,tagPose(rail(80,58),p));
  // Flush opaque side-window inlay, clear of the tag quiet zone.
  const windowCS=new CS([[[-96,98],[-24,98],[-24,128],[-73,128]]]);
  const window=windowCS.extrude(1.2).rotate([90,0,90]).translate([side>0?123.8:-125,0,0]);
  const windowPocket=windowCS.offset(.15,'Miter',2,8).extrude(1.5).rotate([90,0,90]).translate([side>0?123.7:-125.2,0,0]);
  s=D(s,windowPocket);
  add(side>0?'25_window_left':'25_window_right',window,'trim',{printShape:window.rotate([0,side>0?-90:90,0]),note:'Opaque matte black decorative inlay, 0.1 mm back allowance for adhesive. Keep glue away from tags.'});
  const a=side>0?90:270;
  for(const u of [-100,100])s=U(s,pose(tongue(u,18.6),a,[side*122.6,0,0]));
  if(side<0)s=D(s,HX(6.8,30,[-123,80,17]));
  add(side>0?'20_side_left':'20_side_right',s,'shell',{printShape:s.rotate([0,side>0?90:-90,0]),note:'Exterior down. Wheel arch reveals inset tire only; review slide-rail bridges.'});
 }
 // Rear face: paired 80 mm tags plus a low central ESP camera aperture.
 let rear=B([245.2,2.4,170],[0,140.2,53]);
 for(const p of placements.slice(3,5))rear=U(D(rear,tagPose(slotCut(80),p)),tagPose(rail(80,58),p));
 for(const u of [-87,87])rear=U(rear,pose(tongue(u,20),180,[0,139,0]));
 rear=D(rear,B([26,24,22],[0,139,8]));
 for(const x of [-21,21])rear=D(rear,HY(3.5,24,[x,139,2]));
 add('20_rear',rear,'shell',{printShape:rear.rotate([-90,0,0])});
 // Front lower fascia: two headlamp-position tags, central phone camera and two ToFs.
 let front=B([245.2,2.4,124],[0,-152.2,30]);
 for(const p of placements.slice(0,2))front=U(D(front,tagPose(slotCut(50),p)),tagPose(rail(50,42),p));
 for(const u of [-80,80])front=U(front,pose(tongue(u,32),0,[0,-151,0]));
 front=D(front,B([26,30,22],[0,-151,50]));
 // Front centered ESP32-CAM uses a mirrored copy of the independently removable rear seat.
 const espSeat=old.find(p=>p.name==='16_esp32cam_seat').shape.rotate([0,0,180]).translate([0,-24,17]);
 add('16_esp32cam_front_seat',espSeat,'sensors',{printShape:espSeat.rotate([-90,0,0])});
 for(const x of [-21,21])front=D(front,HY(3.5,24,[x,-151,44]));
 add('REF_esp32cam_front',B([27,2,40.5],[0,-144.3,50]),'reference');add('REF_esp32cam_front_lens',HY(8,4,[0,-147.5,50]),'reference');
 for(const x of [-28,28]){
  front=D(front,B([13,30,13],[x,-151,-8]));
  for(const dx of [-7.5,7.5]){front=U(front,HY(7,7,[x+dx,-147.5,8]));front=D(front,HY(3.5,24,[x+dx,-148,8]));}
  let bracket=B([23,3,34],[x,-142.5,-5]);
  for(const dx of [-7.5,7.5])bracket=D(bracket,HY(3.5,16,[x+dx,-142.5,8]),B([2.8,14,12],[x+dx,-142.5,-10]));
  bracket=D(bracket,B([8,12,8],[x,-142.5,-8]));
  add(x<0?'16_tof_left_seat':'16_tof_right_seat',bracket,'sensors',{printShape:bracket.rotate([-90,0,0]),note:'Front fascia mount; upper two M3 screws and a soft strap. Keep ToF optics exposed.'});
  add('REF_tof_'+x,B([17,2,22],[x,-146.5,-8]),'reference');add('REF_tof_lens_'+x,HY(5,4,[x,-149,-8]),'reference');
 }
 for(const x of [-25,25]){front=U(front,B([14,12,4],[x,-145,90]));front=D(front,C(3.5,20,[x,-145,90]));}
 add('20_front_fascia',front,'shell',{printShape:front.rotate([90,0,0]),note:'Exterior down. Review the long chassis tongues and camera window in the slice.'});
 // Sloped windshield-shaped opaque panel: print independently so it can lie flat.
 const slopeProfile=[[-110,92],[-75,138],[-77.4,138],[-112.4,92]];
 const windshieldWall=new CS([slopeProfile]).extrude(245.2).rotate([90,0,90]).translate([-122.6,0,0]);
 let windshield=windshieldWall;
 windshield=D(windshield,B([40,60,26],[30,-95,117.145]));
 for(const x of [-95,95]){
  windshield=U(windshield,B([14,15,5],[x,-71.5,135.5]));
  windshield=D(windshield,C(3.5,20,[x,-70,137]),M.cylinder(2.8,7.05/2,7.05/2,6,true).translate([x,-70,135.5]),B([8,6.3,2.8],[x+Math.sign(x)*4,-70,135.5]));
 }
 // Lower windshield feet screw vertically into the hood edge.
 for(const x of [-80,80]){windshield=U(windshield,B([14,12,4],[x,-110,98]));windshield=D(windshield,C(3.5,20,[x,-110,97]));}
 add('22_windshield_panel',windshield,'windshield',{printShape:windshield.rotate([90+Math.atan(35/46)*180/Math.PI,0,0]),note:'Opaque cabin panel with open phone-lens aperture; print outer slope down. Support feet as needed. Front roof fasteners M3 x 8 nominal.'});
 let hood=new CS([[[-153.4,92],[-113,92],[-110,96],[-153.4,96]]]).extrude(250).rotate([90,0,90]).translate([-125,0,0]);
 for(const p of placements.slice(0,2))hood=U(hood,tagPose(U(B([12,7.55,3.2],[0,38.425,-1.6]),B([12,2,5.6],[0,43,-.4])),p));
 for(const x of [-102,102])hood=D(hood,C(3.5,20,[x,-117,94]));
 for(const x of [-25,25])hood=D(hood,C(3.5,20,[x,-145,94]));
 for(const x of [-80,80]){
  hood=U(hood,B([14,16,8],[x,-110,92]));hood=D(hood,C(3.5,20,[x,-110,94]));
 }
 // Match hood/opaque panel mating surfaces; no interpenetrating corner material.
 hood=D(hood,windshieldWall);
 add('26_hood',hood,'shell',{printShape:hood.rotate([180,0,0]),note:'Low removable hood; front camera is ESP, phone remains in cabin. Two front posts plus fascia feet and windshield feet.'});
 // A separate narrow dark bumper, screwed from below the camera opening.
 let bumper=B([240,4,12],[0,-155.4,-19]);
 for(const x of [-100,100]){bumper=D(bumper,HY(3.5,20,[x,-155.4,-19]));front=D(front,HY(3.5,20,[x,-152,-19]));}
 parts.find(p=>p.name==='20_front_fascia').shape=front;parts.find(p=>p.name==='20_front_fascia').printShape=front.rotate([90,0,0]);
 add('23_front_bumper',bumper,'trim',{printShape:bumper.rotate([90,0,0]),note:'Two M3 x 12 with nuts; decorative bumper, not impact-rated.'});
 // Roof fastens to the existing posts; four upper tag stops engage cards below the roof.
 let roof=B([250,218.8,4],[0,32,140]);
 // Reversible roof-edge trial mounts. Antenna strip above phone; RF performance requires testing.
 for(const x of [-95,95]){
  roof=D(roof,B([38,36,20],[x,70,140]));
  let mount=D(B([44,56,4],[x,70,144]),B([36,24,12],[x,70,144]));
  mount=U(mount,B([34,4,35],[x,74,126.5]),B([34,13,7],[x,78.5,139.5]));
  for(const dx of [-12.5,12.5]){
   mount=U(mount,HY(7,1.2,[x+dx,71.4,113]));
   mount=D(mount,HY(3.5,20,[x+dx,74,113]));
  }
  let cap=D(B([44,40,20],[x,70,156]),B([40.8,36.8,20],[x,70,154.4]));
  cap=U(cap,D(B([44,56,2],[x,70,147]),B([38,36,8],[x,70,147])));
  for(const y of [46,94]){
   mount=D(mount,C(3.5,20,[x,y,144]));cap=D(cap,C(3.5,30,[x,y,147]));roof=D(roof,C(3.5,20,[x,y,140]));
  }
  add('17_uwb_mount_'+x,mount,'uwb',{printShape:mount.rotate([180,0,0]),note:'Reversible 180 degrees around board center in plan. Fit board holes first. Two M3 x 16 roof bolts with nuts; board M3 x 10 nominal. No metal fasteners in upper antenna strip.'});
  add('18_uwb_cap_'+x,cap,'uwb_cap',{printShape:cap.rotate([180,0,0]),note:'Optional removable 1.6 mm plastic antenna cover. Compare RF with/without cover. No metal coating, foil, or carbon-filled filament.'});
  add('REF_uwb_'+x,B([32,1.6,50.5],[x,70,134.75]),'reference');
  // Explicit provisional populated-board and plug allowances, excluded from printable files.
  add('CLR_uwb_components_'+x,B([30,10,30],[x,64.2,130]),'clearance');
  add('CLR_uwb_plug_'+x,B([22,24,16],[x,57.2,115]),'clearance');
  const side=Math.sign(x),endY=side<0?-42:-55;
  const route=U(M.hull([B([8,8,8],[x,43,110]),B([8,8,8],[side*110,42,101])]),B([8,8,65],[side*110,42,72.5]),B([8,42-endY,8],[side*110,(42+endY)/2,40]),B([36,8,8],[side*92,endY,40]));
  add('CLR_uwb_wire_route_'+x,route,'clearance',{note:'8 mm routing corridor to PCB edge, not a harness or connector model. Final header termination requires populated-board check.'});
  // A tie point above the wheel enclosure, away from the tire sweep and antenna.
  let clip=B([10,14,12],[side*110,-25,30]);
  clip=D(clip,B([14,5,4],[side*110,-25,31]));
  const arch=parts.find(p=>p.name==='18_wheel_arch_'+side);arch.shape=U(arch.shape,clip);delete arch.printShape;
 }
 add('CLR_battery_rear_plug',B([24,24,18],[31,112,30]),'clearance',{note:'Provisional rear-facing plug allowance only; actual direction and protrusion unknown.'});
 for(const x of [-102,102])roof=D(roof,C(3.5,18,[x,117,140]));
 for(const x of [-95,95])roof=D(roof,C(3.5,18,[x,-70,140]));
 for(const x of [-40,-25,-10,10,25,40])roof=D(roof,B([4,65,14],[x,15,140]));
 for(const side of [-1,1])roof=U(roof,B([2,20,4],[side*121.3,-50,136]),B([2,12,4],[side*121.3,130,136]));
 for(const p of placements.slice(2))roof=U(roof,tagPose(B([12,4.6,3.2],[0,55.7,-1.6]),p));
 add('21_roof',roof,'roof',{printShape:roof.rotate([180,0,0]),note:'Outer top down. Rear M3 x 12 to posts; front M3 x 8 to cabin panel. Verify phone clearance before choosing longer screws.'});
 add('REF_master_switch_envelope',B([18,18,14],[-111.6,80,17]),'reference');
 // Optical targets: individual tag sizes are metadata, not one global detector scale.
 const tagLayout=[];
 for(const pat of patterns){
  const p=placements[pat.id%6],cell=p.size/8,field=cell*10,carrier=field+6;
  const cells=[];for(let r=0;r<10;r++)for(let c=0;c<10;c++)if(pat.pixels[r][c])cells.push(CS.square([cell,cell],true).translate([(c-4.5)*cell,(4.5-r)*cell]));
  let black=CS.union(cells);
  for(let r=0;r<9;r++)for(let c=0;c<9;c++){const a=pat.pixels[r][c],b=pat.pixels[r][c+1],d=pat.pixels[r+1][c],e=pat.pixels[r+1][c+1];if(a===e&&b===d&&a!==b)black=black.subtract(CS.square([.4,.4],true).translate([(c-4)*cell,(4-r)*cell]));}
  const white=D(B([carrier,carrier,3.2],[0,0,-1.6]),black.offset(.15,'Miter',2,8).extrude(1.4).translate([0,0,-1.2]));
  add(`tag_${String(pat.id).padStart(2,'0')}_white`,tagPose(white,p),'tag_white',{tagId:pat.id,printShape:white,note:`${p.face}; detection edge ${p.size}; white field ${field}; carrier ${carrier}.`});
  black.decompose().forEach((region,i)=>{const s=region.extrude(1.2).translate([0,0,-1.2]);add(`tag_${String(pat.id).padStart(2,'0')}_black_${String(i).padStart(2,'0')}`,tagPose(s,p),'tag_black',{tagId:pat.id,printShape:s});});
  const a=p.a*Math.PI/180,u=[Math.cos(a),Math.sin(a),0],into=[-Math.sin(a),Math.cos(a),0];
  tagLayout.push({id:pat.id,robot:String.fromCharCode(65+Math.floor(pat.id/6)),face:p.face,tag_size_m:p.size/1000,white_field_m:field/1000,carrier_m:carrier/1000,center_CAD_m:p.origin.map(x=>x/1000),R_CAD_from_tag:[[u[0],0,into[0]],[u[1],0,into[1]],[0,-1,0]]});
 }
 const coupon=U(B([119,5,2.4],[0,-54,1.2]),rail(80,-23));
 add('FIT_slide_guide',coupon,'coupon',{printShape:coupon.rotate([180,0,0])});
 add('FIT_slide_card',B([106,30,3.2],[0,0,1.6]),'coupon');
 add('FIT_white_pocket',D(B([25,25,3.2],[0,0,1.6]),B([10.3,10.3,1.4],[0,0,2.7])),'coupon');
 add('FIT_black_inlay',B([10,10,1.2],[0,0,.6]),'coupon');
 let blank=B([54,32,3],[0,0,1.5]);for(const x of [-21,21])blank=D(blank,C(3.5,10,[x,-6,1.5]));
 add('OPTION_camera_blank',blank,'coupon',{note:'Optional universal cover for an unoccupied front/rear ESP aperture. Two holes at x +/-21, v=-6 from aperture center. Mount behind fascia, M3 x10 nominal.'});
 const parameters={revision:'R05 fit prototype',body_mm:[250,298.8,213.5],body_without_uwb_pods_mm:[250,298.8,189.5],hood_top_ground_height_mm:143.5,base_mm:[224,254,4],ground_z:-47.5,wheel_d:65,wheel_w:25,wheel_track:180,axle_y:-52,axle_z:-15,phone_orientation:'landscape',phone_lens_offset_CAD_x_mm:30,phone_lens_offset_is_assumed:true,esp_mounts:'front and rear centered; optional occupancy',power_carrier:'one-piece side-by-side battery plate and DFR0946',measured_battery_mm:[71,38,65],measured_plate_footprint_mm:[84,43],measured_assembled_height_mm:71,plate_installed_rise_mm:6,plate_rise_is_inferred:true,battery_model_unconfirmed:true,battery_plug_projection_unmeasured:true,uwb_board_center_baseline_mm:190,uwb_antenna_phase_centers_unmeasured:true,uwb_mount_is_RF_trial:true,tag_family:'tag36h11',tag_size_front_mm:50,tag_size_side_rear_mm:80,intended_follow_distance_m:[.5,1.5],distance_tested:false,bed:[330,320,325]};
 return {parameters,parts,tagLayout};
}
module.exports={build,main:()=>build().parts.filter(p=>p.tagId===undefined||p.tagId<6).map(p=>p.shape)};
