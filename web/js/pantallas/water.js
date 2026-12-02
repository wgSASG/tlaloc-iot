/* Pantalla 2 · Water & Quality: cada tanque en detalle y la calidad en palabras simples */
Pantallas.water={
  nombre:'Water & Quality', clase:'g-water',
  titulo:()=>'Water & Quality', sub:()=>'Tanks, measurements and treatment',
  t:'t2', rango:'24h', qv:'ph', hist:null, cal:null, log:null, tiempos:{},

  INFO:{t1:['faucet','First choice when rain is not available · mains with float valve'],t2:['rain','First stop for rainwater · before filter'],t3:['filter','Filtered rain · evaluated before use']},

  montar(el,r){
    this.t=['t1','t2','t3'].includes(r.args[0])?r.args[0]:'t2';
    this.hist=this.cal=this.log=null;this.tiempos={};
    el.innerHTML=`<div class="card map" id="w-map"></div>
      <div class="card sel" id="w-sel"></div>
      <div class="card" id="w-eval"></div>
      <div class="card" id="w-q"></div>
      <div class="card logc" id="w-log"></div>`;
    el.addEventListener('click',e=>{
      const b=e.target.closest('[data-w]');if(!b)return;
      const [k,v]=b.dataset.w.split(':');
      if(k==='t'){App.ir('water/'+v);return}
      if(k==='r'){this.rango=v;this.hist=null;this.cargar(true)}
      if(k==='q'){this.qv=v;this.cal=null;this.cargar(true)}
      this.actualizar(App.st);
    });
    this.cargar(true);
  },
  cambiar(r){this.t=['t1','t2','t3'].includes(r.args[0])?r.args[0]:this.t;this.hist=null;this.cargar(true);App.st&&this.actualizar(App.st)},

  async cargar(forzar){
    const ahora=Date.now(),viejo=(k,ms)=>forzar||!this.tiempos[k]||ahora-this.tiempos[k]>ms;
    const tareas=[];
    if(viejo('h',30000)){this.tiempos.h=ahora;tareas.push(API.get(`/api/history/${this.t}?range=${this.rango}`).then(d=>this.hist=d))}
    if(viejo('q',60000)){this.tiempos.q=ahora;tareas.push(API.get(`/api/quality?var=${this.qv}&range=7d`).then(d=>this.cal=d))}
    if(viejo('l',15000)){this.tiempos.l=ahora;tareas.push(API.get('/api/log').then(d=>this.log=d))}
    if(tareas.length){try{await Promise.all(tareas)}catch(e){} if(App.st)this.pintarGraficas(App.st)}
  },

  actualizar(st){
    this.cargar(false);
    const T=st.tanks,lim=st.limits,ev=st.evaluation;
    const caja=(id,extra)=>{const d=T[id];return `<button class="mapt${this.t===id?' on':''}" data-w="t:${id}"><div class="row">${tank(d.pct,d.kind,22,36)}<div class="grow"><div class="s b">${id.toUpperCase()} · ${esc(d.name)}</div><div class="xs mut">${fx(d.l)} L · ${d.pct??'—'}%</div>${extra||''}</div></div></button>`};
    const bomba=(p,txt)=>`<a class="xs mut row" href="#/control" style="padding-left:6px">${ic('pump','s',st.pumps[p].state==='running'?'var(--brand)':'')}${txt}${st.pumps[p].state==='running'?' <b style="color:var(--brand)">· running</b>':''}</a>`;
    document.getElementById('w-map').innerHTML=`<h4>Your system</h4>
      <div class="xs mut row">${ic('rain','s')}Rain from roof</div>${caja('t2')}${bomba('p1','P1 + filter ↓')}
      ${caja('t3','<div class="xs" style="color:var(--brand);font-weight:600">pH sensor + simulated turbidity</div>')}${bomba('p2','P2 → garden tap')}
      <div class="hr"></div><div class="xs mut row">${ic('faucet','s')}Mains (float valve)</div>${caja('t1',`<div class="xs" style="color:var(--svc);font-weight:600">pH sensor · turbidity ${tagH('s')}</div>`)}${bomba('p3','P3 → garden tap')}
      <div style="flex:1;min-height:10px"></div>
      <div class="xs b mut" style="letter-spacing:.08em;text-transform:uppercase">Evaluation states</div>
      <div class="col" style="gap:4px">${chipH('nt','Pending evaluation')}${chipH('ok','Meets set criteria')}${chipH('warn','Needs extra treatment')}${chipH('bad','Out of range')}${chipH('nd','Not enough data')}</div>`;
    const d=T[this.t],[icono,desc]=this.INFO[this.t];
    document.getElementById('w-sel').innerHTML=`
      <div class="col left" style="width:250px;gap:7px;flex:none">
        <div class="row">${ic(icono,'l',d.kind==='sv'?'var(--svc)':'var(--brand)')}<div><div class="b" style="font-size:15px">${this.t.toUpperCase()} · ${esc(d.name)}</div><div class="xs mut">${desc}</div></div></div>
        <div class="row" style="gap:14px;align-items:flex-end;margin-top:4px">${tank(d.pct,d.kind,58,104,lim)}
          <div class="col" style="gap:4px"><div class="mid">${fx(d.l)} <span class="unit">/ ${fx(d.cap)} L</span></div>${tagH('c')}<div class="s mut">${d.pct??'—'}% full</div>${chipH(d.status_kind,d.status)}</div></div>
      </div>
      <div class="grow col" style="gap:4px">
        <div class="row wrap"><h4 style="margin:0">Level · last ${this.rango.replace('h',' h').replace('d',' d')}</h4><span class="right seg">${['24h','7d','30d'].map(r=>`<button data-w="r:${r}" class="${this.rango===r?'on':''}">${r.replace('h',' h').replace('d',' d')}</button>`).join('')}</span></div>
        <div id="w-chart"></div>
        <div class="row xs mut wrap">${tagH('m')}HC-SR04 distance ${fx(d.cm)} cm → level · last reading ${st.esp32.last||'—'}
          <button class="btn gh xs right" data-ask="What's in each tank?">${lalo('ok',14)} Ask Lalo about this</button></div>
      </div>`;
    const reglaPh=ev.ph!=null&&ev.ph>=lim.ph_min&&ev.ph<=lim.ph_max, reglaN=ev.ntu!=null&&ev.ntu<=lim.ntu_max;
    const okIc=b=>b?ic('check','','var(--ok)'):ic('x','','var(--bad)');
    document.getElementById('w-eval').innerHTML=`<h4>Last evaluation · T3 ${chipH(ev.kind,ev.label)}</h4>
      ${ev.ph!=null?`<div class="li">${okIc(reglaPh)}<span class="grow s">pH <b>${fx(ev.ph)}</b> · rule ${lim.ph_min} – ${lim.ph_max}</span></div>
      <div class="li">${okIc(reglaN)}<span class="grow s">Turbidity <b>${fx(ev.ntu)} NTU</b> · rule ≤ ${lim.ntu_max} NTU</span></div>`
      :`<div class="li">${ic('info','','var(--mut)')}<span class="grow s">${ev.state==='pending'?'A new batch arrived. It is evaluated after the water settles.':'Not enough readings from the T3 sensors yet.'}</span></div>`}
      <div class="li">${ic('clock','','var(--mut)')}<span class="grow s">${ev.when?`Checked ${ev.when.toLowerCase()} in T3, after filtering`:'Not checked yet'}</span></div>
      <div class="s" style="margin:8px 0 4px">Approved for: <b>${ev.uses.length?ev.uses.join(' · '):'— (P2 locked, service water is used)'}</b></div>
      <div class="xs mut" style="margin-bottom:8px">Each new filtered batch is evaluated in T3 before use.</div>
      <div class="disclaim">${ic('alert','s')}<span><b>For non-drinking uses.</b> Approved by pH and turbidity criteria.</span></div>`;
    document.getElementById('w-q').innerHTML=`<div class="row" style="margin-bottom:4px"><div class="tabs grow">${[['ph','pH'],['ntu','Turbidity']].map(([k,l])=>`<button data-w="q:${k}" class="${this.qv===k?'on':''}">${l}</button>`).join('')}</div>${tagH(this.qv==='ph'?'m':'s')}</div>
      <div id="w-qchart"></div>
      <div class="row xs wrap"><span class="sw" style="background:var(--brand)"></span>Filtered rain (T3)${this.qv==='ph'?'<span class="sw" style="background:var(--svc);margin-left:8px"></span>Service (T1)':`<span class="sw" style="background:#B07300;margin-left:8px"></span>Service (T1)`}</div>
      ${this.qv==='ntu'?`<div class="xs mut" style="margin-top:4px">Turbidity is simulated in both tanks: each one has a potentiometer (0–20 NTU) instead of a real sensor. The T3 value still drives the batch evaluation${st.quality.ntu_t3!=null?` · now T3 ${fx(st.quality.ntu_t3)} NTU`:''}${st.quality.ntu_t1!=null?` · T1 ${fx(st.quality.ntu_t1)} NTU`:''}.</div>`:''}
      <div class="xs mut" style="margin-top:6px;line-height:1.45">${ic('info','s')} ${this.qv==='ph'?'<b>What is pH?</b> How acidic or basic water is; 7 is neutral. Rain is often slightly acidic.':'<b>What is turbidity?</b> How cloudy the water is, in NTU. Lower is clearer; after a storm it goes up.'}</div>`;
    this.pintarGraficas(st);
  },

  redibujar(){App.st&&this.pintarGraficas(App.st)},
  pintarGraficas(st){
    const c=document.getElementById('w-chart');if(c)c.innerHTML=this.hist?levelChart(this.hist,st.limits,this.rango,c.clientWidth):'<div class="empty">Loading…</div>';
    const q=document.getElementById('w-qchart');if(q)q.innerHTML=this.cal?qualityChart(this.cal,this.qv,st.limits,q.clientWidth):'<div class="empty">Loading…</div>';
    const l=document.getElementById('w-log');
    if(l)l.innerHTML=`<h4>Treatment log ${tagH('f','Filter maintenance · Future stage')}</h4>
      ${this.log&&this.log.length?`<table class="t"><tr><th style="width:120px">When</th><th>Event</th><th style="width:150px" class="hide-m">Source</th></tr>
      ${this.log.map(e=>`<tr><td>${esc(e.when)}</td><td>${esc(e.event)}</td><td class="hide-m">${esc(e.source)}</td></tr>`).join('')}</table>`
      :'<div class="empty">No transfers or evaluations yet.</div>'}`;
  }
};
