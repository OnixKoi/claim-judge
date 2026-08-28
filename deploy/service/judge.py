#!/usr/bin/env python3
"""
judge.py — the core "judgment layer" micro-service (Prong B engine).

Takes items (claims / content / leads / chunks) and returns structured judgment:
  verdict, confidence, quality(0-1), dedup_hash, spam_probability(0-1),
  categories[], suggested_action, gloss.
Runs entirely on the FREE local Qwen via llama-server (no paid LLM, no API key).

Usage:
  echo '[{"text":"...","type":"claim"}]' | python3 judge.py --items-stdin
Reads stdin JSON, writes stdout JSON. Uses response_format json_object to
force JSON; robustly strips ```json fences + think blocks before parsing.
"""
import json, sys, urllib.request, hashlib, re

LLAMA = "http://127.0.0.1:8080/v1/chat/completions"
MODEL = "local"

SYSTEM = (
    "You are a rigorous automated judge for AI agents. For EACH input item, judge it and "
    "return ONLY valid JSON (no fences, no prose, no think block) for ALL items in one object "
    "keyed by index, EXACTLY matching this shape per item:\n"
    '{"verdict":"true|false|partially_true|insufficient_evidence","confidence":0.0,'
    '"quality":0.0,"dedup_hash":"string","spam_probability":0.0,'
    '"categories":["string"],"suggested_action":"string","gloss":"string"}'
)

def gen(prompt):
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.0,
        "max_tokens": 600,
        "response_format": {"type": "json_object"},
    }
    req = urllib.request.Request(LLAMA, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = json.loads(r.read().decode())
    return data["choices"][0]["message"]["content"]

def extract_json(text):
    """Robustly recover a JSON object from LLM output that may be fenced/think-wrapped."""
    # strip code fences
    text = re.sub(r"```(?:json)?", "", text)
    text = re.sub(r"</?think>", "", text)
    # find first balanced {...}
    start = text.find("{")
    if start < 0:
        return None
    depth = 0
    for i in range(start, len(text)):
        c = text[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                candidate = text[start:i+1]
                try:
                    return json.loads(candidate)
                except Exception:
                    return None
    return None

def dedup_hash(text):
    n = re.sub(r"\s+", " ", (text or "").strip().lower())
    return hashlib.sha1(n.encode()).hexdigest()[:16]

def judge_items(items):
    # batch all items into one prompt so the LLM returns them together (cheaper/faster)
    inp = json.dumps([{"i": i, "type": it.get("type", "content"), "text": it.get("text", "")}
                      for i, it in enumerate(items)], ensure_ascii=False)
    prompt = "Judge these items and return JSON keyed by integer index:\n" + inp
    raw = gen(prompt)
    parsed = extract_json(raw)
    if parsed is None:
        return {"results": [{"index": i, "error": "llm_parse_failed", "raw": raw[:400]}
                            for i in range(len(items))], "ok": False}
    out = []
    for i, it in enumerate(items):
        j = parsed.get(str(i)) or parsed.get(i) or {}
        h = dedup_hash(j.get("dedup_hash") or it.get("text", ""))
        out.append({
            "index": i,
            "verdict": j.get("verdict", "insufficient_evidence"),
            "confidence": float(j.get("confidence", 0.0)),
            "quality": float(j.get("quality", 0.0)),
            "dedup_hash": h,
            "spam_probability": float(j.get("spam_probability", 0.0)),
            "categories": j.get("categories", []),
            "suggested_action": j.get("suggested_action", ""),
            "gloss": j.get("gloss", ""),
        })
    return {"results": out, "ok": True, "source": "local-qwen-3.8b", "count": len(out)}

if __name__ == "__main__":
    raw = sys.stdin.read()
    try:
        data = json.loads(raw)
    except Exception as e:
        print(json.dumps({"ok": False, "error": "bad stdin json", "detail": str(e)})); sys.exit(0)
    items = data.get("items", data) if isinstance(data, dict) else data
    print(json.dumps(judge_items(items), ensure_ascii=False, indent=2))
