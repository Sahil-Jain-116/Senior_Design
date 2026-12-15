import {createRequire} from 'node:module';import{pathToFileURL}from'node:url';
globalThis.robotManifold=await(await import(pathToFileURL(process.env.MANIFOLD_MODULE))).default();globalThis.robotManifold.setup();
process.env.JSCAD_MODELING=new URL('./manifold_adapter.js',import.meta.url).pathname.replace(/^\/([A-Z]:)/,'$1');
const require=createRequire(import.meta.url),p=require('./robot_shell').build().parts;
for(const [a,b]of [['20_lift_off_body','21_locating_roof'],['20_lift_off_body','26_locating_hood']]){const m=p.find(x=>x.name===a).shape.intersect(p.find(x=>x.name===b).shape);console.log(a,b,m.volume(),m.boundingBox());}
