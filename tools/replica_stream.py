"""Stream 0.17 receiver: packets of the replica resident (0x800) in, pictures and requests out.

The console tells for every VBlank which keys its game read, whether its frame was finished and where its random
generator was; the replica (replica_core.py) lives the same frame and its picture is published. In the time its game
leaves free the console also sends hashes of its memory, page by page: every page of the replica is compared about
twice a second with the console's, and where they differ the console's own bytes replace it. A replica that cannot
follow asks for an audit: the console's game is held for a moment and everything that differs is sent.

Same interface as StreamParser for sd_video_viewer.py: feed(bytes) returns the pictures; `outgoing` holds the lines
for the Pico.
"""
import ctypes as C,struct,time,zlib
from pathlib import Path
from replica_core import Entry,OFFSETS,PAGES,Replica,ReplicaError,unlcg
from wire_repair import repair_header,repair_payload,valid_header
ROOT=Path(__file__).resolve().parents[1]
LIGHT,AUDIT,PAGES_WANTED,HISTORY=0x5a01,0x5a02,0x5a03,0x5a04
# The sound driver's channels and tracks point at each other: replaced one page at a time they can tie the replica's
# mixer in a loop. A difference there is not visible; an audit, which replaces everything at once, corrects them too.
SOUND_MEMORY=((0x03001300,0x03001b00),(0x03006300,0x03007800))    # tracks; channels, samples and players
def sound(a,n):return any(lo<=a and a+n<=hi for lo,hi in SOUND_MEMORY)
def touches_sound(a,n):return any(a<hi and lo<a+n for lo,hi in SOUND_MEMORY)
SOUND={i for i,(a,n) in enumerate(PAGES) if sound(a,n)}
PAST=240          # VBlanks the resident can still repeat
class Wire:
    """Packets out of the byte stream, at any bit position."""
    MAGIC=format(0xb47e,'016b')+format(0x5647,'016b')
    def __init__(self):
        self.bits='';self.tail=b'';self.bit_resyncs=0;self.discarded_bits=0;self.bad_headers=0;self.bad_payloads=0
        self.repaired_headers=0;self.repaired_payloads=0
    def feed(self,data):
        data=self.tail+data;n=len(data)//2*2;self.tail=data[n:];swapped=bytearray(n);swapped[::2]=data[1:n:2];swapped[1::2]=data[:n:2]
        bits=self.bits+(format(int.from_bytes(swapped,'big'),'0%db'%(n*8)) if n else '');at=0;out=[]
        while True:
            i=bits.find(self.MAGIC,at)
            if i<0:
                keep=max(at,len(bits)-31);self.discarded_bits+=keep-at;at=keep;break
            if i>at:self.discarded_bits+=i-at;self.bit_resyncs+=1;at=i
            if len(bits)<at+192:break
            header=self.bytes(bits,at,192)
            if not valid_header(header):
                if len(bits)<at+193:break
                fixed,waiting=repair_header(bits[at:at+192+241*16])
                if fixed:
                    header,body,end=fixed;at+=end;self.repaired_headers+=1;out.append(self.packet(header,body));continue
                if waiting:break
                self.bad_headers+=1;self.discarded_bits+=1;at+=1;continue
            h=struct.unpack('<12H',header);size=h[6]*16;end=at+192+size
            if len(bits)<end:break
            body=self.bytes(bits,at+192,size);crc=h[8]|h[9]<<16
            if zlib.crc32(body)!=crc:
                if len(bits)<end+1:break
                fixed=repair_payload(bits[at+192:end+1],size,crc) if size else None
                if not fixed:self.bad_payloads+=1;at+=32;continue
                body,delta=fixed;end+=delta;self.repaired_payloads+=1
            at=end;out.append(self.packet(header,body))
        self.bits=bits[at:];return out
    @staticmethod
    def bytes(bits,at,size):
        if not size:return b''
        raw=int(bits[at:at+size],2).to_bytes(size//8,'big');out=bytearray(len(raw));out[::2]=raw[1::2];out[1::2]=raw[::2];return bytes(out)
    @staticmethod
    def packet(header,body):
        h=struct.unpack('<12H',header);return h[2],h[3],h[4]|h[5]<<16,body
class ReplicaParser:
    fields=8;rom_image=None;rom_complete=False;rom_missing=0
    def __init__(self,rom,dll=None,clock=time.monotonic):
        lib=C.CDLL(str(ROOT/'runtime/native/gbm_replica.dll'));n=len(PAGES)
        self._offsets=(C.c_uint32*n)(*[o for o,_ in OFFSETS]);self._sizes=(C.c_uint32*n)(*[s for _,s in OFFSETS])
        self._hashes=lib.gbm_page_hashes;self._hashes.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p,C.c_uint32,C.c_void_p];self._hashes.restype=None
        self._picture=lib.gbm_picture;self._picture.argtypes=[C.c_char_p,C.c_uint32,C.c_void_p];self._picture.restype=None
        self.replica=Replica(rom,dll);self.clock=clock;self.wire=Wire();self.outgoing=[];self.packet_log=None
        self.synced=False;self.entries={};self.newest=None;self.checks={};self.pieces={};self.audit=None;self.pool={}
        self.request=None;self.number=0;self.strikes={};self.ready_at={};self.wrong={};self.reset_asked=False;self.last_audit=-1e9
        self.previous=None;self.delta_misses=0;self.last_error=None;self.answered=False;self.free_lines=0
        self.packets=0;self.audits=0;self.repaired_pages=0;self.checked_pages=0;self.wrong_pages=0;self.lost_replicas=0;self.history_requests=0;self.recent_wrong=[];self.sound_different=0
    # names the viewer's report uses
    bad_frames=property(lambda self:self.wire.bad_payloads)
    payload_crc_errors=property(lambda self:self.wire.bad_payloads)
    bad_headers=property(lambda self:self.wire.bad_headers)
    bit_resyncs=property(lambda self:self.wire.bit_resyncs)
    repaired_headers=property(lambda self:self.wire.repaired_headers)
    repaired_payloads=property(lambda self:self.wire.repaired_payloads)
    discarded=property(lambda self:self.wire.discarded_bits//8)
    def report(self):
        return dict(synced=self.synced,pages_compared=self.checked_pages,pages_different=self.wrong_pages,pages_repaired=self.repaired_pages,sound_different=self.sound_different,
            audits=self.audits,replica_lost=self.lost_replicas,history_requests=self.history_requests,behind=len(self.entries),
            replica_slower=self.replica.extended,replica_faster=self.replica.held,last_different=['%08x'%PAGES[i][0] for i in self.recent_wrong[-8:]])
    def close(self):self.replica.close()
    def hashes(self,state):
        n=len(PAGES);out=(C.c_uint32*n)();self._hashes((C.c_char*len(state)).from_buffer(state),self._offsets,self._sizes,n,out);return out
    def hash_of(self,data):
        b=bytearray(data);out=(C.c_uint32*1)();self._hashes((C.c_char*len(b)).from_buffer(b),(C.c_uint32*1)(0),(C.c_uint32*1)(len(b)),1,out);return out[0]
    def picture(self,frame):
        w,h,pitch,raw=frame;out=C.create_string_buffer(76800);self._picture(raw,pitch,out);return out.raw
    # ---- requests to the console
    @staticmethod
    def _line(number,mode,words):
        w=[number&0xffff,mode]+list(words)+[0]*(25-len(words));check=0x5aa5
        for v in w:check^=v
        return b'V'+struct.pack('<28H',*w,check).hex().encode()+b'\n'
    @staticmethod
    def _bitmap(pages):
        w=[0]*24
        for p in pages:w[p>>4]|=1<<(p&15)
        return w
    def ask(self,mode,words=(),pages=()):
        """One request at a time; repeated until the console is seen to act on it."""
        self.number=self.number%0xffff+1;self.request=dict(mode=mode,line=self._line(self.number,mode,words),pages=set(pages),began=self.clock(),sent=-1e9,rung=-1e9)
    def reset(self):self.reset_asked=True
    def poll(self):
        """Called often: keeps the request fresh in the Pico (it forgets it after 200 ms)."""
        now=self.clock()
        if self.reset_asked:self.reset_asked=False;self.strikes={};self.ready_at={};self.ask(AUDIT)
        r=self.request
        if r and now-r['began']>(6 if r['mode']==AUDIT else 1.5):self.request=r=None
        hole=self._hole() if self.synced else None
        if r and r['mode']==HISTORY and hole!=r['hole']:self.request=r=None     # it came
        if self.audit is None and r is None and self.newest is not None:
            if not self.synced:
                if now-self.last_audit>.5:self.ask(AUDIT)
            elif hole:
                if self.newest-hole<PAST:self.history_requests+=1;self.ask(HISTORY,[hole&0xffff,hole>>16]);self.request['hole']=hole
                else:self.lose('records lost')
            elif self.wrong:
                due=[p for p in self.wrong if now>=self.ready_at.get(p,-1e9)]
                if due:
                    due=due[:24]
                    for p in due:
                        self.strikes[p]=min(self.strikes.get(p,0)+1,8);self.ready_at[p]=now+.25*2**self.strikes[p];self.wrong.pop(p)
                    self.ask(LIGHT,self._bitmap(due),due)
            r=self.request
        if r and now-r['sent']>.08:
            r['sent']=now;self.outgoing.append(r['line'])
            if now-r['rung']>.3:r['rung']=now;self.outgoing.append(b'RESYNC\n')
    def _hole(self):
        """First VBlank count the replica needs and does not have, when later ones have already come."""
        want=(self.replica.count+2)&0xffffffff
        if want in self.entries or not self.entries:return None
        return want if any((c-want)&0xffffffff<1<<31 for c in self.entries) else None
    def lose(self,why):
        self.synced=False;self.lost_replicas+=1;self.last_error=why;self.replica.ready=False;self.entries.clear();self.request=None
    # ---- packets
    def feed(self,data):
        out=[]
        for version,kind,seq,body in self.wire.feed(data):
            if version!=0x800:continue
            self.packets+=1
            if self.previous is not None and seq!=(self.previous+1)&0xffffffff:self.delta_misses+=(seq-self.previous-1)&0xffff
            self.previous=seq
            try:
                if kind==20:self._records(body)
                elif kind==21:self._sweep(body)
                elif kind==22:self._audit_begin(body,out)
                elif kind==23:self._audit_hashes(body)
                elif kind==24:self._piece(body)
                elif kind==25:self._audit_end(body)
            except (struct.error,ValueError) as exc:self.last_error='packet %d: %s'%(kind,exc)
            if kind in (20,25):self._advance(out)
        self.poll();return out
    def _records(self,body):
        last,n,lines=struct.unpack_from('<IHH',body);self.answered=bool(n>>8);n&=255;rtc=body[8:16]
        if len(body)!=16+n*6:raise ValueError('records')
        if lines:self.free_lines=lines
        self.newest=last if self.newest is None or (last-self.newest)&0xffffffff<1<<31 else self.newest
        if self.audit and (last-self.audit['count'])&0xffffffff in range(1,1<<20):self.audit=None   # its end was lost
        if not self.synced:return
        done=(self.replica.count+1)&0xffffffff;first=(last-n+1)&0xffffffff
        for i in range(n):
            c=(first+i)&0xffffffff
            if not 0<(c-done)&0xffffffff<1<<31 or c in self.entries:continue
            flags,rng=struct.unpack_from('<HI',body,16+i*6)
            self.entries[c]=Entry(c,flags&1023,bool(flags>>15),unlcg(rng) if flags>>14&1 else rng,rtc)
        if len(self.entries)>1200:self.lose('records lost')
    def _sweep(self,body):
        count,first,n=struct.unpack_from('<IHH',body)
        self.checks.setdefault(count,[]).append((first,struct.unpack_from('<%dI'%n,body,8)))
        if len(self.checks)>600:self.checks.pop(next(iter(self.checks)))
    def _piece(self,body):
        page,at,count=struct.unpack_from('<HHI',body);fill=at>>15;at&=0x7fff;data=body[8:];size=PAGES[page][1]
        length=min(256,size-at)
        if fill:data=data*(length//2)
        if len(data)!=length:raise ValueError('piece')
        if self.audit and self.audit['count']==count:
            a=self.audit['pages'].setdefault(page,[bytearray(size),set()]);a[0][at:at+length]=data;a[1].add(at)
            if len(a[1])==(size+255)//256:self.pool[page]=bytes(a[0])
        else:
            self.pieces.setdefault(count,[]).append((page,at,data))
            if len(self.pieces)>600:self.pieces.pop(next(iter(self.pieces)))
        r=self.request
        if r and r['mode']==LIGHT and page in r['pages']:
            r['pages'].discard(page)
            if not r['pages']:self.request=None
            else:r['began']=self.clock()
    # ---- audit
    def _audit_begin(self,body,out):
        count,keys,rng=struct.unpack_from('<IHI',body);io=bytearray(0x20a)
        for i in range(18,len(body),4):a,v=struct.unpack_from('<HH',body,i);struct.pack_into('<H',io,a,v)
        self.audits+=1;self.last_audit=self.clock();self.newest=count
        self.audit=dict(count=count,io=bytes(io),hashes={},pages={},wanted=None)
        if self.request and self.request['mode'] in (AUDIT,HISTORY):self.request=None
        if self.synced:
            e=Entry((count+1)&0xffffffff,keys&1023,True,rng,body[10:18]);self.entries[e.count]=e;self._advance(out)
            if self.synced and self.replica.count!=count:self.lose('records lost before an audit')
    def _audit_hashes(self,body):
        a=self.audit;count,first,n=struct.unpack_from('<IHH',body)
        if not a or a['count']!=count:return
        for i,h in enumerate(struct.unpack_from('<%dI'%n,body,8)):a['hashes'][first+i]=h
        if len(a['hashes'])<len(PAGES) or a['wanted'] is not None:return
        mine=self.hashes(self.replica.s);wanted=[]
        for i,h in a['hashes'].items():
            if mine[i]==h:continue
            kept=self.pool.get(i)
            if kept is not None and self.hash_of(kept)==h:a['pages'][i]=[bytearray(kept),None];continue
            wanted.append(i)
        a['wanted']=wanted;self.outgoing.append(self._line(count,PAGES_WANTED,self._bitmap(wanted)))
    def _audit_end(self,body):
        a=self.audit;count,whole=struct.unpack_from('<IH',body);self.audit=None;self.last_audit=self.clock()
        if not a or a['count']!=count or not whole or a['wanted'] is None:return
        pages={i:bytes(d) for i,(d,seen) in a['pages'].items() if seen is None or len(seen)==(PAGES[i][1]+255)//256}
        if any(i not in pages for i in a['wanted']):self.synced=False;self.replica.ready=False;return   # asked again; what came is kept
        if self.synced and not pages:return
        self.replica.load(pages,io=a['io']);self.pool.clear();self.repaired_pages+=len(pages)
        self.synced=True;self.wrong.clear();self.entries.clear();self.checks.clear();self.pieces.clear()
    # ---- the replica
    def _advance(self,out):
        while self.synced:
            e=self.entries.pop((self.replica.count+2)&0xffffffff,None)
            if e is None:break
            try:frame=self.replica.step(e)
            except ReplicaError as exc:self.lose(str(exc));break
            count=self.replica.count
            out.append((count,self.picture(frame),0,4,dict(game_frame=count,waiting=e.waiting,keys=e.keys,sound=self.replica.sound)))
            if e.waiting:self._compare(count)
            for d in (self.checks,self.pieces):
                for c in [c for c in d if (count-c)&0xffffffff<1<<31]:del d[c]
    def _compare(self,count):
        checks=self.checks.get(count);pieces=self.pieces.get(count)
        if not self.replica.waiting or not (checks or pieces):return
        s=self.replica.s;changed=False
        if checks:
            mine=self.hashes(s)
            for first,values in checks:
                for i,h in enumerate(values):
                    p=(first+i)%len(PAGES)
                    self.checked_pages+=1
                    if mine[p]!=h:
                        if p in SOUND:self.sound_different+=1;continue
                        self.wrong[p]=count;self.wrong_pages+=1;self.recent_wrong=(self.recent_wrong+[p])[-32:]
                    else:self.wrong.pop(p,None)
        for page,at,data in pieces or ():
            if touches_sound(PAGES[page][0]+at,len(data)):continue
            o=OFFSETS[page][0]+at
            if s[o:o+len(data)]!=data:s[o:o+len(data)]=data;changed=True
            if at+len(data)>=PAGES[page][1]:self.repaired_pages+=1
        if changed:self.replica.load({})
