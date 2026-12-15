// Export printable STL files and compact indexed geometry from the same CAD solids.
const fs=require('fs'),path=require('path');
const j=require(process.env.JSCAD_MODELING||'@jscad/modeling');
const {build}=require('./robot_shell');
const {translate,rotateX,rotateY,rotateZ}=j.transforms;
const {generalize}=j.modifiers;
const root=__dirname;
fs.mkdirSync(path.join(root,'stl'),{recursive:true});
const data=build(),report=[],scene=[];
function mesh(shape){
 const solid=generalize({snap:false,triangulate:true},shape);
 const polys=j.geometries.geom3.toPolygons(solid);
 const vertices=[],indices=[],map=new Map();
 for(const poly of polys){
  const ids=poly.vertices.map(v=>{
   const a=v.map(x=>+x.toFixed(5)),key=a.join(',');
   if(!map.has(key)){map.set(key,vertices.length/3);vertices.push(...a);}
   return map.get(key);
  });
  for(let i=1;i<ids.length-1;i++)if(new Set([ids[0],ids[i],ids[i+1]]).size===3)indices.push(ids[0],ids[i],ids[i+1]);
 }
 return {vertices,indices};
}
function stl(m){
 const buf=Buffer.alloc(84+m.indices.length/3*50);buf.write('ECE445 R01 prototype. Units mm. Fit verification required.');buf.writeUInt32LE(m.indices.length/3,80);
 for(let t=0;t<m.indices.length/3;t++){
  const v=[0,1,2].map(k=>m.vertices.slice(m.indices[t*3+k]*3,m.indices[t*3+k]*3+3));
  const u=v[1].map((n,i)=>n-v[0][i]),w=v[2].map((n,i)=>n-v[0][i]);
  let n=[u[1]*w[2]-u[2]*w[1],u[2]*w[0]-u[0]*w[2],u[0]*w[1]-u[1]*w[0]],len=Math.hypot(...n);n=n.map(a=>a/(len||1));
  [...n,...v.flat()].forEach((a,k)=>buf.writeFloatLE(a,84+t*50+k*4));
 }
 return buf;
}
for(const p of data.parts){
 console.log('Exporting',p.name);
 const m=mesh(p.shape);
 scene.push({name:p.name,group:p.group,vertices:m.vertices.map(v=>+v.toFixed(3)),indices:m.indices});
 if(['reference','clearance'].includes(p.group))continue;
 let s=p.shape;const r=p.rotation;
 s=rotateZ(r[2],rotateY(r[1],rotateX(r[0],s)));
 const bb=j.measurements.measureBoundingBox(s);
 s=translate([-bb[0][0],-bb[0][1],-bb[0][2]],s);
 const pm=mesh(s),dim=bb[1].map((v,i)=>+(v-bb[0][i]).toFixed(3));
 fs.writeFileSync(path.join(root,'stl',p.name+'.stl'),stl(pm));
 report.push({name:p.name,per_robot:p.qty,three_robots:3*p.qty,dimensions_mm:dim,volume_mm3:j.measurements.measureVolume(s),triangles:pm.indices.length/3,note:p.note});
}
fs.writeFileSync(path.join(root,'assembly_mesh.json'),JSON.stringify(scene));
fs.writeFileSync(path.join(root,'parameters.json'),JSON.stringify(data.parameters,null,2));
fs.writeFileSync(path.join(root,'parts_manifest.json'),JSON.stringify(report,null,2));
console.log(JSON.stringify({parts:report.length,scene_bytes:fs.statSync(path.join(root,'assembly_mesh.json')).size}));
