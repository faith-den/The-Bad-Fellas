# Grand RP Family Bot (Signed Release Build)

This is a signed release of the bot. It runs on Railway (or anywhere) with
only one environment variable: `DISCORD_TOKEN`. No `BOT_SRC_KEY` is needed —
the source-decryption key is already embedded in `bot.py`.

## Important: this build will NOT run modified or added files

Every file under `src_enc/` ships with a `.sig` signature, and `manifest.json`
is itself signed (`manifest.sig`). `bot.py` verifies all of this before it
will load and run anything. This means:

- You (or an AI assistant working from this code) can still **read** the
  decrypted source if you really want to — the decryption key has to be
  present for Railway to run it.
- But you **cannot add a new system, or edit an existing one**, and have
  this bot actually run it. Any file that wasn't produced by the vendor's
  signed build process will make the bot refuse to start, with a clear
  error explaining why.
- To add a feature or get an update, contact the vendor — they re-sign the
  release with a private key that is never shipped in this project.

## saved_config.json

A blank template is included at `systems/saved_config.json`, with every key
the bot understands, all empty except `ALT_ACCOUNT_MAX_DAYS`. You can either
fill it in with real IDs by hand, or ignore it and set everything from inside
Discord with `!config set ...` instead — both work, and `!config export` will
regenerate this file for you later from whatever is saved in the database.

Note: because this is a split, multi-file build (not the old single-file
bot.py), this file must stay at `systems/saved_config.json`, not next to
`bot.py` at the top level — that's where the bot's own code actually looks
for it.

## Setup

```bash
pip install -r requirements.txt
# Set DISCORD_TOKEN as an environment variable
python bot.py
```

Then finish setup from inside Discord with `!config` (see in-bot help: `!help`).

## Structure

```
bot.py                # Entry point — embeds the decrypt key + verifies signatures
manifest.json / .sig  # Signed list of every file this build is allowed to run
src_enc/              # Encrypted + signed system files (config/, core/, systems/)
events/, maps/        # Static assets
requirements.txt, Procfile, railway.json
```

Do not hand-edit anything under `src_enc/`, `manifest.json`, or `manifest.sig` —
any change invalidates its signature and the bot will refuse to start.

## Informal priority

Set `INFORMAL_PRIORITY_ROLE_ID` with `!config set` (optional — leave unset to
disable). Members with this role always get a main-list slot: if the main
list is full, the bot automatically moves the last non-priority main-list
member to the front of the waiting list and puts the priority member in
their place. This is checked whenever someone registers, auto-registers, is
added/removed by staff, or cancels, plus a periodic safety check.

## Rank names

Ranks 1–10 are now: Seeker, Shooter, Bloodsworn, Veteran, Turfer, Turf
Leader, The OG, The Kingmaker, Right Hand, The Sovereign. Set each rank's
Discord role with `!config set RANK_<n>_ROLE_ID`. Members can self-request
ranks **1–6 only** via the Rank Request panel; ranks 7–10 are staff-assigned
only (give the role directly, or approve a role request created manually).
