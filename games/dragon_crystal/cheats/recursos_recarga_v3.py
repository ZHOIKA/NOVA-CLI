from alvo_jogo import get_pid
"""Mantém ST e energia cheias para o personagem local.

Com o jogo e frida-server abertos:
    python ~/MCP/cheats/recursos_recarga_v3.py

Ctrl+C desliga o hook. Apenas a partida atual é afetada.
"""

import json
import subprocess
import sys
import time

import frida


PACKAGE="com.CrystalDev.DragonCrystalArena"
JS=r"""
recv('go',function(){try{
  const module=Process.findModuleByName('libil2cpp.so');
  if(!module)throw new Error('libil2cpp.so não carregou');
  const api=(n,r,a)=>new NativeFunction(module.findExportByName('il2cpp_'+n),r,a);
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
  const methodParamCount=api('method_get_param_count','uint',['pointer']);
  const count=Memory.alloc(Process.pointerSize);count.writeU64(0);
  const array=assemblies(domain,count),classes={};
  for(let a=0;a<Number(count.readU64());a++){
    const img=image(array.add(a*Process.pointerSize).readPointer());
    for(let i=0,n=countClasses(img);i<n;i++){
      const k=classAt(img,i);if(k.isNull())continue;
      const name=str(className(k));
      const space=str(classNamespace(k));
      if((space===''&&(name==='PlayerEnergize'||name==='PlayerComponents'||name==='CustomFloat'))||
         (space==='CodeStage.AntiCheat.ObscuredTypes'&&name==='ObscuredFloat'))classes[name]=k;
    }
  }
  if(!classes.PlayerEnergize||!classes.PlayerComponents)
    throw new Error('classes de energia não encontradas');
  const method=(klass,name,argc)=>{
    const it=Memory.alloc(Process.pointerSize);it.writePointer(ptr(0));let x;
    while(!(x=methods(klass,it)).isNull())
      if(str(methodName(x))===name&&(argc===undefined||methodParamCount(x)===argc))return x;
    throw new Error('método ausente: '+name);
  };
  const proxyMI=method(classes.PlayerComponents,'get_IsProxy');
  const getProxy=new NativeFunction(proxyMI.readPointer(),'bool',['pointer','pointer']);
  const stMI=method(classes.PlayerEnergize,'get_ST');
  const enMI=method(classes.PlayerEnergize,'get_Energy');
  const getST=new NativeFunction(stMI.readPointer(),'float',['pointer','pointer']);
  const getEnergy=new NativeFunction(enMI.readPointer(),'float',['pointer','pointer']);
  const classOf=o=>{try{return str(className(o.readPointer()));}catch(_){return '';}};
  const local=o=>{try{
    if(classOf(o)!=='PlayerEnergize')return false;
    const player=o.add(32).readPointer();
    if(classOf(player)!=='Player')return false;
    const components=player.add(224).readPointer();
    return classOf(components)==='PlayerComponents'&&!getProxy(components,proxyMI);
  }catch(_){return false;}};

  const stUpMI=method(classes.PlayerEnergize,'IncreaseST',1);
  const enUpMI=method(classes.PlayerEnergize,'IncreaseEnergy',1);
  const setMI=method(classes.PlayerEnergize,'SetEnergy',1);
  const stUp=new NativeFunction(stUpMI.readPointer(),'void',['pointer','float','pointer']);
  const enUp=new NativeFunction(enUpMI.readPointer(),'void',['pointer','float','pointer']);
  const sig=['pointer','float','pointer'];
  let setOriginal=null,upOriginal=null,busy=false,events=0;
  const setCb=new NativeCallback((o,v,mi)=>{
    setOriginal(o,local(o)&&Number.isFinite(v)?10:v,mi);
  },'void',sig);
  const upCb=new NativeCallback((o,v,mi)=>{
    if(local(o)&&v<0)return;
    upOriginal(o,v,mi);
  },'void',sig);
  setOriginal=new NativeFunction(Interceptor.replaceFast(setMI.readPointer(),setCb),'void',sig);
  upOriginal=new NativeFunction(Interceptor.replaceFast(enUpMI.readPointer(),upCb),'void',sig);
  Interceptor.attach(method(classes.PlayerEnergize,'DoUpdate').readPointer(),{
    onEnter(args){
      const o=args[0];if(busy||!local(o))return;busy=true;
      try{
        const st=getST(o,stMI),en=getEnergy(o,enMI);
        if(Number.isFinite(st)&&st>=0&&st<9.99)stUp(o,10-st,stUpMI);
        if(Number.isFinite(en)&&en>=0&&en<9.99)enUp(o,10-en,enUpMI);
        if((st<9.99||en<9.99)&&events++<20)
          send({event:'refill',stBefore:st,energyBefore:en,st:getST(o,stMI),energy:getEnergy(o,enMI)});
      }catch(e){if(events++<20)send({event:'error',message:String(e)});}
      finally{busy=false;}
    }
  });
  send({event:'ready',message:'Recarga contínua e redução de energia bloqueada localmente.'});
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
    except KeyboardInterrupt:print('Recursos desligados.')
    finally:script.unload();session.detach()
    return 0

if __name__=='__main__':sys.exit(main())
