import cv2
import numpy as np
from ultralytics import YOLO
import time
from move import set_position
from reason import call_claude
from servo import set_pos_speed, read_pos
from object_detection import capture_and_detect


def open_claw():
    """Opens the robot claw"""
    try:
        set_pos_speed(6, 200, 300)  # Assuming servo 6 controls claw
        print("Opening claw")
    except Exception as e:
        print(f"Error opening claw: {e}")

def rotate_attachment():
    temp = read_pos(5)

    set_pos_speed(5, temp + 1000, speed=1000)

def close_claw():
    """Closes the robot claw"""
    try:
        set_pos_speed(6, 3000, 300)  # Assuming servo 6 controls claw
        print("Closing claw")
    except Exception as e:
        print(f"Error closing claw: {e}")

def cm_to_units(x_cm, y_cm):
    try:
        ux = int(round(float(x_cm) / 3.0))
        uy = int(round(float(y_cm) / 3.0))
        return ux, uy
    except Exception:
        return None, None

def execute_command_list(commands, detected_objects=None):
    """
    Execute a list of planner commands.
    commands: iterable of strings, allowed forms:
      - openClaw
      - closeClaw
      - moveTo[object]
      - moveTo[x, y]   (numbers may be units or cm; large values treated as cm)
      - default position
      - rotateAttatchment
    detected_objects: optional list of dicts with keys 'label','x','y' (x,y in cm)
    """
    detected_objects = detected_objects or []
    for raw in commands:
        print("r:", raw)
        cmd = (raw or "").strip()
        if not cmd:
            continue
        lower = cmd.lower()

        # moveTo with coordinates: moveTo[x, y] or moveTo: [x, y]
        if "moveto" in lower and "[" in cmd and "]" in cmd:
            inside = cmd[cmd.find("[")+1:cmd.find("]")]
            parts = [p.strip() for p in inside.split(",") if p.strip()]
            if len(parts) >= 2:
                try:
                    xval = float(parts[0]); yval = float(parts[1])
                    # assume large values are cm, small are units
                    if abs(xval) > 20 or abs(yval) > 20:
                        ux, uy = cm_to_units(xval, yval)
                    else:
                        ux, uy = int(round(xval)), int(round(yval))
                    if ux is None or uy is None:
                        print(f"Skipping malformed coords: {cmd}")
                    else:
                        set_position(xval, yval)
                except Exception:
                    print(f"Could not parse coords from command: {cmd}")
            else:
                print(f"Malformed coordinate command: {cmd}")
            continue

        # moveTo by object name: moveTo[object] or moveTo: object
        if lower.startswith("moveto"):
            # extract target label
            if ":" in cmd:
                target = cmd.split(":", 1)[1].strip()
            elif "[" in cmd and "]" in cmd:
                target = cmd[cmd.find("[")+1:cmd.find("]")]
            else:
                parts = cmd.split()
                target = parts[1] if len(parts) > 1 else ""
            target = target.strip("[] ").lower()
            found = None
            for obj in detected_objects:
                if str(obj.get("label","")).lower() == target:
                    found = obj
                    break
            if not found:
                print(f"Target '{target}' not found in detections")
            else:
                if ux is None:
                    print(f"Invalid object coordinates for '{target}'")
                else:
                    set_position(ux, uy)
            continue

        if 'rotate' in lower:
            # parse increment inside [] or ()
            inc = None
            m = re.search(r'\[([+-]?\d+)\]', cmd)
            if not m:
                m = re.search(r'\(([+-]?\d+)\)', cmd)
            if m:
                try:
                    inc = int(m.group(1))
                except Exception:
                    inc = None
            if inc is None:
                rotate_attachment()           # default increment
            else:
                rotate_attachment(increment=inc)
            continue


        if lower.replace(" ", "") == "openclaw":
            open_claw()
            continue

        if lower.replace(" ", "") == "closeclaw":
            close_claw()
            continue

        if "default" in lower:
            set_position(0, 0)
            continue

        print(f"Ignoring unsupported command: {cmd}")
        time.sleep(np.random.uniform(0.2, 0.8))  # brief pause between commands
        start("move to position 3, 5")



def start(newPrompt=""):
    SYSTEM_PROMPT = "You are bound between [-7, 7] for x and [0, 6] for y. You have to break down a task given to you into commands a robot would execute. the only commands you have are rotateAttachment(), moveTo[object], openClaw, closeClaw, moveTo[x, y], default position. When given a task, never only do default position, and you should want to move around (set position to something)." \
    "You have to list literally every step. Have at least 5 movement commands each set of commands. If no steps, do random movements with the bot for fun. Respond only with the commands to execute, one per line. Claw is by default in the open position, and after a series of commands should be put into open position. You HAVE to open claw before closing claw. If there is nothing to do, just do 20 random different positions"


    image_parse = "You are given a photo taken from a camera above a table. Label each item with a consistent and commonly used name, also include their coordinates in cm from the base of the arm. Return only in a form of an array of objects with label and x,y coordinates."
    
    task = "pick something up and move it to a different location on the table"
    if (newPrompt != ""):
        task = newPrompt

    parsed = capture_and_detect()
    print(parsed)

    # set_position(-5, 3)  # Move to default position before starting

    commands = call_claude(SYSTEM_PROMPT, parsed, task)

    execute_command_list(commands)
    


# Example usage
if __name__ == "__main__":
    # You would provide your system prompt here
    start()