from alvo_jogo import get_pid
"""Mantém a aura de recarga visual depois de soltar o botão."""
import json,subprocess,time,frida
PKG='com.CrystalDev.DragonCrystalArena'
JS=r"""
recv('go',function(){try{
const m=Process.findModuleByName('libil2cpp.so'),api=(n,r,a)=>new NativeFunction(m.getExportByName('il2cpp_'+n),r,a),s=p=>p.isNull()?'':p.readCString();
const d=api('domain_get','pointer',[])();api('thread_attach','pointer',['pointer'])(d);
const as=api('domain_get_assemblies','pointer',['pointer','pointer']),im=api('assembly_get_image','pointer',['pointer']),nc=api('image_get_class_count','uint',['pointer']),cl=api('image_get_class','pointer',['pointer','uint']),cn=api('class_get_name','pointer',['pointer']),ns=api('class_get_namespace','pointer',['pointer']),ms=api('class_get_methods','pointer',['pointer','pointer']),mn=api('method_get_name','pointer',['pointer']);
const cp=Memory.alloc(8);cp.writeU64(0);const arr=as(d,cp),C={};
for(let a=0;a<Number(cp.readU64());a++){const img=im(arr.add(a*8).readPointer());for(let i=0,n=nc(img);i<n;i++){const k=cl(img,i);if(!k.isNull()&&s(ns(k))===''&&['PlayerComponents','CharacterAura','PlayerEnergize'].includes(s(cn(k))))C[s(cn(k))]=k;}}
const method=(k,n)=>{const it=Memory.alloc(8);it.writePointer(ptr(0));let x;while(!(x=ms(k,it)).isNull())if(s(mn(x))===n)return x;throw Error(n);};
const proxyMI=method(C.PlayerComponents,'get_IsProxy'),proxy=new NativeFunction(proxyMI.readPointer(),'bool',['pointer','pointer']);
const local=a=>{try{const c=a.add(40).readPointer();return !c.isNull()&&s(cn(c.readPointer()))==='PlayerComponents'&&!proxy(c,proxyMI);}catch(_){return false;}};
let events=0;
for(const n of ['EnableAura','ShowAura']){
 Interceptor.attach(method(C.CharacterAura,n).readPointer(),{
  onEnter(args){if(!local(args[0]))return;
   const requested=args[1].toInt32();
   if(requested===0){args[1]=ptr(1);if(events++<20)send({event:'kept_on',method:n});}
   else if(events++<5)send({event:'on',method:n});
  }
 });
}
send({event:'ready',message:'Desligamento da aura de recarga local bloqueado.'});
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
