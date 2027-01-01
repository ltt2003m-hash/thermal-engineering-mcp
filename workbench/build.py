"""Build self-contained bilingual engineering tools. Run python workbench/build.py OUTPUT."""
from pathlib import Path
import json,sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from mazelu_thermal_mcp.server import load_flange_records,tool_generate_flange_dxf
rows=load_flange_records()
files=[]
for r in rows:
    result=tool_generate_flange_dxf(dict(dn_mm=r['dn_mm'],standard=r['standard']))
    assert len(result['standards_included'])==1
    files.append(result['dxf_content'])
data=json.dumps(dict(rows=rows,files=files),ensure_ascii=False,separators=(',',':'))
style=(here/'style.css').read_text('utf8')
app=(here/'app.js').read_text('utf8')
names=['flange-match-dxf','replacement-coil-survey']
def path(z,i):
    return ('/' if z else '/en/')+names[i]+'.html'
def reference(t,i):
    if i:
        return '<section id="field-example"><h2>'+t('Replacement coil RFQ example','盘管替换询价示例')+'</h2><p>'+t('For a 1500 × 1000 × 220 mm frame, measure the two pipe center heights from the bottom. With H = 820 mm and I = 160 mm, the vertical difference is 660 mm. A 48 mm nozzle OD goes in D, never in J. Use this example only for aligned ports on one side.','示例外框 1500 × 1000 × 220 mm。以上、下接管中心距同一下沿 820 mm 和 160 mm 为例，垂直中心距 J = 660 mm。管口外径 48 mm 填在 D 栏。此例仅适用于同侧对齐的接管。')+'</p><p>'+t('For pricing, include quantity, delivery country, working fluid and inlet and outlet temperatures. Leave unknown items for review.','询价时请提供数量、交货地、介质和进出口温度，未知项目留待复核。')+'</p></section>'
    table=''
    for dn in sorted({r['dn_mm'] for r in rows}):
        lines=''.join('<tr>'+''.join('<td>'+str(r[k])+'</td>' for k in ('standard','pressure_class','od_mm','pcd_mm','bolt_count','bolt_hole_mm'))+'</tr>' for r in rows if r['dn_mm']==dn)
        heads=''.join('<th scope="col">'+v+'</th>' for v in t(['Series','Class','OD','PCD','Holes','Hole Ø'],['标准','等级','外径','孔中心圆','孔数','孔径']))
        table+=f'<details id="dn{dn}" {"open" if dn==100 else ""}><summary>DN{dn} · '+t('Flange dimensions','法兰孔位尺寸')+' (mm)</summary><div tabindex="0" style="overflow:auto"><table><thead><tr>'+heads+'</tr></thead><tbody>'+lines+'</tbody></table></div><button type="button" data-dn="'+str(dn)+'">'+t('Compare DN','对比 DN')+str(dn)+' →</button></details>'
    return '<section id="field-example"><h2>'+t('Flange bolt circle chart, DN25 to DN300','DN25 至 DN300 法兰孔中心圆对照表')+'</h2><p>'+t('For DN100, a 180 mm PCD with eight 18 mm holes leaves three candidates. A 215 mm outside diameter selects the GOST entry here. At 220 mm both HG and EN remain. Check the original drawing for final selection.','以 DN100 为例，180 mm 孔中心圆、8 个直径 18 mm 的孔对应三个候选。外径 215 mm 匹配本表 GOST 条目，220 mm 仍有 HG 和 EN 两项。最终选型需复核原图。')+'</p>'+table+'<p><a href="https://ltt2003m-hash.github.io/thermal-engineering-mcp/flange-drilling-reference.csv">'+t('Download the 60 reference patterns (CSV)','下载 60 组孔位参考数据（CSV）')+'</a></p></section>'

def build(z,i):
    def t(e,c):return c if z else e
    def inp(id,en,cn,req=False,extra='',kind='number'):
        attr=('required ' if req else '')+extra
        if kind=='number':attr+=' step="any" min="0.001" max="100000"' if id!='tol' else ' step="any" min="0" max="10"'
        return f'<label>{t(en,cn)}<input id="{id}" type="{kind}" {attr}></label>'
    def sel(id,en,cn,options):
        return f'<label>{t(en,cn)}<select id="{id}">'+''.join(f'<option value="{k}">{v}</option>' for k,v in options)+'</select></label>'
    if not i:
        title=t('Flange finder & DXF download','法兰孔距匹配与 DXF 下载')
        desc=t('Match DN25–DN300 flange drilling across EN, HG, ASME, JIS and GOST. Compare bolt patterns and download a 1:1 mm R12 DXF and bolt hole coordinates in CSV.','按外径、孔中心圆、孔数和孔径匹配 DN25–DN300 五标准法兰，比较孔位并下载 1:1 毫米 DXF 及孔坐标 CSV。')
        form=sel('dn','Nominal size','公称直径',[('',t('Unknown DN','未知 DN'))]+[(v,'DN'+str(v)) for v in sorted(set(r['dn_mm'] for r in rows))])+sel('unit','Input unit','输入单位',[('mm','mm'),('in','in')])+inp('od','Outside Ø','法兰外径')+inp('pcd','Bolt circle · PCD','孔中心圆直径')+inp('holes','Hole count','孔数',extra='',kind='number').replace('step="any"','step="1"').replace('min="0.001"','min="1"')+inp('hole','Hole Ø','孔径')+inp('tol','Search ±','搜索窗口 ±',True,'value="0.5"')
        guide=t('Select DN or enter at least two measurements. Outputs are always in millimetres.','选 DN 或至少填两项实测值。所有输出均为毫米。')
        faq=[(t('Where is PCD measured?','孔中心圆怎么量？'),t('For evenly spaced holes with an even count, measure center to center across opposite holes. Use the search window for measurement uncertainty only.','等距偶数孔可量相对两孔中心距离。搜索窗口仅用于处理测量误差。')),(t('Does a matching bolt pattern prove fit?','孔距相同能直接互换吗？'),t('No. DN100 with 8 holes on a 180 mm circle can match several records. Confirm the bore, sealing face, gasket, material, pressure class and applicable edition. The DXF covers drilling geometry only.','不能。DN100 的 180 mm 孔中心圆、8 孔可对应多条记录。另核内径、密封面、垫片、材料、压力等级和适用版本。DXF 仅示意孔位。'))]
        extra='<a href="https://github.com/ltt2003m-hash/thermal-engineering-mcp/tree/main/mazelu_thermal_mcp/data">'+t('View source dimensions','查看尺寸数据源')+'</a>'
    else:
        title=t('Replacement coil without drawings','无图纸换热盘管替换助手')
        desc=t('Build a replacement steam or water coil RFQ from casing dimensions and pipe center heights. Check offsets, download the brief and attach site photos.','输入外框尺寸和接管中心高度，核对偏置，生成可下载的盘管替换询价单。')
        form=''.join(inp(k,e,c,k!='d') for k,e,c in [('a','A · Length','A · 外框长'),('b','B · Height','B · 外框高'),('c','C · Depth','C · 外框厚'),('d','D · Nozzle OD','D · 管口外径'),('h','H · Upper center','H · 上口中心高'),('i','I · Lower center','I · 下口中心高')])
        form+=sel('layout','Port layout','接管布置',[('unknown',t('Confirm layout','待确认')),('same',t('Same side, aligned','同侧对齐')),('offset',t('Offset / opposite','偏置或异侧'))])+sel('side','Facing air inlet','面对进风侧',[('TBC',t('Unknown','待确认')),('LH',t('Left','左')),('RH',t('Right','右'))])+inp('qty','Quantity','数量').replace('step="any"','step="1"').replace('min="0.001"','min="1"')+inp('dest','Delivery country','交货国家',False,'maxlength="48"','text')+inp('duty','Fluid & temperatures','介质及温度',False,'maxlength="100"','text')
        guide=t('All dimensions in mm. Measure H and I from the same bottom edge. D is nozzle outside diameter.','尺寸单位 mm。H 和 I 从同一底边量起，D 是管口外径。')
        faq=[(t('What if the pipes are on opposite sides?','异侧接管怎么办？'),t('J = H − I gives only the vertical difference. Mark both horizontal offsets and projections on front and side views. The sketch is schematic and never a fabrication drawing.','J = H − I 仅为垂直高差。请在正视图和侧视图标出水平偏置及伸出长度。示意图不可用于生产。')),(t('What else should I attach?','还需附上什么？'),t('Attach an inlet view with airflow marked, a connection-side photo and a fin close-up with a ruler. Add fluid, flow and temperatures when known. Email drafts do not attach photos automatically.','请另附标明风向的正面照、接管侧照和带尺翅片近照，尽量提供介质、流量和温度。邮件草稿不会自动附图。'))]
        extra='<a href="/downloads/mazelu-coil-measurement-sheet-a4-en.pdf?rev=1.1">'+t('A4 measurement sheet · PDF','英文 A4 测量表 · PDF')+'</a>'
    base='https://www.wxjnhr.com'
    url=base+path(z,i)
    lang=t('en','zh-CN')
    schema=json.dumps({'@context':'https://schema.org','@type':'WebApplication','name':title,'url':url,'description':desc,'applicationCategory':'EngineeringApplication','operatingSystem':'Any','inLanguage':lang,'isAccessibleForFree':True,'publisher':{'@type':'Organization','name':'Kunshan Mazelu Machinery Technology Co., Ltd.','url':base+'/' }},ensure_ascii=False)
    formtype = ''
    if i:
        extra+=' <button type="button" id="print-field">'+t('Print steam coil worksheet','打印蒸汽盘管测量表')+'</button>'
        formtype='<section id="worksheet" hidden><h2>MAZELU / '+t('Replacement steam coil field worksheet','蒸汽盘管替换测量表')+'</h2><p>'+t('All dimensions in mm. Record supply and condensate independently. Use the same bottom edge for H and I.','单位 mm。供汽和凝结水接管分别记录。H、I 从同一下沿量起。')+'</p><div id="paper"></div><p>'+t('Attach inlet view with airflow arrow, piping side, nameplate and fin detail with scale. For offset ports include side views.','另附进风侧照片并标注风向、接管侧照片、铭牌和带尺翅片近照。偏置接管附侧视图。')+'</p><p>Kunshan Mazelu Machinery Technology Co., Ltd. · sales@wxjnhr.com<br>'+url+'#steam</p></section>'
        title=t('Replacement steam & water coil survey without drawings','蒸汽及水盘管无图纸替换测量助手')
    questions=''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q,a in faq)
    warning=t('Reference only. Do not cut or fabricate from these files. The bore is omitted. DN does not specify its measured diameter. Verify the original drawing and bolt orientation. Discard earlier copies.','仅供孔位对照，禁止下料或制造。图中未画内孔，DN 不能代替实测内径。请核对原图和孔位方向，停用旧版文件。')
    confirm=t('I checked this standard and rating against the marking or approved drawing.','我已按实物标记或确认图独立核对所选标准和等级。')
    caution='' if i else f'<div id="referenceNote" style="margin:16px 0;line-height:1.55"><strong>{warning}</strong><label style="display:flex;gap:10px;align-items:flex-start;margin-top:12px;color:inherit;cursor:pointer"><input style="width:18px;height:18px;flex:none;margin:3px 0;accent-color:#bfe7aa" id="confirmPattern" type="checkbox" autocomplete="off" disabled><span>{confirm}</span></label></div>'
    cad='' if i else '<button id="cad" class="primary" disabled>'+t('Reference DXF','下载参考 DXF')+'</button>'
    if not i:
        cad+='<button id="xy" disabled>'+t('Bolt coordinates · CSV','螺栓孔坐标 · CSV')+'</button>'
        faq.insert(0,(t('How are bolt hole coordinates calculated?','如何计算法兰螺栓孔坐标？'),t('The CSV uses the flange center as (0, 0) in mm. For N holes on a pitch circle, start half a pitch above the positive X axis. For hole k starting at zero, θ = (2k + 1)π/N, X = PCD × cos(θ)/2 and Y = PCD × sin(θ)/2. For 8 holes on a 180 mm circle the first center is (83.1492, 34.4415). Check rotation on the mating flange before use.','CSV 以法兰中心为原点，单位毫米。N 孔从 X 正轴逆时针偏半个孔距起排。k 从 0 开始，θ = (2k + 1)π/N，X = PCD × cos(θ)/2，Y = PCD × sin(θ)/2。180 mm 孔中心圆、8 孔时首孔为 (83.1492, 34.4415)。使用前核实对接面旋转方向。')))
    else:
        form+=sel('service','Coil service','盘管用途',[('TBC',t('Choose duty','待确认')),('Steam',t('Steam air heater','蒸汽空气加热')),('Water',t('Water coil','水盘管')),('Other',t('Other','其他'))])
        form+='<div id="ports" class="wide" hidden>'+inp('supply','Steam inlet size and position','供汽口规格及位置',False,'maxlength="70"','text')+inp('drain','Condensate outlet size and position','凝结水口规格及位置',False,'maxlength="70"','text')+'</div>'
        faq.insert(0,(t('What do I need for a replacement steam coil quote?','蒸汽盘管替换报价需要什么？'),t('Choose Steam air heater. Identify the steam inlet and condensate outlet separately. Specify connection type, size and position for each. Include the finned face dimensions, row count, airflow direction and a photograph of the nameplate where available. Do not infer inlet or outlet from height alone.','选择蒸汽空气加热，分别标注供汽口与凝结水口的连接方式、尺寸和位置。另附翅片迎风面尺寸、排数、风向和铭牌照片。请勿仅凭高度判断进出口。')))
    home='/'  if z else '/en/'
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title if i else t('Flange bolt circle calculator &amp; DXF | DN25–DN300','法兰孔距计算器与 DXF 下载 | DN25–DN300')} | MAZELU</title><meta name="description" content="{desc}"><link rel="canonical" href="{url}"><link rel="alternate" hreflang="zh-CN" href="{base+path(True,i)}"><link rel="alternate" hreflang="en" href="{base+path(False,i)}"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{url}"><meta property="og:type" content="website">
<script type="application/ld+json">{schema}</script><style>{style}</style></head>
<body>{formtype}<header><strong><i></i><a style="text-decoration:none" href="{home}">MAZELU</a></strong><nav><a href="{home}selector.html">{t('Thermal sizing','热力选型')}</a><a href="{path(z,1-i)}">{t('Flange DXF','法兰匹配') if i else t('Coil survey','盘管测量')}</a><a href="{path(not z,i)}">{t('中文','English')}</a></nav></header>
<main><small>MAZELU / {t('ENGINEERING TOOLS','工程工具')} &nbsp; 0{i+1}</small><h1>{title}</h1><p>{desc}</p>
<div class="grid"><section class="panel"><div class="bar"><h2>{t('Field measurements','现场尺寸')}</h2></div><p>{guide}</p>
<form id="measure" class="fields">{form}</form><div class="actions"><button id="example">{t('Load example','载入示例')}</button><button id="reset">{t('Clear','清空')}</button></div>
<p id="exampleFlag" class="mono"></p><p class="note">{t('Calculated locally. No registration or upload.','本地计算，无需注册或上传。')}</p>{extra}</section>
<section class="sheet"><div class="bar"><span class="mono">{t('DRILLING PATTERN','孔位预览') if not i else t('SURVEY / NOT TO SCALE','尺寸示意 / 非等比例')}</span><span>mm</span></div>
<svg viewBox="0 0 400 326" id="drawing" role="img" aria-label="{title}" fill="none" stroke="#efefe6" stroke-width="1.4"></svg>
<div role="status" id="status"></div><div id="results"></div>{caution}
<div class="actions">{cad}<button id="txt" disabled>{t('Save TXT','保存 TXT')}</button><button id="copy" disabled>{t('Copy','复制')}</button></div>
<p><label>{t('Engineering review request','工程复核单')}<textarea id="brief" readonly></textarea></label></p>
<div class="actions"><button id="mail" disabled class="primary">{t('Open email draft','打开邮件草稿')} ↗</button></div><noscript>Enable JavaScript to calculate.</noscript></section></div>
<h2 style="margin-top:40px">{t('Before you order','采购前核对')}</h2>{questions}{reference(t,i)}</main>
<footer>{t('Kunshan Mazelu Machinery Technology Co., Ltd.','昆山玛泽路机械科技有限公司')} · <a href="mailto:sales@wxjnhr.com">sales@wxjnhr.com</a> · <a href="tel:+8618795613962">+86 187 9561 3962</a></footer>
<script>const DATA={data if not i else 'null'};</script><script>{app}</script></body></html>"""
if __name__=='__main__':
    for z in [False,True]:
        for i in [0,1]:
            p=Path(sys.argv[1])/path(z,i).lstrip('/')
            p.parent.mkdir(exist_ok=True,parents=True)
            p.write_text(build(z,i),'utf8',newline='\n')
