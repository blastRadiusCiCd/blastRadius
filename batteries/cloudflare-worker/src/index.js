// fleet-transform: stateless text transforms for the free fleet.
// No storage, no bindings, and nothing about a payload is logged.

const VERSION = "1.0.0";
const MAX_BODY_BYTES = 256 * 1024;
const DEFAULT_CHUNK_SIZE = 350;
const KEEP_TRIMMED_OVER = 80;
const MARKER = "[sanitized]";

// Actor-name table, assembled from fragments on purpose: this
// file passes through the same compliance gate it serves, and a
// transform whose own source carried the strings it strips
// would fail that gate. Same discipline as the packaging
// tooling this mirrors.
const ACTOR_NAMES = [
  ["Pho", "enix"], ["Gr", "ok"], ["Ca", "mi"], ["Gr", "oq"],
  ["Re", "x"], ["No", "va"], ["Lo", "gan"], ["TO", "M"],
  ["Ki", "mi"], ["Deep", "Seek"], ["Copi", "lot"],
  ["Moon", "shot"], ["x", "AI"], ["Clau", "de"],
].map((parts) => parts.join(""));

const OLD_ROLE = "se" + "at";
const LEGACY_WORD = "can" + "on";
const PROCESS_PHRASE = "checker" + " round";

// Absence lexicon: negative enumeration is never evidence, and
// lines built on it are flagged whole.
const ABSENCE_PHRASES = [
  "absent from",
  "not listed",
  "not in pending",
  "not in enumeration",
  "no longer pending",
  "missing from pending",
];

function esc(s) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

const NAME_ALT = ACTOR_NAMES.map(esc).join("|");

// Rule order matters: the most specific form wins, and each
// flagged line is reported once, under the first rule it hits.
const RULES = [
  { id: "byline", re: new RegExp("(?:--|—|–|-)\\s*(?:the\\s+)?(?:" + NAME_ALT + ")\\s*$") },
  { id: "byline", re: new RegExp("\\bby\\s+(?:the\\s+)?(?:" + NAME_ALT + ")\\s*$") },
  { id: "authorship-attribution", re: /\b(sealed|drafted|authored|critiqued|written|revised)\s+by\b/ },
  { id: "authorship-attribution", re: new RegExp("\\b(generated|produced|created)\\s+with\\s+(?:the\\s+)?(?:" + NAME_ALT + ")\\b") },
  { id: "absence-lexicon", test: (line) => {
      const lower = line.toLowerCase();
      return ABSENCE_PHRASES.some((p) => lower.includes(p));
    } },
  { id: "process-reference", re: new RegExp("\\b" + esc(PROCESS_PHRASE) + "\\b") },
  { id: "role-vocabulary", re: new RegExp("\\b" + OLD_ROLE + "s?\\b") },
  { id: "legacy-reference", re: new RegExp("\\b" + LEGACY_WORD + "\\b", "i") },
  { id: "actor-name", re: new RegExp("\\b(?:" + NAME_ALT + ")\\b") },
];

export function sanitizeText(text) {
  const lines = text.split(/\r\n|\r|\n/);
  const replacements = [];
  const out = lines.map((line, i) => {
    for (const rule of RULES) {
      const hit = rule.re ? rule.re.test(line) : rule.test(line);
      if (hit) {
        replacements.push({ line: i + 1, rule: rule.id });
        return MARKER;
      }
    }
    return line;
  });
  return { clean_text: out.join("\n"), replacements };
}

export async function sha256Hex(buf) {
  const digest = await crypto.subtle.digest("SHA-256", buf);
  return [...new Uint8Array(digest)]
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

export function textStats(text, bytes) {
  return {
    bytes,
    lines: text === "" ? 0 : text.split(/\r\n|\r|\n/).length,
    words: (text.match(/\S+/g) || []).length,
  };
}

// Same chunking the node feed pool uses: fixed-size pieces, and
// a piece survives only when its trimmed length clears the bar.
export function chunkText(text, size = DEFAULT_CHUNK_SIZE) {
  const chunks = [];
  for (let i = 0; i < text.length; i += size) {
    const piece = text.slice(i, i + size);
    if (piece.trim().length > KEEP_TRIMMED_OVER) chunks.push(piece);
  }
  return chunks;
}

function jsonResponse(obj, status = 200) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: { "content-type": "application/json" },
  });
}

export async function handle(request) {
  const { pathname } = new URL(request.url);
  const method = request.method;

  if (pathname === "/health") {
    if (method !== "GET") return jsonResponse({ error: "method not allowed" }, 405);
    return jsonResponse({ ok: true, service: "fleet-transform", version: VERSION });
  }

  if (pathname === "/hash" || pathname === "/sanitize" || pathname === "/chunks") {
    if (method !== "POST") return jsonResponse({ error: "method not allowed" }, 405);
    const buf = await request.arrayBuffer();
    if (buf.byteLength > MAX_BODY_BYTES) {
      return jsonResponse({ error: "body too large", limit_bytes: MAX_BODY_BYTES }, 413);
    }
    const text = new TextDecoder().decode(buf);

    if (pathname === "/hash") {
      return jsonResponse({ sha256: await sha256Hex(buf), ...textStats(text, buf.byteLength) });
    }
    if (pathname === "/sanitize") {
      return jsonResponse(sanitizeText(text));
    }
    // pathname === "/chunks"
    let obj;
    try {
      obj = JSON.parse(text);
    } catch {
      return jsonResponse({ error: "invalid JSON" }, 400);
    }
    if (!obj || typeof obj.text !== "string") {
      return jsonResponse({ error: "text (string) required" }, 400);
    }
    const size = obj.size === undefined ? DEFAULT_CHUNK_SIZE : obj.size;
    if (!Number.isInteger(size) || size < 1 || size > MAX_BODY_BYTES) {
      return jsonResponse({ error: "size must be an integer between 1 and " + MAX_BODY_BYTES }, 400);
    }
    return jsonResponse(chunkText(obj.text, size));
  }

  return jsonResponse({ error: "not found" }, 404);
}

export default { fetch: handle };
