const test=require('node:test'), assert=require('node:assert/strict');
const {parse,applyProfile,decompress,key}=require('../site/mindustry-browser-boot.js');
const {deflateSync}=require('node:zlib');
const path='keybind-default-keyboard-';
function int(n){const b=Buffer.alloc(4);b.writeInt32BE(n);return b;}
function record(name,type,data){const n=Buffer.from(name);const size=Buffer.alloc(2);size.writeUInt16BE(n.length);return Buffer.concat([size,n,Buffer.from([type]),data]);}
function fixture(...records){return Buffer.concat([int(records.length),...records]);}
test('sets genuine two-key rotate axis, no collisions, compact default HUD',()=>{
  const a=parse(applyProfile(null,1366,768));
  assert.equal(a.get(path+'rotate-single').value,false);
  assert.equal(a.get(path+'rotate-min').value,key.right);
  assert.equal(a.get(path+'rotate-max').value,key.left);
  assert.equal(a.get(path+'block_select_left-key').value,key.k);
  assert.equal(a.get(path+'block_select_right-key').value,key.l);
  assert.equal(a.get('uiscale').value,85);
});
test('migrates existing settings without touching other values or preferences',()=>{
  const orig=fixture(record(path+'rotate-key',1,int(key.scroll)),record('uiscale',1,int(110)),record(path+'block_select_left-key',1,int(30)),record('opaque',5,Buffer.concat([int(4),Buffer.from([255,0,1,2])])));
  const a=parse(applyProfile(orig));
  assert.equal(a.get('uiscale').value,110);
  assert.equal(a.get(path+'block_select_left-key').value,30);
  assert.deepEqual(Buffer.from(a.get('opaque').bytes),Buffer.from(parse(orig).get('opaque').bytes));
  assert.ok(!a.has(path+'rotate-key'));
});
test('decompresses Java zlib preferences safely',async()=>{
  const orig=fixture(record('uiscale',1,int(100)));
  assert.deepEqual(Buffer.from(await decompress(deflateSync(orig))),orig);
});
test('malformed save settings fail closed',()=>{
  assert.throws(()=>applyProfile(Buffer.from([0,0,0,1,0,255])));
});
