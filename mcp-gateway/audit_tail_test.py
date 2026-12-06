"""QA-0006 regression: inbox_diagnostics must see the audit log above 256 KiB.

Loads only the two file-reading helpers from gateway.py, so it runs without
the gateway's server dependencies.
"""
import ast, errno, json, os, stat, tempfile
from pathlib import Path

src = (Path(__file__).parent / "gateway.py").read_text()
tree = ast.parse(src)
wanted = {"_open_absolute_dir_nofollow", "_read_absolute_regular"}
mod = ast.Module([n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in wanted], [])
ns = {"os": os, "stat": stat, "errno": errno, "Path": Path}
exec(compile(mod, "gateway_helpers", "exec"), ns)
read = ns["_read_absolute_regular"]

with tempfile.TemporaryDirectory() as d:
    d = os.path.realpath(d)
    ns["BASE"] = Path(d)
    log = Path(d) / "audit.jsonl"
    filler = json.dumps({"kind": "tool", "pad": "x" * 200}) + "\n"
    with open(log, "w") as f:
        while f.tell() < 300_000:
            f.write(filler)
        f.write(json.dumps({"kind": "gateway_start", "ts": "2026-12-06T00:00:00Z"}) + "\n")
    assert log.stat().st_size > 262144
    raw = read(str(log), 262144)
    assert raw is not None, "large audit log reported absent"
    assert len(raw) == 262144
    assert b'"gateway_start"' in raw.splitlines()[-1]
    assert read(str(Path(d) / "missing.jsonl"), 262144) is None
    assert read(str(log), None) is True
print("audit_tail_test: PASS")
