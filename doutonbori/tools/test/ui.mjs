// 画面の大きさごとの見た目と、本物のタッチでの操作
import {open} from './lib.mjs';const out=process.argv[2]||'/tmp/s/';
const run=async([n,w,h])=>{const {p,done}=await open({w,h,touch:true,url:'index.html?q=low'});await p.waitForFunction(()=>window.__game?.state.ready,{timeout:60000});const L=[];
 const sh=k=>p.screenshot({path:`${out}${n}_${k}.jpg`,type:'jpeg',quality:80});await sh('help');
 if(h>w&&w<900){await done();return n+' たて：案内 '+(p.errs.filter(e=>!/ReadPix/.test(e)).join())}
 const over=await p.evaluate(()=>{const c=document.querySelector('#help .card');return [c.scrollHeight-c.clientHeight,c.scrollWidth-c.clientWidth]});L.push('説明はみ出し',over);
 await p.tap('#go');const c=await p.context().newCDPSession(p);const T=(t,x,y)=>c.send('Input.dispatchTouchEvent',{type:t,touchPoints:t==='touchEnd'?[]:[{x,y}]});
 const st=()=>p.evaluate(()=>__game.api.state());const a=await st();await T('touchStart',w*.4,h*.6);await p.waitForTimeout(1500);const b=await st();L.push('前進',Math.hypot(...a.pos.map((v,i)=>v-b.pos[i])).toFixed(1));
 await T('touchMove',w*.4+60,h*.6);await p.waitForTimeout(900);const d=await st();L.push('右へ',(d.yaw-b.yaw).toFixed(2));await T('touchMove',w*.4,h*.6-60);await p.waitForTimeout(700);const e=await st();L.push('上へ',(e.pitch-d.pitch).toFixed(2));await sh('fly');await T('touchEnd');await p.waitForTimeout(2500);const f=await st();await p.waitForTimeout(700);const g=await st();L.push('停止',Math.hypot(...f.pos.map((v,i)=>v-g.pos[i])).toFixed(2));
 await p.tap('#bBreak');await p.evaluate(()=>__game.api.view([40,30,-60],[0,10,-120]));await p.waitForTimeout(400);await p.touchscreen.tap(w*.45,h*.55);await p.waitForTimeout(900);await sh('break');L.push('壊した',(await st()).broken,'もどす',await p.isVisible('#bBack'));if(await p.isVisible('#bBack'))await p.tap('#bBack');
 await p.tap('#bNight');await p.tap('#bPlace');await p.waitForTimeout(300);await p.tap('#bData');await p.waitForTimeout(200);await sh('data');const q=(await st()).paused;await p.tap('#dClose');L.push('停止中',q,'→',(await st()).paused);
 const bx=await p.evaluate(()=>[...document.querySelectorAll('#hud button')].filter(b=>b.offsetParent).map(b=>{const r=b.getBoundingClientRect();return [b.id,Math.round(r.width),Math.round(r.height),r.right<=innerWidth&&r.bottom<=innerHeight]}));L.push(JSON.stringify(bx));
 L.push(p.errs.filter(e=>!/ReadPix/.test(e)).slice(0,3).join('|'));await done();return n+' '+L.join(' ')};
for(const l of await Promise.all([['s',667,311],['t',1024,768],['v',375,553]].map(run)))console.log(l);
