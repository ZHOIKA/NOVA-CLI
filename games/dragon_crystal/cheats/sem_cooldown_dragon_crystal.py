from alvo_jogo import get_pid
"""Zera cooldowns locais e libera reutilização de técnicas no jogo.

Com o jogo e frida-server abertos:
    python ~/MCP/cheats/sem_cooldown_dragon_crystal.py

Ctrl+C desliga o hook. Não altera temporizadores remotos.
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
const api=(n,r,a)=>new NativeFunction(m.findExportByName('il2cpp_'+n),r,a),s=p=>p.isNull()?'':p.readCString();
const d=api('domain_get','pointer',[])();api('thread_attach','pointer',['pointer'])(d);
const as=api('domain_get_assemblies','pointer',['pointer','pointer']),im=api('assembly_get_image','pointer',['pointer']),nc=api('image_get_class_count','uint',['pointer']),cl=api('image_get_class','pointer',['pointer','uint']),cn=api('class_get_name','pointer',['pointer']),ns=api('class_get_namespace','pointer',['pointer']),ms=api('class_get_methods','pointer',['pointer','pointer']),mn=api('method_get_name','pointer',['pointer']);
const cp=Memory.alloc(8);cp.writeU64(0);const arr=as(d,cp),classes={};
for(let a=0;a<Number(cp.readU64());a++){const img=im(arr.add(a*8).readPointer());for(let i=0,n=nc(img);i<n;i++){const k=cl(img,i);if(k.isNull())continue;const name=s(cn(k));if(s(ns(k))===''&&['PlayerEnergize','PlayerComponents','PlayerComponent','PlayerInput','LocalUpdate','CooldownConfig','PlayerTechnique','PlayerSpecial','PlayerSpecialProperty','BaseTechniqueProperty','PlayerTeleport'].includes(name))classes[name]=k;}}
const method=(k,name)=>{const it=Memory.alloc(8);it.writePointer(ptr(0));let x;while(!(x=ms(k,it)).isNull())if(s(mn(x))===name)return x;throw new Error(name);};
const proxyMI=method(classes.PlayerComponents,'get_IsProxy'),isProxy=new NativeFunction(proxyMI.readPointer(),'bool',['pointer','pointer']);
const classOf=p=>{try{return s(cn(p.readPointer()));}catch(_){return '';}};
const localPlayer=p=>{try{const c=p.add(224).readPointer();return classOf(p)==='Player'&&classOf(c)==='PlayerComponents'&&!isProxy(c,proxyMI);}catch(_){return false;}};
let logs=0;
const assignExport=m.findExportByName('il2cpp_class_is_assignable_from');
const assign=assignExport?new NativeFunction(assignExport,'bool',['pointer','pointer']):null;
const configured=new Set();
const prepareTechniques=p=>{try{
 const components=p.add(224).readPointer();
 const part=components.add(48).readPointer();
 if(classOf(part)!=='PlayerComponent')return;
 const tech=part.add(96).readPointer();
 if(classOf(tech)!=='PlayerTechnique')return;
 tech.add(88).writeU8(0);
 const list=tech.add(40).readPointer();if(list.isNull())return;
 const size=list.add(24).readS32();if(size<0||size>100)return;
 const items=list.add(16).readPointer();
 for(let i=0;i<size;i++){
   const prop=items.add(32+i*Process.pointerSize).readPointer();
   if(prop.isNull()||!assign||!assign(classes.BaseTechniqueProperty,prop.readPointer()))continue;
   const key=prop.toString(),first=!configured.has(key);
   prop.add(48).writeU8(0);
   prop.add(52).writeFloat(0);
   prop.add(56).writeU8(0);
   prop.add(60).writeFloat(0);
   prop.add(76).writeU8(1);
   prop.add(80).writeS32(9999);
   configured.add(key);
   if(first&&logs++<25)send({event:'technique_ready',property:key});
 }
}catch(e){if(logs++<25)send({event:'error',message:String(e)});}};
const resetPlayer=p=>{try{
 if(!localPlayer(p))return;
 prepareTechniques(p);
 const update=p.add(272).readPointer();if(classOf(update)!=='LocalUpdate')return;
 const list=update.add(48).readPointer();if(list.isNull())return;
 const size=list.add(24).readS32();if(size<0||size>100)return;
 const items=list.add(16).readPointer();
 let changed=0;
 for(let i=0;i<size;i++){
   const cd=items.add(32+i*Process.pointerSize).readPointer();
   if(classOf(cd)!=='CooldownConfig')continue;
   const timer=cd.add(24).readFloat();
   if(Number.isFinite(timer)&&timer>0&&timer<10000){cd.add(24).writeFloat(0);changed++;}
 }
 if(changed&&logs++<25)send({event:'cooldowns_reset',count:changed,total:size,player:p.toString()});
}catch(e){if(logs++<25)send({event:'error',message:String(e)});}};
Interceptor.attach(method(classes.PlayerEnergize,'DoUpdate').readPointer(),{
 onEnter(args){try{resetPlayer(args[0].add(32).readPointer());}catch(_){}}
});
const localTechnique=o=>{try{return classOf(o)==='PlayerTechnique'&&localPlayer(o.add(32).readPointer());}catch(_){return false;}};
for(const name of ['UseTechnique','OnFinishTechnique','ChangeTechnique']){
 Interceptor.attach(method(classes.PlayerTechnique,name).readPointer(),{
  onEnter(args){if(localTechnique(args[0]))args[0].add(88).writeU8(0);}
 });
}
const canMI=method(classes.PlayerSpecial,'CanSpecial');
Interceptor.attach(canMI.readPointer(),{
 onEnter(args){this.local=classOf(args[0])==='PlayerSpecial'&&localPlayer(args[0].add(32).readPointer());
   this.prop=args[1];},
 onLeave(ret){if(!this.local||ret.toInt32()!==0)return;
   try{if(!this.prop.isNull()&&classOf(this.prop)==='PlayerSpecialProperty'&&this.prop.add(88).readU8()===0){
     ret.replace(1);if(logs++<25)send({event:'special_ready'});
   }}catch(_){}
 }
});
// O botão pode recusar o especial antes de chamar PlayerSpecial.CanSpecial.
// Nesse caso executa o mesmo DoSpecial usado no primeiro toque aceito.
const specialMI=method(classes.PlayerSpecial,'DoSpecial');
const doSpecial=new NativeFunction(specialMI.readPointer(),'void',['pointer','int','pointer']);
const specials=new Map();
Interceptor.attach(specialMI.readPointer(),{
 onEnter(args){try{const player=args[0].add(32).readPointer();if(localPlayer(player))specials.set(player.toString(),args[0]);}catch(_){}}
});
Interceptor.attach(method(classes.PlayerInput,'TrySpecial').readPointer(),{
 onEnter(args){this.input=args[0];this.id=args[1].toInt32();this.local=localPlayer(this.input.add(32).readPointer());},
 onLeave(ret){if(!this.local||ret.toInt32()!==0||this.id<0||this.id>16)return;
   try{const player=this.input.add(32).readPointer();const special=specials.get(player.toString());
     if(!special){if(logs++<25)send({event:'power_pending',id:this.id});return;}
     doSpecial(special,this.id,specialMI);ret.replace(1);
     if(logs++<25)send({event:'power_retry',id:this.id});
   }catch(e){if(logs++<25)send({event:'power_error',message:String(e)});}
 }
});
const techniqueUseMI=method(classes.PlayerTechnique,'UseTechnique');
const techniqueUse=new NativeFunction(techniqueUseMI.readPointer(),'void',['pointer','pointer']);
Interceptor.attach(method(classes.PlayerInput,'TryUseTechnique').readPointer(),{
 onEnter(args){this.input=args[0];this.local=localPlayer(this.input.add(32).readPointer());},
 onLeave(ret){if(!this.local||ret.toInt32()!==0)return;
  try{const p=this.input.add(32).readPointer(),c=p.add(224).readPointer(),part=c.add(48).readPointer(),tech=part.add(96).readPointer();
   if(classOf(tech)==='PlayerTechnique'){tech.add(88).writeU8(0);techniqueUse(tech,techniqueUseMI);ret.replace(1);if(logs++<25)send({event:'technique_retry'});}
  }catch(e){if(logs++<25)send({event:'technique_error',message:String(e)});}
 }
});
send({event:'ready',message:'Cooldowns locais zerados; especiais e técnicas preparados.'});
}catch(e){send({event:'error',message:String(e),stack:e.stack});}});
"""


def main():
    pid = get_pid()
    dev=frida.get_device_manager().add_remote_device('127.0.0.1:27042')
    session=dev.attach(pid);script=session.create_script(JS)
    script.on('message',lambda m,d:print(json.dumps(m.get('payload',m),ensure_ascii=False),flush=True))
    try:
        script.load();script.post({'type':'go'})
        while True:time.sleep(1)
    except KeyboardInterrupt:print('Cooldowns restaurados após reiniciar a partida.')
    finally:script.unload();session.detach()
    return 0

if __name__=='__main__':sys.exit(main())
