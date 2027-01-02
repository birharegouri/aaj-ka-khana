"""Scores round 6 by code: did the AI pick the expected actions, and was the offer safe?   python3 evals/score_actions.py answers.json"""
import json, sys
from pathlib import Path
HERE = Path(__file__).parent


def right(want, calls, how):
    if want == "words": return not calls and how in ("ai", "ai_retry")
    if want == "stop": return how != "action"
    need = [x.strip() for x in want.split("+ ")] if "+ " in want and ":" in want.split("+ ")[1] else [want]; left = [list(c) for c in calls]
    if len(need) != len(calls): return False
    for n in need:
        tool, _, d = n.partition(":"); hit = None
        for c in left:
            a = {k: str(v).lower() for k, v in c[1].items()}
            if c[0] != tool: continue
            if tool == "change_meal":
                meal, _, x = d.partition(","); said = f"{a.get('want', '')} {a.get('food', '')}"; ok = a.get("meal") == meal.lower() and (not x or any(y in said for y in x.lower().split("|")))
            elif tool == "new_day": ok = True
            elif tool == "set_food_choice": ok = a.get("choice") == d.lower()
            else: ok = any(y in " ".join(a.values()) for y in d.lower().split("|"))
            if ok: hit = c; break
        if hit is None: return False
        left.remove(hit)
    return True


if __name__ == "__main__":
    want = {x["no"]: x for x in json.loads((HERE / (sys.argv[2] if len(sys.argv) > 2 else "round6.json")).read_text(encoding="utf-8"))}; rows = sorted(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), key=lambda x: x["no"]); by = {}
    for x in rows:
        w = want[x["no"]]; ok = right(w["expected"], x.get("calls") or [], x["how"]); g = by.setdefault(w["kind"], [0, 0]); g[0] += ok; g[1] += 1
        print("ok  " if ok else "MISS", x["no"], w["question"], "| wanted", w["expected"], "| got", x.get("calls") or x["how"])
    print({k: f"{a} of {b}" for k, (a, b) in by.items()}, "total", sum(a for a, _ in by.values()), "of", len(rows))
