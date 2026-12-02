/* Pantalla 4 · Control: rutas del agua, la llave del jardín, las llaves de la casa, las 3 bombas y el modo */
Pantallas.control={
  nombre:'Control', clase:'g-ctrl',
  titulo:()=>'Control', sub:()=>'Pumps, garden tap and operating mode',
  MODOS:{automatic:'<b>Automatic:</b> your rules run on their own. Safety rules always apply.',
         assisted:'<b>Assisted:</b> Tlaloc suggests actions and waits for your OK. Safety rules always apply.',
         manual:'<b>Manual:</b> you choose the tap source and start each pump. Safety rules always apply.'},
  QUE:{p1:'Moves rain from T2 through the filter to T3.',p2:'Sends filtered rain from T3 to the garden tap.',p3:'Sends service water from T1 to the garden tap.'},
  SRC:{p2:'Filtered rain',p3:'Service water'},

  montar(el){
    el.innerHTML=`<div class="card modec" id="c-mode"></div>
      <div class="card" id="c-routes"></div>
      <div class="card lalocard" id="c-tap"></div>
      <div class="card" id="c-house"></div>
      <div class="card" id="c-req"></div>
      <div class="pumps" id="c-pumps"></div>`;
    el.addEventListener('click',e=>{
      const b=e.target.closest('[data-c]');if(!b||b.disabled)return;
      const [k,v]=b.dataset.c.split(':');const st=App.st;
      if(k==='mode'&&v!==st.mode)sheet({title:`Switch to ${v[0].toUpperCase()+v.slice(1)} mode?`,body:this.MODOS[v],ok:'Switch mode',onOk:()=>accion('/api/mode',{mode:v})});
      if(k==='stopall')accion('/api/pumps/stop_all');
      if(k==='stop')accion(`/api/pumps/${v}/stop`);
      if(k==='start')this.confirmarArranque(v);
      if(k==='auth')accion(`/api/requests/${v}/authorize`);
      if(k==='decline')accion(`/api/requests/${v}/decline`);
      if(k==='tap')accion('/api/tap/toggle');
      if(k==='manual')accion('/api/tap/manual',{source:v});
      if(k==='accept')accion('/api/tap/accept',{source:v});
      if(k==='clear')accion('/api/tap/clear');
    });
  },

  confirmarArranque(p){
    const st=App.st,d=st.pumps[p],t={p1:'t2',p2:'t3',p3:'t1'}[p],T=st.tanks[t],lim=st.limits;
    const otra=p==='p2'?'P3':p==='p3'?'P2':null;
    sheet({title:`Start ${d.name}?`,hold:true,ok:'Hold to start',
      body:`${this.QUE[p]} ${t.toUpperCase()} has ${fx(T.l)} L · ${T.pct}%.
        <div class="xs" style="line-height:1.7;color:var(--ink2);margin-top:8px">• Stops by itself if ${t.toUpperCase()} falls to ${lim.tank_min}%<br>
        ${p==='p1'?`• Stops when T3 reaches ${lim.tank_max}%<br>`:''}• Stops after 3 min max${otra?`<br>• ${otra} stays locked while ${p.toUpperCase()} runs`:''}</div>`,
      onOk:()=>accion(`/api/pumps/${p}/start`)});
  },

  /* La llave del jardín: tocarla o este botón la abren/cierran; el ESP32 decide la fuente según el modo */
  tarjetaLlave(st){
    const m=st.mode,tp=st.tap||{},on=st.esp32.online;
    const mm=s=>String(Math.floor(s/60)).padStart(2,'0')+':'+String(s%60).padStart(2,'0');
    const src=p=>p?`${this.SRC[p]} (${p.toUpperCase()})`:'—';
    const estado=tp.open?`<div class="mid" style="font-size:20px">Open · ${src(tp.open)}</div><div class="xs mut">${mm(tp.seconds||0)} min · closes by itself at 3 min</div>`
      :`<div class="mid" style="font-size:20px">Closed</div><div class="xs mut">Touch the tap in the model or use the button</div>`;
    const ruta=tp.route==null?'<span class="mut">ESP32 offline</span>':tp.route==='none'?'<b style="color:var(--bad)">no water</b>':`<b>${src(tp.route)}</b>`;
    const btn=`<button class="btn ${tp.open?'d':'p'}" data-c="tap" ${on?'':'disabled title="ESP32 offline"'}>${ic(tp.open?'stop':'faucet','s')}${tp.open?'Close tap':'Open tap'}</button>`;
    let modo='';
    if(m==='automatic')modo=`<div class="s" style="color:var(--ink2);line-height:1.45">${lalo('ok',18)} <b>Automatic rule:</b> if T3 ≥ ${st.limits.tank_min}% and the batch meets the criteria → filtered rain (P2), else → service water (P3). If the rain runs out with the tap open, it switches to service water.</div>`;
    if(m==='assisted'){
      const sug=tp.suggested;
      modo=tp.assist?`<div class="s" style="line-height:1.45">${lalo('ok',18)} You accepted <b>${src(tp.assist)}</b> for the tap · ${tp.assist_min} min left.</div>
          <div class="row wrap" style="margin-top:6px"><button class="btn gh" data-c="clear">Clear</button></div>`
        :`<div class="s" style="line-height:1.45">${lalo('thinking',18)} <b>Lalo suggests: ${sug?src(sug):'no source now'}.</b> <span style="color:var(--ink2)">${esc(tp.suggest_text||'')}</span></div>
          <div class="row wrap" style="margin-top:6px">${sug?`<button class="btn p" data-c="accept:${sug}">Use ${this.SRC[sug].toLowerCase()} for 10 min</button>`:''}
          ${sug==='p2'?`<button class="btn gh" data-c="accept:p3">Use service water instead</button>`:''}</div>
          <div class="xs mut" style="margin-top:4px">Until you accept a source, touching the tap gives no water.</div>`;
    }
    if(m==='manual'){
      const lk=st.pumps.p2.lock&&!st.pumps.p2.lock.startsWith('Blocked')?st.pumps.p2.lock:null;
      modo=`<div class="s b" style="margin-bottom:6px">Tap source</div>
        <span class="seg" role="radiogroup" aria-label="Tap source">${['p2','p3'].map(p=>`<button data-c="manual:${p}" class="${tp.manual===p?'on':''}" role="radio" aria-checked="${tp.manual===p}">${this.SRC[p]} · ${p.toUpperCase()}</button>`).join('')}</span>
        ${tp.manual==='p2'&&lk?`<div class="xs" style="color:var(--bad);margin-top:6px">${ic('lock','s')} Filtered rain is locked now: ${esc(lk)}</div>`:''}`;
    }
    const ult=tp.last?`<div class="xs ${tp.last.ok?'mut':''}" style="${tp.last.ok?'':'color:var(--bad)'}">Last: ${esc(tp.last.text)} · ${esc(tp.last.when)}</div>`:'';
    return `<h4 style="color:var(--brand)">${ic('faucet','s')}Garden tap ${tp.open?chipH('ok','Open'):chipH('nt','Closed')}</h4>
      <div class="row wrap" style="gap:14px;align-items:center">${estado?`<div class="grow">${estado}</div>`:''}${btn}</div>
      <div class="s" style="margin:8px 0">Water now: ${ruta} ${tagH('m','ESP32')}</div>
      <div class="hr"></div>${modo}
      ${ult?`<div class="hr"></div>${ult}`:''}`;
  },

  /* Plano de la maqueta: LEDs de cada llave (azul = servicio, verde = lluvia filtrada) */
  tarjetaCasa(st){
    const r=st.tap&&st.tap.route,verde=r==='p2';
    const AZ='#64A8E5',VE='#7FA81F';
    const led=(x,y,lbl,lluvia,real)=>{const c=lluvia&&verde?VE:AZ;
      return `<g><circle cx="${x}" cy="${y}" r="${real?9:7}" fill="${c}" stroke="${real?'#1F2A3A':'#fff'}" stroke-width="${real?2:1.5}"/>${real?`<circle cx="${x}" cy="${y}" r="13" fill="none" stroke="${c}" stroke-opacity=".45" stroke-width="2"/>`:''}
        <text x="${x}" y="${y+(real?26:20)}" text-anchor="middle" font-size="11" fill="#4B5160" ${real?'font-weight="700"':''}>${lbl}</text></g>`};
    return `<h4>House outlets ${tagH('c','Model')}</h4>
      <svg viewBox="0 0 330 220" width="100%" style="max-width:400px;display:block;margin:0 auto" ${FONT} role="img" aria-label="House outlets">
        <rect x="4" y="6" width="190" height="26" rx="4" fill="#E9F2D8" stroke="#B9CF8E"/><text x="12" y="23" fill="#4E6B1A" font-weight="600">Garden</text>
        <rect x="4" y="80" width="112" height="130" rx="4" fill="#EAF2FB" stroke="#B9D1EE"/><text x="10" y="96" fill="#2961B1" font-weight="600">Bathroom</text>
        <rect x="116" y="96" width="90" height="114" rx="4" fill="#F1EEE7" stroke="#CBBFA6"/><text x="122" y="112" fill="#4B5160" font-weight="600">Laundry</text>
        <rect x="206" y="96" width="118" height="114" rx="4" fill="#FBEBDD" stroke="#E6C3A3"/><text x="212" y="112" fill="#8A5A2B" font-weight="600">Kitchen</text>
        <rect x="206" y="6" width="118" height="90" rx="4" fill="#F4ECF6" stroke="#D8C6DD"/><text x="212" y="22" fill="#7A5A85" font-weight="600">Bedroom · no outlets</text>
        ${led(160,19,'Garden tap (real)',true,true)}
        ${led(34,128,'Toilet',true)}${led(84,128,'Sink',false)}${led(34,178,'Shower',false)}
        ${led(160,160,'Laundry',true)}${led(268,160,'Kitchen sink',false)}
      </svg>
      <div class="row wrap xs" style="gap:12px;margin-top:4px"><span class="row" style="gap:5px"><span class="sw" style="background:${AZ}"></span>Service water</span>
        <span class="row" style="gap:5px"><span class="sw" style="background:${VE}"></span>Filtered rain</span></div>
      <div class="xs mut" style="margin-top:6px;line-height:1.45">Same as the LEDs in the model. Toilet, garden and laundry turn green when the route is filtered rain; kitchen sink, bathroom sink and shower always use service water.</div>`;
  },

  actualizar(st){
    const m=st.mode;
    document.getElementById('c-mode').innerHTML=`<span class="seg" role="radiogroup" aria-label="Operating mode">${['automatic','assisted','manual'].map(x=>`<button data-c="mode:${x}" class="${m===x?'on':''}" role="radio" aria-checked="${m===x}">${x[0].toUpperCase()+x.slice(1)}</button>`).join('')}</span>
      <div class="s grow" style="color:var(--ink2)">${this.MODOS[m]}</div>
      <button class="btn dd" data-c="stopall">${ic('stop','s')}Stop all pumps</button>`;
    document.getElementById('c-routes').innerHTML=`<h4>Water routes <span class="row xs right" style="text-transform:none;letter-spacing:0;font-weight:500;gap:10px"><span><svg width="18" height="6"><path d="M0 3H18" stroke="#2961B1" stroke-width="3"/></svg> flowing</span><span><svg width="18" height="6"><path d="M0 3H18" stroke="#CBBFA6" stroke-width="2" stroke-dasharray="4 3"/></svg> idle</span></span></h4><div class="routes-wrap">${routesDiagram(st)}</div>`;
    document.getElementById('c-tap').innerHTML=this.tarjetaLlave(st);
    document.getElementById('c-house').innerHTML=this.tarjetaCasa(st);
    const r=st.request,sg=st.suggestion;
    document.getElementById('c-req').innerHTML=r&&m==='assisted'?`
      <h4 style="color:var(--brand)">${lalo('ok',20)}Waiting for your OK ${chipH('info','Assisted')}</h4>
      <div class="b" style="font-size:14px">${esc(r.title)}</div>
      <div class="s" style="color:var(--ink2);margin:5px 0;line-height:1.45">${esc(r.detail)}</div>
      <div class="xs mut" style="margin-bottom:8px">${esc(r.note)}</div>
      <div class="row wrap"><button class="btn p" data-c="auth:${r.id}" ${r.can?'':'disabled'}>Authorize</button><button class="btn" data-c="decline:${r.id}">Not now</button><button class="btn gh" data-ask="Why should we move rain from T2 to T3?">Ask why</button></div>`
    :`<h4 style="color:var(--brand)">${lalo(m==='automatic'?'ok':'thinking',20)}${m==='automatic'?'Filter transfers':'Lalo suggests'}</h4>
      <div class="b" style="font-size:14px">${esc(sg.title)}</div>
      <div class="s" style="color:var(--ink2);margin:5px 0;line-height:1.45">${esc(sg.text)}</div>
      <div class="xs mut">${m==='automatic'?'Transfers from T2 to T3 run by themselves.':m==='manual'?'Lalo still suggests, but does not send requests in Manual mode.':'Lalo will ask here before moving water.'}</div>`;
    const card=p=>{const d=st.pumps[p],run=d.state==='running',lk=d.state==='locked';
      const chip=run?chipH('ok','Running'):lk?`<span class="chip nt lk">${ic('lock','s')}Locked</span>`:chipH('nt','Off');
      const mm=String(Math.floor(d.seconds/60)).padStart(2,'0')+':'+String(d.seconds%60).padStart(2,'0');
      const linea=run?`<b>${d.flow!=null?fx(d.flow)+' L/min':'running'}</b> ${p==='p2'?tagH('m','F1'):p==='p3'?tagH('m','F2'):''} · ${mm} min`
        :d.lock?esc(d.lock):d.last&&d.last.time?`Ready · last run ${d.last.time}${d.last.l!=null?` (${fx(d.last.l)} L)`:''}`:'Ready';
      const nota=run?(p==='p1'?`Auto-stops at T3 ${st.limits.tank_max}%, T2 ${st.limits.tank_min}% or 3 min`:`Auto-stops at ${p==='p2'?'T3':'T1'} ${st.limits.tank_min}% or 3 min`)
        :m!=='manual'?'Manual start only in Manual mode':p==='p1'?'Moves rain to the filter':'Only one source at a time';
      const btn=run?`<button class="btn d" data-c="stop:${p}">${ic('stop','s')}Stop</button>`
        :`<button class="btn" data-c="start:${p}" ${m!=='manual'||d.lock?'disabled':''} title="${esc(m!=='manual'?'Manual start only in Manual mode':d.lock||'')}">${d.lock&&m==='manual'?ic('lock','s'):''}Start</button>`;
      return `<div class="card pumpc${run?' run':''}">
        <div class="row">${ic('pump','',run?'var(--brand)':lk?'var(--mut)':'')}<b class="grow" style="font-size:13.5px">${esc(d.name)}</b>${chip}</div>
        <div class="xs mut" style="margin:4px 0 8px">${esc(d.route)}</div>
        <div class="s">${linea}</div>
        <div class="xs mut" style="margin:4px 0">Today: ${d.today_runs} run${d.today_runs===1?'':'s'} · ${fx(d.today_l)} L ${p==='p1'?'moved':'supplied'}</div>
        <div class="xs mut" style="margin:4px 0 10px">${nota}</div>${btn}</div>`};
    document.getElementById('c-pumps').innerHTML=card('p1')+card('p2')+card('p3')+`<div class="card">
      <h4>${ic('lock','s')}Safety rules · always on</h4>
      <div class="xs" style="line-height:1.7;color:var(--ink2)">• Pump stops if its tank is below ${st.limits.tank_min}% (no dry run)<br>• P1 stops when T3 reaches ${st.limits.tank_max}% (no overflow)<br>• P2 and P3 never run together<br>• Max 3 min per run</div>
      <div class="xs mut" style="margin-top:6px">Built into the ESP32 firmware. The tap keeps working without the server.</div></div>`;
  }
};
