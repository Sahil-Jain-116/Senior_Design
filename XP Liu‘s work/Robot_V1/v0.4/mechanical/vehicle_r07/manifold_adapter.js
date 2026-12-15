// Small JSCAD-compatible surface backed by Manifold's robust WASM solids.
const {Manifold:M,CrossSection:CS}=globalThis.robotManifold;
const polys=s=>{
 const mesh=s.getMesh(),out=[];
 for(let i=0;i<mesh.triVerts.length;i+=3)out.push({vertices:[0,1,2].map(k=>{
  const off=mesh.triVerts[i+k]*mesh.numProp;return Array.from(mesh.vertProperties.slice(off,off+3));
 })});return out;
};
module.exports={
 primitives:{
  cuboid:o=>M.cube(o.size,true).translate(o.center||[0,0,0]),
  cylinder:o=>M.cylinder(o.height,o.radius,o.radius,o.segments||40,true).translate(o.center||[0,0,0]),
  sphere:o=>M.sphere(o.radius,o.segments||32).translate(o.center||[0,0,0]),
  polygon:o=>new CS([o.points]),
  roundedRectangle:o=>{
   const r=o.roundRadius,w=o.size[0],h=o.size[1];
   return CS.hull([[-1,-1],[-1,1],[1,-1],[1,1]].map(([x,y])=>CS.circle(r,o.segments||24).translate([x*(w/2-r),y*(h/2-r)])));
  }
 },
 extrusions:{extrudeLinear:(o,s)=>s.extrude(o.height)},
 transforms:{translate:(v,s)=>s.translate(v),rotateX:(a,s)=>s.rotate([a*180/Math.PI,0,0]),rotateY:(a,s)=>s.rotate([0,a*180/Math.PI,0]),rotateZ:(a,s)=>s.rotate([0,0,a*180/Math.PI])},
 booleans:{union:(...s)=>M.union(s.flat()),subtract:(...s)=>M.difference(s.flat()),intersect:(...s)=>M.intersection(s.flat())},
 measurements:{measureBoundingBox:s=>{const b=s.boundingBox();return[b.min,b.max];},measureVolume:s=>s.volume()},
 modifiers:{generalize:(o,s)=>s},geometries:{geom3:{toPolygons:polys}}
};
