"""The replica: ARM and PC sides of hashes, wire, hooks and requests; then the resident running inside the emulated game
against the real receiver, every published picture compared with the console's own.

Emulator only: cable, Pico and the physical console are absent. The second part needs the local cartridge image, the
fixtures and the bench build (GBM_BUILD_SUFFIX=-banco GBM_DEFINES=BENCH tools/build_emerald_replica.py).
"""
import hashlib,json,random,struct,subprocess,sys,unittest,zlib,binascii
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'));sys.path.insert(0,str(ROOT/'build/pylib'));sys.dont_write_bytecode=True
import replica_stream as rs
from replica_core import Entry,OFFSETS,PAGES,ReplicaError,lcg,pad,patched,unlcg
CACHE=ROOT/'runtime/cache/emerald-bpei.rom';BENCH=ROOT/'build/emerald-replica-banco';RELEASE=ROOT/'build/emerald-replica'
def packet(kind,seq,body,version=0x800):
    n=len(body)//2;crc=zlib.crc32(body);h=[0xb47e,0x5647,version,kind,seq&0xffff,seq>>16,n,0,crc&0xffff,crc>>16]
    return struct.pack('<12H',*h,binascii.crc_hqx(struct.pack('<8H',*h[2:]),65535),0x5aa5)+body
def shifted(data,bits):
    """The same wire with `bits` stray clock edges in front."""
    b='1'*bits+''.join(format(w,'016b') for w in struct.unpack('<%dH'%(len(data)//2),data));b+='0'*(-len(b)%16)
    return struct.pack('<%dH'%(len(b)//16),*(int(b[i:i+16],2) for i in range(0,len(b),16)))
class FakeReplica:
    """A copy of the game that always does what the console did."""
    extended=held=0;sound=b'\1\0\2\0'
    def __init__(self,count=100):self.count=count;self.waiting=True;self.ready=True;self.s=bytearray(400000);self.loads=[];self.lived=[]
    def step(self,e):
        if e.count!=self.count+2:raise ReplicaError('Out of step')
        self.count+=1;self.waiting=e.waiting;self.lived.append((e.count,e.keys,e.waiting,e.rng));return (240,160,480,bytes(76800))
    def load(self,pages,io=None):
        self.loads.append(sorted(pages))
        for i,d in pages.items():o,n=OFFSETS[i];self.s[o:o+n]=d
def receiver(count=100):
    p=rs.ReplicaParser.__new__(rs.ReplicaParser);real=rs.Replica;rs.Replica=lambda *a:FakeReplica(count);p.time=[0.0]
    try:p.__init__(None,clock=lambda:p.time[0])
    finally:rs.Replica=real
    p.synced=True;return p
def records(last,flags,rng=5):
    return struct.pack('<IHH4H',last,len(flags),0,1,2,3,4)+b''.join(struct.pack('<HI',f,rng) for f in flags)
def request(lines):
    w=struct.unpack('<28H',bytes.fromhex([l for l in lines if l[:1]==b'V'][-1][1:-1].decode()));x=0
    for v in w:x^=v
    assert x==0x5aa5;return w
class Units(unittest.TestCase):
    def test_wire_survives_shifts_and_single_bit_errors(self):
        body=bytes(range(40));wire=packet(20,7,body)+packet(21,8,body)
        for bits in (0,1,5,15):
            w=rs.Wire();got=w.feed(shifted(wire,bits)+bytes(64));self.assertEqual([(g[1],g[2],g[3]) for g in got],[(20,7,body),(21,8,body)],bits)
        broken=bytearray(wire);broken[24+9]^=4;w=rs.Wire();self.assertEqual([g[3] for g in w.feed(bytes(broken)+bytes(64))],[body,body]);self.assertEqual(w.repaired_payloads,1)
        w=rs.Wire();out=[]
        for i in range(0,len(wire),3):out+=w.feed(wire[i:i+3])
        self.assertEqual(len(out),2)
        # two wrong bits: dropped, the next packet is still found
        broken=bytearray(wire);broken[30]^=5;broken[50]^=9;w=rs.Wire();self.assertEqual([g[2] for g in w.feed(bytes(broken)+bytes(64))],[8])
    def test_generator_and_keys(self):
        for v in (0,1,0xdeadbeef):self.assertEqual(unlcg(lcg(v)),v)
        self.assertEqual(pad(1),1<<8);self.assertEqual(pad(1<<6),1<<4);self.assertEqual(pad(0x3ff),0b110111111101)
    def test_records_are_lived_once_and_in_order(self):
        p=receiver();self.assertEqual(len(p.feed(packet(20,0,records(102,[0x8001,0x8001])))),1)
        self.assertEqual(len(p.feed(packet(20,1,records(104,[0x8001,0x0002,0x8003])))),2)
        self.assertEqual([(c,k,w) for c,k,w,_ in p.replica.lived],[(102,1,True),(103,2,False),(104,3,True)])
        # the generator is told after the handler's own draw: the replica is anchored to its value before it
        p.feed(packet(20,2,records(105,[0xc000],lcg(77))));self.assertEqual(p.replica.lived[-1][3],77)
    def test_every_picture_brings_its_own_sound(self):
        p=receiver();out=p.feed(packet(20,0,records(103,[0x8000,0x8000])));self.assertEqual([m['sound'] for _,_,_,_,m in out],[b'\1\0\2\0']*2)
        from frame_hub import FrameHub
        hub=FrameHub();hub.publish(7,9,bytes(76800),b'abcd');data=hub.next(0,0)[1];self.assertEqual((data[:8],data[8:76808],data[76808:]),(struct.pack('<II',7,9),bytes(76800),b'abcd'))
    def test_missing_records_are_asked_again_not_skipped(self):
        p=receiver();p.feed(packet(20,0,records(102,[0x8000])));p.feed(packet(20,5,records(120,[0x8000]*3)))
        self.assertEqual(p.replica.count,101);w=request(p.outgoing);self.assertEqual((w[1],w[2]),(rs.HISTORY,103));self.assertIn(b'RESYNC\n',p.outgoing)
        self.assertEqual(len(p.feed(packet(20,6,records(119,[0x8000]*17)))),18);self.assertEqual(p.replica.count,119)
        # further back than the console remembers: everything again
        p.feed(packet(20,7,records(500,[0x8000]*3)));self.assertFalse(p.synced);p.time[0]+=1;p.outgoing=[];p.poll();self.assertEqual(request(p.outgoing)[1],rs.AUDIT)
    def test_a_different_page_is_asked_and_replaced(self):
        p=receiver();page=300;data=bytes(range(256))*4;h=p.hash_of(data)
        p.feed(packet(20,0,records(102,[0x8000])));p.outgoing=[]
        p.feed(packet(21,1,struct.pack('<IHHI',102,page,1,h)));self.assertFalse(p.outgoing,'judged before the replica lived that frame')
        p.feed(packet(20,2,records(103,[0x8000])));w=request(p.outgoing);self.assertEqual(w[1],rs.LIGHT)
        self.assertEqual([i for i in range(384) if w[2+(i>>4)]>>(i&15)&1],[page])
        for at in range(0,1024,256):p.feed(packet(24,3+at//256,struct.pack('<HHI',page,at,103)+data[at:at+256]))
        p.feed(packet(20,8,records(104,[0x8000])));o,n=OFFSETS[page];self.assertEqual(bytes(p.replica.s[o:o+n]),data);self.assertIsNone(p.request)
        p.feed(packet(21,9,struct.pack('<IHHI',104,page,1,h)));p.feed(packet(20,10,records(105,[0x8000])));self.assertFalse(p.wrong)
    def test_sound_driver_is_never_replaced_piece_by_piece(self):
        p=receiver();p.feed(packet(20,0,records(102,[0x8000])))
        for page in rs.SOUND:p.feed(packet(21,1,struct.pack('<IHHI',102,page,1,12345)))
        p.outgoing=[];p.feed(packet(20,2,records(103,[0x8000])));self.assertFalse(p.outgoing);self.assertEqual(p.sound_different,len(rs.SOUND))
    def test_audit_loads_only_a_complete_set(self):
        p=receiver();p.synced=False;p.replica.ready=False;content=[bytes([i&255])*n for i,(_,n) in enumerate(PAGES)];hashes=[p.hash_of(c) for c in content]
        def audit(count,lose=None):
            p.outgoing=[];p.feed(packet(22,0,struct.pack('<IHI4H',count,0,9,0,0,0,0)+struct.pack('<2H',4,8)))
            for first in range(0,len(PAGES),116):
                part=hashes[first:first+116];p.feed(packet(23,0,struct.pack('<IHH%dI'%len(part),count,first,len(part),*part)))
            w=request(p.outgoing);self.assertEqual((w[0],w[1]),(count,rs.PAGES_WANTED));wanted=[i for i in range(len(PAGES)) if w[2+(i>>4)]>>(i&15)&1]
            for i in wanted:
                for at in range(0,PAGES[i][1],256):
                    if (i,at)!=lose:p.feed(packet(24,0,struct.pack('<HHI',i,at|0x8000,count)+content[i][:2]))
            p.feed(packet(25,0,struct.pack('<IH',count,1)));return wanted
        first=audit(200,lose=(50,256));self.assertFalse(p.synced);self.assertGreater(len(first),360)
        # what came is kept: the second time only the page with the hole is sent
        self.assertEqual(audit(230),[50]);self.assertTrue(p.synced)
        self.assertEqual(bytes(p.replica.s[OFFSETS[50][0]:][:PAGES[50][1]]),content[50])
    def test_hooks_match_their_source_and_refuse_other_cartridges(self):
        hooks=json.loads((ROOT/'runtime/native/replica-hooks.json').read_text())
        self.assertEqual(hashlib.sha256((ROOT/hooks['source']).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),hooks['source_sha256'])
        with self.assertRaises(ValueError):patched(bytes(1<<24))
        manifest=json.loads((ROOT/'runtime/native/manifest-replica.json').read_text())
        self.assertEqual(hashlib.sha256((ROOT/manifest['source']).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),manifest['source_sha256'])
        self.assertEqual(hashlib.sha256((ROOT/'runtime/native/gbm_replica.dll').read_bytes()).hexdigest(),manifest['sha256'])
    @unittest.skipUnless((ROOT/'build/pylib/unicorn').is_dir() and (RELEASE/'resident.elf').is_file(),'unicorn and built resident required')
    def test_arm_page_hash_is_the_pc_one(self):
        from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM
        from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_SP,UC_ARM_REG_LR
        from verify_firmware import elf_symbols
        sy=elf_symbols((RELEASE/'resident.elf').read_bytes());blob=(RELEASE/'resident.bin').read_bytes();off=sy['__hot_load__'][0]-0x0203cf80
        self.assertLessEqual(sy['__end__'][0],0x02040000)
        u=Uc(UC_ARCH_ARM,UC_MODE_ARM);u.mem_map(0x02000000,0x40000);u.mem_map(0x03000000,0x8000)
        u.mem_write(sy['__hot_start__'][0],blob[off:off+sy['__hot_end__'][0]-sy['__hot_start__'][0]]);p=receiver();r=random.Random(3)
        for size in (1024,0x380,0x2c0,0x140,0xa0,0xc0):
            data=bytes(r.randrange(256) for _ in range(size));u.mem_write(0x02000000,data)
            for reg,v in ((UC_ARM_REG_R0,0x02000000),(UC_ARM_REG_R1,size//32),(UC_ARM_REG_SP,0x02030000),(UC_ARM_REG_LR,0x02020000)):u.reg_write(reg,v)
            u.emu_start(sy['page_hash'][0],0x02020000);self.assertEqual(u.reg_read(UC_ARM_REG_R0),p.hash_of(data),size)
@unittest.skipUnless((ROOT/'build/pylib/unicorn').is_dir() and (RELEASE/'resident.elf').is_file(),'unicorn and built resident required')
class Slot(unittest.TestCase):
    """The release resident's answer slot against the instruction-level model of the Pico 0.8.1 PIO program."""
    def ask(self,wide,fifo):
        import os,cosim_stream,test_control
        from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_SP,UC_ARM_REG_LR
        os.environ.setdefault('GBM_ARM_TOOLCHAIN','D:/devkitPro')
        m=cosim_stream.Machine(RELEASE);u=m.u;m.pio=test_control.Machine(fifo)
        u.reg_write(UC_ARM_REG_R0,wide);u.reg_write(UC_ARM_REG_SP,0x03007f00);u.reg_write(UC_ARM_REG_LR,0x03007800)
        u.emu_start(m.symbol('slot')|1,0x03007800,count=4000000);m._pio_advance()
        self.assertEqual(m.contention,0);self.assertEqual(m.pio.direction,0)
        if fifo:self.assertEqual(m.pio.stalled,0)
        sent=struct.pack('<%dH'%len(m.bus['words']),*m.bus['words']);end=rs.Wire().feed(sent+bytes(4))
        self.assertEqual([(v,k,struct.unpack('<12H',b)[10]) for v,k,_,b in end],[(0x600,2,2|16384|(32768 if wide else 0))])
        return u.reg_read(UC_ARM_REG_R0),struct.unpack('<28H',u.mem_read(m.symbol('reply'),56)),m.cycles/1232
    @staticmethod
    def fifo(count,asked,line):
        w=struct.unpack('<28H',bytes.fromhex(line[1:-1].decode())) if line else [0xffff]*28
        return [(count-1)|(0x20000 if asked else 0)]+[w[2*i]|w[2*i+1]<<16 for i in range(14)]
    def test_long_answer_arrives_whole(self):
        line=rs.ReplicaParser._line(0xb321,rs.LIGHT,rs.ReplicaParser._bitmap([0,17,371]))
        ok,reply,lines=self.ask(1,self.fifo(448,False,line));self.assertEqual(ok,1);self.assertLess(lines,40)
        self.assertEqual(reply,struct.unpack('<28H',bytes.fromhex(line[1:-1].decode())))
        self.assertEqual(self.ask(1,self.fifo(448,False,None))[0],0,'a stale answer (all ones) taken for good')
        self.assertEqual(self.ask(1,[])[0],0,'no Pico taken for an answer')
    def test_short_answer_tells_whether_the_pc_asks(self):
        self.assertEqual(self.ask(0,self.fifo(1,True,None))[0],1);self.assertEqual(self.ask(0,self.fifo(1,False,None))[0],0);self.assertEqual(self.ask(0,[])[0],0)
# scenario, fixture, frames, options; most different pictures allowed, most times the game may be held
LIVE=[(('center','field',1200),(),30,1),(('center','field',1200),('--delay','2','--loss','0.01'),30,4),(('battle','battle',1200),('--waitcnt','4000','--delay','1'),15,1),
    (('surf','surf',1200),(),20,1),(('prebattle','pre_battle',1200),('--flip','0.02'),60,1),(('save','field',1400),('--waitcnt','4000','--delay','2'),15,1),
    (('mash','field',3000),('--seed','11','--delay','1'),60,1),(('run','field',900),('--hole','400','--hole-frames','60'),10,1)]
@unittest.skipUnless(CACHE.is_file() and (BENCH/'resident.elf').is_file() and (ROOT/'build/motion/surf.state').is_file(),'local cartridge image, fixtures and bench build required')
class Live(unittest.TestCase):
    def test_every_picture_is_the_consoles(self):
        def one(case):
            (scenario,state,frames),extra,_,_=case
            r=subprocess.run([sys.executable,str(ROOT/'tools/replica_bench.py'),'--scenario',scenario,'--state',str(ROOT/('build/motion/%s.state'%state)),'--frames',str(frames),*extra],capture_output=True,text=True,timeout=300)
            return json.loads(r.stdout.splitlines()[-1]) if r.returncode==0 else r.stderr[-800:]
        with ThreadPoolExecutor(4) as pool:results=list(pool.map(one,LIVE))
        for case,r in zip(LIVE,results):
            with self.subTest(case=case[0]+case[1]):
                self.assertIsInstance(r,dict,r);self.assertEqual(r['missing_pictures'],0,r);self.assertEqual(r['replica_lost'],0,r)
                self.assertGreater(r['pictures'],case[0][2]-350,r);self.assertLessEqual(r['wrong_pictures'],case[2],r);self.assertLessEqual(len(r['game_held']),case[3],r);self.assertEqual(r['ring_overflows'],0)
    def test_the_sound_is_the_consoles(self):
        """Same length and, 31 ms by 31 ms, the same loudness: also with a replica slower than the console, whose extra
        frames must not be heard. (tools/compare_sound.js compares the spectra; the waveforms differ in phase.)"""
        import array,tempfile
        cases=[('center','field',1200,()),('battle','battle',1200,('--waitcnt','4000')),('mash','field',2000,('--seed','29','--replica-waitcnt','4000')),('surf','surf',1200,('--delay','1'))]
        def loudness(path):
            a=array.array('h',path.read_bytes());left=a[::16];n=256;return len(a)//2,[(sum(v*v for v in left[i:i+n])/n)**.5 for i in range(0,len(left)-n,n)]
        with tempfile.TemporaryDirectory() as folder:
            def one(i):
                scenario,state,frames,extra=cases[i];prefix=Path(folder)/str(i)
                r=subprocess.run([sys.executable,str(ROOT/'tools/replica_bench.py'),'--scenario',scenario,'--state',str(ROOT/('build/motion/%s.state'%state)),'--frames',str(frames),'--sound',str(prefix),*extra],capture_output=True,text=True,timeout=300)
                return [loudness(Path('%s-%s.raw'%(prefix,side))) for side in ('console','pc')] if r.returncode==0 else r.stderr[-800:]
            with ThreadPoolExecutor(4) as pool:results=list(pool.map(one,range(len(cases))))
        for case,r in zip(cases,results):
            with self.subTest(case=case):
                self.assertIsInstance(r,list,r);(n,a),(m,b)=r;self.assertLess(abs(n-m),64);self.assertGreater(max(a),1000,'silence')
                a,b=a[4:],b[4:];apart=sum(abs(x-y) for x,y in zip(a,b))/sum(a);far=sum(abs(x-y)>.5*max(x,y,600) for x,y in zip(a,b))/len(a)
                self.assertLess(apart,.2);self.assertLess(far,.05)
    def test_viewer_streams_the_emulated_console(self):
        """The released viewer and page, fed in real time in place of the USB port."""
        import re,shutil,time,urllib.request,socket
        with socket.socket() as probe:
            if probe.connect_ex(('127.0.0.1',8765))==0:self.skipTest('port 8765 in use')
        process=subprocess.Popen([sys.executable,'-u',str(ROOT/'tools/replica_demo.py'),'surf','surf','60'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        url='http://127.0.0.1:8765';stats={}
        try:
            until=time.monotonic()+40
            while time.monotonic()<until and stats.get('valid_frames',0)<400:
                time.sleep(.5)
                try:stats=json.load(urllib.request.urlopen(url+'/stats',timeout=2))
                except OSError:self.assertIsNone(process.poll(),'the viewer ended')
            page=urllib.request.urlopen(url+'/',timeout=2).read();picture=urllib.request.urlopen(url+'/frame',timeout=2).read();script=urllib.request.urlopen(url+'/sound.js',timeout=2).read()
            urllib.request.urlopen(urllib.request.Request(url+'/stop',data=b'',method='POST'),timeout=2).read()
            output=process.communicate(timeout=30)[0]
        finally:process.kill()
        folder=Path(re.search('Risultati salvati: (.*)',output).group(1));self.assertTrue(list(folder.glob('log-*.zip')));shutil.rmtree(folder)
        self.assertGreaterEqual(stats['valid_frames'],400);self.assertIsNone(stats['error']);self.assertTrue(stats['replica']['synced']);self.assertEqual(stats['sequence_gaps'],0)
        self.assertGreater(stats['stream_fps_last_5s'],50);self.assertEqual(len(picture),76800);self.assertGreater(len(set(picture)),20);self.assertIn(b'new Playout(120)',page);self.assertIn(b'new SoundPlayer()',page);self.assertIn(b'registerProcessor',script);self.assertGreater(stats['sound_peak'],0)
if __name__=='__main__':unittest.main()
