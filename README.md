# Torn Arsonist's Ledger (PDA)

A TornPDA-compatible build of **Torn Arsonist's Ledger** by Yukio [906148]
([Greasy Fork #580005](https://greasyfork.org/en/scripts/580005-torn-arsonist-s-ledger), MIT).
All the arson features are Yukio's work. This build only makes it run in TornPDA.

## Install

**TornPDA:** Settings → Advanced browser settings → Manage scripts → **+**. If your PDA
version can add a script from a link, use this one:

    https://raw.githubusercontent.com/godzirrarawr/arsonists-ledger-pda/main/arsonists-ledger-pda.user.js

Otherwise open that link, copy everything and paste it in. Reload the arson page afterwards.

**Tampermonkey / Violentmonkey:** open the link above and install. Updates come from this repo.

## Diagnostic banner

For debugging in PDA, set `DIAG = True` in `build.py` and rebuild. A bar at the bottom of the
screen then shows whether the script is running, whether it sees and recognises the arson
cards, and any errors. It's off in the published build.

## What's different from the original

- **TornPDA:** settings use the page's storage, and web requests (scenario list, recipe
  submissions) go through PDA's `PDA_httpGet` / `PDA_httpPost`.
- **Double loading:** if PDA injects the script twice, only one copy runs.
- **Touch tooltips:** every touch-screen device gets tap-to-show tooltips, not only iOS.
- **Slow-loading cards:** a card whose scenario name appears after the card is still
  coloured. The original skipped it.
- **Own name and update links:** it won't be overwritten by the Greasy Fork version.

## Building

`build.py` makes `arsonists-ledger-pda.user.js` from the upstream file in `upstream/`:

    python3 build.py "upstream/Torn Arsonist's Ledger 1.2.19.user.js"

For a new upstream version, save it in `upstream/`, bump `PDA_REV` and rebuild.
