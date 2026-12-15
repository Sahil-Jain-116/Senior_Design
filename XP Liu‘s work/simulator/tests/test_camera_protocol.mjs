import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile} from 'node:fs/promises';
const source=await readFile(new URL('../static/camera/protocol.js',import.meta.url),'utf8');
const {PacketParser,annexBCodec}=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));

function packet(flags,payload){const h=Buffer.alloc(12);h.writeBigUInt64BE(flags);h.writeUInt32BE(payload.length,8);return Buffer.concat([h,payload]);}
test('fragmented scrcpy sessions/config/keyframes preserve boundaries and timestamps',()=>{
 const session=Buffer.alloc(12);session.writeUInt32BE(0x80000000);session.writeUInt32BE(1280,4);session.writeUInt32BE(720,8);
 const config=Buffer.from([0,0,0,1,0x67,0x64,0,0x1f,0]);
 const wire=Buffer.concat([session,packet(1n<<62n,config),packet((1n<<61n)|123456n,Buffer.from([1,2,3]))]);
 for(const size of [1,3,11,12,13,wire.length]){
   const result=[],parser=new PacketParser(p=>result.push(p));
   for(let i=0;i<wire.length;i+=size)parser.push(wire.subarray(i,i+size));
   assert.equal(result.length,3);assert.deepEqual(result[0],{type:'session',width:1280,height:720});
   assert.equal(annexBCodec(result[1].data),'avc1.64001f');assert.equal(result[2].keyframe,true);assert.equal(result[2].pts,123456);assert.deepEqual([...result[2].data],[1,2,3]);
 }
});
test('malformed lengths are rejected before buffering an unbounded payload',()=>{
 const bad=Buffer.alloc(12);bad.writeUInt32BE(17*1024*1024,8);
 assert.throws(()=>new PacketParser(()=>{}).push(bad),/Invalid/);
 assert.equal(annexBCodec(Uint8Array.from([0,0,1,0x68,1,2,3,4])),null);
});
