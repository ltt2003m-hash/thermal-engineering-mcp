'use strict';
const $=id=>document.getElementById(id),zh=document.documentElement.lang==='zh-CN',T=(en,cn)=>zh?cn:en;
const flange=!!$('dn'),form=$('measure'),output=$('brief'),svg=$('drawing');
const value=id=>$(id).value.trim(),num=id=>Number(value(id)),fmt=n=>+n.toFixed(3);
const company='Kunshan Mazelu Machinery Technology Co., Ltd.',contact='sales@wxjnhr.com';
let choice='',drawing='',file='',code='',report='';
const save=(name,text)=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type:'application/octet-stream'}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)};
function status(msg,bad=false){$('status').textContent=msg;$('status').classList.toggle('bad',bad)}
function finish(text){
 report=text?[company,contact,text].join('\n'):'';
 if(report)report+='\nTool: '+document.querySelector('link[rel=canonical]').href;output.value=report;
 for(const id of ['copy','txt','mail'])$(id).disabled=!report;
 $('copy').textContent=T('Copy','复制');
 if(flange)$('xy').disabled=$('cad').disabled=!confirmed();
}
// Search tolerance broadens the list, never the export gate.
let patternKey='';
function patternStamp(){
 return JSON.stringify([choice,...['dn','unit','od','pcd','holes','hole','tol'].map(value)]);
}
function confirmed(){
 return drawing && patternKey===patternStamp() && !$('confirmPattern').disabled && $('confirmPattern').checked;
}
function render(){
 if(flange){
  patternKey='';file='';$('xy').onclick=null;
  $('confirmPattern').checked=false;$('confirmPattern').disabled=true;
 }
 if(!flange)$('ports').hidden=value('service')!=='Steam';drawing='';svg.innerHTML='';finish('');$('results').replaceChildren();
 const sample=form.dataset.example==='yes';
 $('exampleFlag').textContent=sample?T('EXAMPLE · Replace with your own measurements','演示数据 · 请替换为实测值'):'';
 const prefix=sample?'EXAMPLE / 演示 — ':'';
 if(!form.checkValidity())return status(T('Check required fields and positive dimensions.','请填写必要字段，尺寸须为正数。'),true);
 if(flange){
 const dn=value('dn'),mm=value('unit')==='in'?25.4:1,ids=['od','pcd','holes','hole'];
 const measured=ids.map(id=>value(id)?num(id)*(id==='holes'?1:mm):null);
 if(!dn&&measured.filter(v=>v!==null).length<2)return status(T('Choose DN or enter two measurements.','请选择 DN 或填写两项尺寸。'));
 if(measured[0]&&measured[1]&&measured[0]<=measured[1])return status(T('OD must exceed PCD.','外径须大于孔中心圆直径。'),true);
 const dims=r=>[r.od_mm,r.pcd_mm,r.bolt_count,r.bolt_hole_mm],tol=num('tol')*mm;
 const rows=DATA.rows.map((r,i)=>({r,i})).filter(({r})=>(!dn||r.dn_mm===+dn)&&dims(r).every((v,j)=>measured[j]===null||Math.abs(measured[j]-v)<=(j===2?0:tol+0.00004)));
 if(!rows.length)return status(T('No match. Recheck units, PCD and hole count. No substitute selected.','无匹配。请核对单位、孔中心圆直径和孔数。'),true);
 const selected=rows.find(x=>x.i===choice)||(rows.length===1?rows[0]:null);
 const active=selected||rows[0],r=active.r;
 status(rows.length+' '+T('candidate(s). ','个候选。')+(selected?T('Check face, bore and rating independently.','请另核密封面、内径及等级。'):T('Preview of first result. Confirm the standard independently before selecting a row.','预览首项。请先查证标准，再选对应行。')));
 for(const {r,i} of rows){
 const b=document.createElement('button');b.type='button';b.className='row';b.setAttribute('aria-pressed',String(selected?.i===i));
 b.textContent=r.dn+'  /  '+r.standard+'  ·  '+r.pressure_class;
 const s=document.createElement('span');s.textContent='Ø'+r.od_mm+'   PCD '+r.pcd_mm+'   '+r.bolt_count+' × Ø'+r.bolt_hole_mm+' mm';b.append(s);
 b.onclick=()=>{choice=i;render();$('results').querySelector('[aria-pressed=true]').focus({preventScroll:true})};$('results').append(b)
 }
 const radius=117*r.pcd_mm/r.od_mm;
 svg.innerHTML='<circle cx="200" cy="156" r="117"/><circle cx="200" cy="156" r="'+radius+'" stroke-dasharray="6 5"/><path d="M45 156H355 M200 15V289" stroke-dasharray="12 5 2 5"/><text x="10" y="20">'+r.dn+'</text><text x="12" y="311">OD '+r.od_mm+' · PCD '+r.pcd_mm+' · '+r.bolt_count+' × Ø'+r.bolt_hole_mm+' mm</text>';
 for(let j=0;j<r.bolt_count;j++){const a=(2*j+1)*Math.PI/r.bolt_count;svg.innerHTML+='<circle stroke="#cbefaa" stroke-width="2" cx="'+(200+radius*Math.cos(a))+'" cy="'+(156+radius*Math.sin(a))+'" r="'+(117*r.bolt_hole_mm/r.od_mm)+'"/>'}
 if(!selected)return;
 const complete=measured.every(v=>v!==null);
 // Inch display is rounded to six decimal places by the unit switch.
 const exact=complete&&dims(r).every((v,j)=>Math.abs(measured[j]-v)<=(j===2?0:mm===1?1e-9:0.00001271));
 const eligible=exact&&!sample;
 code='FLANGE';
 const msg=!complete?T('Enter OD, PCD, hole count and hole diameter to compare.','请补齐外径、孔中心圆直径、孔数和孔径。'):
  !exact?T('Approximate result only. Recheck dimensions. DXF and CSV are locked.','仅在搜索范围内接近，尺寸不一致，已停用 DXF 和 CSV。'):
  sample?T('Use your own measurements.','请替换为实测值。'):
  T('Four dimensions match this record. Verify its standard and rating before download.','四项尺寸相符。下载前请独立核对标准和等级。');
 status(msg,!eligible);
 if(eligible){
  patternKey=patternStamp();
  $('confirmPattern').disabled=false;
  drawing=DATA.files[selected.i];file=r.dn+'-'+r.standard.split(' ')[0].replace('/','-')+'-reference.dxf';
 }
 $('xy').onclick=()=>{
 if(!confirmed()){render();return}
 const lines=['dn_mm,standard,class,pcd_mm,hole_diameter_mm,hole_number,x_mm,y_mm,use_restriction'];
 for(let k=0;k<r.bolt_count;k++){
 const theta=(2*k+1)*Math.PI/r.bolt_count;
 lines.push([r.dn_mm,r.standard,r.pressure_class,r.pcd_mm,r.bolt_hole_mm,k+1,(r.pcd_mm*Math.cos(theta)/2).toFixed(4),(r.pcd_mm*Math.sin(theta)/2).toFixed(4),'REFERENCE ONLY - NOT FOR FABRICATION - BORE OMITTED'].join(','))
 }
 save(file.replace('.dxf','-xy.csv'),lines.join('\r\n'))
 };
 finish(prefix+msg+'\n'+T('Catalogue reference / ','目录参考 / ')+r.dn+' '+r.standard+' '+r.pressure_class+'\nOD '+r.od_mm+' mm, PCD '+r.pcd_mm+' mm, '+r.bolt_count+' × Ø'+r.bolt_hole_mm+' mm\nMeasured OD / PCD / count / hole (mm): '+measured.map(n=>n===null?'—':fmt(n)).join(' / ')+'\nSearch window ±'+fmt(tol)+' mm. Verify orientation, face, rating, bore and material. Bore omitted. Not for fabrication.');
 }else{
 const [a,b,c,h,i,d]=['a','b','c','h','i','d'].map(num),j=fmt(h-i);
 if(j<=0)return status(T('H must be above I. Measure both from the same bottom edge.','H 须高于 I，两者以同一下沿为基准。'),true);
 const review=h>=b||j>=b||value('layout')!=='same'||(d&&(i<=d/2||h+d/2>=b||j<=d));
 const warn=T('Review offsets. Attach a dimensioned side view. Do not use a centered drawing.','需复核偏置。请附带尺寸的侧视图，不可直接使用居中图。');
 status(review?warn:T('Same-side vertical spacing. Confirm pipe projection before quoting.','同侧垂直中心距，报价前还需核对接管伸出长度。'),review);
 $('results').textContent='J = H − I = '+h+' − '+i+' = '+j+' mm';
 if(!review){
 const y=v=>260-190*v/b;
 svg.innerHTML='<rect x="75" y="70" width="220" height="190"/><path d="M75 49H295 M52 70V260 M295 '+y(h)+' H374 M295 '+y(i)+' H374 M359 '+y(h)+' V'+y(i)+'"/><text x="140" y="38">A '+a+'</text><text x="8" y="165" transform="rotate(-90 25 165)">B '+b+'</text><text x="75" y="290">C '+c+' mm</text><text x="255" y="290">J '+j+'</text><text x="95" y="165">H '+h+' / I '+i+'</text><path stroke="#c8eda6" stroke-width="8" d="M295 '+y(h)+'h33 M295 '+y(i)+'h33"/>';
 }
 code='COIL';finish(prefix+'Replacement coil / '+(review?'OFFSET REVIEW REQUIRED':'Preliminary survey')+'\nA × B × C: '+[a,b,c].join(' × ')+' mm\nH / I from bottom: '+h+' / '+i+' mm. Vertical difference J: '+j+' mm.\nNozzle OD D: '+(d?d+' mm':'TBC')+' | '+value('layout')+' | Inlet view: '+value('side')+'\nService: '+value('service')+(value('service')==='Steam'?'\nSteam inlet: '+(value('supply')||'TBC')+'\nCondensate outlet: '+(value('drain')||'TBC'):'')+'\nDuty: '+(value('duty')||'TBC')+'\nQuantity: '+(value('qty')||'TBC')+' | Destination: '+(value('dest')||'TBC')+'\nAttach front, pipe-side and fin detail photos. Verify offsets before quotation.');
 }
}
form.onsubmit=e=>e.preventDefault();
form.oninput=e=>{choice='';form.dataset.example='no';if(e.target.id==='unit'){let f=value('unit')==='in'?1/25.4:25.4;for(const id of ['od','pcd','hole','tol'])if(value(id))$(id).value=+((num(id)*f).toFixed(6))}render()};
$('reset').onclick=()=>{form.reset();form.dataset.example='no';choice='';render()};
$('example').onclick=()=>{form.reset();choice='';form.dataset.example='yes';for(const [k,v] of Object.entries(flange?{dn:100,pcd:180,holes:8,hole:18}:{a:1500,b:1000,c:220,h:820,i:160,d:48,layout:'same'}))$(k).value=v;render()};
if(flange){
 $('confirmPattern').onchange=()=>{
  if(patternStamp()!==patternKey){render();return}
  $('xy').disabled=$('cad').disabled=!confirmed();
 };
 $('cad').onclick=()=>{if(confirmed())save(file,drawing);else render()};
}
$('txt').onclick=()=>save(code+'-review.txt','\uFEFF'+report);
$('mail').onclick=()=>{location.href='mailto:'+contact+'?subject='+encodeURIComponent('['+code+'-'+(zh?'ZH':'EN')+'] '+(form.dataset.example==='yes'?'EXAMPLE ':'')+'Engineering review')+'&body='+encodeURIComponent(report)};
$('copy').onclick=async()=>{try{await navigator.clipboard.writeText(report);$('copy').textContent=T('Copied','已复制')}catch{output.select();$('copy').textContent=T('Select Copy','请手动复制')}};
if(flange)render();else status(T('Enter A, B, C, H and I or load an example.','输入 A、B、C、H、I 或载入示例。'));


if(flange){
 document.querySelectorAll('[data-dn]').forEach(button=>button.onclick=()=>{
   if(['od','pcd','holes','hole'].some(id=>value(id))&&form.dataset.example!=='yes'&&!confirm(T('Clear measurements to compare this DN?', '清空当前尺寸并比较此 DN？')))return;
   $('reset').click();$('dn').value=button.dataset.dn;render();$('dn').focus();$('measure').scrollIntoView({block:'center'});
 });
 const openRef=()=>{if(/^#dn\d+$/.test(location.hash)){const ref=$(location.hash.slice(1));if(ref)ref.open=true}};
 openRef();addEventListener('hashchange',openRef)
}

if(!flange){
 const steam=()=>{if(location.hash==='#steam'){$('service').value='Steam';render()}};
 steam();addEventListener('hashchange',steam);
 $('print-field').onclick=()=>{
 const paper=$('paper');paper.replaceChildren();
 const line=(label,v='')=>{let p=document.createElement('div');p.textContent=label+'   '+v;paper.append(p)};
 if(form.dataset.example==='yes')line(T('Example only — replace before sending','演示数据，请勿直接发出'));
 line(T('Site / unit ID / date','地点 / 设备编号 / 日期'));
 for(const id of ['a','b','c','d','h','i'])line($(id).parentElement.textContent,value(id));
 line(T('J · Vertical difference (H − I)','J · 垂直高差 (H − I)'),num('h')>num('i')&&value('i')?fmt(num('h')-num('i')):'');
 line(T('Ports / side viewed from air inlet','接管布置 / 面对进风侧'),value('layout')+' / '+value('side'));
 for(const id of ['supply','drain'])line($(id).parentElement.textContent,value('service')==='Steam'?value(id):'');
 line(T('Fin height × length / rows / fin pitch','翅片高 × 长 / 排数 / 翅片间距'));
 line(T('Airflow / temperatures / operating conditions','风量 / 温度 / 使用工况'),value('duty'));
 line(T('Quantity / destination','数量 / 交货地'),value('qty')+' / '+value('dest'));
 document.body.classList.add('printing');window.print();
 };
 addEventListener('afterprint',()=>document.body.classList.remove('printing'));
}
