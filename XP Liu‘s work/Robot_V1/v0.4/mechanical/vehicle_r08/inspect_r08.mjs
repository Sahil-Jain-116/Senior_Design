import {createRequire} from 'node:module';import{pathToFileURL}from'node:url';
globalThis.robotManifold=await(await import(pathToFileURL(process.env.MANIFOLD_MODULE))).default();globalThis.robotManifold.setup();
process.env.JSCAD_MODELING=new URL('./manifold_adapter.js',import.meta.url).pathname.replace(/^\/([A-Z]:)/,'$1');
const req=createRequire(import.meta.url),p=req('./robot_shell').build().parts,e=req('./interference_checks.json');
for(const z of e){const a=p.find(p=>p.name===z.a),b=p.find(p=>p.name===z.b);console.log(z.a,z.b,a.shape.intersect(b.shape).boundingBox());}
