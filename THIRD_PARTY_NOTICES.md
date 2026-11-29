# Third-party notices

## mGBA

These files contain mGBA, compiled to WebAssembly with Emscripten:
`web/harness.wasm`, `web/harness.mjs` and `docs/index.html`. The compiled code
also contains `tools/harness.c`.

- Copyright (c) 2013-2025 Jeffrey Pfau and contributors
- License: Mozilla Public License 2.0, <https://mozilla.org/MPL/2.0/>
- Source code: <https://github.com/mgba-emu/mgba>, commit
  `685023e05d90d87050fb357f46f7bd2d907083f5`. The source code is not changed.
  `tools/README.md` gives the compilation options (refer to "Make the web
  page").

The Python tools compile `tools/harness.c` with the same mGBA version.
