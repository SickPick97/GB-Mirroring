/* Sound of the page. One file for its two sides: the ring that runs in the audio thread (AudioWorklet) and the player
   the page talks to. Every picture brings the sound of its own frame; the ring keeps it as far from the loudspeaker as
   the picture is from being shown, so the two stay together whatever the network, the page or the sound card do. */
class SoundRing {
  constructor(rate) {
    this.rate=rate;this.size=1<<17;this.left=new Float32Array(this.size);this.right=new Float32Array(this.size);
    this.written=0;this.read=0;this.playing=false;this.skip=false;this.gain=0;this.speed=1;this.target=.1;
    this.error=0;this.gaps=0;this.jumps=0;this.late=0;this.fade=1/(.004*rate);this.reserve=Math.ceil(.006*rate);
  }
  /* samples: interleaved s16 stereo. target: seconds from now to when the last of them should be heard. */
  push(samples,target) {
    const n=samples.length>>1,mask=this.size-1;
    for(let i=0;i<n;i++){const at=(this.written+i)&mask;this.left[at]=samples[2*i]/32768;this.right[at]=samples[2*i+1]/32768;}
    this.written+=n;this.target=Math.min(.6,Math.max(.03,target));
    if(this.written-this.read>this.size-4096)this.read=this.written-Math.floor(this.target*this.rate);
    const ahead=(this.written-this.read)/this.rate;
    if(!this.playing) {
      // Frames that come together after a wait: the first are already late, and starting with them would leave the
      // sound behind the picture. After half a second it is not a burst but a slow loudspeaker: start anyway.
      this.late=target<.03?this.late+1:0;
      if(ahead>=this.target && (!this.late || this.late>30)){this.read=this.written-Math.floor(this.target*this.rate);this.playing=true;this.gain=0;this.error=0;this.skip=false;this.speed=1;}
      return;
    }
    // The console's crystal and the sound card's never agree exactly: up to 0.5% faster or slower, which nobody hears.
    this.error+=(ahead-this.target-this.error)*.03;
    this.speed=1+Math.min(.005,Math.max(-.005,this.error*.1));
    if(Math.abs(this.error)>.08 && !this.skip){this.skip=true;this.jumps++;}
  }
  pull(left,right) {
    const mask=this.size-1,L=this.left,R=this.right;
    for(let i=0;i<left.length;i++) {
      if(!this.playing){left[i]=right[i]=0;continue;}
      const ahead=this.written-this.read;
      if(ahead<=this.reserve || this.skip) {
        this.gain-=this.fade;
        if(this.gain<=0 || ahead<=3) {
          // faded out: either everything heard so far was all there was, or it is time to move to the right place
          this.gain=0;
          if(this.skip && this.error>0){this.read=this.written-Math.floor(this.target*this.rate);this.error=0;this.skip=false;this.speed=1;}
          else{if(!this.skip)this.gaps++;this.playing=false;this.skip=false;}
          left[i]=right[i]=0;continue;
        }
      } else if(this.gain<1)this.gain=Math.min(1,this.gain+this.fade);
      const at=Math.floor(this.read),t=this.read-at,a=(at-1)&mask,b=at&mask,c=(at+1)&mask,d=(at+2)&mask;
      left[i]=this.gain*SoundRing.cubic(L[a],L[b],L[c],L[d],t);right[i]=this.gain*SoundRing.cubic(R[a],R[b],R[c],R[d],t);
      this.read+=this.speed;
    }
  }
  static cubic(a,b,c,d,t){return t===0?b:b+.5*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a)));}
  report(){return {ahead:Math.max(0,this.written-this.read)/this.rate,error:this.error,speed:this.speed,gaps:this.gaps,jumps:this.jumps,playing:this.playing};}
}
if(typeof registerProcessor==='function')registerProcessor('gbm-sound',class extends AudioWorkletProcessor {
  constructor() {
    super();this.ring=new SoundRing(sampleRate);this.blocks=0;
    this.port.onmessage=e=>this.ring.push(new Int16Array(e.data.samples),e.data.target-(currentTime-e.data.at));
  }
  process(inputs,outputs) {
    const out=outputs[0];this.ring.pull(out[0],out[1]);
    if(++this.blocks%256===0)this.port.postMessage(this.ring.report());
    return true;
  }
});
/* Page side. Browsers only let a page make sound after the user has touched it: start() is called from a click, or at
   once where it is allowed (OBS). */
class SoundPlayer {
  static RATE=65536;static MARGIN=180;   // samples a second; milliseconds a frame may be late without being missed
  constructor(){this.context=null;this.node=null;this.volume=null;this.level=1;this.state={ahead:0,error:0,speed:1,gaps:0,jumps:0,playing:false};}
  get on(){return !!this.node && this.context.state==='running';}
  /* how long after leaving the page's hands a sample is heard, in seconds */
  get latency(){const c=this.context;return c?(c.outputLatency||c.baseLatency||0):0;}
  async start() {
    if(!this.context) {
      this.context=new AudioContext({sampleRate:SoundPlayer.RATE,latencyHint:'interactive'});
      this.ready=this.context.audioWorklet.addModule('/sound.js').then(()=>{
        this.node=new AudioWorkletNode(this.context,'gbm-sound',{numberOfInputs:0,outputChannelCount:[2]});
        this.volume=this.context.createGain();this.volume.gain.value=this.level;
        this.node.connect(this.volume).connect(this.context.destination);
        this.node.port.onmessage=e=>{this.state=e.data;};
      });
    }
    await this.ready;
    // resume() stays pending for as long as the browser waits for a click: do not wait for it
    if(this.context.state!=='running')await Promise.race([this.context.resume(),new Promise(r=>setTimeout(r,400))]);
    return this.on;
  }
  async stop(){if(this.context)await this.context.suspend();this.state={...this.state,playing:false};}
  setVolume(v){this.level=v*v;if(this.volume)this.volume.gain.setTargetAtTime(this.level,this.context.currentTime,.02);}   // squared: even steps to the ear
  /* samples: ArrayBuffer of s16 stereo; wait: milliseconds until its picture is shown */
  push(samples,wait){if(this.on)this.node.port.postMessage({samples,target:wait/1000-this.latency,at:this.context.currentTime},[samples]);}
}
if(typeof module!=='undefined')module.exports={SoundRing};
