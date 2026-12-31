"""The PC's replica of the game running on the console.

The console sends, for every VBlank, which keys its game read and whether the game had finished its frame; the replica
is the same game (the user's own cartridge image) in mGBA, kept in memory and advanced exactly as those entries say.
Its memory is compared with the console's by page hashes (see replica_stream.py) and corrected with the console's own
bytes where it differs, so the picture is the console's and not that of a game left to itself.

Points in time. B(k): VBlank k is about to be served (where mGBA's frame ends). With the game in WaitForVBlank, the
memory at B(k) is what the console's memory is in its idle time before the same VBlank.
"""
import ctypes as C,hashlib,json,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
EWRAM,IWRAM,VRAM,PAL,OAM,IO=0x21000,0x19000,0x1000,0x800,0xc00,0x400     # offsets in an mGBA state
SAMPLED=((0x18c,0x1d4),(0x260,0x26c),(0x270,0x27c))    # the two sound FIFOs and DMA 1 and 2 in an mGBA state
BOX=0x0203cf80;GMAIN=0x030022c0;RNG=0x03005d80;GPU=0x03000818
MUL,ADD=0x41c64e6d,0x6073;INV=pow(MUL,-1,1<<32)
# GBA key order (A B SELECT START RIGHT LEFT UP DOWN R L) -> libretro joypad ids
PAD=(8,0,2,3,7,6,4,5,11,10)
def pad(keys):return sum(1<<PAD[i] for i in range(10) if keys>>i&1)
def _pages():
    """(address, bytes) of every compared page. Left out: the resident's own memory (EWRAM from 0x0203cf80, IWRAM
    0x03002950-0x03002f50), the stacks and interrupt vector (from 0x03007800) and the sound mixer's samples
    (0x030066d0-0x03007330: they depend on cycles; the places of those pages repeat the one after them)."""
    out=[(0x02000000+i*1024,1024) for i in range(243)]+[(0x0203cc00,0x380)]
    for i in range(30):
        a=0x03000000+i*1024
        out.append((0x03002800,0x140) if i==10 else (0x03002f60,0xa0) if i==11 else (a,0x2c0) if i==25 else (0x03007340,0xc0) if 25<i<29 else (a,1024))
    out+=[(0x06000000+i*1024,1024) for i in range(96)]
    return out+[(0x05000000,1024),(0x07000000,1024)]
PAGES=_pages()
def offset(a):
    top=a>>24
    return (EWRAM if top==2 else IWRAM if top==3 else IO if top==4 else PAL if top==5 else VRAM if top==6 else OAM)+(a&(0x3ffff if top==2 else 0x1ffff))
OFFSETS=[(offset(a),n) for a,n in PAGES]
def lcg(v):return (v*MUL+ADD)&0xffffffff
def unlcg(v):return ((v-ADD)*INV)&0xffffffff
def patched(rom):
    """The cartridge image with the replica's hooks; refuses an image whose hooked functions are not the known ones."""
    if len(rom)!=1<<24:raise ValueError('Cartridge image size')
    hooks=json.loads((ROOT/'runtime/native/replica-hooks.json').read_text());out=bytearray(rom)
    for s in hooks['sites']:
        o=s['address']-0x08000000
        if hashlib.sha256(rom[o:o+8]).hexdigest()!=s['original']:raise ValueError('Different cartridge revision at %08x'%s['address'])
        out[o:o+8]=bytes.fromhex(s['jump'])
    return bytes(out)+bytes.fromhex(hooks['code'])
def u32(s,a):return struct.unpack_from('<I',s,offset(a))[0]
def u16(s,a):return struct.unpack_from('<H',s,offset(a))[0]
def draws_at_vblank(s):
    """The game's VBlank handler draws a random number unless in a link, frontier or recorded battle."""
    return not (s[offset(GMAIN+0x439)]&2 and u32(s,0x02022fec)&0x013f0102)
class Entry:
    """One VBlank of the console: its count after the handler, the keys the game last read, whether the game was
    waiting for it, the generator just before the handler, and the clock as the game last read it."""
    __slots__=('count','keys','waiting','rng','rtc')
    def __init__(self,count,keys,waiting,rng,rtc=None):self.count=count;self.keys=keys;self.waiting=waiting;self.rng=rng;self.rtc=rtc
class ReplicaError(RuntimeError):pass
class Replica:
    def __init__(self,rom,dll=None):
        from mgba_headless import Core
        self.core=Core(dll or ROOT/'runtime/mgba/mgba_libretro.dll',patched(rom),sound=True);self.extended=self.held=0;self.sound=b''
        for _ in range(3000):
            self.core.run();s=self.core.state()
            if u32(s,BOX):break
        else:raise ReplicaError('The replica did not reach the game loop')
        self.seed=bytes(s);self.s=s;self.ready=False
        # The mailbox in the emulated memory itself. Restoring a state at every frame would start the sound chip's
        # square and noise channels again sixty times a second; `changed` says when self.s was edited and must be restored.
        self.box=self.core.memories[0x02000000][0]+(BOX&0x3ffff);self.changed=False
    @property
    def count(self):return u32(self.s,GMAIN+0x20)
    @property
    def waiting(self):return bool(u32(self.s,BOX))
    def _box(self,**kw):
        at=dict(hold=4,skip=8,anchor=12,value=16,busy=20)
        for k,v in kw.items():self._poke(at[k],struct.pack('<I',v))
    def _poke(self,at,data):
        o=offset(BOX)+at;self.s[o:o+len(data)]=data;C.memmove(self.box+at,bytes(data),len(data))
    def step(self,e,frames=True):
        """From B(k) to B(k+1), where e describes VBlank k+1. Returns the frame shown in between (core.frame);
        self.sound: what was heard in that time."""
        s=self.s
        if e.count!=(self.count+2)&0xffffffff:raise ReplicaError('Out of step: %d after %d'%(e.count,self.count))
        before=e.rng
        if e.rtc is not None:self._poke(24,e.rtc)
        if e.waiting:self._box(anchor=0,busy=0)
        else:self._box(anchor=1,value=before,busy=1)
        target=(self.count+1)&0xffffffff
        keys=pad(e.keys)
        if self.changed:self.core.restore(s);self.changed=False
        self.core.sound.clear();self.core.run(1,keys);frame=self.core.frame;self.sound=bytes(self.core.sound);s=self.s=self.core.state()
        for extra in range(24):
            if self.count!=target:self.core.run(1,keys);s=self.s=self.core.state();continue   # its interrupts were off
            if self.waiting:break
            if not e.waiting and not self._behind(before):break
            # The replica needs more time than the console took: let it finish with its interrupt handlers idle.
            # That frame does not exist on the console: it is not heard, and the sampled sound's queues and DMA go back to
            # where they were (a frame is exactly 224 samples of the game's mixer), or it would play out of place.
            self.extended+=1;kept=[bytes(s[a:b]) for a,b in SAMPLED];self._box(skip=1);self.core.run(1,keys);s=self.s=self.core.state();self._box(skip=0)
            for (a,b),data in zip(SAMPLED,kept):s[a:b]=data
            self.core.restore(s)
        else:raise ReplicaError('The game did not finish its frame')
        if not e.waiting and self.waiting:self.held+=1;self._box(hold=1)
        return frame
    def _behind(self,value):
        v=u32(self.s,RNG)
        if v==value:return False
        for _ in range(4096):
            v=lcg(v)
            if v==value:return True
        return False
    def load(self,pages,io=None):
        """Replaces whole pages {index: bytes} with the console's. io: 0x04000000-0x0400020a as the console reads it
        (first synchronization, or the replica is lost): then everything else restarts from a sane wait."""
        s=self.s
        if io is not None and not (self.ready and self.waiting):
            fresh=bytearray(self.seed)
            for o,n in OFFSETS:fresh[o:o+n]=s[o:o+n]
            s=self.s=fresh
        for i,data in pages.items():
            o,n=OFFSETS[i]
            if len(data)!=n:raise ValueError('Page size')
            s[o:o+n]=data
        if io is not None:
            g=offset(GPU);w=bytearray(s[g:g+0x60]);w[4:8]=s[IO+4:IO+8];s[IO:IO+0x60]=w
            stat=struct.unpack_from('<H',io,4)[0]&0xff38|struct.unpack_from('<H',s,IO+4)[0]&7;struct.pack_into('<H',s,IO+4,stat)
            s[IO+0x80:IO+0x84]=io[0x80:0x84]
            struct.pack_into('<H',s,IO+0x200,struct.unpack_from('<H',io,0x200)[0]&~0x10);struct.pack_into('<H',s,IO+0x208,1)
        self._box(hold=0,skip=0,anchor=0,busy=0);self.core.restore(s);self.s=self.core.state();self.ready=True;self.changed=False
    def page(self,i):
        o,n=OFFSETS[i];return bytes(self.s[o:o+n])
    def pixels(self,frame):
        """240x160 little-endian BGR555, as the web page expects."""
        w,h,pitch,raw=frame
        return b''.join(raw[y*pitch:y*pitch+w*2] for y in range(h))
    def close(self):self.core.close()
