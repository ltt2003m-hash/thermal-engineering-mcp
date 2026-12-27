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
        desc=t('Match DN25–DN300 flange drilling across EN, HG, ASME, JIS and GOST. Compare bolt patterns and download a 1:1 millimetre R12 DXF.','按外径、孔中心圆、孔数和孔径匹配 DN25–DN300 五标准法兰，比较孔位并下载 1:1 毫米 DXF。')
        form=sel('dn','Nominal size','公称直径',[('',t('Unknown DN','未知 DN'))]+[(v,'DN'+str(v)) for v in sorted(set(r['dn_mm'] for r in rows))])+sel('unit','Input unit','输入单位',[('mm','mm'),('in','in')])+inp('od','Outside Ø','法兰外径')+inp('pcd','Bolt circle · PCD','孔中心圆直径')+inp('holes','Hole count','孔数',extra='',kind='number').replace('step="any"','step="1"').replace('min="0.001"','min="1"')+inp('hole','Hole Ø','孔径')+inp('tol','Search ±','搜索窗口 ±',True,'value="0.5"')
        guide=t('Select DN or enter at least two measurements. Outputs are always in millimetres.','选 DN 或至少填两项实测值。所有输出均为毫米。')
        faq=[(t('Where is PCD measured?','孔中心圆怎么量？'),t('For evenly spaced holes with an even count, measure center to center across opposite holes. Use the search window for measurement uncertainty only.','等距偶数孔可量相对两孔中心距离。搜索窗口仅用于处理测量误差。')),(t('Does a matching bolt pattern prove fit?','孔距相同能直接互换吗？'),t('No. DN100 with 8 holes on a 180 mm circle can match several records. Confirm the bore, sealing face, gasket, material, pressure class and applicable edition. The DXF covers drilling geometry only.','不能。DN100 的 180 mm 孔中心圆、8 孔可对应多条记录。另核内径、密封面、垫片、材料、压力等级和适用版本。DXF 仅示意孔位。'))]
        extra='<a href="https://github.com/ltt2003m-hash/thermal-engineering-mcp/tree/main/mazelu_thermal_mcp/data">'+t('View source dimensions','查看尺寸数据源')+'</a>'
    else:
        title=t('Replacement coil without drawings','无图纸换热盘管替换助手')
        desc=t('Build a replacement coil RFQ from casing dimensions and pipe center heights. Check offsets, download the brief and attach site photos.','输入外框尺寸和接管中心高度，核对偏置，生成可下载的盘管替换询价单。')
        form=''.join(inp(k,e,c,k!='d') for k,e,c in [('a','A · Length','A · 外框长'),('b','B · Height','B · 外框高'),('c','C · Depth','C · 外框厚'),('d','D · Nozzle OD','D · 管口外径'),('h','H · Upper center','H · 上口中心高'),('i','I · Lower center','I · 下口中心高')])
        form+=sel('layout','Port layout','接管布置',[('unknown',t('Confirm layout','待确认')),('same',t('Same side, aligned','同侧对齐')),('offset',t('Offset / opposite','偏置或异侧'))])+sel('side','Facing air inlet','面对进风侧',[('TBC',t('Unknown','待确认')),('LH',t('Left','左')),('RH',t('Right','右'))])+inp('qty','Quantity','数量').replace('step="any"','step="1"').replace('min="0.001"','min="1"')+inp('dest','Delivery country','交货国家',False,'maxlength="48"','text')+inp('duty','Fluid & temperatures','介质及温度',False,'maxlength="100"','text')
        guide=t('All dimensions in mm. Measure H and I from the same bottom edge. D is nozzle outside diameter.','尺寸单位 mm。H 和 I 从同一底边量起，D 是管口外径。')
        faq=[(t('What if the pipes are on opposite sides?','异侧接管怎么办？'),t('J = H − I gives only the vertical difference. Mark both horizontal offsets and projections on front and side views. The sketch is schematic and never a fabrication drawing.','J = H − I 仅为垂直高差。请在正视图和侧视图标出水平偏置及伸出长度。示意图不可用于生产。')),(t('What else should I attach?','还需附上什么？'),t('Attach an inlet view with airflow marked, a connection-side photo and a fin close-up with a ruler. Add fluid, flow and temperatures when known. Email drafts do not attach photos automatically.','请另附标明风向的正面照、接管侧照和带尺翅片近照，尽量提供介质、流量和温度。邮件草稿不会自动附图。'))]
        extra='<a href="/downloads/mazelu-coil-measurement-sheet-a4-en.pdf?rev=1.1">'+t('A4 measurement sheet · PDF','英文 A4 测量表 · PDF')+'</a>'
    base='https://www.wxjnhr.com'
    url=base+path(z,i)
    lang=t('en','zh-CN')
    schema=json.dumps({'@context':'https://schema.org','@type':'WebApplication','name':title,'url':url,'description':desc,'applicationCategory':'EngineeringApplication','operatingSystem':'Any','inLanguage':lang,'isAccessibleForFree':True,'publisher':{'@type':'Organization','name':'Kunshan Mazelu Machinery Technology Co., Ltd.','url':base+'/' }},ensure_ascii=False)
    questions=''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q,a in faq)
    cad='' if i else '<button id="cad" class="primary" disabled>'+t('Download DXF','下载 DXF')+'</button>'
    home='/' if z else '/en/'
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} | MAZELU</title><meta name="description" content="{desc}"><link rel="canonical" href="{url}"><link rel="alternate" hreflang="zh-CN" href="{base+path(True,i)}"><link rel="alternate" hreflang="en" href="{base+path(False,i)}"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{url}"><meta property="og:type" content="website">
<script type="application/ld+json">{schema}</script><style>{style}</style></head>
<body><header><strong><i></i><a style="text-decoration:none" href="{home}">MAZELU</a></strong><nav><a href="{home}selector.html">{t('Thermal sizing','热力选型')}</a><a href="{path(z,1-i)}">{t('Flange DXF','法兰匹配') if i else t('Coil survey','盘管测量')}</a><a href="{path(not z,i)}">{t('中文','English')}</a></nav></header>
<main><small>MAZELU / {t('ENGINEERING TOOLS','工程工具')} &nbsp; 0{i+1}</small><h1>{title}</h1><p>{desc}</p>
<div class="grid"><section class="panel"><div class="bar"><h2>{t('Field measurements','现场尺寸')}</h2></div><p>{guide}</p>
<form id="measure" class="fields">{form}</form><div class="actions"><button id="example">{t('Load example','载入示例')}</button><button id="reset">{t('Clear','清空')}</button></div>
<p id="exampleFlag" class="mono"></p><p class="note">{t('Calculated locally. No registration or upload.','本地计算，无需注册或上传。')}</p>{extra}</section>
<section class="sheet"><div class="bar"><span class="mono">{t('DRILLING PATTERN','孔位预览') if not i else t('SURVEY / NOT TO SCALE','尺寸示意 / 非等比例')}</span><span>mm</span></div>
<svg viewBox="0 0 400 326" id="drawing" role="img" aria-label="{title}" fill="none" stroke="#efefe6" stroke-width="1.4"></svg>
<div role="status" id="status"></div><div id="results"></div>
<div class="actions">{cad}<button id="txt" disabled>{t('Save TXT','保存 TXT')}</button><button id="copy" disabled>{t('Copy','复制')}</button></div>
<p><label>{t('Engineering review request','工程复核单')}<textarea id="brief" readonly></textarea></label></p>
<div class="actions"><button id="mail" disabled class="primary">{t('Open email draft','打开邮件草稿')} ↗</button></div><noscript>Enable JavaScript to calculate.</noscript></section></div>
<h2 style="margin-top:40px">{t('Before you order','采购前核对')}</h2>{questions}</main>
<footer>{t('Kunshan Mazelu Machinery Technology Co., Ltd.','昆山玛泽路机械科技有限公司')} · <a href="mailto:sales@wxjnhr.com">sales@wxjnhr.com</a> · <a href="tel:+8618795613962">+86 187 9561 3962</a></footer>
<script>const DATA={data if not i else 'null'};</script><script>{app}</script></body></html>"""
if __name__=='__main__':
    for z in [False,True]:
        for i in [0,1]:
            p=Path(sys.argv[1])/path(z,i).lstrip('/')
            p.parent.mkdir(exist_ok=True,parents=True)
            p.write_text(build(z,i),'utf8',newline='\n')
