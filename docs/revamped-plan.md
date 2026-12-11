# College Football Revamped on the Switch port: research and plan

Written 2026-12-11, overnight, as research only. No code, build or toml of the port was changed for it.

Sources (official only):
- The Revamped team's installer repo, github.com/cfbrevamped/CFBR-Easy-Installer, cloned into D:\ncaa14\ref\revamped.
  The Xbox guide is XBOX/index.md, and the Xbox release notes are assets/release-notes/xbox.md.
- The MediaFire pages that guide links to.
- The NCAA PC port's launcher, ref/NCAAFootball14Recomp/src/ncaa14_launcher.h.
- This port's own DLC loader (app/src/renut_engine/dlc_install.cpp) and path setup (app/src/renut_app.h,
  sdk/src/ui/rex_app.cpp).

None of the downloaded game data is committed or shared. It all stays in D:\ncaa14\ref\revamped (2.9 GB).

## 1. What Revamped is, file by file

Version: V21, the 2022-2023 season update (Xbox release notes, released 9/6/2023). The Xbox guide lists 7 downloads,
"you need all of them":

| File | Revamped size | Stock size (disc 0.0.0.2) | What it does |
|---|---|---|---|
| qkl_fe2ig.ast | not downloaded (see open question 1) | 3,573,778,456 | replaces the stock archive |
| qkl_boot.ast | 79,766,082 | 78,266,406 | replaces the stock archive (it holds the game's shaders) |
| qkl_misc.ast | 236,731,112 | 235,709,357 | replaces the stock archive |
| qkl_interface.ast | 369,267,061 | 336,655,980 | replaces the stock archive (menus, loading screens) |
| qkl_stream.ast | not downloaded (see open question 1) | 1,445,405,332 | replaces the stock archive |
| qkl_cache.ast | 469,479,416 | 469,130,280 | replaces the stock archive |
| DLC.rar | 718,179,029 (RAR5) | none | 26 Xbox 360 content packages, 1.01 GB unpacked |

The guide's second page, index_SB.md (the ESPN scorebug), differs only in the six `.ast` links. This research used
index.md, the old scorebug.

**Does Revamped replace core files, or only add packages?** It does both:
- It replaces six of the disc's seven data archives. The Revamped archives keep the stock format, BGFA1.05: the same
  first 8 bytes, and the same entry counts in the header words that follow.
- It adds 26 DLC packages.

**Does it touch default.xex?** No. Nothing in the download is an executable, and the guide never replaces
default.xex. It targets the disc's 0.0.0.2, the version this port recompiles. The guide even says to *delete* the
title update, because the update's helmets overwrite Revamped's. So the recompiled code stays as it is. The port loads
no title update anyway (docs/ncaa14-notes.md, "Decisions").

**Shaders.** I scanned the four downloaded archives with tools/ncaa14_shader_scan.py, writing the output to a scratch
folder:
- They hold 601 distinct shader containers.
- That is exactly the set in out/renut_shader_dump, which the Switch build precompiles (601 compiled). The xxh3 names
  are the same and the bytes are identical: none added, none missing.
- So "Updated in game lighting" is data (lighting values and textures), not new shader code.
- Of the two archives not downloaded, the stock qkl_fe2ig holds no shaders (docs/ncaa14-notes.md, "Shader
  containers"). The four downloaded ones already give all 601, so the stock qkl_stream adds none outside that set.
- Whether Revamped's versions of those two add any is open (open question 1). It is unlikely, since the other four
  added none.

**The packages.** Their headers were read the way dlc_install.cpp reads them (scratch script stfs_headers.py):

| | |
|---|---|
| Content type | 2 (marketplace) in all 26 |
| Title | 454109B6 in all 26 |
| Magic | 25 are LIVE; "CFBR DLC - ACC #1" is CON |
| Size | 1.2-105.5 MB each |

The packages are ACC #1-#3, American #1-#2, Big 12 #1-#2, Big Ten #1-#5, C-USA, FCS Teams, Independents, MAC, MWC,
Misc, PAC 12 #1-#2, SEC #1-#2 and Sun Belt. A folder "Oregon (PICK ONLY ONE)" holds Oregon #1/#2/#3, 89.9 MB each:
the player keeps exactly one of those three.

## 2. How Revamped is installed elsewhere

### Xbox 360 (the official guide, XBOX/index.md)

1. An RGH/JTAG console with Aurora or Freestyle Dash, and a FAT32 USB drive of 8 GB or more.
2. Uninstall any uniform packs: they make some teams' uniforms wrong.
3. Delete the game's title update: it puts the base game's helmets back over the modded ones.
4. Put the game's files on the USB as extracted files:
   - from the disc, with the dash's "copy disc" to USB0;
   - from an ISO, with Velocity's "extract all";
   - from GOD, via GOD2ISO, then Velocity.
5. Copy the six `.ast` files into that same folder, replacing the stock ones.
6. Unpack DLC.rar and put the packages, one Oregon only, in `Content\0000000000000000\454109B6\00000002\` on the USB,
   or copy them to the HDD's same path. If you installed the older CFBR DLC, delete it first.
7. Check: "UTEP has all of their helmets".

The guide supports only the disc version. Since it needs FAT32, every Revamped file must be under 4 GiB.

### The NCAA PC port (NCAAFootball14Recomp, ncaa14_launcher.h, InstallJob)

- **What it requires:** a replacement for every disc `.ast` (matched by stem, case-insensitive), and DLC.rar or an
  unpacked DLC folder.
- **What it builds:** a mod root at `<user data>/mods/CFB Revamped/`, holding:
  - `game/`: every stock file hard-linked, symlinked or copied, with the six `.ast` files placed over them;
  - `dlc/`: DLC.rar unpacked with libarchive (rar and rar5);
  - `userdata/`: each package installed through `ContentManager::InstallPackage`, into
    `userdata/0000000000000000/454109B6/00000002/<name>` plus `Headers/00000002/<name>.header`.
- **Alternatives:** a subfolder of `dlc/` (the Oregon folder) is offered as a choice, one package only, and the player
  can pick again later.
- **Launch:** `game_data_root = mod/game`, `user_data_root = mod/userdata` and
  `install_content = <mod>/dlc`. The mod's saves are kept apart from the stock game's.

## 3. How the Switch base loads DLC today

From app/src/renut_engine/dlc_install.cpp and the content manager:

- **When:** at every start (renut_app.h, `renut::dlc::InstallPackages`).
- **Where:** it walks `renut_dlc_folder` (default `dlc`, next to the NRO), subfolders included.
- **What it takes:** each file whose magic is LIVE, PIRS or "CON ", whose title is 454109B6 and whose content type is
  2. All 26 Revamped packages pass.
- **How:** packages are read in place (`RegisterPackageFile`); nothing is unpacked. The first time a package is seen,
  `InstallContent(extract_files=false)` writes only its header into user data. The list of installed packages is kept
  in user data too.
- **Default:** `deadpool_dlc_enabled` is true and the built-in config doesn't change it, so DLC loading is already on
  in this port. `dlc_hidden` can hide a package by name.
- **Where user data goes:** on the Switch, `rex_app.cpp` puts it in `GetUserFolder() / <app name>`, which is next to
  the NRO (filesystem_posix.cpp). It is not taken from the toml, because `config_toml_data_roots` re-reads only
  `game_data_root` and `update_data_root` after the toml loads.
- **The game folder:** `game_root` next to the NRO, or a `game_data_root` set in ncaa14.toml (read after the toml
  loads, port 565).

So the Switch base can already load Revamped's packages with no code change: they go into the `dlc` folder. The
`.ast` replacements need a game folder of their own, or the stock one overwritten.

## 4. The Switch install approach (recommended)

**A second, self-contained folder on the SD, built on the PC by a small tool.** Nothing is installed on the console.

```
sdmc:/switch/ncaa14-revamped/
  ncaa14-nx.nro            the same NRO as the stock folder
  ncaa14.toml              the player's toml (a copy of the stock folder's)
  game_root/               the stock game with the six Revamped .ast in place of the stock ones
  dlc/                     the 23 Revamped packages + exactly one Oregon package
  (user data, the cache and the pipeline list are written here at the first start)
```

Why a second folder:
- Saves, the installed-DLC headers, the pipeline list and the cache all live next to the NRO. A separate folder keeps
  Revamped's dynasty saves apart from the stock game's, as the PC port does, with no code change.
- The stock folder keeps working.
- A FAT32 or exFAT SD card has no hard links. The full copy costs about 7.2 GB:
  - the stock non-archive data, about 1 GB;
  - the Revamped archives, about 6.2 GB if fe2ig and stream stay near their stock size;
  - plus 1 GB of packages.
- The alternative is to overwrite the stock `game_root` (saving about 6 GB) and keep a backup of the six stock `.ast`.
  That is fine for a player who wants only Revamped.

**The PC tool** (a script, tools/revamped_switch_sd.py or .ps1, not written yet):
1. Inputs: the stock game folder (extracted disc 0.0.0.2: default.xex and the qkl_*.AST), the folder of the six
   Revamped `.ast` files, and DLC.rar or its unpacked folder.
2. It checks that the game is the disc 0.0.0.2 (default.xex size and hash as the port expects) and that it has no
   title update.
3. It checks that each `.ast` is BGFA1.05 with the matching stock stem, and that all six are present.
4. It writes `ncaa14-revamped/game_root` with the stock files plus the six replacements.
5. It unpacks DLC.rar. Windows 10 and 11's own `tar.exe` (bsdtar 3.8.9 here) lists the RAR5 archive, checked; 7-Zip
   works too. It puts the packages in `dlc/`, asks which Oregon package to keep, and moves the other two out.
6. It checks each package's header as dlc_install.cpp does, and prints the SD size needed.
7. It copies the NRO and the toml from the stock folder, or prints what to copy.

**Why not an on-console step:**
- Unpacking a 700 MB RAR5 and copying 7 GB on the Switch would need a RAR5 decoder in the NRO and a menu.
- That is several days of work for something the PC does in minutes.
- An optional in-game picker for the Oregon package could come later. `dlc_hidden` already lets a player hide two of
  the three without deleting them.

## 5. What the player does

1. Have the stock Switch port working: folder `sdmc:/switch/ncaa14-nx/` with its `game_root`.
2. Download Revamped V21's seven files from the official guide (CFBR-Easy-Installer, XBOX/index.md), on a PC.
3. Run the PC tool, choose one Oregon package, and copy the `ncaa14-revamped` folder it makes to the SD (about 8.2 GB
   free needed).
4. Start `ncaa14-revamped` from the homebrew menu. The first start registers 24 packages and writes their headers.
   The first games build their pipelines again, as the stock folder did on its first runs.
5. Check: UTEP has all of its helmets (the guide's own check).

Don't add any uniform packs, and don't add a title update.

## 6. Risks

- **Memory.**
  - Guest memory doesn't grow: Revamped runs on a real 512 MB Xbox 360, so the game's own allocations stay in the
    same budget.
  - What can grow is the host side: Renut's copies of textures (images 259 MB and buffers 203 MB in run 8) and the
    GPU region (peak 641 MB).
  - Run 8's host heap peaked at 1662 MB of 2986 MB, so there is about 1.3 GB of headroom.
  - Revamped's higher-resolution uniform and helmet textures can only be measured in a run. The Memory lines of the
    census keys give the numbers.
- **Load times.**
  - qkl_interface is 33 MB larger and the other archives are about the same size.
  - Each start walks 24 package files and reads their headers, which is milliseconds.
  - Reading from 24 STFS packages adds random reads on the SD, where the game used to read one archive. They are
    small next to the archives' reads, but should be timed.
- **New shaders or render paths.**
  - No new shaders: the 601 are identical (section 1).
  - New *pipelines* (state combinations) are possible where new lighting values or materials pick other states.
    They would be built at runtime, a 130-240 ms hitch each time (as the snow and night ones were), until the
    pipeline list has them.
  - The Revamped folder starts with its own empty pipeline list. It could start from a copy of the stock folder's
    `pipeline_list.bin` and deko3d cache, an easy win to test.
- **The intro video** ("Updated intro video") is in an archive not downloaded yet. If it uses another codec or size
  than the stock video, the port's video path may not play it. It should be checked when qkl_fe2ig or qkl_stream is
  available.
- **The CON package** (ACC #1). The loader accepts the CON magic and the content manager reads it as STFS. A CON
  package is console-signed, while the others are LIVE; the port checks no signature. To confirm in the first run's
  log ("DLC: ... installed").
- **Licenses.** The game asks whether DLC is licensed. The PC port, on the same SDK's content manager, plays Revamped
  with these packages, which suggests the answer is "licensed". To confirm on the Switch: the UTEP helmets.
- **Uniform packs and the title update** must stay out (the guide's warnings). The port has neither unless the player
  adds them to `dlc`.
- **SD space and FAT32.** About 8.2 GB more. Every file is under 4 GiB (the Xbox guide needs FAT32).
- **The crash fixes and speed work carry over** with no change: same executable, same code.
- **Saves.** Revamped's dynasty saves are Xbox format in the Revamped folder's user data. The team's Dynasty Tool
  (PC) edits Xbox saves; whether it reads this port's save layout is untested.

## 7. Open questions

1. **qkl_fe2ig.ast and qkl_stream.ast weren't downloaded.**
   - Both official MediaFire pages answered with a browser check ("Just a moment...") at 03:33 and again at 03:36.
     Per the rules, it was not worked around.
   - The player, or the user, downloads them in a browser.
   - Until then, their sizes, the intro video's format, and whether they hold shaders are unknown.
2. **Which scorebug:** the old one (index.md) or ESPN (index_SB.md)? The tool can take either set; only the six
   `.ast` files differ.
3. **Is the digital version supported?** The guide supports only the disc version, and the port also expects disc
   0.0.0.2.
4. **A separate folder or overwrite the stock one:** the user's call. The plan assumes a separate folder.
5. **Should the tool ship with the port** (its git, as a script) or stay a documented manual procedure? The tool
   holds no game data, so it can be committed.
6. **Does the Revamped team need to be asked or credited** before the Switch port mentions Revamped in a release?
   Their files are only ever downloaded by the player from their links.

## 8. The steps and time estimate

| Step | What | Estimate |
|---|---|---|
| 1 | Get qkl_fe2ig and qkl_stream (a browser download), then run the shader scan and a video check on them | 0.5 h |
| 2 | Build an emulator SD folder by hand (a copy of the stock one, the six `.ast`, the packages) and boot it in Ryujinx: the DLC lines in the log, the menus, a game (the UTEP helmets) | 2-3 h |
| 3 | The PC tool (checks, copy, unpack, Oregon pick, size report) and its README section | 3-4 h |
| 4 | A console run package (`run-revamped`), with the census keys' memory lines and the pipeline count | 1 h, then the user's run |
| 5 | Fixes the runs show: a package the content manager rejects, a video, memory, new pipelines (seeded pipeline list) | 0-2 days, depending on what turns up |

In total: about a day of work if Revamped loads as the PC port suggests it will, and up to three days if step 5 finds
real problems. An on-console installer instead of the PC tool would add 2-4 days.
