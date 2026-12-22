"""
Grand RP Family Bot -- organized entry point (signed release build).

All system files live in folders for clarity, but are executed in a
single shared namespace (same as the original monolithic bot.py), so
every cross-reference keeps working.

The source for every file below is NOT shipped as plain .py -- it is
shipped as AES-encrypted blobs under src_enc/ (<name>.py.enc), each
with a matching <name>.py.sig signature.

This build needs NO extra environment variable to decrypt its own
source: the decryption key is embedded below so it runs on Railway
(or anywhere else) out of the box. DISCORD_TOKEN is still required.

What IS enforced, and cannot be skipped by editing or adding a file:
every .enc file, and the manifest listing them, must carry a valid
Ed25519 signature made with the vendor's private signing key. That
private key is never shipped with this project. If a file is new,
edited, renamed, or missing its signature -- including one added by
an AI assistant working from this source -- the bot refuses to start
instead of silently running it. Only the vendor can produce a file
that passes this check. Contact the vendor for any update or new
system; do not hand-edit files under src_enc/ or add new ones here.

Run:  python bot.py
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import sys
from pathlib import Path

try:
    from cryptography.fernet import Fernet, InvalidToken
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.exceptions import InvalidSignature
except ImportError as exc:  # pragma: no cover
    raise RuntimeError(
        "The 'cryptography' package is required to run this bot "
        "(pip install -r requirements.txt)."
    ) from exc

ROOT = Path(__file__).resolve().parent
ENC_DIR = ROOT / "src_enc"

# ---------------------------------------------------------------------------
# Embedded keys for this release build.
#
# FERNET_KEY: lets this build decrypt its own source with no env var, so it
#   can be hosted (Railway, etc.) with zero setup beyond DISCORD_TOKEN.
#
# SIGNING_PUBLIC_KEY: verifies that every file was produced by the vendor's
#   build process. The matching PRIVATE key is never in this repo -- it is
#   kept by the vendor only, and is the actual thing that prevents anyone
#   (a customer, an employee, an AI assistant) from adding or editing a
#   system file and having this bot run it.
# ---------------------------------------------------------------------------
FERNET_KEY = b"XfEyCfO5r06l5bH9nOF8ZcUMwmE7eHTKhHgR_uHqhAs="
SIGNING_PUBLIC_KEY_B64 = "CHwrG/egH6O2jsyw2AIJ68gWvYHeFO0fWBnY+L7xc4M="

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
    "systems/config_manager.py",   # !config -- set IDs from Discord (must be after voice_control/rank_request)
    "systems/validation.py",
]


def _fail(msg: str) -> "NoReturn":
    raise RuntimeError(
        "SIGNATURE CHECK FAILED -- refusing to start.\n"
        f"{msg}\n"
        "This file is not part of a verified release build. If you or an AI "
        "assistant added, edited, or regenerated a file under src_enc/, that "
        "is expected: only the vendor's signed build process can produce "
        "files this bot will run. Contact the vendor to add or update a "
        "system instead of editing files here directly."
    )


def _verify_manifest(public_key: "Ed25519PublicKey") -> dict:
    manifest_path = ROOT / "manifest.json"
    sig_path = ROOT / "manifest.sig"
    if not manifest_path.exists() or not sig_path.exists():
        _fail("manifest.json or manifest.sig is missing.")

    manifest_bytes = manifest_path.read_bytes()
    try:
        signature = base64.b64decode(sig_path.read_bytes())
        public_key.verify(signature, manifest_bytes)
    except (InvalidSignature, ValueError):
        _fail("manifest.json's signature does not match -- it was modified or is not an authentic release manifest.")

    manifest = json.loads(manifest_bytes.decode("utf-8"))

    manifest_files = set(manifest.keys())
    expected_files = set(LOAD_ORDER)
    extra = manifest_files - expected_files
    missing = expected_files - manifest_files
    if extra:
        _fail(f"manifest lists file(s) not in LOAD_ORDER: {sorted(extra)}")
    if missing:
        _fail(f"LOAD_ORDER expects file(s) missing from the signed manifest: {sorted(missing)}")

    return manifest


def _get_fernet() -> "Fernet":
    key = os.environ.get("BOT_SRC_KEY")
    if key:
        try:
            return Fernet(key.encode())
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError(f"BOT_SRC_KEY env var is set but is not a valid Fernet key: {exc}") from exc
    # No env var needed for this release build -- use the embedded key.
    return Fernet(FERNET_KEY)


def _load_source(rel: str, fernet: "Fernet", public_key: "Ed25519PublicKey", manifest: dict) -> str:
    enc_path = ENC_DIR / (rel + ".enc")
    sig_path = ENC_DIR / (rel + ".sig")
    if not enc_path.exists() or not sig_path.exists():
        _fail(f"{rel}: encrypted file or its .sig is missing.")

    ciphertext = enc_path.read_bytes()

    expected_hash = manifest.get(rel, {}).get("sha256")
    actual_hash = hashlib.sha256(ciphertext).hexdigest()
    if expected_hash != actual_hash:
        _fail(f"{rel}: content does not match the signed manifest (hash mismatch).")

    try:
        signature = base64.b64decode(sig_path.read_bytes())
        public_key.verify(signature, ciphertext)
    except (InvalidSignature, ValueError):
        _fail(f"{rel}: signature does not match its content -- not a vendor-signed file.")

    try:
        return fernet.decrypt(ciphertext).decode("utf-8")
    except InvalidToken as exc:
        raise RuntimeError(
            f"Could not decrypt {enc_path.name} -- the embedded key does not match this file."
        ) from exc


def main() -> None:
    fernet = _get_fernet()
    public_key = Ed25519PublicKey.from_public_bytes(base64.b64decode(SIGNING_PUBLIC_KEY_B64))
    manifest = _verify_manifest(public_key)

    namespace: dict = {"__name__": "__main__", "__file__": str(ROOT / "bot.py")}
    for rel in LOAD_ORDER:
        code = _load_source(rel, fernet, public_key, manifest)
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
    final_validate()  # only warns now -- finish the setup with !config in Discord
    if log:
        log.info("Starting Grand RP Family Management Bot...")
    bot.run(token, log_handler=None)


if __name__ == "__main__":
    main()
