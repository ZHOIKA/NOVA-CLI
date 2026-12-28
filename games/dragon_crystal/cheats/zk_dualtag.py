from alvo_jogo import get_pid
import frida, subprocess, time, json

PACKAGE="com.CrystalDev.DragonCrystalArena"
OWNER="[ZK]"
CLAN="[ADM]"

pid = get_pid()

JS = r"""
const OWNER=%s, CLAN=%s;
const mod=Process.getModuleByName("libil2cpp.so");
const api=(n,r,a)=>new NativeFunction(mod.getExportByName("il2cpp_"+n),r,a);
const cs=p=>p.isNull()?"":p.readCString();
const d=api("domain_get","pointer",[])();
api("thread_attach","pointer",["pointer"])(d);
const ac=Memory.alloc(Process.pointerSize);
const ass=api("domain_get_assemblies","pointer",["pointer","pointer"])(d,ac);
const image=api("assembly_get_image","pointer",["pointer"]);
const count=api("image_get_class_count","uint",["pointer"]);
const klass=api("image_get_class","pointer",["pointer","uint"]);
const name=api("class_get_name","pointer",["pointer"]);
const ns=api("class_get_namespace","pointer",["pointer"]);
const methods=api("class_get_methods","pointer",["pointer","pointer"]);
const mn=api("method_get_name","pointer",["pointer"]);

let P=null;
for(let a=0;a<Number(ac.readU64())&&!P;a++){
 const im=image(ass.add(a*Process.pointerSize).readPointer());
 for(let i=0,n=count(im);i<n;i++){
  const k=klass(im,i);
  if(!k.isNull()&&cs(name(k))==="PlayerComponents"&&cs(ns(k))===""){P=k;break;}
 }
}
if(!P)throw Error("PlayerComponents ausente");

function meth(w){
 const it=Memory.alloc(Process.pointerSize);it.writePointer(ptr(0));let m;
 while(!(m=methods(P,it)).isNull())if(cs(mn(m))===w)return m;
 throw Error(w);
}

const proxyMI=meth("get_IsProxy"), ownerGet=meth("get_OwnerTag"), clanGet=meth("get_ClanTag"), ownerSet=meth("set_OwnerTag"),
      clanSet=meth("set_ClanTag"), updateMI=meth("UpdateName");

const proxy=new NativeFunction(proxyMI.readPointer(),"bool",["pointer","pointer"]);
const str=api("string_new","pointer",["pointer"]);
const ownerPtr=str(Memory.allocUtf8String(OWNER));
const clanPtr=str(Memory.allocUtf8String(CLAN));
const getOwner=new NativeFunction(ownerGet.readPointer(),"pointer",["pointer","pointer"]);
const getClan=new NativeFunction(clanGet.readPointer(),"pointer",["pointer","pointer"]);

function local(p){
 try{return !p.isNull()&&p.readPointer().equals(P)&&!proxy(p,proxyMI);}
 catch(_){return false;}
}

let ownerSetCount=0, clanSetCount=0, updateCount=0, ownerGetCount=0, clanGetCount=0;


Interceptor.attach(ownerGet.readPointer(),{
 onEnter(args){this.local=local(args[0]);},
 onLeave(ret){if(this.local){ret.replace(ownerPtr);if(ownerGetCount++<5)send({event:"owner_tag_get",tag:OWNER});}}
});

Interceptor.attach(clanGet.readPointer(),{
 onEnter(args){this.local=local(args[0]);},
 onLeave(ret){if(this.local){ret.replace(clanPtr);if(clanGetCount++<5)send({event:"clan_tag_get",tag:CLAN});}}
});

Interceptor.attach(ownerSet.readPointer(),{
 onEnter(args){
  if(local(args[0])){
   args[1]=ownerPtr;
   if(ownerSetCount++<5)send({event:"owner_tag_set",tag:OWNER});
  }
 }
});

Interceptor.attach(clanSet.readPointer(),{
 onEnter(args){
  if(local(args[0])){
   args[1]=clanPtr;
   if(clanSetCount++<5)send({event:"clan_tag_set",tag:CLAN});
  }
  }
});

Interceptor.attach(updateMI.readPointer(),{
 onEnter(args){
  if(!local(args[0]))return;
  args[2]=ownerPtr; // playerTag
  args[5]=clanPtr;  // clanName
  if(updateCount++<10)send({event:"update_name",owner:OWNER,clan:CLAN});
 }
});

send({event:"ready",owner:OWNER,clan:CLAN});
""" % (json.dumps(OWNER), json.dumps(CLAN))

dev=frida.get_device_manager().add_remote_device("127.0.0.1:27042")
session=dev.attach(pid)
script=session.create_script(JS)
script.on("message",lambda m,d:print(json.dumps(m.get("payload",m),ensure_ascii=False),flush=True))
script.load()
try:
 while not session.is_detached: time.sleep(1)
except KeyboardInterrupt: pass
finally:
 try: script.unload()
 except: pass
 try: session.detach()
 except: pass
