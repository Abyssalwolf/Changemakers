"""Thin Gemini wrapper: JSON in, JSON out, every response cached on disk.

The cache makes runs reproducible and free after the first time, and keeps us
inside free-tier rate limits. The API key is read from .env and never logged.
"""
import hashlib
import json
import os
import pathlib
import re
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache" / "llm"


def _load_env():
    p = ROOT / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_env()
# Preferred model first; if it keeps failing, the next one takes over.
MODELS = [os.environ.get("GEMINI_MODEL", "gemini-4-hydrogen"), "gemini-3.8-flash"]
MODEL = MODELS[0]
TRIES_PER_MODEL = 6
WAIT_AFTER_ERROR = 5  # seconds to wait after any error before the next request
CALLS = []  # log of {name, model, cached, seconds} for the "how this was made" panel
LISTENER = None  # optional callable(event dict): the live server streams these to the browser


def _tell(**ev):
    if LISTENER:
        try:
            LISTENER(ev)
        except Exception:
            pass
_client = None


def _get_client():
    global _client
    if _client is None:
        key = os.environ.get("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("No GEMINI_API_KEY. Add it to .env in the project folder.")
        from google import genai
        _client = genai.Client(api_key=key)
    return _client


def _parse(text):
    text = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if m:
        text = m.group(1)
    return json.loads(text)


def _cache_file(name, model, system, prompt, temperature):
    key = hashlib.sha256(json.dumps([model, system, prompt, temperature]).encode()).hexdigest()[:16]
    return CACHE / f"{name}-{key}.json"


def _call(name, prompt, system, temperature):
    """One request, trying each model in turn. Any error: wait 5 s, then send the next request."""
    from google.genai import types
    cfg = types.GenerateContentConfig(system_instruction=system, temperature=temperature,
                                      response_mime_type="application/json")
    errors = []
    for model in MODELS:
        for tries in range(TRIES_PER_MODEL):
            try:
                r = _get_client().models.generate_content(model=model, contents=prompt, config=cfg)
                return model, _parse(r.text)
            except Exception as e:
                msg = str(e)
                errors.append(f"{model}: {msg[:120]}")
                print(f"    [{name}] {model} error ({msg[:70]}…); waiting {WAIT_AFTER_ERROR}s", flush=True)
                busy = "429" in msg or "RESOURCE_EXHAUSTED" in msg
                _tell(type="retry", name=name, model=model, wait=WAIT_AFTER_ERROR,
                      reason="over the free-tier limit" if busy else ("busy" if "503" in msg else "error"))
                time.sleep(WAIT_AFTER_ERROR)
                if any(s in msg for s in ("404", "NOT_FOUND", "400", "INVALID_ARGUMENT", "PERMISSION_DENIED")):
                    break  # this model won't work for this key: go to the next model
        print(f"    [{name}] giving up on {model}", flush=True)
        _tell(type="model_switch", name=name, model=model)
    raise RuntimeError(f"Gemini call '{name}' failed on every model: {errors[-3:]}")


def ask_json(name, prompt, system=None, validate=None, temperature=0.2):
    """Ask Gemini for JSON. `validate(data)` returns a list of problems; one
    retry is made with the problems fed back. Responses are cached by content."""
    attempt_prompt = prompt
    for attempt in range(2):
        t0 = time.time()
        hit = next((f for f in (_cache_file(name, m, system, attempt_prompt, temperature) for m in MODELS) if f.exists()), None)
        if not hit:
            _tell(type="gemini_start", name=name, model=MODELS[0])
        if hit:
            saved = json.loads(hit.read_text(encoding="utf-8"))
            model, data, cached = saved.get("model"), saved["response"], True
        else:
            model, data = _call(name, attempt_prompt, system, temperature)
            cached = False
            CACHE.mkdir(parents=True, exist_ok=True)
            _cache_file(name, model, system, attempt_prompt, temperature).write_text(
                json.dumps({"model": model, "name": name, "prompt": attempt_prompt, "response": data},
                           ensure_ascii=False, indent=1), encoding="utf-8")
        CALLS.append({"name": name, "model": model, "cached": cached, "seconds": round(time.time() - t0, 1)})
        _tell(type="gemini", name=name, model=model, cached=cached, seconds=round(time.time() - t0, 1))
        problems = validate(data) if validate else []
        if not problems:
            return data
        attempt_prompt = (prompt + "\n\nYour previous answer had these problems. Fix them and answer again "
                          "with the full JSON:\n- " + "\n- ".join(problems))
    raise RuntimeError(f"Gemini call '{name}' still invalid after retry: {problems}")


def models_used():
    used = [c["model"] for c in CALLS if c.get("model")]
    return ", ".join(sorted(set(used), key=used.index)) or MODEL
