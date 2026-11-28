"""Scan the supplied cards in mGBA and capture before firmware VBlankIntrWait."""
from pathlib import Path
import subprocess
import struct
import json
import os

ROOT=Path(os.environ.get('PIKMIN_BUILD_ROOT', Path(__file__).resolve().parent.parent)).resolve()
GAMES=['PikminPlucking','PikminParts','PikminPath']

def main():
    manifest={}
    for game in GAMES:
        out=ROOT/'build/packs'/game
        out.mkdir(parents=True,exist_ok=True)
        cards=sorted((ROOT/game).glob('*.raw'))
        assert len(cards)==20
        manifest[game]=[]
        for number,card in enumerate(cards,1):
            state=out/f'{number:02}.ss0'
            commands=f'''load {ROOT/game}.ss0
run 10
run 4 1
run 60
scan {card}
run 240
until 08053bb6 2000000
save {state}
run 2
shot {out/f'{number:02}.ppm'}
'''
            result=subprocess.run([str(ROOT/'build/harness'),str(ROOT/'1123 - Card e-Reader+ (J).gba')],input=commands,text=True,capture_output=True,check=True,timeout=30)
            data=state.read_bytes()
            assert struct.unpack_from('<I',data,0x5c)[0]==0x08053bb6, result.stdout
            assert struct.unpack_from('<I',data,0x60)[0]&0x3f==0x3f
            manifest[game].append({'pack':number,'card':card.name,'state':str(state.relative_to(ROOT))})
            print(game,number,'captured',flush=True)
    (ROOT/'build/packs/manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')

if __name__=='__main__':main()
