# Third-party notices

## mGBA

`web/harness.wasm`, `web/harness.mjs` and the emulator embedded in
`docs/index.html` contain mGBA, compiled to WebAssembly with Emscripten and linked
with `tools/harness.c`.

- Copyright (c) 2013-2025 Jeffrey Pfau and contributors
- License: Mozilla Public License 2.0, <https://mozilla.org/MPL/2.0/>
- Source: <https://github.com/mgba-emu/mgba>, commit
  `685023e05d90d87050fb357f46f7bd2d907083f5`, unmodified. The build flags are
  listed in `tools/README.md` ("Browser builder").

The native command-line builder compiles `tools/harness.c` against the same mGBA
revision.
