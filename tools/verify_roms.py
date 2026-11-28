"""Exercise all 180 levels against the original card-loaded e-Reader states."""
from pathlib import Path
import subprocess
import json
from PIL import Image, ImageChops

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'build/verification'
GAMES=['PikminPlucking','PikminParts','PikminPath']

def run(rom,commands):
    return subprocess.run([str(ROOT/'build/harness'),str(rom)],input=commands,text=True,capture_output=True,check=True,timeout=30)

def press(key):return f'run 4 {key:x}\nrun 12\n'

def main():
    OUT.mkdir(exist_ok=True)
    results=[]
    for game in GAMES:
        folder=OUT/game;folder.mkdir(exist_ok=True)
        for pack in range(1,21):
            base=folder/f'{pack:02}'
            commands='run 30\n'
            if pack>10:commands+=press(0x10)
            commands+=press(0x80)*((pack-1)%10)
            commands+='run 4 1\nrun 120\n'
            commands+=f'save {base}-loaded.ss0\nshot {base}-select.ppm\n'
            for level in range(3):
                commands+=f'load {base}-loaded.ss0\n'
                commands+=press(0x80)*level
                commands+=f'run 4 1\nrun {600 if game == "PikminPath" else 180}\nshot {base}-{level+1}-rom.ppm\n'
                commands+=f'run 4 10\nrun 15\nshot {base}-{level+1}-move.ppm\n'
            commands+=f'run 4 304\nrun 30\nshot {base}-return.ppm\n'
            run(ROOT/'roms'/f'{game}.gba',commands)
            commands=''
            for level in range(3):
                commands+=f'load {ROOT/"build/packs"/game/f"{pack:02}.ss0"}\nrun 124\n'
                commands+=press(0x80)*level
                commands+=f'run 4 1\nrun {600 if game == "PikminPath" else 180}\nshot {base}-{level+1}-reference.ppm\n'
            run(ROOT/'1123 - Card e-Reader+ (J).gba',commands)
            menu=Image.open(ROOT/'build'/f'{game}-menu.png').convert('RGB')
            returned=Image.open(f'{base}-return.ppm')
            # The rendered mode-3 menu has 5-bit color; ignore the cursor area.
            def quant(im):return im.point(lambda x:(x>>3)<<3)
            return_diff=ImageChops.difference(quant(menu),quant(returned))
            return_diff.paste((0,0,0),(8,37,13,42))
            # Progress indicators are drawn dynamically by the launcher.
            for row in range(10):
                for col in range(2):
                    return_diff.paste((0,0,0),(92+120*col,37+10*row,107+120*col,40+10*row))
            return_ok=return_diff.getbbox() is None
            for level in range(3):
                actual=Image.open(f'{base}-{level+1}-rom.ppm').convert('RGB')
                ref=Image.open(f'{base}-{level+1}-reference.ppm').convert('RGB')
                diff=ImageChops.difference(actual,ref)
                changed=sum(1 for pixel in diff.get_flattened_data() if pixel!=(0,0,0))
                results.append({'game':game,'pack':pack,'level':level+1,'different_pixels':changed,'pixel_difference_fraction':changed/(240*160),'return_menu_ok':return_ok,'nonblank_gameplay':len(set(actual.get_flattened_data()))>16})
            print(game,pack,[r['different_pixels'] for r in results[-3:]],'return',return_ok,flush=True)
    (OUT/'results.json').write_text(json.dumps(results,indent=2)+'\n')

if __name__=='__main__':main()
