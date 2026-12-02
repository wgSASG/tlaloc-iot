/* Pantalla 1 · Home / Dashboard: "¿Cómo está nuestra agua ahora?" en ~5 segundos */
Pantallas.home={
  nombre:'Home', clase:'g-home',
  titulo:()=>saludo(), sub:()=>fechaLarga()+' · Here is your water today',
  oculta:false,

  montar(el){
    el.innerHTML=`<div id="h-cards" style="display:contents"></div>
      <form class="card ask" id="h-ask">${lalo('ok',28)}
        <input class="input grow" name="q" style="border:0;padding:4px" placeholder="Ask Lalo anything about your water…" aria-label="Ask Lalo" autocomplete="off">
        <button type="button" class="sugg hide-m" data-ask="How much water do we have?">How much water do we have?</button>
        <button type="button" class="sugg hide-m" data-ask="Why did P1 run so often?">Why did P1 run so often?</button>
        <button class="btn p" aria-label="Send">${ic('send','s')}</button></form>`;
    el.querySelector('#h-ask').addEventListener('submit',e=>{e.preventDefault();const q=e.target.q.value.trim();App.ir('lalo',q?{q}:null)});
    el.addEventListener('click',e=>{
      const b=e.target.closest('[data-h]');if(!b)return;
      if(b.dataset.h==='dismiss'){this.oculta=App.st.suggestion.title;this.actualizar(App.st)}
    });
  },

  actualizar(st){
    const t=st.totals,T=st.tanks,q=st.quality,lim=st.limits;
    const hay=t.available>0, pr=hay?Math.round(t.rain/t.available*100):0, ps=hay?100-pr:0;
    const vs=t.service_vs_last;
    const tcard=(id,icon,label)=>{const d=T[id];return `<a class="card click tcard" href="#/water/${id}">
      <h4>${ic(icon,'s')}${id.toUpperCase()} · ${esc(d.name)}</h4>
      <div class="row" style="gap:14px;align-items:flex-end">${tank(d.pct,d.kind,46,92,lim)}
        <div class="col" style="gap:4px"><div class="mid">${fx(d.l)} <span class="unit">/ ${fx(d.cap)} L</span></div>
        <div class="s mut">${d.pct??'—'}% full</div>${chipH(d.status_kind,d.status)}<div class="xs mut">${esc(d.key)}</div></div></div></a>`};
    const s=st.suggestion;const verSug=this.oculta!==s.title;
    const sinEsp=!st.demo&&!st.esp32.online;
    const est=sinEsp?(st.esp32.last?'ESP32 disconnected':'Waiting for the ESP32'):st.running.length?`${st.running.join(' + ')} running`:'System running';
    const pend=sinEsp?(st.esp32.last?`Last reading ${st.esp32.last} · check power and Wi-Fi`:'No readings yet · check Wi-Fi and server IP'):st.alerts.count?`${st.alerts.count} thing${st.alerts.count>1?'s':''} to check · see alerts`:'Everything within limits';
    const qrow=(l,v,ok)=>`<div class="li"><span class="grow s">${l}</span><b class="s">${v}</b>${ok?chipH(ok==='ok'?'ok':'bad',ok==='ok'?'OK':'Out'):chipH('nd','—')}</div>`;
    document.getElementById('h-cards').innerHTML=`
      <div class="card avail">
        <div class="grow">
          <h4>${ic('drop','s')}Available water ${tagH('c')}</h4>
          <div class="row wrap" style="align-items:baseline;gap:10px"><span class="big">${fx(t.available)} L</span><span class="unit">of ${fx(t.cap)} L capacity · ${t.pct}%</span></div>
          <div class="bar" style="margin:12px 0 6px"><div class="rn" style="width:${pr}%"></div><div class="sv" style="width:${ps}%"></div></div>
          <div class="row s wrap"><span class="sw" style="background:var(--brand)"></span>Rain ${fx(t.rain)} L (${pr}%)<span class="sw" style="background:var(--svc);margin-left:14px"></span>Service ${fx(t.service)} L (${ps}%)</div>
        </div>
        <div class="vsep" style="width:1px;background:var(--line2)"></div>
        <div class="col side2" style="width:240px;gap:8px;justify-content:center">
          <div class="row"><span class="s mut grow">Ready to use now</span><b>${fx(t.ready)} L</b></div>
          <div class="row"><span class="s mut grow">Waiting for filtering (T2)</span><b>${fx(t.waiting)} L</b></div>
          <div class="hr" style="margin:2px 0"></div>
          <div class="row">${ic('leaf','s','var(--ok)')}<span class="s grow">Rain used this week</span><b>${fx(t.rain_week)} L</b></div>
          <div class="row"><span class="s mut grow">Service water vs last week</span><b style="color:${vs==null?'var(--mut)':vs<=0?'var(--ok)':'var(--warn)'}">${vs==null?'—':(vs>0?'+':'−')+Math.abs(vs)+'%'}</b></div>
        </div>
      </div>
      <a class="card click" href="#/alerts" style="display:flex;gap:12px;align-items:center">
        ${lalo(laloMood(st),64)}
        <div class="col" style="gap:5px">
          <div class="b" style="font-size:14.5px">${esc(est)}</div>
          <div class="s mut">${pend}</div>
          <div class="row wrap" style="gap:5px">${st.demo?chipH('warn','Demo data'):st.esp32.online?chipH('ok','ESP32 online'):chipH('bad','ESP32 offline')}${chipH('info',st.mode[0].toUpperCase()+st.mode.slice(1)+' mode')}</div>
        </div></a>
      ${tcard('t1','faucet')}${tcard('t2','rain')}${tcard('t3','filter')}
      ${verSug?`<div class="card lalocard">
        <h4 style="color:var(--brand)">${lalo('ok',20)}Lalo suggests</h4>
        <div class="b" style="font-size:14px;margin-bottom:4px">${esc(s.title)}</div>
        <div class="s" style="color:var(--ink2);line-height:1.45">${esc(s.text)}</div>
        <div class="xs mut" style="margin:6px 0 10px">${esc(s.based)}</div>
        <div class="row wrap">${s.request?`<a class="btn p" href="#/control">Review &amp; authorize</a>`:s.alert?`<a class="btn p" href="#/alerts">Review</a>`:s.title.startsWith('Move')?`<a class="btn p" href="#/control">Go to Control</a>`:''}
          <button class="btn" data-ask="${esc(s.q)}">Why?</button><button class="btn gh" data-h="dismiss">Dismiss</button></div>
      </div>`:`<div class="card lalocard row" style="gap:10px">${lalo('ok',28)}<div class="s mut grow">Suggestion dismissed. Lalo will tell you when something changes.</div></div>`}
      <a class="card click" href="#/water/t3">
        <h4>Water quality ${tagH('m')}</h4>
        ${qrow('T3 filtered · pH',fx(q.ph_t3),q.ph_t3_ok)}${qrow(`T3 filtered · turbidity ${tagH('s')}`,q.ntu_t3==null?'—':fx(q.ntu_t3)+' NTU',q.ntu_t3_ok)}${qrow('T1 service · pH',fx(q.ph_t1),q.ph_t1_ok)}${q.ntu_t1!=null?qrow(`T1 service · turbidity ${tagH('s')}`,fx(q.ntu_t1)+' NTU',q.ntu_t1_ok):''}
        <div class="xs mut" style="margin-top:6px">${st.evaluation.time?`Checked at ${st.evaluation.time} · `:''}${st.evaluation.uses.length?'irrigation, toilet, cleaning':esc(st.evaluation.label)}</div>
      </a>
      <div class="card">
        <h4>Alerts ${st.alerts.count?chipH('bad',String(st.alerts.count)):chipH('ok','0')}</h4>
        ${st.alerts.top.length?st.alerts.top.map(a=>`<a class="li top" href="#/alerts">${a.kind==='suggestion'?lalo('ok',18):ic(a.priority==='high'?'alert':'info','',a.priority==='high'?'var(--warn)':'var(--brand)')}
          <div class="grow"><div class="s b">${esc(a.title)}</div><div class="xs mut">${esc(a.what||a.detail||'')}</div>
          ${a.tag==='suspected'?'<span class="tag e" style="margin-top:3px">Suspected · Lalo</span>':a.source==='control'?'<div class="xs mut">Control system</div>':''}</div></a>`).join('')
          :'<div class="empty">No active alerts. Everything is within limits.</div>'}
        <a class="btn gh s" href="#/alerts">Open alert center ›</a>
      </div>`;
  }
};
