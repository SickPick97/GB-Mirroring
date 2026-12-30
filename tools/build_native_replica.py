"""Build the native page hashes of the replica (runtime/native/gbm_replica.dll). Never accesses hardware."""
import hashlib,json,os,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    zig=sorted((ROOT/'build/tools').glob('zig-*/zig.exe'))
    if os.environ.get('GBM_ZIG'):zig=[Path(os.environ['GBM_ZIG'])]
    if not zig:raise SystemExit('zig not found: build/tools/zig-*/zig.exe or GBM_ZIG')
    out=ROOT/'build/native-replica/gbm_replica.dll';out.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run([str(zig[-1]),'cc','-target','x86_64-windows-gnu','-shared','-O2','-std=c11','-DNDEBUG','-o',str(out),str(ROOT/'native/replica/replica.c')],check=True)
    runtime=ROOT/'runtime/native';dll=runtime/'gbm_replica.dll';shutil.copyfile(out,dll)
    (runtime/'manifest-replica.json').write_text(json.dumps(dict(source='native/replica/replica.c',sha256=hashlib.sha256(dll.read_bytes()).hexdigest(),
        source_sha256=hashlib.sha256((ROOT/'native/replica/replica.c').read_bytes().replace(b'\r\n',b'\n')).hexdigest(),
        architecture='Windows x64; zig cc (clang), static',scope='Memory page hashes; no game content.'),indent=2)+'\n')
    print('Native page hashes ready:',dll)
if __name__=='__main__':main()
