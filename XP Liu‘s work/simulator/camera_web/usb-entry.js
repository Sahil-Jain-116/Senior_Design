import { Adb, adbDaemonAuthenticate } from '@yume-chan/adb';
import { AdbDaemonWebUsbDeviceManager } from '@yume-chan/adb-daemon-webusb';
import { AdbWebCryptoCredentialManager, TangoIndexedDbStorage } from '@yume-chan/adb-credential-web';
import { AdbScrcpyClient, AdbScrcpyOptions5_0_1 } from '@yume-chan/adb-scrcpy';

export function requestPhone() {
  const manager=AdbDaemonWebUsbDeviceManager.BROWSER;
  if(!manager)throw new Error('USB preview requires desktop Chrome or Edge. Use Wi-Fi with the Windows bridge as an alternative.');
  return manager.requestDevice();
}

export async function connectUsb(device, options, handlers) {
  if(!device)throw new Error('No phone selected.');
  let adb,client,reader,closed=false;
  let startupTimeout;
  const storage=new TangoIndexedDbStorage({databaseName:'ece445-camera-keys'});
  const cleanup=async()=>{
    if(closed)return;closed=true;
    clearTimeout(startupTimeout);
    try{await reader?.cancel();}catch{}
    try{await client?.close();}catch{}
    try{await adb?.close();}catch{}
    try{await device.raw.close();}catch{}
    await storage.close();
  };
  try{
    startupTimeout=setTimeout(()=>{handlers.log('USB startup timed out. Unlock the phone, allow USB debugging, and reconnect.');device.raw.close().catch(()=>{});},60000);
    handlers.log('Opening USB phone. Allow USB debugging on the phone if prompted.');
    const connection=await device.connect();
    const transport=await adbDaemonAuthenticate({serial:device.serial,connection,
      credentialManager:new AdbWebCryptoCredentialManager(storage,'ECE445 Camera'),
      onPublicKeyAuthentication:()=>handlers.log('Waiting for you to allow the new USB debugging key on the phone.')});
    adb=new Adb(transport);
    handlers.device(device.name||device.serial);
    handlers.log('Loading camera server to phone.');
    const response=await fetch('/camera/scrcpy-server-v5.0.1');
    if(!response.ok)throw new Error('Camera server download failed. Reload the page.');
    const path='/data/local/tmp/ece445-browser-camera.jar';
    await AdbScrcpyClient.pushServer(adb,response.body,path);
    const settings={videoSource:'camera',videoCodec:'h264',audio:false,control:false,
      cameraSize:options.size,cameraFps:options.fps,videoBitRate:options.bitrate,
      tunnelForward:true};
    if(['front','back'].includes(options.camera))settings.cameraFacing=options.camera;
    else settings.cameraId=options.camera;
    client=await AdbScrcpyClient.start(adb,path,new AdbScrcpyOptions5_0_1(settings));
    client.output.pipeTo(new WritableStream({write:handlers.log})).catch(()=>{});
    const video=await client.videoStream;
    clearTimeout(startupTimeout);
    reader=video.stream.getReader();
    const finished=(async()=>{
      try{while(!closed){const {done,value}=await reader.read();if(done)break;handlers.packet(value);}}
      finally{await cleanup();}
    })();
    return {close:cleanup,finished};
  }catch(error){await cleanup();throw error;}
}
