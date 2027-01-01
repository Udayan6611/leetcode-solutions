"""Canonicalize LeetFlow names and retain distinct submitted implementations."""
from hashlib import sha256
from pathlib import Path
import os
import re
import shutil
import subprocess
import sys

MARKER = "_Auto-synced by LeetFlow Chrome Extension_"
FOLDER = re.compile(r"^[0-9]+-[a-z0-9-]+$")
LINK = re.compile(r"https://leetcode\.com/problems/([a-z0-9-]+)(?:/|[?)]|$)")
HEADING = re.compile(r"^# \d+\. (?=\S)")
SOLUTION = re.compile(r"solution\.[a-zA-Z0-9]+")

def known_slug(content):
    slugs = set(LINK.findall(content))
    if MARKER in content and len(slugs) == 1 and HEADING.match(content):
        return slugs.pop()
    return None

def metadata(folder):
    if folder.is_symlink() or not folder.is_dir():
        return None
    readme = folder / "README.md"
    if readme.is_symlink() or not readme.is_file():
        return None
    content = readme.read_text(encoding="utf-8")
    slug = known_slug(content)
    return (slug, content) if slug else None

def normalized(data):
    # Ignore line ending and trailing whitespace differences only.
    return b"\n".join(line.rstrip() for line in data.splitlines()).rstrip(b"\n")

def archive(folder, filename, incoming, preferred):
    """Store one copy of each distinct version; never replace the preferred file."""
    if normalized(incoming) == normalized(preferred):
        return
    alternatives = folder / "alternatives"
    if alternatives.is_symlink() or (alternatives.exists() and not alternatives.is_dir()):
        raise ValueError(f"Unsafe alternatives path: {alternatives}")
    alternatives.mkdir(exist_ok=True)
    suffix = Path(filename).suffix
    for candidate in alternatives.iterdir():
        if candidate.suffix == suffix and candidate.is_file() and not candidate.is_symlink():
            if normalized(candidate.read_bytes()) == normalized(incoming):
                return
    digest = sha256(normalized(incoming)).hexdigest()[:16]
    target = alternatives / f"solution-{digest}{suffix}"
    if target.exists() or target.is_symlink():
        raise ValueError(f"Conflicting archive path: {target}")
    target.write_bytes(incoming)

def previous_snapshot(root, before):
    """Use the pre-push tree only for a verified LeetFlow push at current HEAD."""
    if not before or not re.fullmatch(r"[0-9a-f]{40}", before) or before == "0"*40:
        return None
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    message = subprocess.check_output(["git", "log", "-1", "--format=%s"], cwd=root, text=True).strip()
    if head != os.environ.get("GITHUB_SHA") or not message.startswith("LeetCode: Solved "):
        return None
    # The parent must be accessible. Never guess a historical preferred version.
    if subprocess.run(["git", "cat-file", "-e", before+"^{commit}"], cwd=root, capture_output=True).returncode:
        return None
    def read(path):
        p = subprocess.run(["git", "show", f"{before}:{path}"], cwd=root, capture_output=True)
        return p.stdout if p.returncode == 0 else None
    return read

def normalize(root, mapping, previous=None):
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
            # When LeetFlow's internal ID already equals the public ID, it
            # writes directly to the canonical folder. Compare with pre-push.
            restored = False
            if previous:
                old_readme = previous(f"{source.name}/README.md")
                if old_readme is not None and known_slug(old_readme.decode("utf-8")) == slug:
                    for p in source.iterdir():
                        if not SOLUTION.fullmatch(p.name) or p.is_symlink() or not p.is_file():
                            continue
                        old = previous(f"{source.name}/{p.name}")
                        if old is not None:
                            incoming = p.read_bytes()
                            archive(source, p.name, incoming, old)
                            if incoming != old:
                                p.write_bytes(old)
                                restored = True
                    if (source / "README.md").read_bytes() != old_readme:
                        (source / "README.md").write_bytes(old_readme)
                        restored = True
            if restored:
                count += 1
            elif corrected != content:
                (source / "README.md").write_text(corrected, encoding="utf-8")
                count += 1
            continue
        files = list(source.iterdir())
        if any(p.is_symlink() or not p.is_file() or
               (p.name != "README.md" and not SOLUTION.fullmatch(p.name)) for p in files):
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
            for p in files:
                if p.name == "README.md":
                    continue
                preferred = destination / p.name
                if preferred.exists():
                    archive(destination, p.name, p.read_bytes(), preferred.read_bytes())
                else:
                    shutil.copyfile(p, preferred)
            # Keep preferred README and metrics unchanged across resubmissions.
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
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    mapping = load_mapping(Path(__file__).with_name("problem-ids.txt"))
    old = previous_snapshot(root, os.environ.get("LEETFLOW_BEFORE"))
    print(f"Normalized {normalize(root, mapping, old)} problem(s)")
