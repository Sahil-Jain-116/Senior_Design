// Layer-support screening, not G-code or a physical print qualification.
import {createRequire}from'node:module';import{pathToFileURL}from'node:url';import fs from'node:fs';
globalThis.robotManifold=await(await import(pathToFileURL(process.env.MANIFOLD_MODULE))).default();globalThis.robotManifold.setup();
process.env.JSCAD_MODELING=new URL('./manifold_adapter.js',import.meta.url).pathname.replace(/^\/([A-Z]:)/,'$1');
const require=createRequire(import.meta.url),{CrossSection:CS}=globalThis.robotManifold;
const current=require('./robot_shell').build().parts,old=require('./r06_components').build().parts;
const targets=p=>!['reference','clearance','filament_pin','coupon','tag_white','tag_black'].includes(p.group)&&!p.name.startsWith('KEY_');
const report=[];
for(const[rev,parts]of[['R06',old],['R07',current]])for(const p of parts.filter(targets)){
 let s=p.printShape||p.shape;
 if(!p.printShape)s=s.rotate(p.rotation.map(r=>r*180/Math.PI));
 const bb=s.boundingBox();s=s.translate([0,0,-bb.min[2]]);
 let prev=s.slice(.1),bed=prev.area(),union=CS.square([0,0]),max=0,count=0,first=[];
 for(let z=.3;z<bb.max[2]-bb.min[2];z+=.2){
  const next=s.slice(z),grown=prev.offset(.205),over=next.subtract(grown),area=over.area();
  if(area>.05){union=union.add(over);count++;max=Math.max(max,area);if(first.length<8)first.push({z_mm:+z.toFixed(1),area_mm2:+area.toFixed(2)});}
  prev.delete();grown.delete();over.delete();prev=next;
 }
 report.push({revision:rev,part:p.name,first_layer_contact_mm2:+bed.toFixed(2),overhang_projection_mm2:+union.area().toFixed(2),worst_layer_new_area_mm2:+max.toFixed(2),flagged_layers:count,first_flagged_layers:first});
 console.log(rev,p.name,'projection',union.area().toFixed(1),'max-layer',max.toFixed(1));prev.delete();union.delete();
}
fs.writeFileSync(new URL('./printability_checks.json',import.meta.url),JSON.stringify({layer_height_mm:.2,per_layer_growth_mm:.205,method:'Union of layer regions outside previous layer offset. Includes short bridge closures; not generated support area/time/material. Does not prove strength, adhesion or print success.',parts:report},null,2));
