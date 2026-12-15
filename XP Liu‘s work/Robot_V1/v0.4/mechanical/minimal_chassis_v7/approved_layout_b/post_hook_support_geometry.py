"""Small joined underside transitions, wholly rooted in the existing PCB posts."""
def add_post_hook_underfill(co, side, which):
    if which=='front':
        sections=[(56,59.2,162,166,44),(55.2,58.4,162,168,48)]
    else:
        sections=[(57.2,60.4,271.2,276,44),(55.2,58.4,270,276,48)]
    profiles=[]
    for x0,x1,y0,y1,z in sections:
        if side>0:x0,x1=254-x1,254-x0
        sk=co.sketches.add(plane(co,z));sk.name='PCB joined hook underside section'
        for ln in sk.sketchCurves.sketchLines.addTwoPointRectangle(p(x0,y0),p(x1,y1)):ln.isFixed=True
        profiles.append(sk.profiles.item(0));sk.isVisible=False
    inp=co.features.loftFeatures.createInput(f.FeatureOperations.JoinFeatureOperation)
    for q in profiles:inp.loftSections.add(q)
    inp.isSolid=True
    ex=co.features.loftFeatures.add(inp);ex.name='PCB joined hook underside '+which+' '+str(side)
    x0,x1=(55.2,58.4) if side<0 else (195.6,198.8)
    y0=162 if which=='front' else 270
    rect(co,'PCB continuous hook bearing collar',x0-127,y0-145,x1-x0,6,48,2)

def add_pcb_end_datum_support(co,side,which):
    x0=59 if side<0 else 191
    sections=[(160.3,163,44),(157.3,160.6,48.5)] if which=='front' else [(276,278.7,44),(278,281.3,48.5)]
    profiles=[]
    for y0,y1,z in sections:
        sk=co.sketches.add(plane(co,z));sk.name='PCB end-stop underside slope section'
        for ln in sk.sketchCurves.sketchLines.addTwoPointRectangle(p(x0,y0),p(x0+4,y1)):ln.isFixed=True
        profiles.append(sk.profiles.item(0));sk.isVisible=False
    inp=co.features.loftFeatures.createInput(f.FeatureOperations.JoinFeatureOperation)
    for q in profiles:inp.loftSections.add(q)
    inp.isSolid=True
    co.features.loftFeatures.add(inp).name='PCB end-stop joined underside '+which+' '+str(side)

