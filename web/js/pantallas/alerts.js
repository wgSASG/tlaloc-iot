/* Apéndice B · Alert center: alertas del sistema de control y sugerencias de Lalo */
Pantallas.alerts={
  nombre:'Alerts', clase:'g-alerts',
  titulo:()=>'Alerts & suggestions', sub:()=>'From the control system and Lalo',
  filtro:'all', lista:null, cargado:0,

  montar(el){
    this.lista=null;
    el.innerHTML=`<div class="row wrap" id="a-bar"></div><div id="a-list" class="col" style="gap:10px"></div>`;
    el.addEventListener('click',e=>{
      const b=e.target.closest('[data-a]');if(!b)return;
      const [k,v,w]=b.dataset.a.split(':');
      if(k==='f'){this.filtro=v;this.pintar()}
      if(k==='do')accion(`/api/alerts/${v}/${w}`,null,()=>this.cargar());
    });
    this.cargar();
  },
  async cargar(){this.cargado=Date.now();try{this.lista=await API.get('/api/alerts')}catch(e){}this.pintar()},
  actualizar(st){if(Date.now()-this.cargado>8000||(this.lista&&st.alerts.count!==this.lista.filter(a=>a.state==='active').length))this.cargar()},

  pintar(){
    const L=this.lista||[];
    const act=L.filter(a=>a.state==='active'),n={all:act.length,alert:act.filter(a=>a.kind==='alert').length,suggestion:act.filter(a=>a.kind==='suggestion').length};
    document.getElementById('a-bar').innerHTML=`<span class="seg">${[['all',`All ${n.all}`],['alert',`Alerts ${n.alert}`],['suggestion',`Suggestions ${n.suggestion}`],['resolved','Resolved']].map(([k,l])=>`<button data-a="f:${k}" class="${this.filtro===k?'on':''}">${l}</button>`).join('')}</span>
      <span class="right xs row mut" style="gap:12px"><span class="row" style="gap:4px">${ic('lock','s')}Control system</span><span class="row" style="gap:4px">${lalo('ok',14)}Lalo (AI)</span></span>`;
    const ver=L.filter(a=>this.filtro==='all'?a.state==='active'||a.state==='resolved'&&a.source==='control'&&this.reciente(a)
      :this.filtro==='resolved'?a.state!=='active':a.state==='active'&&a.kind===this.filtro);
    const el=document.getElementById('a-list');
    if(!this.lista){el.innerHTML='<div class="empty">Loading…</div>';return}
    if(!ver.length){el.innerHTML=`<div class="card row" style="gap:12px">${lalo('ok',40)}<div><div class="b">Nothing here</div><div class="s mut">No ${this.filtro==='resolved'?'resolved items':'active alerts'} right now. Everything is within limits.</div></div></div>`;return}
    el.innerHTML=ver.map(a=>this.tarjeta(a)).join('');
  },
  reciente(a){return /Today|Yesterday/.test(a.when)},

  tarjeta(a){
    const sug=a.kind==='suggestion',res=a.state!=='active';
    const color=res?'var(--line)':sug?'var(--brand)':a.priority==='high'?(a.source==='control'?'var(--bad)':'var(--warn)'):'var(--line)';
    const icono=sug?lalo('ok',18):ic(a.source==='control'&&a.priority==='high'?'lock':a.priority==='high'?'alert':'info','',a.priority==='high'?(a.source==='control'?'var(--bad)':'var(--warn)'):'var(--brand)');
    const etiqueta=a.tag==='suspected'?tagH('e','Suspected'):a.tag==='estimate'&&!sug?tagH('e','Estimate'):'';
    const estado=res?chipH('nt',{resolved:'Resolved',dismissed:'Dismissed',accepted:'Accepted'}[a.state]||'Resolved'):sug?chipH('info',a.priority==='high'?'High':'Low',''):a.priority==='low'?chipH('nt','Low'):'';
    const tabla=a.what?`<table class="t" style="margin:6px 0 6px 26px;width:calc(100% - 26px)">
      <tr><td class="mut" style="width:120px">${sug?'Why':'What happened'}</td><td>${esc(a.what)}</td></tr>
      ${a.variable?`<tr><td class="mut">${sug?'Data':'Variable'}</td><td>${esc(a.variable)}</td></tr>`:''}
      ${a.check?`<tr><td class="mut">${sug?'Benefit':'Please check'}</td><td>${esc(a.check)} ${sug&&a.tag==='estimate'?tagH('e'):''}</td></tr>`:''}</table>`:'';
    const det=a.detail?`<div class="s" style="margin:4px 0 0 26px;color:var(--ink2)">${esc(a.detail)}</div>`:'';
    const botones=res?'':sug?`<div class="row wrap" style="margin-left:26px"><button class="btn p" data-a="do:${a.id}:accept">Accept</button><button class="btn" data-a="do:${a.id}:dismiss">Dismiss</button><button class="btn gh" data-ask="How can we use less?">More info</button></div>`
      :`<div class="row wrap" style="margin:6px 0 0 26px"><button class="btn p" data-a="do:${a.id}:checked">I checked it</button><button class="btn" data-a="do:${a.id}:normal">It's normal</button><button class="btn gh" data-ask="${esc(a.title)}">Ask Lalo</button></div>`;
    return `<div class="card" style="border-left:4px solid ${color}">
      <div class="row wrap">${icono}<b class="grow">${esc(a.title)}</b>${etiqueta}${estado}<span class="xs mut">${esc(a.when)}</span></div>${tabla}${det}${botones}</div>`;
  }
};
