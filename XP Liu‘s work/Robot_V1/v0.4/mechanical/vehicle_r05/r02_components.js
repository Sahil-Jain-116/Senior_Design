// R02 compact enclosed differential-drive prototype. Units mm; +Y rear, +Z up.
// Fits and loads remain subject to physical validation. No vendor STEP geometry implied.
const j=require(process.env.JSCAD_MODELING||'@jscad/modeling');
const {Manifold:M,CrossSection:CS}=globalThis.robotManifold;
const {cuboid,cylinder}=j.primitives;
const {translate:T,rotateX:RX,rotateY:RY,rotateZ:RZ}=j.transforms;
const {union:U,subtract:D}=j.booleans;
const B=(s,c)=>cuboid({size:s,center:c});
const C=(d,h,c,segments=32)=>cylinder({radius:d/2,height:h,center:c,segments});
const HY=(d,h,c)=>T(c,RX(Math.PI/2,C(d,h,[0,0,0])));
const HX=(d,h,c)=>T(c,RY(Math.PI/2,C(d,h,[0,0,0])));
const old=require('./r01_components').build().parts;
const patterns=require('./tag_patterns.json');
const P={revision:'R02 fit prototype',body_mm:[228.8,258.8,231.5],base_mm:[224,254,4],ground_z:-47.5,
 wheel_d:65,wheel_w:25,wheel_track:180,axle_y:-52,axle_z:-15,motor_x:54,
 tag_family:'tag36h11',tag_detection_edge:100,tag_white_field:125,tag_cassette:131,
 tag_center_z:112.5,tag_center_ground_height:160,phone_bottom:9,phone_shift:-23,
 phone_lens_ground_height_assumed:74.14,bed:[330,320,325]};
const parts=[];
const add=(name,shape,group,rotation=[0,0,0],note='',extra={})=>{parts.push({name,shape,group,qty:1,rotation,note,...extra});return shape;};
const reuse=(name,delta,newname=name,group)=>{const p=old.find(p=>p.name===name);return add(newname,T(delta,p.shape),group||p.group,p.rotation,p.note);};
// Local panel coordinates are u right, v up, n outward, as seen from outside.
const faces=[{name:'front',a:0,w:224.0,origin:[0,-127,112.5]},
 {name:'right',a:90,w:258.8,origin:[112,0,112.5]},
 {name:'rear',a:180,w:224.0,origin:[0,127,112.5]},
 {name:'left',a:270,w:258.8,origin:[-112,0,112.5]}];
const pose=(s,f)=>s.rotate([90,0,0]).rotate([0,0,f.a]).translate(f.origin);
const bolts=[];
function build(){
 parts.length=0;bolts.length=0;
 let base=B([224,254,4],[0,0,2]);
 const cut=[];
 for(const x of [-66,66])for(const y of [-76,36]){cut.push(C(3.5,20,[x,y,2]));add(`02_pcb_${x}_${y}`,D(C(9,10,[x,y,9]),C(3.5,14,[x,y,9])),'structure');}
 for(const side of [-1,1]){
  cut.push(B([31.5,76,22],[side*90.25,-52,2]),B([34,6,22],[side*54,-83,4]));
  // Saddle end holes retain the validated R01 local hole offsets.
  for(const y of [-90,-8])cut.push(C(3.5,20,[side*(y===-90?62:54),y,2]));
  reuse(side<0?'09_motor_saddle_left':'10_motor_saddle_right',[-side*20,0,0]);
  reuse('REF_motor_'+side,[-side*20,0,0]);reuse('REF_motor_encoder_'+side,[-side*20,0,0]);
  reuse('REF_wheel_'+side,[-side*21,0,0]);
  // Removable wheel-arch roofs keep wiring clear of the moving tires.
  let arch=U(B([35,80,3],[side*91,-52,24]),B([3,80,19],[side*107,-52,13.5]));
  for(const y of [-87,-17]){arch=U(arch,B([8,10,4],[side*106,-52+(y+52),6]));arch=D(arch,C(3.5,28,[side*108,y,10]));cut.push(C(3.5,20,[side*108,y,2]));}
  add('18_wheel_arch_'+side,arch,'structure',[Math.PI,0,0],'Roof down; check tire runout and hub insertion. Nominal tire roof clearance 5 mm.');
 }
 for(const x of [-20,20])cut.push(C(4.5,20,[x,99,0]));
 reuse('11_caster_spacer',[0,0,0]);reuse('REF_caster',[0,0,0]);
 // Rear battery plate: open footprint and strap paths, no guessed proprietary latch.
 let tray=U(B([110,88,2.4],[31,77,5.2]),B([3,82,6],[-22.5,77,9]),B([3,82,6],[84.5,77,9]),B([110,3,6],[31,119.5,9]));
 for(const x of [-20,82])for(const y of [53,84]){tray=D(tray,B([5,23,20],[x,y,7]));cut.push(B([5,23,20],[x,y,2]));}
 for(const x of [-12,74])for(const y of [44,110]){tray=D(tray,C(3.5,20,[x,y,6]));cut.push(C(3.5,20,[x,y,2]));}
 for(const x of [-20,20])tray=D(tray,C(10,15,[x,99,5]));
 tray=D(tray,B([18,10,20],[87,123,8]));
 for(const x of [-66,66])tray=D(tray,C(10.5,20,[x,36,5]));
 add('03_battery_tray',tray,'power',[0,0,0],'104 x 82 mm usable. Verify NP-F plate; two straps and an insulating non-slip pad.');
 for(const x of [-84,-38])for(const y of [60,93])cut.push(B([3.5,14,20],[x,y,2]));
 reuse('REF_battery_and_plate_envelope',[0,4,0]);reuse('REF_DFR0946_envelope',[0,4,0]);
 reuse('REF_mainboard_v04',[0,20,0]);reuse('REF_component_clearance',[0,20,0]);
 // Four rails tie the base to a removable roof. Side-entry captive M3 nuts avoid long bolts.
 for(const sx of [-1,1])for(const sy of [-1,1]){
  const x=sx*102,y=sy*117;
  let post=B([12,12,176],[x,y,92]);
  for(const z of [9,175]){post=D(post,C(7.05,2.8,[x,y,z],6),B([7,6.3,2.8],[x-sx*3.5,y,z]));}
  post=D(post,C(3.5,190,[x,y,92]));cut.push(C(3.5,20,[x,y,2]));bolts.push([x,y]);
  if(sy>0){
   post=U(post,B([34,18,4],[sx*91,114,112]),B([34,4,14],[sx*85,112,119]));
   for(const dx of [-12.5,12.5]){post=U(post,HY(7,3,[sx*85+dx,110.5,119]));post=D(post,HY(3.5,20,[sx*85+dx,112,119]));}
   add('REF_uwb_'+sx,B([32,1.6,50.5],[sx*85,108.2,140.75]),'reference');
  }
  add(`04_corner_${sx}_${sy}`,post,'structure',[Math.PI/2,0,0],'Print on side; support rear UWB bracket if needed. M3 nuts AF 5.5-6 mm; dry-fit nut pockets.');
 }
 // Inverted phone: lower lens faces front; USB end remains accessible under the lid.
 reuse('06_phone_cradle',[-46,-86,-69]);
 for(const side of [-1,1]){
  const x=-23+side*42;
  let jaw=U(B([5,14,49],[x,-115,41.5]),B([17,4,49],[x-side*6,-109,41.5]),B([7,2,23],[x-side*1,-122,28.5]));
  jaw=D(jaw,B([30,8,28],[x,-124,57]));
  for(const z of [26,57])jaw=D(jaw,HY(3.5,14,[-23+side*37,-109,z]));
  add(side<0?'07_phone_jaw_left':'08_phone_jaw_right',jaw,'phone',[-Math.PI/2,0,0],'Short front toe stays below tag rails; soft strap retains upper phone. Check buttons and case.');
 }
 let spine=U(B([28,8,105],[0,-99,60.5]),B([32,12,4],[0,-97,6]));
 for(const z of [39,96])spine=D(spine,HY(3.5,20,[0,-99,z]));
 for(const x of [-9,9]){spine=D(spine,C(3.5,14,[x,-97,5]));cut.push(C(3.5,20,[x,-97,2]));}
 add('05_low_phone_spine',spine,'phone',[-Math.PI/2,0,0],'Two M3 carriage bolts through slots. Adjust actual main lens to X=0; strap and pad phone.');
 add('REF_phone',B([74.29,8.87,163.64],[-23,-116,90.82]),'reference');
 add('REF_phone_main_lens',HY(12,4,[0,-121,26.64]),'reference');
 // Universal strap seats for two different ToF PCB variants and the new ESP32-CAM.
 for(const [name,x,y,w,h,sgn] of [['tof_left',-84,-109,22,30,-1],['tof_right',84,-109,22,30,-1],['esp32cam',0,117,39,46,1]]){
  const wallY=sgn<0?-115:y-2;
  let mount=U(B([w,14,3],[x,y,5.5]),B([w,3,h],[x,wallY,7+h/2]));
  if(sgn<0)for(const dx of [-8,8]){mount=D(mount,C(3.5,16,[x+dx,y,5]));cut.push(C(3.5,20,[x+dx,y,2]));}
  else{
   mount=B([39,3,46],[0,115,30]);
   for(const sx of [-1,1]){mount=U(mount,B([9,13.5,18],[sx*21,120.25,27]));mount=D(mount,HY(3.5,30,[sx*21,121,27]));}
  }
  for(const dx of [-w/2+4,w/2-4])mount=D(mount,B([3,10,16],[x+dx,wallY,27]));
  mount=D(mount,B([w-12,10,14],[x,wallY,28]));
  add('16_'+name+'_seat',mount,'sensors',[sgn*Math.PI/2,0,0],'Universal soft strap seat; measure actual header/lens depth and ensure unobstructed optics.');
  add('REF_'+name,B([name==='esp32cam'?27:17,2,name==='esp32cam'?40.5:22],[x,sgn<0?-118.5:120.3,sgn<0?27:33]),'reference');
  add('REF_'+name+'_lens',HY(name==='esp32cam'?8:5,4,[x,sgn<0?-121.5:123.5,sgn<0?27:33]),'reference');
 }
 // Outer panels with integrated inward slide guides; tags slide down after roof removal.
 for(const f of faces){
  let panel=B([f.w,212,2.4],[0,-38.5,1.2]);
  panel=D(panel,B([127,127,20],[0,0,0]));
  for(const sign of [-1,1])panel=U(panel,B([6.25,134.5,5.8],[sign*68.875,.25,-.5]),B([8.5,134.5,2.2],[sign*67.75,.25,-4.5]));
  panel=U(panel,B([144,1.25,8],[0,-66.375,-1.6]));
  const tongueU=f.name==='front'?80:f.name==='rear'?87:100;
  for(const u of [-tongueU,tongueU]){
   panel=U(panel,B([12,8,10],[u,-112.5,-3]),B([16,4,10],[u,-106.5,-3]));
   cut.push(pose(B([12.4,12,8.4],[u,-110.5,-4]),f));
  }
  if(f.name==='front'){
   panel=D(panel,B([32,28,18],[0,-85.5,0]));
   for(const x of [-84,84])panel=D(panel,B([20,16,18],[x,-85.5,0]));
  }
  if(f.name==='rear'){panel=D(panel,B([26,22,18],[0,-79.5,0]));for(const x of [-21,21])panel=D(panel,C(3.5,20,[x,-85.5,0]));}
  if(f.name==='left')panel=D(panel,C(6.8,20,[-80,-85.5,0]));
  add('20_panel_'+f.name,pose(panel,f),'shell',[0,0,0],'Exterior flat on bed. Integrated hidden slide guides; inspect short retaining-lip bridges.',{printShape:panel.rotate([180,0,0])});
  if(f.name==='front'){
   const coupon=panel.intersect(B([144,32,20],[0,-51,0]));
   add('FIT_slide_guide',coupon,'coupon',[0,0,0],'Fit coupon only; exterior down.',{printShape:coupon.rotate([180,0,0])});
   add('FIT_slide_card',B([131,30,3.2],[0,0,1.6]),'coupon',[0,0,0],'Fit coupon only; must slide by hand without force.');
   add('FIT_white_pocket',D(B([25,25,3.2],[0,0,1.6]),B([12.8,12.8,1.4],[0,0,2.7])),'coupon');
   add('FIT_black_inlay',B([12.5,12.5,1.2],[0,0,.6]),'coupon');
  }
 }
 add('REF_master_switch_envelope',B([18,18,14],[-101,80,27]),'reference');
 // Roof captures panel and cassette tops. Corner locating lips leave tag channels clear.
 let roof=B([228.8,258.8,4],[0,0,182]);
 for(const sx of [-1,1])for(const sy of [-1,1])roof=U(roof,B([35,2,4],[sx*92,sy*125.7,178]),B([2,41,4],[sx*110.7,sy*105,178]));
 for(const f of faces)roof=U(roof,pose(B([20,1.6,3.2],[0,66.7,-1.6]),f));
 for(const [x,y]of bolts)roof=D(roof,C(3.5,14,[x,y,182]));
 for(const x of [-40,-25,-10,10,25,40])roof=D(roof,B([4,65,12],[x,15,182]));
 add('21_roof',roof,'roof',[Math.PI,0,0],'Roof exterior down. M3 x 12 nominal top fasteners; keep vents clear.');
 add('01_base',D(base,...cut),'structure',[0,0,0],'224 x 254 mm. Print after motor/hub and caster fit coupon checks.');
 // Actual official tag36h11 pixels, merged before pocket offset: no seams inside black regions.
 for(const pat of patterns){
  const cells=[];
  for(let row=0;row<10;row++)for(let col=0;col<10;col++)if(pat.pixels[row][col])cells.push(CS.square([12.5,12.5],true).translate([(col-4.5)*12.5,(4.5-row)*12.5]));
  let black=CS.union(cells);
  // Split diagonal-only point contacts with 0.4 mm relief, avoiding non-manifold STL edges.
  // Full edge-sharing black cells remain seamless; the nominal outer detection edge stays 100 mm.
  for(let r=0;r<9;r++)for(let c=0;c<9;c++){
   const a=pat.pixels[r][c],b=pat.pixels[r][c+1],d=pat.pixels[r+1][c],e=pat.pixels[r+1][c+1];
   if(a===e&&b===d&&a!==b)black=CS.difference(black,CS.square([.4,.4],true).translate([(c-4)*12.5,(4-r)*12.5]));
  }
  const pocket=black.offset(.15,'Miter',2,8).extrude(1.4).translate([0,0,-1.2]);
  const white=D(B([131,131,3.2],[0,0,-1.6]),pocket),face=faces[pat.id%4];
  add(`tag_${String(pat.id).padStart(2,'0')}_white`,pose(white,face),'tag_white',[0,0,0],'White; 131 mm carrier, 125 mm quiet-zone field, 100 mm detection edge.',{printShape:white,tagId:pat.id});
  black.decompose().forEach((region,k)=>{
   const s=region.extrude(1.2).translate([0,0,-1.2]);
   add(`tag_${String(pat.id).padStart(2,'0')}_black_${String(k).padStart(2,'0')}`,pose(s,face),'tag_black',[0,0,0],'Matte black; bond in corresponding recess, flush face; retain code orientation.',{printShape:s,tagId:pat.id});
  });
 }
 return {parameters:P,parts};
}
module.exports={build,main:()=>build().parts.filter(p=>p.tagId===undefined||p.tagId<4).map(p=>p.shape)};
