from alvo_jogo import get_pid
import frida, subprocess, time, json

PACKAGE="com.CrystalDev.DragonCrystalArena"
SCALE=2.0

pid = get_pid()

JS=r"""
const SCALE=2.0;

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

let Outfit=null, PC=null, Transform=null;

for(let a=0;a<Number(ac.readU64())&&(!Outfit||!PC||!Transform);a++){
  const img=image(ass.add(a*Process.pointerSize).readPointer());

  for(let i=0,n=count(img);i<n;i++){
    const k=klass(img,i);
    if(k.isNull())continue;

    const nme=cs(cname(k));
    const ns=cs(cns(k));

    if(ns===""&&nme==="CharacterOutfit")Outfit=k;
    if(ns===""&&nme==="PlayerComponent")PC=k;
    if(ns==="UnityEngine"&&nme==="Transform")Transform=k;
  }
}

if(!Outfit||!PC||!Transform)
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

const configureMI=findMethod(Outfit,"ConfigureRenderer");
const setScaleMI=findMethod(Transform,"set_localScale");

const setScale=new NativeFunction(
  setScaleMI.readPointer(),
  "void",
  ["pointer","pointer","pointer"]
);

let applied=0;

Interceptor.attach(configureMI.readPointer(),{
  onEnter(args){
    try{
      const outfit=args[0];
      if(outfit.isNull())return;

      // CharacterOutfit.parent @ 0x30
      const parent=outfit.add(0x30).readPointer();
      if(parent.isNull())return;

      // CharacterOutfit._instance @ 0x28
      const instance=outfit.add(0x28).readPointer();
      if(instance.isNull()||!instance.readPointer().equals(PC))return;

      // PlayerComponent.isProxy @ 0x98
      if(instance.add(0x98).readU8()!==0)return;

      const v=Memory.alloc(12);
      v.writeFloat(SCALE);
      v.add(4).writeFloat(SCALE);
      v.add(8).writeFloat(1.0);

      setScale(parent,v,setScaleMI);
      applied++;

      if(applied<=10){
        send({
          event:"tamanho_local_aplicado",
          scale:[SCALE,SCALE,1]
        });
      }
    }catch(e){
      if(applied<3)send({event:"error",message:String(e)});
    }
  }
});

send({
  event:"ready",
  scale:SCALE,
  target:"CharacterOutfit.parent",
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
