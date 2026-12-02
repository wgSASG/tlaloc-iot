/* Pantalla 5 · Lalo: preguntas en lenguaje simple, respondidas con los datos de la casa */
Pantallas.lalo={
  nombre:'Lalo', clase:'g-lalo',
  titulo:()=>'Lalo', sub:()=>"Your water assistant · answers with your home's data",
  chat:null, msgs:[], chats:[], sug:[], esperando:false,

  montar(el,r){
    this.chat=null;this.msgs=[];
    el.innerHTML=`<div class="card col hist" style="gap:4px;overflow:auto">
        <button class="btn p" data-l="new">${ic('plus','s')}New chat</button>
        <div id="l-list" class="chatlist"></div>
        <div style="flex:1"></div>
        <div class="xs b mut" style="letter-spacing:.08em;margin-top:10px">REPORTS</div>
        <a class="s row" href="#/usage/reports" style="padding:6px 8px">${ic('doc','s')}This week</a>
      </div>
      <div class="card chat" style="display:flex;flex-direction:column;padding:0;overflow:hidden;min-height:0">
        <div class="msgs" id="l-msgs" style="flex:1;padding:16px 18px;overflow:auto;background:var(--surf2)" aria-live="polite"></div>
        <div style="padding:10px 14px;border-top:1px solid var(--line);background:#fff">
          <div class="row" id="l-sug" style="gap:6px;margin-bottom:8px;overflow-x:auto;padding-bottom:2px"></div>
          <form class="row" id="l-form"><input class="input grow" name="q" placeholder="Ask about your water, tanks, usage or tips…" aria-label="Message" autocomplete="off" maxlength="300">
            <button class="btn p" style="padding:9px 13px" aria-label="Send">${ic('send','s')}</button></form>
        </div>
      </div>
      <div class="card col ctx" id="l-ctx" style="gap:8px;overflow:auto"></div>`;
    el.querySelector('#l-form').addEventListener('submit',e=>{e.preventDefault();const q=e.target.q.value.trim();if(q){e.target.q.value='';this.preguntar(q)}});
    el.addEventListener('click',e=>{
      const b=e.target.closest('[data-l]');if(!b)return;
      const [k,v]=b.dataset.l.split(':');
      if(k==='new'){this.chat=null;this.msgs=[];this.pintarChat();this.pintarLista()}
      if(k==='chat')this.abrir(+v);
      if(k==='q')this.preguntar(b.dataset.q);
    });
    this.cargarLista().then(()=>{if(r.q&&r.q.q){this.preguntar(r.q.q);history.replaceState(null,'','#/lalo')}});
    this.pintarChat();
  },

  async cargarLista(){
    try{const d=await API.get('/api/lalo/chats');this.chats=d.chats||[];this.sug=d.suggested||[]}catch(e){}
    this.pintarLista();this.pintarSug();
  },
  async abrir(id){
    this.chat=id;
    try{this.msgs=(await API.get('/api/lalo/chats/'+id)).map(m=>m.role==='user'?{u:m.text}:{a:m})}catch(e){this.msgs=[]}
    this.pintarChat();this.pintarLista();
  },
  async preguntar(q){
    if(this.esperando)return;
    this.esperando=true;this.msgs.push({u:q});this.pintarChat(true);
    try{
      const r=await API.post('/api/lalo/ask',{q,chat:this.chat});
      if(r.ok){const nuevo=!this.chat;this.chat=r.chat;this.msgs.push({a:r.answer});if(nuevo&&!DEMO)this.cargarLista()}
      else this.msgs.push({a:{text:esc(r.msg||'I could not answer that.'),tags:[],mood:'alert'}});
    }catch(e){this.msgs.push({a:{text:'The server is not responding right now.',tags:[],mood:'off'}})}
    this.esperando=false;this.pintarChat();
  },

  pintarLista(){
    const el=document.getElementById('l-list');if(!el)return;
    let g='',h='';
    for(const c of this.chats){if(c.group!==g){g=c.group;h+=`<div class="xs b mut" style="margin:10px 0 2px;letter-spacing:.08em">${g}</div>`}
      h+=`<button data-l="chat:${c.id}" class="${c.id===this.chat?'on':''}" title="${esc(c.title)}">${esc(c.title)}</button>`}
    el.innerHTML=h||'<div class="xs mut" style="padding:8px 4px">Your chats appear here.</div>';
  },
  pintarSug(){
    const el=document.getElementById('l-sug');if(!el)return;
    el.innerHTML=(this.sug.length?this.sug:["What's in each tank?",'Why did P1 activate?','How can we use less?']).slice(0,4)
      .map(s=>`<button class="sugg" data-l="q" data-q="${esc(s)}">${esc(s)}</button>`).join('');
  },
  tarjeta(c){
    if(!c)return'';
    if(c.type==='tanks')return `<div class="embed">${c.rows.map(r=>`<div class="row xs"><span style="width:78px">${esc(r.label)}</span><div class="bar grow"><div class="${r.kind}" style="width:${r.pct||0}%"></div></div><span style="width:62px;text-align:right">${fx(r.l)} L · ${r.pct??'—'}%</span></div>`).join('')}</div>`;
    if(c.type==='compare'){const mx=Math.max(...c.rows.map(r=>r.total))||1;
      return `<div class="embed">${c.rows.map(r=>{const tot=r.rain+r.service||1;return `<div class="row xs"><span style="width:70px" class="mut">${esc(r.label)}</span><div class="grow"><div class="bar" style="width:${r.total/mx*100}%"><div class="rn" style="width:${r.rain/tot*100}%"></div><div class="sv" style="width:${r.service/tot*100}%"></div></div></div><b style="width:46px;text-align:right">${fx(r.total)} L</b></div>`}).join('')}</div>`}
    return '';
  },
  burbuja(a){
    return `<div class="msg a">${lalo(a.mood||'ok',30)}<div class="bb">${a.text}${this.tarjeta(a.card)}
      ${(a.tags&&a.tags.length)||a.src?`<div class="src">${(a.tags||[]).map(([k,l])=>tagH(k,l)).join('')}${esc(a.src||'')}</div>`:''}
      ${a.actions&&a.actions.length?`<div class="row wrap" style="margin-top:8px">${a.actions.map(x=>`<a class="btn" href="#/${esc(x.go)}">${esc(x.label)}</a>`).join('')}</div>`:''}</div></div>`;
  },
  pintarChat(pensando){
    const el=document.getElementById('l-msgs');if(!el)return;
    el.innerHTML=this.msgs.length?this.msgs.map(m=>m.u!=null?`<div class="msg u">${esc(m.u)}</div>`:this.burbuja(m.a)).join('')
      +(pensando?`<div class="msg a">${lalo('thinking',30)}<div class="bb typing" aria-label="Lalo is thinking"><span></span><span></span><span></span></div></div>`:'')
      :`<div class="col" style="align-items:center;text-align:center;margin:auto;gap:8px;padding:30px 10px">${lalo('ok',72)}
        <div class="b" style="font-size:16px">Hi, I'm Lalo</div><div class="s mut" style="max-width:360px">Ask me about your tanks, water quality, pumps or usage. I answer with your home's own data and tell you where every number comes from.</div></div>`;
    el.scrollTop=el.scrollHeight;
  },

  actualizar(st){
    const el=document.getElementById('l-ctx');if(!el)return;
    const fila=(t,cls)=>{const d=st.tanks[t];return `<div class="row xs"><span style="width:66px">${t.toUpperCase()} ${esc(d.short)}</span><div class="bar grow"><div class="${cls}" style="width:${d.pct||0}%"></div></div><span style="width:30px;text-align:right">${d.pct??'—'}%</span></div>`};
    el.innerHTML=`<h4>What Lalo sees now</h4>${fila('t1','sv')}${fila('t2','rn')}${fila('t3','rn')}
      <div class="hr"></div>
      <div class="row s"><span class="grow mut">Mode</span><b>${st.mode[0].toUpperCase()+st.mode.slice(1)}</b></div>
      <div class="row s"><span class="grow mut">Running</span><b>${st.running.join(', ')||'—'}</b></div>
      <div class="row s"><span class="grow mut">T3 batch</span>${chipH(st.evaluation.kind,st.evaluation.state==='meets'?'OK':st.evaluation.label)}</div>
      <div class="row s"><span class="grow mut">Alerts</span>${st.alerts.count?chipH('bad',String(st.alerts.count)):chipH('ok','0')}</div>
      <div class="row s"><span class="grow mut">Last reading</span><b>${(st.esp32.last||'—').slice(0,5)}</b></div>
      <div class="hr"></div>
      <div class="xs mut" style="line-height:1.5"><b>Lalo can:</b> read data, explain, suggest and prepare requests.<br><b>You decide:</b> every pump action is approved by you in Assisted mode.</div>
      <div style="flex:1"></div>
      <div class="xs b mut" style="letter-spacing:.08em">ANSWER TAGS</div>
      <div class="row wrap" style="gap:4px">${tagH('m')}${tagH('c')}${tagH('e')}${tagH('g')}</div>`;
  }
};
