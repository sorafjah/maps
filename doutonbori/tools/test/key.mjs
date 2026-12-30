// キーボードの操作と、場所ごとの見た目
import {open} from './lib.mjs';const out=process.argv[2]||'/tmp/s/';
const {p,done}=await open({w:1280,h:720,url:'index.html?q=low'});await p.waitForFunction(()=>window.__game?.state.ready,{timeout:60000});await p.click('#go');
const st=()=>p.evaluate(()=>__game.api.state());await p.evaluate(()=>__game.api.manual(true));const tick=n=>p.evaluate(n=>__game.api.tick(n),n);let a=await st();const go=async(k,n=60)=>{await p.keyboard.down(k);await tick(n);await p.keyboard.up(k);const b=await st();const r=[k,b.pos.map((v,i)=>+(v-a.pos[i]).toFixed(1)).join(','),'向き',(b.yaw-a.yaw).toFixed(2)].join(' ');a=b;console.log(r)};
for(const k of ['w','ArrowUp','s','d','ArrowLeft','e','q'])await go(k);
await p.keyboard.press('n');await p.waitForTimeout(300);console.log('夜',await p.textContent('#bNight'));await p.keyboard.press('n');
const n=+(process.argv[3]||7);for(let i=0;i<n;i++){await p.evaluate(i=>__game.api.place(i),i);await tick(700);if(await p.evaluate(()=>!!__game.state.jump))console.log('着かない',i);await p.screenshot({path:`${out}pl${i}.jpg`,type:'jpeg',quality:85})}
console.log(p.errs.filter(e=>!/ReadPix/.test(e)));await done();
