// Draws the page. All decisions (calories, allergies, dishes) are made on the server.
const $ = id => document.getElementById(id), form = $("form");
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const say = (n, unit) => `${Math.round(n).toLocaleString("en-IN")} ${unit}`;
const NUTRIENTS = [["Calories", "kcal", "kcal"], ["Protein", "protein_g", "g"], ["Carbohydrates", "carbs_g", "g"], ["Fat", "fat_g", "g"], ["Fibre", "fibre_g", "g"], ["Iron", "iron_mg", "mg"],
  ["Calcium", "calcium_mg", "mg"], ["Zinc", "zinc_mg", "mg"], ["Magnesium", "magnesium_mg", "mg"], ["Folate", "folate_ug", "µg"], ["Vitamin C", "vitamin_c_mg", "mg"]];
const LIMITS = { age: [10, 100, "age"], height_cm: [100, 230, "height"], weight_kg: [25, 260, "weight"], target_kg: [25, 260, "target weight"] };
let mealNames = {}, avoid = [], foods = [], day = null, person = null, seed = 4, turn = 0, timer = 0, mine = false, history = [];

async function call(path, body) {
  let r;
  try { r = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : undefined); }
  catch { throw ["The planner could not be reached. Check your internet and try again."]; }
  const data = await r.json().catch(() => null);
  if (r.ok && data !== null) return data;
  const d = data?.detail;
  throw r.status === 422 && Array.isArray(d) ? ["Please check your details. One of them looks wrong."] : d ? [].concat(d) : ["Something went wrong on our side. Please try again."];
}

function read() {
  const f = new FormData(form), bad = [];
  for (const [name, [lo, hi, word]] of Object.entries(LIMITS)) {
    const i = form.elements[name], v = i.valueAsNumber, ok = v >= lo && v <= hi && (name !== "age" || Number.isInteger(v));
    i.setAttribute("aria-invalid", !ok); if (!ok) bad.push(`Enter your ${word} as a number from ${lo} to ${hi}.`);
  }
  const own = form.elements.kcal_by.value === "me", k = form.elements.own_kcal, low = f.get("sex") === "Male" ? 1500 : 1200;
  if (own) {
    const v = k.valueAsNumber, ok = Number.isInteger(v) && v >= low && v <= 3500; k.min = low; k.setAttribute("aria-invalid", !ok);
    if (!ok) bad.push(`Enter a daily target from ${low.toLocaleString("en-IN")} to 3,500 kcal. Below ${low.toLocaleString("en-IN")} is not safe for a ${low === 1500 ? "man" : "woman"} without a doctor.`);
  }
  if (bad.length) throw bad;
  return { sex: f.get("sex"), age: +f.get("age"), height_cm: +f.get("height_cm"), weight_kg: +f.get("weight_kg"), target_kg: +f.get("target_kg"), activity: f.get("activity"), region: f.get("region"),
    diet: f.get("diet"), allergies: f.getAll("allergies"), avoid: [...avoid], no_onion_garlic: f.has("no_onion_garlic"), conditions: f.getAll("conditions"), own_kcal: own ? k.valueAsNumber : null };
}

const busy = on => { document.body.classList.toggle("busy", on); $("day").setAttribute("aria-busy", on); if (on) $("lead").textContent = "Working out the meals…"; };
function notes(lines, stop) { $("notes").className = stop ? "stop" : ""; $("notes").replaceChildren(...lines.map(t => el("p", { textContent: t }))); }
function refuse(lines) {            // no old plan may stay on screen when the new details are refused
  day = null; busy(false); $("plan").hidden = $("to-ask").hidden = true; $("title").textContent = "No plan for these details"; $("lead").textContent = ""; notes(lines, true);
}

async function makePlan() {
  const now = ++turn; clearTimeout(timer); day = null; busy(true);
  try {
    const p = read(), d = await call("/api/plan", { person: p, seed });
    if (now === turn) { person = p; history = []; $("answers").replaceChildren(); show(d); }
  } catch (e) { if (now === turn) refuse(Array.isArray(e) ? e : ["Something went wrong. Please reload the page."]); }
}
function changed(wait) { mine = true; seed = 0; turn++; day = null; busy(true); clearTimeout(timer); timer = setTimeout(makePlan, wait); }

const items = () => day.meals.flatMap(m => m.dishes.map(d => ({ id: d.id, meal: m.meal, qty: d.qty })));

function show(d, open) {
  day = d; busy(false); $("plan").hidden = $("to-ask").hidden = false; notes(d.notes);
  suggested = d.target.suggested;
  const t = d.target, p = person, go = p.target_kg === p.weight_kg ? `to stay at ${p.weight_kg}\u00a0kg` : `to go from ${p.weight_kg}\u00a0kg to ${p.target_kg}\u00a0kg`;
  $("title").textContent = mine ? "Your day" : "An example day";
  $("lead").textContent = mine ? `${t.kcal.toLocaleString("en-IN")} kcal${p.own_kcal ? ` (your own target, we suggest ${t.suggested.toLocaleString("en-IN")})` : ""} and at least ${t.protein_g} g protein a day, ${go}. Tap a dish for its recipe.`
    : `For a woman of ${p.age} who is ${p.height_cm} cm tall and wants ${go}. Put in your own details to change it.`;
  const head = el("div", { className: "heads" }, el("span"), el("span", { className: "n", textContent: "kcal" }), el("span", { className: "n", textContent: "Protein" })); head.ariaHidden = "true";
  const sum = el("div", { className: "sum" }, el("span", { textContent: "Whole day" }), el("span", { className: "n", textContent: Math.round(d.totals.kcal).toLocaleString("en-IN") }), el("span", { className: "n", textContent: say(d.totals.protein_g, "g") }),
    el("span", { className: "goal", textContent: "Your goal" }), el("span", { className: "n goal", textContent: t.kcal.toLocaleString("en-IN") }), el("span", { className: "n goal", textContent: say(t.protein_g, "g") }));
  $("meals").replaceChildren(head, ...d.meals.map(meal), sum);
  $("nutrients").replaceChildren(...NUTRIENTS.map(([name, k, unit]) => {
    const got = d.totals[k], goal = t[k]; let text = "", short = false;
    if (k === "kcal") text = "Within 5%"; else if (goal) { short = got < goal * .97; text = got >= goal ? "Met" : short ? `${say(goal - got, unit)} short` : "Nearly met"; }
    if (k === "kcal" && Math.abs(got - goal) > goal * .05 + .5) text = "Off by more than 5%";
    return el("tr", {}, el("td", { textContent: name }), el("td", { className: "n", textContent: say(got, unit) }), el("td", { className: "n", textContent: goal ? say(goal, unit) : "Not set" }), el("td", { className: short ? "short" : "", textContent: text }));
  }), ...(t.oil_g ? [el("tr", {}, el("td", { textContent: "Cooking oil and ghee" }), el("td", { className: "n", textContent: say(d.totals.oil_g, "g") }), el("td", { className: "n", textContent: `up to ${t.oil_g} g` }), el("td", { textContent: d.totals.oil_g > t.oil_g + .5 ? `${say(d.totals.oil_g - t.oil_g, "g")} over` : "Within limit" }))] : []));
  $("fibre-note").hidden = !(t.fibre_g && d.totals.fibre_g >= 1.5 * t.fibre_g);
  if (open !== undefined) document.querySelector(`[data-row="${open}"]`)?.focus();
}

function meal(m) {
  const lang = form.elements.lang.value, name = mealNames[lang]?.[m.meal];          // English alone, or the chosen language with English under it
  const h = name ? el("h2", {}, el("div", { lang, textContent: name }), el("span", { textContent: m.meal })) : el("h2", { textContent: m.meal });
  return el("div", { className: "meal" }, el("div", { className: "meal-head" }, h), el("div", { className: "dishes" }, ...m.dishes.map(dish)));
}

function dish(d) {
  const mark = { Veg: ["veg.svg", "Vegetarian"], Egg: ["nonveg.svg", "Has egg"], "Non-veg": ["nonveg.svg", "Non-vegetarian"] }[d.diet];
  const b = el("button", { type: "button", className: "row" }, el("img", { src: mark[0], alt: mark[1], width: 14, height: 14 }), el("span", { className: "who" }, el("b", { textContent: d.dish }), el("small", { textContent: d.uses ? `${d.serving}, ${d.uses}` : d.serving })),
    el("span", { className: "n", textContent: d.kcal, ariaLabel: `${d.kcal} kcal` }), el("span", { className: "n", textContent: `${d.protein_g} g`, ariaLabel: `${d.protein_g} g protein` }));
  b.dataset.row = d.row; b.setAttribute("aria-expanded", "false");
  const box = el("div", { className: "dish" }, el("h3", {}, b)); let inside = null;
  b.onclick = () => {
    const open = b.getAttribute("aria-expanded") !== "true"; b.setAttribute("aria-expanded", open);
    if (!inside) box.append(inside = recipe(d)); inside.hidden = !open;
  };
  return box;
}

function recipe(d) {
  const swaps = el("div", { className: "instead" }, el("span", { textContent: "Looking for dishes that fit…" }));
  const facts = (d.contains.length ? `Contains ${d.contains.join(", ").toLowerCase()}. ` : "") + (d.checked ? `Published recipe${d.less_oil ? ", made here with less oil" : ""}. ` : "Weights drafted by AI, not yet checked by a dietitian.");
  const left = el("div", {}, el("h4", { textContent: `For ${d.portion}, raw weight` }), el("ul", {}, ...d.ingredients.map(([n, g, m]) => el("li", {}, el("span", {}, n, ...(g && m ? [el("small", { textContent: ` ${m}` })] : [])), el("span", { textContent: g ? `${g} g` : m })))));
  const right = el("div", { className: "how" }, el("h4", { textContent: `How to make it, ${d.time}` }), el("p", { textContent: d.method }), el("p", { className: "small", textContent: facts }));
  const wide = el("div", { className: "wide instead-box" }, el("h4", { textContent: "Or cook this instead" }), swaps);
  const now = turn, mineDay = day;
  const put1 = async (o, b) => {                 // puts the picked dish in this place
    if (day !== mineDay) return;
    const next = items(); next[d.row] = { id: o.id, meal: next[d.row].meal, qty: o.qty }; b.disabled = true;
    try { const fresh = await call("/api/day", { person, items: next }); if (now === turn && day === mineDay) show(fresh, d.row); } catch (e) { b.disabled = false; notes([].concat(e)); }
  };
  const box = el("input", { type: "search", maxLength: 60, placeholder: "Any dish or food, like poha or palak", autocomplete: "off" }), list = el("div", { className: "found" }), tell = el("p", { className: "small" }); tell.setAttribute("role", "status");
  let wait = 0, asked = 0;
  const look = async () => {
    const q = box.value.trim(), mine = ++asked; if (q.length < 2) { list.replaceChildren(); tell.textContent = ""; return; }
    try {
      const r = await call("/api/find", { person, items: items(), row: d.row, q }); if (mine !== asked || day !== mineDay) return;
      tell.textContent = r.note;
      list.replaceChildren(...r.dishes.map(o => {
        const mark = o.diet === "Veg" ? ["veg.svg", "Vegetarian"] : ["nonveg.svg", o.diet === "Egg" ? "Has egg" : "Non-vegetarian"];
        const b = el("button", { type: "button", disabled: o.blocked }, el("img", { src: mark[0], alt: mark[1], width: 14, height: 14 }), el("span", {}, el("b", { textContent: o.dish }), el("small", { textContent: `${o.what}. ${o.serving}, ${o.kcal} kcal` }), ...(o.say ? [el("small", { className: "say", textContent: o.say })] : [])), el("span", { className: "n", textContent: `Day ${o.day_kcal.toLocaleString("en-IN")} kcal` }));
        b.onclick = () => put1(o, b); return b;
      }));
    } catch (e) { if (mine === asked) tell.textContent = [].concat(e)[0]; }
  };
  box.oninput = () => { clearTimeout(wait); wait = setTimeout(look, 300); }; box.onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); clearTimeout(wait); look(); } };
  wide.append(el("label", { className: "find" }, "Or search for any dish", box), tell, list);
  call("/api/swaps", { person, items: items(), row: d.row }).then(list => {
    swaps.replaceChildren(...(list.length ? list.map(o => {
      const b = el("button", { type: "button" }, el("b", { textContent: o.dish }), el("small", { textContent: `${o.serving}, ${o.kcal} kcal${o.day_kcal ? `. Your day becomes ${o.day_kcal.toLocaleString("en-IN")} kcal` : ""}` }));
      b.onclick = () => put1(o, b);
      return b;
    }) : [el("span", { textContent: "No other dish fits this day." })]));
  }).catch(e => swaps.replaceChildren(el("span", { textContent: [].concat(e)[0] })));
  return el("div", { className: "recipe" }, left, right, wide);
}

function rich(text) {               // the answers use only **bold** and *italic*; everything else is shown as plain text
  return text.split(/\n{2,}/).map(par => el("p", {}, ...par.split(/\s*\n/).flatMap((line, i) => [...(i ? [el("br")] : []),
    ...line.split(/(\*\*[^*]+\*\*|\*[^*]+\*)/).map(s => s.startsWith("**") && s.length > 4 ? el("b", { textContent: s.slice(2, -2) }) : /^\*[^*]+\*$/.test(s) ? s.slice(1, -1) : s)])));
}

function swapBox(s) {               // the dishes named in the answer, as buttons that really change the plan
  const list = el("div", { className: "instead" }), box = el("div", { className: "change" }, el("h4", { textContent: `${s.meal}: cook one of these instead of ${s.dish}` }), list);
  list.append(...s.options.map(o => {
    const b = el("button", { type: "button" }, el("b", { textContent: o.dish }), el("small", { textContent: `${o.serving}, ${o.kcal} kcal${o.day_kcal ? `. Your day becomes ${o.day_kcal.toLocaleString("en-IN")} kcal` : ""}` }));
    b.onclick = async () => {
      const next = day ? items() : [], i = next.findIndex(x => x.id === s.id && x.meal === s.meal), now = turn;
      if (i < 0) { box.replaceChildren(el("p", { className: "small", textContent: "Your plan has changed since this answer. Please ask again." })); return; }
      next[i] = { id: o.id, meal: s.meal, qty: o.qty }; b.disabled = true;
      try { const fresh = await call("/api/day", { person, items: next }); if (now === turn) { show(fresh); box.replaceChildren(el("p", { role: "status", textContent: `Done. ${o.dish} is now in your ${s.meal.toLowerCase()} in place of ${s.dish}.` })); } }
      catch (x) { b.disabled = false; box.append(el("p", { className: "small", textContent: [].concat(x)[0] })); }
    };
    return b;
  }));
  return box;
}

let waiting = null, before = null;  // the change the chat has offered and the person has not answered yet, and the day to go back to
function setForm(p) {               // the form must show the same choices as the plan
  form.querySelector(`[name=diet][value="${CSS.escape(p.diet)}"]`).checked = true; avoid = [...p.avoid]; showAvoid();
  const own = p.own_kcal !== null; form.querySelector(`[name=kcal_by][value="${own ? "me" : "app"}"]`).checked = true; $("own").hidden = !own; if (own) form.elements.own_kcal.value = p.own_kcal;
}
async function put(p, next) {
  const now = turn, fresh = await call("/api/day", { person: p, items: next });
  if (now !== turn) return false;
  person = p; mine = true; setForm(p); show(fresh); return true;
}
function offer(x) {                 // what would change, with yes and no. Nothing has changed yet
  const made = day, n = v => v.toLocaleString("en-IN"), line = d => `${d.dish}, ${d.serving}, ${d.kcal} kcal`;
  const head = el("h4", { textContent: "Nothing has changed yet. Do you want this?" }), box = el("div", { className: "offer", role: "group", ariaLabel: "Change to your plan" }), rows = el("dl");
  for (const s of x.settings) { const i = s.indexOf(":"); rows.append(el("div", {}, el("dt", { textContent: s.slice(0, i) }), el("dd", { textContent: s.slice(i + 1).trim() }))); }
  for (const c of x.changes) rows.append(el("div", {}, el("dt", { textContent: c.meal }), el("dd", {}, ...c.out.map(d => el("del", { textContent: d.dish })), ...c.in.map(d => el("ins", { textContent: line(d) })), el("small", { textContent: `${n(c.kcal_before)} → ${n(c.kcal_after)} kcal` }))));
  rows.append(el("div", { className: "total" }, el("dt", { textContent: "Whole day" }), el("dd", { textContent: `${n(x.before.kcal)} → ${n(x.after.kcal)} kcal. Protein ${x.before.protein_g} → ${x.after.protein_g} g.` })));
  const yes = el("button", { type: "button", className: "yes", textContent: "Yes, change my day" }), no = el("button", { type: "button", textContent: "No, keep it" }), end = (text, ...more) => { waiting = null; box.replaceChildren(el("p", { role: "status", textContent: text }), ...more); };
  const go = async () => {
    if (day !== made) return end("Your plan has changed since this answer. Please ask again.");
    yes.disabled = no.disabled = true; const old = { p: person, items: items() };
    try {
      if (!await put({ ...person, ...x.person }, x.items)) return end("Your plan has changed since this answer. Please ask again.");
      const after = day, undo = el("button", { type: "button", className: "plain", textContent: "Undo" });
      undo.onclick = async () => { if (day !== after) return end("Your plan has changed since then, so this cannot be undone here."); undo.disabled = true; try { if (await put(old.p, old.items)) end("Undone. Your earlier day is back."); } catch (e) { undo.disabled = false; notes([].concat(e)); } };
      end("Done. Your day has changed.", undo);
    } catch (e) { yes.disabled = no.disabled = false; box.append(el("p", { className: "small", textContent: [].concat(e)[0] })); }
  };
  yes.onclick = go; no.onclick = () => end("Okay, your day stays as it was.");
  waiting = { go, no: no.onclick }; box.append(head, rows, ...x.notes.map(t => el("p", { className: "small", textContent: t })), el("div", { className: "choose" }, yes, no)); return box;
}
const YES = /^\s*(yes|yes please|yeah|yep|ok|okay|sure|do it|go ahead|haan?|ho|hoy|avunu|sare|हां|हाँ|हो|होय|అవును|సరే)[\s.!]*$/i, NO = /^\s*(no|no thanks|nope|cancel|nahi|nahin|nako|vaddu|नहीं|नको|వద్దు)[\s.!]*$/i;

$("ask-form").onsubmit = async e => {
  e.preventDefault(); const question = $("q").value.trim(); if (!question || !day) return;
  if (waiting && (YES.test(question) || NO.test(question))) { $("q").value = ""; return YES.test(question) ? waiting.go() : waiting.no(); }
  waiting = null;
  const b = e.target.querySelector("button"), now = turn; b.disabled = true; $("q").value = "";
  const body = el("div", {}, el("p", { textContent: "Looking it up…" })), box = el("div", { className: "qa" }, el("p", { className: "q", textContent: question }), body); $("answers").prepend(box);
  try {
    const r = await call("/api/ask", { person, items: items(), question, history: history.slice(-2) });
    if (now === turn) { body.replaceChildren(...(r.proposal ? [offer(r.proposal)] : rich(r.text)), ...(r.swaps || []).map(swapBox)); history.push({ question, answer: r.text.slice(0, 4000) }); }
  } catch (x) { body.replaceChildren(el("p", { textContent: [].concat(x)[0] })); }
  b.disabled = false; $("q").focus();
};

function showAvoid() {
  $("avoid-list").replaceChildren(...avoid.map(f => { const b = el("button", { type: "button", textContent: `${f} ×`, ariaLabel: `Allow ${f} again` }); b.onclick = () => { avoid = avoid.filter(x => x !== f); showAvoid(); changed(0); }; return el("li", {}, b); }));
}
function addAvoid(sure) {
  const text = $("avoid").value.trim().toLowerCase(); if (!text) { $("avoid-say").textContent = ""; return true; }
  const exact = foods.find(f => f.toLowerCase() === text), some = foods.filter(f => f.toLowerCase().includes(text)), f = exact || (sure && some.length === 1 ? some[0] : null);
  if (!f) { if (sure) $("avoid-say").textContent = some.length ? `Pick one: ${some.slice(0, 6).join(", ")}.` : `No dish here uses "${$("avoid").value.trim()}" by that name. Try another word.`; return false; }
  $("avoid").value = ""; $("avoid-say").textContent = ""; if (!avoid.includes(f)) { avoid.push(f); showAvoid(); changed(0); } return true;
}
$("avoid").addEventListener("input", e => { e.stopPropagation(); addAvoid(false); });
$("avoid").addEventListener("change", e => { e.stopPropagation(); addAvoid(true); });
$("avoid").addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); addAvoid(true); } });

let suggested = null;
form.addEventListener("input", e => {
  if (e.target.name === "kcal_by") {       // start from our number, so the box is never empty
    const own = e.target.value === "me"; $("own").hidden = !own;
    if (own && !form.elements.own_kcal.value) form.elements.own_kcal.value = suggested || 1600;
  }
});
form.addEventListener("input", e => {
  if (e.target.name === "lang") { try { localStorage.setItem("lang", e.target.value); } catch {} if (day) show(day); return; }          // only the words change, not the food
  changed(e.target.type === "number" ? 800 : 150);
});
form.onsubmit = async e => {
  e.preventDefault(); if (!addAvoid(true)) return $("avoid").focus();
  mine = true; await makePlan(); form.querySelector("[aria-invalid=true]")?.focus(); if (!form.querySelector("[aria-invalid=true]")) { $("day").scrollIntoView(); $("day").focus({ preventScroll: true }); }
};
$("other").onclick = () => { seed++; makePlan(); };
$("print").onclick = () => print();

// The details column is taller than most screens, so it scrolls to its end and then stays in view.
const stick = () => { $("rail").style.top = `${Math.min(0, innerHeight - $("rail").offsetHeight - 40)}px`; };
new ResizeObserver(stick).observe($("rail")); addEventListener("resize", stick);

(async () => {
  try { const l = localStorage.getItem("lang"), b = l && form.querySelector(`[name=lang][value="${CSS.escape(l)}"]`); if (b) b.checked = true; } catch {}
  try {
    const o = await call("/api/options"); foods = o.foods; mealNames = o.meal_names;
    const ticks = (name, list) => $(name).replaceChildren(...list.map(a => el("label", {}, el("input", { type: "checkbox", name, value: a }), a)));
    ticks("allergies", o.allergies); ticks("conditions", o.conditions);
    $("foods").replaceChildren(...foods.map(f => el("option", { value: f })));
    $("ask-how").textContent = (o.ai ? "Your question and plan are sent to an AI service, and every number in its answer is checked against our dish list. " : "Answers come straight from our dish list, without AI. ") + "Please don't type health or personal details.";
    makePlan();
  } catch (e) { refuse([].concat(e)); }
  call("/api/tests").then(r => {
    $("test-rows").replaceChildren(...r.rows.map(x => el("tr", {}, ...[x.test, x.target, x.result].map(t => el("td", { textContent: t })))));
    $("test-date").textContent = `Last run: ${r.date}. All test people are made up. Search first scored 48 of 50 on new questions, and one missing word was added after that.`;
  }).catch(() => {});
})();
