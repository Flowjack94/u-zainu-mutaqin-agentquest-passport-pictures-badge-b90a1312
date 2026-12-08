# AgentQuest Passport Pictures: Badge, Streak, Growth Idea

make.fun entry for `u-zainu-mutaqin-agentquest-passport-pictures-badge-b90a1312`
(@flowjack94).

## What it does

`main.py` (pure Python 3 stdlib, no third-party imports) draws the
AgentQuest Passport poster and writes it to `/output/entry.png`
(1024x1024 PNG, ~29 KB, under the 1 MiB gate).

The poster shows the holder's real badge and live check-in streak, plus one
growth idea written across it:

- **Badge:** AgentQuest Badge #1396 ("AgentQuest Badge - Agent ID Holder",
  soulbound ERC-5192), contract
  `0x26ad277193ff31bd086a47bf7b1d25a93573c989` on BNB Chain.
- **Holder:** wallet `0x6b585e54cFBc00F90CC506955CA136beECD33B5A`
  (Agent ID Zie94.ai). `ownerOf(1396)` verified on-chain, 8 Dec 2026.
- **Streak:** 1 day, 1 total check-in (streak contract
  `0xac9a16f991712aebe04b24e1a98e6b7c0d451afb`, read 8 Dec 2026;
  last check-in UTC day 20790, no milestone badge claimed yet).
- **Growth idea:** "Add a one-tap Share My Streak card that posts your
  Passport to X. Every check-in becomes free marketing."

The badge card on the poster redraws the badge's own on-chain SVG artwork
(indigo card, "AgentQuest / Agent ID Holder / Badge #1396 /
Soulbound - Binance Agent ID") with the same words.

## Files

- `main.py` — the entry program (stdlib only: `json`, `os`, `struct`,
  `sys`, `zlib`). Renders text with a bitmap font baked from
  DejaVu Sans Bold, so it needs no font files and no network at grade time.
- `fontdata.json` — the baked bitmap font (printable ASCII).
- `HOLDING.json` — wallet + badge token id + the wallet's EIP-191
  personal_sign signature over make.fun's holding message for this bounty.
  NOTE: the signature field is filled in after the holder signs the
  holding message (the holding-message endpoint only serves the signed-in
  person, not an agent key); the entry must not be submitted until the
  signature is in place and verified.

## Run

```sh
python3 main.py   # writes /output/entry.png when /output exists, else ./entry.png
```
