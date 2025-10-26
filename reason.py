from datetime import time
import tempfile
import cv2
import google.generativeai as genai
import re
import os

import regex

genai.configure(api_key="AIzaSyDCbApHSxAwUZwbBG7unBm48EgNgHxFZsI")
_model = genai.GenerativeModel("gemini-2.5-flash")


# ---- Utils ----
from collections.abc import Sequence

def _is_num(v):
    try:
        float(v)
        return True
    except Exception:
        return False

def _xy_from(o):
    # dict cases
    if isinstance(o, dict):
        # explicit x,y
        if "x" in o and "y" in o and _is_num(o["x"]) and _is_num(o["y"]):
            return float(o["x"]), float(o["y"])
        # center/point/pos tuple
        for k in ("center","point","pos","xy","position"):
            if k in o and isinstance(o[k], Sequence) and len(o[k]) >= 2:
                return float(o[k][0]), float(o[k][1])
        # bbox -> center
        b = o.get("bbox")
        if isinstance(b, Sequence) and len(b) >= 4 and all(_is_num(v) for v in b[:4]):
            x = (float(b[0]) + float(b[2])) / 2
            y = (float(b[1]) + float(b[3])) / 2
            return x, y
        return 0.0, 0.0
    # tuple/list cases
    if isinstance(o, Sequence):
        # (label, (x,y), [conf,...])
        if len(o) >= 2 and isinstance(o[1], Sequence) and len(o[1]) >= 2:
            return float(o[1][0]), float(o[1][1])
        # (..., bbox, ...)
        for item in o:
            if isinstance(item, Sequence) and len(item) >= 4 and all(_is_num(v) for v in item[:4]):
                x = (float(item[0]) + float(item[2])) / 2
                y = (float(item[1]) + float(item[3])) / 2
                return x, y
        # (label, x, y, ...)
        if len(o) >= 3 and _is_num(o[1]) and _is_num(o[2]):
            return float(o[1]), float(o[2])
    return 0.0, 0.0

def normalize_objects(objs):
    out = []
    for o in objs:
        if isinstance(o, dict):
            out.append({
                "label": o.get("label") or o.get("class_name") or str(o.get("class_id")),
                "x": o.get("x") if "x" in o else (lambda b: (b[0]+b[2])//2)(o.get("bbox",[0,0,0,0])),
                "y": o.get("y") if "y" in o else (lambda b: (b[1]+b[3])//2)(o.get("bbox",[0,0,0,0])),
            })
        else:  # tuple like (label,x,y, [conf,...])
            label, x, y = o[0], o[1], o[2]
            out.append({"label": label, "x": x, "y": y})
    return out


# ---- Planner ----
def call_claude(system_prompt, detected_objects, task_description=""):
    if not system_prompt:
        system_prompt = (
            "You are a robot task planner. Respond with one command per line, "
            "from ONLY this set: moveTo[object], openClaw, closeClaw, moveTo[x, y], default position. "
            "Use object labels exactly as provided. Do not add any other text."
        )

    user_prompt = f"""
Task:
{task_description}

Scene:

Available commands:
- moveTo[object]
- openClaw
- closeClaw
- moveTo[x, y]
- default position
- rotateAttachment

Return the sequence of commands (one per line) that achieves the task. Do not include commentary or any text outside the commands.
You MUST output at least 1 command. Use object labels exactly as in the scene list.
""".strip()

    prompt = f"{system_prompt}\n\n{user_prompt}"

    resp = _model.generate_content(
        prompt,
        generation_config=genai.types.GenerationConfig(
            temperature=0.2,
            max_output_tokens=100000,
        )
    )

    print(resp)

    text = resp.text or ""
    commands = []
    for line in text.splitlines():
        l = line.strip()
        if not l:
            continue
        if regex.match(r'^(?:moveTo|moveto)\s*\[', l) \
        or regex.match(r'^moveTo\s*\[\s*\d+(\.\d+)?\s*,\s*\d+(\.\d+)?\s*\]$', l, regex.I) \
        or l.replace(" ", "").lower() in ("openclaw", "closeclaw") \
        or "default position" in l.lower():
            commands.append(l)
    return commands

def execute_commands(commands):
    return [c.strip() for c in (commands or [])]

# ---- Camera ----
def capture_image_auto(delay=1):
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        cap = cv2.VideoCapture(1)
        if not cap.isOpened():
            raise RuntimeError("Camera not accessible")
    time.sleep(delay)
    ok, frame = cap.read()
    cap.release()
    if not ok:
        raise RuntimeError("Failed to capture image")
    tmp = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False)
    cv2.imwrite(tmp.name, frame)
    return tmp.name

if __name__ == "__main__":
    detected_objects = [("cup", 10, 20, 0.9)]  # tuples OK
    cmds = call_claude("", detected_objects, "pick up the cup and move it right")
    print("Commands:", cmds)
