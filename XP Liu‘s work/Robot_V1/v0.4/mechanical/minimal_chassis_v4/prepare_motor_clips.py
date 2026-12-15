"""Apply the user's all-printed motor-retention revision to the clean recipe."""
from pathlib import Path
P=Path(__file__).parent
f=P/'fusion_build_complete.py';s=f.read_text()
helper='''def profile_xz(co,name,points,y,length):
    pi=co.constructionPlanes.createInput();pi.setByOffset(co.xZConstructionPlane,val(-(y+145)));pl=co.constructionPlanes.add(pi);pl.isLightBulbOn=False
    sk=co.sketches.add(pl);sk.name=name+' profile'
    pts=[sk.modelToSketchSpace(p(x+127,y+145,z)) for x,z in points]
    for i in range(len(pts)):sk.sketchCurves.sketchLines.addByTwoPoints(pts[i],pts[(i+1)%len(pts)]).isFixed=True
    ii=co.features.extrudeFeatures.createInput(sk.profiles.item(0),f.FeatureOperations.JoinFeatureOperation);ii.setSymmetricExtent(val(length),True);ex=co.features.extrudeFeatures.add(ii);ex.name=name;sk.isVisible=False

'''
s=s.replace('def run():',helper+'def run():')
s=s.replace("            for yy in [-82,-54]:\n                for xx in [s*86-11,s*86+8]:rect(base,'Motor tie access through floor',xx,yy,3,4,0,'floor_t','cut')",'')
s=s.replace("            for yy in [-82,-54]:\n                for xx in [s*86-11,s*86+8]:rect(co,'Accessible motor tie slot',xx,yy,3,4,3,seat+'+3 mm','cut')",'''            # Two pockets receive the printed cover's spring legs. A short roof
            # above each hook window provides the positive vertical lock.
            for xx in [s*86-13,s*86+10.8]:rect(co,'Printed cap leg pocket',xx,-65.3,2.2,8.6,3,14,'cut')
            for xx in [s*86-10.9,s*86+9.5]:rect(co,'Printed cap latch window',xx,-65.3,1.4,8.6,8.5,2.7,'cut')
            cover=comp('07_MOTOR_'+('left'if s>0 else 'right')+'_snap_cover')
            top=ev(seat)+22.8;cx=s*86
            rect(cover,'Flat printable gearbox roof',cx-12.5,-91,25,36,top,3)
            for xx in [cx-12.5,cx+11]:rect(cover,'Long printed latch arm',xx,-65,1.5,8,8.8,top-8.8)
            profile_xz(cover,'Inboard positive hook',[(cx-11,8.8),(cx-10,9.8),(cx-10,11),(cx-11,11)],-61,8)
            profile_xz(cover,'Outboard positive hook',[(cx+11,8.8),(cx+10,9.8),(cx+10,11),(cx+11,11)],-61,8)
            rect(cover,'Front gearbox axial stop',cx-10,-91,20,1.5,20,top-20)
''')
s=s.replace("121 if side>0 else -133.4,yy-9,12.4,18","121 if side>0 else -135.4,yy-9,14.4,18")
s=s.replace("127.8 if side>0 else -133.7,yy-9.3,5.9,18.6","127.8 if side>0 else -135.7,yy-9.3,7.9,18.6")
s=s.replace("xx-1.5,yy,3,4,3,3)","xx-1.5,yy,3,4,3,1.4)")
s=s.replace("xx-1.3,yy-7,2.6,4,0,3,'cut'","side*134-.7,yy-7,1.4,4,0,3,'cut'")
s=s.replace("xx-1.3,yy-7,2.6,4,.25,6,'cut'","side*134-.7,yy-7,1.4,4,.25,6,'cut'")
f.write_text(s)
for name in ['audit_exports.py','fusion_reopen_verify.py']:
    f=P/name;s=f.read_text().replace('==9','==11').replace("'parts':9","'parts':11").replace('9 printed','11 printed');f.write_text(s)
print('Two motor snap covers; no motor ties. Base ears270.8 wide; frame ties outside Tag faces.')
