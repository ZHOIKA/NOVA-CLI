from alvo_jogo import get_pid
"""Pulo maior para o jogador local.

Com o jogo e frida-server abertos:
    python ~/NOVA-CLI/games/dragon_crystal/cheats/pulo_grande.py

Ctrl+C desliga o hook. Atua apenas no processo atual do jogo.
"""

import json
import subprocess
import sys
import time

import frida


MULTIPLIER = 1.8
JS = r'''
const MULTIPLIER = 1.8;
const m = Process.findModuleByName("libil2cpp.so");
if (!m) throw Error("libil2cpp.so ausente");
const api=(n,r,a)=>new NativeFunction(m.getExportByName("il2cpp_"+n),r,a);
const cs=p=>p.isNull()?"":p.readCString();
const d=api("domain_get","pointer",[])();
api("thread_attach","pointer",["pointer"])(d);
const ac=Memory.alloc(Process.pointerSize); ac.writePointer(ptr(0));
const ass=api("domain_get_assemblies","pointer",["pointer","pointer"])(d,ac);
const image=api("assembly_get_image","pointer",["pointer"]);
const count=api("image_get_class_count","uint",["pointer"]);
const klass=api("image_get_class","pointer",["pointer","uint"]);
const cname=api("class_get_name","pointer",["pointer"]);
const methods=api("class_get_methods","pointer",["pointer","pointer"]);
const mname=api("method_get_name","pointer",["pointer"]);
function findClass(w){
  for(let a=0;a<Number(ac.readU64());a++){
    const img=image(ass.add(a*Process.pointerSize).readPointer());
    for(let i=0,n=count(img);i<n;i++){
      const k=klass(img,i); if(!k.isNull() && cs(cname(k))===w) return k;
    }
  }
  throw Error(w+" ausente");
}
function findMethod(K,w){
  const it=Memory.alloc(Process.pointerSize); it.writePointer(ptr(0));
  let mi;
  while(!(mi=methods(K,it)).isNull()) if(cs(mname(mi))===w) return mi;
  throw Error(w+" ausente");
}
const PC=findClass("PlayerComponents");
const RB=findClass("PlayerRigidbodyController");
const proxyMI=findMethod(PC,"get_IsProxy");
const yMI=findMethod(RB,"UpdateYSpeed");
const isProxy=new NativeFunction(proxyMI.readPointer(),"bool",["pointer","pointer"]);
const original=new NativeFunction(yMI.readPointer(),"void",["pointer","float","pointer"]);
let seen=0;
function isLocal(self){
  try{
    const player=self.add(0x20).readPointer();
    if(player.isNull()) return false;
    const comps=player.add(0xE0).readPointer();
    if(comps.isNull()) return false;
    return !isProxy(comps,proxyMI);
  }catch(_){ return false; }
}
const replacement=new NativeCallback(function(self,speed,method){
  if(!isLocal(self) || !Number.isFinite(speed) || speed<=0)
    return original(self,speed,method);
  const boosted=speed*MULTIPLIER;
  if(seen++<30) send({event:"pulo_local",antes:speed,depois:boosted});
  return original(self,boosted,method);
},"void",["pointer","float","pointer"]);
Interceptor.replace(yMI.readPointer(),replacement);
send({event:"ativo",multiplicador:MULTIPLIER});
'''


def main():
    try:
        pid = get_pid()
    except (subprocess.CalledProcessError, IndexError, RuntimeError) as exc:
        print(f"Não foi possível localizar o jogo: {exc}")
        return 1
    device = frida.get_device_manager().add_remote_device("127.0.0.1:27042")
    session = device.attach(pid)
    script = session.create_script(JS)
    script.on("message", lambda m, d: print(
        json.dumps(m.get("payload", m), ensure_ascii=False), flush=True))
    try:
        script.load()
        while not session.is_detached:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Pulo maior desligado.")
    finally:
        try:
            script.unload()
        except Exception:
            pass
        try:
            session.detach()
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
