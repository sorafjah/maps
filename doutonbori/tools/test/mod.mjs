// 部品としての動き：地面、当たり判定、隠す・壊す・取り出す
import {open} from './lib.mjs';
const {p,done}=await open({w:640,h:360,url:'index.html?q=low'});await p.waitForFunction(()=>window.__game?.state.ready,{timeout:60000});
const r=await p.evaluate(()=>{const g=__game,t=g.town;document.querySelector('#help').hidden=true;g.api.manual(true);const B=t.buildings,o={};
 o.建物=B.length;o.地面=[t.ground(0,36),t.ground(-88,-100),t.ground(0,-1),t.ground(0,-1,{bridge:false}),t.ground(100,-1),t.ground(100,12)].map(v=>+v.toFixed(2));o.種類=[t.kindAt(-88,-100),t.kindAt(120,36),t.kindAt(100,-1),t.kindAt(100,12)];
 let bad=0,n=0;for(const b of B){const c=b.fp.reduce((s,q)=>[s[0]+q[0]/b.fp.length,s[1]+q[1]/b.fp.length],[0,0]);n++;const q=t.pushOut(...c,1.5);if(t.touching(q.x,q.z,1.2).length)bad++}let b2=0;for(let i=0;i<3000;i++){const x=Math.random()*780-330,z=Math.random()*540-290,q=t.pushOut(x,z,1.5);if(t.touching(q.x,q.z,1.4).length)b2++}o.どこからでも=b2+'/3000';
 o.押し出し後もめり込む=bad+'/'+n;
 let hl=0;for(const b of B.slice(0,300)){const h=t.raycast({x:b.x,y:200,z:b.z},{x:0,y:-1,z:0},400);if(h&&Math.abs(h.point.y-h.object.top)<.01)hl++}o.真上からの線=hl+'/300';
 const mh=B.map(b=>Math.abs(b.h-b.mh)).sort((a,b)=>a-b);o.高さの差PLATEAU計測値=[mh[mh.length>>1],mh[Math.floor(mh.length*.9)]].map(v=>+v.toFixed(2));
 const T0=performance.now();for(let i=0;i<20000;i++)t.touching(Math.random()*800-340,Math.random()*550-290,3);o.判定1回us=+((performance.now()-T0)/20).toFixed(1);
 return o});console.log(r);
const s=k=>p.screenshot({path:`/tmp/s/mod_${k}.jpg`,type:'jpeg'});
await p.evaluate(()=>{const g=__game,t=g.town;window.v=()=>g.api.view([60,60,-10],[120,12,60]);v();g.api.tick(1)});await s(0);
console.log(await p.evaluate(()=>{const g=__game,t=g.town,near=t.buildings.filter(b=>Math.hypot(b.x-115,b.z-62)<45);near.slice(0,3).forEach(b=>t.collapse(b,{dir:{x:1,z:0}}));const m=t.detach(near[4]);m.position.y+=35;m.rotation.z=.5;g.scene.add(m);t.hide(near[3]);g.api.tick(24,1/30);v();g.api.tick(1,.001);return near.slice(0,5).map(b=>[b.id,b.hidden])}));await s(1);
console.log(await p.evaluate(()=>{const g=__game,t=g.town;g.api.tick(80,1/30);const h=t.objects.filter(o=>o.hidden).length;t.reset();v();g.api.tick(1);return [h,t.objects.filter(o=>o.hidden).length]}));await s(2);
console.log(p.errs.filter(e=>!/ReadPix/.test(e)));await done();
