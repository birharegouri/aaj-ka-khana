"""Writes web/start.js: the ready-made first day and the lists for the form.

The first visit then needs no planner call and no AI call. Run this again after the dishes, the planner or the tests change.
A test fails if the file is out of date.
"""
import hashlib
import json

import server
from planner import library


def text():
    o = server.options()
    data = {"allergies": o["allergies"], "conditions": o["conditions"], "foods": o["foods"], "meal_names": o["meal_names"],
            "person": server.EXAMPLE.person.model_dump(), "seed": server.EXAMPLE.seed, "day": server.example(), "tests": server.tests(), "dishes": len(library.load())}
    made_from = b"".join((library.DATA / f).read_bytes() for f in ("dishes.csv", "ingredients.csv"))
    data["version"] = hashlib.sha1(made_from + b"all macros").hexdigest()[:10]
    return "// Made by make_start.py. Do not edit by hand.\nexport default " + json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + ";\n"


if __name__ == "__main__":
    (server.ROOT / "web" / "start.js").write_text(text(), encoding="utf-8")
