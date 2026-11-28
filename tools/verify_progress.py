"""Check actual clears, every saved flag, pack changes, and cold-process reloads."""
from pathlib import Path
import json
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'build/completion'
FLAGS = {'PikminPlucking': (0x0200f33c, False),
         'PikminParts': (0x0200c36b, False),
         'PikminPath': (0x0200dd9d, True)}
KEYS = dict(A=1, B=2, R=16, L=32, U=64, D=128)

def press(sequence, pause=12):
    return ''.join(f'run 4 {KEYS[k]:x}\nrun {pause}\n' for k in sequence)

def run(game, save, commands):
    result = subprocess.run([str(ROOT/'build/harness'), str(ROOT/'roms'/f'{game}.gba')],
        input=f'battery {save}\nreset\nrun 60\n'+commands+'quit\n',
        text=True, capture_output=True, check=True, timeout=30)
    if result.stderr:
        raise AssertionError(result.stderr)
    return result.stdout

def flags(save):
    return list(save.read_bytes()[0x7010:0x704c])

def check_ram(state, game, expected):
    addr, byte_array = FLAGS[game]
    data = state.read_bytes()
    base = 0x21000 + addr - 0x02000000
    actual = [data[base+i] if byte_array else (data[base+i//8] >> (i%8)) & 1 for i in range(60)]
    assert actual == expected, (game, actual, expected)

def main():
    OUT.mkdir(exist_ok=True)
    results = []
    with tempfile.TemporaryDirectory(prefix='progress-', dir=OUT) as tmp:
        tmp = Path(tmp)
        for game, (addr, byte_array) in FLAGS.items():
            save = tmp/f'{game}.sav'
            state = tmp/f'{game}.ss0'
            # Blank boot and ordinary gameplay must not produce any clears.
            run(game, save, press('A')+'run 120\n'+press('A')+'run 600\n')
            assert flags(save) == [0]*60
            # Exercise each bit/index individually, including byte boundaries.
            for level in range(60):
                address = addr + (level if byte_array else level//8)
                value = 1 if byte_array else 1 << (level%8)
                run(game, save, press('A')+'run 120\n'+f'write8 {address:x} {value:x}\nrun 120\n')
                assert flags(save) == [1]*(level+1) + [0]*(59-level), (game, level)
            # A completely new process must restore all 60 flags in pack 20,
            # preserve them when switching to pack 1, and draw its indicators.
            run(game, save, press('R')+press('D'*9)+press('A')+'run 120\n'+
                f'save {state}\nrun 4 304\nrun 60\n'+press('A')+'run 120\n')
            check_ram(state, game, [1]*60)
            assert flags(save) == [1]*60
            results.append({'game': game, 'individual_flags_and_cold_reloads': 60,
                            'blank_gameplay_no_false_clears': True, 'pack_switch': True})
        # Actual gameplay proves the hooks observe the native win path.
        for game in FLAGS:
            save = tmp/f'{game}-real.sav'
            state = tmp/f'{game}-real.ss0'
            commands = press('A')+'run 120\n'+press('A')+'run 600\n'
            if game == 'PikminPlucking':
                commands += press('A')+'run 120\n'
                for moves, face in [('L','L'), ('','D'), ('L','U'), ('UU','R'),
                                    ('RU','R'), ('RD','R'), ('RR','D'), ('D','D'),
                                    ('LD','D'), ('DL','D')]:
                    commands += press(moves,30)
                    commands += f'run 4 {KEYS[face]|2:x}\nrun 12\n'
                    commands += press('A',30)+press('A',180)
                commands += 'run 300\n'
            elif game == 'PikminParts':
                commands += press('A')+'run 120\n'+press('DDRRRRDRDRRUURRR',40)+'run 300\n'
            else:
                for sequence in ['UUALA', 'LLARDDA', 'UUARDDDDA']:
                    commands += press(sequence)+'run 600\n'
            commands += press('A')+'run 300\n'+f'shot {OUT}/{game}-actual-clear.ppm\n'
            run(game, save, commands)
            assert flags(save) == [1]+[0]*59, (game, flags(save))
            run(game, save, f'shot {OUT}/{game}-cold-menu.ppm\n'+press('A')+'run 120\n'+f'save {state}\n')
            check_ram(state, game, [1]+[0]*59)
            assert flags(save) == [1]+[0]*59
            results.append({'game': game, 'actual_level_1_clear_and_cold_reload': True})
    (OUT/'persistence-results.json').write_text(json.dumps(results, indent=2)+'\n')
    print(json.dumps(results, indent=2))

if __name__ == '__main__':
    main()
