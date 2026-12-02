/* Tlaloc · conexión con el servidor (API REST). Si la página se abre con doble clic (file://)
   o con ?demo=1, usa datos de demostración (demo.js) con los números de los wireframes. */
const DEMO = location.protocol==='file:' || new URLSearchParams(location.search).has('demo');

const API={
  async get(ruta){
    if(DEMO) return Demo.get(ruta);
    const ctl=new AbortController();const t=setTimeout(()=>ctl.abort(),6000);
    try{
      const r=await fetch(ruta,{signal:ctl.signal,cache:'no-store'});
      if(!r.ok) throw new Error('HTTP '+r.status);
      return await r.json();
    }finally{clearTimeout(t)}
  },
  async post(ruta,datos){
    if(DEMO) return Demo.post(ruta,datos||{});
    const r=await fetch(ruta,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(datos||{})});
    let j={};try{j=await r.json()}catch(e){}
    if(!r.ok&&j.ok===undefined) j={ok:false,msg:'Server error '+r.status};
    return j;
  }
};

/* Hace una acción y avisa el resultado con un toast */
async function accion(ruta,datos,despues){
  try{
    const r=await API.post(ruta,datos);
    toast(r.msg||(r.ok?'Done':'Could not do that'),!r.ok);
    if(despues) despues(r);
    App.refrescar();
    return r;
  }catch(e){toast('The server is not responding',true)}
}
