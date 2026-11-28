"""Check live column changes for forced blanking and menu-song restarts."""
from pathlib import Path
import json
import struct
from PIL import Image
from verify_native_roms import run

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'build/native-verification/transitions'

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    results=[]
    for game in ['PikminPlucking','PikminParts','PikminPath']:
        silent=OUT/f'{game}-silent.pcm'
        run(game,f'run 120\naudio_switch 240 60 0 {silent}\n')
        quiet=silent.read_bytes()
        assert any(quiet),game
        # Right/left play the menu's Down/Up sound. Compare each with a press of
        # Down/Up at the same frame (same sound, no column change): what
        # remains would be a music restart. The silent run shows the sound plays.
        for name,key,same_sound in [('column',0x10,0x80),('page',0x20,0x40)]:
            baseline=OUT/f'{game}-{name}-baseline.pcm'
            run(game,f'run 120\naudio_switch 240 60 {same_sound:x} {baseline}\n')
            reference=baseline.read_bytes()
            pcm=OUT/f'{game}-{name}.pcm'
            run(game,f'run 120\naudio_switch 240 60 {key:x} {pcm}\n')
            audio=pcm.read_bytes()
            assert len(audio)==len(reference)==len(quiet)
            differences=sum(a!=b for a,b in zip(audio,reference))
            # Tiny sample differences can result from bus timing, but a song
            # restart changes hundreds of thousands of bytes in this window.
            fraction=differences/len(audio)
            assert fraction<0.001,(game,name,'audio discontinuity',fraction)
            # Sound check: the column change must add about as much sound
            # energy over silence as the native Up/Down press does.
            def energy(pcm_a,pcm_b):
                n=len(pcm_a)//2
                return sum(abs(x-y) for x,y in zip(struct.unpack(f'<{n}h',pcm_a),struct.unpack(f'<{n}h',pcm_b)))
            native=energy(reference,quiet)
            sound=energy(audio,quiet)/native
            assert native>0 and sound>0.5,(game,name,'no menu sound',sound)
            commands='run 120\n'
            for frame in range(25):
                prefix=OUT/f'{game}-{name}-{frame:02}'
                commands+=f'run 1 {key if frame<4 else 0:x}\nsave {prefix}.ss0\nshot {prefix}.ppm\n'
            run(game,commands)
            brightness=[]
            for frame in range(25):
                prefix=OUT/f'{game}-{name}-{frame:02}'
                state=Path(f'{prefix}.ss0').read_bytes()
                assert not struct.unpack_from('<H',state,0x400)[0]&0x80,(game,name,frame,'forced blank')
                pixels=list(Image.open(f'{prefix}.ppm').convert('L').get_flattened_data())
                brightness.append(sum(pixels)/len(pixels))
            assert min(brightness)>0.7*brightness[0] and max(brightness)<1.3*brightness[0],(game,name,'flash',brightness)
            results.append(dict(game=game,transition=name,audio_difference_fraction=fraction,menu_sound_fraction=sound,
                                continuous_music=True,no_forced_blank=True,no_brightness_flash=True))
    (OUT.parent/'transition-results.json').write_text(json.dumps(results,indent=2)+'\n')
    print('Menu sound, music continuity and no-flash checks passed for all three games and both transition types.')

if __name__=='__main__':main()
