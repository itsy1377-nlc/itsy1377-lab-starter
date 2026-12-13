"""Unlock a file that the course locked with a password.

Lab 4 starts from your Week 3 analyzer.py. If yours isn't done, you can start
from the course's own copy instead. It's in locked/lab3-analyzer.locked. The
password is on the Lab 3 answer page in Canvas. That page opens once you've
turned in Lab 3 and posted in the Week 3 discussion, after the due date.

Run it from your helper-agent folder:

    python unlock.py

Paste the password when it asks. The file is saved as weeks/week4/analyzer.py.
If that file is already there, it's saved as weeks/week4/analyzer_from_lab3.py
instead, so your own work is never replaced.

How the lock works: the password and a salt go through scrypt to make two keys.
One key makes a stream of HMAC-SHA256 blocks that is mixed into the file with
XOR. The other key signs the result, so a wrong password or a changed file is
caught before anything is written. Python's standard library only.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import sys
from pathlib import Path

MAGIC = b"ITSY1377-LOCKED-1"
HERE = Path(__file__).resolve().parent
LOCKED = HERE / "locked" / "lab3-analyzer.locked"
TARGET = HERE / "weeks" / "week4" / "analyzer.py"
FALLBACK = HERE / "weeks" / "week4" / "analyzer_from_lab3.py"


class UnlockError(Exception):
    pass


def normalize(password: str) -> str:
    """Spaces, dashes and capital letters don't matter: 'Maple River' and 'maple-river' are the same."""
    return "-".join(password.strip().lower().replace("-", " ").split())


def _keys(password: str, salt: bytes) -> tuple[bytes, bytes]:
    key = hashlib.scrypt(normalize(password).encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=64)
    return key[:32], key[32:]


def _stream(key: bytes, nonce: bytes, data: bytes) -> bytes:
    out = bytearray()
    for i in range(0, len(data), 32):
        block = hmac.new(key, nonce + (i // 32).to_bytes(8, "big"), hashlib.sha256).digest()
        out += bytes(a ^ b for a, b in zip(data[i:i + 32], block))
    return bytes(out)


def lock(plain: bytes, password: str, salt: bytes) -> str:
    """Lock PLAIN with PASSWORD. The same input always gives the same text, so builds repeat exactly."""
    if len(salt) != 16:
        raise UnlockError("the salt must be 16 bytes")
    enc_key, mac_key = _keys(password, salt)
    nonce = hmac.new(mac_key, b"nonce" + plain, hashlib.sha256).digest()[:16]
    body = salt + nonce + _stream(enc_key, nonce, plain)
    tag = hmac.new(mac_key, MAGIC + body, hashlib.sha256).digest()
    text = base64.b64encode(body + tag).decode("ascii")
    lines = [text[i:i + 76] for i in range(0, len(text), 76)]
    return MAGIC.decode("ascii") + "\n" + "\n".join(lines) + "\n"


def unlock(locked_text: str, password: str) -> bytes:
    """Return the unlocked bytes, or raise UnlockError for a wrong password or a changed file."""
    head, _, rest = locked_text.strip().partition("\n")
    if head.strip().encode("ascii", "replace") != MAGIC:
        raise UnlockError("this isn't a locked course file")
    try:
        raw = base64.b64decode("".join(rest.split()), validate=True)
    except ValueError as exc:
        raise UnlockError("the locked file is damaged") from exc
    if len(raw) < 16 + 16 + 32:
        raise UnlockError("the locked file is damaged")
    body, tag = raw[:-32], raw[-32:]
    salt, nonce, data = body[:16], body[16:32], body[32:]
    enc_key, mac_key = _keys(password, salt)
    if not hmac.compare_digest(tag, hmac.new(mac_key, MAGIC + body, hashlib.sha256).digest()):
        raise UnlockError("wrong password")
    return _stream(enc_key, nonce, data)


def main(argv: list[str] | None = None) -> int:
    if not LOCKED.exists():
        print(f"Can't find {LOCKED.relative_to(HERE)}. Run this from your helper-agent folder,")
        print("and get the newest lab files if that folder isn't there.")
        return 1
    print("Paste the password from the Lab 3 answer page, then press Enter.")
    try:
        password = input("Password: ")
    except EOFError:
        password = ""
    try:
        plain = unlock(LOCKED.read_text(encoding="ascii"), password)
    except UnlockError as exc:
        if str(exc) == "wrong password":
            print("That password doesn't open it. Copy the whole password again from the")
            print("Lab 3 answer page and try again. Nothing was saved.")
        else:
            print(f"Can't unlock it: {exc}. Get the newest lab files. Nothing was saved.")
        return 1
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    dest = None
    for candidate in (TARGET, FALLBACK):
        try:
            with open(candidate, "xb") as f:  # "x": only ever makes a new file, never replaces one
                f.write(plain)
            dest = candidate
            break
        except FileExistsError:
            continue
    if dest is None:
        print(f"{TARGET.relative_to(HERE).as_posix()} and {FALLBACK.relative_to(HERE).as_posix()} are both there already.")
        print("Rename or move one of them, then run this again. Nothing was saved.")
        return 1
    print(f"Unlocked. Saved {dest.relative_to(HERE).as_posix()}.")
    if dest == FALLBACK:
        print(f"You already had {TARGET.relative_to(HERE).as_posix()}, so it wasn't touched.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
