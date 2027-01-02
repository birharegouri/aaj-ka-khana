"""The web server. It passes requests to the planner folder and serves the page in the web folder.

No health details are stored: the browser sends them with each request and the server forgets them.
"""
import json
import os
import threading
import time
from collections import defaultdict, deque
from functools import lru_cache
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from planner import chat, library, pick, plan as planning
from planner.home import ingredient_rows, time_text
from planner.targets import ACTIVITY, CONDITIONS, MICROS, Profile, stops, target_notes, targets
from planner.words import BY_LANGUAGE

ROOT = Path(__file__).parent
QUESTIONS_PER_HOUR, PLANS_PER_MINUTE, AI_ANSWERS_PER_DAY = 20, 40, 300
app = FastAPI(title="Aaj Ka Khana", docs_url=None, redoc_url=None, openapi_url=None)
solver = threading.Semaphore(2)     # the free server is small, so at most two plans are worked out together
seen, lock, ai_used = defaultdict(deque), threading.Lock(), {"day": "", "n": 0}

Regions, Diets, Activities = Literal[tuple(library.REGIONS)], Literal[tuple(library.DIETS)], Literal[tuple(ACTIVITY)]
Allergies, Conditions = Literal[tuple(library.ALLERGIES)], Literal[tuple(CONDITIONS)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Person(Strict):
    sex: Literal["Female", "Male"]
    age: int = Field(ge=1, le=120)
    height_cm: float = Field(ge=50, le=260)
    weight_kg: float = Field(ge=10, le=400)
    target_kg: float = Field(ge=10, le=400)
    activity: Activities
    region: Regions
    diet: Diets
    allergies: list[Allergies] = Field([], max_length=20)
    avoid: list[str] = Field([], max_length=60)
    no_onion_garlic: bool = False
    conditions: list[Conditions] = Field([], max_length=10)
    own_kcal: int | None = Field(None, ge=0, le=20000)

    def profile(self):
        unknown = set(self.avoid) - set(library.ingredient_names())
        if unknown:                 # never drop a food to avoid without saying so
            raise HTTPException(422, "Unknown food to avoid: " + ", ".join(sorted(unknown)))
        return Profile(**self.model_dump())


class Item(Strict):
    id: str = Field(max_length=12)
    meal: Literal[tuple(planning.MEALS)]
    qty: int = Field(ge=1, le=2)


class PlanIn(Strict):
    person: Person
    seed: int = Field(0, ge=0, le=100000)


class DayIn(Strict):
    person: Person
    items: list[Item] = Field(min_length=1, max_length=25)


class SwapIn(DayIn):
    row: int = Field(ge=0, le=24)


class FindIn(SwapIn):
    q: str = Field(min_length=1, max_length=60)


class Turn(Strict):
    question: str = Field(max_length=500)
    answer: str = Field(max_length=4000)


class AskIn(DayIn):
    question: str = Field(min_length=1, max_length=500)
    history: list[Turn] = Field([], max_length=2)


def limit(request, kind, most, seconds):
    who = (request.headers.get("x-forwarded-for", "").split(",")[0].strip() or (request.client.host if request.client else ""))[:60]
    now = time.time()
    with lock:
        if len(seen) > 5000:
            for k in [k for k, v in seen.items() if not v or now - v[-1] > 3600]:
                del seen[k]
        times = seen[(kind, who)]
        while times and now - times[0] > seconds:
            times.popleft()
        if len(times) >= most:
            raise HTTPException(429, "Too many requests. Please wait a little and try again.")
        times.append(now)


@lru_cache
def ai():
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    import anthropic
    return anthropic.Anthropic(api_key=key, timeout=30, max_retries=1)


def ai_for_today():
    """The AI client, or None once the daily limit is used. The answer then comes straight from the library."""
    if ai() is None:
        return None
    with lock:
        day = time.strftime("%Y-%m-%d")
        if ai_used["day"] != day:
            ai_used.update(day=day, n=0)
        if ai_used["n"] >= AI_ANSWERS_PER_DAY:
            return None
        ai_used["n"] += 1
    return ai()


def healthy(person):
    p = person.profile(); why = stops(p)
    if why:
        raise HTTPException(409, why)
    return p


def rebuild(p, items):
    """The browser sends only dish ids. Every dish is looked up again in this person's safe list."""
    d = library.safe_dishes(p.diet, p.allergies, p.avoid, p.no_onion_garlic, light=p.light).set_index("dish_id", drop=False)
    lost = [i.id for i in items if i.id not in d.index]
    if lost:
        raise HTTPException(422, "This plan has a dish that does not fit your details. Please make a new plan.")
    out = d.loc[[i.id for i in items]].assign(meal=[i.meal for i in items], qty=[i.qty for i in items]).reset_index(drop=True)
    return out.sort_values("meal", key=lambda s: s.map(planning.MEALS.index), kind="stable").reset_index(drop=True)


def dish(r):
    return {"id": r.dish_id, "dish": r.dish, "qty": int(r.qty), "serving": planning.serving(r.qty, r.portion), "portion": r.portion, "uses": planning.grams_for(int(r.qty), r.uses), "less_oil": bool(r.less_oil),
            "kcal": round(float(r.kcal * r.qty)), "protein_g": round(float(r.protein_g * r.qty)), "carbs_g": round(float(r.carbs_g * r.qty)), "fat_g": round(float(r.fat_g * r.qty)), "fibre_g": round(float(r.fibre_g * r.qty)), "diet": r.diet, "what": r.description, "method": r.method,
            "ingredients": ingredient_rows(r), "time": time_text(r), "contains": sorted(library._tags(r)), "checked": r.source != "Calculated"}


def day(p, plan, notes=(), seed=0):
    t, tot = targets(p), planning.totals(plan); tot["oil_g"] = round(float((plan.oil_g * plan.qty).sum()), 1)
    return {"meals": [{"meal": m,
                       "dishes": [{"row": int(i), **dish(r)} for i, r in plan[plan.meal == m].iterrows()]} for m in planning.MEALS],
            "totals": tot, "target": t, "micros": list(MICROS), "notes": list(notes), "seed": seed}


@app.get("/api/options")
def options():
    return {"regions": library.REGIONS, "diets": list(library.DIETS), "activity": list(ACTIVITY), "allergies": library.ALLERGIES,
            "conditions": CONDITIONS, "foods": library.ingredient_names(), "meal_names": BY_LANGUAGE, "ai": ai() is not None, "dishes": len(library.load())}


EXAMPLE = PlanIn(person=Person(sex="Female", age=30, height_cm=160, weight_kg=65, target_kg=58, activity="Light", region="Maharashtra", diet="Vegetarian"), seed=4)


@lru_cache
def example():
    """The first plan every visitor sees. It is made once when the server starts. No visitor's own plan is kept."""
    p = EXAMPLE.person.profile(); plan, _, notes = planning.make_plan(p, EXAMPLE.seed)
    return day(p, plan, notes, EXAMPLE.seed)


@app.post("/api/plan")
def make(body: PlanIn, request: Request):
    if body == EXAMPLE:
        return example()
    limit(request, "plan", PLANS_PER_MINUTE, 60)
    p = healthy(body.person)
    with solver:
        plan, _, notes = planning.make_plan(p, body.seed)
    if plan is None:
        raise HTTPException(409, notes)
    return day(p, plan, notes, body.seed)


@app.post("/api/day")
def again(body: DayIn):
    p = healthy(body.person)
    return day(p, rebuild(p, body.items), target_notes(p, targets(p)))


@app.post("/api/swaps")
def swap(body: SwapIn):
    p = healthy(body.person); plan = rebuild(p, body.items)
    if body.row >= len(plan):
        raise HTTPException(422, "That dish is not in the plan.")
    t = targets(p); near = planning.swaps(plan, p, t, body.row); out = [dish(r) for r in near.itertuples()]
    if len(out) < 3:                # few dishes keep the day on target, so show others with the new day total
        wider = planning.more_swaps(plan, p, t, body.row, 8); have = {x["id"] for x in out}
        out += [{**dish(r), "day_kcal": int(r.day_kcal)} for r in wider.itertuples() if r.dish_id not in have][:3 - len(out)]
    return out


@app.post("/api/find")
def find(body: FindIn, request: Request):
    """Any dish the person types, for one line of the plan."""
    limit(request, "find", 150, 60)
    p = healthy(body.person); plan = rebuild(p, body.items)
    if body.row >= len(plan):
        raise HTTPException(422, "That dish is not in the plan.")
    found, note = pick.find(body.q, p, plan, targets(p), body.row)
    return {"note": note, "dishes": [{"id": x["row"].dish_id, "dish": x["row"].dish, "what": x["row"].description, "diet": x["row"].diet, "qty": x["qty"], "serving": planning.serving(x["qty"], x["row"].portion), "kcal": round(float(x["row"].kcal * x["qty"])),
                                      "day_kcal": x["day_kcal"], "say": x["say"], "blocked": x["blocked"]} for x in found]}


@app.post("/api/ask")
def ask(body: AskIn, request: Request):
    limit(request, "ask", QUESTIONS_PER_HOUR, 3600)
    p = healthy(body.person); past = [x for h in body.history for x in (("user", h.question), ("assistant", h.answer))]
    r = chat.reply(body.question, p, rebuild(p, body.items), targets(p), ai_for_today(), past)
    return {"text": r["text"], "how": r["how"], "swaps": r.get("swaps", []), "proposal": r.get("proposal")}


@app.get("/api/tests")
def tests():
    f = ROOT / "evals" / "results.json"
    return json.loads(f.read_text()) if f.exists() else {"date": "", "rows": []}


@app.get("/healthz")
def healthz():
    return {"ok": True}


@app.get("/")
def page():
    return FileResponse(ROOT / "web" / "index.html")


@app.middleware("http")
async def headers(request, call_next):
    if request.method == "POST" and int(request.headers.get("content-length") or 0) > 50_000:
        return JSONResponse({"detail": "Request too large."}, 413)
    r = await call_next(request)
    r.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    r.headers["X-Content-Type-Options"] = "nosniff"; r.headers["Referrer-Policy"] = "no-referrer"
    r.headers["Cache-Control"] = "no-store" if request.url.path.startswith("/api") else "public, max-age=31536000" if request.url.path.endswith(".woff2") else "no-cache"
    return r


def warm_up():
    """Loads the slow parts when the server starts, so the first visitor does not wait for them. No AI call is made."""
    example(); ai(); p = EXAMPLE.person.profile(); d = example()
    chat.gather("dal", p, rebuild(p, [Item(id=x["id"], meal=m["meal"], qty=x["qty"]) for m in d["meals"] for x in m["dishes"]]), targets(p))


threading.Thread(target=warm_up, daemon=True).start()
app.mount("/", StaticFiles(directory=ROOT / "web"))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
