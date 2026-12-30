// 飛ぶ速さ、曲がる速さ、町のふち、建物にめりこまないか を数で確かめる
import {open} from './lib.mjs';
const {p,done}=await open({w:320,h:180,url:'index.html?q=low'});await p.waitForFunction(()=>window.__game?.state.ready,{timeout:60000});await p.click('#go');
console.log(await p.evaluate(()=>{const g=__game,a=g.api,r={},town=g.town,S=g.state;a.manual(true);g.renderer.render=()=>{};const spd=()=>S.v.length().toFixed(1);
 a.view([-88,14,150],[-88,14,0]);a.hold(0,0);a.tick(60);r['1秒後m/s']=spd();a.tick(240);r['低い所m/s']=spd();a.release();a.tick(120);r['離して2秒後']=spd();
 a.view([60,150,0],[200,150,0]);a.hold(0,0);a.tick(300);r['高い所m/s']=spd();
 for(const x of[.15,.3,.5,1]){a.view([60,150,0],[200,150,0]);a.hold(x,0);a.tick(180);const y=S.yaw;a.tick(60);r['指'+x+' 度/秒']=((y-S.yaw)*57.3).toFixed(1)+' 傾き'+(S.roll*57.3).toFixed(1);a.release()}
 a.view([420,20,0],[500,20,0]);a.hold(0,0);a.tick(1200);r['東のふち']=S.pos.toArray().map(v=>+v.toFixed(1));r['案内']=document.querySelector('#tip').textContent;a.release();
 let bad=0,n=0,jy=0,s=5;const R=()=>(s=(s*16807)%2147483647)/2147483647;for(let k=0;k<40;k++){let x,z;do{x=-300+R()*700;z=-260+R()*480}while(town.touching(x,z,3,14).length);a.view([x,14+R()*25,z],[x+R()-.5,20,z+R()-.5]);if(town.touching(S.pos.x,S.pos.z,2.4,S.pos.y).length)continue;a.hold((R()-.5)*1.2,0);for(let i=0;i<600;i++){const y=S.pos.y;a.tick(1);jy=Math.max(jy,Math.abs(S.pos.y-y)*60);n++;if(town.touching(S.pos.x,S.pos.z,.3,S.pos.y+.1).length)bad++}a.release()}
 r['建物の中']=bad+'/'+n;r['上下の最大m/s']=jy.toFixed(1);
 a.place(0,true);const T=[];for(let i=1;i<=7;i++){a.place(i%7);T.push(S.jump.T.toFixed(1));let m=0;for(let k=0;k<700&&S.jump;k++){const y=S.yaw;a.tick(1);m=Math.max(m,Math.abs(S.yaw-y)*60*57.3)}T.push(m.toFixed(0)+'度/秒')}r['場所の移動']=T.join(' ');return r}));
console.log(p.errs.filter(e=>!/ReadPix/.test(e)));await done();
