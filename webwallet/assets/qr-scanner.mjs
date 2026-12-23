// Camera/image decoding only. Never receives keys or executes QR content.
let decoderPromise;
async function softwareDecoder(){
  if(!decoderPromise)decoderPromise=import('./vendor/jsQR-1.4.0.js').then(()=>{
    if(typeof globalThis.jsQR!=='function')throw new Error('QR decoder unavailable.');
    return globalThis.jsQR;
  }).catch(error=>{decoderPromise=null;throw error;});
  return decoderPromise;
}
export function paymentQRText(value){
  if(typeof value!=='string'||value.length>2048||/[\x00-\x20\x7f]/.test(value))throw new Error('Scan one Atho address or payment request only.');
  if(!/^(?:[AT][1-9A-HJ-NP-Za-km-z]+|atho:[^\s]+)$/.test(value))throw new Error('This QR is not an Atho payment address or request.');
  return value;
}
export function createQRScanner(video,onText,onError){
  const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d',{willReadFrequently:true});
  let stream,closed=false,running=false,timer,detector,busy=false;
  function stopCamera(){running=false;clearTimeout(timer);stream?.getTracks().forEach(track=>track.stop());stream=null;video.srcObject=null;video.hidden=true;}
  function close(){closed=true;stopCamera();document.removeEventListener('visibilitychange',visibility);window.removeEventListener('pagehide',close);canvas.width=canvas.height=0;}
  function visibility(){if(document.hidden){stopCamera();if(!closed)onError('Camera paused. Tap Use camera to scan again.');}}
  document.addEventListener('visibilitychange',visibility);window.addEventListener('pagehide',close);
  async function decode(source,width,height){
    if(!width||!height||!ctx)return null;
    const scale=Math.min(1,960/Math.max(width,height));
    canvas.width=Math.max(1,Math.round(width*scale));canvas.height=Math.max(1,Math.round(height*scale));
    ctx.drawImage(source,0,0,canvas.width,canvas.height);
    if(detector){try{const rows=await detector.detect(canvas);if(rows.length>1)throw new Error('Show only one payment QR at a time.');if(rows.length)return rows[0].rawValue;}catch(error){if(error.message==='Show only one payment QR at a time.')throw error;detector=null;}}
    const decodePixels=await softwareDecoder();if(closed)return null;
    return decodePixels(ctx.getImageData(0,0,canvas.width,canvas.height).data,canvas.width,canvas.height,{inversionAttempts:'attemptBoth'})?.data??null;
  }
  async function accept(text){if(closed||text==null)return false;await onText(paymentQRText(text));return true;}
  async function tick(){
    if(closed||!running)return;
    try{if(video.readyState>=2&&await accept(await decode(video,video.videoWidth,video.videoHeight)))return;}
    catch(error){if(!closed)onError(error.message);}
    if(!closed&&running)timer=setTimeout(tick,250);
  }
  async function start(){
    if(closed||running||busy)return;busy=true;
    try{
      if(!isSecureContext||!navigator.mediaDevices?.getUserMedia)throw new Error('Camera access needs HTTPS and a supported browser. Choose a QR image or paste the address instead.');
      if('BarcodeDetector'in globalThis){try{detector=new BarcodeDetector({formats:['qr_code']});}catch{detector=null;}}
      // Only a user click calls start. Never request microphone access.
      const acquired=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'},width:{ideal:960},height:{ideal:720}},audio:false});
      if(closed||document.hidden){acquired.getTracks().forEach(track=>track.stop());return;}
      stream=acquired;video.srcObject=stream;video.hidden=false;await video.play();
      if(closed)return;running=true;tick();
    }catch(error){stopCamera();if(!closed)onError(error.name==='NotAllowedError'?'Camera permission was denied. Allow camera access in browser settings, choose a QR image, or paste the address.':error.message||'Camera unavailable. Choose a QR image or paste the address.');}
    finally{busy=false;}
  }
  async function image(file){
    if(closed||busy||!file)return;stopCamera();busy=true;let url;
    try{
      if(!['image/png','image/jpeg','image/webp'].includes(file.type)||file.size>8*1024*1024)throw new Error('Choose a PNG, JPEG or WebP image under 8 MB.');
      url=URL.createObjectURL(file);const img=new Image();img.src=url;await img.decode();if(closed)return;
      if(img.naturalWidth*img.naturalHeight>24_000_000)throw new Error('Image is too large. Crop it to the QR code first.');
      if(!await accept(await decode(img,img.naturalWidth,img.naturalHeight))&&!closed)onError('No readable payment QR found. Try a clearer image or paste the address.');
    }catch(error){if(!closed)onError(error.message);}finally{if(url)URL.revokeObjectURL(url);busy=false;}
  }
  return {start,image,close};
}
