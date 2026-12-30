#include <stdint.h>
/* Replica stream 0x800. The PC runs the same cartridge image as the console; what goes through the cable is what that
   copy needs to stay the console's: for every VBlank the keys the game read, whether its frame was finished and the
   random generator, and, in the time the game spends waiting for VBlank, hashes of its memory page by page. Where the
   copy differs the PC asks for those pages and receives the console's own bytes. No game memory is ever written here. */
#define U8(a) (*(volatile uint8_t*)(a))
#define U16(a) (*(volatile uint16_t*)(a))
#define U32(a) (*(volatile uint32_t*)(a))
#define SLOW __attribute__((section(".scheduler")))
extern uint32_t original_irq;
extern void sd_send_fast(const uint16_t*,unsigned);
extern uint32_t crc32_arm(const uint16_t*,unsigned);
extern uint32_t page_hash(const volatile void*,unsigned);
/* Italian Emerald rev 0: gMain, its VBlank count, keys as last read, random generator, clock as last read */
#define GMAIN 0x030022c0
#define COUNT 0x030022e0
#define KEYS 0x030022e8
#define RNG 0x03005d80
#define RTC 0x03000dc0
#define MAXPAY 240
/* Compared pages of 1 KB: 0-243 EWRAM, 244-273 IWRAM, 274-369 VRAM, 370 palette, 371 OAM (tools/replica_core.py). */
#define PAGES 372
#define SWEEP_END 150   /* idle work ends at this scanline */
#define TIMER_STEP 193  /* idle check every ten scanlines: 64-cycle prescaler */
/* What the PC writes in the long slot: a number of its own for the request, one of these, 25 words, check word. */
#define LIGHT 0x5a01    /* send the pages marked, in the time left by the game */
#define AUDIT 0x5a02    /* hold the game, compare every page, send those that differ */
#define PAGES_WANTED 0x5a03  /* answer inside an audit (the number is the audit's): the pages that differ */
#define HISTORY 0x5a04  /* send the VBlank records again from the count in words 2-3 */
#define PAST 256
static uint16_t packet[12+MAXPAY];
static struct{uint16_t flags,rng_lo,rng_hi;}history[PAST];
volatile uint32_t recorded;static uint32_t sequence;static unsigned unsent;
volatile uint32_t last_vblank,in_work,tick_owed;
volatile struct{uint32_t flag,rng;}irq_intr={1,0};   /* written by the interrupt wrapper before the game's handler */
static unsigned enabled,held,want_audit,answered,since_slot,sweep,idle_round,free_lines,request_done;
static uint32_t resend;static unsigned resending;
static uint16_t wanted[24];static unsigned piece,has_wanted;
static uint16_t reply[28];
#ifdef BENCH
/* Emulator bench only (tools/replica_bench.py): the emulated Link port is not visible from outside, so what is clocked
   out is also left in this ring, and the PC's answers are read from here after clocking the slot. */
#define RING 2048
volatile struct{uint32_t written;uint16_t present,request;uint16_t answer[28];uint16_t ring[RING];}bench;
#endif
SLOW static void clock_out(const uint16_t*p,unsigned n){
 sd_send_fast(p,n);
#ifdef BENCH
 for(unsigned i=0;i<n;i++)bench.ring[(bench.written+i)&(RING-1)]=p[i];
 bench.written+=n;
#endif
}
SLOW static uint16_t crc16(const uint16_t*d,unsigned n){
 static const uint16_t t[16]={0,0x1021,0x2042,0x3063,0x4084,0x50a5,0x60c6,0x70e7,0x8108,0x9129,0xa14a,0xb16b,0xc18c,0xd1ad,0xe1ce,0xf1ef};
 uint16_t c=65535;for(unsigned i=0;i<n;i++){unsigned w=d[i];
 for(unsigned j=0;j<2;j++){c^=(w&255)<<8;w>>=8;c=(c<<4)^t[c>>12];c=(c<<4)^t[c>>12];}}
 return c;
}
SLOW static void emit(unsigned version,unsigned type,unsigned n){
 packet[0]=0xb47e;packet[1]=0x5647;packet[2]=version;packet[3]=type;packet[4]=sequence;packet[5]=sequence>>16;packet[6]=n;packet[7]=0;
 uint32_t c=crc32_arm(packet+12,n);packet[8]=c;packet[9]=c>>16;packet[10]=crc16(packet+2,8);packet[11]=0x5aa5;
 clock_out(packet,n+12);
 if(version==0x800)sequence++;
}
SLOW static void put32(unsigned at,uint32_t v){packet[12+at]=v;packet[13+at]=v>>16;}
/* Address and size of a compared page. Skipped: the resident's own memory, the stacks and the interrupt vector. */
SLOW static uint32_t page_at(unsigned p,unsigned*bytes){
 *bytes=1024;
 if(p<244){if(p==243)*bytes=0x380;return 0x02000000+p*1024;}
 p-=244;
 if(p<30){
  if(p==10){*bytes=0x140;return 0x03002800;}
  if(p==11){*bytes=0xa0;return 0x03002f60;}
  /* The mixer's sample buffer (0x030066d0-0x03007330) depends on cycles, not on the game: around it only. */
  if(p==25)*bytes=0x2c0;
  if(p>25 && p<29){*bytes=0xc0;return 0x03007340;}
  return 0x03000000+p*1024;
 }
 p-=30;
 if(p<96)return 0x06000000+p*1024;
 return p==96?0x05000000:0x07000000;
}
SLOW static uint32_t hash_of(unsigned p){unsigned n;uint32_t a=page_at(p,&n);return page_hash((const volatile void*)a,n>>5);}
/* Half-duplex answer slot of the unified Pico firmware (0.8.1; the short form also 0.6-0.8.0): after an END packet the
   GBA holds SC high, the Pico drives SD. Two bits: "present" (0) and "the PC asks something"; the long form goes on
   with 28 words from the PC, the last of which makes their xor 0x5aa5. Returns 1 when the PC asks (short) or when the
   answer is whole (long). */
SLOW __attribute__((noinline,noclone)) static unsigned slot(unsigned wide){
 uint16_t*p=packet+12;volatile uint16_t*r=(volatile uint16_t*)0x04000134;
 for(unsigned i=0;i<12;i++)p[i]=0;
 p[6]=1;p[10]=2|16384|(wide?32768:0);
 emit(0x600,2,12);
 packet[0]=0;clock_out(packet,1);   /* flush the last END bits from a shifted 16-bit receive group */
 *r=0x8010;*r=0x8011;
 for(volatile unsigned i=0;i<128;i++){}
 unsigned a=*r&2;
 *r=0x8010;for(volatile unsigned i=0;i<16;i++){}
 *r=0x8011;for(volatile unsigned i=0;i<16;i++){}
 unsigned b=*r&2,x=0;
 if(wide)for(unsigned w=0;w<28;w++){
  unsigned word=0;
  for(unsigned bit=0;bit<16;bit++){*r=0x8010;*r=0x8010;*r=0x8011;word|=((*r>>1)&1)<<bit;}
  reply[w]=word;x^=word;
 }
#ifdef BENCH
 a=bench.present?0:2;b=bench.request?2:0;if(!wide)bench.request=0;
 if(wide){x=0;for(unsigned w=0;w<28;w++)x^=reply[w]=bench.answer[w];}
#endif
 *r=0x8010;for(volatile unsigned i=0;i<16;i++){}
 for(unsigned i=0;i<14;i++){*r=0x8011;*r=0x8010;}
 *r=0x8030;
 answered=!a;
 if(wide)return !a && x==0x5aa5;
 return !a && b;
}
/* Called by the interrupt wrapper right after the game's VBlank handler, in interrupt mode, for every VBlank. */
SLOW void record(void){
 uint32_t now=U32(COUNT);if(now==recorded)return;
 /* A count that went by unseen keeps no old content: same keys, game at work. */
 if(now-recorded==2)history[(now-1)&(PAST-1)]=(typeof(history[0])){U16(KEYS)&1023,0,0};
 recorded=now;unsigned i=now&(PAST-1);uint32_t rng=irq_intr.rng;unsigned drew=0;
 /* Not seen before the handler: its value now, which is one draw later unless a link, frontier or recorded battle is
    on (two draws later in an ordinary battle: rare enough). */
 if(irq_intr.flag>>16){rng=U32(RNG);drew=!((U8(GMAIN+0x439)&2) && (U32(0x02022fec)&0x013f0102));}
 history[i].flags=(U16(KEYS)&1023)|(drew<<14)|((irq_intr.flag&1)?0:32768);
 history[i].rng_lo=rng;history[i].rng_hi=rng>>16;
 if(unsent<PAST)unsent++;
}
SLOW static void timer_off(void){U16(0x04000106)=0;U16(0x04000200)&=~0x10;U16(0x04000202)=0x10;}
SLOW static void timer_arm(void){
 U16(0x04000106)=0;U16(0x04000104)=65536-TIMER_STEP;U16(0x04000202)=0x10;U16(0x04000106)=0xc1;U16(0x04000200)|=0x10;
}
/* The last n records up to a VBlank count. */
SLOW static void send_records(uint32_t last,unsigned n){
 put32(0,last);packet[14]=n|(answered<<8);packet[15]=free_lines;
 for(unsigned i=0;i<4;i++)packet[16+i]=U16(RTC+i*2);
 uint16_t*d=packet+20;
 for(unsigned i=0;i<n;i++){unsigned k=(last-n+1+i)&(PAST-1);*d++=history[k].flags;*d++=history[k].rng_lo;*d++=history[k].rng_hi;}
 emit(0x800,20,8+n*3);
}
/* Pieces of a page: 256 bytes, or two words when they all hold the same value. */
SLOW static void send_piece(unsigned page,unsigned at,unsigned count){
 unsigned bytes;const volatile uint16_t*s=(const volatile uint16_t*)(page_at(page,&bytes)+at);
 unsigned n=bytes-at;if(n>256)n=256;n>>=1;
 uint16_t*d=packet+12;d[0]=page;d[1]=at;put32(2,count);
 unsigned same=1;
 for(unsigned i=0;i<n;i++){d[4+i]=s[i];if(d[4+i]!=d[4])same=0;}
 if(same)d[1]=at|32768;
 emit(0x800,24,same?5:4+n);
}
SLOW static void rest(unsigned lines){while(lines--){unsigned l=U16(0x04000006);while(U16(0x04000006)==l){}}}
#define LIST(X) X(0x000) X(0x004) X(0x080) X(0x082) X(0x084) X(0x088) X(0x200) X(0x204)
/* The game is stopped inside its own wait, before a VBlank, with interrupts off: nothing changes until every page the
   PC does not have as it is here has been sent. Timer 0 drives the sound samples: stopped with the rest, it resumes
   on the same sample, on the same scanline. */
SLOW static void audit(void){
 U16(0x04000208)=0;
 unsigned line=U16(0x04000006),timer=U16(0x04000102),psg=U16(0x04000080),raster=U16(0x040000ba),flags=U16(0x04000202);
 U16(0x04000102)=timer&~0x80;U16(0x04000080)=0;
 if((raster&0xb000)==0xa000)U16(0x040000ba)=raster&0x7fff;
 uint32_t count=U32(COUNT),rng=U32(RNG);unsigned id=count&0xffff,n=0,whole=0;
 put32(0,count);packet[14]=U16(KEYS);put32(3,rng);
 for(unsigned i=0;i<4;i++)packet[17+i]=U16(RTC+i*2);
 {
#define TAKE(a) packet[21+n]=a;packet[22+n]=(a)==0x80?psg:U16(0x04000000+(a));n+=2;
 LIST(TAKE)
 }
 emit(0x800,22,9+n);
 for(unsigned p=0;p<PAGES;){
  unsigned k=0;
  for(;k<116 && p+k<PAGES;k++)put32(4+2*k,hash_of(p+k));
  put32(0,count);packet[14]=p;packet[15]=k;emit(0x800,23,4+2*k);p+=k;
 }
 for(unsigned tries=0;tries<400 && !whole;tries++){
  if(slot(1) && reply[0]==id && reply[1]==PAGES_WANTED)whole=1;
  else for(volatile unsigned i=0;i<600;i++){}
 }
 /* No answer in about half a second: the game goes on, the PC will ask again. */
 for(unsigned p=0;whole && p<PAGES;p++){
  if(!((reply[2+(p>>4)]>>(p&15))&1))continue;
  unsigned bytes;page_at(p,&bytes);
  /* pauses: up to two seconds of data without the game's own gaps must not fill the Pico's buffer */
  for(unsigned at=0;at<bytes;at+=256){send_piece(p,at,count);rest(6);}
 }
 put32(0,count);packet[14]=whole;emit(0x800,25,3);
 U16(0x04000080)=psg;
 while(U16(0x04000006)==line){}
 while(U16(0x04000006)!=line){}
 U16(0x04000102)=timer;
 /* requests that came meanwhile belong to frames the game has not lived */
 U16(0x04000202)=~flags&0x3fff;
 want_audit=0;has_wanted=0;
 U16(0x04000208)=1;
}
/* Entered from timer 1 when the game waits for VBlank, in system mode with interrupts enabled. */
SLOW void idle(void){
 if(!enabled){timer_off();return;}
 unsigned line=U16(0x04000006);
 if(line>=SWEEP_END){if(line<160)timer_off();return;}
 if(!idle_round){
  idle_round=1;free_lines=SWEEP_END-line;
  if(want_audit){audit();timer_off();return;}
  since_slot++;
  if(since_slot>=8 && line<SWEEP_END-24){
   since_slot=0;
   if(slot(0) && slot(1) && reply[0]!=request_done){
    request_done=reply[0];
    if(reply[1]==AUDIT)want_audit=1;
    else if(reply[1]==LIGHT){for(unsigned i=0;i<24;i++)wanted[i]=reply[2+i];piece=0;has_wanted=1;}
    else if(reply[1]==HISTORY){resend=reply[2]|(uint32_t)reply[3]<<16;resending=1;}
   }
  }
 }
 uint32_t count=last_vblank;
 while(resending){
  if(U16(0x04000006)+42>=SWEEP_END || U32(COUNT)!=count)break;
  uint32_t left=recorded-resend+1;
  if((int32_t)left<=0 || left>=PAST-8){resending=0;break;}
  unsigned n=left>70?70:left;
  send_records(resend+n-1,n);resend+=n;
 }
 while(has_wanted){
  line=U16(0x04000006);if(line+27>=SWEEP_END || U32(COUNT)!=count)break;
  unsigned page=piece>>2,at=(piece&3)*256,bytes;
  if(page>=PAGES){has_wanted=0;break;}
  if(!((wanted[page>>4]>>(page&15))&1)){piece=(page+1)<<2;continue;}
  page_at(page,&bytes);if(at>=bytes){piece=(page+1)<<2;continue;}
  send_piece(page,at,count);
  piece++;
 }
 for(;;){
  line=U16(0x04000006);
  if(line+14>=SWEEP_END || line>=160 || U32(COUNT)!=count)break;
  /* four scanlines to hash a page of EWRAM and half to send its hash, six for the packet itself */
  unsigned most=((SWEEP_END-line-6)*55)>>8,k=0;if(most>58)most=58;
  for(;k<most && U16(0x04000006)<SWEEP_END-6;k++)put32(4+2*k,hash_of((sweep+k)%PAGES));
  /* VBlank came: the game's memory may have changed under the hashes */
  if(!k || U32(COUNT)!=count)break;
  put32(0,count);packet[14]=sweep;packet[15]=k;emit(0x800,21,4+2*k);
  sweep=(sweep+k)%PAGES;
 }
 timer_off();
 if(tick_owed){tick_owed=0;extern void tick(void);tick();}
}
/* Once per VBlank, after the game's handler, in system mode with interrupts enabled. */
SLOW void tick(void){
 uint32_t now=U32(COUNT);if(now==last_vblank)return;last_vblank=now;
 unsigned pressed=(U16(0x04000130)&0x304)==0;
 if(pressed && !held){enabled^=1;want_audit=1;has_wanted=0;resending=0;unsent=0;}
 held=pressed;
 if(!enabled){timer_off();return;}
 /* some rooms poll the link port: only the register is restored */
 U16(0x04000134)=0x8030;
 unsigned waiting=history[now&(PAST-1)].flags>>15;
 idle_round=0;
 /* A busy game (loading, saving) is told about every fourth VBlank; nothing is lost, the entries wait. */
 if(waiting || unsent>=4){
  /* three records more than needed: a lost packet or two leave no hole */
  unsigned n=unsent+3;if(n>40)n=40;
  send_records(now,n);
  unsent=0;free_lines=0;
 }
 timer_arm();
}
