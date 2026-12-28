from alvo_jogo import get_pid
import frida, subprocess, time, json

PACKAGE="com.CrystalDev.DragonCrystalArena"
FORCE=20.0
INTERVAL=0.12

pid = get_pid()

JS=r"""
const FORCE=20.0;
const INTERVAL_MS=120;

const m=Process.findModuleByName("libil2cpp.so");
if(!m)throw Error("libil2cpp.so ausente");

const api=(n,r,a)=>new NativeFunction(
  m.getExportByName("il2cpp_"+n),r,a
);
const cs=p=>p.isNull()?"":p.readCString();

const d=api("domain_get","pointer",[])();
api("thread_attach","pointer",["pointer"])(d);

const ac=Memory.alloc(Process.pointerSize);
ac.writePointer(ptr(0));

const ass=api(
  "domain_get_assemblies","pointer",["pointer","pointer"]
)(d,ac);

const image=api("assembly_get_image","pointer",["pointer"]);
const count=api("image_get_class_count","uint",["pointer"]);
const klass=api("image_get_class","pointer",["pointer","uint"]);
const cname=api("class_get_name","pointer",["pointer"]);
const cns=api("class_get_namespace","pointer",["pointer"]);
const methods=api("class_get_methods","pointer",["pointer","pointer"]);
const mname=api("method_get_name","pointer",["pointer"]);

let PC=null;
let RB=null;
let Player=null;

for(let a=0;a<Number(ac.readU64())&&(!PC||!RB||!Player);a++){
  const img=image(ass.add(a*Process.pointerSize).readPointer());

  for(let i=0,n=count(img);i<n;i++){
    const k=klass(img,i);
    if(k.isNull())continue;

    const nme=cs(cname(k));
    const ns=cs(cns(k));

    if(ns===""&&nme==="PlayerComponents")PC=k;
    if(ns===""&&nme==="PlayerRigidbodyController")RB=k;
    if(ns===""&&nme==="Player")Player=k;
  }
}

if(!PC||!RB||!Player)
  throw Error("Classes necessárias ausentes");

function findMethod(klassPtr,wanted){
  const it=Memory.alloc(Process.pointerSize);
  it.writePointer(ptr(0));

  let mi;
  while(!(mi=methods(klassPtr,it)).isNull()){
    if(cs(mname(mi))===wanted)return mi;
  }

  throw Error(wanted+" ausente");
}

const proxyMI=findMethod(PC,"get_IsProxy");
const addForceMI=findMethod(RB,"AddHorizontalForce");

const proxy=new NativeFunction(
  proxyMI.readPointer(),
  "bool",
  ["pointer","pointer"]
);

const addForce=new NativeFunction(
  addForceMI.readPointer(),
  "void",
  ["pointer","float","pointer"]
);

let localRB=ptr(0);
let hits=0;

function captureLocal(pc){
  try{
    if(pc.isNull()||!pc.readPointer().equals(PC))return;
    if(proxy(pc,proxyMI))return;

    // PlayerComponents._player @ 0x40
    const player=pc.add(0x40).readPointer();
    if(player.isNull()||!player.readPointer().equals(Player))return;

    // Player._rigidbody @ 0xF8
    const rb=player.add(0xF8).readPointer();

    if(!rb.isNull()&&rb.readPointer().equals(RB))
      localRB=rb;
  }catch(_){}
}

// Captura quando o jogador local atualiza o nome.
const updateMI=findMethod(PC,"UpdateName");

Interceptor.attach(updateMI.readPointer(),{
  onEnter(args){
    captureLocal(args[0]);
  }
});

function pulse(){
  if(localRB.isNull())return;

  try{
    addForce(localRB,FORCE,addForceMI);

    if(hits++<10){
      send({
        event:"impulso_local",
        force:FORCE
      });
    }
  }catch(e){
    if(hits<3)
      send({event:"error",message:String(e)});
  }
}

setInterval(pulse,INTERVAL_MS);

send({
  event:"ready",
  force:FORCE,
  intervalMs:INTERVAL_MS,
  scope:"local_only"
});
"""

dev=frida.get_device_manager().add_remote_device("127.0.0.1:27042")
session=dev.attach(pid)
script=session.create_script(JS)

script.on(
  "message",
  lambda m,d:print(
    json.dumps(m.get("payload",m),ensure_ascii=False),
    flush=True
  )
)

script.load()

try:
  while not session.is_detached:
    time.sleep(1)
except KeyboardInterrupt:
  pass
finally:
  try:script.unload()
  except:pass
  try:session.detach()
  except:pass
