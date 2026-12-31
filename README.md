# GBMirroring

**Stream Pokémon Emerald from an unmodified GBA SP to a local web browser through a Raspberry Pi Pico and the Link port.**

[English](#english) · [Italiano](README.it.md) · [Quick start](docs/QUICKSTART.en.md) · [How it works](docs/ARCHITECTURE.md) · [Test evidence](test-results/software-v0.13.0/summary.json)

## English

GBMirroring is an experimental hardware/software project for displaying gameplay from a real Game Boy Advance cartridge on a PC. The game runs on the handheld; a small resident program exports graphics state through the Link cable, and the PC reconstructs the image for a local browser and OBS.

**Concept and project direction: hacke & Lain. Development of GBMirroring was carried out entirely with AI, using GPT 6 Astra.** Hardware assembly, testing, feedback and project decisions are human contributions. Third-party code and hardware designs remain credited to their original authors; the AI-development statement does not claim authorship of those projects.

This early release shares working code, ready-to-run tools and measured limitations. **Version 0.13.0 streams queued graphics in the time the game spends waiting for VBlank, never holds off the game's interrupts and fixes a block-hash weakness that left stale tiles in menus; it has been verified only with an emulated game and the real resident code, not yet on a physical console.** A 0.12.x hardware test showed smooth walking but glitches in menus and a frozen image during battles.

Package **0.18.0** adds **sound** to the page (produced by the PC's copy of the game; not yet heard with a physical console). Resident and Pico firmware are those of 0.17.0. Package **0.17.0** changed the method. The console no longer sends graphics: it sends what enters the game each frame (keys, random generator, clock) and rolling hashes of its memory. The PC runs its own copy of **your** cartridge in step with the console, draws the full picture, raster effects included, and replaces any memory page whose hash differs with the console's bytes. Resident **0.17.0** is the default; the stable resident **0.13.0** (S) and **0.16.0** (P) stay selectable. It needs Pico firmware **0.8.1**. **On a physical GBA SP (2026-12-30) it streamed 58 minutes without a missing frame at 59.73 frames/s.**

The previous package, **0.16.0**, carried resident **0.16.0** (default) and the stable resident **0.13.0** (choice S at start), with Pico firmware **0.8.1**. Resident 0.16.0 announces blocks by hash so the PC can take them from graphics it has already seen or from its own cartridge image, lets the PC compute palette fades, and sends inside the game's waits after a door without delaying it. Project-owned code is [GPL-3.0](LICENSE); see [third-party notices](THIRD_PARTY.md) for dependencies and source access.

## What works today

- Real-cartridge streaming has been tested on **GBA SP + original Italian Pokémon Emerald, BPEI revision 0**.
- An **RP2040 Raspberry Pi Pico** adapter handles both multiboot and streaming with one installed firmware. No firmware swap is needed during a session.
- A portable Windows x64 application opens a local web viewer. OBS can capture the clean browser view.
- Graphics updates use a cache, deltas, integrity checks and automatic recovery. Copies the game takes from its own ROM are replayed by the PC from a local image of your cartridge, created once by the GBA (about three minutes, first run only).
- Gameplay and audio on the handheld remained fluid in recent user hardware tests. This does not imply that the browser has the same frame rate.

The public documentation is English-first, with an Italian counterpart. Some historical development notes and existing command-line prompts are still in Italian; the English quick start explains the prompts used by the current launcher.

## Supported setup

| Component | Current target |
|---|---|
| Handheld | GBA SP; wider GBA compatibility is not certified |
| Cartridge | Original Italian Pokémon Emerald, BPEI rev. 0 |
| Adapter | RP2040 Pico on the [agtbaskara Link adapter design](https://github.com/agtbaskara/game-boy-pico-link-board) |
| Cable | Tested GBA Link cable with hub, smaller plug at adapter, larger plug at GBA; GBA selector position |
| PC | Windows 10/11 x64, USB data connection, web browser |
| Software | Emerald resident 0.17.0 (0.13.0 and 0.16.0 selectable), unified Pico firmware 0.8.1 |

No internal console modification is required. The current Italian cartridge profile contains revision-specific addresses and a cartridge check. Other Emerald languages, FireRed/LeafGreen, GB/GBC games and arbitrary cartridges are **not supported by this release**. Do not assume another adapter or cable has the same signal routing.

## Quick start

1. Download the complete repository ZIP from **Code → Download ZIP**, then extract it into a writable folder. Do not run a BAT from inside the ZIP.
2. If your adapter does not already use our unified 0.8.1 firmware, hold the Pico's BOOTSEL button while connecting USB and copy `dist/gbmirroring-unified-v0.8.1.uf2` to its drive (resident 0.17.0 requires 0.8.1; with 0.7.0 choose the stable resident, S). This is a one-time step for this release.
3. **First run only:** start the GBA without a cartridge, run **`14-AVVIA-SMERALDO.bat`**, press **Enter**, insert your Italian Emerald when asked and press **A** (not START). The GBA copies the cartridge to `runtime/cache/` on the PC in about three minutes. Restart the GBA when the PC says the cache was saved.
4. Start the GBA without a cartridge. Run **`14-AVVIA-SMERALDO.bat`** and press **Enter** to load the resident via multiboot.
5. When the handheld requests it, insert your Italian Emerald cartridge, press **START**, and enter your game.
6. Once the PC says **PRONTO** (ready), press **SELECT + L + R** on the GBA. The game pauses once for one to two seconds while the PC aligns its copy. The viewer opens at **http://127.0.0.1:8765**. Leave the BAT running.

The package contains the portable Python runtime, USB libraries, renderer and compiled homebrew/UF2 files. Users do not need to compile, provide a game ROM to the PC, or install the private development folder.

For OBS, use a Browser Source at **http://127.0.0.1:8765/?clean=1**, sized 240 × 160 or an integer multiple. The browser buffers 120 ms, about 210 ms with sound. Press **Attiva audio** in the page to hear the game; in OBS it starts by itself (`&audio=0` turns it off). Turn the console's volume down, or you will hear it twice.

[Full setup, recovery and test instructions →](docs/QUICKSTART.en.md)

## How it works

```mermaid
flowchart LR
    A[PC multiboot loader] --> B[Pico: boot mode]
    B --> C[GBA resident in RAM]
    C --> D[Real cartridge gameplay]
    D --> E[Graphics registers, palette, OAM and VRAM updates]
    E --> F[Link GPIO protocol]
    F --> G[Pico: receive mode]
    G --> H[USB CDC to PC]
    H --> I[Verified graphics cache and mGBA-based renderer]
    I --> J[Local browser / OBS]
```

The Link port does not expose a raw LCD video signal. Our resident observes graphics activity in the running game and sends changes to the PC. The host renderer uses those graphics resources to draw the image; it does not run a second copy of the game from a commercial ROM.

The resident sends one packet per game frame (registers, palette, OAM, ROM replays and a small slice of VRAM) and, while Emerald spins in its WaitForVBlank loop, bulk packets with the remaining changed blocks. It works with the game's interrupts enabled, so audio sync, scanline effects and battle transitions are never delayed, and it steps back when the game is busy (saving, loading). After a scene change the PC keeps the last complete image until every block is verified, instead of mixing old and new tiles. Map scrolling is sent as a single column pair (or row pair) per layer, and ROM-sourced copies as five-word references confirmed word by word on the GBA. The Pico remains compatible because it transports the packet stream without needing to understand it.

See [architecture and source map](docs/ARCHITECTURE.md) for the memory budget, protocol and current limitations.

## Performance: measurements, not promises

All 0.13.0 numbers below come from the real resident code: the stream co-simulation (emulated game, resident in an ARM emulator with a cycle model, PC receiver) and the resident injected into the emulated game (mGBA timing). They are not physical measurements.

| Evidence | Result | What it means |
|---|---|---|
| 0.10.0 physical session | 20.16 received frames/s average, with severe outdoor walking stalls | Real Link capture; the average hides bad intervals |
| 0.13.0, co-simulated standing / running / vertical walking | 60 stream frames per 60 game frames; 250 / 250, 299 / 299 and 298 / 299 frames pixel-identical to the emulated frame | Walking scenes are exact in the model |
| 0.13.0, co-simulated menus (start menu, Pokedex) | 497 / 497 published frames identical (0.12: 315 / 533); held image during scene changes up to about 0.9 s | The stale-tile glitches are gone in the model |
| 0.13.0, co-simulated wild battle / Pokemon Center | battle 59.1 frames per 60, 672 / 690 identical (0.12.0: 104 / 644); Center 741 / 769 identical | Battles stream instead of freezing |
| 0.13.0 injected into the emulated game | walking: 598 / 600 main-loop iterations as without the resident, 600 ticks per 600 VBlanks; battle transition reaches the battle; save identical except the play-time clock | Game pace and save preserved in emulation; audio not measured |
| 0.13.0, physical | recorded in the hardware journal (2026-09-30 onwards): smooth walking, 1.6-1.9 s to show a building after a door | Baseline of the stable line |
| 0.16.0, resident inside the emulated game (`emu_stream_bench.py`; 0.13.0 gives 100 frames for the Pokemon Center door, the console logs 98-111) | frames from scene change to a whole image, 0.13.0 -> 0.16.0 first visit / later visits: Center entry 100 -> 62 / 58, exit 105 -> 56 / 48, Pokedex open 70 -> 50 / 44, close 81 -> 44 / 41, wild battle start 61 -> 45 / 43; scene steps of the game in the same frames as without the resident | Scene changes take about half the time; the game is not slowed in emulation |
| 0.16.0, physical (2026-10-12) | 1996 ticks received, 56% with blocks still pending, no packet errors; data stopped during a battle | Sending graphics cannot keep up with battles |
| 0.17.0, resident inside the emulated game against the PC receiver (`replica_bench.py`) | no missing picture in any run; pictures with any different pixel: battle 1 / 1413, surf 1 / 1395, battle transition 38 / 1368, random play 1-138 / about 3900; first alignment 82-126 frames | Moves and raster effects are drawn whole; both sides are the same emulator |
| 0.18.0, sound of the PC against the emulated console | 23 runs, median level difference at most 1.6 dB per band; replaying the real arrival times of a 58-minute console session, no interruption | [Summary](test-results/software-v0.18.0/summary.json). Not yet heard with a physical console |
| 0.17.0, physical (2026-12-30) | two sessions, 4.5 and 58 minutes: 223,172 frames received, none missing, 59.73 per second, one alignment per session; the user: "works wonderfully" | [Summary](test-results/hardware-v0.17.0/summary.json). Full console rate over the real cable; pictures are not compared pixel by pixel on hardware |

Physical results from 0.11.0 or earlier do not apply. Refresh rate of the browser, stream frames and GBA gameplay are separate measurements; interpolated or repeated frames are never counted as new stream frames.

[Hardware journal (Italian)](docs/VALIDAZIONE-HARDWARE.md) · [Selected software results](test-results/software-v0.17.0/summary.json) · [Current limitations / roadmap](docs/ARCHITECTURE.md#roadmap)

## Project background and credits

The work grew from hacke and Lain's experiments with Link adapters, online connectivity and a separate Emerald cooperative-play project. A future repository integration is planned. **The cooperative-play software is not bundled or advertised as implemented by GBMirroring today.**

We build on community work, including:

- [agtbaskara/game-boy-pico-link-board](https://github.com/agtbaskara/game-boy-pico-link-board): adapter hardware design.
- [Celio-Link](https://github.com/Celio-Link): Link transport, multiboot background and the source of the adapted multiplayer PIO sequence.
- The project's supplied `mb_multi.py` and `usb_link.py` modules: preserved with their authorship, used with the contributors' permission.
- [pret/pokeemerald](https://github.com/pret/pokeemerald): understanding game structures and graphics updates.
- [mGBA](https://github.com/mgba-emu/mgba): graphics rendering and local development validation.
- Raspberry Pi Pico SDK, TinyUSB, Python, PyUSB, libusb and their contributors.

See [THIRD_PARTY.md](THIRD_PARTY.md) for attribution and distribution status. No commercial game ROMs or saves are included. Pokémon and Nintendo names identify compatibility; this is an independent project without affiliation or endorsement. Publication documents this project's work and history, not a claim of exclusive invention or priority over other projects.

## Repository guide

| Path | Purpose |
|---|---|
| `firmware/emerald-stream/` | Current cartridge resident and multiboot loader sources (`emerald-columns` is the 0.11.0 baseline) |
| `firmware/unified/` | Pico boot + streaming firmware |
| `tools/` | Launcher, protocol, viewer, builders and tests |
| `native/renderer/` | Renderer bridge and corresponding mGBA source archive |
| `runtime/` | Portable Windows dependencies and their notices |
| `dist/` | Versioned binaries and verification manifests |
| `test-results/` | Selected, reviewed test evidence |
| `docs/` | Setup, architecture and development records |

To help: report the version, adapter/cable, cartridge language/revision and the scene that fails. Review reports before uploading: raw logs may contain local paths or device identifiers. Never attach a commercial ROM or save. See [CONTRIBUTING.md](CONTRIBUTING.md).
