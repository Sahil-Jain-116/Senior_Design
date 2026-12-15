// Explicit mechanical clearance reserves; not RF, harness, or populated-board validation.
const fs=require('fs'),parts=require('./robot_shell').build().parts.filter(p=>p.tagId===undefined||p.tagId<6);
const reserves=parts.filter(p=>p.group==='clearance');
const obstacles=parts.filter(p=>!['clearance','coupon'].includes(p.group));
const failures=[];
for(const a of reserves)for(const b of obstacles){
 const aa=a.shape.boundingBox(),bb=b.shape.boundingBox();
 if([0,1,2].some(d=>Math.min(aa.max[d],bb.max[d])-Math.max(aa.min[d],bb.min[d])<.02))continue;
 const overlap=a.shape.intersect(b.shape).volume();
 if(overlap>.1)failures.push({reserve:a.name,obstacle:b.name,overlap_mm3:overlap});
}
fs.writeFileSync(__dirname+'/clearance_checks.json',JSON.stringify(failures,null,2));
console.log('Clearance overlaps',JSON.stringify(failures));
