const fs=require('fs');
const j=require(process.env.JSCAD_MODELING||'@jscad/modeling');
const parts=require('./robot_shell').build().parts.filter(p=>!['reference','clearance','coupon'].includes(p.group)&&(p.tagId===undefined||p.tagId<4));
const errors=[];
for(let i=0;i<parts.length;i++)for(let k=i+1;k<parts.length;k++){
 const a=parts[i],b=parts[k],aa=j.measurements.measureBoundingBox(a.shape),bb=j.measurements.measureBoundingBox(b.shape);
 if([0,1,2].some(d=>Math.min(aa[1][d],bb[1][d])-Math.max(aa[0][d],bb[0][d])<.02))continue;
 const common=j.booleans.intersect(a.shape,b.shape),v=j.measurements.measureVolume(common);
 if(v>.1)errors.push({a:a.name,b:b.name,overlap_mm3:v});
}
fs.writeFileSync(__dirname+'/interference_checks.json',JSON.stringify(errors,null,2));
console.log(JSON.stringify(errors,null,2));
