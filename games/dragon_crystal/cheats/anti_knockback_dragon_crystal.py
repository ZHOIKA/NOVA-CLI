from alvo_jogo import get_pid
"""Remove empurrão e reação de dano do personagem local.

Com o jogo e frida-server abertos:
    python ~/MCP/cheats/anti_knockback_dragon_crystal.py

Ctrl+C desliga o hook. Não altera outros jogadores.
"""

import json
import subprocess
import sys
import time

import frida


PACKAGE="com.CrystalDev.DragonCrystalArena"
JS=r"""
recv('go',function(){try{
  const m=Process.findModuleByName('libil2cpp.so');
  if(!m)throw new Error('libil2cpp.so não carregou');
  const api=(n,r,a)=>new NativeFunction(m.findExportByName('il2cpp_'+n),r,a);
  const str=p=>p.isNull()?'':p.readCString();
  const domain=api('domain_get','pointer',[])();
  api('thread_attach','pointer',['pointer'])(domain);
  const assemblies=api('domain_get_assemblies','pointer',['pointer','pointer']);
  const image=api('assembly_get_image','pointer',['pointer']);
  const countClasses=api('image_get_class_count','uint',['pointer']);
  const classAt=api('image_get_class','pointer',['pointer','uint']);
  const className=api('class_get_name','pointer',['pointer']);
  const classNamespace=api('class_get_namespace','pointer',['pointer']);
  const methods=api('class_get_methods','pointer',['pointer','pointer']);
  const methodName=api('method_get_name','pointer',['pointer']);
  const count=Memory.alloc(Process.pointerSize);count.writeU64(0);
  const array=assemblies(domain,count),classes={};
  for(let a=0;a<Number(count.readU64());a++){
    const img=image(array.add(a*Process.pointerSize).readPointer());
    for(let i=0,n=countClasses(img);i<n;i++){
      const k=classAt(img,i);if(k.isNull())continue;
      const name=str(className(k));
      if(str(classNamespace(k))===''&&
         ['PlayerDamage','PlayerRigidbodyController','PlayerCollider','PlayerComponents'].includes(name))classes[name]=k;
    }
  }
  if(!classes.PlayerDamage||!classes.PlayerRigidbodyController||
     !classes.PlayerCollider||!classes.PlayerComponents)throw new Error('classes de reação não encontradas');
  const method=(klass,name)=>{
    const it=Memory.alloc(Process.pointerSize);it.writePointer(ptr(0));let x;
    while(!(x=methods(klass,it)).isNull())if(str(methodName(x))===name)return x;
    throw new Error('método ausente: '+name);
  };
  const proxyMI=method(classes.PlayerComponents,'get_IsProxy');
  const isProxy=new NativeFunction(proxyMI.readPointer(),'bool',['pointer','pointer']);
  const classOf=p=>{try{return str(className(p.readPointer()));}catch(_){return '';}};
  const localPlayer=player=>{try{
    if(classOf(player)!=='Player')return false;
    const components=player.add(224).readPointer();
    return classOf(components)==='PlayerComponents'&&!isProxy(components,proxyMI);
  }catch(_){return false;}};
  const localComponent=obj=>{try{
    const player=obj.add(32).readPointer();return localPlayer(player);
  }catch(_){return false;}};
  let logged=0;
  const block=(klass,name,event)=>{
    const mi=method(klass,name),ptr=mi.readPointer();
    const signature=['pointer','pointer','pointer'];
    const original=new NativeFunction(ptr,'void',signature);
    const replacement=new NativeCallback((self,arg,info)=>{
      try{if(localComponent(self)){
        if(logged++<25)send({event:event,player:self.add(32).readPointer().toString()});
        return;
      }}catch(e){if(logged++<25)send({event:'error',message:String(e)});}
      original(self,arg,info);
    },'void',signature);
    Interceptor.replace(ptr,replacement);
  };
  block(classes.PlayerDamage,'DoDamageEffect','blocked_effect');
  block(classes.PlayerRigidbodyController,'AddForce','blocked_force');
  const blockFloat=(klass,name,event)=>{
    const mi=method(klass,name),ptr=mi.readPointer();
    const signature=['pointer','float','pointer'];
    const original=new NativeFunction(ptr,'void',signature);
    const replacement=new NativeCallback((self,value,info)=>{
      try{if(logged<10)send({event:'horizontal_seen',value:value,local:localComponent(self)});
      if(localComponent(self)){
        if(logged++<25)send({event:event,player:self.add(32).readPointer().toString(),value:value});
        return;
      }}catch(e){if(logged++<25)send({event:'error',message:String(e)});}
      original(self,value,info);
    },'void',signature);
    Interceptor.replace(ptr,replacement);
  };
  blockFloat(classes.PlayerRigidbodyController,'AddHorizontalForce','blocked_horizontal');
  const blockNoArg=(klass,name,event)=>{
    const mi=method(klass,name),ptr=mi.readPointer();
    const signature=['pointer','pointer'];
    const original=new NativeFunction(ptr,'void',signature);
    const replacement=new NativeCallback((self,info)=>{
      try{if(localComponent(self)){
        if(logged++<25)send({event:event,player:self.add(32).readPointer().toString()});
        return;
      }}catch(e){if(logged++<25)send({event:'error',message:String(e)});}
      original(self,info);
    },'void',signature);
    Interceptor.replace(ptr,replacement);
  };
  blockNoArg(classes.PlayerDamage,'Recompose','blocked_recompose');
  blockNoArg(classes.PlayerDamage,'OnDamageFloor','blocked_floor');
  const colliderLocal=obj=>{try{
    const c=obj.add(40).readPointer();
    return classOf(c)==='PlayerComponents'&&!isProxy(c,proxyMI);
  }catch(_){return false;}};
  for(const name of ['OnCollisionEnter2D','OnTriggerEnter2D']){
    Interceptor.attach(method(classes.PlayerCollider,name).readPointer(),{
      onEnter(args){if(colliderLocal(args[0]))args[0].add(60).writeU8(1);}
    });
  }
  send({event:'ready',message:'Bloqueio de empurrão e reação local ativo.'});
}catch(e){send({event:'error',message:String(e),stack:e.stack});}});
"""


def main():
    pid = get_pid()
    device=frida.get_device_manager().add_remote_device('127.0.0.1:27042')
    session=device.attach(pid);script=session.create_script(JS)
    script.on('message',lambda m,d:print(json.dumps(m.get('payload',m),ensure_ascii=False),flush=True))
    try:
        script.load();script.post({'type':'go'})
        while True:time.sleep(1)
    except KeyboardInterrupt:print('Anti knockback desligado.')
    finally:script.unload();session.detach()
    return 0

if __name__=='__main__':sys.exit(main())
