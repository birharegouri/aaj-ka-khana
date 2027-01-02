"""Scores search on the 200 questions of search_set.json. Shows misses for the practice half only, so that the locked half stays fair.
first = the right dish is the first one given to the AI. top 5 = it is one of the first five.   python3 evals/run_search.py [--misses] [--open]"""
import json, sys
from pathlib import Path
HERE = Path(__file__).parent; sys.path[:0] = [str(HERE.parent)]
from planner import chat
from planner.targets import Profile

ROWS = json.loads((HERE / "search_set.json").read_text(encoding="utf-8"))


def region_of(x):
    from planner.library import load
    r = load().set_index("dish").region[x["expect"][0]]; return r if r in ("Maharashtra", "Telugu", "North India") else "Maharashtra"


def given(x):
    """The dishes the AI is given for this question, for a person who eats everything."""
    p = Profile("Female", 30, 160, 65, 58, "Light", region_of(x), "Vegetarian + egg + non-veg"); from planner.targets import targets
    return [f["name"] for f in chat.gather(x["question"], p, None, targets(p))[0]["dishes_found"]][:5]


def score(rows):
    got = [(x, given(x)) for x in rows]; return sum(bool(g) and g[0] in x["expect"] for x, g in got), sum(bool(set(g) & set(x["expect"])) for x, g in got), got


if __name__ == "__main__":
    out = {}
    for half in ("practice", "locked"):
        mine = [x for x in ROWS if x["half"] == half]; a, b, got = score(mine); print(f"\n{half}: first {a} of {len(mine)}, top 5 {b} of {len(mine)}"); out[half] = {"first": a, "top5": b, "of": len(mine)}
        for g in dict.fromkeys(x["group"] for x in mine):
            y = [(x, z) for x, z in got if x["group"] == g]; f, t = sum(bool(z) and z[0] in x["expect"] for x, z in y), sum(bool(set(z) & set(x["expect"])) for x, z in y); print(f"  {g:12} first {f}/{len(y)}  top 5 {t}/{len(y)}"); out[half][g] = [f, t, len(y)]
        if "--misses" in sys.argv and (half == "practice" or "--open" in sys.argv):
            for x, z in got:
                if not z or z[0] not in x["expect"]: print("   ", "MISS " if not set(z) & set(x["expect"]) else "later", x["question"], "| wanted", x["expect"][:3], "| got", z)
    if "--save" in sys.argv: (HERE / sys.argv[sys.argv.index("--save") + 1]).write_text(json.dumps(out, indent=1))
