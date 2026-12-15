// Record source primitives and Boolean operations, not final STL triangles.
import{createRequire}from'node:module';import{pathToFileURL}from'node:url';import fs from'node:fs';
const real=await(await import(pathToFileURL(process.env.MANIFOLD_MODULE))).default();real.setup();
const nodes=[],raw=v=>v?.__raw??v,un=a=>Array.isArray(a)?a.map(un):raw(a);
function solid(s,n){const id=nodes.length;nodes.push({...n,bb:s.boundingBox(),volume:s.volume()});return new Proxy(s,{get(t,k){if(k==='__raw')return t;if(k==='nodeId')return id;const v=t[k];if(typeof v!=='function')return v;return(...a)=>{let out=v.apply(t,a.map(un));if(out instanceof real.CrossSection)return cs(out);if(out instanceof real.Manifold)return solid(out,{op:String(k),args:a.map(x=>x?.nodeId!==undefined?{node:x.nodeId}:x),child:id});if(Array.isArray(out)&&out[0] instanceof real.Manifold)return out.map((v,k)=>solid(v,{op:Math.abs(v.volume()-t.volume())<.001?'identity':'component',child:id,index:k}));return out;};}});}
function cs(s){return new Proxy(s,{get(t,k){if(k==='__raw')return t;const v=t[k];if(typeof v!=='function')return v;return(...a)=>{const out=v.apply(t,a.map(un));if(k==='extrude')return solid(out,{op:'extrude',args:a,paths:t.toPolygons()});if(out instanceof real.CrossSection)return cs(out);if(Array.isArray(out)&&out[0]instanceof real.CrossSection)return out.map(cs);return out;};}});}
const M=new Proxy(real.Manifold,{get(t,k){const v=t[k];if(typeof v!=='function')return v;return(...a)=>{const out=v.apply(t,a.map(un));if(!(out instanceof real.Manifold))return out;
let n={op:String(k),args:a.map(x=>Array.isArray(x)?x.map(y=>y?.nodeId!==undefined?{node:y.nodeId}:y):x?.nodeId!==undefined?{node:x.nodeId}:x)};
if(k==='hull'){let m=out.getMesh();n={op:'polyhedron',vertices:Array.from(m.vertProperties),indices:Array.from(m.triVerts)};}
return solid(out,n);};}});
const CS=new Proxy(real.CrossSection,{construct(t,a){return cs(new t(...a));},get(t,k){let v=t[k];if(typeof v!=='function')return v;return(...a)=>{let out=v.apply(t,a.map(un));return out instanceof real.CrossSection?cs(out):out;};}});
globalThis.robotManifold={...real,Manifold:M,CrossSection:CS};process.env.JSCAD_MODELING=new URL('./manifold_adapter.js',import.meta.url).pathname.replace(/^\/([A-Z]:)/,'$1');
let revisionStart=0;globalThis.r08RecipeStart=()=>{revisionStart=nodes.length;};
const req=createRequire(import.meta.url),data=req('./robot_shell').build();
const parts=data.parts.filter(p=>p.group!=='clearance'&&p.group!=='coupon'&&(p.tagId===undefined||p.tagId<6)).map(p=>({name:p.name,group:p.group,node:p.shape.nodeId,note:p.note,tagId:p.tagId}));
const keep=new Set();function visit(i){if(keep.has(i))return;keep.add(i);const n=nodes[i];if(n.child!==undefined)visit(n.child);const rec=x=>{if(Array.isArray(x))x.forEach(rec);else if(x&&typeof x==='object'&&x.node!==undefined)visit(x.node);};rec(n.args);}
parts.forEach(p=>visit(p.node));fs.writeFileSync(new URL('./cad_recipe.json',import.meta.url),JSON.stringify({revisionStart,parameters:data.parameters,parts,nodes:nodes.map((n,i)=>keep.has(i)?n:null)}));console.log({parts:parts.length,nodes:keep.size,total:nodes.length,revisionStart,ops:[...new Set([...keep].map(i=>nodes[i].op))]});
