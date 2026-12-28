from alvo_jogo import get_pid
import frida, subprocess, time, json
pkg="com.CrystalDev.DragonCrystalArena"
pid = get_pid()
js=r"""
const mod=Process.getModuleByName("libil2cpp.so");
const api=(n,r,a)=>new NativeFunction(mod.getExportByName("il2cpp_"+n),r,a);
const cs=p=>p.isNull()?"":p.readCString();
const domain=api("domain_get","pointer",[])();
api("thread_attach","pointer",["pointer"])(domain);
const ac=Memory.alloc(Process.pointerSize);
const ass=api("domain_get_assemblies","pointer",["pointer","pointer"])(domain,ac);
const image=api("assembly_get_image","pointer",["pointer"]);
const count=api("image_get_class_count","uint",["pointer"]);
const klass=api("image_get_class","pointer",["pointer","uint"]);
const name=api("class_get_name","pointer",["pointer"]);
const ns=api("class_get_namespace","pointer",["pointer"]);
const methods=api("class_get_methods","pointer",["pointer","pointer"]);
const mn=api("method_get_name","pointer",["pointer"]);
let cls=null;
for(let a=0;a<Number(ac.readU64())&&!cls;a++){
 const im=image(ass.add(a*Process.pointerSize).readPointer());
 for(let i=0;i<count(im);i++){
  const c=klass(im,i);
  if(!c.isNull()&&cs(name(c))==="PlayerComponents"&&cs(ns(c))===""){cls=c;break;}
 }
}
if(!cls)throw Error("PlayerComponents ausente");
const found={};
const it=Memory.alloc(Process.pointerSize);it.writePointer(ptr(0));let m;
while(!(m=methods(cls,it)).isNull())found[cs(mn(m))]=m;
for(const n of ["get_IsProxy","set_RainbowNickname","UpdateName"])if(!found[n])throw Error("Método ausente: "+n);
const proxy=new NativeFunction(found.get_IsProxy.readPointer(),"bool",["pointer","pointer"]);
const setRainbow=new NativeFunction(found.set_RainbowNickname.readPointer(),"void",["pointer","uint8","pointer"]);
const local=p=>{try{return !p.isNull()&&p.readPointer().equals(cls)&&!proxy(p,found.get_IsProxy);}catch(_){return false;}};
let logs=0;
Interceptor.attach(found.UpdateName.readPointer(),{
 onEnter(args){if(local(args[0])){
  args[7]=ptr(1);
  if(logs++<10)send({event:"rainbow_name_enabled"});
 }}
});
Interceptor.attach(found.get_IsProxy.readPointer(),{
 onEnter(args){this.p=args[0];},
 onLeave(ret){try{
  if(ret.toInt32()===0&&!this.p.isNull()&&this.p.readPointer().equals(cls)){
   setRainbow(this.p,1,found.set_RainbowNickname);
  }
 }catch(_){}}
});
send({event:"ready",effect:"native_rainbow"});
"""
dev=frida.get_device_manager().add_remote_device("127.0.0.1:27042")
session=dev.attach(pid)
script=session.create_script(js)
script.on("message",lambda m,d:print(json.dumps(m.get("payload",m),ensure_ascii=False),flush=True))
try:
 script.load()
 time.sleep(300)
finally:
 script.unload()
 session.detach()
