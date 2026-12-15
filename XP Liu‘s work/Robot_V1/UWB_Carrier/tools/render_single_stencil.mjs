import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const sharp=require('C:/Users/xpliu/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/sharp');
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../stencil_single');
await sharp(path.join(root,'Top_Stencil_Preview.svg'),{density:400})
  .resize(950).flatten({background:'#ffffff'}).png()
  .toFile(path.join(root,'Top_Stencil_Preview.png'));
console.log('Rendered exported single-unit stencil artwork.');
