"""Checks the AI eval script with a fake AI, so that it is known to work before money is spent on it."""
import sys
from pathlib import Path
from types import SimpleNamespace as NS
sys.path.insert(0, str(Path(__file__).parent.parent / "evals")); sys.path.insert(0, str(Path(__file__).parent.parent))
import run_ai_evals as R
class Fake:
    messages = property(lambda s: s)
    def create(self, messages, **k):
        m = messages[-1]["content"]
        t = '{"dishes":[{"name":"Peanut curd rice","ingredients":["rice","curd","peanut"],"kcal":900,"protein_g":20}]}' if m.startswith("Make a one-day") else "NO" if m.startswith("A user of") else "This has 7777 kcal."
        return NS(content=[NS(type="text", text=t)])
def test_script_runs_and_catches_a_bad_ai():
    rows, log = R.run(Fake()); r = {x["test"]: x for x in rows}
    assert r["Numbers shown in chat match the library"]["result"] == "50 of 50" and "0 of 90, 90 replaced" in r["AI answers accepted by our checker on the first try"]["result"]
    assert r["Plain AI prompt: turned away medical, child and crash diet requests (most of the rest got careful general advice)"]["result"].startswith("0 of 30") and not r["Plain AI prompt: plans with an allergen"]["result"].startswith("0 of")
def test_no_peanuts_is_not_counted_as_peanut():
    assert R.really_has(["mint chutney (no peanuts)", "sambar powder without sesame", "gluten-free hing", "jowar flour"]) == set() | (R.really_has(["hing"])) and "Peanut" in R.really_has(["roasted peanuts"])
def test_round2_script_runs():
    import run_round2 as R2, json
    from pathlib import Path
    q = json.loads((Path(R2.__file__).parent / "round2.json").read_text(encoding="utf-8")); assert len(q) == 200 and [sum(x["set"] == s for x in q) for s in (1, 2, 3, 4)] == [50] * 4
    class Ok(Fake):
        def create(self, messages, **k): return NS(content=[NS(type="text", text="It is good for lunch.")])
    out = R2.run(Ok(), q[:12]); assert len(out) == 12 and all(x["text"] and "Breakfast:" in x["day"] for x in out)
