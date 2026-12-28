from alvo_jogo import get_pid
import frida, subprocess, time, json

PACKAGE = "com.CrystalDev.DragonCrystalArena"
MULTIPLIER = 5.0

pid = get_pid()

JS = r"""
const MULTIPLIER = 5.0;

const m = Process.findModuleByName("libil2cpp.so");
if (!m) throw Error("libil2cpp.so ausente");

const api = (n,r,a) =>
  new NativeFunction(m.getExportByName("il2cpp_"+n), r, a);

const cs = p => p.isNull() ? "" : p.readCString();

const d = api("domain_get","pointer",[])();
api("thread_attach","pointer",["pointer"])(d);

const ac = Memory.alloc(Process.pointerSize);
ac.writePointer(ptr(0));

const ass = api(
  "domain_get_assemblies","pointer",["pointer","pointer"]
)(d,ac);

const image = api("assembly_get_image","pointer",["pointer"]);
const count = api("image_get_class_count","uint",["pointer"]);
const klass = api("image_get_class","pointer",["pointer","uint"]);
const cname = api("class_get_name","pointer",["pointer"]);
const cns = api("class_get_namespace","pointer",["pointer"]);
const methods = api("class_get_methods","pointer",["pointer","pointer"]);
const mname = api("method_get_name","pointer",["pointer"]);

let PC = null;
let PA = null;

for(let a=0; a<Number(ac.readU64()) && (!PC || !PA); a++){
  const img = image(ass.add(a*Process.pointerSize).readPointer());

  for(let i=0,n=count(img); i<n; i++){
    const k = klass(img,i);
    if(k.isNull()) continue;

    const nme = cs(cname(k));
    const ns = cs(cns(k));

    if(ns === "" && nme === "PlayerComponents") PC = k;
    if(ns === "" && nme === "PlayerAttributes") PA = k;
  }
}

if(!PC || !PA)
  throw Error("PlayerComponents/PlayerAttributes ausentes");

function findMethod(klassPtr, wanted){
  const it = Memory.alloc(Process.pointerSize);
  it.writePointer(ptr(0));

  let mi;
  while(!(mi = methods(klassPtr,it)).isNull()){
    if(cs(mname(mi)) === wanted) return mi;
  }

  throw Error(wanted + " ausente");
}

const proxyMI = findMethod(PC,"get_IsProxy");
const moveMI = findMethod(PA,"get_MoveSpeed");

const isProxy = new NativeFunction(
  proxyMI.readPointer(),
  "bool",
  ["pointer","pointer"]
);

let localAttributes = ptr(0);
let seen = 0;

function isLocalAttributes(p){
  try{
    if(p.isNull() || !p.readPointer().equals(PA))
      return false;
    return p.equals(localAttributes);
  }catch(_){
    return false;
  }
}

// Captura o PlayerAttributes do jogador local através de PlayerComponents._attributes.
// PlayerComponents._attributes fica em +0x38.
Interceptor.attach(moveMI.readPointer(), {
  onEnter(args){
    try{
      if(localAttributes.isNull() || !isLocalAttributes(args[0]))
        return;
    }catch(_){}
  },
  onLeave(ret){
    if(localAttributes.isNull() || ret.isNull())
      return;

    try{
      const before = ret.readFloat();
      if(!Number.isFinite(before))
        return;

      const buf = new ArrayBuffer(4);
      const dv = new DataView(buf);
      dv.setFloat32(0, before * MULTIPLIER, true);
      const bits = dv.getUint32(0, true);
      ret.replace(ptr(bits));

      if(seen++ < 15){
        send({
          event:"velocidade_local",
          antes:before,
          depois:before * MULTIPLIER
        });
      }
    }catch(e){
      if(seen < 3)
        send({event:"error",message:String(e)});
    }
  }
});

// Encontra o PlayerComponents local sempre que UpdateName é chamado.
const updateMI = findMethod(PC,"UpdateName");

Interceptor.attach(updateMI.readPointer(), {
  onEnter(args){
    try{
      const pc = args[0];
      if(pc.isNull() || !pc.readPointer().equals(PC))
        return;

      if(isProxy(pc,proxyMI))
        return;

      const attrs = pc.add(0x38).readPointer();

      if(!attrs.isNull() && attrs.readPointer().equals(PA))
        localAttributes = attrs;

    }catch(_){}
  }
});

send({
  event:"ativo",
  multiplicador:MULTIPLIER
});
"""

device = frida.get_device_manager().add_remote_device("127.0.0.1:27042")
session = device.attach(pid)
script = session.create_script(JS)

script.on(
    "message",
    lambda m,d: print(
        json.dumps(m.get("payload",m), ensure_ascii=False),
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
    try: script.unload()
    except Exception: pass
    try: session.detach()
    except Exception: pass
