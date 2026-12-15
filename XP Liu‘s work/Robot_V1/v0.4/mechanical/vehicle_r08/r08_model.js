// R08: broad keyed load paths and chassis-carried equipment. Units mm.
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
 const add=(name,shape,group,rot=[0,0,0],note='R08 fit prototype. Validate real hardware and loads.')=>{let p={name,shape,group,printShape:shape.rotate(rot),rotation:[0,0,0],qty:1,note};parts.push(p);return p;};
 const pin=(name,c,axis,len)=>{add('STOCK_'+name,(axis==='X'?HX:axis==='Y'?HY:C)(1.75,len,c),'filament_pin');pins.push({name,center_mm:c,axis,cut_length_mm:len,diameter_mm:1.75,retention:'Pin traverses both mating members; capture ends with a tie or lid.'});};
 let base=U(get('01_chassis').shape,B([8.6,12.6,4],[0,-97,2]),B([12.6,10.6,4],[-107,80,2]));
 for(const x of [-106,106])base=U(base,B([6.6,8.6,4],[x,125,2]));
 for(const p of parts)if(/switch/.test(p.name)){p.shape=p.shape.translate([0,-70,0]);if(p.printShape)p.printShape=p.printShape.translate([0,-70,0]);}
 base=D(base,U(B([12.6,5.6,20],[-107,7.5,2]),B([6.6,5.6,20],[-107,12.5,2])));
 function socket(x,y,tx,ty,top,margin=10){
  base=U(base,B([tx+margin,ty+10,4],[x,y,2]));
  let collar=D(B([tx+margin,ty+10,top-4],[x,y,(top+4)/2]),B([tx+.6,ty+.6,top-3.9],[x,y,(top+4.1)/2]),HX(2.1,tx+18,[x,y,(top+4)/2]));
  // A shallow belt groove locates a 2.5 mm tie over the two flush pin ends.
  for(const s of [-1,1])collar=D(collar,B([1,ty+12,3.5],[x+s*(tx+margin)/2,y,(top+4)/2]),B([tx+margin+2,1,3.5],[x,y+s*(ty+10)/2,(top+4)/2]));
  base=U(base,collar);
  for(const d of [-1,1])base=D(base,B([3.5,5,12],[x+d*(tx/2+7),y,2]));
 }
 // The lowered phone moves ahead of the mainboard so both supports reach the base directly.
 for(const p of parts)if(/REF_phone|CLEAR_phone|REF_camera_lens/.test(p.name))p.shape=p.shape.translate([0,-29,-17]);
 const px=-34.18;
 let tray=U(B([174,6,64],[px,-93.6,68]),B([174,22.4,4],[px,-101.8,38]),yz([[-114,39.95],[-108,39.95],[-114,46]],174,px));
 for(const x of [px-85,px+85])tray=U(tray,B([4,22.4,16],[x,-101.8,48]));
 for(const x of [-106,12])tray=D(tray,B([4,14,12],[x,-93.6,78]),B([4,14,10],[x,-103,38]));
 for(const x of [px-86,px+86])tray=D(tray,B([3,10,4],[x,-93.6,87]));
 for(const x of [-94,30]){
  socket(x,-98,8,18,12);
  let cheek=yz([[-115,12],[-107,12],[-107,4],[-89,4],[-89,12],[-80.6,12],[-80.6,100],[-90.6,100],[-90.6,36],[-105,36],[-115,26]],8,x);
  cheek=D(cheek,HX(2.1,24,[x,-98,8]),B([20,5,3.5],[x,-98,18]));
  if(x<0)cheek=D(cheek,B([40,80.6,3.6],[-91,-52,24]));
  for(const z of [60,88]){
   // Open-backed, broad clevis mortise: pin ends are accessible behind the backplate.
   for(const dx of [-7.15,7.15])tray=U(tray,yz([[-90.65,z-15.6],[-84,z-9],[-84,z+9],[-90.65,z+9]],5.7,x+dx));
   cheek=D(cheek,HX(2.1,26,[x,-87.6,z]));tray=D(tray,HX(2.1,24,[x,-87.6,z]));
   pin('phone_tray_'+x+'_'+z,[x,-87.6,z],'X',20);
   for(const dx of [-14,14])tray=D(tray,B([3.5,12,5],[x+dx,-93.6,z]));
  }
  add('05_phone_wide_cheek_'+x,cheek,'phone',[0,90,0],'Broad face down; enclosed root mortise and two tray mortises. Root tie captures flush pin ends.');
  pin('phone_socket_'+x,[x,-98,8],'X',17);
 }
 tray=D(tray,B([10,60,100],[-124.8,-100,70]));
 add('06_phone_band_cradle',tray,'phone',[0,0,0],'Bottom down. Broad rear clevises with 45-degree gussets. Soft pads, edge stops and two bands or padded reusable ties; keep lens/buttons/USB clear.');
 for(const s of [-1,1]){
  const x=s*107.5,bx=s*95;socket(x,76,14,8,14,6);
  let post=U(B([14,8,96],[x,76,52]),B([20,8,8],[x,76,18]),B([39,8,39],[bx,76,119.5]));
  post=D(post,HX(2.1,34,[x,76,9]),B([30,5,3.5],[x,76,25]));
  for(const dx of [-12.5,12.5])post=D(U(post,HY(7,1.4,[bx+dx,71.5,113])),HY(3.6,18,[bx+dx,76,113]));
  for(const z of [45,75])post=D(post,B([4,16,8],[x,76,z]));
  add('17_uwb_straight_post_'+s,post,'uwb',[-90,0,0],'Rear face down. One-piece straight stem and carrier seat. Board ties through mounting holes; no wires/ties across the antenna extension.');
  pin('uwb_socket_'+s,[x,76,9],'X',19);
 }
 let plate=get('16_front_flat_plate').shape,rib=get('16_front_planar_rib').shape;
 for(const z of [24,78]){plate=D(U(plate,B([20,6,12],[0,-140.3,z])),B([6.6,14,6.6],[0,-141.8,z]),HX(2.1,24,[0,-141.8,z]));rib=D(rib,HX(2.1,20,[0,-141.8,z]));pin('front_plate_'+z,[0,-141.8,z],'X',20);}
 rib=D(rib,B([14,5,3.5],[0,-119,13]));for(const x of [-8,8])base=D(base,B([3.5,6,12],[x,-119,2]));
 get('16_front_flat_plate').shape=plate;get('16_front_flat_plate').printShape=plate.rotate([90,0,0]);get('16_front_flat_plate').note='Front flat face down, thickened mortises face up. Tie board through the side passages.';get('16_front_planar_rib').shape=rib;get('16_front_planar_rib').printShape=rib.rotate([0,90,0]);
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
 for(const [n,s,r]of [['FIT_phone_root_socket',base.intersect(B([20,28,20],[-94,-98,10])),[0,0,0]],['FIT_phone_root_tenon',get('05_phone_wide_cheek_-94').shape.intersect(B([14,32,22],[-94,-98,12])),[0,90,0]],['FIT_shell_tenon',get('20_side_panel_1').shape.intersect(B([18,26,30],[118,-137,25])),[0,90,0]],['FIT_shell_mortise',front.intersect(B([20,26,30],[116,-141,25])),[90,0,0]]])add(n,s,'coupon',r);
 let gauge=B([60,18,6],[0,0,3]);for(const [i,d]of [1.9,2,2.1,2.2].entries()){gauge=D(gauge,C(d,12,[-22.5+i*15,-4,3]),HY(d,24,[-22.5+i*15,0,3]));}add('FIT_pin_bore_gauge',gauge,'coupon');
 const cr=get('06_phone_band_cradle').shape.intersect(B([40,14,32],[30,-90.5,60]));add('FIT_phone_clevis',cr,'coupon',[0,0,0]);
 const tongue=get('05_phone_wide_cheek_30').shape.intersect(B([8,10,28],[30,-85.6,60]));add('FIT_phone_clevis_tongue',tongue,'coupon',[0,90,0]);
 return {...old,parts,parameters:{...old.parameters,revision:'R08 simplified keyed structure / Fusion rebuild',phone_center_y_mm:-103,phone_bottom_z_mm:40,phone_camera_nominal_mm:[30,-108,100.145],phone_retention:'Padded split cradle, edge stops, bands or padded reusable ties',uwb_support:'Straight 8 mm plate; original board positions',switch_shift_mm:[0,-70,0],pin_stock:pins,structural_joint:'Broad mortises carry loads. Pins traverse both members. Ties or lids capture pin ends.',printability_physically_verified:false}};
}
module.exports={build};
