from alvo_jogo import get_pid
import json, subprocess, time, frida

PACKAGE = "com.CrystalDev.DragonCrystalArena"
JS = r"""
recv("go", function () {
  try {
    const m = Process.findModuleByName("libil2cpp.so");
    const api = (n, r, a) => new NativeFunction(
      m.getExportByName("il2cpp_" + n), r, a
    );
    const s = p => p.isNull() ? "" : p.readCString();
    const d = api("domain_get", "pointer", [])();
    api("thread_attach", "pointer", ["pointer"])(d);
    const as = api("domain_get_assemblies", "pointer", ["pointer", "pointer"]);
    const im = api("assembly_get_image", "pointer", ["pointer"]);
    const nc = api("image_get_class_count", "uint", ["pointer"]);
    const ca = api("image_get_class", "pointer", ["pointer", "uint"]);
    const cn = api("class_get_name", "pointer", ["pointer"]);
    const ns = api("class_get_namespace", "pointer", ["pointer"]);
    const cm = api("class_get_methods", "pointer", ["pointer", "pointer"]);
    const mn = api("method_get_name", "pointer", ["pointer"]);
    const pc = api("method_get_param_count", "uint", ["pointer"]);

    const z = Memory.alloc(8); z.writeU64(0);
    const aa = as(d, z);
    let Menu = ptr(0);
    for (let a = 0; a < Number(z.readU64()); a++) {
      const img = im(aa.add(a * 8).readPointer());
      for (let i = 0, n = nc(img); i < n; i++) {
        const k = ca(img, i);
        if (!k.isNull() && s(ns(k)) === "" &&
            s(cn(k)) === "NicknameColorMenu") Menu = k;
      }
    }
    if (Menu.isNull()) throw Error("NicknameColorMenu não encontrado");

    const it = Memory.alloc(Process.pointerSize);
    it.writePointer(ptr(0));
    let mi;
    while (!(mi = cm(Menu, it)).isNull()) {
      if (s(mn(mi)) === "Unlocked" && pc(mi) === 2) break;
    }
    if (mi.isNull()) throw Error("Unlocked não encontrado");

    const forced = new NativeCallback(
      function (colorId, characterId) { return 1; },
      "bool", ["int", "pointer"]
    );
    Interceptor.replace(mi.readPointer(), forced);
    send({event:"cores_nickname_liberadas",
      message:"Todas as cores de nome foram liberadas na interface."});
  } catch (e) {
    send({event:"error", message:String(e), stack:e.stack});
  }
});
"""
pid = get_pid()
dev = frida.get_device_manager().add_remote_device("127.0.0.1:27042")
ses = dev.attach(pid)
sc = ses.create_script(JS)
sc.on("message", lambda m, d:
      print(json.dumps(m.get("payload", m), ensure_ascii=False), flush=True))
sc.load()
sc.post({"type":"go"})
try:
    while not ses.is_detached:
        time.sleep(1)
except KeyboardInterrupt:
    pass
