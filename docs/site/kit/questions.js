// The walk-through's questions: which ones a job is asked, what is wrong with an answer, and how an answer
// reads back. No page and no figures of its own, so tests/test_walks.py runs it as the page does.
// The shape of a guide's questions is at the top of kit/guide.js.

export const isFields = (value) => value !== null && typeof value === "object";

/** Only what this job is asked: an answer to a question it no longer needs stays put, unused. */
export function given(guide, answers) {
  const out = {};
  for (const q of guide.questions) if ((!q.when || q.when(out)) && q.id in answers) out[q.id] = answers[q.id];
  if ("said" in answers) out.said = answers.said;
  return out;
}

export function asked(guide, answers) {
  const known = given(guide, answers);
  return guide.questions.filter((q) => !q.when || q.when(known));
}

const upper = (text) => text[0].toUpperCase() + text.slice(1);

/** The number typed in a box: a comma is fine, anything else that isn't a number is NaN. Undefined when it is empty. */
export function typed(text) {
  const plain = String(text).trim().replace(/,/g, "");
  if (plain === "") return undefined;
  return /^-?(\d+\.?\d*|\.\d+)$/.test(plain) ? Number(plain) : NaN;
}

/** What is wrong with one field's number, in words, or "". */
export function wrongField(f, v, named = "") {
  const say = (text) => (named ? `${named}: ${text}` : upper(text));
  if (v === undefined) return f.optional ? "" : say("type a number.");
  if (!Number.isFinite(v)) return say("that isn't a number.");
  if (f.whole && !Number.isInteger(v)) return say("use a whole number.");
  if (v < f.min || v > f.max) return say(`this takes ${f.min.toLocaleString("en-US")} to ${f.max.toLocaleString("en-US")}${f.unit ? ` ${f.unit}` : ""}.`);
  return "";
}

/** What is wrong with an answer, in words, or "". answers is what given() returned. */
export function wrongWith(q, value, answers) {
  if (!isFields(value)) return q.options && q.options(answers).some((o) => o.value === value) ? "" : "Pick one.";
  if (!q.fields) return "Pick one.";
  const fields = q.fields(answers);
  for (const f of fields) {
    const wrong = wrongField(f, value[f.id], fields.length > 1 ? f.label : "");
    if (wrong) return wrong;
  }
  return (q.check && q.check(value, answers)) || "";
}

/** Two answers that say the same thing, whichever order the boxes were typed in. */
export function sameAnswer(a, b) {
  if (!isFields(a) || !isFields(b)) return a === b;
  return [...new Set([...Object.keys(a), ...Object.keys(b)])].every((k) => a[k] === b[k]);
}

/** The first question still to answer, or undefined when the job is complete. */
export function firstOpen(guide, answers) {
  const known = given(guide, answers);
  return asked(guide, answers).find((q) => !(q.id in known) || wrongWith(q, known[q.id], known));
}

/** The answer as the person gave it, for "What you told me". */
export function told(guide, q, answers) {
  const known = given(guide, answers), value = known[q.id];
  if (!isFields(value)) {
    const o = (q.options ? q.options(known) : []).find((x) => x.value === value);
    return o ? o.told || o.label : "";
  }
  if (q.told) return q.told(known);
  const fields = q.fields(known).filter((f) => value[f.id] !== undefined);
  const many = q.fields(known).length > 1;
  return fields.map((f) => `${many ? `${f.label} ` : ""}${value[f.id].toLocaleString("en-US", { maximumFractionDigits: 6 })}${f.unit ? ` ${f.unit}` : ""}`).join(", ");
}

/** One answer as a link gives it, from [box, text] pairs: one of the question's own choices, or numbers for its boxes. Else undefined. */
function linked(q, all, known) {
  const plain = (v) => String(v).toLowerCase();
  const found = all.length === 1 && !all[0][0] && q.options && q.options(known).find((o) => plain(o.value) === plain(all[0][1]));
  if (found) return found.value;
  const fields = q.fields ? q.fields(known) : [], value = {};
  for (const [box, text] of all) {
    const f = fields.find((x) => (fields.length > 1 ? x.id === box : !box));
    if (!f || f.id in value) return undefined;
    value[f.id] = typed(text);
  }
  return !fields.length || wrongWith(q, value, known) ? undefined : value;
}

/**
 * Answers that came in the card's address, after the #: "#pipe=EMT&size=3/4&count=12". A browser never sends that
 * part to a server. The names are this guide's own question ids and the values its own choices, so someone's agent
 * can write the link by hand. Null when it holds none. An answer the card doesn't offer is never swapped for a near
 * one: it comes back in `unread`, and the question is asked. A question with one box to type in takes the number
 * ("feet=300"); one with several names the box too ("load.kva=62").
 */
export function fromLink(guide, hash) {
  const said = new URLSearchParams(String(hash || "").replace(/^#/, "").replace(/\+/g, "%2B"));
  // What it says about one question, as [box, text] pairs; the box is "" when only the question is named.
  const about = (q) => [...said].filter(([n]) => n === q.id || n.startsWith(`${q.id}.`)).map(([n, text]) => [n.slice(q.id.length + 1), text.trim()]);
  if (said.has("job") || !guide.questions.some((q) => about(q).length)) return null;
  const answers = {}, unread = [];
  for (const q of guide.questions) {
    const all = about(q);
    if (!all.length || (q.when && !q.when(given(guide, answers)))) continue;
    const value = linked(q, all, given(guide, answers));
    if (value !== undefined) answers[q.id] = value;
    else unread.push({ id: q.id, said: all.map(([, text]) => text).join(", ").slice(0, 40) });
  }
  return { answers, unread };
}
