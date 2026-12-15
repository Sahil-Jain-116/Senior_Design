import adsk.core, adsk.fusion, json, traceback
from pathlib import Path
OUT=Path(__file__).parent
def run(context):
    try:
        app=adsk.core.Application.get()
        design=adsk.fusion.Design.cast(app.activeProduct)
        report={'version':app.version,'design_type':str(design.designType),'components':design.allComponents.count,'root':design.rootComponent.name}
        (OUT/'fusion_probe_result.json').write_text(json.dumps(report,indent=2))
    except:
        (OUT/'fusion_probe_result.json').write_text(traceback.format_exc())
