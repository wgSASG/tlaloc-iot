/* Pantalla 3 · Usage & Reports: cuánta agua usa la casa, de qué fuente, y conclusiones */
Pantallas.usage={
  nombre:'Usage & Reports', clase:'g-usage',
  titulo:()=>'Usage & Reports', sub:()=>'How your home uses water',
  tab:'usage', periodo:'week', offset:0, u:null, cargado:0, sel:null,

  montar(el,r){
    this.tab=r.args[0]==='reports'?'reports':'usage';this.u=null;this.sel=null;
    el.innerHTML=`<div class="bar1" id="u-bar"></div><div id="u-body" style="display:contents"></div>`;
    el.addEventListener('click',e=>{
      const b=e.target.closest('[data-u]');
      if(b){const [k,v]=b.dataset.u.split(':');
        if(k==='tab'){App.ir(v==='reports'?'usage/reports':'usage');return}
        if(k==='p'){this.periodo=v;this.offset=0}
        if(k==='o'){this.offset=Math.max(0,this.offset+(+v))}
        if(k==='print'){window.print();return}
        this.sel=null;this.u=null;this.cargar();this.pintar();return}
      const g=e.target.closest('[data-bar]');
      if(g&&this.u){this.sel=+g.dataset.bar;this.pintar()}
    });
    el.addEventListener('mousemove',e=>{
      const g=e.target.closest('[data-bar]');let tip=document.querySelector('.tip');
      if(!g||!this.u){tip&&tip.remove();return}
      const b=this.u.bars[+g.dataset.bar];
      if(!tip){tip=document.createElement('div');tip.className='tip';document.body.appendChild(tip)}
      tip.textContent=`${b.label} · rain ${fx(b.rain,2)} L · service ${fx(b.service,2)} L`;
      tip.style.left=(e.clientX+12)+'px';tip.style.top=(e.clientY-30)+'px';
    });
    el.addEventListener('mouseleave',()=>document.querySelector('.tip')?.remove());
    this.cargar();this.pintar();
  },
  cambiar(r){this.tab=r.args[0]==='reports'?'reports':'usage';this.pintar()},

  async cargar(){
    this.cargado=Date.now();
    try{this.u=await API.get(`/api/usage?period=${this.periodo}&offset=${this.offset}`)}catch(e){}
    this.pintar();
  },
  actualizar(){if(Date.now()-this.cargado>30000)this.cargar()},

  pintar(){
    const bar=document.getElementById('u-bar');if(!bar)return;
    const u=this.u;
    bar.innerHTML=`<div class="tabs" style="border:0">${[['usage','Usage'],['reports','Reports']].map(([k,l])=>`<button data-u="tab:${k}" class="${this.tab===k?'on':''}">${l}</button>`).join('')}</div>
      <span class="seg">${[['day','Day'],['week','Week'],['month','Month']].map(([k,l])=>`<button data-u="p:${k}" class="${this.periodo===k?'on':''}">${l}</button>`).join('')}<button disabled title="Future stage">Custom</button></span>
      <span class="row" style="gap:2px"><button class="btn gh" data-u="o:1" aria-label="Previous period">${ic('left','s')}</button><button class="btn gh" data-u="o:-1" aria-label="Next period" ${this.offset?'':'disabled'}>${ic('right','s')}</button></span>
      <span class="s mut">${u?esc(u.range)+' · '+esc(u.compare):'Loading…'}</span>
      <button class="btn right" data-ask="How are we using rainwater?">${lalo('ok',16)}Ask Lalo to explain</button>`;
    const body=document.getElementById('u-body');
    if(!u){body.innerHTML='';return}
    if(this.tab==='reports'){body.innerHTML=this.reporteCompleto(u);this.redibujar();return}
    const k=u.kpi,pd=this.periodo==='day'?'today':'per day';
    const delta=(v,suf)=>v==null?'<span class="mut">no previous data</span>':`<span style="color:${v<=0?'var(--ok)':'var(--warn)'}">${v>0?'+':'−'}${Math.abs(v)}${suf}</span>`;
    const sel=this.sel!=null?u.bars[this.sel]:null;
    body.innerHTML=`
      <div class="card"><h4>Total used ${tagH('c','Calc.')}</h4><div class="mid">${fx(k.total)} L</div><div class="xs mut">${this.periodo==='day'?'today':fx(k.per_day)+' L '+pd} · flow sensor F2</div></div>
      <div class="card"><h4>Rain used ${tagH('m')}</h4><div class="mid" style="color:var(--brand)">${fx(k.rain)} L <span class="unit">${k.rain_pct}%</span></div><div class="xs mut">${k.rain_delta>=0?'+':'−'}${fx(Math.abs(k.rain_delta))} L vs previous · F1</div></div>
      <div class="card"><h4>Service used ${tagH('c','Calc.')}</h4><div class="mid">${fx(k.service)} L</div><div class="xs">${delta(k.service_vs,'%')} vs previous · F2 (T1)</div></div>
      <div class="card"><h4>Rain collected ${tagH('c','Calc.')}</h4><div class="mid">${fx(k.collected)} L</div><div class="xs mut">from level rises in T2</div></div>
      <div class="card chart"><h4>${this.periodo==='day'?'Hourly':'Daily'} use by source <span class="row xs right" style="text-transform:none;letter-spacing:0;font-weight:500"><span class="sw" style="background:var(--brand)"></span>Rain<span class="sw" style="background:var(--svc);margin-left:6px"></span>Service</span></h4>
        <div id="u-chart">${u.has_data?'':'<div class="empty">No water use recorded in this period yet. F1 and F2 measure water going to the outlet.</div>'}</div>
        <div class="xs mut" style="min-height:16px">${sel?`<b>${esc(sel.label)} ${esc(sel.date)}</b> · rain ${fx(sel.rain,2)} L · service ${fx(sel.service,2)} L · total ${fx(sel.rain+sel.service,2)} L`:'Tap a bar to see that day.'}</div>
      </div>
      <div class="card">
        <h4>Weekly goals</h4>
        ${u.goals.map((g,i)=>`${i?'<div class="hr" style="margin:12px 0"></div>':''}<div class="s b">${esc(g.title)}</div>
          <div class="bar" style="margin:6px 0 3px"><div class="gl" style="width:${g.pct}%"></div></div>
          <div class="row xs"><span class="mut grow">${esc(g.text)}</span>${g.ok?chipH('ok','On track'):chipH('warn','Off track')}</div>`).join('')}
        <a class="btn gh s" href="#/settings" style="margin-top:10px">Edit goals in Settings ›</a>
      </div>
      <div class="card lalocard rep">
        <div style="width:210px;flex:none" class="col">
          <div class="row">${lalo('ok',30)}<div><div class="b">${esc(u.report.title)}</div><div class="xs mut">${esc(u.report.range)} · by Lalo</div></div></div>
          <div class="s" style="margin-top:6px">Generate: <span class="seg" style="margin-top:4px">${[['day','Day'],['week','Week'],['month','Month']].map(([k,l])=>`<button data-u="p:${k}" class="${this.periodo===k?'on':''}">${l}</button>`).join('')}</span></div>
          <div class="row" style="margin-top:4px"><a class="btn p" href="#/usage/reports">Open report</a>${tagH('f','PDF · Future')}</div>
        </div>
        <div class="grow col" style="gap:4px"><span class="xs b" style="color:var(--brand);letter-spacing:.1em">CONCLUSIONS</span>
          <div class="s" style="line-height:1.5">${u.report.conclusions.join(' ')}</div></div>
        <div class="grow col" style="gap:4px"><span class="xs b" style="color:var(--brand);letter-spacing:.1em">SUGGESTIONS</span>
          <div class="s" style="line-height:1.5">${u.report.suggestions.map(x=>'• '+esc(x)).join('<br>')}</div></div>
      </div>
      <div class="card fut">
        <h4>Use by activity ${tagH('f','Future')}</h4>
        <div class="col" style="gap:7px;opacity:.55;margin:4px 0 10px">${['Irrigation','Toilet','Cleaning'].map(a=>`<div class="row s"><span class="grow">${a}</span><span>— L</span></div><div class="bar"></div>`).join('')}</div>
        <div class="xs" style="color:var(--ink2);line-height:1.4">Litres per activity, from a flow sensor on each branch.</div>
      </div>`;
    this.redibujar();
  },
  redibujar(){const c=document.getElementById('u-chart');if(c&&this.u&&this.u.has_data)c.innerHTML=usageChart(this.u,c.clientWidth)},

  reporteCompleto(u){
    const k=u.kpi,r=u.report;
    return `<div class="card lalocard" style="grid-column:1/-1;max-width:860px">
      <div class="row wrap" style="margin-bottom:10px">${lalo('ok',40)}<div class="grow"><div class="b" style="font-size:18px">${esc(r.title)}</div><div class="s mut">${esc(u.range)} · ${esc(u.compare)} · by Lalo</div></div>
        <button class="btn" data-u="print">${ic('print','s')}Print</button>${tagH('f','PDF · Future')}</div>
      <div class="row wrap" style="gap:22px;margin:6px 0 14px">
        <div><div class="xs mut">Total used</div><div class="mid">${fx(k.total)} L</div></div>
        <div><div class="xs mut">Rain used</div><div class="mid" style="color:var(--brand)">${fx(k.rain)} L <span class="unit">${k.rain_pct}%</span></div></div>
        <div><div class="xs mut">Service used</div><div class="mid">${fx(k.service)} L</div></div>
        <div><div class="xs mut">Rain collected</div><div class="mid">${fx(k.collected)} L</div></div>
      </div>
      <div class="xs b" style="color:var(--brand);letter-spacing:.1em;margin-bottom:4px">CONCLUSIONS</div>
      <ul class="s" style="line-height:1.6;margin:0 0 14px;padding-left:18px">${r.conclusions.map(c=>`<li>${c}</li>`).join('')}</ul>
      <div class="xs b" style="color:var(--brand);letter-spacing:.1em;margin-bottom:4px">SUGGESTIONS</div>
      <ul class="s" style="line-height:1.6;margin:0 0 14px;padding-left:18px">${r.suggestions.map(c=>`<li>${esc(c)}</li>`).join('')}</ul>
      <div class="hr"></div>
      <div id="u-chart"></div>
      <div class="src">${tagH('m')}${tagH('c')}Flow sensors F1, F2 and level sensor T2 · generated ${new Date(u.generated||Date.now()).toLocaleString('en-US',{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'})}</div>
    </div>`;
  }
};
