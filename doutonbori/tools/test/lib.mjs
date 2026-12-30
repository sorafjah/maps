// 使い方: PW=<playwright と three を入れたフォルダ> node shot.mjs ...
import {createRequire} from 'module';import http from 'http';import fs from 'fs';import path from 'path';import {fileURLToPath} from 'url';
export const PW=process.env.PW||'/home/user/w/pw',ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const {chromium}=createRequire(PW+'/x.js')('playwright');
const T={html:'text/html',js:'text/javascript',css:'text/css',json:'application/json',webp:'image/webp',jpg:'image/jpeg',glb:'model/gltf-binary'};
export async function open({w=960,h=540,url='index.html',touch=false,dpr=1,root=ROOT}={}){
  const s=http.createServer((q,r)=>{const f=path.join(root,decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{r.writeHead(e?404:200,{'content-type':T[f.split('.').pop()]||'application/octet-stream','access-control-allow-origin':'*'});r.end(d)})}).listen(0);
  const b=await chromium.launch({executablePath:process.env.CHROME||'/opt/pw-browsers/chromium',args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'],proxy:process.env.HTTPS_PROXY?{server:process.env.HTTPS_PROXY,bypass:'localhost'}:undefined});
  const c=await b.newContext({viewport:{width:w,height:h},hasTouch:touch,isMobile:touch,deviceScaleFactor:dpr,ignoreHTTPSErrors:true}),p=await c.newPage();
  p.errs=[];p.on('console',m=>{if(m.type()==='error'||m.type()==='warning')p.errs.push(m.text().slice(0,900))});p.on('pageerror',e=>p.errs.push('PAGEERR '+e.message));
  await p.route('**/npm/three@0.169.0/**',r=>r.fulfill({path:PW+'/node_modules/three/'+r.request().url().split('three@0.169.0/')[1].split('?')[0],contentType:'text/javascript',headers:{'access-control-allow-origin':'*'}}));
  await p.goto(`http://localhost:${s.address().port}/${url}`);
  return {p,b,done:async()=>{await b.close();s.close()}};
}
