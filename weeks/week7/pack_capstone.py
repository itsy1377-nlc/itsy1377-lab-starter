"""Pack your capstone into one .zip file to hand in. Copper Kettle Dental is made up.

Run it from your helper-agent folder:
    python weeks/week7/pack_capstone.py                       pack this folder into capstone.zip
    python weeks/week7/pack_capstone.py --out my-capstone.zip  pick the file name

It leaves out what a grader must never get, or doesn't need:
  .env, .env.local and copies like .env~ (your keys), .git, .venv, venv, __pycache__, node_modules, out, STOP and .zip files.
  It leaves out videos too, like .mp4 and .mov: in Week 8 you hand in your demo video as its own file.
It packs nothing if the project holds a link (a shortcut to another file), if it's over 25 MB, or if
secret_scan.py finds a key in any file it would pack. It tells you why, and where.
It never changes or deletes a file in your project. You don't need to change this file.
"""
import argparse
import os
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]  # the helper-agent folder
sys.path.insert(0, str(HERE))  # so "import secret_scan" works when this file is run
sys.dont_write_bytecode = True  # no __pycache__ folder: this script changes no file but the .zip

import secret_scan  # noqa: E402

LEAVE_OUT_FILES = {"STOP", ".DS_Store", "Thumbs.db"}
VIDEO_ENDINGS = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm", ".wmv"}  # Week 8 hands the video in on its own
BIGGEST = 25 * 1024 * 1024  # 25 MB: Canvas takes bigger files, but a capstone this big holds something it shouldn't


def look(folder):
    """(files to pack, links found, videos left out). A link is never packed: it could point at a file that's
    left out."""
    files, links, videos = [], [], []
    for path in secret_scan.walk(folder):
        if path.is_symlink():
            links.append(path)
        elif path.is_file() and path.suffix.lower() in VIDEO_ENDINGS:
            videos.append(path)
        elif path.is_file() and not secret_scan.is_env_file(path) and path.name not in LEAVE_OUT_FILES \
                and path.suffix.lower() not in (".zip", ".pyc"):
            files.append(path)
    return files, links, videos


def main(argv):
    parser = argparse.ArgumentParser(description="Pack your capstone into one .zip file")
    parser.add_argument("--folder", default=str(ROOT), help="the folder to pack (your helper-agent folder)")
    parser.add_argument("--out", default="capstone.zip", help="the .zip file to make")
    options = parser.parse_args(argv)
    folder = Path(options.folder).resolve()
    out_file = Path(options.out)
    if not out_file.is_absolute():
        out_file = folder / out_file
    if out_file.suffix.lower() != ".zip":
        print("The file name should end in .zip, like capstone.zip.")
        return 2
    if not folder.is_dir():
        print(f"Can't find the folder {secret_scan.hide(str(folder), secret_scan.secret_values(folder))}.")
        return 2
    out_name = secret_scan.hide(out_file.name, secret_scan.secret_values(folder))
    if out_file.is_symlink() or (out_file.exists() and not out_file.is_file()):
        print(f"Packed nothing. {out_name} is a link or a folder. Pick another name with --out.")
        return 2
    # Look first: links, then size, then keys. Pack nothing if any one is a problem.
    paths, links, videos = look(folder)
    if links:
        secrets = secret_scan.secret_values(folder)
        print("Packed nothing. These are links (shortcuts to other files). Replace each with a real file, "
              "or move it out of the project:")
        for path in links:
            print(f"  {secret_scan.hide(path.relative_to(folder).as_posix(), secrets)}")
        return 1
    size = sum(path.stat().st_size for path in paths)
    if size > BIGGEST:
        print(f"Packed nothing. These files add up to {size // (1024 * 1024)} MB. A capstone is much smaller. "
              "Look for a big data file or a copy of a folder, and move it out of the project.")
        return 1
    hits = secret_scan.scan(folder, paths)
    if hits:
        print("Packed nothing. " + "\n".join(secret_scan.report(hits)))
        return 1
    # Pack into a new file next to the output, then put it in place, so no other file is ever written over
    out_file.parent.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(suffix=".zip", dir=out_file.parent)
    os.close(handle)
    try:
        with zipfile.ZipFile(temp_name, "w", zipfile.ZIP_DEFLATED) as box:
            for path in paths:
                box.write(path, path.relative_to(folder).as_posix())
        os.replace(temp_name, out_file)
    finally:
        if os.path.exists(temp_name):
            os.remove(temp_name)
    if videos:
        print(f"Left out {len(videos)} video file(s). Hand in your video on its own, not in the .zip.")
    print(f"Packed {len(paths)} files into {out_name}. No keys found. Hand in {out_name} with your .docx.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
