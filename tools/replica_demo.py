"""The whole PC side without hardware: launcher page, viewer and replica fed by the emulated console in real time.

Development and testing only: the console, the cable and the Pico are replaced by replica_bench.Console; everything
after the USB port (sd_video_viewer.py, the page) is the released code. Needs the local cartridge image and fixtures.
usage: replica_demo.py [scenario] [fixture] [seconds]
"""
import sys,threading,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
def serial_class(scenario='mash',fixture='field',seconds=60,speed=1.0):
    import replica_bench,cosim_stream,rom_cache
    class EmulatedSerial:
        def __init__(self,port,read_timeout=50):
            self.lock=threading.Lock();self.chunks=[b'READY SD VIDEO 0.4.0\n'];self.stop=False;self.writes=[]
            self.console=None;self.worker=threading.Thread(target=self.play,daemon=True);self.worker.start()
        def play(self):
            keys=replica_bench.scenario(scenario,1,cosim_stream.KEYS);console=replica_bench.Console(rom_cache.load(),ROOT/('build/motion/%s.state'%fixture))
            start=time.perf_counter();frames=0
            while not self.stop and frames<seconds*59.7275:
                data=console.frame(keys(frames));frames+=1
                with self.lock:
                    if data:self.chunks.append(data)
                    lines,self.writes=self.writes,[]
                for line in lines:console.write(line)
                time.sleep(max(0,start+frames/59.7275/speed-time.perf_counter()))
            console.close()
        def read(self):
            time.sleep(.004)
            with self.lock:data=b''.join(self.chunks);self.chunks=[]
            return data
        def write(self,data):
            with self.lock:self.writes+=[line+b'\n' for line in data.split(b'\n') if line]
        def close(self):self.stop=True;self.worker.join(5)
    return EmulatedSerial
if __name__=='__main__':
    import types,unified_boot,sd_video_viewer as viewer
    a=sys.argv[1:]+['mash','field','60'][len(sys.argv)-1:]
    viewer.Serial=serial_class(a[0],a[1],float(a[2]));unified_boot.boot=lambda *_,**__:None
    viewer.subprocess=types.SimpleNamespace(run=lambda *_,**__:types.SimpleNamespace(stdout='GBMirroring (COM99)'))
    viewer.webbrowser=types.SimpleNamespace(open=lambda url:None)
    sys.exit(viewer.main(True,unified=True,replica=True))
