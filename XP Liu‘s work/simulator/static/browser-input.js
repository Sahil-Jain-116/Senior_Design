"use strict";
function readKeyboard(keys=new Set()){
 const held=(...codes)=>codes.some(code=>keys.has(code));
 return {supported:true,connected:true,slot:0,name:'Keyboard',axes:[Number(held('KeyD','ArrowRight'))-Number(held('KeyA','ArrowLeft')),0,0,0],triggers:[held('KeyS','ArrowDown')?.6:0,held('KeyW','ArrowUp')?.65:0],buttons:{a:false,b:false,rb:false,start:false}};
}
function keyboardEditing(target){return !!target?.closest?.('input,select,textarea,[contenteditable="true"]')}
// Browser-owned input only; no controller attached to the server is accessed.
function readBrowserGamepad(slot=0){
 const blank={supported:true,connected:false,slot,name:'Browser controller',axes:[0,0,0,0],triggers:[0,0],buttons:{a:false,b:false,rb:false,start:false}};
 let pads;try{pads=navigator.getGamepads?.()}catch{return blank}
 const pad=pads?.[slot];
 if(!pad?.connected||pad.mapping!=='standard')return blank;
 const axis=i=>Math.max(-1,Math.min(1,pad.axes[i]||0));
 const value=i=>Math.max(0,Math.min(1,pad.buttons[i]?.value||0));
 return {...blank,connected:true,name:pad.id,axes:[axis(0),-axis(1),axis(2),-axis(3)],triggers:[value(6),value(7)],buttons:{a:value(0)>.5,b:value(1)>.5,rb:value(5)>.5,start:value(9)>.5}};
}
