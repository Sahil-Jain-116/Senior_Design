"""Build native Fusion solids from source CAD primitives; never import an STL.

R07 retained geometry becomes editable base features. R09 construction is kept
as sketches, extrusions, moves and combines where possible. All units here are mm
at the boundary; the Fusion API uses cm internally.
"""
import adsk.core as c, adsk.fusion as f, adsk, math, json, traceback, time
from pathlib import Path
OUT=Path(__file__).parent
DATA=json.loads((OUT/'cad_recipe.json').read_text())
N=DATA['nodes']; START=DATA['revisionStart']; CACHE={}; APP=None; DESIGN=None
TM=f.TemporaryBRepManager.get()
def point(p): return c.Point3D.create(*[v/10 for v in p])
def vec(p): return c.Vector3D.create(*p)
def log(msg):
    with (OUT/'fusion_build.log').open('a',encoding='utf-8') as q:q.write(str(msg)+'\n')
def collection(xs):
    q=c.ObjectCollection.create()
    for x in xs:q.add(x)
    return q
def polybody(vertices, faces):
    """Create planar boundary faces with shared edges, not mesh bodies."""
    bd=f.BRepBodyDefinition.create();shell=bd.lumpDefinitions.add().shellDefinitions.add()
    pts=[point(p) for p in vertices];vs=[bd.createVertexDefinition(p) for p in pts];edges={}
    for loops in faces:
        loop=loops[0];a,b,d=[pts[i] for i in loop[:3]]
        normal=a.vectorTo(b).crossProduct(a.vectorTo(d))
        if normal.length<1e-12: raise ValueError('Collinear face')
        normal.normalize();face=shell.faceDefinitions.add(c.Plane.create(a,normal),False)
        for ids in loops:
            co=face.loopDefinitions.add().bRepCoEdgeDefinitions
            for i,j in zip(ids,ids[1:]+ids[:1]):
                key=tuple(sorted((i,j)))
                if key not in edges:edges[key]=(i,j,bd.createEdgeDefinitionByCurve(vs[i],vs[j],c.Line3D.create(pts[i],pts[j])))
                ei,ej,e=edges[key];co.add(e,ei!=i)
    body=bd.createBody()
    if body is None:raise RuntimeError('BRep definition: '+str(bd.outcomeInfo))
    return body
def area(p):return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(p,p[1:]+p[:1]))/2
def inside(p,poly):
    x,y=p;v=False
    for a,b in zip(poly,poly[1:]+poly[:1]):
        if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:v=not v
    return v
def prism(paths,h):
    outers=[p for p in paths if area(p)>0];holes=[p for p in paths if area(p)<0]
    bodies=[]
    for outer in outers:
        loops=[outer]+[p for p in holes if inside(p[0],outer)];verts=[];bottom=[];top=[];faces=[]
        for path in loops:
            # Remove duplicated and straight-through vertices before making planes.
            path=[p for i,p in enumerate(path) if abs((p[0]-path[i-1][0])*(path[(i+1)%len(path)][1]-p[1])-(p[1]-path[i-1][1])*(path[(i+1)%len(path)][0]-p[0]))>1e-9]
            lo=[];hi=[]
            for p in path:lo.append(len(verts));verts.append([*p,0])
            for p in path:hi.append(len(verts));verts.append([*p,h])
            bottom.append(list(reversed(lo)));top.append(hi)
            for k in range(len(path)):j=(k+1)%len(path);faces.append([[lo[k],lo[j],hi[j],hi[k]]])
        # Ensure first three face vertices are not collinear (already simplified).
        faces.extend([bottom,top]);bodies.append(polybody(verts,faces))
    if not bodies:return None
    result=bodies[0]
    for b in bodies[1:]:
        if not TM.booleanOperation(result,b,f.BooleanTypes.UnionBooleanType):raise RuntimeError('Prism compound union')
    return result
def matrix(op,a):
    m=c.Matrix3D.create()
    if op=='translate':m.translation=vec([v/10 for v in a])
    elif op=='rotate':
        for d,axis in zip(a,[[1,0,0],[0,1,0],[0,0,1]]):
            r=c.Matrix3D.create();r.setToRotation(math.radians(d),vec(axis),point([0,0,0]));m.transformBy(r)
    elif op=='mirror':
        norm=math.sqrt(sum(x*x for x in a));a=[x/norm for x in a]
        m.setWithArray([((1 if i==j else 0)-2*a[i]*a[j]) if i<3 and j<3 else (1 if i==j else 0) for i in range(4) for j in range(4)])
    else:raise ValueError(op)
    return m
def ids(n):
    out=[]
    def walk(x):
        if isinstance(x,list):
            for y in x:walk(y)
        elif isinstance(x,dict) and 'node'in x:out.append(x['node'])
    walk(n.get('args',[]));return out
def temp(i):
    if i in CACHE:return TM.copy(CACHE[i]) if CACHE[i] else None
    n=N[i];op=n['op'];a=n.get('args',[]);b=None
    if abs(n['volume'])<1e-6:CACHE[i]=None;return None
    try:
        if op=='cube':
            sz=a[0];ctr=[0,0,0] if len(a)>1 and a[1] else [v/2 for v in sz]
            b=TM.createBox(c.OrientedBoundingBox3D.create(point(ctr),vec([1,0,0]),vec([0,1,0]),*[v/10 for v in sz]))
        elif op=='cylinder':
            h,r1,r2,segs,center=a;z=-h/2 if center else 0
            if segs<=8:
                pts=[[r1*math.cos(k*math.tau/segs),r1*math.sin(k*math.tau/segs)]for k in range(segs)];b=prism([pts],h);TM.transform(b,matrix('translate',[0,0,z]))
            else:b=TM.createCylinderOrCone(point([0,0,z]),r1/10,point([0,0,z+h]),r2/10)
        elif op=='sphere':b=TM.createSphere(point([0,0,0]),a[0]/10)
        elif op=='extrude':b=prism(n['paths'],a[0])
        elif op=='polyhedron':
            v=n['vertices'];verts=[v[k:k+3] for k in range(0,len(v),3)];t=n['indices'];b=polybody(verts,[[t[k:k+3]]for k in range(0,len(t),3)])
        elif op in ['translate','rotate','mirror']:
            b=temp(n['child']);TM.transform(b,matrix(op,a[0]))
        elif op=='identity':b=temp(n['child'])
        elif op in ['union','difference','intersect','intersection','subtract','add']:
            children=([n['child']] if 'child'in n else [])+ids(n)
            arr=[temp(j) for j in children];b=arr[0]
            bt=f.BooleanTypes.UnionBooleanType if op in ['union','add'] else f.BooleanTypes.DifferenceBooleanType if op in ['difference','subtract'] else f.BooleanTypes.IntersectionBooleanType
            for q in arr[1:]:
                if q is None:continue
                if b is None:
                    if bt==f.BooleanTypes.UnionBooleanType:b=q;continue
                    break
                if not TM.booleanOperation(b,q,bt):raise RuntimeError('Boolean operation failed')
        else:raise ValueError('Unsupported primitive '+op)
        if b is None:raise RuntimeError('Null native body')
        CACHE[i]=TM.copy(b);return b
    except Exception as e:raise RuntimeError(f'Node {i} {op}: {e}') from e
def add_base(comp,b,name):
    bf=comp.features.baseFeatures.add();bf.name=name;bf.startEdit()
    body=comp.bRepBodies.add(b,bf);bf.finishEdit();return bf.bodies.item(0)
def sketch_extrude(comp,n):
    op=n['op'];a=n['args'];z=0;paths=[];radius=None
    if op=='cube':
        x,y,h=a[0];center=len(a)>1 and a[1];xx=-x/2 if center else 0;yy=-y/2 if center else 0;z=-h/2 if center else 0;paths=[[[xx,yy],[xx+x,yy],[xx+x,yy+y],[xx,yy+y]]]
    elif op=='cylinder':
        h,r,r2,segs,center=a;z=-h/2 if center else 0
        if abs(r-r2)>1e-8:return None
        if segs<=8:paths=[[[r*math.cos(k*math.tau/segs),r*math.sin(k*math.tau/segs)]for k in range(segs)]]
        else:radius=r
    elif op=='extrude':h=a[0];paths=n['paths']
    else:return None
    plane=comp.xYConstructionPlane
    if abs(z)>1e-9:
        pi=comp.constructionPlanes.createInput();pi.setByOffset(plane,c.ValueInput.createByReal(z/10));plane=comp.constructionPlanes.add(pi);plane.isLightBulbOn=False
    sk=comp.sketches.add(plane);sk.name='Profile - '+op
    sk.isComputeDeferred=True
    if radius is not None:sk.sketchCurves.sketchCircles.addByCenterRadius(point([0,0,0]),radius/10)
    for path in paths:
        for p,q in zip(path,path[1:]+path[:1]):sk.sketchCurves.sketchLines.addByTwoPoints(point([*p,0]),point([*q,0]))
    sk.isComputeDeferred=False
    if sk.profiles.count!=1:return None
    ei=comp.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.NewBodyFeatureOperation);ei.setDistanceExtent(False,c.ValueInput.createByString(f'{h} mm'))
    ex=comp.features.extrudeFeatures.add(ei);ex.name='Extrude - '+op;sk.isVisible=False;return ex.bodies.item(0)
def feature(comp,i):
    n=N[i];op=n['op'];a=n.get('args',[])
    if i<START:return add_base(comp,temp(i),'Retained source solid')
    if op in ['cube','cylinder','extrude']:
        b=sketch_extrude(comp,n)
        if b:return b
    if op in ['translate','rotate']:
        b=feature(comp,n['child']);m=matrix(op,a[0])
        if op=='rotate' and all(abs(v)<1e-9 for v in a[0]):return b
        mi=comp.features.moveFeatures.createInput2(collection([b]));mi.defineAsFreeMove(m);mv=comp.features.moveFeatures.add(mi);mv.name='Place - '+op;return b
    if op in ['union','difference','intersect','intersection']:
        js=([n['child']]if'child'in n else[])+ids(n);b=feature(comp,js[0]);tools=[]
        for j in js[1:]:
            if N[j]['volume']<1e-6:continue
            # Tools are source solids; preserving separate tool features allows direct edits.
            tools.append(add_base(comp,temp(j),'Joint / clearance tool'))
        if tools:
            ci=comp.features.combineFeatures.createInput(b,collection(tools));ci.operation=f.FeatureOperations.JoinFeatureOperation if op=='union' else f.FeatureOperations.CutFeatureOperation if op=='difference' else f.FeatureOperations.IntersectFeatureOperation;ci.isKeepToolBodies=False
            co=comp.features.combineFeatures.add(ci);co.name={'union':'Join structural material','difference':'Cut slot / passage','intersect':'Trim panel'}[op];b=co.bodies.item(0)
        return b
    return add_base(comp,temp(i),'Source construction solid')
def colors():
    source=None
    for lib in APP.materialLibraries:
        for ap in lib.appearances:
            if 'Plastic - Matte (White)'==ap.name:source=ap;break
        if source:break
    if source is None:
        for lib in APP.materialLibraries:
            for ap in lib.appearances:
                if 'abs' in ap.name.lower() or ('plastic' in ap.name.lower() and 'transparent' not in ap.name.lower() and 'clear' not in ap.name.lower()):source=ap;break
            if source:break
    if source is None:
        log('No suitable color appearance found');return {}
    log('Color source: '+source.name)
    result={}
    for name,rgb in {'structure':(96,108,118),'shell':(180,187,191),'phone':(219,144,52),'uwb':(84,159,173),'power':(201,178,103),'black':(12,12,12),'white':(240,240,235),'reference':(71,88,105)}.items():
        ap=DESIGN.appearances.addByCopy(source,'R09 '+name)
        for prop in ap.appearanceProperties:
            cp=c.ColorProperty.cast(prop)
            if cp:cp.value=c.Color.create(*rgb,255)
        result[name]=ap
    return result
def run(context):
    global APP,DESIGN
    (OUT/'fusion_build.log').write_text('R09 native build started\n')
    try:
        APP=c.Application.get();doc=APP.documents.add(c.DocumentTypes.FusionDesignDocumentType);doc.name='ECE445 R09 - Keyed chassis and split body';DESIGN=f.Design.cast(APP.activeProduct);DESIGN.designType=f.DesignTypes.ParametricDesignType;root=DESIGN.rootComponent
        DESIGN.unitsManager.distanceDisplayUnits=f.DistanceUnits.MillimeterDistanceUnits
        for name,value,comment in [('phone_bottom',32,'Phone reference bottom above chassis underside'),('phone_y',-103,'Phone body centre Y; negative is front'),('phone_cheek_thickness',8,'Source design thickness; regenerate coupled geometry after changing'),('uwb_plate_thickness',8,'Source design thickness'),('stock_pin_diameter',1.75,'Use filament stock, not a printed pin'),('pin_bore',2.1,'Trial-fit nominal bore'),('slot_clearance',0.3,'Nominal per-side clearance; validate PLA coupon'),('battery_stack_height',71,'Measured assembled battery and plate')]:DESIGN.userParameters.add(name,c.ValueInput.createByString(f'{value} mm'),'mm',comment)
        palette=colors();report=[]
        parts=DATA['parts'];mode=(OUT/'fusion_mode.txt').read_text().strip() if (OUT/'fusion_mode.txt').exists() else 'full'
        if mode=='probe':parts=[p for p in parts if p['name']in['05_phone_wide_cheek_30','17_uwb_straight_post_1','tag_00_white']]
        for k,p in enumerate(parts):
            log(f'{k+1}/{len(parts)} {p["name"]} node={p["node"]}')
            occ=root.occurrences.addNewComponent(c.Matrix3D.create());comp=occ.component;comp.name=p['name'];comp.description=p.get('note')or 'Reference envelope; not for printing'
            # Revised components keep feature history; retained geometry is a source BRep.
            editable=p['node']>=START and p['group'] not in ['reference','filament_pin'] and p['name']!='01_chassis'
            body=feature(comp,p['node']) if editable else add_base(comp,temp(p['node']),'Source CAD solid (not mesh)')
            if comp.bRepBodies.count>1:
                bodies=list(comp.bRepBodies)
                ci=comp.features.combineFeatures.createInput(bodies[0],collection(bodies[1:]))
                ci.operation=f.FeatureOperations.JoinFeatureOperation
                co=comp.features.combineFeatures.add(ci);co.name='Join retained rail lips to keyed panel'
                body=co.bodies.item(0)
            body.name=p['name'];comp.attributes.add('ECE445','source_node',str(p['node']));comp.attributes.add('ECE445','group',p['group'])
            color='white'if p['group']=='tag_white'else 'black'if p['group']=='tag_black'else p['group']if p['group']in palette else 'structure'
            if color in palette:occ.appearance=palette[color]
            if p['group']=='reference':occ.isLightBulbOn=False
            for sk in comp.sketches:sk.isVisible=False
            for pl in comp.constructionPlanes:pl.isLightBulbOn=False
            report.append({'name':p['name'],'solid':body.isSolid,'bodies':comp.bRepBodies.count,'volume_mm3':body.volume*1000,'reference_volume_mm3':N[p['node']]['volume'],'features':comp.features.count,'full_feature_history':editable})
            APP.activeViewport.refresh();adsk.doEvents()
        log('Exporting native archive and STEP')
        DESIGN.computeAll();em=DESIGN.exportManager
        archive=OUT/('ECE445_R09_Fusion_Probe.f3d' if mode=='probe' else 'ECE445_R09_Fusion.f3d')
        em.execute(em.createFusionArchiveExportOptions(str(archive)))
        if mode!='probe':em.execute(em.createSTEPExportOptions(str(OUT/'ECE445_R09.step')))
        cam=APP.activeViewport.camera;cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation;cam.isFitView=True;APP.activeViewport.camera=cam;APP.activeViewport.fit();APP.activeViewport.refresh()
        APP.activeViewport.saveAsImageFile(str(OUT/'fusion_assembly.png'),1600,1000)
        errors=[]
        for i in range(DESIGN.timeline.count):
            ent=DESIGN.timeline.item(i).entity
            if ent and hasattr(ent,'healthState') and ent.healthState!=f.FeatureHealthStates.HealthyFeatureHealthState:errors.append({'name':ent.name,'message':ent.errorOrWarningMessage})
        (OUT/'fusion_build_report.json').write_text(json.dumps({'mode':mode,'archive':str(archive),'parts':report,'timeline_items':DESIGN.timeline.count,'feature_errors':errors},indent=2))
        log('SUCCESS '+str(archive))
    except:
        log(traceback.format_exc())
        (OUT/'fusion_failure.txt').write_text(traceback.format_exc())
