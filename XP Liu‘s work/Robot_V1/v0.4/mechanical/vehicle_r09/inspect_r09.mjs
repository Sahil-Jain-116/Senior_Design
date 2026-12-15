import{createRequire}from'node:module';import{pathToFileURL}from'node:url';
globalThis.robotManifold=await(await import(pathToFileURL(process.env.MANIFOLD_MODULE))).default();globalThis.robotManifold.setup();process.env.JSCAD_MODELING=new URL('./manifold_adapter.js',import.meta.url).pathname.replace(/^\/([A-Z]:)/,'$1');
const req=createRequire(import.meta.url),p=req('./robot_shell').build().parts;
for(const[a,b]of[['22_front_panel','01_chassis'],['REF_tof_28','22_front_panel'],['REF_wheel_-1','01_chassis']]){let s=p.find(q=>q.name===a).shape.intersect(p.find(q=>q.name===b).shape);console.log(a,b,s.boundingBox(),s.volume());}
for(const s of p.find(q=>q.name==='01_chassis').shape.decompose())console.log('component',s.volume(),s.boundingBox());
