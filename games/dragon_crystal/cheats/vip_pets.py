from alvo_jogo import get_pid
"""Ativa VIP e desbloqueia todos os pets no processo atual do Dragon Crystal.

Uso:
    python ~/NOVA-CLI/games/dragon_crystal/cheats/vip_pets.py

Usa as APIs IL2CPP do jogo sem escrever diretamente nos campos Obscured.
"""
import json, subprocess, sys, time, frida

JS = r'''
const m=Process.findModuleByName("libil2cpp.so");
if(!m) throw Error("libil2cpp.so ausente");
const api=(n,r,a)=>new NativeFunction(m.getExportByName("il2cpp_"+n),r,a);
const cs=p=>p.isNull()?"":p.readCString();
const d=api("domain_get","pointer",[])();
api("thread_attach","pointer",["pointer"])(d);
const ac=Memory.alloc(Process.pointerSize); ac.writePointer(ptr(0));
const aa=api("domain_get_assemblies","pointer",["pointer","pointer"])(d,ac);
const image=api("assembly_get_image","pointer",["pointer"]);
const count=api("image_get_class_count","uint",["pointer"]);
const klass=api("image_get_class","pointer",["pointer","uint"]);
const cname=api("class_get_name","pointer",["pointer"]);
const cf=api("class_get_field_from_name","pointer",["pointer","pointer"]);
const fo=api("field_get_offset","uint",["pointer"]);
const fsv=api("field_static_get_value","void",["pointer","pointer"]);
const methods=api("class_get_methods","pointer",["pointer","pointer"]);
const mname=api("method_get_name","pointer",["pointer"]);
function FC(n){
  for(let a=0;a<Number(ac.readU64());a++){const img=image(aa.add(a*Process.pointerSize).readPointer());
    for(let i=0,z=count(img);i<z;i++){const k=klass(img,i);if(!k.isNull()&&cs(cname(k))===n)return k;}}
  throw Error(n+" ausente");
}
function FM(k,n){
  const it=Memory.alloc(Process.pointerSize);it.writePointer(ptr(0));let x;
  while(!(x=methods(k,it)).isNull()) if(cs(mname(x))===n)return x;
  throw Error(n+" ausente");
}
function listItems(list){
  if(list.isNull()) return [];
  const arr=list.add(0x10).readPointer(),n=list.add(0x18).readS32(),out=[];
  for(let i=0;i<n;i++) out.push(arr.add(0x20+i*Process.pointerSize).readPointer());
  return out;
}
const SC=FC("StaticComponents"),V=FC("Vip"),VS=FC("VipSaveController"),PM=FC("PetManager"),CL=FC("ConfiguracaoLua"),PC=FC("PetCatalogSO"),PS=FC("PetSO");
const sl=Memory.alloc(Process.pointerSize);fsv(cf(SC,Memory.allocUtf8String("instance")),sl);
const st=sl.readPointer();if(st.isNull())throw Error("StaticComponents nulo");
const vip=st.add(0xA8).readPointer();if(vip.isNull())throw Error("Vip nulo");
const setVip=new NativeFunction(FM(V,"SetVipStatus").readPointer(),"void",["pointer"]);
const getVip=new NativeFunction(FM(V,"get_IsVip").readPointer(),"uint64",["pointer"]);
setVip(vip);const vipState=getVip(vip);
try{const save=new NativeFunction(FM(VS,"SaveVipStatus").readPointer(),"void",["pointer","uint64"]);save(vip,vipState);}catch(_){}
send({event:"vip",active:true});
const lua=st.add(0x60).readPointer();if(lua.isNull())throw Error("ConfiguracaoLua nulo");
const cat=new NativeFunction(FM(CL,"get_PetCatalog").readPointer(),"pointer",["pointer"])(lua);
if(cat.isNull())throw Error("PetCatalog nulo");
const pets=new NativeFunction(FM(PC,"GetAllPets").readPointer(),"pointer",["pointer"])(cat);
const idOff=fo(cf(PS,Memory.allocUtf8String("id")));
const unlock=new NativeFunction(FM(PM,"Unlock").readPointer(),"void",["int"]);
let unlocked=0;
for(const pet of listItems(pets)){if(pet.isNull())continue;const id=pet.add(idOff).readS32();unlock(id);unlocked++;send({event:"pet",id:id});}
send({event:"done",vip:true,pets:unlocked});
'''
def main():
    try: pid=get_pid()
    except Exception as exc:
        print(f"Não foi possível localizar o jogo: {exc}"); return 1
    device=frida.get_device_manager().add_remote_device("127.0.0.1:27042")
    session=device.attach(pid); script=session.create_script(JS)
    script.on("message",lambda m,d:print(json.dumps(m.get("payload",m),ensure_ascii=False),flush=True))
    try: script.load(); time.sleep(2)
    except KeyboardInterrupt: pass
    finally:
        try: script.unload()
        except Exception: pass
        try: session.detach()
        except Exception: pass
    return 0
if __name__=="__main__": sys.exit(main())
