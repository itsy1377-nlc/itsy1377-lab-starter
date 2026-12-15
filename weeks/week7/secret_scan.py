"""Find keys in your project before you hand it in or push it. Copper Kettle Dental is made up.

Run it from your helper-agent folder:
    python weeks/week7/secret_scan.py              look in the helper-agent folder
    python weeks/week7/secret_scan.py FOLDER       look in another folder

It looks in every file but .env (that's where keys belong) for 2 things:
  1. the value of each key setting in your .env file or your computer's settings, like LLM_API_KEY
  2. text shaped like a key from a well-known service, like gsk_... or sk-proj-...
It looks at file names, and inside Word files (.docx) and .zip files too. A screenshot's text isn't there,
but pasted text is. It skips .git, .venv, venv, __pycache__, node_modules and out.
A file it can't check (too big, a link, or a .zip it can't open) counts as a hit: fix it or move it out.

For each hit it prints the file, the line and a masked key, like
    weeks/week7/notes.py:12  the value of LLM_API_KEY  gsk_****
It never prints a whole key. It exits with 0 if it finds nothing, or 1 if it finds a key.
You don't need to change this file.
"""
import html
import os
import re
import sys
import zipfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]  # the helper-agent folder
SKIP_FOLDERS = {".git", ".venv", "venv", "__pycache__", "node_modules", "out"}
KEY_WORDS = ("KEY", "TOKEN", "SECRET", "PASSWORD")  # a setting whose name ends in one of these holds a secret
# Made-up values the starter shows on purpose (in .env.example). They aren't secrets.
PUBLIC_VALUES = {"fake-key-0000-replace-me", "fake-practice-key-0000", "practice-key-local"}
SHORTEST = 8  # a shorter value would match too much text to mean anything
BIGGEST_FILE = 20 * 1024 * 1024  # 20 MB: a bigger file is too big to check, so it counts as a hit
MOST_INSIDE = 2000  # most files inside one .docx or .zip
BIGGEST_INSIDE = 100 * 1024 * 1024  # 100 MB unpacked, for all the files inside one .docx or .zip
# Shapes of real keys from well-known services
SHAPES = [
    ("a Groq key", r"gsk_[A-Za-z0-9]{20,}"),
    ("an OpenRouter key", r"sk-or-v1-[A-Za-z0-9]{20,}"),
    ("an OpenAI key", r"sk-(?!or-v1-|ant-)(?:proj-)?[A-Za-z0-9_-]{32,}"),  # not an OpenRouter or Anthropic key
    ("an Anthropic key", r"sk-ant-[A-Za-z0-9_-]{20,}"),
    ("a Google key", r"AIza[0-9A-Za-z_-]{30,}"),
    ("a GitHub token", r"(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}"),
]
EDGE = r"(?<![A-Za-z0-9])"  # a key doesn't start inside a word: "task-..." isn't "sk-...", but "old-gsk_..." is
HIDE_SHAPES = [re.compile(shape) for _, shape in SHAPES]  # to hide a key in a name, match it anywhere
SHAPES = [(what, re.compile(EDGE + "(?:" + shape + ")")) for what, shape in SHAPES]


def mask(value):
    """Show only the first 4 characters of a key."""
    return value[:4] + "****"


def is_secret_name(name):
    return name.upper().endswith(KEY_WORDS)


def read_settings(env_file):
    """Every NAME=value line in a .env file, as (name, value) pairs. A name can be there twice. No file: []."""
    settings = []
    try:
        lines = Path(env_file).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return settings
    for line in lines:
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            name, value = line.split("=", 1)
            settings.append((name.strip(), value.strip().strip('"').strip("'")))
    return settings


def secret_values(folder):
    """{value: setting name} for every key setting in folder/.env (and .env.local and the like) and in this
    computer's settings."""
    found = {}
    pairs = []
    for env_file in env_files(folder):
        pairs += read_settings(env_file)
    for name, value in pairs + list(os.environ.items()):
        value = value.strip()
        if is_secret_name(name) and len(value) >= SHORTEST and value not in PUBLIC_VALUES:
            found.setdefault(value, name)
    return found


def env_files(folder):
    """The .env files at the top of folder (none if the folder can't be read)."""
    try:
        return sorted(path for path in Path(folder).iterdir() if is_env_file(path) and path.is_file())
    except OSError:
        return []


def is_env_file(path):
    """.env, .env.local and copies like .env~ or .env.bak hold keys on purpose. Only .env.example must not,
    so it's checked."""
    name = path.name.lower()
    return name.startswith(".env") and name != ".env.example"


def walk(folder):
    """Every path to look at, skipping the folders above, without going into a skipped folder or a link."""
    for here, folders, files in os.walk(folder):
        folders[:] = sorted(name for name in folders if name not in SKIP_FOLDERS)
        for name in folders + sorted(files):
            yield Path(here) / name


def files_in(folder):
    """Every file to look in (and every link, which can't be checked), but not .env files."""
    for path in walk(folder):
        if path.is_symlink() or (path.is_file() and not is_env_file(path)):
            yield path


def find_in_text(text, secrets):
    """(line number, what, masked key) for each key in text."""
    hits = []
    for number, line in enumerate(text.splitlines(), start=1):
        for value, name in secrets.items():
            if value in line:
                hits.append((number, f"the value of {name}", mask(value)))
        for what, shape in SHAPES:
            for found in shape.finditer(line):
                if found.group(0) not in secrets:
                    hits.append((number, f"text shaped like {what}", mask(found.group(0))))
    return hits


def hide(text, secrets):
    """The text with every key in it masked, so a file name never shows a whole key."""
    for value in secrets:
        text = text.replace(value, mask(value))
    for shape in HIDE_SHAPES:
        text = shape.sub(lambda found: mask(found.group(0)), text)
    return text


def parts_of(path):
    """What to look at in a file, one at a time, as (where, kind, value). kind is "text", "tags" (a file inside a
    .docx or .zip as it's stored, tags and all), "name" (a file name inside a .docx or .zip) or "problem" (a part
    that can't be checked, so it counts as a hit)."""
    if path.is_symlink():
        yield "", "problem", "a link to another file: it can't be checked, and pack_capstone.py won't pack it"
        return
    try:
        if path.stat().st_size > BIGGEST_FILE:
            yield "", "problem", "a file too big to check (over 20 MB)"
            return
        data = path.read_bytes()
    except OSError:
        yield "", "problem", "a file that can't be read"
        return
    if not zipfile.is_zipfile(path):
        if path.suffix.lower() in (".docx", ".zip"):
            yield "", "problem", "a .docx or .zip that can't be opened"
        else:
            yield "", "text", data.decode("utf-8", errors="replace")
        return
    try:
        with zipfile.ZipFile(path) as box:
            inside = [item for item in box.infolist() if not item.is_dir()]
            if len(inside) > MOST_INSIDE or sum(item.file_size for item in inside) > BIGGEST_INSIDE:
                yield "", "problem", "a .docx or .zip too big to check"
                return
            for item in inside:
                yield item.filename, "name", item.filename
                if item.flag_bits & 0x1:
                    yield item.filename, "problem", "a locked file inside a .docx or .zip: it can't be checked"
                    continue
                raw = box.read(item).decode("utf-8", errors="replace")
                # The words you see (tags taken out, so a key split across 2 runs of text joins up) ...
                yield item.filename, "text", html.unescape(re.sub(r"<[^>]+>", "", raw))
                # ... and the whole file as it's stored, since a key can hide inside a tag too: in a link's
                # address or a comment. A key found both ways is shown once.
                yield f"{item.filename} (inside a tag)", "tags", html.unescape(raw)
    except (OSError, EOFError, zlib.error, zipfile.BadZipFile, RuntimeError, ValueError, NotImplementedError):
        yield "", "problem", "a .docx or .zip that can't be opened"


def scan(folder, paths=None):
    """Every key in the folder's files, as (place, line, what, masked key). paths: only these files.
    Line 0 means a file's name, or a file that can't be checked (its masked key is "")."""
    folder = Path(folder)
    secrets = secret_values(folder)
    hits = []
    for env_file in env_files(folder):
        try:
            env_file.read_bytes()
        except OSError:  # its keys can't be known, so a copy of one somewhere else can't be found
            hits.append((hide(env_file.name, secrets), 0, "a .env file that can't be read, so its keys can't be "
                         "looked for", ""))
    for path in (files_in(folder) if paths is None else paths):
        name = path.relative_to(folder).as_posix()
        place = hide(name, secrets)
        for _, what, masked in find_in_text(name, secrets):
            hits.append((place, 0, f"{what}, in the file's name", masked))
        seen = set()  # (what, masked key) already shown for this file, so a "tags" pass adds only new keys
        for where, kind, value in parts_of(path):
            label = place if not where else f"{place} > {hide(where, secrets)}"
            if kind == "problem":
                hits.append((label, 0, value, ""))
            elif kind == "name":
                for _, what, masked in find_in_text(value, secrets):
                    hits.append((label, 0, f"{what}, in a name inside it", masked))
            else:
                for number, what, masked in find_in_text(value, secrets):
                    if kind == "text" or (what, masked) not in seen:
                        hits.append((label, number, what, masked))
                    seen.add((what, masked))
    return hits


def report(hits):
    """The lines to print about the hits."""
    keys = sum(1 for hit in hits if hit[3])
    problems = len(hits) - keys
    if problems:
        lines = [f"Found {keys} key(s) and {problems} file(s) it can't check. Take each key out, then get a new "
                 "key from that service. Move each file it can't check out of the project:"]
    else:
        lines = [f"Found {keys} key(s). Take each one out, then get a new key from that service:"]
    for place, number, what, masked in hits:
        lines.append(f"  {place}:{number}  {what}  {masked}".rstrip())
    return lines


def main(argv):
    folder = Path(argv[0]).resolve() if argv else ROOT
    if not folder.is_dir():
        print(f"Can't find the folder {hide(str(folder), secret_values(folder))}.")
        return 2
    hits = scan(folder)
    if not hits:
        name = hide(folder.name, secret_values(folder))
        print(f"No keys found in {name}. (.env is skipped: that's where keys belong.)")
        return 0
    print("\n".join(report(hits)))
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
