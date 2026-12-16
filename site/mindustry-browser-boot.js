// Browser-specific native key binding initialization for the pinned 159.7 port.
// The game uses Java DataInputStream settings and a local IndexedDB filesystem.
// Preserve every unrelated setting byte-for-byte, and never touch save/map data.
(function (global) {
  "use strict";
  const dbName = "mindustry-fs", storeName = "files";
  const settingsPath = "mindustry/settings.bin";
  const marker = "cool-epic-games:rotation-profile-v2";
  // Arc KeyCode ordinals from the pinned web port's Arc submodule.
  const key = { left: 62, right: 63, k: 80, l: 81, scroll: 26 };
  const keyName = binding => "keybind-default-keyboard-" + binding;
  const enc = new TextEncoder(), dec = new TextDecoder();
  const int = n => { const a = new Uint8Array(4); new DataView(a.buffer).setInt32(0,n); return a; };
  function join(chunks) {
    const out = new Uint8Array(chunks.reduce((n,a)=>n+a.length,0));
    let p=0; for(const a of chunks){out.set(a,p);p+=a.length;} return out;
  }
  function utfAscii(s) {
    const a=enc.encode(s);
    if(a.length>65535) throw Error("Invalid settings key");
    return join([Uint8Array.of(a.length>>>8,a.length&255),a]);
  }
  function entry(name,type,data) { return join([utfAscii(name),Uint8Array.of(type),data]); }
  // Only decode ASCII field names; keep modified UTF-8 strings and every value
  // from the original file as opaque bytes so non-English text stays intact.
  function parse(bytes) {
    const entries = new Map();
    if(!bytes) return entries;
    const b = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
    const d = new DataView(b.buffer,b.byteOffset,b.byteLength);
    let p=0;
    function take(n){ if(!Number.isSafeInteger(n)||n<0||p+n>b.length)throw Error("Truncated Mindustry settings"); const at=p;p+=n;return at; }
    const readInt=()=>d.getInt32(take(4));
    const readUtf=()=>{const n=d.getUint16(take(2));const at=take(n);return b.subarray(at,at+n);};
    const count=readInt();
    if(count<1||count>100000)throw Error("Unexpected Mindustry settings count");
    for(let i=0;i<count;i++){
      const start=p;
      const nameBytes=readUtf(), type=b[take(1)];
      const name=Array.from(nameBytes).every(v=>v<128) ? dec.decode(nameBytes) : "raw:"+i;
      const at=p;
      switch(type){
        case 0:take(1);break;case 1:case 3:take(4);break;case 2:take(8);break;
        case 4:readUtf();break;case 5:take(readInt());break;
        default:throw Error("Unknown Mindustry settings type "+type);
      }
      entries.set(name,{type,bytes:b.slice(start,p),value:type===1?d.getInt32(at):type===0?!!b[at]:undefined});
    }
    if(p!==b.length||entries.size!==count)throw Error("Unexpected trailing or duplicate settings data");
    return entries;
  }
  function applyProfile(bytes, width=1366, height=768) {
    const entries=parse(bytes);
    function setBool(name,value){entries.set(name,{type:0,value,bytes:entry(name,0,Uint8Array.of(+value))});}
    function setInt(name,value){entries.set(name,{type:1,value,bytes:entry(name,1,int(value))});}
    function setAxis(name,min,max){
      const p=keyName(name); setBool(p+"-single",false);setInt(p+"-min",min);setInt(p+"-max",max);entries.delete(p+"-key");
    }
    function freeArrow(name,old,replacement) {
      const p=keyName(name), single=entries.get(p+"-single"), binding=entries.get(p+"-key");
      // Move the two default horizontal block-selection shortcuts out of
      // the way, but preserve a previously customized non-arrow binding.
      if ((!single||single.value===true) && (!binding||binding.value===old||binding.value===key.left||binding.value===key.right)) {
        setBool(p+"-single",true);setInt(p+"-key",replacement);
        entries.delete(p+"-min");entries.delete(p+"-max");
      }
    }
    // Positive world rotation is counterclockwise; right is clockwise.
    setAxis("rotate",key.right,key.left);
    freeArrow("block_select_left",key.left,key.k);
    freeArrow("block_select_right",key.right,key.l);
    // Keep a user's existing zoom and UI preferences. Compact the default
    // HUD on small laptop screens without making the text excessively small.
    if (!entries.has("uiscale") && (width<=1366||height<=768)) setInt("uiscale",85);
    return join([int(entries.size),...Array.from(entries.values(),v=>v.bytes)]);
  }
  async function decompress(bytes){
    if(!bytes)return null;
    const b=bytes instanceof Uint8Array?bytes:new Uint8Array(bytes);
    if(b[0]===0x78&&[1,0x5e,0x9c,0xda].includes(b[1])){
      if(typeof DecompressionStream!=="function") throw Error("Compressed settings require DecompressionStream");
      return new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream("deflate"))).arrayBuffer());
    }
    return b;
  }
  function open(){
    return new Promise((resolve,reject)=>{
      const request=indexedDB.open(dbName,1);
      request.onupgradeneeded=()=>{const db=request.result;if(!db.objectStoreNames.contains(storeName))db.createObjectStore(storeName);};
      request.onsuccess=()=>resolve(request.result);
      request.onerror=()=>reject(request.error);
      request.onblocked=()=>reject(Error("Mindustry database locked"));
    });
  }
  function read(db,path){
    return new Promise((resolve,reject)=>{
      const r=db.transaction(storeName,"readonly").objectStore(storeName).get(path);
      r.onsuccess=()=>resolve(r.result);
      r.onerror=()=>reject(r.error);
    });
  }
  function write(db,bytes,backup){
    return new Promise((resolve,reject)=>{
      const tx=db.transaction(storeName,"readwrite"),s=tx.objectStore(storeName);
      // Safety backup separate from the game's normal virtual directory.
      if(backup) s.put(backup,"arcade-backups/settings-before-rotation-v2.bin");
      s.put(bytes,settingsPath);
      tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error);tx.onabort=()=>reject(tx.error);
    });
  }
  async function prepare(){
    try{if(localStorage.getItem(marker)==="done") return;}catch{}
    let db;
    try{
      db=await open();
      const prior=await read(db,settingsPath);
      const patched=applyProfile(await decompress(prior),innerWidth,innerHeight);
      await write(db,patched,prior);
      try{localStorage.setItem(marker,"done");}catch{}
      console.info("[Mindustry browser] Native rotation keys applied: left/right; horizontal block selection K/L.");
    }finally{if(db)db.close();}
  }
  async function start(launch) {
    try { await prepare(); } catch(error) {
      // Never make a user lose their existing settings or prevent game boot
      // because storage is unavailable or a settings format is unfamiliar.
      console.warn("[Mindustry browser] Could not migrate key bindings; set Rotate to Left/Right in Settings > Controls.",error);
    }
    launch();
  }
  if(typeof module!=="undefined"&&module.exports)module.exports={parse,applyProfile,decompress,key};
  else global.MindustryBrowserBoot={start};
})(typeof window!=="undefined"?window:globalThis);
