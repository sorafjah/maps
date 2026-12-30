// node art.mjs <playwright を入れたフォルダ> <出力先>
import {createRequire} from 'module';import fs from 'fs';import path from 'path';import {fileURLToPath} from 'url';
const [,,W,OUT]=process.argv;const {chromium}=createRequire(W+'/x.js')('playwright');
const b=await chromium.launch({executablePath:process.env.CHROME||'/opt/pw-browsers/chromium',proxy:process.env.HTTPS_PROXY?{server:process.env.HTTPS_PROXY,bypass:'localhost'}:undefined});const p=await b.newPage({ignoreHTTPSErrors:true});p.on('console',m=>console.log(m.text()));p.on('pageerror',e=>console.log('ERR',e.message));
const d=path.dirname(fileURLToPath(import.meta.url));
await p.setContent('<meta charset=utf-8>');await p.addStyleTag({url:'https://fonts.googleapis.com/css2?family=BIZ+UDPGothic:wght@700&family=Dela+Gothic+One&family=Mochiy+Pop+One&family=Reggae+One&family=RocknRoll+One&display=swap'});
const src=fs.readFileSync(d+'/art.js','utf8');const chars=[...new Set(src.match(/[\u3000-\u9fff\uff00-\uffef！。0-9]/g))].join('');
console.log('fonts',await p.evaluate(async c=>{const r=[];for(const f of['BIZ UDPGothic','Dela Gothic One','Mochiy Pop One','Reggae One','RocknRoll One'])r.push((await document.fonts.load(`700 40px "${f}"`,c)).length);return r},chars));
await p.addScriptTag({content:src+';window.OUT={facade:[F,.82],facade_m:[M,.6],signs:[A,.86]}'});
for(const k of['facade','facade_m','signs']){const u=await p.evaluate(k=>OUT[k][0].canvas.toDataURL('image/webp',OUT[k][1]),k);const f=Buffer.from(u.split(',')[1],'base64');fs.writeFileSync(`${OUT}/${k}.webp`,f);console.log(k,f.length)}
await b.close();
