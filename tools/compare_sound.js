// two s16 stereo raw files at 65536 Hz, same length: spectral likeness per 31 ms window, whatever the phase
const fs=require('fs');function load(p){const b=fs.readFileSync(p),n=b.length>>3,o=new Float64Array(n);for(let i=0;i<n;i++)o[i]=(b.readInt16LE(i*8)+b.readInt16LE(i*8+2)+b.readInt16LE(i*8+4)+b.readInt16LE(i*8+6))/4;return o}
const N=2048;function fft(re,im){for(let i=1,j=0;i<N;i++){let b=N>>1;for(;j&b;b>>=1)j^=b;j^=b;if(i<j){[re[i],re[j]]=[re[j],re[i]];[im[i],im[j]]=[im[j],im[i]]}}for(let l=2;l<=N;l<<=1){const a=-2*Math.PI/l;for(let i=0;i<N;i+=l)for(let k=0;k<l/2;k++){const c=Math.cos(a*k),s=Math.sin(a*k),x=re[i+k+l/2]*c-im[i+k+l/2]*s,y=re[i+k+l/2]*s+im[i+k+l/2]*c;re[i+k+l/2]=re[i+k]-x;im[i+k+l/2]=im[i+k]-y;re[i+k]+=x;im[i+k]+=y}}}
const W=new Float64Array(N).map((_,i)=>.5-.5*Math.cos(2*Math.PI*i/N));
function mag(x,at){const r=new Float64Array(N),m=new Float64Array(N);for(let i=0;i<N;i++)r[i]=x[at+i]*W[i];fft(r,m);const o=new Float64Array(N/2);for(let i=2;i<N/2;i++)o[i]=Math.hypot(r[i],m[i]);return o}
// level in 20 bands, dB: what an ear follows, also for noise, whose waveform never repeats
function bands(m){const o=[];for(let k=0,lo=4;k<20;k++){const hi=Math.max(lo+3,Math.round(lo*1.33));let e=0;for(let i=lo;i<Math.min(hi,N/2);i++)e+=m[i]**2;o.push(e);lo=hi}return o}
const [a,b]=[load(process.argv[2]),load(process.argv[3])];const n=Math.min(a.length,b.length),out=[],hi=[0,0],ear=[];
for(let t=0;t+N<=n;t+=N/2){const A=mag(a,t),B=mag(b,t);let e=0,p=0;for(let i=2;i<N/2;i++){e+=(A[i]-B[i])**2;p+=A[i]**2;if(i>N/4){hi[0]+=A[i]**2;hi[1]+=B[i]**2}}const P=bands(A),Q=bands(B),top=Math.max(...P,...Q,1e6);let d=0,w=0;for(let k=0;k<20;k++){const g=Math.max(P[k],Q[k]);if(g>top*1e-3){d+=Math.abs(10*Math.log10((P[k]+top*1e-4)/(Q[k]+top*1e-4)));w++}}ear.push(d/w);out.push(p<1e6?NaN:10*Math.log10(p/(e+1)))}
const v=out.filter(x=>!isNaN(x)).sort((x,y)=>x-y),q=f=>v.length?+v[Math.floor(v.length*f)].toFixed(1):null;
let runs=[],cur=0;out.forEach((x,i)=>{if(x<6){cur++}else{if(cur>3)runs.push([i-cur,cur]);cur=0}});if(cur>3)runs.push([out.length-cur,cur]);
let j=[0,0];[a,b].forEach((x,k)=>{const d=[];for(let i=2;i<n;i++)d.push(Math.abs(x[i]-2*x[i-1]+x[i-2]));d.sort((p,q)=>q-p);j[k]=Math.round(d[Math.floor(n*.0005)])});
const E=ear.slice().sort((x,y)=>x-y);
const far=ear.map((x,i)=>[i,+x.toFixed(1)]).filter(x=>x[1]>6);
console.log(JSON.stringify({bandsDifferBy:{p50:+E[E.length>>1].toFixed(2),p95:+E[Math.floor(E.length*.95)].toFixed(2),p99:+E[Math.floor(E.length*.99)].toFixed(2)},windowsOver6dB:far.length,where:far.slice(0,14),windows:v.length,sdB:{p1:q(.01),p5:q(.05),p50:q(.5)},below6dB:v.filter(x=>x<6).length,badRuns:runs.slice(0,12),highBandRatio:+(hi[1]/hi[0]).toFixed(3),sharpest:j}));
