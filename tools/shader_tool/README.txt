ncaa14-nx shader tool
=====================

The Switch port carries none of the game's shaders. This tool makes them from your own copy of the game, on your PC,
once: it writes deko3d_glsl.bin, which goes on the SD card beside ncaa14-nx.nro.

You need
- Windows 10 or 11 (64-bit), with the Microsoft Visual C++ Redistributable 2015-2022 (x64), which most PCs have
  (else: https://aka.ms/vs/17/release/vc_redist.x64.exe).
- Python 3.8 or newer (https://www.python.org/downloads/, tick "Add python.exe to PATH"). No extra modules.
- The folder of your extracted NCAA Football 14 disc (it has default.xex, qkl_boot.AST and qkl_misc.AST).
- An internet connection the first time: the tool downloads Microsoft's DirectX Shader Compiler (31 MB, from
  github.com/microsoft/DirectXShaderCompiler, release v1.10.2611) and keeps its dxcompiler.dll in bin\. Offline: download
  dxc_2026_11_26.zip from that release page yourself and put it in this folder (beside "Make shaders.bat").

Run it
1. Drag that folder onto "Make shaders.bat" (or double-click it and type the folder).
2. Wait: 2-5 minutes. It finds the game's 601 shaders, translates them for the Switch and packs them.
3. Copy SD_CARD\switch\ncaa14-nx\deko3d_glsl.bin to sdmc:/switch/ncaa14-nx/ on your SD card.

The first start on the Switch then prepares the shaders (a few minutes, once). deko3d_glsl.bin is made from your
game: do not share it.

What is in here: bin\ has Renut's shader translator (XenosRecomp, built from this port's source), SPIRV-Cross and
zstd; tools\ has the Python steps from this port's source (tools\ncaa14_switch_shaders.py describes them). licenses\
has their licences. Microsoft's DirectX Shader Compiler is not included: the tool downloads it from Microsoft (above),
checks it is the official file, and saves its licence terms in licenses\DirectXShaderCompiler\.
