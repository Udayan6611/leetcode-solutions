"""Canonicalize LeetFlow-generated folders using the roadmap's public problem IDs."""
from pathlib import Path
import re
import shutil
import sys

MARKER = "_Auto-synced by LeetFlow Chrome Extension_"
FOLDER = re.compile(r"^[0-9]+-[a-z0-9-]+$")
LINK = re.compile(r"https://leetcode\.com/problems/([a-z0-9-]+)(?:/|[?)]|$)")
HEADING = re.compile(r"^# \d+\. (?=\S)")

def metadata(folder):
    if folder.is_symlink() or not folder.is_dir():
        return None
    readme = folder / "README.md"
    if readme.is_symlink() or not readme.is_file():
        return None
    content = readme.read_text(encoding="utf-8")
    slugs = set(LINK.findall(content))
    if MARKER not in content or len(slugs) != 1 or not HEADING.match(content):
        return None
    return slugs.pop(), content

def normalize(root, mapping):
    count = 0
    for source in sorted(root.iterdir()):
        if not FOLDER.fullmatch(source.name):
            continue
        info = metadata(source)
        if not info:
            continue
        slug, content = info
        public_id = mapping.get(slug)
        if public_id is None:
            print(f"Unmapped problem, left untouched: {slug}")
            continue
        destination = root / f"{public_id}-{slug}"
        corrected = HEADING.sub(f"# {public_id}. ", content, count=1)
        if source == destination:
            if corrected != content:
                (source / "README.md").write_text(corrected, encoding="utf-8")
                count += 1
            continue
        files = list(source.iterdir())
        # Never delete or move unrelated files or symlinks.
        if any(p.is_symlink() or not p.is_file() or
               (p.name != "README.md" and not re.fullmatch(r"solution\.[a-zA-Z0-9]+", p.name))
               for p in files):
            print(f"Unexpected content, left untouched: {source.name}")
            continue
        if destination.exists() or destination.is_symlink():
            target = metadata(destination)
            if not target or target[0] != slug or any(
                (destination / p.name).is_symlink() or
                ((destination / p.name).exists() and not (destination / p.name).is_file())
                for p in files
            ):
                print(f"Destination conflict, left untouched: {source.name}")
                continue
            # A later LeetFlow resubmission is authoritative for its generated
            # files; older versions remain in Git history. Other files survive.
            for p in files:
                if p.name != "README.md":
                    shutil.copyfile(p, destination / p.name)
            (destination / "README.md").write_text(corrected, encoding="utf-8")
            for p in files:
                p.unlink()
            source.rmdir()
        else:
            source.rename(destination)
            (destination / "README.md").write_text(corrected, encoding="utf-8")
        print(f"Normalized {source.name} -> {destination.name}")
        count += 1
    return count

def load_mapping(path):
    return {slug: int(number) for number, slug in
            (line.split() for line in path.read_text().splitlines() if line.strip())}

if __name__ == "__main__":
    mapping = load_mapping(Path(__file__).with_name("problem-ids.txt"))
    print(f"Normalized {normalize(Path(sys.argv[1] if len(sys.argv) > 1 else '.'), mapping)} problem(s)")
