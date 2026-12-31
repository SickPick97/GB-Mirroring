"""Actual GBA ARM execution and decoder fault tests; no electrical validation."""
import sys,struct,zlib,binascii,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'third_party/test-runtime'))
from sd_video_protocol import Parser

def raw_packet(seq=0):
 pixels=bytes(76800);crc=zlib.crc32(pixels)
 h=[0xb47e,0x5647,0x400,0,seq,0,38400,38400,crc&65535,crc>>16,0,0x5aa5]
 h[10]=binascii.crc_hqx(struct.pack('<8H',*h[2:10]),65535)
 return struct.pack('<12H',*h)+pixels
class Tests(unittest.TestCase):
 def test_viewer_http_pipeline_without_hardware(self):self.exercise_viewer(False)
 def test_emerald_viewer_http_pipeline_without_hardware(self):self.exercise_viewer(True)
 def test_unified_viewer_pipeline(self):self.exercise_viewer(True,True)
 def exercise_viewer(self,emerald,unified=False):
  import tempfile,threading,time,json,urllib.request
  from unittest.mock import patch
  import sd_video_viewer as viewer
  errors=[];saved=[]
  class FakeSerial:
   def __init__(self,port,read_timeout=50):
    # the Emerald viewer reads the resident's stream (0.12 on): a keyframe and one more tick of a blank screen
    from test_stream_parser import tick
    self.chunks=[b'READY SD VIDEO 0.4.0\n']+([tick(0,6,[],pending=0,key=True),tick(1,12,[],pending=0)] if emerald else [raw_packet(),raw_packet(1)]);self.writes=[]
   def read(self):
    time.sleep(.01)
    return self.chunks.pop(0) if self.chunks else b''
   def write(self,data):self.writes.append(data);saved.append(data)
   def close(self):pass
  def browser(url):
   def check():
    began=time.monotonic()
    try:
     until=time.monotonic()+5
     while time.monotonic()<until:
      stats=json.load(urllib.request.urlopen(url+'/stats',timeout=2))
      if stats['valid_frames']>=2:break
      time.sleep(.03)
     assert stats['valid_frames']==2
     response=urllib.request.urlopen(url+'/frame',timeout=2)
     assert response.read()==bytes(76800)
     seq=response.headers['X-Frame']
     assert urllib.request.urlopen(url+'/frame?after='+seq,timeout=2).status==204
     assert b'canvas' in urllib.request.urlopen(url,timeout=2).read()
     if emerald:
      assert b'canvas' in urllib.request.urlopen(url+'/?clean=1',timeout=2).read()
      assert b'class Playout' in urllib.request.urlopen(url+'/playout.js',timeout=2).read()
      assert b'class SoundRing' in urllib.request.urlopen(url+'/sound.js',timeout=2).read()
      telemetry=dict(sound_ms=90,sound_gaps=0,sound_jumps=0,sound_ppm=1000000,presented=2,dropped=0,resets=0,queued=0,fps=.4,late_ms=1,hidden=False)
      urllib.request.urlopen(urllib.request.Request(url+'/presentation',data=json.dumps(telemetry).encode(),method='POST'),timeout=2).read()
      urllib.request.urlopen(urllib.request.Request(url+'/phase',data=b'cammino',method='POST'),timeout=2).read()
      phase_stats=json.loads(urllib.request.urlopen(url+'/stats',timeout=2).read())
      assert phase_stats['phases'][-1]['phase']=='cammino'
      assert phase_stats['browser']['presented']==2
      assert phase_stats['presented_frames']>0
      # two frames in the last five seconds, unless this computer took longer than that to get here
      rates=phase_stats['stream_fps_last_5s'],phase_stats['changed_fps_last_5s']
      assert rates==(.4,.2) or time.monotonic()-began>4,rates
    except Exception as exc:errors.append(exc)
    finally:
     # also after a failure, or the viewer would run forever and hide it
     urllib.request.urlopen(urllib.request.Request(url+'/stop',data=b'',method='POST'),timeout=10).read()
   thread=threading.Thread(target=check,daemon=True);thread.start();return True
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);(root/'tools').mkdir();(root/'tools/sd_video_viewer.html').write_bytes((ROOT/'tools/sd_video_viewer.html').read_bytes())
   (root/'tools/emerald_viewer.html').write_bytes((ROOT/'tools/emerald_viewer.html').read_bytes())
   [(root/'tools'/n).write_bytes((ROOT/'tools'/n).read_bytes()) for n in ('playout.js','sound.js')]
   result=type('Result',(),{'stdout':'GBMirroring (COM99)'})()
   with patch.object(viewer,'ROOT',root),patch.object(viewer,'Serial',FakeSerial),patch.object(viewer.subprocess,'run',return_value=result),patch.object(viewer.webbrowser,'open',side_effect=browser),patch('unified_boot.boot') as boot_mock:
    self.assertEqual(viewer.main(emerald,unified=unified),0)
    if unified:boot_mock.assert_called_once()
   self.assertEqual(errors,[])
   report=json.loads(next(root.glob('dist/'+('emerald-reports' if emerald else 'sd-video-reports')+'/*/rapporto.json')).read_text())
   self.assertEqual(report['valid_frames'],2);self.assertEqual(report['crc_errors'],0)
   self.assertTrue(list(root.glob('dist/'+('emerald-reports' if emerald else 'sd-video-reports')+'/*/ultimo-frame.bmp')))
  # with the unified firmware the viewer also answers the resident's control slot: 'V' and the 28 verdict words
  verdicts=[w for w in saved if w.startswith(b'V')]
  self.assertEqual([w for w in saved if not w.startswith(b'V')],[b'START\n']+([b'CONTROL\n'] if unified else [])+[b'STOP\n'])
  if unified and emerald:
   self.assertTrue(verdicts);self.assertTrue(all(len(w)==114 and w.endswith(b'\n') for w in verdicts))
   words=struct.unpack('<28H',bytes.fromhex(verdicts[-1][1:-1].decode()));check=0
   for w in words:check^=w
   self.assertEqual(check,0x5aa5)
  else:self.assertEqual(verdicts,[])
 def test_actual_gba_gpio_frames(self):
  from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_MEM_READ,UC_HOOK_MEM_WRITE
  uc=Uc(UC_ARCH_ARM,UC_MODE_ARM)
  for a,size in [(0x02000000,0x40000),(0x03000000,0x8000),(0x04000000,0x1000),(0x06000000,0x18000)]:uc.mem_map(a,size)
  uc.mem_write(0x02000000,(ROOT/'dist/gbmirroring-sd-video-v0.4.2.gba').read_bytes())
  parser=Parser()
  state=dict(key=0,clock=0,value=0,bits=0,words=[],frames=0,tick=0,codec=[])
  def read(m,access,address,size,value,user):
   if address==0x04000130:
    if state['key']<3:mask=1 if state['key']==1 else 0;state['key']+=1
    else:mask=2 if state['frames']==1 else (0x201 if state['frames']==2 else 0)
    m.mem_write(address,struct.pack('<H',1023^mask))
   elif address==0x04000100:
    state['tick']=(state['tick']+1000)&65535;m.mem_write(address,struct.pack('<H',state['tick']))
  def write(m,access,address,size,value,user):
   if address!=0x04000134:return
   if value&0x30:
    self.assertEqual(value&0xfffc,0x8030) # only SC and SD driven
   if value&1 and not state['clock']:
    state['value']=((state['value']<<1)|((value>>1)&1))&65535;state['bits']+=1
    if state['bits']==16:
     state['words'].append(state['value']);state['bits']=0
     w=state['words']
     if len(w)>=12 and len(w)==24+w[6]:
      decoded=parser.feed(struct.pack('<'+'H'*len(w),*w))
      self.assertEqual(len(decoded),1)
      seq,pixels,wire,codec,metadata=decoded[0]
      self.assertEqual(metadata['version'],'0.4.2');self.assertEqual(metadata['scene'],0 if state['frames']==0 else 1);self.assertEqual(metadata['sender'],'baseline' if state['frames']==2 else 'fast');self.assertEqual(seq,state['frames']);self.assertEqual(pixels,bytes(m.mem_read(0x06000000,76800)))
      state['codec'].append(codec);state['frames']+=1;state['words']=[]
      if state['frames']==3:m.emu_stop()
   state['clock']=value&1
  uc.hook_add(UC_HOOK_MEM_READ,read,begin=0x04000100,end=0x04000131)
  uc.hook_add(UC_HOOK_MEM_WRITE,write,begin=0x04000134,end=0x04000135)
  uc.emu_start(0x020000c0,0,count=150000000)
  self.assertEqual(state['frames'],3);self.assertEqual(state['codec'],[3,3,3])
 def test_delta_loss_crc_and_keyframe_recovery(self):
  def packet(seq,codec=2):
   # Zero pixels or zero XOR delta: two RLE runs.
   payload=struct.pack('<4H',0xffff,0,0x8000|5633,0)
   crc=zlib.crc32(bytes(76800))
   h=[0xb47e,0x5647,0x401,codec,seq,0,4,38400,crc&65535,crc>>16,0,0x5aa5]+[0]*12
   h[10]=binascii.crc_hqx(struct.pack('<20H',*(h[2:10]+h[12:])),65535)
   return struct.pack('<24H',*h)+payload
  p=Parser();self.assertEqual(p.feed(packet(1)),[]);self.assertEqual(p.delta_misses,1)
  self.assertEqual(len(p.feed(packet(10,1)+packet(11))),2)
  broken=bytearray(packet(12));broken[-1]^=1
  self.assertEqual(p.feed(broken+packet(13)),[]);self.assertEqual(p.bad_frames,1)
  self.assertEqual(len(p.feed(packet(20,1)+packet(21))),2)
  bad_header=bytearray(packet(22));bad_header[26]^=1
  self.assertEqual(p.feed(bad_header),[]);self.assertGreater(p.bad_headers,0)
 def test_block_codec_bounds(self):
  from sd_video_protocol import decode_blocks
  body=b''.join(struct.pack('<4H',i,0x8002,0x8100,0) for i in range(150))
  self.assertEqual(decode_blocks(body,None,True),bytes(76800))
  self.assertEqual(decode_blocks(b'',bytes(76800),False),bytes(76800))
  for malformed in (body[:-8],body+body[:8],struct.pack('<4H',0,0x8002,0x8200,0)):
   with self.assertRaises(ValueError):decode_blocks(malformed,None,True)
 def test_fragmented_and_recovery(self):
  p=Parser();data=b'noise'+raw_packet();frames=[]
  for i in range(0,len(data),37):frames+=p.feed(data[i:i+37])
  self.assertEqual(len(frames),1);self.assertEqual(p.discarded,5)
 def test_bad_payload_dropped_then_recovers(self):
  data=bytearray(raw_packet());data[-1]^=1;p=Parser()
  frames=p.feed(data+raw_packet(1));self.assertEqual(len(frames),1);self.assertEqual(frames[0][0],1);self.assertEqual(p.bad_frames,1)
 def test_bad_header_and_truncation(self):
  data=bytearray(raw_packet());data[12]^=1;p=Parser()
  self.assertEqual(len(p.feed(data+raw_packet(1))),1)
  self.assertGreater(p.bad_headers,0);self.assertEqual(Parser().feed(raw_packet()[:-1]),[])
 def test_malicious_rle_zero_count(self):
  data=bytearray(raw_packet());h=list(struct.unpack('<12H',data[:24]));h[3]=1;h[6]=1;h[10]=binascii.crc_hqx(struct.pack('<8H',*h[2:10]),65535)
  p=Parser();self.assertEqual(p.feed(struct.pack('<12H',*h)+bytes(2)),[]);self.assertEqual(p.bad_frames,1)
if __name__=='__main__':
 r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
 import json
 (ROOT/'build/verifica-viewer-development.json').write_text(json.dumps(dict(passed=r.wasSuccessful(),tests=r.testsRun,scope='Actual GBA GPIO output and VRAM reconstruction in ARM emulation; corrupted stream tests. No real pin timing, Windows USB or achieved FPS claim.'),indent=2)+'\n')
 sys.exit(not r.wasSuccessful())
