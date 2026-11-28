"""Compile our headless harness against a Ninja-built static mGBA library.

Usage: python tools/build_harness.py /path/to/mgba/build
"""
from pathlib import Path
import subprocess
import sys
import os

source=Path(__file__).resolve().parent.parent
root=Path(os.environ.get('PIKMIN_BUILD_ROOT', source)).resolve()
root.joinpath('build').mkdir(parents=True, exist_ok=True)
build=Path(sys.argv[1]).resolve()
flags=next(line.split('=',1)[1].split() for line in (build/'build.ninja').read_text().splitlines() if line.startswith('  DEFINES ='))
cmd=['clang','-O2',*flags,'-I'+str(build.parent/'include'),'-I'+str(build/'include'),str(source/'tools/harness.c'),str(build/'libmgba.a'),'-lz','-lpthread']
if sys.platform=='darwin':cmd+=['-framework','CoreFoundation']
subprocess.run(cmd+['-o',str(root/'build/harness')],check=True)
