/* Tlaloc · modo demo: misma forma de datos que el servidor, con los números de los wireframes.
   Solo se usa cuando la página se abre sin servidor (doble clic) o con ?demo=1. */
const Demo=(()=>{
  const CAP=2.26, ahora=()=>new Date();
  const s={mode:'assisted',lv:{t1:70,t2:42,t3:75},pumps:{p1:null,p2:null,p3:null},req:true,
    alerts:[
      {id:1,kind:'alert',priority:'high',title:'Dry-run stop: P2 stopped',detail:'T3 reached 20%. P2 stopped by itself to protect the pump and the system switched to service water (P3). Source: control system.',source:'control',tag:null,state:'resolved',when:'Nov 20 18:40'},
      {id:2,kind:'alert',priority:'high',title:'Possible leak in T2?',what:'Level fell 0.4 L in 2 h while all pumps were off',variable:'T2 level · HC-SR04',check:'Hose joints and the tank seams of T2',source:'lalo',tag:'suspected',state:'active',when:'Today 14:10'},
      {id:3,kind:'suggestion',priority:'high',title:'Water plants with filtered rain on weekends',what:'Service water use is higher on weekends',variable:'Sat–Sun 0.7 L/day vs 0.5 L/day on weekdays',check:'About 0.4 L of service water saved per week',source:'lalo',tag:'estimate',state:'active',when:'Today 09:00'},
      {id:4,kind:'alert',priority:'low',title:'P1 started 6 times today (usual: 2)',detail:'Short runs can mean the filter is slowing down. Check if the filter needs cleaning. Source: control system.',source:'control',tag:null,state:'active',when:'Today 12:30'}],
    settings:{mode:'assisted',tank_min:'20',tank_max:'90',ph_min:'6.5',ph_max:'8.5',ntu_max:'5',goal_rain_pct:'60',goal_service_l:'5',priority:'t3,t1',notify_app:'1',quiet_from:'22:00',quiet_to:'07:00'},
    tap:{manual:'p3',assist:null,until:0,by:null,last:null},
    chats:[{id:1,title:'Rain use this week',group:'TODAY'},{id:2,title:'Why did P1 run so often?',group:'TODAY'},{id:3,title:'pH drop on Nov 19',group:'THIS WEEK'},{id:4,title:'Weekly report',group:'THIS WEEK'},{id:5,title:'Ideas to save water',group:'THIS WEEK'}],
    last:Date.now()};

  // Física sencilla para que las bombas hagan algo en la demo
  function avanzar(){
    const dt=(Date.now()-s.last)/1000;s.last=Date.now();
    const mov=1.6*dt/60/CAP*100; // 1.6 L/min en % (TIP120)
    const P=s.pumps;
    if(P.p1){const x=Math.min(mov,s.lv.t2);s.lv.t2-=x;s.lv.t3+=x;if(s.lv.t3>=90||s.lv.t2<20)stop('p1')}
    if(P.p2){s.lv.t3-=mov;if(s.lv.t3<20){stop('p2');if(s.tap.by&&s.mode==='automatic'&&!lock('p3')){s.pumps.p3=Date.now();s.tap.by='p3';s.tap.last={text:'Rain ran out → switched to service water',ok:true,when:'Today '+hh(ahora()).slice(0,5)}}}}
    if(P.p3){s.lv.t1-=mov;if(s.lv.t1<20)stop('p3')}
    for(const p in P)if(P[p]&&Date.now()-P[p]>180000)stop(p);
  }
  function stop(p){s.pumps[p]=null;if(s.tap.by===p)s.tap.by=null}
  const L=t=>+(s.lv[t]/100*CAP).toFixed(1), hh=d=>d.toTimeString().slice(0,8);
  const lock=p=>{const P=s.pumps,lv=s.lv;if(P[p])return null;
    if(p==='p1'){if(lv.t2<20)return'T2 below 20% (no dry run)';if(lv.t3>=90)return'T3 at 90% (no overflow)'}
    if(p==='p2'){if(P.p3)return'Blocked: P3 is running';if(lv.t3<20)return'T3 below 20% (no dry run)'}
    if(p==='p3'){if(P.p2)return'Blocked: P2 is running';if(lv.t1<20)return'T1 below 20% (no dry run)'}return null};

  function estado(){
    avanzar();
    const lv=s.lv,P=s.pumps;
    const pump=(p,name,route,runs,l,lastT,lastL)=>({name,route,state:P[p]?'running':(lock(p)&&lock(p).startsWith('Blocked')?'locked':'off'),
      lock:lock(p),seconds:P[p]?Math.round((Date.now()-P[p])/1000):0,today_runs:runs,today_l:l,last:{time:lastT,l:lastL},flow:P[p]&&p!=='p1'?1.6:null});
    const room=+(CAP*.9-L('t3')).toFixed(1);
    const act=s.alerts.filter(a=>a.state==='active');
    return {demo:true,now:ahora().toISOString(),esp32:{online:true,last:hh(ahora())},db:'demo',mode:s.mode,
      tanks:{t1:{name:'Service water',short:'Service',kind:'sv',cap:CAP,l:L('t1'),pct:Math.round(lv.t1),cm:9,status:lv.t1<20?'Low':'Normal',status_kind:lv.t1<20?'bad':'ok',key:'pH 7.3 · backup source'},
             t2:{name:'Rain collection',short:'Rain',kind:'rn',cap:CAP,l:L('t2'),pct:Math.round(lv.t2),cm:16.6,status:lv.t2<20?'Low':'Waiting for filter',status_kind:lv.t2<20?'bad':'warn',key:'Raw rain · evaluated after filter'},
             t3:{name:'Filtered rain',short:'Filtered',kind:'rn',cap:CAP,l:L('t3'),pct:Math.round(lv.t3),cm:8,status:'Meets criteria',status_kind:'ok',key:'pH 6.9 · 3.2 NTU'}},
      totals:{available:+(L('t1')+L('t2')+L('t3')).toFixed(1),cap:+(CAP*3).toFixed(1),pct:Math.round((L('t1')+L('t2')+L('t3'))/(CAP*3)*100),rain:+(L('t2')+L('t3')).toFixed(1),service:L('t1'),ready:+(L('t1')+L('t3')).toFixed(1),waiting:L('t2'),rain_week:6.5,service_vs_last:-8},
      quality:{ph_t3:6.9,ph_t3_ok:'ok',ntu_t3:3.2,ntu_t3_ok:'ok',ph_t1:7.3,ph_t1_ok:'ok',ntu_t1:1.5,ntu_t1_ok:'ok',ntu_t1_simulated:true,ntu_t3_simulated:true},
      evaluation:{state:'meets',label:'Meets set criteria',kind:'ok',ph:6.9,ntu:3.2,when:'Today 14:30',time:'14:30',uses:['Irrigation','Toilet flushing','Cleaning']},
      limits:{tank_min:20,tank_max:90,ph_min:6.5,ph_max:8.5,ntu_max:5},
      pumps:{p1:pump('p1','P1 · Filter','T2 → filter → T3',6,0.8,'09:40',0.8),p2:pump('p2','P2 · Rain','T3 → garden tap',2,0.9,'11:05',0.5),p3:pump('p3','P3 · Service','T1 → garden tap',1,0.5,'08:10',0.5)},
      running:Object.keys(P).filter(p=>P[p]).map(p=>p.toUpperCase()),flow:{f1:P.p2?1.6:0,f2:P.p3?1.6:0},tap:llave(),
      suggestion:room>=0.3&&!P.p1?{title:'Move the rain waiting in T2 to T3',text:`T3 has room for ${room} L before its 90% limit. This frees T2 for the next rain; T3 is evaluated again after the transfer.`,based:'Based on: T2 and T3 levels · last quality check 14:30',request:s.req&&s.mode==='assisted'?1:null,q:'Why should we move rain from T2 to T3?'}
        :{title:'All good for now',text:'Tanks are within limits and there is nothing to move.',based:'Based on: live levels',q:"What's in each tank?"},
      request:s.req&&s.mode==='assisted'&&!P.p1&&room>=0.3?{id:1,pump:'p1',title:`Run P1 to move ${Math.min(room,+(L('t2')-.8).toFixed(1))} L from T2 to T3?`,detail:`T2 has ${L('t2')} L waiting. T3 has room for ${room} L before its 90% limit. P1 runs about 20 s and stops by itself at 90%. T3 is evaluated again after the transfer.`,can:!lock('p1'),note:'P1 can start now: P2 uses a different tank. Request expires in 30 min.',expires_min:30}:null,
      supply_route:lock('p2')?'p3':'p2',
      alerts:{count:act.length,alerts:act.filter(a=>a.kind==='alert').length,top:act.slice(0,2)}};
  }

  // Llave del jardín: igual que el firmware (el ESP32 decide la fuente según el modo)
  const libre=p=>{const P=s.pumps;if(P[p])return true;const o=p==='p2'?'p3':'p2';return !lock(p)||(P[o]&&s.tap.by===o)};
  function sugerida(){const ord=(s.settings.priority||'t3,t1').startsWith('t1')?['p3','p2']:['p2','p3'];return ord.find(p=>!lock(p)||s.pumps[p])||null}
  function asistida(){return s.tap.assist&&Date.now()<s.tap.until?s.tap.assist:null}
  function fuente(){if(s.mode==='automatic')return sugerida();if(s.mode==='assisted')return asistida()&&libre(asistida())?asistida():null;return libre(s.tap.manual)?s.tap.manual:null}
  function llave(){const ab=s.tap.by,sg=sugerida(),pct=s.lv.t3;
    return {route:(s.pumps.p2?'p2':s.pumps.p3?'p3':fuente())||'none',open:ab,by_tap:!!ab,seconds:ab?Math.round((Date.now()-s.pumps[ab])/1000):0,manual:s.tap.manual,
      assist:asistida(),assist_min:asistida()?Math.ceil((s.tap.until-Date.now())/60000):0,suggested:sg,
      suggest_text:sg==='p2'?`T3 has ${L('t3')} L and the last batch meets the criteria.`:sg==='p3'?`Filtered rain is not available (${(lock('p2')||'').toLowerCase()}), so service water from T1.`:'No source is available.',last:s.tap.last}}
  function tocar(quien){avanzar();const t='Today '+hh(ahora()).slice(0,5);
    if(s.tap.by){const p=s.tap.by;stop(p);s.tap.last={text:`Closed (${p.toUpperCase()}) from the ${quien}`,ok:true,when:t};return {ok:true,msg:'Tap closed'}}
    const p=fuente();if(!p){s.tap.last={text:s.mode==='assisted'?'No source accepted yet → no water':'No source available → no water',ok:false,when:t};return {ok:false,msg:s.tap.last.text}}
    const o=p==='p2'?'p3':'p2';if(s.pumps[o])stop(o);s.pumps[p]=Date.now();s.tap.by=p;
    s.tap.last={text:`Opened with ${p==='p2'?'filtered rain':'service water'} (${p.toUpperCase()}) from the ${quien}`,ok:true,when:t};return {ok:true,msg:'Tap open · '+p.toUpperCase()}}

  function historia(t,r){
    const n=r==='24h'?96:r==='7d'?168:180, span={'24h':864e5,'7d':6048e5,'30d':2592e6}[r]||864e5;
    const fin=Date.now(),ini=fin-span,pts=[];
    const base={t1:2.8,t2:1.7,t3:3.0}[t];
    for(let i=0;i<=n;i++){const f=i/n;let v;
      if(t==='t2'){v=f<.28?0.8:f<.42?0.8+(f-.28)/.14*2.1:f<.75?2.9:f<.76?2.1:f<.9?2.1:2.1-(f-.9)/.1*.4}
      else if(t==='t3'){v=f<.76?2.2:f<.77?3.0:3.0-Math.max(0,f-.85)*.3}
      else v=base+Math.sin(f*9)*.25;
      pts.push({t:new Date(ini+span*f).toISOString(),v:+v.toFixed(2)})}
    const ev=t==='t2'?[{t:new Date(ini+span*.35).toISOString(),label:'Rain +2.1 L',kind:'rain'},{t:new Date(ini+span*.755).toISOString(),label:'P1 → T3',kind:'transfer'},{t:new Date(ini+span*.95).toISOString(),label:'−0.4 L, pumps off',kind:'leak'}]
      :t==='t3'?[{t:new Date(ini+span*.765).toISOString(),label:'P1 → T3',kind:'transfer'}]:[];
    return {points:pts,events:ev,from:new Date(ini).toISOString(),to:new Date(fin).toISOString(),cap:4};
  }
  function calidad(v){
    const span=6048e5,fin=Date.now(),ini=fin-span,pts=[];
    for(let i=0;i<=84;i++){const f=i/84,dip=Math.exp(-Math.pow((f-.62)/.03,2));
      pts.push({t:new Date(ini+span*f).toISOString(),a:v==='ph'?+(6.9-dip*.5+Math.sin(i)*.05).toFixed(2):+(3.2+dip*4.6+Math.sin(i)*.2).toFixed(1),b:v==='ph'?+(7.3+Math.sin(i*.7)*.05).toFixed(2):+(1.5+Math.sin(i*.4)*.2).toFixed(1)})}
    return {points:pts,from:new Date(ini).toISOString(),to:new Date(fin).toISOString()};
  }
  function uso(p){
    let bars;
    if(p==='day') bars=Array.from({length:24},(_,h)=>({label:String(h).padStart(2,'0'),rain:[8,19].includes(h)?0.35:0,service:[7,20].includes(h)?0.25:0,weekend:false}));
    else if(p==='month') bars=Array.from({length:30},(_,i)=>{const d=new Date(Date.now()-(29-i)*864e5);const we=d.getDay()%6===0;return {label:String(d.getDate()),rain:+(0.8+Math.sin(i)*.15).toFixed(2),service:+(we?0.7:0.5).toFixed(2),weekend:we}});
    else {const R=[0.9,0.825,0.85,1.1,1.025,0.9,0.9],S=[0.55,0.725,0.7,0.475,0.5,0.525,0.525],D=['Fri','Sat','Sun','Mon','Tue','Wed','Thu'];
      bars=D.map((l,i)=>({label:l,rain:R[i],service:S[i],weekend:l==='Sat'||l==='Sun'}))}
    const rain=bars.reduce((a,b)=>a+b.rain,0),svc=bars.reduce((a,b)=>a+b.service,0),tot=rain+svc;
    return {period:p,range:p==='day'?'Today':p==='month'?'Last 30 days':'Nov 14 – 20, 2026',compare:p==='day'?'vs the day before':'vs Nov 7 – 13',
      kpi:{total:+tot.toFixed(1),per_day:+(tot/(p==='day'?1:bars.length)).toFixed(1),rain:+rain.toFixed(1),rain_pct:Math.round(rain/tot*100),rain_delta:1.3,service:+svc.toFixed(1),service_vs:-8,collected:4.6},
      bars,avg:+(tot/bars.length).toFixed(2),has_data:true,
      goals:[{title:'Use at least 60% rain',pct:62,text:'62% this week',ok:true},{title:'Service water ≤ 5 L',pct:80,text:'4.0 of 5 L',ok:true}],
      report:{title:p==='day'?'Daily report':p==='month'?'Monthly report':'Weekly report',range:'Nov 14 – 20',
        conclusions:['Rain covered <b>62%</b> of your use, your best week so far.','Service water fell <b>8%</b>.','One batch was held on Nov 19 because turbidity was high after a storm.'],
        suggestions:['Water plants on weekend mornings from T3 instead of the service line.','Check T2 for a possible leak (see alerts).']}};
  }

  const R=(text,tags,src,extra={})=>({text,tags,src,card:null,actions:[],mood:'ok',...extra});
  function lalo(q){
    q=q.toLowerCase();const st=estado();
    if(/drink|potable|beber/.test(q))return R('Filtered rainwater in Tlaloc is approved for <b>irrigation, toilet flushing and cleaning</b>. Drinking water needs lab tests for bacteria and chemicals, beyond pH and turbidity.',[['g','General info']],'General water-safety knowledge',{mood:'attention'});
    if(/tank|level|nivel/.test(q))return R("Here's the current state:",[['m','Measured']],hh(ahora()),{card:{type:'tanks',rows:['t1','t2','t3'].map(t=>({label:t.toUpperCase()+' '+st.tanks[t].short,pct:st.tanks[t].pct,l:st.tanks[t].l,kind:st.tanks[t].kind}))},actions:[{label:'Open Water & Quality',go:'water'}]});
    if(/how long|last/.test(q))return R(`About <b>4 days</b> at your current pace (about 1.5 L/day, with ${st.totals.ready} L ready to use).`,[['e','Estimate']],'Prediction · based on your 7-day average',{mood:'thinking'});
    if(/p1|filter/.test(q))return R('P1 ran <b>6 times</b> today and moved 0.8 L from T2 to T3. Many short runs can mean the filter is slowing down, so it is worth checking it.',[['m','Measured']],'Pump log · Control system',{actions:[{label:'Open Control',go:'control'}],mood:'attention'});
    if(/rain/.test(q))return R(`This week you used <b>6.5 L of rainwater</b>, 62% of all your water and 1.3 L more than last week. T3 has <b>${st.tanks.t3.l} L</b> ready for irrigation.`,[['m','Measured'],['c','Calculated']],'Flow sensors F1, F2 · Nov 14 – 20',{card:{type:'compare',rows:[{label:'This week',rain:6.5,service:4,total:10.5},{label:'Last week',rain:5.2,service:4.3,total:9.5}]},actions:[{label:'Open usage',go:'usage'},{label:'Weekly report',go:'usage/reports'}]});
    if(/how much|available/.test(q))return R(`You have <b>${st.totals.available} L</b> of 6.8 L (${st.totals.pct}%). <b>${st.totals.ready} L</b> is ready to use now and ${st.totals.waiting} L is waiting for the filter in T2.`,[['c','Calculated']],'3 level sensors and tank sizes');
    if(/quality|ph|turbid/.test(q))return R('The last filtered batch in T3 <b>meets the set criteria</b>: pH 6.9 (rule 6.5 – 8.5) and 3.2 NTU (rule ≤ 5), checked today 14:30. Approved for irrigation, toilet flushing and cleaning.',[['m','Measured'],['s','Simulated']],'PH-4502C (measured) + potentiometer (simulated turbidity) in T3',{actions:[{label:'Open Water & Quality',go:'water/t3'}]});
    if(/less|save|tip/.test(q))return R('This week rain covered <b>62%</b> of your use. Some ideas: • Use the filtered rain in T3 first for plants, toilet and cleaning. • Move rain from T2 to T3 after each rain. • Water plants early in the morning.',[['c','Calculated'],['g','General info']],'Your usage + general tips');
    if(/why/.test(q))return R(`<b>${st.suggestion.title}.</b> ${st.suggestion.text}`,[['c','Calculated']],'Levels and last evaluation',{actions:[{label:'Open Control',go:'control'}]});
    return R("I'm not sure about that one. I can answer about your tanks, water quality, pumps, usage, reports and tips to save water.",[],'',{mood:'thinking'});
  }

  function get(r){
    const u=new URL(r,'http://x');const p=u.pathname,qs=u.searchParams;
    if(p==='/api/state')return estado();
    if(p.startsWith('/api/history/'))return historia(p.split('/').pop(),qs.get('range')||'24h');
    if(p==='/api/quality')return calidad(qs.get('var')||'ph');
    if(p==='/api/log')return [{when:'Today 09:52',event:'Filtered batch evaluated in T3: pH 6.8, 3.9 NTU → meets set criteria',source:'Rules'},{when:'Today 09:40',event:'P1 moved 0.8 L from T2 through the filter to T3',source:'Control system'},{when:'Nov 19 18:05',event:'Turbidity 7.8 NTU in T3 after storm → batch held, needs extra treatment',source:'Rules · alert sent'},{when:'Nov 19 16:40',event:'Rain event: T2 +1.6 L in 50 min',source:'Level sensor'}];
    if(p==='/api/usage')return uso(qs.get('period')||'week');
    if(p==='/api/alerts')return s.alerts;
    if(p==='/api/settings')return {...s.settings,mode:s.mode,telegram:{enabled:true,bot:'tlaloc_home_bot',linked:['Demo'],error:null},db:'Demo data (no server)'};
    if(p==='/api/lalo/chats')return {chats:s.chats,suggested:["What's in each tank?",'Why did P1 activate?','How can we use less?','How long could our water last?']};
    if(p.startsWith('/api/lalo/chats/'))return [{role:'user',text:'How are we using rainwater?'},{role:'lalo',...lalo('rain')},{role:'user',text:'How long could our water last?'},{role:'lalo',...lalo('how long')},{role:'user',text:'Can we drink the filtered rainwater?'},{role:'lalo',...lalo('drink')}];
    return {};
  }
  function post(r,d){
    const p=r.split('/').filter(Boolean);avanzar();
    if(r==='/api/tap/toggle'||r==='/api/supply')return tocar('app');
    if(r==='/api/tap/manual'){s.tap.manual=d.source;return {ok:true,msg:'Tap source: '+(d.source==='p2'?'filtered rain':'service water')}}
    if(r==='/api/tap/accept'){const src=d.source||sugerida();if(!src)return {ok:false,msg:'No source to accept'};s.tap.assist=src;s.tap.until=Date.now()+600000;return {ok:true,msg:`Tap will use ${src==='p2'?'filtered rain':'service water'} for 10 min`}}
    if(r==='/api/tap/clear'){s.tap.assist=null;return {ok:true,msg:'Accepted source cleared'}}
    if(r==='/api/mode'){s.mode=d.mode;s.tap.assist=null;return {ok:true,msg:'Mode: '+d.mode[0].toUpperCase()+d.mode.slice(1)}}
    if(r==='/api/pumps/stop_all'){for(const k in s.pumps)stop(k);return {ok:true,msg:'Stop sent to all pumps'}}
    if(p[1]==='pumps'){const b=p[2];if(p[3]==='stop'){stop(b);return {ok:true,msg:b.toUpperCase()+' stop sent'}}
      if(s.mode!=='manual')return {ok:false,msg:'Manual start only in Manual mode'};const l=lock(b);if(l)return {ok:false,msg:l};s.pumps[b]=Date.now();return {ok:true,msg:b.toUpperCase()+' start sent'}}
    if(r==='/api/supply'){const b=lock('p2')?'p3':'p2';if(lock(b))return {ok:false,msg:lock(b)};s.pumps[b]=Date.now();return {ok:true,msg:b.toUpperCase()+' started'}}
    if(p[1]==='requests'){s.req=false;if(p[3]==='authorize'){s.pumps.p1=Date.now();return {ok:true,msg:'P1 start sent'}}return {ok:true,msg:'Request declined'}}
    if(p[1]==='alerts'){const a=s.alerts.find(x=>x.id==p[2]);if(a)a.state={checked:'resolved',normal:'dismissed',accept:'accepted',dismiss:'dismissed'}[p[3]];return {ok:true,msg:'Saved'}}
    if(r==='/api/settings'){Object.assign(s.settings,d);if(d.mode)s.mode=d.mode;return {ok:true,msg:'Settings saved'}}
    if(r==='/api/telegram/code')return {ok:true,code:'482913',bot:'tlaloc_home_bot'};
    if(r==='/api/telegram/unlink')return {ok:true,msg:'Unlinked'};
    if(r==='/api/lalo/ask')return {ok:true,chat:99,answer:lalo(d.q||'')};
    return {ok:false,msg:'Not available in demo'};
  }
  return {get,post};
})();
