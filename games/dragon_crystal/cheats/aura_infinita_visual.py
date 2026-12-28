from alvo_jogo import get_pid
"""Mantém a aura visual do personagem local ligada na sessão atual."""
import json,subprocess,time,frida
PKG='com.CrystalDev.DragonCrystalArena'
JS=r"""
recv('go',function(){try{
const m=Process.findModuleByName('libil2cpp.so');
if(!m)throw Error('libil2cpp.so indisponível');
const api=(n,r,a)=>new NativeFunction(m.getExportByName('il2cpp_'+n),r,a);
const s=p=>p.isNull()?'':p.readCString();
const d=api('domain_get','pointer',[])();api('thread_attach','pointer',['pointer'])(d);
const as=api('domain_get_assemblies','pointer',['pointer','pointer']),im=api('assembly_get_image','pointer',['pointer']),nc=api('image_get_class_count','uint',['pointer']),cl=api('image_get_class','pointer',['pointer','uint']),cn=api('class_get_name','pointer',['pointer']),ns=api('class_get_namespace','pointer',['pointer']),ms=api('class_get_methods','pointer',['pointer','pointer']),mn=api('method_get_name','pointer',['pointer']);
const cp=Memory.alloc(8);cp.writeU64(0);const arr=as(d,cp),C={};
for(let a=0;a<Number(cp.readU64());a++){const img=im(arr.add(a*8).readPointer());for(let i=0,n=nc(img);i<n;i++){const k=cl(img,i);if(!k.isNull()&&((s(ns(k))===''&&['CharacterAura','PlayerComponents','PlayerEnergize'].includes(s(cn(k))))||(s(ns(k))==='UnityEngine'&&s(cn(k))==='GameObject')))C[s(cn(k))]=k;}}
const method=(k,n)=>{const it=Memory.alloc(8);it.writePointer(ptr(0));let x;while(!(x=ms(k,it)).isNull())if(s(mn(x))===n)return x;throw Error(n);};
const proxyMI=method(C.PlayerComponents,'get_IsProxy');
const proxy=new NativeFunction(proxyMI.readPointer(),'bool',['pointer','pointer']);
const enableMI=method(C.CharacterAura,'EnableAura'),showMI=method(C.CharacterAura,'ShowAura');
const enable=new NativeFunction(enableMI.readPointer(),'void',['pointer','int','pointer']);
const show=new NativeFunction(showMI.readPointer(),'void',['pointer','int','pointer']);
const activeMI=method(C.GameObject,'SetActive'),active=new NativeFunction(activeMI.readPointer(),'void',['pointer','int','pointer']);
const activeGetMI=method(C.GameObject,'get_activeSelf'),activeGet=new NativeFunction(activeGetMI.readPointer(),'bool',['pointer','pointer']);
let last=0,events=0,busy=false;
Interceptor.attach(method(C.PlayerEnergize,'DoUpdate').readPointer(),{
 onEnter(args){
  const now=Date.now();if(busy||now-last<400)return;last=now;
  try{
   const p=args[0].add(32).readPointer(),c=p.add(224).readPointer();
   if(events++<5)send({event:'tick',player:p.toString(),components:c.toString()});
   if(c.isNull())return;
   if(events++<15)send({event:'components_check',className:s(cn(c.readPointer())),proxy:proxy(c,proxyMI)});
   if(!c.readPointer().equals(C.PlayerComponents)||proxy(c,proxyMI))return;
   const animator=c.add(40).readPointer(),a=c.add(88).readPointer();
   if(events++<20)send({event:'aura_check',animator:animator.toString(),aura:a.toString(),auraClass:a.isNull()?'':s(cn(a.readPointer())),config:a.isNull()?'':a.add(48).readPointer().toString()});
   if(a.isNull()||!a.readPointer().equals(C.CharacterAura))return;
   if(a.add(48).readPointer().isNull())return;
   busy=true;
   try{enable(a,1,enableMI);show(a,1,showMI);
    const spark=a.add(56).readPointer();if(!spark.isNull())active(spark,1,activeMI);
    if(events++<8){const cfg=a.add(48).readPointer();send({event:'aura_refreshed',enabled:a.add(96).readU8(),animator:animator.toString(),sparkObject:a.add(56).readPointer().toString(),sparkActive:spark.isNull()?null:activeGet(spark,activeGetMI),sparkAnimator:a.add(64).readPointer().toString(),renderer:c.add(96).readPointer().toString(),mainClip:cfg.add(16).readPointer().toString(),sparkClip:cfg.add(40).readPointer().toString()});}
   }finally{busy=false;}
  }catch(e){if(events++<8)send({event:'error',message:String(e)});busy=false;}
 }
});
send({event:'ready',message:'Aura visual local mantida ligada.'});
}catch(e){send({event:'error',message:String(e),stack:e.stack});}});
"""
pid = get_pid()
dev=frida.get_device_manager().add_remote_device('127.0.0.1:27042')
ss=dev.attach(pid);sc=ss.create_script(JS)
sc.on('message',lambda m,d:print(json.dumps(m.get('payload',m),ensure_ascii=False),flush=True))
try:
 sc.load();sc.post({'type':'go'})
 while not ss.is_detached:time.sleep(1)
except KeyboardInterrupt:pass
finally:
 if not ss.is_detached:sc.unload();ss.detach()
