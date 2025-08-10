import os, base64, json, re
from typing import Dict, Any, List
from openai import OpenAI  # OpenAI-compatible; works with Nebius by setting base_url

# ---- Config via env ----
NEBIUS_BASE_URL = os.getenv("NEBIUS_BASE_URL", "https://api.studio.nebius.ai/v1")
NEBIUS_API_KEY  = os.getenv("NEBIUS_API_KEY")  # required
NEBIUS_MODEL    = os.getenv("NEBIUS_MODEL", "qwen2.5-vl-72b-instruct")  # pick a Nebius vision model you have

# Tuning knobs (customize via env)
DBLCLICK_GAP_S  = float(os.getenv("DBLCLICK_GAP_S", "0.12"))   # time between the two clicks
SCROLL_STEP_PX  = int(os.getenv("SCROLL_STEP_PX", "400"))      # ~pixels per page; affects how many PAGE keys we send
SCROLL_KEY_DOWN = os.getenv("SCROLL_KEY_DOWN", "PAGEDOWN")     # try "ARROWDOWN" if PAGE keys aren't ideal
SCROLL_KEY_UP   = os.getenv("SCROLL_KEY_UP", "PAGEUP")         # or "ARROWUP"
TEMPERATURE     = float(os.getenv("NEBIUS_TEMPERATURE", "0.1"))
MAX_TOKENS      = int(os.getenv("NEBIUS_MAX_TOKENS", "512"))

# Optional org-specific header (usually not needed for Nebius Studio)
FOLDER_ID = os.getenv("NEBIUS_FOLDER_ID")

SYSTEM_INSTRUCTIONS = """You are a computer-control planner.
Given a screenshot and a user goal, output ONLY a JSON object:

{
  "rationale": "<one short sentence>",
  "actions": [
    {"type":"click","x":<int>,"y":<int>},
    {"type":"double_click","x":<int>,"y":<int>},
    {"type":"scroll","dy":<int>},  // +dy = scroll down, -dy = up
    {"type":"drag","from":{"x":<int>,"y":<int>},"to":{"x":<int>,"y":<int>}},
    {"type":"type","text":"<string>"},
    {"type":"key","keys":["CTRL","L"]},
    {"type":"wait","seconds":<float>}
  ]
}

Rules:
- Coordinates are absolute pixels in the provided screenshot.
- Keep plans short and deterministic. Prefer obvious UI targets.
- Return VALID JSON ONLY. No code fences, no extra prose.
"""

def _b64_data_url(png_bytes: bytes) -> str:
    return "data:image/png;base64," + base64.b64encode(png_bytes).decode("ascii")

def _strip_to_json(text: str) -> str:
    """Be tolerant of ``` fences or extra chatter; extract the JSON block."""
    text = text.strip()
    if text.startswith("```"):
        # remove fences like ```json ... ```
        text = "\n".join([seg for seg in re.split(r"```(?:json)?", text) if seg.strip()])
    # grab first {...} span
    start = text.find("{")
    end   = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start:end+1]
    return text

def _normalize_actions(actions: List[dict]) -> List[dict]:
    """
    Convert extended actions into the primitive set {click, type, key, wait}.
    - double_click -> click, wait(DBLCLICK_GAP_S), click
    - scroll(dy)   -> repeat PAGEUP/PAGEDOWN (or Arrow keys), with small waits
    - drag         -> PASSTHROUGH (executor must support 'drag' or ignore it)
    """
    out: List[dict] = []
    for a in actions or []:
        t = (a.get("type") or "").lower()

        if t == "double_click":
            x = int(a["x"]); y = int(a["y"])
            out.append({"type": "click", "x": x, "y": y})
            out.append({"type": "wait", "seconds": DBLCLICK_GAP_S})
            out.append({"type": "click", "x": x, "y": y})

        elif t == "scroll":
            dy = int(a.get("dy", 300))
            steps = max(1, abs(dy) // max(1, SCROLL_STEP_PX))
            key = SCROLL_KEY_DOWN if dy > 0 else SCROLL_KEY_UP
            for _ in range(steps):
                out.append({"type": "key", "keys": [key]})
                out.append({"type": "wait", "seconds": 0.05})

        elif t in ("click", "type", "key", "wait", "drag"):
            out.append(a)

        else:
            # Unknown action: pass through so you can see it in logs
            out.append(a)
    return out

class NebiusVisionPlanner:
    """Plans UI actions from a screenshot using a Nebius vision-capable model."""
    def __init__(self):
        if not NEBIUS_API_KEY:
            raise RuntimeError("NEBIUS_API_KEY not set")
        headers = {}
        if FOLDER_ID:
            headers["x-folder-id"] = FOLDER_ID
        self.client = OpenAI(
            base_url=NEBIUS_BASE_URL,
            api_key=NEBIUS_API_KEY,
            default_headers=headers or None
        )

    def plan(self, goal: str, screenshot_png_bytes: bytes) -> Dict[str, Any]:
        # Attach the current desktop screenshot so the model can "see" the UI
        image_part = {"type": "image_url", "image_url": {"url": _b64_data_url(screenshot_png_bytes)}}

        resp = self.client.chat.completions.create(
            model=NEBIUS_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_INSTRUCTIONS},
                {"role": "user", "content": [
                    {"type": "text", "text": f"Goal: {goal}"},
                    image_part
                ]},
            ],
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS
        )

        content = (resp.choices[0].message.content or "").strip()
        content = _strip_to_json(content)
        plan = json.loads(content)
        plan["actions"] = _normalize_actions(plan.get("actions", []))
        return plan
