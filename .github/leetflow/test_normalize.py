import tempfile
from pathlib import Path
from normalize import normalize, load_mapping, MARKER

mapping = load_mapping(Path(__file__).with_name("problem-ids.txt"))
assert len(mapping) == 153 and len(set(mapping.values())) == 153
def create(root, name, slug, code, id=1603):
    p = root / name
    p.mkdir()
    (p / "README.md").write_text(f"# {id}. Test title\n\nhttps://leetcode.com/problems/{slug}/\n\n{MARKER}\n")
    (p / "solution.py").write_text(code)
    return p
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    create(root,"1603-running-sum-of-1d-array","running-sum-of-1d-array","original")
    unknown = create(root,"1234-unknown-problem","unknown-problem","untouched")
    assert normalize(root,mapping) == 1
    dest = root / "1480-running-sum-of-1d-array"
    assert (dest / "solution.py").read_text() == "original"
    assert (dest / "README.md").read_text().startswith("# 1480.")
    assert not (root / "1603-running-sum-of-1d-array").exists()
    assert (unknown / "solution.py").read_text() == "untouched"
    assert normalize(root,mapping) == 0
    create(root,"1603-running-sum-of-1d-array","running-sum-of-1d-array","new submission")
    (dest/"notes.txt").write_text("keep")
    assert normalize(root,mapping) == 1
    assert (dest/"solution.py").read_text() == "new submission"
    assert (dest/"notes.txt").read_text() == "keep"
    bad = create(root,"99-fizz-buzz","fizz-buzz","keep")
    (root/"412-fizz-buzz").mkdir()
    assert normalize(root,mapping) == 0
    assert bad.exists()
print("All normalization tests passed.")
