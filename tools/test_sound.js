/* The page's sound ring: continuity, clock drift, gaps, bursts and jumps, without a sound card. */
const assert=require('node:assert/strict');
const {SoundRing}=require('./sound.js');
const RATE=65536,FRAME=280896/16777216,DELAY=.12;
/* card: how much faster the sound card runs than its nominal rate. arrive(k): lateness of frame k in seconds, or null if it never comes */
function run({seconds=20,card=1,arrive=()=>0,latency=.02,tone=440}) {
  const ring=new SoundRing(RATE),out=[],frames=[];let phase=0;
  for(let k=0;k*FRAME<seconds;k++){const n=k%3===2?1100:1096,s=new Int16Array(n*2);for(let i=0;i<n;i++){s[2*i]=s[2*i+1]=Math.round(16000*Math.sin(phase));phase+=2*Math.PI*tone/RATE;}
    const late=arrive(k);if(late!==null)frames.push({at:k*FRAME+late,due:k*FRAME+DELAY,s});}
  frames.sort((a,b)=>a.at-b.at);let next=0;const L=new Float32Array(128),R=new Float32Array(128),errors=[];
  for(let t=0;t<seconds;t+=128/RATE/card) {
    while(next<frames.length && frames[next].at<=t){const f=frames[next++];ring.push(f.s,f.due-t-latency);if(ring.playing)errors.push([t,ring.error]);}
    ring.pull(L,R);for(const v of L)out.push(v);assert.deepEqual(L[5],R[5]);
  }
  return {ring,out,errors};
}
/* the largest change between neighbours: a click is far above the tone's own slope */
const slope=2*Math.PI*440/RATE*16000/32768;
const peak=x=>x.reduce((a,b)=>Math.max(a,b),0);
const steepest=x=>{let m=0;for(let i=1;i<x.length;i++)m=Math.max(m,Math.abs(x[i]-x[i-1]));return m;};
{
  const r=run({});assert.equal(r.ring.gaps,0);assert.equal(r.ring.jumps,0);assert(steepest(r.out)<slope*1.05,'click');
  const settled=r.out.slice(RATE);assert(peak(settled)>.48);
  assert(settled.findIndex(v=>v!==0)<128);
}
for(const card of [1.0005,.9995,1.002]) {
  const r=run({seconds:60,card});assert.equal(r.ring.gaps,0,'drift '+card);assert.equal(r.ring.jumps,0);
  assert(Math.abs(r.errors.at(-1)[1])<.025,'sound and picture apart: '+r.errors.at(-1)[1]);assert(steepest(r.out)<slope*1.06);
}
{ // jitter and bursts shorter than the buffer are never heard
  let seed=1;const rnd=()=>(seed=seed*1103515245+12345&0x7fffffff)/0x7fffffff;
  const r=run({seconds:30,arrive:k=>k%40<4?(4-k%40)*FRAME:rnd()*.012});assert.equal(r.ring.gaps,0);assert.equal(r.ring.jumps,0);assert(steepest(r.out)<slope*1.05);
}
{ // the game held for a second (synchronization): fades out, stays silent, comes back in place, no click
  const r=run({seconds:10,arrive:k=>k*FRAME>4&&k*FRAME<5?null:0});assert.equal(r.ring.gaps,1);assert(steepest(r.out)<slope*1.3,'click '+steepest(r.out)/slope);
  const mid=r.out.slice(4.3*RATE,4.95*RATE);assert(mid.every(v=>v===0));assert(peak(r.out.slice(6*RATE))>.48);assert(Math.abs(r.ring.error)<.02);
}
{ // a wait longer than the buffer, then everything at once: back in place at once, not late by the wait
  const r=run({seconds:9,arrive:k=>k*FRAME>4&&k*FRAME<4.2?4.2-k*FRAME:0});assert.equal(r.ring.gaps,1);
  assert(r.errors.filter(e=>e[0]>4.3).every(e=>Math.abs(e[1])<.02),'late after a burst');assert(steepest(r.out)<slope*1.3);
}
{ // the picture's delay grows (Bluetooth) or shrinks: one jump at most, then together again
  for(const change of [.25,-.2]) {
    const ring=new SoundRing(RATE),L=new Float32Array(128),R=new Float32Array(128),s=new Int16Array(1097*2).fill(8000),base=change<0?.3:.1;let next=0;
    for(let t=0;t<12;t+=128/RATE){if(t>=next){ring.push(s,(t>5?base+change:base));next+=1097/RATE;}ring.pull(L,R);}
    assert(ring.jumps<=2,'jumps '+ring.jumps);assert(Math.abs((ring.written-ring.read)/RATE-(base+change))<.03,'not together');
  }
}
{ // a page left behind for minutes keeps a bounded queue
  const ring=new SoundRing(RATE),s=new Int16Array(1097*2);for(let i=0;i<6000;i++)ring.push(s,.1);assert(ring.written-ring.read<ring.size);
}
console.log('OK: sound ring continuity, drift, jitter, gaps and jumps');
