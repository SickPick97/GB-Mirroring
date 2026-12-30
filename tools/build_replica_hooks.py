"""Assemble the hooks the PC adds to its in-memory copy of the cartridge image. Development only; no hardware access.

Output: runtime/native/replica-hooks.json (project code only: the bytes to append after the image and the places in
the game that jump to them, each with the original bytes it replaces so a different image is refused).
"""
import hashlib,json,os,struct,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
# game function -> hook, bytes replaced
SITES=dict(wait_hook=0x080008ac,random_hook=0x0806f5cc,vblank_hook=0x08000738,hblank_hook=0x08000814,vcount_hook=0x08000844,rtc_hook=0x0802f2ec,flash_hook=0x082e2c5c)
def main():
    from verify_firmware import elf_symbols
    gcc=sorted(Path(os.environ.get('GBM_ARM_TOOLCHAIN','C:/Program Files (x86)/Arm GNU Toolchain arm-none-eabi')).glob('*/bin/arm-none-eabi-gcc.exe'))[-1]
    src=ROOT/'firmware/emerald-replica/rom_hooks.S';out=ROOT/'build/replica';out.mkdir(parents=True,exist_ok=True)
    subprocess.run([str(gcc),'-mcpu=arm7tdmi','-mthumb','-nostdlib','-Wl,-Ttext=0x09000000','-Wl,-e,0x09000000',str(src),'-o',str(out/'rom_hooks.elf')],check=True)
    subprocess.run([str(gcc.parent/'arm-none-eabi-objcopy.exe'),'-O','binary','-j','.text',str(out/'rom_hooks.elf'),str(out/'rom_hooks.bin')],check=True)
    code=(out/'rom_hooks.bin').read_bytes();sy=elf_symbols((out/'rom_hooks.elf').read_bytes())
    rom=(ROOT/'runtime/cache/emerald-bpei.rom').read_bytes();sites=[]
    for name,address in SITES.items():
        assert address%4==0
        # ldr r0,[pc,#0] ; bx r0 ; .word hook  (r1 where the hook needs the argument in r0)
        jump=struct.pack('<HHI',0x4900,0x4708,sy[name][0]|1) if name=='rtc_hook' else struct.pack('<HHI',0x4800,0x4700,sy[name][0]|1)
        sites.append(dict(name=name,address=address,original=hashlib.sha256(rom[address-0x08000000:address-0x08000000+8]).hexdigest(),jump=jump.hex()))
    target=ROOT/'runtime/native/replica-hooks.json'
    target.write_text(json.dumps(dict(source='firmware/emerald-replica/rom_hooks.S',source_sha256=hashlib.sha256(src.read_bytes().replace(b'\r\n',b'\n')).hexdigest(),
        scope='Project code added to the PC\'s in-memory cartridge copy; no game content',base=0x09000000,code=code.hex(),sites=sites),indent=2)+'\n')
    print('Hooks',len(code),'bytes ->',target)
if __name__=='__main__':main()
