// R03 short-nose utility vehicle, six mixed-size tags. Millimeters; +Y rear, +Z up.
const {Manifold:M,CrossSection:CS}=globalThis.robotManifold;
const B=(s,c)=>M.cube(s,true).translate(c);
const C=(d,h,c)=>M.cylinder(h,d/2,d/2,40,true).translate(c);
const HY=(d,h,c)=>C(d,h,[0,0,0]).rotate([90,0,0]).translate(c);
const HX=(d,h,c)=>C(d,h,[0,0,0]).rotate([0,90,0]).translate(c);
const U=(...p)=>M.union(p.flat()),D=(...p)=>M.difference(p.flat());
const parts=[];
const add=(name,shape,group,extra={})=>{parts.push({name,shape,group,qty:1,rotation:[0,0,0],note:'R03 fit prototype; verify physical hardware and supports.',...extra});return shape;};
const pose=(s,a,o)=>s.rotate([90,0,0]).rotate([0,0,a]).translate(o);
// ID order per robot: front-left, front-right, right, rear-right, rear-left, left.
const placements=[
 {face:'front_left',size:50,a:0,origin:[80,-151,50]},
 {face:'front_right',size:50,a:0,origin:[-80,-151,50]},
 {face:'right',size:80,a:270,origin:[-122.6,61,100]},
 {face:'rear_right',size:80,a:180,origin:[-60,139,100]},
 {face:'rear_left',size:80,a:180,origin:[60,139,100]},
 {face:'left',size:80,a:90,origin:[122.6,61,100]}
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
  if(['shell','roof','tag_white','tag_black','coupon'].includes(p.group)||/tof_|master_switch/.test(p.name))continue;
  const delta=/esp32cam/.test(p.name)?[0,12,0]:[0,0,0];
  parts.push({...p,shape:p.shape.translate(delta)});
 }
 // Side silhouette: low bumper nose, sloping opaque windshield, straight service roof.
 // Extrude Y/Z profile through X. A y-axis rotation maps local (u,v,n) to (n,u,v).
 const profile=[[-153.4,-32],[141.4,-32],[141.4,180],[-127.4,180],[-153.4,95]];
 const sideSheet=new CS([profile]).extrude(2.4).rotate([90,0,90]);
 for(const side of [-1,1]){
  let s=side>0?sideSheet.translate([122.6,0,0]):sideSheet.translate([-125,0,0]);
  const p=placements[side>0?5:2];
  s=D(s,tagPose(slotCut(80),p),HX(71,30,[side*123,-52,-15]));
  s=U(s,tagPose(rail(80,80),p));
  // Flush opaque side-window inlay, clear of the tag quiet zone.
  const windowCS=new CS([[[-115,112],[-24,112],[-24,164],[-99,164]]]);
  const window=windowCS.extrude(1.2).rotate([90,0,90]).translate([side>0?123.8:-125,0,0]);
  const windowPocket=windowCS.offset(.15,'Miter',2,8).extrude(1.5).rotate([90,0,90]).translate([side>0?123.7:-125.2,0,0]);
  s=D(s,windowPocket);
  add(side>0?'25_window_left':'25_window_right',window,'trim',{printShape:window.rotate([0,side>0?-90:90,0]),note:'Opaque matte black decorative inlay, 0.1 mm back allowance for adhesive. Keep glue away from tags.'});
  const a=side>0?90:270;
  for(const u of [-100,100])s=U(s,pose(tongue(u,18.6),a,[side*122.6,0,0]));
  if(side<0)s=D(s,HX(6.8,30,[-123,80,27]));
  add(side>0?'20_side_left':'20_side_right',s,'shell',{printShape:s.rotate([0,side>0?90:-90,0]),note:'Exterior down. Wheel arch reveals inset tire only; review slide-rail bridges.'});
 }
 // Rear face: paired 80 mm tags plus a low central ESP camera aperture.
 let rear=B([245.2,2.4,212],[0,140.2,74]);
 for(const p of placements.slice(3,5))rear=U(D(rear,tagPose(slotCut(80),p)),tagPose(rail(80,80),p));
 for(const u of [-87,87])rear=U(rear,pose(tongue(u,20),180,[0,139,0]));
 rear=D(rear,B([26,24,22],[0,139,33]));
 for(const x of [-21,21])rear=D(rear,HY(3.5,24,[x,139,27]));
 add('20_rear',rear,'shell',{printShape:rear.rotate([-90,0,0])});
 // Front lower fascia: two headlamp-position tags, central phone camera and two ToFs.
 let front=B([245.2,2.4,127],[0,-152.2,31.5]);
 for(const p of placements.slice(0,2))front=U(D(front,tagPose(slotCut(50),p)),tagPose(rail(50,45),p));
 for(const u of [-80,80])front=U(front,pose(tongue(u,32),0,[0,-151,0]));
 front=D(front,B([64,30,48],[0,-151,27]));
 for(const x of [-28,28]){
  front=D(front,B([13,30,13],[x,-151,70]));
  for(const dx of [-7.5,7.5]){front=U(front,HY(7,7,[x+dx,-147.5,86]));front=D(front,HY(3.5,24,[x+dx,-148,86]));}
  let bracket=B([23,3,34],[x,-142.5,72]);
  for(const dx of [-7.5,7.5])bracket=D(bracket,HY(3.5,16,[x+dx,-142.5,86]),B([2.8,14,15],[x+dx,-142.5,68]));
  bracket=D(bracket,B([8,12,12],[x,-142.5,70]));
  add(x<0?'16_tof_left_seat':'16_tof_right_seat',bracket,'sensors',{printShape:bracket.rotate([-90,0,0]),note:'Front fascia mount; upper two M3 screws and a soft strap. Keep ToF optics exposed.'});
  add('REF_tof_'+x,B([17,2,22],[x,-146.5,70]),'reference');add('REF_tof_lens_'+x,HY(5,4,[x,-149,70]),'reference');
 }
 for(const x of [-25,25]){front=U(front,B([14,12,4],[x,-145,93]));front=D(front,C(3.5,20,[x,-145,94]));}
 // Flared dark camera baffle conceals the phone body without adding optical glazing.
 const outer=M.hull([B([74,1,58],[0,-150.5,27]),B([26,1,24],[0,-127,27])]);
 const inner=M.hull([B([64,4,48],[0,-152,27]),B([22,5,20],[0,-125.5,27])]);
 let baffle=D(U(outer,B([7,5,10],[-35,-148.5,27]),B([7,5,10],[35,-148.5,27])),inner);
 for(const x of [-35,35]){baffle=D(baffle,HY(3.5,8,[x,-150.5,27]));front=D(front,HY(3.5,16,[x,-152,27]));}
 add('24_camera_baffle',baffle,'trim',{printShape:baffle.rotate([90,0,0]),note:'Wide mouth down, matte black. Two M3 x 12 nominal. Check actual camera field of view; no clear plastic over lens.'});
 add('20_front_fascia',front,'shell',{printShape:front.rotate([90,0,0]),note:'Exterior down. Review the long chassis tongues and camera window in the slice.'});
 // Sloped windshield-shaped opaque panel: print independently so it can lie flat.
 const slopeProfile=[[-151,95],[-125,180],[-127.4,180],[-153.4,95]];
 let windshield=new CS([slopeProfile]).extrude(245.2).rotate([90,0,90]).translate([-122.6,0,0]);
 for(const x of [-25,25]){windshield=U(windshield,B([14,12,4],[x,-145,97]));windshield=D(windshield,C(3.5,20,[x,-145,97]));}
 for(const p of placements.slice(0,2))windshield=U(windshield,tagPose(U(B([12,13.35,3.2],[0,41.325,-1.6]),B([12,3,5.6],[0,46.5,-.4])),p));
 add('22_windshield_panel',windshield,'windshield',{printShape:windshield.rotate([90+ Math.atan(26/85)*180/Math.PI,0,0]),note:'Opaque dark panel, not an optical window. Lay sloped broad face down; review clips and feet for supports. Two M3 bolts join front fascia.'});
 // A separate narrow dark bumper, screwed from below the camera opening.
 let bumper=B([240,4,12],[0,-155.4,-19]);
 for(const x of [-100,100]){bumper=D(bumper,HY(3.5,20,[x,-155.4,-19]));front=D(front,HY(3.5,20,[x,-152,-19]));}
 parts.find(p=>p.name==='20_front_fascia').shape=front;parts.find(p=>p.name==='20_front_fascia').printShape=front.rotate([90,0,0]);
 add('23_front_bumper',bumper,'trim',{printShape:bumper.rotate([90,0,0]),note:'Two M3 x 12 with nuts; decorative bumper, not impact-rated.'});
 // Roof fastens to the existing posts; four upper tag stops engage cards below the roof.
 let roof=B([250,268.8,4],[0,7,182]);
 for(const x of [-102,102])for(const y of [-117,117])roof=D(roof,C(3.5,18,[x,y,182]));
 for(const x of [-40,-25,-10,10,25,40])roof=D(roof,B([4,65,14],[x,15,182]));
 for(const side of [-1,1])roof=U(roof,B([2,32,4],[side*121.3,-100,178]),B([2,12,4],[side*121.3,130,178]));
 for(const p of placements.slice(2))roof=U(roof,tagPose(B([12,26.6,3.2],[0,66.7,-1.6]),p));
 // Card top is Z=153, roof fingers stop at 153.4. Rounded rail corners are optional later.
 add('21_roof',roof,'roof',{printShape:roof.rotate([180,0,0]),note:'Outer top down; tag-stop fingers need support inspection. Four M3 x 12 roof screws.'});
 add('REF_master_switch_envelope',B([18,18,14],[-111.6,80,27]),'reference');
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
 const parameters={revision:'R03 fit prototype',body_mm:[250,298.8,231.5],base_mm:[224,254,4],ground_z:-47.5,wheel_d:65,wheel_w:25,wheel_track:180,axle_y:-52,axle_z:-15,tag_family:'tag36h11',tag_size_front_mm:50,tag_size_side_rear_mm:80,intended_follow_distance_m:[.5,1.5],distance_tested:false,bed:[330,320,325]};
 return {parameters,parts,tagLayout};
}
module.exports={build,main:()=>build().parts.filter(p=>p.tagId===undefined||p.tagId<6).map(p=>p.shape)};
