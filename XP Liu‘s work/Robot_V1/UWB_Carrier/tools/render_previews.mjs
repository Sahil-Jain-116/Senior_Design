import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const sharp=require('C:/Users/xpliu/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/sharp');
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const placement=path.join(root,'review/Placement.svg');
let svg=fs.readFileSync(placement,'utf8');
svg=svg.replace(/width="[^"]*" height="[^"]*" viewBox="[^"]*"/,'width="64mm" height="64mm" viewBox="-16 -13 64 64"');
fs.writeFileSync(placement,svg);
for (const name of ['Placement','UWB_Carrier','Assembly']) {
  await sharp(path.join(root,'review',name+'.svg'),{density:200})
    .resize(name==='UWB_Carrier'?2400:1200).flatten({background:'#ffffff'})
    .png().toFile(path.join(root,'review',name+'.png'));
}
console.log('Rendered schematic and full placement proposal including overhang.');
