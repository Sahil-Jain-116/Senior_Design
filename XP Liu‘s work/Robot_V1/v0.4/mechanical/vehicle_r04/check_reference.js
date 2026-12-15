// Envelope interference report; contact is not a physical fit or optical validation.
const fs=require('fs'),j=require('./manifold_adapter');
const p=require('./robot_shell').build().parts.filter(p=>p.tagId===undefined||p.tagId<6);
const refs=p.filter(p=>p.group==='reference'),printed=p.filter(p=>!['reference','clearance','coupon'].includes(p.group));
const report=[];
for(const a of refs)for(const b of printed){
 const aa=a.shape.boundingBox(),bb=b.shape.boundingBox();
 if([0,1,2].some(d=>Math.min(aa.max[d],bb.max[d])-Math.max(aa.min[d],bb.min[d])<.02))continue;
 const volume=a.shape.intersect(b.shape).volume();if(volume>.1)report.push({reference:a.name,printed:b.name,overlap_mm3:volume});
}
fs.writeFileSync(__dirname+'/reference_checks.json',JSON.stringify(report,null,2));console.log('Reference overlaps',JSON.stringify(report));
