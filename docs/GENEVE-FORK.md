# Forking TXA for the Myarc Geneve 9640

Written for the checkpoint of 30 November 2026, from TXA 1.0.2, as the
starting point of a fork in a new session. It says what carries over
unchanged, what is the TI's, and the decisions to settle first. Check
every Geneve fact here against GenREF and the `geneve-9640-dev` skill
before relying on it; nothing in this repository has run on a Geneve.

## Why a port is needed at all

The TI engine cannot run on a Geneve, even in its TI-99/4A (GPL) mode:
it requires an F18A and a SAMS card at start-up and stops without them
("TXA NEEDS AN F18A OR PICO9918", "TXA needs SAMS: 512K or more."). The
Geneve has neither: it has a TMS9995 CPU, a V9938 video chip and its own
memory mapper, and runs MDOS. So the fork is a new engine for the same
story format, which is what TXA was designed for (`docs/ENGINE-GUIDE.md`,
the portability rules).

## What carries over unchanged

- **The story format and the instruction set** (`tools/txc/opcodes.py`,
  the single definition; `docs/TECHNICAL-REFERENCE.md`). A story compiled
  for the TI is the same file for the Geneve: no machine detail is in it.
- **The language, the compiler and the standard library** (`tools/txc/`,
  `lib/`), parser included: they are TXA code inside the story.
- **The reference VM** (`tools/txc/txvm.py`): the definition of correct
  behavior. A Geneve engine is right when it prints the same transcript
  (`docs/ENGINE-GUIDE.md`, "Proving an engine correct"; the corpus in
  `tests/txa/`, Lamplight and its walkthrough, the Tutorial's chapters).
- **The save file format**: a game saved on a TI should restore on a
  Geneve and the reverse.
- **The music data**: the Geneve's sound chip is of the TMS9919 family, so
  TXA music notation and the player's per-tick states should carry over;
  only how the player is clocked changes.

## What is the TI's (the engine in `src/`)

| Area | TI files | On the Geneve |
| --- | --- | --- |
| CPU | TMS9900 code throughout | the TMS9995 runs TMS9900 code; timing and on-chip RAM differ, and the scratchpad tricks (`src/fast.a99` at `>8320`) need a new home |
| Video | `vdp.a99`, `f18a.a99`, `text80.a99`, `output.a99` | the V9938's 80-column text mode replaces the F18A's; its ports, registers and colors differ |
| Pictures | `picture.a99`, `rle.a99`, `tools/txpics.py` | no bitmap layer over text on the V9938: a design decision (below) |
| Memory | `pager.a99`, `vmmem.a99`, `undo.a99` (SAMS 4K pages, windows A, B, D) | the Geneve's mapper (8K pages); story paging and the undo ring move to it |
| Files | `disk.a99`, `diskrec.a99`, `stload.a99`, `save.a99`, `script.a99`, `tipi.a99` (DSRLNK and PABs) | MDOS file services instead of DSRLNK |
| Keyboard | `keys.a99`, `input.a99`'s scan | the Geneve's keyboard, through MDOS or directly |
| Sound | `sound.a99` | the same chip family; clock the player from the Geneve's frame or timer |
| Start-up | `startup.a99`, `cartldr.a99`, `engine.a99` | an MDOS program, not an E/A 5 or cartridge image |
| Build | `tools/build.py`, `tools/txa_game.py` (E/A 5 files, FinalGROM images) | a Geneve program file and the story files on its disk |

The VM itself (`src/vm.a99`, opcode handlers) is mostly portable logic;
what it touches through `vmmem.a99`, `output.a99` and `input.a99` is not.

## Decisions to settle first

1. **Same story files, unchanged.** Recommended: keep the format exactly,
   so every TXA game (Lamplight, The Ferry House, Prior) runs on both.
   Any Geneve-only capability becomes an optional feature under the
   portability rules, defined for every engine.
2. **Native MDOS engine.** Recommended over anything in GPL mode, which
   would still lack the F18A and SAMS the TI engine needs.
3. **Pictures.** The V9938 cannot show a bitmap over 80-column text the
   way the F18A does. Options: a full-screen picture view on demand (a key
   returns to the text), a split screen by changing modes at a scan line,
   or no pictures at first (rule 2: optional features degrade silently).
   Pictures are converted per platform at build time (rule 3), so the
   V9938's formats belong to the Geneve's build.
4. **The workbench.** Recommended: the engine first, with stories
   compiled on the PC (or on the TI workbench); a workbench under MDOS is
   a later, larger project.
5. **Where the fork lives**: a branch, or a new repository seeded from
   this one (tag `v1.0.2`), with TXA's MIT licence.

## Candidates for the TI side, noted from the SAMS Kernel 1.41.0

Not done in 1.0.2; worth checking in a later TI release:

- **Likely a real bug on 4M boards.** The kernel (1.36.0) finds the SAMS
  card by what it does, not by reading a mapper register back, because the
  4M board's mapper chip has no path that returns a register to the bus.
  TXA's `AMSDET` (`src/pager.a99`) does read a register back, so on that
  board it may report no SAMS and refuse to start. The fix is to port the
  kernel's detection (map a page, write through the window, compare).
- The kernel (1.35.1) found that quitting a disk-started program left the
  F18A in 30-row mode, so the console's title came up wrong. TXA's QUIT
  restores the video for the console (`m4_quit_test`), but a disk-started
  game's quit on real hardware is worth a check.
