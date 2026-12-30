// node shot.mjs 出力の頭 名前:x,y,z:見る x,y,z[:n] ...
import {open} from './lib.mjs';const [,,out,...v]=process.argv;
const {p,done}=await open({w:+(process.env.W||960),h:+(process.env.H||540),url:'index.html?q='+(process.env.Q||'high')});
await p.waitForFunction(()=>window.__game&&(__game.state.ready||!document.querySelector('#err').hidden),{timeout:60000}).catch(()=>{});
await p.evaluate(()=>{document.querySelector('#help').hidden=true;__game.api.manual(true)});
for(const s of v){const [n,a,b,k]=s.split(':');const st=await p.evaluate(([a,b,k])=>{const g=__game;g.api.night(k?1:0);g.api.view(a,b);g.api.tick(1,.016);return g.api.state()},[a.split(',').map(Number),b.split(',').map(Number),k]);await p.screenshot({path:`${out}${n}.jpg`,type:'jpeg',quality:82});console.log(n,st.calls,st.tris)}
console.log([...new Set(p.errs)].slice(0,6).join('\n'));await done();
