import{createRequire}from'node:module';import{pathToFileURL}from'node:url';
globalThis.robotManifold=await(await import(pathToFileURL(process.env.MANIFOLD_MODULE))).default();globalThis.robotManifold.setup();
process.env.JSCAD_MODELING=new URL('./manifold_adapter.js',import.meta.url).pathname.replace(/^\/([A-Z]:)/,'$1');
const require=createRequire(import.meta.url),{CrossSection:CS}=globalThis.robotManifold;
const p=require('./robot_shell').build().parts.filter(p=>/^16_|^19_|^09_/.test(p.name));
for(const q of p){const results=[];for(const r of [[0,0,0],[90,0,0],[-90,0,0],[180,0,0],[0,90,0],[0,-90,0]]){
 let s=q.shape.rotate(r),bb=s.boundingBox();s=s.translate([0,0,-bb.min[2]]);let prev=s.slice(.1),bed=prev.area(),a=CS.square([0,0]);
 for(let z=.3;z<bb.max[2]-bb.min[2];z+=.2){const next=s.slice(z),g=prev.offset(.205),o=next.subtract(g);if(o.area()>.05){const n=a.add(o);a.delete();a=n;}prev.delete();g.delete();o.delete();prev=next;}
 results.push({r,area:+a.area().toFixed(1),bed:+bed.toFixed(1)});prev.delete();a.delete();
 }console.log(q.name,JSON.stringify(results.sort((a,b)=>a.area-b.area)));}
