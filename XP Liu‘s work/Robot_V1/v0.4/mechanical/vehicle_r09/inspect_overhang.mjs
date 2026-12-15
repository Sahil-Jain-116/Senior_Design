import{createRequire}from'node:module';import{pathToFileURL}from'node:url';
globalThis.robotManifold=await(await import(pathToFileURL(process.env.MANIFOLD_MODULE))).default();globalThis.robotManifold.setup();process.env.JSCAD_MODELING=new URL('./manifold_adapter.js',import.meta.url).pathname.replace(/^\/([A-Z]:)/,'$1');
const req=createRequire(import.meta.url),p=req('./robot_shell').build().parts,s0=p.find(x=>x.name==='20_integrated_shell').printShape,bb=s0.boundingBox(),s=s0.translate([0,0,-bb.min[2]]);let prev=s.slice(.1),out=[];
for(let z=.3;z<174;z+=.2){const next=s.slice(z),over=next.subtract(prev.offset(.205));if(over.area()>100)out.push({z:+z.toFixed(1),area:over.area(),boxes:over.toPolygons().map(v=>[Math.min(...v.map(p=>p[0])),Math.min(...v.map(p=>p[1])),Math.max(...v.map(p=>p[0])),Math.max(...v.map(p=>p[1]))])});prev=next;}
console.log(JSON.stringify(out.sort((a,b)=>b.area-a.area).slice(0,10)));
