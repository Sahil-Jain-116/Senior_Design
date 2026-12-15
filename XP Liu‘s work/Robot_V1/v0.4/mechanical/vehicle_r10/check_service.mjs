import{createRequire}from'node:module';import{pathToFileURL}from'node:url';import fs from'node:fs';
globalThis.robotManifold=await(await import(pathToFileURL(process.env.MANIFOLD_MODULE))).default();globalThis.robotManifold.setup();
process.env.JSCAD_MODELING=new URL('./manifold_adapter.js',import.meta.url).pathname.replace(/^\/([A-Z]:)/,'$1');
const require=createRequire(import.meta.url),M=globalThis.robotManifold.Manifold,p=require('./robot_shell').build().parts.filter(p=>p.group!=='coupon'&&(p.tagId===undefined||p.tagId<6));
const moving=q=>['shell','roof','tag_white','tag_black'].includes(q.group)||/^STOCK_(corner|pod)_/.test(q.name);
const shell=M.union(p.filter(moving).map(q=>q.shape));
const flexureZones=M.union([-1,1].map(s=>M.cube([6,14,34],true).translate([s*121,-107,27])));
const fixed=M.union(p.filter(q=>!moving(q)&&q.group!=='clearance'&&q.group!=='latch').map(q=>q.name==='01_chassis'?q.shape.subtract(flexureZones):q.shape));
const hits=[];
for(let z=0;z<=210;z+=2){let v=shell.translate([0,0,z]).intersect(fixed).volume();if(v>.1)hits.push({type:'body_lift',z,overlap_mm3:v});}
const body=M.union(p.filter(q=>/^20_integrated_shell|^20_side_panel_|^22_front_panel|^23_rear_panel/.test(q.name)).map(q=>q.shape));
for(let id=0;id<6;id++){
 const tag=M.union(p.filter(q=>q.tagId===id).map(q=>q.shape));
 for(let z=0;z<=160;z+=2){const v=tag.translate([0,0,z]).intersect(body).volume();if(v>.1){hits.push({type:'tag_slide_windshield_strip_caps_and_pins_removed',id,z,overlap_mm3:v});break;}}
}
const report={sample_spacing_mm:2,body_lift_checked_mm:210,tag_slide_checked_mm:160,latches_assumed_released:true,integral_flexure_envelopes_excluded:true,latch_release_minimum_inward_travel_mm:1,continuous_sweep_proved:false,actual_cables_not_modeled:true,failures:hits};
fs.writeFileSync(new URL('./service_checks.json',import.meta.url),JSON.stringify(report,null,2));console.log(JSON.stringify(report));if(hits.length)process.exitCode=1;
