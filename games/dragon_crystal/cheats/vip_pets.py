from alvo_jogo import get_pid
import frida, json, sys, time

JS = r'''
const m=Process.findModuleByName("libil2cpp.so");
if(!m) throw Error("libil2cpp.so ausente");
const A=(n,r,a)=>new NativeFunction(m.getExportByName("il2cpp_"+n),r,a);
const cs=p=>p.isNull()?"":p.readCString();
const d=A("domain_get","pointer",[])();
A("thread_attach","pointer",["pointer"])(d);
const ac=Memory.alloc(Process.pointerSize); ac.writePointer(ptr(0));
const aa=A("domain_get_assemblies","pointer",["pointer","pointer"])(d,ac);
const im=A("assembly_get_image","pointer",["pointer"]);
const cc=A("image_get_class_count","uint",["pointer"]);
const ci=A("image_get_class","pointer",["pointer","uint"]);
const cn=A("class_get_name","pointer",["pointer"]);
const cf=A("class_get_field_from_name","pointer",["pointer","pointer"]);
const fo=A("field_get_offset","uint",["pointer"]);
const fsv=A("field_static_get_value","void",["pointer","pointer"]);
const cm=A("class_get_methods","pointer",["pointer","pointer"]);
const mn=A("method_get_name","pointer",["pointer"]);
function FC(n){for(let a=0;a<Number(ac.readU64());a++){const x=im(aa.add(a*Process.pointerSize).readPointer());for(let i=0,z=cc(x);i<z;i++){const k=ci(x,i);if(!k.isNull()&&cs(cn(k))===n)return k;}}throw Error(n+" ausente");}
function FM(k,n){const it=Memory.alloc(Process.pointerSize);it.writePointer(ptr(0));let x;while(!(x=cm(k,it)).isNull())if(cs(mn(x))===n)return x;throw Error(n+" ausente");}
function items(list){if(list.isNull())return[];const a=list.add(0x10).readPointer(),n=list.add(0x18).readS32(),out=[];for(let i=0;i<n;i++)out.push(a.add(0x20+i*Process.pointerSize).readPointer());return out;}
const SC=FC("StaticComponents"),V=FC("Vip"),VS=FC("VipSaveController"),PM=FC("PetManager"),CL=FC("ConfiguracaoLua"),PC=FC("PetCatalogSO"),PS=FC("PetSO");
const s=Memory.alloc(Process.pointerSize);fsv(cf(SC,Memory.allocUtf8String("instance")),s);const st=s.readPointer();if(st.isNull())throw Error("StaticComponents nulo");
const vip=st.add(0xA8).readPointer();if(vip.isNull())throw Error("Vip nulo");
const setV=new NativeFunction(FM(V,"SetVipStatus").readPointer(),"void",["pointer"]);const getV=new NativeFunction(FM(V,"get_IsVip").readPointer(),"uint64",["pointer"]);
setV(vip);const vr=getV(vip);try{new NativeFunction(FM(VS,"SaveVipStatus").readPointer(),"void",["pointer","uint64"])(vip,vr);}catch(_){}
send({event:"vip",active:true});
const lua=st.add(0x60).readPointer();if(lua.isNull())throw Error("ConfiguracaoLua nulo");
const cat=new NativeFunction(FM(CL,"get_PetCatalog").readPointer(),"pointer",["pointer"])(lua);if(cat.isNull())throw Error("PetCatalog nulo");
const list=new NativeFunction(FM(PC,"GetAllPets").readPointer(),"pointer",["pointer"])(cat);
const idOff=fo(cf(PS,Memory.allocUtf8String("id")));const unlock=new NativeFunction(FM(PM,"Unlock").readPointer(),"void",["int"]);
let n=0;for(const pet of items(list)){if(pet.isNull())continue;const id=pet.add(idOff).readS32();unlock(id);n++;send({event:"pet",id});}send({event:"done",vip:true,pets:n});
'''
def main():
    try: pid=get_pid()
    except Exception as exc:
        print(f"Não foi possível localizar o jogo: {exc}"); return 1
    dev=frida.get_device_manager().add_remote_device("127.0.0.1:27042"); sess=dev.attach(pid); sc=sess.create_script(JS)
    sc.on("message",lambda m,d:print(json.dumps(m.get("payload",m),ensure_ascii=False,flush=True)))
    try: sc.load(); time.sleep(2)
    except KeyboardInterrupt: pass
    finally:
        try: sc.unload()
        except Exception: pass
        try: sess.detach()
        except Exception: pass
    return 0
if __name__=="__main__": sys.exit(main())
