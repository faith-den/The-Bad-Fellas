"""
Grand RP Family Bot — organized entry point.

All system files live in folders for clarity, but are executed in a
single shared namespace (same as the original monolithic bot.py),
so every cross-reference keeps working.

The source for every file below is NOT shipped as plain .py — it is
shipped as AES-encrypted blobs under src_enc/ (see <name>.py.enc).
Each one is decrypted in memory, right before compile()+exec(), the
same way the plaintext loader used to read the file directly. Nothing
is ever written to disk in decrypted form.

Requires the BOT_SRC_KEY environment variable (a Fernet key) to be
set wherever this bot actually runs — set it in Railway's dashboard
(Variables tab) or your host's env vars. It is never stored in this
project.

Run:  python bot.py
"""
from __future__ import annotations

import os
from pathlib import Path

try:
    from cryptography.fernet import Fernet, InvalidToken
except ImportError as exc:  # pragma: no cover
    raise RuntimeError(
        "The 'cryptography' package is required to run this bot "
        "(pip install -r requirements.txt)."
    ) from exc

ROOT = Path(__file__).resolve().parent
ENC_DIR = ROOT / "src_enc"


def _get_fernet() -> "Fernet":
    key = os.environ.get("BOT_SRC_KEY")
    if not key:
        raise RuntimeError(
            "BOT_SRC_KEY is not set. This bot's source is encrypted at rest; "
            "set the BOT_SRC_KEY environment variable before running it."
        )
    try:
        return Fernet(key.encode())
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(f"BOT_SRC_KEY is not a valid Fernet key: {exc}") from exc


def _load_source(rel: str, fernet: "Fernet") -> str:
    enc_path = ENC_DIR / (rel + ".enc")
    ciphertext = enc_path.read_bytes()
    try:
        return fernet.decrypt(ciphertext).decode("utf-8")
    except InvalidToken as exc:
        raise RuntimeError(
            f"Could not decrypt {enc_path.name} — BOT_SRC_KEY is wrong for this build."
        ) from exc


# Files are executed in order into one shared namespace (like the original single file).
LOAD_ORDER = [
    "config/settings.py",
    "core/theme.py",
    "core/utils.py",
    "core/database.py",
    "core/bot_class.py",
    "systems/db_maintenance.py",
    "systems/rp_list.py",
    "systems/rp_proof.py",       # !rproof / !rpbonus / !rpanel
    "systems/registration.py",
    "systems/informal_extras.py",   # auto-register, staff add/remove replies, Select Map
    "systems/role_request.py",
    "systems/punishment.py",
    "systems/rank_request.py",
    "systems/complaints.py",
    "systems/jailer.py",
    "systems/pov_requests.py",
    "systems/system_control.py",
    "systems/events_system.py",
    "systems/voice_control.py",
    "systems/startup.py",
    "systems/data_setup.py",
    "systems/control_commands.py",
    "systems/general.py",
    "systems/security.py",
    "systems/lol.py",
    "systems/blacklist_tickets.py",
    "systems/error_handler.py",
    "systems/recovery.py",
    "systems/config_manager.py",   # !config — set IDs from Discord (must be after voice_control/rank_request)
    "systems/validation.py"
]

def main() -> None:
    fernet = _get_fernet()
    namespace: dict = {"__name__": "__main__", "__file__": str(ROOT / "bot.py")}
    for rel in LOAD_ORDER:
        code = _load_source(rel, fernet)
        compiled = compile(code, str(ROOT / rel), "exec")
        exec(compiled, namespace)

    # Start (same as original __main__ block)
    final_validate = namespace.get("final_validate_configuration")
    load_saved = namespace.get("load_saved_config")
    bot = namespace.get("bot")
    token = namespace.get("TOKEN")
    log = namespace.get("log")

    if final_validate is None or load_saved is None or bot is None:
        raise RuntimeError("Bot failed to load correctly (missing bot/validate/config loader).")
    if not token:
        raise RuntimeError("DISCORD_TOKEN is not set. It is the only environment variable you need.")

    # Values saved with !config (database) override environment variables.
    load_saved()
    final_validate()  # only warns now — finish the setup with !config in Discord
    if log:
        log.info("Starting Grand RP Family Management Bot...")
    bot.run(token, log_handler=None)


if __name__ == "__main__":
    main()
