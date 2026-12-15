// scrcpy 5.0.1 framing: session bit 63, configuration bit 62, keyframe bit 61.
export class PacketParser {
  constructor(onPacket) { this.pending = new Uint8Array(); this.onPacket = onPacket; }
  push(bytes) {
    const all = new Uint8Array(this.pending.length + bytes.length);
    all.set(this.pending); all.set(bytes, this.pending.length);
    let offset = 0;
    while (all.length - offset >= 12) {
      const view = new DataView(all.buffer, offset);
      const high = view.getUint32(0), length = view.getUint32(8);
      if (high & 0x80000000) {
        this.onPacket({type:'session',width:view.getUint32(4),height:length}); offset += 12; continue;
      }
      if (length < 1 || length > 16 * 1024 * 1024) throw new Error('Invalid video packet size.');
      if (all.length - offset < 12 + length) break;
      const pts = Number(view.getBigUint64(0) & ((1n << 61n) - 1n));
      this.onPacket({type:high & 0x40000000 ? 'configuration' : 'data',keyframe:!!(high & 0x20000000),pts,data:all.slice(offset+12,offset+12+length)});
      offset += 12 + length;
    }
    this.pending = all.slice(offset);
  }
}

export function annexBCodec(data) {
  for (let i=0;i+7<data.length;i++) {
    let start=-1;
    if (data[i]===0 && data[i+1]===0 && data[i+2]===1) start=i+3;
    else if(data[i]===0 && data[i+1]===0 && data[i+2]===0 && data[i+3]===1) start=i+4;
    if(start>=0 && (data[start]&31)===7 && start+3<data.length)
      return 'avc1.'+[...data.slice(start+1,start+4)].map(n=>n.toString(16).padStart(2,'0')).join('');
  }
  return null;
}

export class CameraDecoder {
  constructor(canvas, onFrame, onError) {
    this.canvas=canvas; this.context=canvas.getContext('2d',{alpha:false});
    this.onFrame=onFrame; this.onError=onError; this.decoder=null; this.config=null;
    this.codec=null; this.waitKey=true; this.frames=0; this.bytes=0; this.closed=false;
  }
  reset() {
    if(this.decoder && this.decoder.state!=='closed') this.decoder.close();
    this.decoder=null; this.waitKey=true;
  }
  configure() {
    this.reset();
    this.decoder=new VideoDecoder({output:frame=>{
      try {
        if(this.closed)return;
        if(this.canvas.width!==frame.displayWidth || this.canvas.height!==frame.displayHeight){this.canvas.width=frame.displayWidth;this.canvas.height=frame.displayHeight;}
        this.context.drawImage(frame,0,0); this.frames++; this.onFrame(this);
      } finally { frame.close(); }
    },error:e=>this.onError(e)});
    this.decoder.configure({codec:this.codec,optimizeForLatency:true});
  }
  accept(packet) {
    if(this.closed)return;
    if(packet.type==='session'){this.reset();this.config=null;this.codec=null;return;}
    if(packet.type==='configuration'){
      const codec=annexBCodec(packet.data);
      if(codec){this.config=packet.data;this.codec=codec;this.configure();}
      else if(this.config){const combined=new Uint8Array(this.config.length+packet.data.length);combined.set(this.config);combined.set(packet.data,this.config.length);this.config=combined;}
      return;
    }
    if(!this.decoder || this.decoder.state!=='configured')return;
    this.bytes+=packet.data.length;
    if(this.decoder.decodeQueueSize>8){this.configure();}
    if(this.waitKey && !packet.keyframe)return;
    let data=packet.data;
    if(packet.keyframe && this.config){data=new Uint8Array(this.config.length+data.length);data.set(this.config);data.set(packet.data,this.config.length);}
    this.decoder.decode(new EncodedVideoChunk({type:packet.keyframe?'key':'delta',timestamp:Number(packet.pts??0),data}));
    this.waitKey=false;
  }
  close(){this.closed=true;this.reset();}
}
