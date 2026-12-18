"""Apply the R7.6.2 frame fix to both verified R7.6.1 trees."""
import sys
from pathlib import Path
from copy import deepcopy
from pipeline import AA,MANIFEST,PLATFORM,STYLE,copy_assets,update_catalog,verify
from build_r7_1 import rebuild
from build_27_2_1 import catalog
from package_r7_1 import write_package
from unity_bundle import check,objects
from verify_r7_1 import named

def frame_reset(items):
    obj=named(items,'AlwaysAppliedStyleSheet')
    sheet=obj.read_typetree()
    rules=sheet['m_Rules']
    donor=rules[-1]
    part=deepcopy(donor['m_ComplexSelectors'][0]['m_Selectors'][-1])
    check(part['m_Parts']==[{'m_Type':6,'m_Value':'Card-frame'},{'m_Type':3,'m_Value':'fmet-report-frame'}], 'Wrong frame scope')
    part['m_PreviousRelationship']=0
    reset=deepcopy(donor['m_Properties'][0])
    check(reset['m_Id']==0x10008 and reset['m_Values']==[{'m_ValueType':1,'valueIndex':6}],'Bad reset')
    # Preserve all color rules. The R7.6 selection and report selectors retain
    # their higher specificity and R5 ReportBody keeps its opaque panel.
    rules.append({'m_ComplexSelectors':[{'m_Specificity':111,'m_Selectors':[part],'ruleIndex':len(rules)}],
                  'm_Properties':[reset],'line':-1})
    return [(obj,sheet)]

def build(previous, output):
    output.mkdir(parents=True,exist_ok=False)
    for key,old,release,suffix in [('r7_6','r7_6_2721','r7_6_2','.zip'), ('r7_6_no_map','r7_6_no_map_2721','r7_6_2_no_map','-No-PreMatch-Map.zip')]:
        src=previous/key
        verify(src,old)
        target=output/key
        copy_assets(src,target)
        style=target/PLATFORM/STYLE
        if key=='r7_6':
            change=rebuild(style,frame_reset)
        else:
            check(style.read_bytes()==(previous/'r7_6'/PLATFORM/STYLE).read_bytes(),'Map stylesheet mismatch')
            style.write_bytes((output/'r7_6'/PLATFORM/STYLE).read_bytes())
        update_catalog(target,[change])
        check(catalog(src).replace(change[1],change[2])==catalog(target),'Unrelated catalog change')
        verify(target,release)
        write_package(output/('FM27-Comeback-Skin-27.2.1-R7.6.2'+suffix),{r['path']:(target/r['path']).read_bytes() for r in MANIFEST})

if __name__=='__main__':
    build(Path(sys.argv[1]),Path(sys.argv[2]))
