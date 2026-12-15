// Export printable STL files and compact indexed geometry from the same CAD solids.
const fs=require('fs'),path=require('path');
const j=require(process.env.JSCAD_MODELING||'@jscad/modeling');
const {build}=require('./robot_shell');
const {translate,rotateX,rotateY,rotateZ}=j.transforms;
const {generalize}=j.modifiers;
const root=__dirname;
fs.mkdirSync(path.join(root,'stl'),{recursive:true});
const data=build(),report=[],scene=[];
fs.writeFileSync(path.join(root,'tag_layout.json'),JSON.stringify({family:'tag36h11',CAD_frame:'X across axle toward vehicle left, +Y rear, +Z up; origin at base underside center',robot_frame:'x forward, y left, z up; origin at axle midpoint projected to ground; face left/right use vehicle perspective',R_robot_from_CAD:[[0,-1,0],[1,0,0],[0,0,1]],t_robot_from_CAD_m:[-.052,0,.0475],tag_frame:'x right, y down, z into tag viewed from outside',equation:'p_CAD = R_CAD_from_tag * p_tag + center_CAD_m; p_robot = R_robot_from_CAD * p_CAD + t_robot_from_CAD_m',tags:data.tagLayout},null,2));
const active=new Set(data.parts.map(p=>p.name+'.stl'));
for(const filename of fs.readdirSync(path.join(root,'stl')))if(filename.endsWith('.stl')&&!active.has(filename))fs.unlinkSync(path.join(root,'stl',filename));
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
 const buf=Buffer.alloc(84+m.indices.length/3*50);buf.write('ECE445 R07 prototype. Units mm. Fit verification required.');buf.writeUInt32LE(m.indices.length/3,80);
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
 if(p.group!=='coupon'&&(p.tagId===undefined||p.tagId<6))scene.push({name:p.name,group:p.group,vertices:m.vertices.map(v=>+v.toFixed(3)),indices:m.indices});
 if(['reference','clearance','filament_pin'].includes(p.group))continue;
 let s=p.printShape||p.shape;const r=p.rotation;
 if(!p.printShape)s=rotateZ(r[2],rotateY(r[1],rotateX(r[0],s)));
 const bb=j.measurements.measureBoundingBox(s);
 s=translate([-bb[0][0],-bb[0][1],-bb[0][2]],s);
 const pm=mesh(s),dim=bb[1].map((v,i)=>+(v-bb[0][i]).toFixed(3));
 fs.writeFileSync(path.join(root,'stl',p.name+'.stl'),stl(pm));
 report.push({name:p.name,per_robot:p.group==='coupon'?0:p.tagId===undefined?p.qty:null,three_robots:p.group==='coupon'?0:p.tagId===undefined?3*p.qty:1,tag_id:p.tagId,print_origin_mm:bb[0],dimensions_mm:dim,volume_mm3:j.measurements.measureVolume(s),triangles:pm.indices.length/3,note:p.note});
}
fs.writeFileSync(path.join(root,'assembly_mesh.json'),JSON.stringify(scene));
fs.writeFileSync(path.join(root,'parameters.json'),JSON.stringify(data.parameters,null,2));
fs.writeFileSync(path.join(root,'parts_manifest.json'),JSON.stringify(report,null,2));
console.log(JSON.stringify({parts:report.length,scene_bytes:fs.statSync(path.join(root,'assembly_mesh.json')).size}));

