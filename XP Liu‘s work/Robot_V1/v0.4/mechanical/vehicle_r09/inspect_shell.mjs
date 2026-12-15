import{createRequire}from'node:module';import{pathToFileURL}from'node:url';
globalThis.robotManifold=await(await import(pathToFileURL(process.env.MANIFOLD_MODULE))).default();globalThis.robotManifold.setup();process.env.JSCAD_MODELING=new URL('./manifold_adapter.js',import.meta.url).pathname.replace(/^\/([A-Z]:)/,'$1');
const req=createRequire(import.meta.url),p=req('./robot_shell').build().parts;
for(const name of ['20_integrated_shell','26_large_windshield'])for(const s of p.find(x=>x.name===name).shape.decompose())console.log(name,s.volume(),s.boundingBox());
