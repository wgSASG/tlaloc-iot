/* Tlaloc · piezas visuales compartidas (íconos, Lalo, tanques, gráficas, diálogos) */
const ICONS={
 home:'<path d="M4 11 12 4l8 7"/><path d="M6 10v10h12V10"/><path d="M10 20v-5h4v5"/>',
 drop:'<path d="M12 3c3.5 4.2 6 7.6 6 10.6a6 6 0 0 1-12 0C6 10.6 8.5 7.2 12 3z"/>',
 chart:'<path d="M5 20V11M11 20V5M17 20v-7M3 20h18"/>',
 sliders:'<path d="M4 6h9M17 6h3M4 12h3M11 12h9M4 18h11M19 18h1"/><circle cx="15" cy="6" r="2"/><circle cx="9" cy="12" r="2"/><circle cx="17" cy="18" r="2"/>',
 chat:'<path d="M4 5h16v11H9l-5 4z"/><path d="M8 10h8M8 13h5"/>',
 bell:'<path d="M6 16v-5a6 6 0 0 1 12 0v5l2 2H4z"/><path d="M10 20.5a2 2 0 0 0 4 0"/>',
 gear:'<circle cx="12" cy="12" r="3.2"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1"/>',
 rain:'<path d="M7 14a4 4 0 1 1 1-7.9A5 5 0 0 1 17.5 7 3.5 3.5 0 0 1 17 14z"/><path d="M8 17l-1 3M12 17l-1 3M16 17l-1 3"/>',
 faucet:'<path d="M4 9h9a3 3 0 0 1 3 3v2"/><path d="M4 6v6M9 9V6M7 6h4"/><path d="M16 17v.5M16 20v.5"/>',
 filter:'<path d="M4 5h16l-6 7v6l-4 2v-8z"/>',
 pump:'<circle cx="12" cy="12" r="8.5"/><path d="M10 8.5v7l6-3.5z"/>',
 alert:'<path d="M12 4 21.5 20h-19z"/><path d="M12 10v4.5M12 17.5v.5"/>',
 check:'<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
 x:'<circle cx="12" cy="12" r="9"/><path d="m9 9 6 6M15 9l-6 6"/>',
 clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
 leaf:'<path d="M5 19c0-8 5-13 15-14-1 10-6 15-14 15"/><path d="M5 19c3-4 6-7 10-9"/>',
 send:'<path d="M3 11 21 3l-8 18-2-8z"/>',
 doc:'<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 16h6"/>',
 lock:'<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
 info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>',
 stop:'<rect x="6" y="6" width="12" height="12" rx="2"/>',
 user:'<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
 plus:'<path d="M12 5v14M5 12h14"/>',
 wifi:'<path d="M2.5 9a14 14 0 0 1 19 0M5.5 12.5a9.5 9.5 0 0 1 13 0M8.8 16a5 5 0 0 1 6.4 0"/><path d="M12 19.5v.3"/>',
 left:'<path d="m15 5-7 7 7 7"/>', right:'<path d="m9 5 7 7-7 7"/>',
 up:'<path d="m6 15 6-6 6 6"/>', down:'<path d="m6 9 6 6 6-6"/>',
 play:'<path d="M8 5v14l11-7z"/>', print:'<path d="M7 9V3h10v6M7 17H4v-7h16v7h-3"/><path d="M7 14h10v7H7z"/>'
};
const ic=(n,c='',color='')=>`<svg class="ic ${c}"${color?` style="color:${color}"`:''} viewBox="0 0 24 24" aria-hidden="true">${ICONS[n]||''}</svg>`;

const LOGO=`<svg width="22" height="22" viewBox="0 0 100 100" aria-hidden="true"><path fill="#2961B1" d="M13 6H84Q96 6 89 17C79 33 52 39 15 40Q7 40 7 32V14Q7 6 13 6Z"/><path fill="#2961B1" d="M38 47C61 45 80 38 93 26V69C80 57 61 50 38 48Z"/><path fill="#2961B1" d="M15 53C51 53 78 61 89 79Q96 92 85 92H15Q7 92 7 84V61Q7 53 15 53Z"/></svg>`;

/* Lalo: ajolote azul (estados ok | attention | alert | thinking | off) */
function lalo(s,z=32){
  const off=s==='off';
  const skin=off?'#E2DCCF':'#BED7F4', line=off?'#A3967B':'#2961B1', gill=off?'#CFC6B3':'#64A8E5', tip=off?'#CFC6B3':'#C7D42B', ink='#1F2A3A';
  const G=[[9.8,13.8,45],[5.9,19.6,15],[6.2,28.3,-15]];
  const frond=G.map(([x,y,a])=>`<g transform="translate(${x} ${y}) rotate(${a})"><ellipse rx="5.4" ry="2.5" fill="${gill}"/><ellipse cx="-2.9" rx="2.7" ry="2.1" fill="${tip}"/></g>`).join('');
  const gills=frond+`<g transform="matrix(-1 0 0 1 48 0)">${frond}</g>`;
  const body=`<ellipse cx="24" cy="40" rx="9" ry="6.2" fill="${skin}" stroke="${line}" stroke-width="1.5"/><ellipse cx="15.8" cy="42.6" rx="2.4" ry="3.2" fill="${skin}" stroke="${line}" stroke-width="1.4" transform="rotate(20 15.8 42.6)"/><ellipse cx="32.2" cy="42.6" rx="2.4" ry="3.2" fill="${skin}" stroke="${line}" stroke-width="1.4" transform="rotate(-20 32.2 42.6)"/>`;
  const eyes=(dy=0)=>`<circle cx="17" cy="${24+dy}" r="2" fill="${ink}"/><circle cx="31" cy="${24+dy}" r="2" fill="${ink}"/><circle cx="17.7" cy="${23.3+dy}" r=".7" fill="#fff"/><circle cx="31.7" cy="${23.3+dy}" r=".7" fill="#fff"/>`;
  const cheeks=off?'':'<ellipse cx="13.6" cy="28" rx="2.3" ry="1.3" fill="#64A8E5" opacity=".5"/><ellipse cx="34.4" cy="28" rx="2.3" ry="1.3" fill="#64A8E5" opacity=".5"/>';
  let face='';
  if(s==='ok') face=eyes()+`<path d="M18 29q6 4.6 12 0" stroke="${line}" stroke-width="1.7" fill="none" stroke-linecap="round"/>`;
  if(s==='attention') face=eyes()+`<path d="M20 30.5h8" stroke="${line}" stroke-width="1.7" stroke-linecap="round"/><path d="M28.6 19.6l4.6-1.4" stroke="${ink}" stroke-width="1.5" stroke-linecap="round"/>`;
  if(s==='alert') face=eyes()+`<ellipse cx="24" cy="30.6" rx="2.2" ry="2.5" fill="${line}"/><path d="M13.8 19.4l4.4 1.4M34.2 19.4l-4.4 1.4" stroke="${ink}" stroke-width="1.5" stroke-linecap="round"/><circle cx="24" cy="6.5" r="5.5" fill="#D23F3F"/><path d="M24 3.8v3.4M24 9.2v.3" stroke="#fff" stroke-width="1.6" stroke-linecap="round"/>`;
  if(s==='thinking') face=eyes(-1.5)+`<path d="M21 30.5q3 1.4 6 0" stroke="${line}" stroke-width="1.7" fill="none" stroke-linecap="round"/><circle cx="27.5" cy="9.5" r="1.3" fill="#64A8E5"/><circle cx="31" cy="6" r="1.8" fill="#64A8E5"/><circle cx="35.5" cy="2.6" r="2.2" fill="#64A8E5"/>`;
  if(off) face=`<path d="M15 24h4M29 24h4M21 30.5h6" stroke="${line}" stroke-width="1.7" stroke-linecap="round"/>`;
  return `<span class="lalo"><svg width="${z}" height="${z}" viewBox="0 0 48 48" style="display:block" role="img" aria-label="Lalo ${s}">${gills}${body}<ellipse cx="24" cy="25" rx="15" ry="11" fill="${skin}" stroke="${line}" stroke-width="1.6"/><ellipse cx="18" cy="17.6" rx="3.4" ry="1.4" fill="#fff" opacity=".65" transform="rotate(-14 18 17.6)"/>${cheeks}${face}</svg></span>`;
}

/* Tanque vertical con líneas de 20 % y 90 % */
function tank(p,k,w,h,lim){
  p=Math.max(0,Math.min(100,p||0));
  const fh=(h-6)*p/100, col=k==='sv'?'#64A8E5':'#2961B1';
  const ly=t=>(h-3-(h-6)*t/100).toFixed(1);
  const mn=lim?lim.tank_min:20, mx=lim?lim.tank_max:90;
  const lines=h>=60?`<path d="M3 ${ly(mx)}H${w-3}M3 ${ly(mn)}H${w-3}" stroke="#1F2A3A" stroke-opacity=".35" stroke-dasharray="3 2.5"/>`:'';
  return `<span class="tank"><svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" aria-hidden="true"><rect x="1" y="1" width="${w-2}" height="${h-2}" rx="${Math.min(8,w/5)}" fill="#FAF7F0" stroke="#CBBFA6" stroke-width="1.4"/><rect x="3" y="${(h-3-fh).toFixed(1)}" width="${w-6}" height="${fh.toFixed(1)}" rx="${Math.min(6,w/6)}" fill="${col}" opacity="${k==='sv'?1:.88}"/>${lines}</svg></span>`;
}

/* ---------- utilidades ---------- */
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fx=(v,d=1)=>v==null||isNaN(v)?'—':Number(v).toFixed(d);
const TAGS={m:'Measured',c:'Calculated',e:'Estimate',g:'General info',f:'Future stage',s:'Simulated'};
const tagH=(k,label)=>`<span class="tag ${k}">${esc(label||TAGS[k])}</span>`;
const chipH=(kind,txt,extra='')=>`<span class="chip ${kind} ${extra}">${esc(txt)}</span>`;

function toast(msg,bad){
  document.querySelectorAll('.toast').forEach(t=>t.remove());
  const t=document.createElement('div');t.className='toast'+(bad?' bad':'');t.textContent=msg;
  document.body.appendChild(t);setTimeout(()=>t.remove(),3200);
}

/* Ventana de confirmación (en celular sale desde abajo). opts: {title, body, ok, okClass, hold, onOk} */
function sheet(opts){
  const v=document.createElement('div');v.className='veil';
  v.innerHTML=`<div class="sheet" role="dialog" aria-modal="true" aria-label="${esc(opts.title)}"><div class="grab"></div>
    <h3>${esc(opts.title)}</h3><div class="s" style="color:var(--ink2);line-height:1.5">${opts.body||''}</div>
    ${opts.hold?`<button class="hold" data-hold><i></i><span>${esc(opts.ok||'Hold to start')}</span></button>
      <button class="btn gh" data-x style="width:100%;margin-top:8px;color:var(--ink2)">Cancel</button>`
    :`<div class="row" style="justify-content:flex-end;margin-top:16px"><button class="btn" data-x>Cancel</button><button class="btn ${opts.okClass||'p'}" data-ok>${esc(opts.ok||'Confirm')}</button></div>`}
  </div>`;
  const close=()=>{v.remove();document.removeEventListener('keydown',key)};
  const key=e=>{if(e.key==='Escape')close()};
  document.addEventListener('keydown',key);
  v.addEventListener('click',e=>{if(e.target===v||e.target.closest('[data-x]'))close();if(e.target.closest('[data-ok]')){close();opts.onOk&&opts.onOk()}});
  const h=v.querySelector('[data-hold]');
  if(h){
    let t0=0,raf=0;const bar=h.querySelector('i'),DUR=1000;
    const step=()=>{const p=Math.min(1,(performance.now()-t0)/DUR);bar.style.width=(p*100)+'%';if(p>=1){close();opts.onOk&&opts.onOk()}else raf=requestAnimationFrame(step)};
    const start=e=>{e.preventDefault();t0=performance.now();raf=requestAnimationFrame(step)};
    const cancel=()=>{cancelAnimationFrame(raf);bar.style.width='0'};
    h.addEventListener('pointerdown',start);['pointerup','pointerleave','pointercancel'].forEach(n=>h.addEventListener(n,cancel));
    h.addEventListener('keydown',e=>{if((e.key===' '||e.key==='Enter')&&!t0)start(e)});
    h.addEventListener('keyup',e=>{if(e.key===' '||e.key==='Enter'){t0=0;cancel()}});
  }
  document.body.appendChild(v);
  (v.querySelector('[data-hold]')||v.querySelector('[data-ok]')).focus();
}

/* ---------- gráficas SVG (mismo estilo que los wireframes) ---------- */
const FONT='font-family="Segoe UI, Inter, Arial" font-size="11"';
function tiempo(iso){return new Date(iso).getTime()}
function etiquetaHora(ms,rango){const d=new Date(ms);if(rango==='24h')return d.toTimeString().slice(0,5);return d.toLocaleDateString('en-US',{month:'short',day:'numeric'})}

/* Nivel de un tanque: línea + límites 20/90 % + eventos */
function levelChart(h,lim,rango,W=600){
  W=Math.max(320,Math.round(W));const H=170,L=34,R=W-12,T=16,B=H-24;
  if(!h||!h.points||h.points.length<2) return `<div class="empty">Not enough readings yet for this range.</div>`;
  const t0=tiempo(h.from),t1=tiempo(h.to),cap=h.cap||4;
  const X=t=>L+(R-L)*(t-t0)/(t1-t0), Y=v=>B-(B-T)*(v/cap);
  const pts=h.points.map(p=>`${X(tiempo(p.t)).toFixed(1)},${Y(p.v).toFixed(1)}`).join(' ');
  const yMax=Y(cap*lim.tank_max/100),yMin=Y(cap*lim.tank_min/100);
  const last=h.points[h.points.length-1];
  const ev=(h.events||[]).slice(-6).map(e=>{const x=X(tiempo(e.t));const col=e.kind==='leak'?'#B07300':'#4B5160';
    return `<path d="M${x.toFixed(1)} ${T}V${B}" stroke="${col}" stroke-opacity=".25" stroke-dasharray="2 3"/><text x="${Math.min(R-4,Math.max(L+4,x)).toFixed(1)}" y="${T-4}" fill="${col}" text-anchor="middle" ${e.kind==='leak'?'font-weight="600"':''}>${esc(e.label)}</text>`}).join('');
  const ticks=[0,.5,1].map(f=>{const t=t0+(t1-t0)*f;return `<text x="${X(t).toFixed(1)}" y="${H-6}" fill="#857C6A" text-anchor="${f===0?'start':f===1?'end':'middle'}">${f===1?'now':etiquetaHora(t,rango)}</text>`}).join('');
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}" ${FONT} role="img" aria-label="Level history">
    <g stroke="#CBBFA6" stroke-dasharray="3 3"><path d="M${L} ${yMax}H${R}"/><path d="M${L} ${yMin}H${R}"/></g>
    <text x="${L+2}" y="${yMax-4}" fill="#857C6A">${lim.tank_max}% max</text><text x="${L+2}" y="${yMin-4}" fill="#857C6A">${lim.tank_min}% min</text>
    <g fill="#857C6A" text-anchor="end"><text x="${L-6}" y="${Y(cap)+4}">${cap} L</text><text x="${L-6}" y="${B+4}">0</text></g>
    ${ev}<polyline fill="none" stroke="#2961B1" stroke-width="2.2" stroke-linejoin="round" points="${pts}"/>
    <circle cx="${X(tiempo(last.t)).toFixed(1)}" cy="${Y(last.v).toFixed(1)}" r="3.4" fill="#2961B1"/>${ticks}</svg>`;
}

/* pH o turbidez con banda de rango aceptado */
function qualityChart(q,v,lim,W=600){
  W=Math.max(300,Math.round(W));const H=170,L=34,R=W-12,T=12,B=H-24;
  const pts=(q&&q.points||[]).filter(p=>p.a!=null||p.b!=null);
  if(pts.length<2) return `<div class="empty">Not enough readings yet.</div>`;
  const t0=tiempo(q.from),t1=tiempo(q.to);
  const lo=v==='ph'?5.5:0, hi=v==='ph'?9.5:Math.max(lim.ntu_max*2.2,...pts.map(p=>Math.max(p.a||0,p.b||0)))+0.5;
  const X=t=>L+(R-L)*(t-t0)/(t1-t0), Y=x=>B-(B-T)*((x-lo)/(hi-lo));
  const bandA=v==='ph'?lim.ph_max:lim.ntu_max, bandB=v==='ph'?lim.ph_min:0;
  const line=k=>pts.filter(p=>p[k]!=null).map(p=>`${X(tiempo(p.t)).toFixed(1)},${Y(Math.max(lo,Math.min(hi,p[k]))).toFixed(1)}`).join(' ');
  const fuera=pts.filter(p=>p.a!=null&&(v==='ph'?(p.a<lim.ph_min||p.a>lim.ph_max):p.a>lim.ntu_max));
  const peor=fuera.length?fuera.reduce((m,p)=>Math.abs(p.a-(v==='ph'?7:0))>Math.abs(m.a-(v==='ph'?7:0))?p:m):null;
  const dias=[0,.25,.5,.75,1].map(f=>{const t=t0+(t1-t0)*f;return `<text x="${X(t).toFixed(1)}" y="${H-6}" text-anchor="middle">${f===1?'now':etiquetaHora(t,'7d')}</text>`}).join('');
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}" ${FONT} role="img" aria-label="${v==='ph'?'pH':'Turbidity'} history">
    <rect x="${L}" y="${Y(bandA).toFixed(1)}" width="${R-L}" height="${(Y(bandB)-Y(bandA)).toFixed(1)}" fill="#EEF3CC"/>
    <text x="${R-4}" y="${Y(bandA)+13}" fill="#5B8A1A" text-anchor="end">accepted range ${v==='ph'?`${lim.ph_min} – ${lim.ph_max}`:`≤ ${lim.ntu_max} NTU`}</text>
    <g fill="#857C6A" text-anchor="end"><text x="${L-6}" y="${Y(bandA)+4}">${bandA}</text><text x="${L-6}" y="${Y(bandB)+4}">${bandB}</text></g>
    ${pts.some(p=>p.b!=null)?`<polyline fill="none" stroke="${v==='ph'?'#64A8E5':'#B07300'}" stroke-width="1.8" stroke-dasharray="4 3" points="${line('b')}"/>`:''}
    <polyline fill="none" stroke="#2961B1" stroke-width="2.2" stroke-linejoin="round" points="${line('a')}"/>
    ${peor?`<circle cx="${X(tiempo(peor.t)).toFixed(1)}" cy="${Y(Math.max(lo,Math.min(hi,peor.a))).toFixed(1)}" r="4" fill="#D23F3F"/><text x="${Math.min(R-30,X(tiempo(peor.t))).toFixed(1)}" y="${Math.min(B-4,Y(Math.max(lo,Math.min(hi,peor.a)))+16).toFixed(1)}" text-anchor="middle" fill="#D23F3F" font-weight="600">${peor.a}${v==='ntu'?' NTU':''}</text>`:''}
    <g fill="#857C6A">${dias}</g></svg>`;
}

/* Barras apiladas de uso por fuente con promedio */
function usageChart(u,W=620){
  const bars=u.bars||[]; if(!bars.length) return '<div class="empty">No data.</div>';
  W=Math.max(300,Math.round(W));const H=230,L=40,R=W-10,T=22,B=H-26;
  const max=Math.max(0.5,...bars.map(b=>b.rain+b.service))*1.15;
  const Y=v=>B-(B-T)*v/max, slot=(R-L)/bars.length, bw=Math.min(40,slot*.58);
  const step=max>4?1:max>2?0.5:max>1?0.25:0.1;
  let grid='';for(let v=step;v<max;v+=step)grid+=`<path d="M${L} ${Y(v).toFixed(1)}H${R}" stroke="#F0EBE0"/><text x="${L-6}" y="${(Y(v)+4).toFixed(1)}" text-anchor="end" fill="#857C6A">${+v.toFixed(2)} L</text>`;
  const fin=[];let ini=null;
  bars.forEach((b,i)=>{if(b.weekend&&u.period!=='day'){if(ini===null)ini=i}else if(ini!==null){fin.push([ini,i-1]);ini=null}});if(ini!==null)fin.push([ini,bars.length-1]);
  const servicioFin=bars.filter(b=>b.weekend).reduce((s,b)=>s+b.service,0)/(bars.filter(b=>b.weekend).length||1);
  const servicioSem=bars.filter(b=>!b.weekend).reduce((s,b)=>s+b.service,0)/(bars.filter(b=>!b.weekend).length||1);
  const marca=u.period==='week'&&fin.length&&servicioFin>servicioSem*1.2;
  const rects=bars.map((b,i)=>{const x=L+slot*i+(slot-bw)/2;const yr=Y(b.rain),ys=Y(b.rain+b.service);
    return `<g data-bar="${i}" style="cursor:pointer"><rect x="${x-4}" y="${T}" width="${bw+8}" height="${B-T}" fill="transparent"/>
      <rect x="${x.toFixed(1)}" y="${yr.toFixed(1)}" width="${bw.toFixed(1)}" height="${(B-yr).toFixed(1)}" fill="#2961B1"/>
      <rect x="${x.toFixed(1)}" y="${ys.toFixed(1)}" width="${bw.toFixed(1)}" height="${(yr-ys).toFixed(1)}" fill="#64A8E5"/>
      ${(bars.length<=31&&(bars.length<=14||i%2===0))||u.period==='day'&&i%3===0?`<text x="${(x+bw/2).toFixed(1)}" y="${H-8}" text-anchor="middle" fill="#4B5160">${esc(b.label)}</text>`:''}</g>`}).join('');
  const avgY=Y(u.avg);
  const hl=marca?fin.map(([a,b])=>`<rect x="${(L+slot*a+2).toFixed(1)}" y="${T+8}" width="${(slot*(b-a+1)-4).toFixed(1)}" height="${(B-T-6).toFixed(1)}" fill="none" stroke="#B07300" stroke-dasharray="4 3" rx="6"/>`).join('')+`<text x="${(L+slot*(fin[0][0]+(fin[0][1]-fin[0][0]+1)/2)).toFixed(1)}" y="${T+2}" fill="#B07300" text-anchor="middle" font-weight="600">weekend: more service water</text>`:'';
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}" ${FONT} role="img" aria-label="Daily use by source">${grid}<path d="M${L} ${B}H${R}" stroke="#CBBFA6"/>
    ${rects}${u.avg>0?`<path d="M${L} ${avgY.toFixed(1)}H${R}" stroke="#9AA61A" stroke-dasharray="6 4" stroke-width="2"/><text x="${R-2}" y="${(avgY-5).toFixed(1)}" fill="#7C8712" text-anchor="end" font-weight="700">avg ${fx(u.avg,1)} L</text>`:''}${hl}</svg>`;
}

/* Diagrama de rutas del agua (pantalla Control), vivo con el estado */
function routesDiagram(st){
  const P=st.pumps,T=st.tanks,on=p=>P[p].state==='running';
  const pipe=(d,flow)=>`<path d="${d}" stroke="${flow?'#2961B1':'#CBBFA6'}" stroke-width="${flow?3:2}" ${flow?'':'stroke-dasharray="5 4"'} fill="none"/>`;
  const fill=(x,y,w,h,pct,col)=>{const fh=Math.max(0,(h-8)*(pct||0)/100);return `<rect x="${x+4}" y="${(y+h-4-fh).toFixed(1)}" width="${w-8}" height="${fh.toFixed(1)}" rx="5" fill="${col}" opacity=".85"/>`};
  const pump=(p,cx,cy)=>{const r=on(p),lk=P[p].state==='locked';
    return `<a href="#/control" data-pump="${p}"><circle cx="${cx}" cy="${cy}" r="16" fill="${r?'#2961B1':lk?'#FAF7F0':'#fff'}" stroke="${r?'#2961B1':'#A3967B'}" stroke-width="1.6"/><text x="${cx}" y="${cy+4}" text-anchor="middle" font-weight="700" fill="${r?'#fff':lk?'#857C6A':'#1F2A3A'}">${p.toUpperCase()}</text><text x="${cx}" y="${cy+32}" text-anchor="middle" font-size="11" fill="${r?'#2961B1':'#857C6A'}" font-weight="${r?700:400}">${r?'running':lk?'locked':'off'}</text></a>`};
  const tq=(t,x,y,w,label,col,inside)=>{const d=T[t];return `<a href="#/water/${t}"><rect x="${x}" y="${y}" width="${w}" height="76" rx="8" fill="#fff" stroke="#CBBFA6"/>${fill(x,y,w,76,d.pct,col)}<text x="${x+w/2}" y="${y+16}" text-anchor="middle" font-weight="700">${label}</text><text x="${x+w/2}" y="${y+(inside?52:32)}" text-anchor="middle" fill="${inside&&d.pct>45?'#fff':'#857C6A'}" font-size="11">${fx(d.l)} L · ${d.pct??'—'}%</text></a>`};
  /* Sin válvulas check: cada manguera termina en su propio pico, con espacio de aire sobre el embudo de la llave */
  const rain=on('p2'),svc=on('p3'),abierta=st.tap&&st.tap.open;
  const fbox=(id,x,y,f,show)=>`<rect x="${x}" y="${y}" width="30" height="18" rx="4" fill="#1F2A3A"/><text x="${x+15}" y="${y+13}" text-anchor="middle" fill="#fff" font-size="11" font-weight="700">${id}</text>${show&&f?`<text x="${x+15}" y="${y-6}" text-anchor="middle" font-size="11" fill="#2961B1" font-weight="600">${fx(f)} L/min</text>`:''}`;
  return `<svg viewBox="0 0 640 230" width="100%" style="max-height:260px" ${FONT.replace('11','12.5')} role="img" aria-label="Water routes">
    ${pipe('M40 0V24',false)}${pipe('M102 64H140',on('p1'))}${pipe('M172 64H200',on('p1'))}${pipe('M262 64H300',on('p1'))}
    ${pipe('M10 180H300',false)}${pipe('M382 64H418',rain)}${pipe('M450 64H490',rain)}${pipe('M520 64H572V90',rain)}
    ${pipe('M382 180H418',svc)}${pipe('M450 180H490',svc)}${pipe('M520 180H628V40H598V90',svc)}
    <g font-size="11" fill="#857C6A"><text x="46" y="14">rain from roof</text><text x="14" y="172">mains + float valve</text></g>
    ${tq('t2',0,26,102,'T2 · Rain','#2961B1',false)}${tq('t3',300,26,82,'T3 · Filtered','#2961B1',true)}${tq('t1',300,142,82,'T1 · Service','#64A8E5',true)}
    <rect x="200" y="46" width="62" height="36" rx="6" fill="#FAF7F0" stroke="#A3967B"/><text x="231" y="68" text-anchor="middle" font-weight="600">Filter</text>
    ${pump('p1',156,64)}${pump('p2',434,64)}${pump('p3',434,180)}
    ${fbox('F1',490,55,st.flow.f1,rain)}${fbox('F2',490,171,st.flow.f2,svc)}
    ${rain?'<path d="M572 92V100" stroke="#2961B1" stroke-width="2" stroke-dasharray="2 2"/>':''}${svc?'<path d="M598 92V100" stroke="#64A8E5" stroke-width="2" stroke-dasharray="2 2"/>':''}
    <path d="M560 100H610L598 110H572Z" fill="#FAF7F0" stroke="#A3967B"/>
    <text x="548" y="96" text-anchor="end" font-size="10" fill="#857C6A">air gap</text>
    <a href="#/control"><rect x="556" y="112" width="58" height="40" rx="8" fill="${abierta?'#2961B1':'#E6EFFA'}" stroke="#2961B1"/><text x="585" y="129" text-anchor="middle" font-weight="700" font-size="11" fill="${abierta?'#fff':'#1F2A3A'}">Garden</text><text x="585" y="143" text-anchor="middle" font-size="10.5" fill="${abierta?'#fff':'#4B5160'}">tap · ${abierta?'open':'closed'}</text></a>
    <text x="585" y="206" text-anchor="middle" font-size="10.5" fill="#857C6A">garden · toilet · laundry</text>
  </svg>`;
}
