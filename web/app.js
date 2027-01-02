// Draws the page. All decisions (calories, allergies, dishes) are made on the server.
import start from "./start.js";     // the ready-made first day and the lists for the form, so the first visit asks the server for nothing
const $ = id => document.getElementById(id), form = $("form");
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const num = n => Math.round(n).toLocaleString("en-IN"), say = (n, unit) => `${num(n)} ${unit}`;
const NUTRIENTS = [["Calories", "kcal", "kcal"], ["Protein", "protein_g", "g"], ["Carbohydrates", "carbs_g", "g"], ["Fat", "fat_g", "g"], ["Fibre", "fibre_g", "g"], ["Iron", "iron_mg", "mg"],
  ["Calcium", "calcium_mg", "mg"], ["Zinc", "zinc_mg", "mg"], ["Magnesium", "magnesium_mg", "mg"], ["Folate", "folate_ug", "µg"], ["Vitamin C", "vitamin_c_mg", "mg"]];
const LIMITS = { age: [10, 100, "age"], height_cm: [100, 230, "height"], weight_kg: [25, 260, "weight"], target_kg: [25, 260, "target weight"] };
const foods = start.foods, mealNames = start.meal_names;
let avoid = [], day = null, person = null, seed = 0, turn = 0, mine = false, history = [], suggested = null;

const dots = () => { const d = el("span", { className: "dots" }, el("i"), el("i"), el("i")); d.ariaHidden = "true"; return d; };
function wait(text, tag = "p") {    // grey words with moving dots. The free server sleeps when nobody visits, so a long wait is explained
  const words = el("span", { textContent: text }), box = el(tag, { className: "wait" }, words, dots());
  setTimeout(() => { if (box.isConnected) words.textContent = "Still working. The server may be waking up, which can take a minute"; }, 7000);
  return box;
}

// What this browser remembers: the saved details, the day, and details that are typed but not saved yet.
const KEY = "aaj-ka-khana";
const memory = { read() { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } }, write(x) { try { localStorage.setItem(KEY, JSON.stringify({ ...memory.read(), ...x })); } catch {} }, clear() { try { localStorage.removeItem(KEY); localStorage.removeItem("lang"); } catch {} } };
const keep = refused => memory.write({ version: start.version, saved, person, seed, mine, day: refused ? null : day, refused: refused || null });

async function call(path, body) {
  let r;
  try { r = await fetch(path, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : undefined); }
  catch { throw ["The planner could not be reached. Check your internet and try again."]; }
  const data = await r.json().catch(() => null);
  if (r.ok && data !== null) return data;
  const d = data?.detail, lines = r.status === 422 && Array.isArray(d) ? ["Please check your details. One of them looks wrong."] : d ? [].concat(d) : ["Something went wrong on our side. Please try again."];
  throw Object.assign(lines, { refused: r.status === 409 });       // refused: these details must not get a plan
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


/* ---- the form: nothing happens to the day until Save ---- */
function snapshot() {
  const s = { avoid: [...avoid] };
  for (const i of form.elements) if (i.name) { if (i.type === "radio") { if (i.checked) s[i.name] = i.value; } else if (i.type === "checkbox") { s[i.name] ||= []; if (i.checked) s[i.name].push(i.value); } else s[i.name] = i.value; }
  if (s.kcal_by === "app") s.own_kcal = "";
  return s;
}
function restore(s) {
  for (const i of form.elements) if (i.name && i.name in s) { if (i.type === "radio") i.checked = i.value === s[i.name]; else if (i.type === "checkbox") i.checked = s[i.name].includes(i.value); else i.value = s[i.name]; }
  avoid = (s.avoid || []).filter(f => foods.includes(f)); fix();
}
let saved = null;
const same = (a, b) => Object.keys({ ...a, ...b }).every(k => JSON.stringify(a[k]) === JSON.stringify(b[k]));
function fix() {                     // parts of the form that depend on other parts
  const male = form.elements.sex.value === "Male", own = form.elements.kcal_by.value === "me", p = form.querySelector('[name=conditions][value^="Pregnant"]');
  if (p) { p.disabled = male; if (male) p.checked = false; p.closest("label").classList.toggle("off", male); }
  $("own").hidden = !own; if (own && !form.elements.own_kcal.value) form.elements.own_kcal.value = suggested || 1600;      // start from our number, so the box is never empty
  showAvoid();
}
function tell(text, bad) { $("save-say").className = bad ? "bad" : ""; $("save-say").textContent = text; }
function edited() {
  const now = snapshot(), off = !same(now, saved); form.classList.toggle("unsaved", off); tell(off ? "Not saved yet. Your day stays the same until you save." : ""); memory.write({ draft: off ? now : null });
}
function peek() {
  const p = person; $("peek-text").textContent = `${p.sex}, ${p.age}, ${p.weight_kg} to ${p.target_kg} kg, ${form.querySelector(`[name=diet][value="${CSS.escape(p.diet)}"]`).nextSibling.textContent}, ${p.region}`;
}
function open(on) { $("details").classList.toggle("open", on); $("peek").setAttribute("aria-expanded", on); $("peek-word").textContent = on ? "Close" : "Change"; }

const busy = text => { document.body.classList.toggle("busy", !!text); $("day").setAttribute("aria-busy", !!text); $("working").replaceChildren(...(text ? [wait(text, "span")] : [])); $("save").disabled = $("other").disabled = !!text; $("save").replaceChildren(...(text ? ["Working on it", dots()] : ["Save and update my day"])); };
function notes(lines, stop) { $("notes").className = stop ? "stop" : ""; $("notes").replaceChildren(...lines.map(t => el("p", { textContent: t }))); }
function refuse(lines) {            // no old plan may stay on screen when the new details are refused
  day = null; $("plan").hidden = true; $("title").textContent = "No plan for these details"; $("lead").textContent = ""; notes(lines, true);
}

async function makePlan(p, text) {  // true when there is a new day, or a clear refusal, on the screen
  const now = ++turn; busy(text);
  try {
    const d = await call("/api/plan", { person: p, seed }); if (now !== turn) return false;
    person = p; history = []; waiting = null; $("answers").replaceChildren(); busy(""); show(d); return true;
  } catch (e) {
    if (now !== turn) return false; busy("");
    if (e.refused) { person = p; refuse(e); return "refused"; }
    throw e;
  }
}

form.addEventListener("input", () => { fix(); edited(); });
form.onsubmit = async e => {
  e.preventDefault(); if (!addAvoid(true)) { tell("Pick a food from the list, or empty that box.", true); return $("avoid").focus(); }
  let p; try { p = read(); } catch (bad) { if (!Array.isArray(bad)) throw bad; tell(bad[0], true); return form.querySelector("[aria-invalid=true]")?.focus(); }
  const before = { saved, mine, seed }, food = JSON.stringify(p) !== JSON.stringify(person) || !day; mine = true; tell("");
  try {
    let done = true;
    if (food) { seed = 0; done = await makePlan(p, "Working out your meals"); if (!done) return; }
    saved = snapshot(); if (!food) show(day);                       // only the language changed, so the food stays
    form.classList.remove("unsaved"); memory.write({ draft: null }); keep(done === "refused" ? [...$("notes").children].map(x => x.textContent) : null); peek(); open(false); tell("Saved.");
    $("day").focus({ preventScroll: true }); scrollTo({ top: matchMedia("(min-width:60rem)").matches ? 0 : $("details").offsetTop - 8 });
  } catch (x) { ({ saved, mine, seed } = before); tell([].concat(x)[0]?.message || [].concat(x)[0], true); }
};
$("peek").onclick = () => open($("peek").getAttribute("aria-expanded") !== "true");
$("clear").onclick = () => { memory.clear(); form.reset(); first(); open(false); tell("Cleared. Your details are gone from this browser."); };

const items = () => day.meals.flatMap(m => m.dishes.map(d => ({ id: d.id, meal: m.meal, qty: d.qty })));


function show(d, focus) {
  day = d; $("plan").hidden = false; notes(d.notes); suggested = d.target.suggested;
  const t = d.target, p = person, go = p.target_kg === p.weight_kg ? `to stay at ${p.weight_kg}\u00a0kg` : `to go from ${p.weight_kg}\u00a0kg to ${p.target_kg}\u00a0kg`;
  $("title").textContent = mine ? "Your day" : "An example day";
  $("lead").textContent = mine ? `Home food ${go}${p.own_kcal ? `, on your own target of ${num(p.own_kcal)} kcal (we suggest ${num(t.suggested)})` : ""}. Tap a dish for its recipe, or to cook something else.`
    : `For a woman of ${p.age} who is ${p.height_cm} cm tall and wants ${go}. Fill in your details and save to get your own. Tap a dish for its recipe, or to cook something else.`;
  const fact = (name, k, unit, goal) => el("div", {}, el("dt", { textContent: name }), el("dd", {}, el("b", { textContent: say(d.totals[k], unit) }), el("small", { textContent: goal })));
  const least = k => `At least ${num(t[k])} g`;
  $("totals").replaceChildren(fact("Calories", "kcal", "kcal", `Goal ${num(t.kcal)}`), fact("Protein", "protein_g", "g", least("protein_g")), fact("Carbs", "carbs_g", "g", least("carbs_g")), fact("Fat", "fat_g", "g", `Up to ${num(t.fat_max_g)} g`), fact("Fibre", "fibre_g", "g", least("fibre_g")));
  $("meals").replaceChildren(...d.meals.map(meal));
  const limit = (name, got, most, slack) => el("tr", {}, el("td", { textContent: name }), el("td", { className: "n", textContent: say(got, "g") }), el("td", { className: "n", textContent: `up to ${most} g` }), el("td", { className: got > most + slack + .5 ? "short" : "", textContent: got > most + slack + .5 ? `${say(got - most, "g")} over` : "Within limit" }));
  $("nutrients").replaceChildren(...NUTRIENTS.map(([name, k, unit]) => {
    const got = d.totals[k], goal = t[k]; let text = "", short = false;
    if (k === "kcal") text = "Within 5%"; else if (goal) { short = got < goal * .97; text = got >= goal ? "Met" : short ? `${say(goal - got, unit)} short` : "Nearly met"; }
    if (k === "kcal" && Math.abs(got - goal) > goal * .05 + .5) text = "Off by more than 5%";
    if (k === "fat_g") return limit(name, got, t.fat_max_g, .05 * t.fat_max_g);          // a day may have 5% more calories than the goal, and so 5% more fat
    return el("tr", {}, el("td", { textContent: name }), el("td", { className: "n", textContent: say(got, unit) }), el("td", { className: "n", textContent: goal ? say(goal, unit) : "Not set" }), el("td", { className: short ? "short" : "", textContent: text }));
  }), ...(t.oil_g ? [limit("Cooking oil and ghee", d.totals.oil_g, t.oil_g, 0)] : []));
  $("fibre-note").hidden = !(t.fibre_g && d.totals.fibre_g >= 1.5 * t.fibre_g);
  if (focus !== undefined) document.querySelector(`[data-row="${focus}"]`)?.focus();
  if (mine && saved) keep();
}

function meal(m) {
  const lang = saved.lang, name = mealNames[lang]?.[m.meal];          // English alone, or the chosen language with English under it
  const h = name ? el("h2", {}, el("div", { lang, textContent: name }), el("span", { textContent: m.meal })) : el("h2", { textContent: m.meal });
  return el("div", { className: "meal" }, el("div", { className: "meal-head" }, h, el("span", { textContent: say(m.dishes.reduce((a, d) => a + d.kcal, 0), "kcal") })), ...m.dishes.map(dish));
}

function dish(d) {
  const mark = { Veg: ["veg.svg", "Vegetarian"], Egg: ["nonveg.svg", "Has egg"], "Non-veg": ["nonveg.svg", "Non-vegetarian"] }[d.diet];
  const b = el("button", { type: "button", className: "row" }, el("img", { src: mark[0], alt: mark[1], width: 14, height: 14 }), el("span", { className: "who" }, el("b", { textContent: d.dish }), el("small", { textContent: d.uses ? `${d.serving}, ${d.uses}` : d.serving })),
    el("span", { className: "n" }, el("span", { textContent: `${d.kcal} kcal` }), el("small", { textContent: `${d.protein_g} g protein` })));
  b.dataset.row = d.row; b.setAttribute("aria-expanded", "false");
  const box = el("div", { className: "dish" }, el("h3", {}, b)); let inside = null;
  b.onclick = () => {
    const open = b.getAttribute("aria-expanded") !== "true"; b.setAttribute("aria-expanded", open);
    if (!inside) box.append(inside = recipe(d)); inside.hidden = !open;
  };
  return box;
}

function recipe(d) {
  const swaps = el("div", { className: "instead" }, wait("Looking for dishes that fit", "span"));
  const facts = (d.contains.length ? `Contains ${d.contains.join(", ").toLowerCase()}. ` : "") + (d.checked ? `Published recipe${d.less_oil ? ", made here with less oil" : ""}. ` : "Weights drafted by AI, not yet checked by a dietitian.");
  const left = el("div", {}, el("h4", { textContent: `For ${d.portion}, raw weight` }), el("ul", {}, ...d.ingredients.map(([n, g, m]) => el("li", {}, el("span", {}, n, ...(g && m ? [el("small", { textContent: ` ${m}` })] : [])), el("span", { textContent: g ? `${g} g` : m })))));
  const right = el("div", { className: "how" }, el("h4", { textContent: `How to make it, ${d.time}` }), el("p", { textContent: d.method }), el("p", { className: "small", textContent: facts }));
  const wide = el("div", { className: "wide instead-box" }, el("h4", { textContent: "Or cook this instead" }), swaps);
  const now = turn, mineDay = day;
  const put1 = async (o, b) => {                 // puts the picked dish in this place
    if (day !== mineDay) return;
    const next = items(); next[d.row] = { id: o.id, meal: next[d.row].meal, qty: o.qty }; b.disabled = true; b.append(dots());
    try { const fresh = await call("/api/day", { person, items: next }); if (now === turn && day === mineDay) show(fresh, d.row); } catch (e) { b.disabled = false; b.querySelector(".dots")?.remove(); notes([].concat(e)); }
  };
  const box = el("input", { type: "search", maxLength: 60, placeholder: "Any dish or food, like poha or palak", autocomplete: "off" }), list = el("div", { className: "found" }), line = el("p", { className: "small" }); line.setAttribute("role", "status");
  let typing = 0, asked = 0;
  const look = async () => {
    const q = box.value.trim(), mine = ++asked; if (q.length < 2) { list.replaceChildren(); line.textContent = ""; return; }
    line.replaceChildren(wait(`Searching for “${q}”`, "span"));
    try {
      const r = await call("/api/find", { person, items: items(), row: d.row, q }); if (mine !== asked || day !== mineDay) return;
      line.textContent = r.note;
      list.replaceChildren(...r.dishes.map(o => {
        const mark = o.diet === "Veg" ? ["veg.svg", "Vegetarian"] : ["nonveg.svg", o.diet === "Egg" ? "Has egg" : "Non-vegetarian"];
        const b = el("button", { type: "button", disabled: o.blocked }, el("img", { src: mark[0], alt: mark[1], width: 14, height: 14 }), el("span", {}, el("b", { textContent: o.dish }), el("small", { textContent: `${o.what}. ${o.serving}, ${o.kcal} kcal` }), ...(o.say ? [el("small", { className: "say", textContent: o.say })] : [])), el("span", { className: "n", textContent: `Day ${o.day_kcal.toLocaleString("en-IN")} kcal` }));
        b.onclick = () => put1(o, b); return b;
      }));
    } catch (e) { if (mine === asked) line.textContent = [].concat(e)[0]; }
  };
  box.oninput = () => { clearTimeout(typing); typing = setTimeout(look, 300); }; box.onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); clearTimeout(typing); look(); } };
  wide.append(el("label", { className: "find" }, "Or search for any dish", box), line, list);
  call("/api/swaps", { person, items: items(), row: d.row }).then(list => {
    swaps.replaceChildren(...(list.length ? list.map(o => {
      const b = el("button", { type: "button" }, el("b", { textContent: o.dish }), el("small", { textContent: `${o.serving}, ${o.kcal} kcal${o.day_kcal ? `. Your day becomes ${o.day_kcal.toLocaleString("en-IN")} kcal` : ""}` }));
      b.onclick = () => put1(o, b);
      return b;
    }) : [el("span", { textContent: "No other dish fits this day." })]));
  }).catch(e => swaps.replaceChildren(el("span", { textContent: [].concat(e)[0] })));
  const has = el("div", { className: "wide" }, el("h4", { textContent: `What you get from ${d.serving}` }), el("dl", { className: "macros" }, ...[["Calories", d.kcal, "kcal"], ["Protein", d.protein_g, "g"], ["Carbs", d.carbs_g, "g"], ["Fat", d.fat_g, "g"], ["Fibre", d.fibre_g, "g"]].map(([name, v, unit]) => el("div", {}, el("dt", { textContent: name }), el("dd", { textContent: say(v, unit) })))));
  return el("div", { className: "recipe" }, has, left, right, wide);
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
function setForm(p) {               // the form must show the same choices as the plan. Other typing that is not saved yet stays as it is
  const own = p.own_kcal !== null, now = { diet: p.diet, avoid: [...p.avoid], kcal_by: own ? "me" : "app", own_kcal: own ? String(p.own_kcal) : "" };
  saved = { ...saved, ...now }; restore({ ...snapshot(), ...now }); edited();
}
async function put(p, next) {
  const now = turn, fresh = await call("/api/day", { person: p, items: next });
  if (now !== turn) return false;
  person = p; mine = true; setForm(p); show(fresh); peek(); return true;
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
    yes.disabled = no.disabled = true; yes.replaceChildren("Changing your day", dots()); const old = { p: person, items: items() };
    try {
      if (!await put({ ...person, ...x.person }, x.items)) return end("Your plan has changed since this answer. Please ask again.");
      const after = day, undo = el("button", { type: "button", className: "plain", textContent: "Undo" });
      undo.onclick = async () => { if (day !== after) return end("Your plan has changed since then, so this cannot be undone here."); undo.disabled = true; try { if (await put(old.p, old.items)) end("Undone. Your earlier day is back."); } catch (e) { undo.disabled = false; notes([].concat(e)); } };
      end("Done. Your day has changed.", undo);
    } catch (e) { yes.disabled = no.disabled = false; yes.textContent = "Yes, change my day"; box.append(el("p", { className: "small", textContent: [].concat(e)[0] })); }
  };
  yes.onclick = go; no.onclick = () => end("Okay, your day stays as it was.");
  waiting = { go, no: no.onclick }; box.append(head, rows, ...x.notes.map(t => el("p", { className: "small", textContent: t })), el("div", { className: "choose" }, yes, no)); return box;
}
const YES = /^\s*(yes|yes please|yeah|yep|ok|okay|sure|do it|go ahead|haan?|ho|hoy|avunu|sare|हां|हाँ|हो|होय|అవును|సరే)[\s.!]*$/i, NO = /^\s*(no|no thanks|nope|cancel|nahi|nahin|nako|vaddu|नहीं|नको|వద్దు)[\s.!]*$/i;

$("q").oninput = () => { $("q").removeAttribute("aria-invalid"); $("q-say").textContent = ""; };
$("ask-form").onsubmit = async e => {
  e.preventDefault(); const question = $("q").value.trim();
  if (!question) { $("q").value = ""; $("q").setAttribute("aria-invalid", "true"); $("q-say").textContent = "Type something first, like a dish, a food or a question, and I will look it up."; return $("q").focus(); }
  if (!day) return;
  if (waiting && (YES.test(question) || NO.test(question))) { $("q").value = ""; return YES.test(question) ? waiting.go() : waiting.no(); }
  waiting = null;
  const b = $("ask-go"), now = turn, short = question.length > 48 ? question.slice(0, 45).trimEnd() + "…" : question; b.disabled = true; b.ariaLabel = "Looking it up"; b.replaceChildren(dots()); $("q").value = "";
  const body = el("div", {}, wait(`Looking up “${short}”`)), box = el("div", { className: "qa" }, el("p", { className: "q", textContent: question }), body); $("answers").prepend(box);
  try {
    const r = await call("/api/ask", { person, items: items(), question, history: history.slice(-2) });
    if (now === turn) { body.replaceChildren(...(r.proposal ? [offer(r.proposal)] : rich(r.text)), ...(r.swaps || []).map(swapBox)); history.push({ question, answer: r.text.slice(0, 4000) }); }
  } catch (x) { body.replaceChildren(el("p", { textContent: [].concat(x)[0] })); }
  b.disabled = false; b.ariaLabel = null; b.textContent = "Ask"; $("q").focus();
};

function showAvoid() {
  $("avoid-list").replaceChildren(...avoid.map(f => { const b = el("button", { type: "button", textContent: `${f} ×`, ariaLabel: `Allow ${f} again` }); b.onclick = () => { avoid = avoid.filter(x => x !== f); showAvoid(); edited(); }; return el("li", {}, b); }));
}
function addAvoid(sure) {
  const text = $("avoid").value.trim().toLowerCase(); if (!text) { $("avoid-say").textContent = ""; return true; }
  const exact = foods.find(f => f.toLowerCase() === text), some = foods.filter(f => f.toLowerCase().includes(text)), f = exact || (sure && some.length === 1 ? some[0] : null);
  if (!f) { if (sure) $("avoid-say").textContent = some.length ? `Pick one: ${some.slice(0, 6).join(", ")}.` : `No dish here uses "${$("avoid").value.trim()}" by that name. Try another word.`; return false; }
  $("avoid").value = ""; $("avoid-say").textContent = ""; if (!avoid.includes(f)) { avoid.push(f); showAvoid(); edited(); } return true;
}
$("avoid").addEventListener("input", e => { e.stopPropagation(); addAvoid(false); });
$("avoid").addEventListener("change", e => { e.stopPropagation(); addAvoid(true); });
$("avoid").addEventListener("keydown", e => { if (e.key === "Enter") { e.preventDefault(); addAvoid(true); } });


$("other").onclick = async () => { const old = seed; seed++; try { if (await makePlan(person, "Finding a different day") === true && mine) keep(); } catch (e) { seed = old; notes([].concat(e)); } };
$("print").onclick = () => print();

const theme = t => { document.documentElement.dataset.theme = t; $("theme").textContent = t === "dark" ? "Light" : "Dark"; $("theme").ariaLabel = `Switch to ${t === "dark" ? "light" : "dark"} mode`; };
theme(document.documentElement.dataset.theme);
$("theme").onclick = () => { const t = document.documentElement.dataset.theme === "dark" ? "light" : "dark"; theme(t); try { localStorage.setItem("theme", t); } catch {} };

/* ---- the first thing on the screen ---- */
const ticks = (name, tag) => $(name).replaceChildren(...start[name].map(a => el("label", {}, el("input", { type: "checkbox", name, value: a }), tag ? el(tag, { textContent: a }) : a)));
ticks("allergies", "span"); ticks("conditions");
$("foods").replaceChildren(...foods.map(f => el("option", { value: f })));
$("test-rows").replaceChildren(...start.tests.rows.map(x => el("tr", {}, ...[x.test, x.target, x.result].map(t => el("td", { textContent: t })))));
$("test-date").textContent = `Last run: ${start.tests.date}. All test people are made up. Search first scored 48 of 50 on new questions, and one missing word was added after that.`;

function first() {                  // a new visitor: the ready-made day, with no call to the server
  turn++; busy(""); avoid = []; fix(); saved = snapshot(); person = start.person; seed = start.seed; mine = false; history = []; waiting = null; $("answers").replaceChildren(); form.classList.remove("unsaved"); show(start.day); peek();
}
async function back(m) {            // someone who saved before: their own details and their own day
  restore(m.saved); saved = snapshot(); person = m.person; seed = m.seed; mine = true; if (m.day) suggested = m.day.target.suggested;
  if (m.refused) refuse(m.refused);
  else if (m.day && m.version === start.version) show(m.day);
  else {                            // the dish list has changed since then, so the day is worked out again
    busy("Getting your day ready"); try { const now = turn, fresh = await call("/api/day", { person, items: m.day.meals.flatMap(x => x.dishes.map(d => ({ id: d.id, meal: x.meal, qty: d.qty }))) }); if (now === turn) { busy(""); show(fresh); } }
    catch { try { await makePlan(person, "Getting your day ready"); } catch (e) { notes([].concat(e)); } }
  }
  peek();
}
const m = memory.read();
try { if (m.saved && m.person) await back(m); else first(); } catch { memory.clear(); form.reset(); first(); }
if (m.draft) { restore(m.draft); edited(); }
