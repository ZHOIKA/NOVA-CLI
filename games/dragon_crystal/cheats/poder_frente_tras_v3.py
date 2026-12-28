from alvo_jogo import get_pid
"""Duplica especiais locais para a direção oposta na partida atual."""
import json
import subprocess
import time
import frida

PACKAGE = "com.CrystalDev.DragonCrystalArena"
JS = r"""
recv('go', function () {
 try {
  const m=Process.findModuleByName('libil2cpp.so');
  if(!m) throw Error('libil2cpp.so indisponível');
  const api=(n,r,a)=>new NativeFunction(m.getExportByName('il2cpp_'+n),r,a);
  const name=p=>p.isNull()?'':p.readCString();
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
  const paramCount=api('method_get_param_count','uint',['pointer']);
  const paramType=api('method_get_param','pointer',['pointer','uint']);
  const typeName=api('type_get_name','pointer',['pointer']);
  const objectNew=api('object_new','pointer',['pointer']);
  const instanceSize=api('class_instance_size','uint',['pointer']);
  const count=Memory.alloc(Process.pointerSize);count.writePointer(ptr(0));
  const arr=assemblies(domain,count),classes={};
  for(let a=0;a<Number(count.readU64());a++){
   const img=image(arr.add(a*Process.pointerSize).readPointer());
   for(let i=0,n=countClasses(img);i<n;i++){
    const k=classAt(img,i);
    if(!k.isNull()&&name(classNamespace(k))===''&&
      ['PlayerSpecial','PlayerComponents','SpecialInstantiateData','SpecialPooling'].includes(name(className(k))))
      classes[name(className(k))]=k;
   }
  }
  if(!classes.PlayerSpecial||!classes.PlayerComponents||!classes.SpecialInstantiateData||!classes.SpecialPooling)
   throw Error('Classes necessárias não encontradas');
  const it=Memory.alloc(Process.pointerSize);it.writePointer(ptr(0));
  let target=ptr(0);
  while(true){
   const mi=methods(classes.PlayerSpecial,it);
   if(mi.isNull())break;
   if(name(methodName(mi))==='ExecuteSpecial'&&paramCount(mi)===3&&
      name(typeName(paramType(mi,1))).includes('SpecialInstantiateData')&&
      !name(typeName(paramType(mi,1))).includes('List<')){
    target=mi;break;
   }
  }
  if(target.isNull())throw Error('ExecuteSpecial de instância não encontrado');
  const proxyIt=Memory.alloc(Process.pointerSize);proxyIt.writePointer(ptr(0));
  let proxyMI=ptr(0);
  while(true){
   const mi=methods(classes.PlayerComponents,proxyIt);
   if(mi.isNull())break;
   if(name(methodName(mi))==='get_IsProxy'){proxyMI=mi;break;}
  }
  if(proxyMI.isNull())throw Error('get_IsProxy ausente');
  const isProxy=new NativeFunction(proxyMI.readPointer(),'bool',['pointer','pointer']);
  const classOf=p=>{try{return name(className(p.readPointer()));}catch(_){return '';}};
  const local=s=>{try{
   if(classOf(s)!=='PlayerSpecial')return false;
   const player=s.add(32).readPointer();
   if(classOf(player)!=='Player')return false;
   const comp=player.add(224).readPointer();
   return classOf(comp)==='PlayerComponents'&&!isProxy(comp,proxyMI);
  }catch(_){return false;}};
  const size=instanceSize(classes.SpecialInstantiateData);
  if(size<56||size>512)throw Error('Tamanho inesperado: '+size);
  const pit=Memory.alloc(Process.pointerSize);pit.writePointer(ptr(0));
  let pooling=ptr(0);
  while(true){
   const mi=methods(classes.SpecialPooling,pit);
   if(mi.isNull())break;
   if(name(methodName(mi))==='DoSpecial'&&paramCount(mi)===12){pooling=mi;break;}
  }
  if(pooling.isNull())throw Error('SpecialPooling.DoSpecial ausente');
  const pool=new NativeFunction(pooling.readPointer(),'pointer',
   ['pointer','pointer','bool','pointer','pointer','pointer','int','bool',
    'float','int','int','int','pointer','pointer']);
  const active=new Map();
  let inCopy=false,events=0;
  Interceptor.attach(target.readPointer(),{
   onEnter(args){
    if(inCopy||!local(args[0]))return;
    this.tid=Process.getCurrentThreadId();
    active.set(this.tid,(active.get(this.tid)||0)+1);
   },
   onLeave(){
    if(this.tid===undefined)return;
    const n=active.get(this.tid)||1;
    if(n<=1)active.delete(this.tid);else active.set(this.tid,n-1);
   }
  });
  Interceptor.attach(pooling.readPointer(),{
   onEnter(args){
    if(inCopy||!active.has(Process.getCurrentThreadId())||classOf(args[4])!=='SpecialInstantiateData')return;
    try{
     const src=args[4],x=src.add(24).readFloat(),y=src.add(28).readFloat();
     if(!Number.isFinite(x)||!Number.isFinite(y)||(Math.abs(x)<0.001&&Math.abs(y)<0.001))return;
     const copy=objectNew(classes.SpecialInstantiateData);
     if(copy.isNull())return;
     copy.add(16).writeByteArray(src.add(16).readByteArray(size-16));
     copy.add(24).writeFloat(-x);copy.add(28).writeFloat(-y);
     copy.add(32).writeFloat(-src.add(32).readFloat());
     copy.add(16).writeFloat(src.add(16).readFloat()-x*0.5);
     this.copy={data:copy,x,y,a:[args[0],args[1],args[2].toInt32(),
       args[3],args[5],args[6].toInt32(),args[7].toInt32(),
       args[9].toInt32(),args[10].toInt32(),args[11].toInt32(),args[12],args[13]]};
    }catch(e){if(events++<20)send({event:'error',message:String(e)});}
   },
   onLeave(ret){
    const d=this.copy;
    if(!d||ret.isNull())return;
    try{
     const config=ret.add(64).readPointer();
     if(config.isNull())return;
     const power=config.add(96).readFloat();
     if(!Number.isFinite(power)||power<0||power>1000000)return;
     inCopy=true;
     const a=d.a;
     const second=pool(a[0],a[1],a[2],a[3],d.data,a[4],a[5],a[6],
       power,a[7],a[8],a[9],a[10],a[11]);
     if(events++<25)send({event:'mirror_spawn',original:ret.toString(),
       copy:second.toString(),direction:[-d.x,-d.y],power:power});
    }catch(e){if(events++<25)send({event:'error',message:String(e)});}
    finally{inCopy=false;}
   }
  });
  send({event:'ready',message:'Espelho v3 no pool de projéteis preparado.'});
 }catch(e){send({event:'error',message:String(e),stack:e.stack});}
});
"""
pid = get_pid()
device=frida.get_device_manager().add_remote_device('127.0.0.1:27042')
session=device.attach(pid)
script=session.create_script(JS)
script.on('message',lambda m,d:print(json.dumps(m.get('payload',m),ensure_ascii=False),flush=True))
try:
 script.load()
 script.post({'type':'go'})
 while not session.is_detached:time.sleep(1)
except KeyboardInterrupt:
 pass
finally:
 if not session.is_detached:
  script.unload()
  session.detach()
