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
    readme = (dest / "README.md").read_bytes()
    assert (dest / "solution.py").read_text() == "original"
    assert readme.startswith(b"# 1480.")
    assert not (root / "1603-running-sum-of-1d-array").exists()
    assert (unknown / "solution.py").read_text() == "untouched"
    assert normalize(root,mapping) == 0
    (dest/"notes.txt").write_text("keep")
    create(root,"1603-running-sum-of-1d-array","running-sum-of-1d-array","new submission")
    assert normalize(root,mapping) == 1
    assert (dest/"solution.py").read_text() == "original"
    assert (dest/"README.md").read_bytes() == readme
    assert (dest/"notes.txt").read_text() == "keep"
    alt = dest / "alternatives"
    assert [p.read_text() for p in alt.iterdir()] == ["new submission"]
    for code in ("original","new submission","new submission\n"):
        create(root,"1603-running-sum-of-1d-array","running-sum-of-1d-array",code)
        assert normalize(root,mapping) == 1
        assert (dest/"solution.py").read_text() == "original"
        assert len(list(alt.iterdir())) == 1
    bad = create(root,"99-fizz-buzz","fizz-buzz","keep")
    (root/"412-fizz-buzz").mkdir()
    assert normalize(root,mapping) == 0
    assert bad.exists()
    # Direct canonical overwrite (e.g. Two Sum has internal/public ID 1).
    direct = create(root,"1-two-sum","two-sum","incoming",1)
    old_readme = (direct/"README.md").read_bytes()
    before = {"1-two-sum/README.md":old_readme,
              "1-two-sum/solution.py":b"preferred"}.get
    assert normalize(root,mapping,before) == 1
    assert (direct/"solution.py").read_bytes() == b"preferred"
    assert [p.read_text() for p in (direct/"alternatives").iterdir()] == ["incoming"]
    (direct/"solution.py").write_text("incoming")
    assert normalize(root,mapping,before) == 1
    assert len(list((direct/"alternatives").iterdir())) == 1
print("All preservation tests passed.")
