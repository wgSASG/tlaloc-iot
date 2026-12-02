/* Apéndice B · Settings: tú decides qué puede hacer el sistema */
Pantallas.settings={
  nombre:'Settings', clase:'g-set',
  titulo:()=>'Settings', sub:()=>'You decide what the system may do',
  a:null, codigo:null,

  montar(el){
    this.a=null;this.codigo=null;
    el.innerHTML='<div class="empty full">Loading…</div>';
    el.addEventListener('click',e=>{
      const b=e.target.closest('[data-s]');if(!b)return;
      const [k,v]=b.dataset.s.split(':');
      if(k==='mode'&&v!==this.a.mode)sheet({title:`Switch to ${v[0].toUpperCase()+v.slice(1)} mode?`,body:Pantallas.control.MODOS[v],ok:'Switch mode',onOk:()=>accion('/api/settings',{mode:v},()=>this.cargar())});
      if(k==='prio'){const p=this.a.priority==='t3,t1'?'t1,t3':'t3,t1';accion('/api/settings',{priority:p},()=>this.cargar())}
      if(k==='code')API.post('/api/telegram/code').then(r=>{if(r.ok){this.codigo=r;this.pintar()}else toast(r.msg,true)});
      if(k==='unlink')accion('/api/telegram/unlink',null,()=>this.cargar());
    });
    el.addEventListener('submit',e=>{
      e.preventDefault();const f=new FormData(e.target);const d=Object.fromEntries(f.entries());
      if(e.target.id==='s-notif')d.notify_app=e.target.notify_app.checked?'1':'0';
      accion('/api/settings',d,()=>this.cargar());
    });
    this.cargar();
  },
  async cargar(){try{this.a=await API.get('/api/settings')}catch(e){}this.pintar()},
  actualizar(){},

  pintar(){
    const a=this.a,el=document.getElementById('content');if(!a||!el)return;
    const modo=(k,t,d)=>`<button class="li" data-s="mode:${k}" style="width:100%;border:0;border-bottom:1px solid var(--line2);background:none;text-align:left"><span class="radio${a.mode===k?' on':''}"></span><div class="grow"><div class="s b">${t}</div><div class="xs mut">${d}</div></div>${a.mode===k?chipH('info','Current'):''}</button>`;
    const num=(n,v,suf='')=>`<input class="numin" name="${n}" value="${esc(v)}" inputmode="decimal" aria-label="${n}">${suf?`<span class="xs mut">${suf}</span>`:''}`;
    const prio=a.priority==='t3,t1'?[['Filtered rain (T3)','rn'],['Service water (T1)','sv']]:[['Service water (T1)','sv'],['Filtered rain (T3)','rn']];
    const tg=a.telegram||{};
    el.innerHTML=`
      <div class="card full">
        <h4>What may Tlaloc do on its own?</h4>
        ${modo('manual','Only suggest','You start every action (Manual)')}
        ${modo('assisted','Ask before acting (Assisted)','Requests appear in Control, app and chat')}
        ${modo('automatic','Run my rules automatically','Your rules run on their own; safety limits stay fixed')}
        <div class="xs mut" style="margin-top:6px">${ic('lock','s')} Safety rules (dry run, overflow, one source at a time) are always on.</div>
      </div>
      <div class="card">
        <h4>Use priority</h4>
        ${prio.map(([l,k],i)=>`<div class="li"><b class="s">${i+1}</b><span class="sw" style="background:var(--${k==='rn'?'brand':'svc'})"></span><span class="s grow">${l}</span></div>`).join('')}
        <button class="btn gh s" data-s="prio">${ic('up','s')}${ic('down','s')} Swap order</button>
        <div class="xs mut">Used by the automatic rule and by "Supply water".</div>
      </div>
      <form class="card" id="s-lim">
        <h4>Thresholds</h4>
        <div class="row s" style="margin:4px 0"><span class="grow">Tank min / max</span>${num('tank_min',a.tank_min)}${num('tank_max',a.tank_max,'%')}</div>
        <div class="row s" style="margin:4px 0"><span class="grow">pH range</span>${num('ph_min',a.ph_min)}${num('ph_max',a.ph_max)}</div>
        <div class="row s" style="margin:4px 0"><span class="grow">Turbidity max</span>${num('ntu_max',a.ntu_max,'NTU')}</div>
        <div class="row" style="margin-top:8px"><button class="btn p">Save thresholds</button><span class="xs mut">Min / max are also sent to the ESP32.</span></div>
      </form>
      <form class="card" id="s-goal">
        <h4>Weekly goals</h4>
        <div class="row s" style="margin:4px 0"><span class="grow">Use at least … rain</span>${num('goal_rain_pct',a.goal_rain_pct,'%')}</div>
        <div class="row s" style="margin:4px 0"><span class="grow">Service water at most</span>${num('goal_service_l',a.goal_service_l,'L')}</div>
        <div class="row" style="margin-top:8px"><button class="btn p">Save goals</button></div>
      </form>
      <div class="card">
        <h4>Home &amp; tanks</h4>
        <div class="li"><span class="s grow">T1 Service · T2 Rain · T3 Filtered</span><b class="s">3 × ${fx(a.tank_cap||2.26)} L</b></div>
        <div class="li"><span class="s grow">Data</span><span class="xs mut" style="text-align:right">${esc(a.db)}</span></div>
        <div class="xs mut" style="margin-top:4px">Tank sizes are set in servidor/config.py.</div>
      </div>
      <form class="card full" id="s-notif">
        <h4>Notifications</h4>
        <label class="li"><span class="s grow">In-app alerts</span><input type="checkbox" name="notify_app" ${a.notify_app==='1'?'checked':''}></label>
        <div class="li wrap"><span class="s grow">Telegram${tg.bot?' · @'+esc(tg.bot):''}</span>
          ${!tg.enabled?`${tagH('f','Bot off')}<span class="xs mut">Add the token in servidor/config.py</span>`
          :tg.linked&&tg.linked.length?`${chipH('ok','Connected')}<span class="xs mut">${tg.linked.map(esc).join(', ')}</span><button type="button" class="btn gh xs" data-s="unlink">Unlink</button>`
          :`${chipH('nt','Not linked')}<button type="button" class="btn xs" data-s="code">Link Telegram</button>`}</div>
        ${this.codigo?`<div class="li wrap" style="background:var(--brand-s);border-radius:8px;padding:10px"><div class="grow s">In Telegram, open <b>@${esc(this.codigo.bot)}</b> and send:</div><span class="code">/link ${esc(this.codigo.code)}</span><span class="xs mut">valid 10 min</span></div>`:''}
        <div class="li"><span class="s grow">WhatsApp</span>${tagH('f','Future stage')}<button type="button" class="btn xs" disabled>Connect</button></div>
        <div class="li wrap"><span class="s grow">Quiet hours (safety alerts still arrive)</span><input class="numin" name="quiet_from" value="${esc(a.quiet_from)}" aria-label="Quiet from" style="width:70px">–<input class="numin" name="quiet_to" value="${esc(a.quiet_to)}" aria-label="Quiet to" style="width:70px"></div>
        <div class="row" style="margin-top:8px"><button class="btn p">Save notifications</button></div>
      </form>`;
  }
};
