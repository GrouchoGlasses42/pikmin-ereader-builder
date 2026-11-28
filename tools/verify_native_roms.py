"""Validate native-menu navigation, all level entries, flowers, and cold saves."""
from pathlib import Path
import json
import struct
import subprocess
import tempfile
from PIL import Image, ImageChops
from build_native_roms import NATIVE, ROM_FILENAMES
from verify_progress import KEYS, press, check_ram

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'build/native-verification'

def run(game, commands, save=None, original=False):
    rom=ROOT/'1123 - Card e-Reader+ (J).gba' if original else ROOT/'native-roms'/ROM_FILENAMES[game]
    prefix=f'battery {save}\nreset\n' if save else ''
    r=subprocess.run([str(ROOT/'build/harness'),str(rom)],input=prefix+commands+'quit\n',
                     text=True,capture_output=True,check=True,timeout=30)
    if r.stderr:raise AssertionError(r.stderr)
    return r.stdout

def main():
    OUT.mkdir(exist_ok=True)
    results=[]
    for game in NATIVE:
        folder=OUT/game;folder.mkdir(exist_ok=True)
        rowaddr,globaladdr,_,_,menu_pcs=NATIVE[game]
        for pack in range(20):
            for row in range(3):
                base=folder/f'{pack*3+row+1:02}'
                # Fresh boot; left at column 1 wraps to column 20.
                nav=press('R',120)*pack if pack<=10 else press('L',120)*(20-pack)
                commands='run 120\n'+press('D',30)*row+nav
                commands+=f'save {base}-menu.ss0\nshot {base}-menu.ppm\n'
                commands+=press('A')+f'run 600\nsave {base}-play.ss0\nshot {base}-play.ppm\n'
                commands+=f'run 4 304\nrun 120\nsave {base}-return.ss0\nshot {base}-return.ppm\n'
                run(game,commands)
                for phase in ['menu','return']:
                    s=Path(f'{base}-{phase}.ss0').read_bytes()
                    assert s[0x21000+rowaddr-0x02000000]==row,(game,pack,row,phase,'row')
                    assert struct.unpack_from('<H',s,0x1ce14)[0] in menu_pcs,(game,pack,row,phase,'menu')
                    if globaladdr:
                        assert s[0x21000+globaladdr-0x02000000]==pack*3+row
                playing=Path(f'{base}-play.ss0').read_bytes()
                if globaladdr:
                    assert playing[0x21000+globaladdr-0x02000000]==pack*3+row
                else:
                    ptr=struct.unpack_from('<H',playing,0x2100c+0xe021)[0]
                    assert playing[0x2100c+ptr]==pack*3+row,(game,pack,row,'level pointer')
                assert struct.unpack_from('<H',playing,0x1ce14)[0] not in menu_pcs
                im=Image.open(f'{base}-play.ppm')
                assert len(set(im.get_flattened_data()))>16
                # Compare original/native entry images; animation timing is reported.
                commands=f'load {ROOT}/build/packs/{game}/{pack+1:02}.ss0\nrun 120\n'+press('D',30)*row
                commands+=press('A')+f'run 600\nshot {base}-reference.ppm\n'
                run(game,commands,original=True)
                diff=ImageChops.difference(im,Image.open(f'{base}-reference.ppm'))
                different=sum(p!=(0,0,0) for p in diff.get_flattened_data())
                results.append(dict(game=game,level=pack*3+row+1,navigation=True,return_menu=True,different_pixels=different))
            print(game,pack+1,'passed',flush=True)
        # B stays in the native selector; a tap advances one column, and
        # holding right keeps advancing (auto-repeat after 20 menu frames).
        commands=('run 120\n'+press('B')+'run 120\nrun 4 10\nrun 30\n'+f'save {folder}/tap.ss0\n'
                  'run 120 10\nrun 60\n'+f'save {folder}/held.ss0\n')
        run(game,commands)
        tap=(folder/'tap.ss0').read_bytes()
        s=(folder/'held.ss0').read_bytes()
        assert struct.unpack_from('<H',tap,0x1ce14)[0] in menu_pcs
        assert struct.unpack_from('<H',s,0x1ce14)[0] in menu_pcs
        if globaladdr:
            assert tap[0x21000+globaladdr-0x02000000]==3
            held=s[0x21000+globaladdr-0x02000000]
            assert held>6 and held%3==0, held
    (OUT/'level-results.json').write_text(json.dumps(results,indent=2)+'\n')
    persistence=[]
    with tempfile.TemporaryDirectory(prefix='native-save-',dir=OUT) as tmp:
        tmp=Path(tmp)
        for game in NATIVE:
            save=tmp/f'{game}.sav'
            commands='run 120\n'+press('L',120)+press('R',120)+press('A')+'run 600\n'
            if game=='PikminPlucking':
                commands+=press('A')+'run 120\n'
                for moves,face in [('L','L'),('','D'),('L','U'),('UU','R'),('RU','R'),('RD','R'),('RR','D'),('D','D'),('LD','D'),('DL','D')]:
                    commands+=press(moves,30)+f'run 4 {KEYS[face]|2:x}\nrun 12\n'+press('A',30)+press('A',180)
            elif game=='PikminParts':
                commands+=press('A')+'run 120\n'+press('DDRRRRDRDRRUURRR',40)
            else:
                for seq in ['UUALA','LLARDDA','UUARDDDDA']:commands+=press(seq)+'run 600\n'
            commands+='run 300\n'+press('A')+'run 300\n'
            commands+=f'save {tmp}/{game}-after-clear.ss0\nshot {OUT}/{game}-after-clear.ppm\n'
            commands+=press('R',120)+press('D',30)+press('A')+f'run 600\nsave {tmp}/{game}-next-level.ss0\n'
            run(game,commands,save)
            state=(tmp/f'{game}-after-clear.ss0').read_bytes()
            assert struct.unpack_from('<H',state,0x1ce14)[0] in NATIVE[game][4], (game,'clear did not return to menu')
            state=(tmp/f'{game}-next-level.ss0').read_bytes()
            assert struct.unpack_from('<H',state,0x1ce14)[0] not in NATIVE[game][4], (game,'next level did not start')
            if NATIVE[game][1]:assert state[0x21000+NATIVE[game][1]-0x02000000]==4
            else:
                ptr=struct.unpack_from('<H',state,0x2100c+0xe021)[0]
                assert state[0x2100c+ptr]==4
            assert list(save.read_bytes()[0x7010:0x704c])==[1]+[0]*59,game
            # Reset the remembered cursor for the flower-image comparison.
            data=bytearray(save.read_bytes());data[0x7080:0x7082]=b'\0\0';save.write_bytes(data)
            run(game,f'run 120\nsave {tmp}/{game}.ss0\nshot {OUT}/{game}-cold-flower.ppm\n',save)
            check_ram(tmp/f'{game}.ss0',game,[1]+[0]*59)
            # Compare native flower pixels with a blank save at the same timing.
            run(game,f'run 120\nshot {tmp}/{game}-blank.ppm\n')
            flower=Image.open(OUT/f'{game}-cold-flower.ppm').crop((3,23,24,56))
            blank=Image.open(tmp/f'{game}-blank.ppm').crop((3,23,24,56))
            assert ImageChops.difference(flower,blank).getbbox() is not None
            # Verify all flags are restored and displayed on both pages.
            data=bytearray(save.read_bytes());data[0x7010:0x704c]=bytes([1])*60;save.write_bytes(data)
            run(game,f'run 120\nshot {OUT}/{game}-all-flowers-page1.ppm\n'+press('L',120)+
                f'save {tmp}/{game}-all.ss0\nshot {OUT}/{game}-all-flowers-page2.ppm\n',save)
            check_ram(tmp/f'{game}-all.ss0',game,[1]*60)
            persistence.append(dict(game=game,real_win_cold_reload=True,flowers_redrawn=True,all_flags_restored=True,
                                    clear_returns_to_menu=True,next_level_starts_without_reset=True))
    (OUT/'persistence-results.json').write_text(json.dumps(persistence,indent=2)+'\n')
    print('All native-menu and persistence checks passed.')

if __name__=='__main__':main()
