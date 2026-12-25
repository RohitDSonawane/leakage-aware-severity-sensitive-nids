const $=(q,e=document)=>e.querySelector(q),$$=(q,e=document)=>[...e.querySelectorAll(q)],esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const C={o:'var(--o17)',r:'var(--r17)',e:'var(--r18)',g:'var(--grey)',k:'var(--petrol)'},FULL={LR:'Logistic Regression',DT:'Decision Tree',RF:'Random Forest',GB:'Gradient Boosting'},M=['LR','DT','RF','GB'],num=n=>n.toLocaleString('en-US');
/* ---- charts ---- */
function bars(el,{rows,series,max=100,unit='%',lab,tight,fmt}){
  fmt=fmt||(v=>(Math.abs(v)>=1000?num(v):v.toFixed(1))+unit);
  const leg=series.length>1?`<div class="legend">${series.map(s=>`<span><i class="key" style="background:${s.c}"></i>${esc(s.n)}</span>`).join('')}</div>`:'';
  el.innerHTML=leg+`<div class="bars${tight?' tight':''}" style="--num:${(Math.max(...rows.flatMap(r=>r.v.filter(v=>v!=null).map(v=>fmt(v).length)))*.72+.7).toFixed(1)}em;${lab?`--lab:${lab}`:''}">`+rows.map(r=>`<div class="r"><span>${esc(r.l)}</span><div class="v">${r.v.map((v,i)=>v==null?'':`<div class="b" data-tip="${esc(r.l)}${series.length>1?', '+esc(series[i].n):''}: ${fmt(v)}${r.t?'. '+esc(r.t):''}"><i style="width:calc((100% - var(--num))*${Math.max(0,r.w?r.w[i]/80:v/max).toFixed(4)});background:${r.c||series[i].c}"></i><em>${fmt(v)}</em></div>`).join('')}</div></div>`).join('')+'</div>';
}
function forest(el,{rows,min,max,margin,unit=' pt',h=44,lab=250,W=680}){
  const x=v=>lab+(v-min)/(max-min)*(W-lab-160),H=rows.length*h+46,step=[1,2,5,10,20,25,50].find(s=>(max-min)/s<=8),t=[];for(let v=Math.ceil(min/step)*step;v<=max;v+=step)t.push(v);
  const cl=v=>Math.max(min,Math.min(max,v)),name={supported:'✓ Supported',negligible:'≈ Negligible',inconclusive:'? Inconclusive'};
  el.innerHTML=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(rows.map(r=>`${r.l}: ${r.e}, interval ${r.ci.join(' to ')}`).join('; '))}">
  ${margin?`<rect x="${x(-margin)}" y="0" width="${x(margin)-x(-margin)}" height="${H-34}" fill="#e3ebed"/>`:''}
  ${t.map(v=>`<line x1="${x(v)}" x2="${x(v)}" y1="0" y2="${H-34}" stroke="${v===0?'#6b7f87':'#dfe7e9'}"/><text class="m" x="${x(v)}" y="${H-14}" font-size="16" text-anchor="middle">${v>0?'+':''}${v}</text>`).join('')}
  ${rows.map((r,i)=>{const y=i*h+h/2,c=r.v==='supported'?'var(--petrol)':'#8296a0';return `<g data-tip="${esc(r.l)}: ${r.e>0?'+':''}${r.e}${unit}, 95% interval ${r.ci[0]} to ${r.ci[1]}"><rect x="0" y="${y-h/2}" width="${W}" height="${h}" fill="transparent"/><text x="${lab-14}" y="${y+6}" font-size="18" text-anchor="end">${esc(r.l)}</text><line x1="${x(cl(r.ci[0]))}" x2="${x(cl(r.ci[1]))}" y1="${y}" y2="${y}" stroke="${c}" stroke-width="3" stroke-linecap="round"/><circle cx="${x(r.e)}" cy="${y}" r="7" fill="${c}" stroke="#fff" stroke-width="2"/>${r.v?`<text x="${W-140}" y="${y+6}" font-size="17">${name[r.v]}</text>`:`<text x="${W-140}" y="${y+6}" font-size="17">${r.e>0?'+':''}${r.e}${unit}</text>`}</g>`}).join('')}</svg>`;
}
function line(el,{x,series,max=100,min=0,unit='%',W=760,H=380,right=170}){
  const L=54,T=14,B=52,px=i=>L+i/(x.length-1)*(W-L-right),py=v=>T+(1-(v-min)/(max-min))*(H-T-B);
  el.innerHTML=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(series.map(s=>s.n+': '+s.v.map((v,i)=>v==null?'':x[i]+' '+v+unit).join(', ')).join('; '))}">
  ${[0,.25,.5,.75,1].map(k=>min+k*(max-min)).map(v=>`<line x1="${L}" x2="${W-right}" y1="${py(v)}" y2="${py(v)}" stroke="${v===min?'#9fb0b6':'#e2e9eb'}"/><text class="m" x="${L-10}" y="${py(v)+6}" font-size="16" text-anchor="end">${v}${unit}</text>`).join('')}
  ${x.map((t,i)=>`<text class="m" x="${px(i)}" y="${H-22}" font-size="16" text-anchor="middle">${t}</text>`).join('')}
  ${series.map(s=>{const p=s.v.map((v,i)=>v==null?null:[px(i),py(v),v,i]).filter(Boolean),e=p[p.length-1];return `<polyline fill="none" stroke="${s.c}" stroke-width="3" stroke-linejoin="round" ${s.d?'stroke-dasharray="7 6"':''} points="${p.map(q=>q[0]+','+q[1]).join(' ')}"/>${p.map(q=>`<g data-tip="${esc(s.n)}, ${esc(x[q[3]])}: ${q[2].toFixed(1)}${unit}"><circle cx="${q[0]}" cy="${q[1]}" r="16" fill="transparent"/><circle cx="${q[0]}" cy="${q[1]}" r="6" fill="${s.c}" stroke="#fff" stroke-width="2"/></g>`).join('')}<text x="${e[0]+14}" y="${e[1]+6+(s.dy||0)}" font-size="17">${esc(s.n)}</text>`}).join('')}
  ${series.filter(s=>s.lab).map(s=>s.v.map((v,i)=>v==null||!s.lab.includes(i)?'':`<text x="${px(i)}" y="${py(v)-14}" font-size="17" font-weight="600" text-anchor="middle">${Math.round(v)}${unit}</text>`).join('')).join('')}</svg>`;
}
function packets(el){let s=7,r=()=>(s=(s*16807)%2147483647)/2147483647,o='';for(let i=0;i<150;i++){const h=8+r()*r()*70,hot=r()>.93;o+=`<rect x="${i*8.6}" y="${80-h}" width="4" height="${h}" fill="${hot?'#ffd166':'#ffffff'}" opacity="${hot?1:.22}"/>`}el.innerHTML=`<svg viewBox="0 0 1290 80" preserveAspectRatio="none" style="width:100%;height:100%" aria-hidden="true">${o}</svg>`}
/* CHARTS */
/* ---- navigation ---- */
const S=$$('section.s'),tip=$('#tip');let at=0;
const chapters=[];S.forEach((s,i)=>{if(s.classList.contains('open')||!chapters.length)chapters.push({t:s.dataset.ch||s.dataset.t,i:[]});chapters[chapters.length-1].i.push(i);s.dataset.c=chapters.length-1});
$('#track').innerHTML=chapters.map(c=>`<div style="flex:${c.i.length}">${c.i.map(i=>`<button data-go="${i}" aria-label="Slide ${i+1}: ${esc(S[i].dataset.t)}" data-tip="${i+1}. ${esc(S[i].dataset.t)}"></button>`).join('')}</div>`).join('');
$('#toc .in').innerHTML=chapters.map(c=>`<section><h3>${esc(c.t)}</h3>${c.i.map(i=>`<a href="#${i+1}" data-go="${i}">${i+1}. ${esc(S[i].dataset.t)}</a>`).join('')}</section>`).join('');
function size(){if(innerWidth<=820&&!document.body.classList.contains('present')){document.documentElement.style.removeProperty('--u');return}
  const p=document.body.classList.contains('present'),w=document.documentElement.clientWidth-(p?0:32),h=innerHeight-(p?0:44+40+12+64);document.documentElement.style.setProperty('--u',Math.max(8,Math.min(w/80,h/45))+'px')}
function go(i,quiet){at=Math.max(0,Math.min(S.length-1,i));S.forEach((s,k)=>s.classList.toggle('on',k===at));$$('#track button').forEach((b,k)=>{b.classList.toggle('now',k===at);b.classList.toggle('done',k<at)});
  const s=S[at];$('#where').textContent=chapters[s.dataset.c].t+(s.classList.contains('open')?'':'  ›  '+s.dataset.t);$('#count').textContent=(at+1)+' / '+S.length;hide();if(!quiet){scrollTo({top:0,behavior:'instant'});history.replaceState(null,'','#'+(at+1))}}
function present(on){document.body.classList.toggle('present',on);if(on)document.documentElement.requestFullscreen?.().catch(()=>{});else if(document.fullscreenElement)document.exitFullscreen();size()}
function hide(){tip.style.display='none'}
function show(t,x,y){tip.textContent=t;tip.style.display='block';const b=tip.getBoundingClientRect();tip.style.left=Math.max(6,Math.min(innerWidth-b.width-6,x+12))+'px';tip.style.top=(y-b.height-12<4?y+18:y-b.height-12)+'px'}
const tipText=e=>{const t=e.target.closest?.('[data-tip],[data-g]');return t&&(t.dataset.tip||GLOSS[t.dataset.g])};
addEventListener('pointermove',e=>{const t=tipText(e);t?show(t,e.clientX,e.clientY):hide()});
addEventListener('focusin',e=>{const t=tipText(e);if(t){const b=e.target.getBoundingClientRect();show(t,b.left,b.top)}});addEventListener('focusout',hide);
addEventListener('click',e=>{const b=e.target.closest('[data-go]');if(b){e.preventDefault();$('#toc').close();go(+b.dataset.go)}});
$('#prev').onclick=()=>go(at-1);$('#next').onclick=()=>go(at+1);$('#present').onclick=()=>present(true);$('#contents').onclick=()=>$('#toc').showModal();$('#close').onclick=()=>$('#toc').close();
addEventListener('keydown',e=>{if(e.ctrlKey||e.metaKey||e.altKey||e.target.matches?.('input')||$('#toc').open)return;const k=e.key;
  if(k==='ArrowRight'||k==='PageDown'&&document.body.classList.contains('present')){e.preventDefault();go(at+1)}else if(k==='ArrowLeft'||k==='PageUp'&&document.body.classList.contains('present')){e.preventDefault();go(at-1)}
  else if(k==='Home')go(0);else if(k==='End')go(S.length-1);else if(k==='p'||k==='P')present(!document.body.classList.contains('present'));else if(k==='c'||k==='C')$('#toc').showModal();else if(k==='Escape'&&document.body.classList.contains('present'))present(false)});
document.addEventListener('fullscreenchange',()=>{if(!document.fullscreenElement&&document.body.classList.contains('present'))present(false)});
addEventListener('resize',size);addEventListener('hashchange',()=>go((parseInt(location.hash.slice(1))||1)-1,true));
$$('.pk').forEach(packets);$$('[data-chart]').forEach(e=>CHART[e.dataset.chart](e));size();go((parseInt(location.hash.slice(1))||1)-1,true);
