"""The emulated console with the replica resident really running inside the game, against the replica on the PC.

Two separate mGBA instances: the "console" runs the unmodified cartridge image with the resident installed as on the
real one (its interrupts, its busy frames and the time the resident takes are the emulator's); the PC side is the real
receiver (replica_stream.py), which only gets the words the resident clocks out and only answers through the control
slot. The bench build of the resident (GBM_BUILD_SUFFIX=-banco GBM_DEFINES=BENCH) also leaves those words in a ring in
memory, and takes the answer from memory, because nothing can be connected to the emulated Link port.
Every picture the PC publishes is compared with the console's own picture of the same VBlank.
Software only: cable, Pico and USB are absent (their delay and their losses can be simulated).
"""
import argparse,collections,ctypes as C,json,os,random,shutil,struct,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
def scenario(name,seed,known):
    if name in known:return known[name]
    keys=[]
    if name=='save':
        # START, five down to SALVA, A, yes, overwrite, wait for the write, close (as test_save_integrity.py)
        for key,frames in [(0,120),(8,40)]+[(1<<5,12)]*5+[(256,60),(256,120),(256,500),(1,60),(1,60)]:keys+=[key]*4+[0]*frames
    elif name=='mash':
        # libretro key numbers. Somebody playing at random: walks, runs, opens menus, talks, fights. Never the resident's own SELECT+L+R.
        r=random.Random(seed)
        while len(keys)<200000:
            k=r.choice((1<<4,1<<5,1<<6,1<<7,1<<4,1<<5,1<<6,1<<7,256,256,256,1,8));walk=k in (16,32,64,128);keys+=[k|(1 if walk and r.random()<.5 else 0)]*(r.randrange(8,70) if walk else 3)+[0]*r.randrange(1,25)
    else:raise SystemExit('unknown scenario '+name)
    return lambda f:keys[f] if f<len(keys) else 0
class Console:
    """The emulated console with the bench build of the resident installed, already past SELECT+L+R."""
    def __init__(self,rom,state,resident='build/emerald-replica-banco',waitcnt=None,enabled=True):
        from mgba_headless import Core
        from verify_firmware import elf_symbols
        from replica_core import IO,offset
        folder=ROOT/resident;sy=elf_symbols((folder/'resident.elf').read_bytes());blob=bytearray((folder/'resident.bin').read_bytes());at=lambda n:offset(sy[n][0])
        # A second library: two games cannot live in the same one. The copy is temporary.
        self.dll=ROOT/('build/replica/console-%d.dll'%os.getpid());self.dll.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/'runtime/mgba/mgba_libretro.dll',self.dll)
        self.core=core=Core(self.dll,rom,sound=True);core.run();core.restore(bytearray(Path(state).read_bytes()));core.run(1)
        while not 0x080008c0<=struct.unpack_from('<I',core.state(),0x5c)[0]<=0x080008d2:core.run(1)
        s=core.state();struct.pack_into('<I',blob,4,struct.unpack_from('<I',s,0x20ffc)[0]);s[0x5df80:0x5df80+len(blob)]=blob
        struct.pack_into('<I',s,0x20ffc,0x0203cf80)
        if enabled:
            for name in ('enabled','want_audit'):struct.pack_into('<I',s,at(name),1)
        if waitcnt:struct.pack_into('<H',s,IO+0x204,waitcnt)
        core.restore(s)
        # From here on the console is never restored (that could break a flash command half way): the PC's answers are
        # written straight into its EWRAM.
        self.ewram,size=core.memories[0x02000000];assert size==0x40000 and sy['bench'][1]==64+4096
        self.box=sy['bench'][0]-0x02000000;self.read=0;self.words=0;self.overflows=0;self.held=0;self.previous=None;self.count=None
        assert C.string_at(self.ewram+0x3cf80,len(blob))==bytes(blob)
    def frame(self,keys=0):
        """One emulated video frame: the words the resident clocked out in it. self.held: the game did not advance."""
        self.core.sound.clear();self.core.run(1,keys);written=C.cast(self.ewram+self.box,C.POINTER(C.c_uint32))[0];n=(written-self.read)&0xffffffff;self.read=written;self.words+=n
        if n>2048:self.overflows+=1;n=2048
        ring=C.string_at(self.ewram+self.box+64,4096);start=(written-n)&2047
        self.count=C.cast(self.core.memories[0x03000000][0]+0x22e0,C.POINTER(C.c_uint32))[0]
        self.held=self.count==self.previous;self.previous=self.count
        C.memmove(self.ewram+self.box+4,b'\1\0',2)
        return (ring+ring)[start*2:(start+n)*2]
    def write(self,line):
        """What the Pico does with the PC's lines."""
        if line[:1]==b'V' and len(line)==114:C.memmove(self.ewram+self.box+8,bytes.fromhex(line[1:-1].decode()),56)
        elif line==b'RESYNC\n':C.memmove(self.ewram+self.box+6,b'\1\0',2)
    def close(self):
        self.core.close()
        import _ctypes;handle=self.core.lib._handle;self.core.lib=None;_ctypes.FreeLibrary(handle);self.dll.unlink()
def run(args):
    from replica_core import IO,OFFSETS,PAGES,pad
    from replica_stream import ReplicaParser
    import cosim_stream,rom_cache
    keys=scenario(args.scenario,args.seed,cosim_stream.KEYS);rom=Path(args.rom).read_bytes() if args.rom else rom_cache.load()
    console=Console(rom,args.state,args.resident,int(args.waitcnt,16) if args.waitcnt else None);clock=[0.0];pc=ReplicaParser(rom,clock=lambda:clock[0]);noise=random.Random(args.seed)
    heard={};played={};truth={};wrong=[];published=set();up=collections.deque();down=collections.deque();held=0;run_held=[];first=None;cost=0;late=[]
    differing=collections.Counter()
    try:
        for f in range(args.frames):
            data=console.frame(pad(0x304) if args.toggle and f in args.toggle else keys(f));clock[0]+=280896/16777216;count=console.count
            if console.held:held+=1
            else:
                if held:run_held.append(held);held=0
                truth[count]=pc.picture(console.core.frame);heard[count]=bytes(console.core.sound)
            if args.loss and noise.random()<args.loss:data=data[:noise.randrange(len(data)//2+1)*2]
            if args.flip and data and noise.random()<args.flip:
                b=bytearray(data);b[noise.randrange(len(b))]^=1<<noise.randrange(8);data=bytes(b)
            if args.hole and args.hole<=f<args.hole+args.hole_frames:data=b''
            up.append((f+args.delay,data));incoming=b''
            while up and up[0][0]<=f:incoming+=up.popleft()[1]
            t=time.perf_counter()
            for seq,pixels,_,_,meta in pc.feed(incoming):
                if seq in published:continue
                published.add(seq);played[seq]=meta['sound']
                if first is None:first=f
                if truth.get(seq)!=pixels:wrong.append(seq)
            if args.replica_waitcnt and pc.synced and struct.unpack_from('<H',pc.replica.s,IO+0x204)[0]!=int(args.replica_waitcnt,16):
                # a console faster than the emulator: the replica is the one that has less time in a frame
                struct.pack_into('<H',pc.replica.s,IO+0x204,int(args.replica_waitcnt,16));pc.replica.changed=True
            cost+=time.perf_counter()-t
            for line in pc.outgoing:down.append((f+args.delay,line))
            pc.outgoing=[]
            while down and down[0][0]<=f:console.write(down.popleft()[1])
            if args.pages and pc.synced and pc.replica.count==count and pc.replica.waiting:
                s=console.core.state()
                for i,(o,size) in enumerate(OFFSETS):
                    if s[o:o+size]!=pc.replica.s[o:o+size]:differing[i]+=1
        if held:run_held.append(held)
        lived=[c for c in truth if published and min(published)<=c<=max(published)];missing=[c for c in lived if c not in published]
        result=dict(scenario=args.scenario,frames=args.frames,first_picture_frame=first,pictures=len(published),wrong_pictures=len(wrong),missing_pictures=len(missing),
            game_held=run_held,words_per_frame=round(console.words/args.frames,1),pc_ms_per_frame=round(1000*cost/args.frames,2),ring_overflows=console.overflows,**pc.report(),lost_packets=pc.delta_misses,error=pc.last_error)
        print(json.dumps(result))
        if args.sound:
            # what both sides played for the same VBlanks, s16 stereo at 65536 Hz: compare with tools/compare_sound.js
            both=[c for c in sorted(played) if c in heard]
            for name,parts in (('console',heard),('pc',played)):Path(str(args.sound)+'-%s.raw'%name).write_bytes(b''.join(parts[c] for c in both))
            sizes=collections.Counter(len(played[c])//4 for c in both);print('sound frames',len(both),'of',len(played),'samples console',sum(len(heard[c]) for c in both)//4,'pc',sum(len(played[c]) for c in both)//4,'per frame',sorted(sizes.items())[:3],sorted(sizes.items())[-3:])
        if args.list:print('wrong',wrong[:60],'missing',missing[:20])
        if args.pages:print('pages',[('%08x'%PAGES[i][0],n) for i,n in differing.most_common(12)])
        return result
    finally:console.close();pc.close()
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--resident',default='build/emerald-replica-banco');ap.add_argument('--state',type=Path,default=ROOT/'build/motion/field.state');ap.add_argument('--rom')
    ap.add_argument('--scenario',default='center');ap.add_argument('--frames',type=int,default=900);ap.add_argument('--waitcnt');ap.add_argument('--seed',type=int,default=1)
    ap.add_argument('--delay',type=int,default=0,help='frames of delay in each direction');ap.add_argument('--loss',type=float,default=0);ap.add_argument('--flip',type=float,default=0)
    ap.add_argument('--hole',type=int,default=0);ap.add_argument('--hole-frames',type=int,default=60)
    ap.add_argument('--replica-waitcnt');ap.add_argument('--toggle',type=lambda v:[int(x) for x in v.split(',')],help='frames in which SELECT+L+R is pressed')
    ap.add_argument('--sound',type=Path,help='prefix of the two raw sound files to write')
    ap.add_argument('--list',action='store_true');ap.add_argument('--pages',action='store_true')
    run(ap.parse_args())
