/* Tlaloc · esqueleto de la app: navegación, barra superior, actualización cada 3 s */
const Pantallas={};
const NAV=[['home','Home','home'],['water','Water & Quality','drop'],['usage','Usage & Reports','chart'],['control','Control','sliders'],['lalo','Assistant · Lalo','chat']];
const NAV_M={home:'Home',water:'Water',usage:'Usage',control:'Control',lalo:'Lalo'};

const App={
  st:null, ruta:{name:'home',args:[],q:{}}, pantalla:null, error:false,

  iniciar(){
    document.getElementById('app').innerHTML=`
      <nav class="side" aria-label="Main">
        <div class="brand">${LOGO}TLALOC</div>
        ${NAV.map(([id,l,i])=>`<a class="nav" href="#/${id}" data-nav="${id}">${ic(i)}${l}</a>`).join('')}
        <div class="sp"></div>
        <a class="nav" href="#/alerts" data-nav="alerts">${ic('bell')}Alerts<span class="bd" id="navbd" hidden></span></a>
        <a class="nav" href="#/settings" data-nav="settings">${ic('gear')}Settings</a>
        <div class="conn" id="conn">${ic('wifi','s')} Connecting…</div>
      </nav>
      <div class="main">
        <header class="top"><div class="grow" style="min-width:0"><h1 id="tt">Tlaloc</h1><div class="sub" id="ts"></div></div>
          <div class="r"><a class="modechip" id="modechip" href="#/control">Mode: <b>—</b></a><span id="online"></span>
          <a class="bell" href="#/alerts" aria-label="Alerts">${ic('bell')}<em id="bellbd" hidden></em></a>
          <a class="av" href="#/settings" aria-label="Settings">${ic('user')}</a></div></header>
        <div class="scroll" id="scroll"><main class="content" id="content"></main></div>
        <nav class="bnav" aria-label="Main">${Object.entries(NAV_M).map(([id,l])=>`<button data-go="${id}" data-nav="${id}">${ic(NAV.find(n=>n[0]===id)[2])}${l}</button>`).join('')}</nav>
      </div>`;
    document.addEventListener('click',e=>{
      const g=e.target.closest('[data-go]');if(g){e.preventDefault();App.ir(g.dataset.go)}
      const a=e.target.closest('[data-ask]');if(a){e.preventDefault();App.ir('lalo',{q:a.dataset.ask})}
    });
    window.addEventListener('hashchange',()=>App.navegar());
    let rz;window.addEventListener('resize',()=>{clearTimeout(rz);rz=setTimeout(()=>App.pantalla&&App.pantalla.redibujar&&App.pantalla.redibujar(),150)});
    App.navegar();
    App.refrescar();
    setInterval(()=>{if(!document.hidden)App.refrescar()},3000);
    document.addEventListener('visibilitychange',()=>{if(!document.hidden)App.refrescar()});
  },

  ir(ruta,q){location.hash='#/'+ruta+(q?'?'+new URLSearchParams(q):'')},

  leerRuta(){
    const h=location.hash.replace(/^#\/?/,'')||'home';
    const [path,qs]=h.split('?');const parts=path.split('/').filter(Boolean);
    return {name:Pantallas[parts[0]]?parts[0]:'home',args:parts.slice(1),q:Object.fromEntries(new URLSearchParams(qs||''))};
  },

  navegar(){
    const r=App.leerRuta();const misma=App.pantalla&&r.name===App.ruta.name;
    App.ruta=r;
    document.querySelectorAll('[data-nav]').forEach(n=>n.classList.toggle('on',n.dataset.nav===r.name));
    if(misma&&App.pantalla.cambiar){App.pantalla.cambiar(r)}
    else{
      App.pantalla=Pantallas[r.name];
      // contenedor nuevo para que no se acumulen los eventos de la pantalla anterior
      const viejo=document.getElementById('content'),el=viejo.cloneNode(false);
      viejo.replaceWith(el);
      el.className='content '+(App.pantalla.clase||'');
      document.getElementById('scroll').scrollTop=0;
      App.pantalla.montar(el,r);
    }
    App.titulos();
    if(App.st)App.pantalla.actualizar(App.st);
  },

  titulos(){
    const p=App.pantalla;const st=App.st;
    document.getElementById('tt').textContent=p.titulo?p.titulo(st):'';
    document.getElementById('ts').textContent=p.sub?p.sub(st):'';
    document.title=(p.nombre||'Tlaloc')+' · Tlaloc';
  },

  async refrescar(){
    try{
      const st=await API.get('/api/state');
      App.st=st;App.error=false;
      App.barra(st);
      App.pantalla&&App.pantalla.actualizar(st);
      App.titulos();
    }catch(e){
      App.error=true;
      document.getElementById('online').innerHTML=chipH('bad','Server offline');
      document.getElementById('conn').innerHTML=`${ic('wifi','s')} Server not responding<br>Is servidor.py running?`;
    }
  },

  barra(st){
    const m=st.mode[0].toUpperCase()+st.mode.slice(1);
    document.getElementById('modechip').innerHTML=`Mode: <b>${m}</b>`;
    document.getElementById('online').innerHTML=st.demo?chipH('warn','Demo data'):st.esp32.online?chipH('ok','Online'):chipH('bad','ESP32 offline');
    const n=st.alerts.count;
    for(const id of ['navbd','bellbd']){const b=document.getElementById(id);b.hidden=!n;b.textContent=n}
    document.getElementById('conn').innerHTML=st.demo?`${ic('wifi','s')} Demo data · no server<br><a href="http://localhost:5050" style="color:var(--brand);font-weight:600">Open live version ›</a>`
      :`${ic('wifi','s')} ESP32 ${st.esp32.online?'online':'offline'} · MQTT<br>Last reading ${st.esp32.last||'—'}`;
  }
};

/* Saludo según la hora */
function saludo(){const h=new Date().getHours();return h<12?'Good morning':h<19?'Good afternoon':'Good evening'}
function fechaLarga(){return new Date().toLocaleDateString('en-US',{weekday:'long',month:'short',day:'numeric'})}
function laloMood(st){if(!st)return'ok';if(!st.demo&&!st.esp32.online)return'off';if(st.alerts.alerts>0)return'attention';return'ok'}
