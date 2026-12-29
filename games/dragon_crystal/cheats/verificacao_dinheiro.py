from alvo_jogo import get_pid
"""Verificação do fluxo de dinheiro.

Não altera saldo. Apenas registra chamadas de compra/saldo enquanto o jogo roda.
Use com o jogo e frida-server abertos e faça uma compra para capturar o fluxo.

Ctrl+C encerra a verificação.
"""

import json
import subprocess
import sys
import time

import frida

PACKAGE = "com.CrystalDev.DragonCrystalArena"
JS = r'''
const m = Process.findModuleByName("libil2cpp.so");
if (!m) throw Error("libil2cpp.so ausente");
const api = (n,r,a) => new NativeFunction(m.getExportByName("il2cpp_"+n),r,a);
const d = api("domain_get","pointer",[])();
api("thread_attach","pointer",["pointer"])(d);
const ac = Memory.alloc(Process.pointerSize); ac.writePointer(ptr(0));
const aa = api("domain_get_assemblies","pointer",["pointer","pointer"])(d,ac);
const image = api("assembly_get_image","pointer",["pointer"]);
const count = api("image_get_class_count","uint",["pointer"]);
const klass = api("image_get_class","pointer",["pointer","uint"]);
const cname = api("class_get_name","pointer",["pointer"]);
const methods = api("class_get_methods","pointer",["pointer","pointer"]);
const mname = api("method_get_name","pointer",["pointer"]);
const cs = p => p.isNull() ? "" : p.readCString();
function findClass(w){
  for(let a=0;a<Number(ac.readU64());a++){
    const img=image(aa.add(a*Process.pointerSize).readPointer());
    for(let i=0,n=count(img);i<n;i++){
      const k=klass(img,i);
      if(!k.isNull() && cs(cname(k))===w) return k;
    }
  }
  throw Error(w+" ausente");
}
function findMethod(k,w){
  const it=Memory.alloc(Process.pointerSize); it.writePointer(ptr(0));
  let mi;
  while(!(mi=methods(k,it)).isNull())
    if(cs(mname(mi))===w) return mi;
  throw Error(w+" ausente");
}
const D = findClass("Dinheiro");
const names = ["Pagar","MoneyHackCheck","SetDinheiroBackup","GetDinheiroBackup","Adicionar","AdicionarDinheiroAcumulado","PagarDinheiroAcumulado"];
for(const name of names){
  try{
    const fn = findMethod(D,name).readPointer();
    Interceptor.attach(fn,{
      onEnter(args){ send({event:"call",name, self:args[0].toString()}); },
      onLeave(ret){ send({event:"return",name,ret:ret.toString()}); }
    });
  }catch(e){
    send({event:"missing",name,error:String(e)});
  }
}
send({event:"ready",message:"Verificação ativa. Faça uma compra para capturar o fluxo."});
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
    script.on("message", lambda m,d: print(
        json.dumps(m.get("payload",m), ensure_ascii=False), flush=True))
    try:
        script.load()
        while not session.is_detached:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Verificação desligada.")
    finally:
        try: script.unload()
        except Exception: pass
        try: session.detach()
        except Exception: pass
    return 0

if __name__ == "__main__":
    sys.exit(main())
