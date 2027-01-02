"""Gets the app's answers to the 200 questions in round2.json, so that a person can mark them. About 200 to 230 calls to the AI.
Use: set ANTHROPIC_API_KEY, then  python evals/run_round2.py"""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE = Path(__file__).parent; sys.path[:0] = [str(HERE.parent)]; QUESTIONS = os.environ.get("QUESTIONS") or "round2.json"          # round4.json has the 100 fresh questions
from planner import chat
from planner.plan import grams_for, make_plan, serving
from planner.targets import Profile


def answer(c, client):
    p = Profile(**c["person"]); plan, t, _ = make_plan(p, c["no"]); r = chat.reply(c["question"], p, plan, t, client); before = ""
    if r["how"] == "asked":                 # the app asked what they ate yesterday, so this made-up person answers with a dish from the plan
        said = next((x.dish for x in plan.itertuples() if x.dish_type == "Vegetable"), plan.dish[0]) + " and rajma"
        before = f"App asks: {r['text']}\n\nPerson says: {said}\n\nApp: "; r = chat.reply(said, p, plan, t, client, [("user", c["question"]), ("assistant", r["text"])])
    day = "\n".join(f"{m}: " + ", ".join(f"{x.dish} ({serving(x.qty, x.portion)}, {x.kcal * x.qty:.0f} kcal)" for x in g.itertuples()) for m, g in plan.groupby("meal", sort=False))
    return {**c, "day": day, "how": r["how"], "text": before + r["text"], "buttons": [{"instead_of": s["dish"], "meal": s["meal"], "dishes": [o["dish"] for o in s["options"]]} for s in r.get("swaps", [])], "rejected": r["rejected"], "error": r.get("error"), "tokens": r.get("tokens"), "seconds": r.get("seconds"),
            "wrong_numbers": chat.wrong_numbers(r["text"], r["facts"], c["question"]) if r["how"] not in ("refused", "action", "action_no", "off_topic") else [], "calls": r.get("calls"), "proposal": {k: r["proposal"][k] for k in ("settings", "changes", "before", "after", "notes")} if r.get("proposal") else None, "found": [d["name"] for d in r["facts"].get("dishes_found", [])]}


def run(client, questions=None):
    questions = questions or json.loads((HERE / QUESTIONS).read_text(encoding="utf-8"))
    with ThreadPoolExecutor(6) as pool:
        return list(pool.map(lambda c: answer(c, client), questions))


if __name__ == "__main__":
    if not os.environ.get("ANTHROPIC_API_KEY"): raise SystemExit("Set ANTHROPIC_API_KEY first.")
    import anthropic
    only = {int(x) for x in os.environ.get("ONLY", "").replace(",", " ").split()}          # a few question numbers, to check a small fix cheaply
    some = [c for c in json.loads((HERE / QUESTIONS).read_text(encoding="utf-8")) if c["no"] in only] or None
    out = run(anthropic.Anthropic(timeout=90, max_retries=4), some); bad = [x for x in out if x["error"]]
    (HERE / "round2_answers.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(out)} answers, {len(bad)} failed calls, {sum(bool(x['wrong_numbers']) for x in out)} with a wrong number, replaced by code {sum(x['how'] == 'ai_rejected' for x in out)}")
    if bad: raise SystemExit("Some AI calls failed. Check the key and credit, then run again.")
