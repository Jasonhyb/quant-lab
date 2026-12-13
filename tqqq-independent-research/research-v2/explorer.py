"""Serialize the frozen 2018–2025 scenario table into a standalone Chinese explorer."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
HISTORY = ROOT / 'out' / 'history'


def embedded_data():
    results = pd.read_csv(HISTORY/'summary.csv')
    catalog = pd.read_csv(HISTORY/'catalog.csv')[['name','family','freq','scale']]
    data = results.merge(catalog.drop(columns='family'),how='left',on='name',validate='many_to_one')
    assert not data.duplicated(['name','scenario']).any()
    columns = ['name','family','freq','scale','scenario','cagr','vol','dd','es','turn','worst','underwater','tqqq']
    return data[columns].to_json(orient='split',index=False,double_precision=12).replace('<','\\u003c')


PAGE = r'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light"><title>TQQQ 历史风险与复利前沿</title>
<style>
:root{font-family:"Noto Sans CJK SC","Microsoft YaHei","PingFang SC",Arial,sans-serif;color:#132e37;background:#f5f6f3;font-variant-numeric:tabular-nums;--muted:#536a70;--rule:#d2dedb;--accent:#13675c;--card:#fff}
*{box-sizing:border-box}body{margin:0}main{max-width:1320px;margin:auto;padding:32px clamp(16px,4vw,58px) 48px}header{border-bottom:2px solid #294f50;padding-bottom:18px}
header small,.muted{color:var(--muted)}header small{font-weight:650;letter-spacing:.07em}h1{font-size:clamp(28px,4vw,46px);line-height:1.17;letter-spacing:-.035em;margin:.3em 0}
h2{font-size:18px;line-height:1.3;margin:0}p{margin:.4em 0;font-size:14px;line-height:1.55}label{font-size:13px;font-weight:650;display:block}
.controls{display:grid;grid-template-columns:1.1fr 1fr .9fr;gap:20px;margin:20px 0 14px}select,input[type=search]{font:inherit;font-size:14px;border:1px solid #a9bfbb;background:white;color:#203e40;border-radius:4px;padding:9px;max-width:100%;width:100%;margin-top:5px}select:focus-visible,input:focus-visible,button:focus-visible,tr:focus-visible{outline:3px solid #368b85;outline-offset:2px}
.checks{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0 17px}.checks label{display:inline-flex;align-items:center;gap:5px;background:#fff;border:1px solid var(--rule);border-radius:20px;cursor:pointer;padding:5px 11px}.checks input{accent-color:var(--accent);margin:0}.dot{width:9px;height:9px;border-radius:50%;display:inline-block}.layout{display:grid;grid-template-columns:minmax(0,1fr) 250px;gap:14px}
.box{border:1px solid var(--rule);background:var(--card);border-radius:6px;padding:17px;min-width:0}.charthead,.tablehead{display:flex;align-items:center;justify-content:space-between;gap:12px}.charthead small{color:var(--muted);white-space:nowrap}.line{display:inline-block;width:18px;border-top:2px solid #276b60;vertical-align:middle;margin-right:4px}
canvas{width:100%;height:365px;display:block;touch-action:pan-y}.note{font-size:12px;line-height:1.5;color:var(--muted)}.focus{border-top:3px solid #337d70;padding-top:15px}.focus small{font-size:12px;color:var(--muted)}#pickName{font-family:ui-monospace,monospace;font-size:24px;overflow-wrap:anywhere;margin:6px 0 2px}.major{display:block;font-family:Arial,sans-serif;font-size:34px;line-height:1.15;color:#075e54;margin-top:17px;font-weight:650}
dl{margin:14px 0 0}dl div{display:flex;justify-content:space-between;gap:8px;padding:7px 0;border-top:1px solid #e1e8e5;font-size:13px}dd{margin:0;font-weight:650}.tablebox{margin-top:16px}
.tablehead{align-items:flex-end;flex-wrap:wrap;margin-bottom:12px}.tablehead input{width:215px}.tableframe{overflow:auto;max-height:355px}
table{font-size:13px;border-spacing:0;width:100%;white-space:nowrap}th,td{padding:8px 9px;border-bottom:1px solid #e3e9e7;text-align:right}th:first-child,td:first-child,th:nth-child(2),td:nth-child(2){text-align:left}
th{background:#eaf0ec;position:sticky;top:0;z-index:1;font-size:12px;color:#455c5b}tbody tr{cursor:pointer}tbody tr:hover,tbody tr[aria-selected=true]{background:#e4f2ec}td:first-child{font-weight:700;font-family:ui-monospace,monospace}.onfront{color:#13675c;font-weight:700}.baseNote{margin:13px 0 0}
@media(max-width:760px){.layout{grid-template-columns:1fr}.controls{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.focus dl{display:grid;grid-template-columns:1fr 1fr;gap:0 12px}.major{margin-top:8px}.box{padding:12px}canvas{height:300px}.tablehead input{width:165px}}@media(max-width:410px){.controls{grid-template-columns:1fr}.charthead{align-items:flex-start;flex-direction:column;gap:3px}main{padding:16px 12px 30px}}
</style></head><body><main><header><small>2018–2025 · TQQQ 独立研究</small><h1>历史风险与复利前沿</h1>
<p>在同一交易情景下，比较各条路径的净复合增长与实际承担的风险。B 组由已见历史结果启发。</p></header>
<div class="controls"><label>实施情景<select id="scenario"><option value="base">基础 · 单边 5 bp，收盘执行</option><option value="zero">单边 0 bp</option><option value="high">单边 25 bp</option><option value="lag">全部成交推迟一日</option><option value="open">同一执行日开盘成交</option><option value="cash">现金分配再投口径</option><option value="corrected">公司行动校正口径</option></select></label>
<label>横轴风险<select id="risk"><option value="vol">年化实现波动率</option><option value="dd">峰谷最大回撤</option><option value="es">单日预期损失（最差 5%）</option></select></label>
<label>年均双腿成交额上限<select id="cap"><option value="99">不限</option><option value="6">≤ 6 倍净资产</option><option value="3">≤ 3 倍净资产</option><option value="1">≤ 1 倍净资产</option><option value=".5">≤ 0.5 倍净资产</option></select></label></div>
<div class="checks" id="groups" role="group" aria-label="显示的研究组"></div>
<div class="layout"><section class="box"><div class="charthead"><h2>净 CAGR 与实现风险</h2><small><i class="line"></i>筛选范围内的有限前沿</small></div>
<canvas id="chart" aria-label="各条路径的风险与净增长散点图；相同数据也列于下方表格。"></canvas>
<p id="status" class="note" aria-live="polite"></p></section>
<aside class="box focus" aria-live="polite"><small>所选路径</small><h2 id="pickName">—</h2><small id="pickGroup"></small><strong class="major" id="pickCagr">—</strong><small>扣除实施成本的净 CAGR</small><dl id="details"></dl></aside></div>
<section class="box tablebox"><div class="tablehead"><div><h2>路径明细</h2><p class="note">按净 CAGR 降序排列。点选图中标记或表格行查看详情。</p></div><label>在表格内查找路径<input type="search" id="find" placeholder="如 V21M、dyn40"></label></div>
<div class="tableframe"><table><thead><tr><th>路径</th><th>研究组</th><th>净 CAGR</th><th>年化波动</th><th>最大回撤</th><th>日 ES</th><th>年成交额</th><th>前沿</th></tr></thead><tbody id="rows"></tbody></table></div></section>
<p class="note baseNote">有限前沿按当前横轴与净 CAGR 判断。在同一组筛选结果中，没有其他路径同时取得不低的收益和不高的所选风险，且至少一项严格改善。连线帮助识别点序，点间组合未经验证。最大回撤和日 ES 以损失幅度显示。</p>
<p class="note">数据来自独立研究冻结的 8 年历史模拟，账户初始资金 10 万美元，无税、无资金进出。年度选择程序会按上年底已知结果更换规则。当前过滤器使用已实现风险与换手，属于事后比较。</p>
</main><script id="payload" type="application/json">__DATA__</script><script>
'use strict';
const raw=JSON.parse(document.getElementById('payload').textContent);
const all=raw.data.map(row=>Object.fromEntries(raw.columns.map((k,i)=>[k,row[i]])));
const labels={S:'静态配置',A:'A 组动态',B:'B 组探索',selector:'年度选择程序'};
const colors={S:'#77879b',A:'#399486',B:'#be672b',selector:'#554b99'};
const id=k=>document.getElementById(k),pct=v=>(100*v).toFixed(2)+'%',group=d=>['S','B','selector'].includes(d.family)?d.family:'A';
const groups=id('groups'),rows=id('rows'),canvas=id('chart'),ctx=canvas.getContext('2d');
let data=[],front=new Set(),points=[],selected='V21M';
for(const g of Object.keys(labels)){
  const l=document.createElement('label');l.innerHTML='<input type="checkbox" checked value="'+g+'"><span class="dot" style="background:'+colors[g]+'"></span>'+labels[g];
  groups.append(l);
}
function refresh(){
  const shown=new Set([...groups.querySelectorAll('input:checked')].map(e=>e.value)),metric=id('risk').value;
  data=all.filter(d=>d.scenario===id('scenario').value&&shown.has(group(d))&&d.turn<=+id('cap').value);
  front=new Set(data.filter(a=>!data.some(b=>b[metric]<=a[metric]+1e-10&&b.cagr>=a.cagr-1e-10&&(b[metric]<a[metric]-1e-10||b.cagr>a.cagr+1e-10))).map(d=>d.name));
  data.sort((a,b)=>b.cagr-a.cagr||a.name.localeCompare(b.name));
  if(!data.some(d=>d.name===selected))selected=data[0]?.name||'';
  renderTable();detail();draw();
}
function detail(){
 const d=data.find(x=>x.name===selected);id('pickName').textContent=d?.name||'—';id('pickGroup').textContent=d?labels[group(d)]:'';id('pickCagr').textContent=d?pct(d.cagr):'—';
 const stats=d?[['年化波动',pct(d.vol)],['最大回撤',pct(d.dd)],['日 ES',pct(d.es)],['年成交额',d.turn.toFixed(2)+' 倍'],['平均 TQQQ 占比',pct(d.tqqq)],['最长水下期',Math.round(d.underwater)+' 交易日']]:[];
 id('details').innerHTML=stats.map(([l,v])=>'<div><dt>'+l+'</dt><dd>'+v+'</dd></div>').join('');
}
function choose(name){selected=name;detail();for(const tr of rows.children)tr.setAttribute('aria-selected',String(tr.dataset.id===name));draw();}
function renderTable(){
 const query=id('find').value.trim().toLowerCase(),items=data.filter(d=>d.name.toLowerCase().includes(query)),frag=document.createDocumentFragment();
 for(const d of items){const tr=document.createElement('tr');tr.dataset.id=d.name;tr.tabIndex=0;tr.setAttribute('aria-selected',String(d.name===selected));
  const cells=[d.name,labels[group(d)],pct(d.cagr),pct(d.vol),pct(d.dd),pct(d.es),d.turn.toFixed(2)+' 倍',front.has(d.name)?'●':'—'];
  for(const value of cells){const c=document.createElement('td');c.textContent=value;if(value==='●')c.className='onfront';tr.append(c);}
  tr.onclick=()=>choose(d.name);tr.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();choose(d.name);}};frag.append(tr);
 }
 if(!items.length){const tr=document.createElement('tr'),cell=document.createElement('td');cell.colSpan=8;cell.textContent='当前条件下没有匹配的路径。';tr.append(cell);frag.append(tr);}
 rows.replaceChildren(frag);
}
function ticks(max,n){const rough=max/n,mag=10**Math.floor(Math.log10(rough)),scaled=rough/mag;
 return (scaled<=1?1:scaled<=2?2:scaled<=5?5:10)*mag;}
function draw(){
 const size=canvas.getBoundingClientRect(),w=size.width,h=size.height,dpr=window.devicePixelRatio||1;
 canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);
 const m=id('risk').value,gL=51,gR=16,gT=25,gB=48,C='#465f67';
 const xmax=Math.max(.01,...data.map(d=>d[m]))*1.04,ymax=Math.max(.03,...data.map(d=>d.cagr))*1.05;
 const xs=ticks(xmax,6),ys=ticks(ymax,7),xr=Math.ceil(xmax/xs)*xs,yr=Math.ceil(ymax/ys)*ys;
 const by=Math.min(0,Math.floor(Math.min(0,...data.map(d=>d.cagr))/ys)*ys);
 const px=x=>gL+x/xr*(w-gL-gR),py=y=>h-gB-(y-by)/(yr-by)*(h-gB-gT);
 ctx.font='11px sans-serif';ctx.fillStyle=C;ctx.lineWidth=.8;ctx.textAlign='right';
 for(let y=by;y<yr+ys/10;y+=ys){ctx.strokeStyle='#d8e1df';ctx.beginPath();ctx.moveTo(gL,py(y));ctx.lineTo(w-gR,py(y));ctx.stroke();ctx.fillText(Math.round(y*100)+'%',gL-6,py(y)+4);}
 ctx.textAlign='center';for(let x=0;x<xr+xs/10;x+=xs){ctx.fillText((+(x*100).toFixed(1))+'%',px(x),h-gB+16);}
 ctx.font='12px sans-serif';ctx.fillText(id('risk').selectedOptions[0].textContent,(w+gL-gR)/2,h-7);ctx.textAlign='left';ctx.fillText('净 CAGR',4,15);
 points=data.map(d=>({d,x:px(d[m]),y:py(d.cagr)}));
 const top=points.filter(p=>front.has(p.d.name)).sort((a,b)=>a.x-b.x);
 ctx.beginPath();top.forEach((p,i)=>i?ctx.lineTo(p.x,p.y):ctx.moveTo(p.x,p.y));ctx.strokeStyle='#276b60';ctx.lineWidth=1.5;ctx.stroke();
 for(const g of ['S','A','B','selector']){
  for(const {d,x,y} of points.filter(p=>group(p.d)===g)){
   ctx.fillStyle=colors[g];ctx.strokeStyle=colors[g];ctx.globalAlpha=.78;ctx.lineWidth=1.4;ctx.beginPath();
   if(g==='B'){ctx.moveTo(x,y-4);ctx.lineTo(x-3.7,y+3);ctx.lineTo(x+3.7,y+3);ctx.closePath();ctx.stroke();}
   else if(g==='selector')ctx.fillRect(x-3,y-3,6,6);
   else{ctx.arc(x,y,g==='S'?2.8:3.1,0,Math.PI*2);ctx.fill();}
  }
 }
 ctx.globalAlpha=1;const p=points.find(p=>p.d.name===selected);
 if(p){ctx.beginPath();ctx.arc(p.x,p.y,7,0,Math.PI*2);ctx.lineWidth=2;ctx.strokeStyle='#182e36';ctx.stroke();}
 id('status').textContent=data.length+' 条可见路径 · '+front.size+' 条位于此二维前沿。'+(p?'当前选中 '+p.d.name+'。':'');
}
function nearest(e){const b=canvas.getBoundingClientRect(),x=e.clientX-b.left,y=e.clientY-b.top;let q=null,m=90;for(const p of points){const d=(p.x-x)**2+(p.y-y)**2;if(d<m){q=p;m=d;}}return q;}
canvas.addEventListener('click',e=>{const p=nearest(e);if(p)choose(p.d.name);});
canvas.addEventListener('mousemove',e=>{const p=nearest(e);canvas.style.cursor=p?'pointer':'default';canvas.title=p?p.d.name+' · 净 CAGR '+pct(p.d.cagr):'';});
['scenario','risk','cap','groups'].forEach(k=>id(k).addEventListener('change',refresh));id('find').addEventListener('input',renderTable);
new ResizeObserver(draw).observe(canvas);refresh();
</script></body></html>'''


if __name__ == '__main__':
    (ROOT/'explorer.html').write_text(PAGE.replace('__DATA__',embedded_data()),encoding='utf-8')
