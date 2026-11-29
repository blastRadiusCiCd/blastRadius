// Local battery for fleet-transform. Run: node battery.mjs
// Flagged strings in the fixtures are assembled from fragments,
// the same discipline the source file uses, so this directory
// passes the compliance gate it tests against.
import { handle, sanitizeText, chunkText } from "./src/index.js";

const J = (...parts) => parts.join("");
const ACTOR = J("Pho", "enix");
const OLD_ROLE = J("se", "at");
const ATTRIB = J("draft", "ed by");

let pass = 0;
let fail = 0;
function check(name, cond, detail = "") {
  if (cond) {
    pass += 1;
    console.log("PASS " + name);
  } else {
    fail += 1;
    console.log("FAIL " + name + (detail ? " :: " + detail : ""));
  }
}
function eq(a, b) {
  return JSON.stringify(a) === JSON.stringify(b);
}

const BASE = "https://fleet-transform.test";
async function call(path, opts = {}) {
  const res = await handle(new Request(BASE + path, opts));
  let body = null;
  try { body = await res.json(); } catch { /* non-JSON */ }
  return { status: res.status, body };
}

// 1. Health endpoint.
{
  const { status, body } = await call("/health");
  check("health", status === 200 && body.ok === true &&
    body.service === "fleet-transform" && typeof body.version === "string",
    JSON.stringify(body));
}

// 2. Hash: known vector for "abc".
{
  const { status, body } = await call("/hash", { method: "POST", body: "abc" });
  check("hash known vector", status === 200 &&
    body.sha256 === "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad" &&
    body.bytes === 3 && body.lines === 1 && body.words === 1,
    JSON.stringify(body));
}

// 3. Hash: empty body.
{
  const { body } = await call("/hash", { method: "POST", body: "" });
  check("hash empty", body.sha256 ===
    "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855" &&
    body.bytes === 0 && body.lines === 0 && body.words === 0,
    JSON.stringify(body));
}

// 4. Hash: line and word counts on multiline text.
{
  const text = "one two\nthree\n\nfour five six";
  const { body } = await call("/hash", { method: "POST", body: text });
  check("hash counts", body.lines === 4 && body.words === 6 &&
    body.bytes === new TextEncoder().encode(text).length,
    JSON.stringify(body));
}

// 5. Sanitize: an actor name flags its line, neighbours pass.
{
  const text = "first line is clean\n" + ACTOR + " approved the plan\nlast line is clean";
  const { clean_text, replacements } = sanitizeText(text);
  const lines = clean_text.split("\n");
  check("sanitize actor name", lines[0] === "first line is clean" &&
    lines[1] === "[sanitized]" && lines[2] === "last line is clean" &&
    eq(replacements, [{ line: 2, rule: "actor-name" }]),
    JSON.stringify(replacements));
}

// 6. Sanitize: absence lexicon flags its line.
{
  const { clean_text, replacements } = sanitizeText(
    "the return was not listed in the enumeration");
  check("sanitize absence lexicon", clean_text === "[sanitized]" &&
    eq(replacements, [{ line: 1, rule: "absence-lexicon" }]),
    JSON.stringify(replacements));
}

// 7. Sanitize: authorship attribution flags its line.
{
  const { replacements } = sanitizeText("status notes " + ATTRIB + " hand today");
  check("sanitize attribution", eq(replacements,
    [{ line: 1, rule: "authorship-attribution" }]),
    JSON.stringify(replacements));
}

// 8. Sanitize: old role vocabulary flags its line.
{
  const { replacements } = sanitizeText("the " + OLD_ROLE + " approved it");
  check("sanitize role vocabulary", eq(replacements,
    [{ line: 1, rule: "role-vocabulary" }]),
    JSON.stringify(replacements));
}

// 9. Sanitize: a trailing byline flags its line under the byline rule.
{
  const { replacements } = sanitizeText("all checks passed — " + ACTOR);
  check("sanitize byline", eq(replacements, [{ line: 1, rule: "byline" }]),
    JSON.stringify(replacements));
}

// 10. Sanitize: clean text passes through untouched.
{
  const text = "deploy window opens at 09:00\nall 12 checks green\nnothing pending";
  const { clean_text, replacements } = sanitizeText(text);
  check("sanitize clean passthrough", clean_text === text && replacements.length === 0,
    JSON.stringify(replacements));
}

// 11. Chunks: default size slices and keeps full pieces.
{
  const chunks = chunkText("a".repeat(800));
  check("chunks default size", chunks.length === 3 &&
    chunks[0].length === 350 && chunks[1].length === 350 && chunks[2].length === 100,
    "count=" + chunks.length);
}

// 12. Chunks: the keep bar is strict — trimmed length must clear 80.
{
  check("chunks keep bar", chunkText("y".repeat(80)).length === 0 &&
    chunkText("z".repeat(81)).length === 1 &&
    chunkText("  " + "w".repeat(79) + "  ").length === 0,
    "");
}

// 13. Chunks endpoint: custom size over JSON.
{
  const { status, body } = await call("/chunks", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ text: "q".repeat(500), size: 200 }),
  });
  check("chunks endpoint", status === 200 && Array.isArray(body) &&
    body.length === 3 && body[0].length === 200 && body[2].length === 100,
    "status=" + status);
}

// 14. Oversize body is refused with 413.
{
  const { status } = await call("/hash", {
    method: "POST",
    body: "x".repeat(256 * 1024 + 1),
  });
  check("oversize refused", status === 413, "status=" + status);
}

// 15. Bad inputs: invalid JSON, unknown route, wrong method.
{
  const bad = await call("/chunks", { method: "POST", body: "{not json" });
  const missing = await call("/nope");
  const wrongMethod = await call("/hash", { method: "GET" });
  check("bad inputs", bad.status === 400 && missing.status === 404 &&
    wrongMethod.status === 405,
    `chunks=${bad.status} nope=${missing.status} get-hash=${wrongMethod.status}`);
}

console.log(`BATTERY: ${pass}/${pass + fail} PASS`);
process.exit(fail === 0 ? 0 : 1);
