"""Build three compilations controlled entirely by the original level screens."""
from pathlib import Path
import hashlib
import json
import struct
from build_roms import assemble, GAMES, PROGRESS, ROOT, SOURCE
import translation

# Row/global ID fields, redraw routines, and menu wait PCs (Z80 addresses).
NATIVE = {
    'PikminPlucking': (0x0200f36c, 0x0200f36e, (0xe817,0xe8eb), (0xe87c,0xe950), (0xe8a3,0xe977)),
    'PikminParts': (0x0200c38b, 0x0200c38d, (0xbb51,0xbc25), (0xbbb6,0xbc8a), (0xbbdd,0xbcb1)),
    'PikminPath': (0x0200c714, 0, (0xd95d,0xda34), (0xcdba,0xcfdd), (0xcfda,0xd201)),
}
CARD_DATA={'PikminPlucking':(0xba52,3*197),
           'PikminParts':(0x579a,3*434),
           'PikminPath':(0x5bf4,3*256)}
# Level-menu dimming: the games darken every column except the current card's
# (BLDCNT brightness decrease, BLDY 7, with a window cut out for that column).
# All 60 levels are playable here, so clear BLDCNT's target layers at each
# menu setup: (Z80 address of `LD HL,BLDCNT`, original value).
UNDIM={'PikminPlucking':((0xe874,0xc7),(0xe948,0xc7),(0xea69,0xc7),(0xeb3e,0xc7)),
       'PikminParts':((0xbbae,0xc7),(0xbc82,0xc7),(0xbda3,0xc7),(0xbe78,0xc7)),
       'PikminPath':((0xd769,0xce),)}
MENU_SOUND_STUBS=bytes.fromhex('c78d1700c300f4'+'c78d1800c300f4')
FLASH_WRITE={'PikminPlucking':0xdcfb,'PikminParts':0x7d6b,'PikminPath':0xcaca}
ROM_FILENAMES={'PikminPlucking':'Pikmin 2 - Plucking Pikmin.gba',
               'PikminParts':'Pikmin 2 - Marching Pikmin.gba',
               'PikminPath':'Pikmin 2 - Connecting Pikmin.gba'}

def main():
    out=ROOT/'native-roms';out.mkdir(exist_ok=True)
    manifest={}
    for game,(title,gamecode) in GAMES.items():
        row,global_id,redraw,loop,pc=NATIVE[game]
        code=assemble(SOURCE/'tools/native_loader.s')
        struct.pack_into('<III4s',code,0x1000,*PROGRESS[game])
        struct.pack_into('<IIII',code,0x1100,row,global_id,*pc)
        struct.pack_into('<III',code,0x1110,*CARD_DATA[game],0x0200c712 if game=='PikminPath' else 0)
        rom=bytearray((ROOT/'1123 - Card e-Reader+ (J).gba').read_bytes())
        if len(rom)!=0x800000 or rom[0xac:0xb0]!=b'PSAJ' or rom[0x53bb4:0x53bbc]!=bytes.fromhex('002205df70470000'):
            raise ValueError('Unsupported e-Reader firmware revision')
        struct.pack_into('<I',rom,0,0xea000000|((0x800000-8)//4))
        struct.pack_into('<HHI',rom,0x53bb4,0x4b00,0x4718,0x08800c01)
        rom[0xa0:0xac]=title.encode()[:12].ljust(12,b' ')
        rom[0xac:0xb0]=gamecode.encode()
        rom[0xbd]=(-sum(rom[0xa0:0xbd])-0x19)&255
        rom=rom.replace(b'FLASH1M_V103',bytes(len(b'FLASH1M_V103')))
        # English text: dual-letter glyphs in the firmware font (translation.py).
        for offset,data in translation.rom_patches():
            rom[offset:offset+len(data)]=data
        rom.extend(code);rom.extend(bytes(0x810000-len(rom)))
        # English graphics, swapped in by the loader when the Japanese ones appear.
        assert len(code)<=translation.GFX_TABLE
        table=translation.gfx_table(game)
        rom[0x800000+translation.GFX_TABLE:0x800000+translation.GFX_TABLE+len(table)]=table
        for pack in range(1,21):
            state=bytearray((ROOT/f'build/packs/{game}/{pack:02}.ss0').read_bytes()[:0x61000])
            # mGBA's host audio history is never restored by the cartridge.
            # Normalize it so captures made by different harness builds agree.
            state[0x390:0x3a0]=bytes(16)
            assert struct.unpack_from('<I',state,0x5c)[0]==0x08053bb6
            assert struct.unpack_from('<I',state,0x60)[0]&0x3f==0x3f
            page=(pack-1)//10
            # Completion is persisted by our SRAM hook. The firmware's flash
            # service would otherwise enter its unrecoverable memory-error UI.
            off=0x2100c+FLASH_WRITE[game]
            assert state[off:off+2]==b'\xcf\x1c'
            state[off:off+2]=b'\0\0'
            for address,original,new in translation.state_patches(game):
                off=0x2100c+address
                assert state[off:off+len(original)]==original,(game,hex(address))
                state[off:off+len(new)]=new
            for address,value in UNDIM[game]:
                off=0x2100c+address
                assert state[off:off+3]==bytes((0x21,value,0))
                state[off+1]=0xc0
            # Rebuild native graphics after SRAM flags and cursor are restored.
            stub=b'\xcd'+struct.pack('<H',redraw[page])+b'\xc3'+struct.pack('<H',loop[page])
            state[0x2100c+0xf400:0x2100c+0xf400+len(stub)]=stub
            # Left/right column changes enter here: play the menu's Up (0x17) or
            # Down (0x18) sound through the e-Reader API, then run the stub above.
            state[0x2100c+0xf406:0x2100c+0xf414]=MENU_SOUND_STUBS
            struct.pack_into('<H',state,0x1ce14,0xf400)
            # B cannot enter the obsolete physical-card scanner from this menu.
            if game!='PikminPath':
                for address in pc:
                    off=0x2100c+address
                    assert state[off:off+6]==bytes.fromhex('2ac2007de602')
                    state[off+5]=0
            else:
                for address in range(0xcdba,0xd428):
                    off=0x2100c+address
                    if state[off:off+6]==bytes.fromhex('2ac2007de602'):
                        state[off+5]=0
            rom.extend(state)
        assert len(rom)==0xfa4000
        rom.extend(bytes(0x1000000-len(rom)))
        path=out/ROM_FILENAMES[game];path.write_bytes(rom)
        manifest[game]={'file':path.name,'size':len(rom),'sha256':hashlib.sha256(rom).hexdigest()}
        print(path)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')

if __name__=='__main__':main()
