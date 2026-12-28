from alvo_jogo import get_pid
"""Vida infinita em partidas normais e salas hitkill.

Com o jogo e frida-server abertos:
    python ~/MCP/cheats/vida_infinita_dragon_crystal.py

Ctrl+C desliga o hook. Atua apenas no processo atual do jogo.
"""

import json
import subprocess
import sys
import time

import frida


PACKAGE = "com.CrystalDev.DragonCrystalArena"
JS = r"""
recv('go', function () {
  try {
    const m = Process.findModuleByName('libil2cpp.so');
    if (!m) throw new Error('libil2cpp.so não carregou');
    const api = (n,r,a) => new NativeFunction(m.findExportByName('il2cpp_'+n),r,a);
    const s = p => p.isNull() ? '' : p.readCString();
    const domain = api('domain_get','pointer',[])();
    api('thread_attach','pointer',['pointer'])(domain);
    const assemblies = api('domain_get_assemblies','pointer',['pointer','pointer']);
    const image = api('assembly_get_image','pointer',['pointer']);
    const countClasses = api('image_get_class_count','uint',['pointer']);
    const classAt = api('image_get_class','pointer',['pointer','uint']);
    const className = api('class_get_name','pointer',['pointer']);
    const classNamespace = api('class_get_namespace','pointer',['pointer']);
    const methods = api('class_get_methods','pointer',['pointer','pointer']);
    const methodName = api('method_get_name','pointer',['pointer']);
    const count = Memory.alloc(Process.pointerSize);count.writeU64(0);
    const array = assemblies(domain,count),classes={};
    for(let a=0;a<Number(count.readU64());a++) {
      const img=image(array.add(a*Process.pointerSize).readPointer());
      for(let i=0,n=countClasses(img);i<n;i++) {
        const k=classAt(img,i);if(k.isNull())continue;
        const name=s(className(k));
        if(s(classNamespace(k))==='' && (name==='PlayerLife'||name==='CustomFloat'||name==='PlayerDeath'||name==='Player'))classes[name]=k;
      }
    }
    if(!classes.PlayerLife||!classes.CustomFloat)throw new Error('classes de vida não encontradas');
    const method=(klass,name)=>{
      const it=Memory.alloc(Process.pointerSize);it.writePointer(ptr(0));let x;
      while(!(x=methods(klass,it)).isNull())if(s(methodName(x))===name)return x;
      throw new Error('método ausente: '+name);
    };
    const setMI=method(classes.CustomFloat,'SetValue');
    const getMI=method(classes.CustomFloat,'GetValue');
    const set=new NativeFunction(setMI.readPointer(),'void',['pointer','float','pointer']);
    const get=new NativeFunction(getMI.readPointer(),'float',['pointer','pointer']);
    const local=o=>{try{
      if(o.isNull()||!o.readPointer().equals(classes.PlayerLife))return false;
      if(o.add(68).readU8()!==1||o.add(56).readFloat()<=0)return false;
      const c=o.add(48).readPointer();
      return !c.isNull()&&c.readPointer().equals(classes.CustomFloat);
    }catch(_){return false;}};
    let hits=0;
    const heal=(o,source)=>{try{
      const c=o.add(48).readPointer(),before=get(c,getMI);
      set(c,1.0,setMI);
      if(hits++<20)send({event:'protected',source:source,before:before,
          after:get(c,getMI),player:o.toString()});
    }catch(e){if(hits++<20)send({event:'error',message:String(e)});}};
    const hook=name=>Interceptor.attach(method(classes.PlayerLife,name).readPointer(),{
      onEnter(args){this.target=local(args[0])?args[0]:null;
        if(this.target)heal(this.target,name+':before');},
      onLeave(){if(this.target)heal(this.target,name+':after');}
    });
    hook('CheckLife');
    const localDeath=o=>{try{
      const p=o.add(32).readPointer(),c=p.add(224).readPointer();
      return !c.isNull()&&c.add(152).readU8()===0;
    }catch(_){return false;}};
    const deathMI=method(classes.PlayerDeath,'Death');
    const deathOriginal=new NativeFunction(deathMI.readPointer(),'void',['pointer','pointer']);
    Interceptor.replace(deathMI.readPointer(),new NativeCallback((self,info)=>{
      if(localDeath(self)){const p=self.add(32).readPointer(),c=p.add(224).readPointer(),part=c.add(48).readPointer();heal(part.add(48).readPointer(),'Death:blocked');return;}
      deathOriginal(self,info);
    },'void',['pointer','pointer']));
    const damageMI=method(classes.PlayerLife,'DoDamage');
    const signature=['pointer','float','int','pointer','pointer'];
    let original;
    const replacement=new NativeCallback((self,amount,source,callback,info)=>{
      try {
        if(local(self)) {
          heal(self,'DoDamage:blocked');
          if(hits++<20)send({event:'blocked',amount:amount,player:self.toString()});
          return;
        }
      }catch(e){if(hits++<20)send({event:'error',message:String(e)});}
      original(self,amount,source,callback,info);
    },'void',signature);
    const trampoline=Interceptor.replaceFast(damageMI.readPointer(),replacement);
    original=new NativeFunction(trampoline,'void',signature);
    send({event:'ready',message:'Dano local bloqueado antes da lógica de morte.'});
  }catch(e){send({event:'error',message:String(e),stack:e.stack});}
});
"""


def main():
    try:
        pid = get_pid()
    except (subprocess.CalledProcessError, IndexError):
        print("Abra Dragon Crystal Arena primeiro.")
        return 1
    device = frida.get_device_manager().add_remote_device("127.0.0.1:27042")
    session = device.attach(pid)
    script = session.create_script(JS)
    script.on("message", lambda m,d: print(
        json.dumps(m.get("payload", m), ensure_ascii=False), flush=True))
    try:
        script.load();script.post({"type":"go"})
        while True:time.sleep(1)
    except KeyboardInterrupt:
        print("Proteção desligada.")
    finally:
        script.unload();session.detach()
    return 0


if __name__ == "__main__":
    sys.exit(main())
