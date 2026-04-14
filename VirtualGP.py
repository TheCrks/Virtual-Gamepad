import evdev
import uinput
import threading
import os
import atexit
from evdev import ecodes

# -----------------------------
# Device selection helpers
# -----------------------------

def select_device(devices, label):
    print(f"\nSelect {label}:")
    for i, dev in enumerate(devices):
        print(f"[{i}] {dev.path} — {dev.name}")
    idx = int(input(f"Enter {label} index: "))
    return devices[idx]


def list_keyboards_and_mice():
    keyboards = []
    mice = []

    for path in evdev.list_devices():
        dev = evdev.InputDevice(path)
        caps = dev.capabilities()
        name = dev.name.lower()

        # ---- KEYBOARD ----
        if ecodes.EV_KEY in caps:
            keys = caps[ecodes.EV_KEY]
            if ecodes.KEY_A in keys and ecodes.KEY_Z in keys:
                if not any(x in name for x in ["consumer", "system", "control"]):
                    keyboards.append(dev)

        # ---- MOUSE ----
        if ecodes.EV_REL in caps:
            rel = caps[ecodes.EV_REL]
            if ecodes.REL_X in rel and ecodes.REL_Y in rel:
                if "touchpad" not in name:
                    mice.append(dev)

    return keyboards, mice


# -----------------------------
# Select input devices
# -----------------------------

keyboards, mice = list_keyboards_and_mice()

if not keyboards:
    raise RuntimeError("No keyboards found")
if not mice:
    raise RuntimeError("No mice found")

keyboard = select_device(keyboards, "keyboard")
mouse = select_device(mice, "mouse")

print("\nUsing keyboard:", keyboard)
print("Using mouse:", mouse)


# -----------------------------
# Virtual gamepad definition
# -----------------------------

device = uinput.Device([
    uinput.BTN_TL,     # L (Q)
    uinput.BTN_TR,     # R (E)
    uinput.BTN_TL2,    # ZL (Left Mouse Button)
    uinput.BTN_TR2,    # ZR (Right Mouse Button)
    uinput.BTN_START,  # Start (space)
    uinput.BTN_SELECT, # Select (tab)
    uinput.BTN_DPAD_UP,
    uinput.BTN_DPAD_DOWN,
    uinput.BTN_DPAD_LEFT,
    uinput.BTN_DPAD_RIGHT,
    uinput.BTN_NORTH,  # T
    uinput.BTN_SOUTH,  # G
    uinput.BTN_WEST,   # R
    uinput.BTN_EAST,   # F
    uinput.BTN_THUMBR, # Middle mouse
    uinput.BTN_THUMBL, # Left Shift
    uinput.ABS_X + (-32767, 32767, 0, 0),
    uinput.ABS_Y + (-32767, 32767, 0, 0),
    uinput.ABS_RX + (-32767, 32767, 0, 0),
    uinput.ABS_RY + (-32767, 32767, 0, 0),
])

# -----------------------------
# Key mappings
# -----------------------------

KEY_MAPPING = {
    ecodes.KEY_LEFTSHIFT: uinput.BTN_THUMBL,
    ecodes.KEY_Q: uinput.BTN_TL,
    ecodes.KEY_E: uinput.BTN_TR,
    ecodes.KEY_SPACE: uinput.BTN_START,
    ecodes.KEY_TAB: uinput.BTN_SELECT,
    ecodes.KEY_1: uinput.BTN_DPAD_UP,
    ecodes.KEY_2: uinput.BTN_DPAD_DOWN,
    ecodes.KEY_3: uinput.BTN_DPAD_LEFT,
    ecodes.KEY_4: uinput.BTN_DPAD_RIGHT,
    ecodes.KEY_T: uinput.BTN_NORTH,
    ecodes.KEY_G: uinput.BTN_WEST,
    ecodes.KEY_R: uinput.BTN_SOUTH,
    ecodes.KEY_F: uinput.BTN_EAST,
}

MOUSE_MAPPING = {
    ecodes.BTN_MIDDLE: uinput.BTN_THUMBR,
    ecodes.BTN_LEFT: uinput.BTN_TL2,
    ecodes.BTN_RIGHT: uinput.BTN_TR2,
}

# -----------------------------
# Input processing
# -----------------------------

def process_keyboard():
    for event in keyboard.read_loop():
        if event.type == ecodes.EV_KEY:
            if event.code in KEY_MAPPING:
                device.emit(KEY_MAPPING[event.code], event.value)

            if event.code == ecodes.KEY_W:
                device.emit(uinput.ABS_Y, -32767 if event.value else 0)
            elif event.code == ecodes.KEY_S:
                device.emit(uinput.ABS_Y, 32767 if event.value else 0)
            elif event.code == ecodes.KEY_A:
                device.emit(uinput.ABS_X, -32767 if event.value else 0)
            elif event.code == ecodes.KEY_D:
                device.emit(uinput.ABS_X, 32767 if event.value else 0)


def process_mouse():
    for event in mouse.read_loop():
        if event.type == ecodes.EV_KEY:
            if event.code in MOUSE_MAPPING:
                device.emit(MOUSE_MAPPING[event.code], event.value)

        elif event.type == ecodes.EV_REL:
            if event.code == ecodes.REL_X:
                val = max(min(event.value * 3500, 32767), -32767)
                device.emit(uinput.ABS_RX, val)

            elif event.code == ecodes.REL_Y:
                val = max(min(event.value * 3500, 32767), -32767)
                device.emit(uinput.ABS_RY, val)

# -----------------------------
# Threads
# -----------------------------

keyboard_thread = threading.Thread(target=process_keyboard, daemon=True)
mouse_thread = threading.Thread(target=process_mouse, daemon=True)

keyboard_thread.start()
mouse_thread.start()

# -----------------------------
# Ready flag
# -----------------------------

ready_flag = os.path.expanduser("~/virtual_gp_ready")
with open(ready_flag, "w") as f:
    f.write("ready")
os.chmod(ready_flag, 0o666)

keyboard_thread.join()
mouse_thread.join()
