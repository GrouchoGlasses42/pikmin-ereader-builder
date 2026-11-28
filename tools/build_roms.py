"""Build cartridge loaders using the original ROM and captured pack states."""
from pathlib import Path
import subprocess
import struct
import hashlib
import json
import os
from PIL import Image, ImageDraw, ImageFont
from elftools.elf.elffile import ELFFile

SOURCE = Path(__file__).resolve().parent.parent
ROOT = Path(os.environ.get('PIKMIN_BUILD_ROOT', SOURCE)).resolve()

def assemble(loader=None):
    obj = ROOT / 'build/loader.o'
    subprocess.run(['clang', '-target', 'armv4t-none-eabi', '-c', str(loader or SOURCE/'tools/loader.s'), '-o', str(obj)], check=True)
    with obj.open('rb') as f:
        elf = ELFFile(f)
        data=bytearray(elf.get_section_by_name('.text').data())
        # Resolve ARM calls within this single section; reject everything else.
        for section in elf.iter_sections():
            if not section.name.startswith('.rel'):
                continue
            for rel in section.iter_relocations():
                sym=elf.get_section(section['sh_link']).get_symbol(rel['r_info_sym'])
                if rel['r_info_type'] not in (28,29) or elf.get_section(sym['st_shndx']).name != '.text':
                    raise ValueError('Unsupported loader relocation')
                off=rel['r_offset']
                inst=struct.unpack_from('<I',data,off)[0]
                addend=inst & 0xffffff
                if addend & 0x800000: addend -= 0x1000000
                delta=sym['st_value'] + addend*4 - off
                struct.pack_into('<I',data,off,(inst & 0xff000000) | ((delta//4)&0xffffff))
        return data

GAMES={'PikminPlucking':('PLUCKING PIKMIN','PIPL'),
       'PikminParts':('MARCHING PIKMIN','PIMA'),
       'PikminPath':('CONNECTING PIKMIN','PICO')}
PROGRESS={'PikminPlucking':(0x0200f33c,0,0,b'PLK1'),
          'PikminParts':(0x0200c36b,0x0200c37b,0,b'MAR1'),
          'PikminPath':(0x0200dd9d,0x0200de9e,1,b'CON1')}

def menu(title):
    im=Image.new('RGB',(240,160),(12,22,32))
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,239,23),fill=(24,50,59))
    d.text((9,5),title,font=ImageFont.load_default(size=13),fill=(214,249,204))
    small=ImageFont.load_default(size=9)
    d.text((9,25),'SELECT A PACK  /  60 LEVELS',font=small,fill=(145,183,195))
    for i in range(20):
        x=17+(i//10)*120;y=34+(i%10)*10
        d.text((x,y),f'{i+1:02}   {3*i+1:02}-{3*i+3:02}',font=small,fill=(233,240,243))
    d.line((8,137,231,137),fill=(52,77,88))
    d.text((9,140),'D-PAD: SELECT   A / START: PLAY',font=ImageFont.load_default(size=8),fill=(169,199,209))
    d.text((9,150),'L + R + SELECT: RETURN TO PACKS',font=ImageFont.load_default(size=8),fill=(169,199,209))
    pixels=bytearray()
    for r,g,b in im.get_flattened_data():pixels.extend(struct.pack('<H',(r>>3)|((g>>3)<<5)|((b>>3)<<10)))
    return im,pixels

def main():
    code=assemble()
    assert len(code)<0x10000
    out=ROOT/'roms';out.mkdir(exist_ok=True)
    manifest={}
    for game,(title,gamecode) in GAMES.items():
        rom=bytearray((ROOT/'1123 - Card e-Reader+ (J).gba').read_bytes())
        if len(rom)!=0x800000 or rom[0xac:0xb0]!=b'PSAJ' or rom[0x53bb4:0x53bbc]!=bytes.fromhex('002205df70470000'):
            raise ValueError('This builder requires the supplied Japanese e-Reader+ firmware revision')
        struct.pack_into('<I',rom,0,0xea000000 | ((0x800000-8)//4))
        # Redirect the firmware's wait function to the return-to-menu hook.
        struct.pack_into('<HHI',rom,0x53bb4,0x4b00,0x4718,0x08800c01)
        rom[0xa0:0xac]=title.encode('ascii')[:12].ljust(12,b' ')
        rom[0xac:0xb0]=gamecode.encode('ascii')
        rom[0xbd]=(-sum(rom[0xa0:0xbd])-0x19)&255
        rom=rom.replace(b'FLASH1M_V103',b'\0'*len(b'FLASH1M_V103'))
        struct.pack_into('<III4s',code,0x1000,*PROGRESS[game])
        rom.extend(code)
        rom.extend(bytes(0x810000-len(rom)))
        for i in range(1,21):
            state=(ROOT/'build/packs'/game/f'{i:02}.ss0').read_bytes()[:0x61000]
            assert len(state)==0x61000
            assert struct.unpack_from('<I',state,0x5c)[0]==0x08053bb6
            assert struct.unpack_from('<I',state,0x60)[0]&0x3f==0x3f
            rom.extend(state)
        assert len(rom)==0xfa4000
        im,pixels=menu(title)
        im.save(ROOT/'build'/f'{game}-menu.png')
        rom.extend(pixels)
        rom.extend(bytes(0x1000000-len(rom)))
        path=out/f'{game}.gba';path.write_bytes(rom)
        manifest[game]={'file':path.name,'size':len(rom),'sha256':hashlib.sha256(rom).hexdigest()}
        print(path)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')

if __name__ == '__main__':
    main()
