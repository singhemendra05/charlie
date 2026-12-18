"""Charlie, the pixel Rottweiler-Husky mix pup, on your real Windows desktop.

Run:  pythonw charlie_desktop.py   (or double-click run_charlie.bat)
Pure Python standard library (tkinter). Right-click Charlie for the menu.
"""
import ctypes
import json
import os
import queue
import random
import re
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk, simpledialog

try:
    import agent as agentmod
except Exception:  # agent.py missing: Charlie still works as a pet
    agentmod = None

try:
    import winsound
except ImportError:  # not on Windows
    winsound = None

HERE = os.path.dirname(os.path.abspath(__file__))
CFG_DIR = os.path.join(os.environ.get("APPDATA", HERE), "Charlie")
CFG_PATH = os.path.join(CFG_DIR, "settings.json")
STARTUP_VBS = os.path.join(os.environ.get("APPDATA", HERE), "Microsoft", "Windows", "Start Menu", "Programs", "Startup", "Charlie.vbs")

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass
try:
    SC = max(1.0, ctypes.windll.user32.GetDpiForSystem() / 96.0)
except Exception:
    SC = 1.0

KEY = "#010203"  # transparent colour key
COL = dict(T="#c98c48", TD="#9a6330", K="#2a2321", CR="#f1d9a6", PK="#ff7b9c", E="#120d0c", W="#ffffff", GD="#ffcf40", RD="#d9263f")
QUIET_APPS = {"code.exe", "code - insiders.exe", "cursor.exe", "devenv.exe", "idea64.exe", "pycharm64.exe", "webstorm64.exe", "rider64.exe",
              "winword.exe", "excel.exe", "powerpnt.exe", "onenote.exe", "windowsterminal.exe", "ms-teams.exe", "teams.exe", "zoom.exe", "notion.exe", "obsidian.exe"}

try:
    with open(os.path.join(HERE, "lines.json"), encoding="utf-8") as fh:
        LINES = json.load(fh)
except Exception:
    LINES = {t: {v: [t + " reminder!"] for v in ("chill", "funny", "unhinged")} for t in ("water", "sleep", "break", "eyes", "food")}

NUDGE_LABEL = {"water": "Water", "sleep": "Sleep", "break": "Break", "eyes": "Eye rest", "food": "Food"}
DEFAULTS = {
    "home": "left", "vibe": "funny", "follow": True, "workQuiet": True, "fidgets": True, "sound": True, "dnd": False,
    "nudge": {"water": {"on": True, "min": 45}, "sleep": {"on": True, "at": "23:00"}, "break": {"on": True, "min": 60},
              "eyes": {"on": True, "min": 20}, "food": {"on": True, "min": 240}},
    "custom": {"water": [], "sleep": [], "break": [], "eyes": [], "food": []},
    "study": {"work": 25, "brk": 5, "goal": 4}, "pets": 0, "sessions": 0, "day": "", "bubbles": True, "timers": [], "apiKey": "",
}


def merge(dst, src):
    for k, v in (src or {}).items():
        if isinstance(dst.get(k), dict) and isinstance(v, dict):
            merge(dst[k], v)
        elif k in dst and type(dst[k]) is type(v):
            dst[k] = v
    return dst


def load_cfg():
    cfg = json.loads(json.dumps(DEFAULTS))
    try:
        with open(CFG_PATH, encoding="utf-8") as fh:
            merge(cfg, json.load(fh))
    except Exception:
        pass
    return cfg


def save_cfg(cfg):
    try:
        os.makedirs(CFG_DIR, exist_ok=True)
        with open(CFG_PATH, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, indent=1)
    except Exception:
        pass


# ---------- Windows helpers ----------
class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long), ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


def work_area():
    r = RECT()
    try:
        ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0)
        return r.left, r.top, r.right, r.bottom
    except Exception:
        return 0, 0, 1280, 720


def fg_exe():
    try:
        u, k = ctypes.windll.user32, ctypes.windll.kernel32
        pid = ctypes.c_ulong()
        u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(pid))
        h = k.OpenProcess(0x1000, False, pid.value)
        if not h:
            return ""
        buf = ctypes.create_unicode_buffer(520)
        n = ctypes.c_ulong(520)
        ok = k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n))
        k.CloseHandle(h)
        return os.path.basename(buf.value).lower() if ok else ""
    except Exception:
        return ""


def play(seq):
    if not winsound:
        return
    def go():
        for f, d in seq:
            try:
                winsound.Beep(int(f), int(d))
            except Exception:
                return
    threading.Thread(target=go, daemon=True).start()


JINGLE = [(1760, 70), (2349, 70), (2637, 110)]
BARK = [(420, 90), (300, 110)]


# ---------- sprite ----------
def draw_dog(c, ox, oy, s, face, pose, f, happy, tongue, glasses, blink):
    def R(x, y, w, h, col):
        if face < 0:
            x = 32 - x - w
        y += 6
        c.create_rectangle(ox + x * s, oy + y * s, ox + (x + w) * s, oy + (y + h) * s, fill=col, outline="", tags="dog")

    def head(hx, hy, closed=False):
        R(hx - 2, hy + 6, 7, 5, COL["T"])
        R(hx, hy + 1, 9, 8, COL["T"]); R(hx + 1, hy, 7, 1, COL["T"])
        R(hx - 1, hy, 3, 6, COL["TD"]); R(hx - 1, hy + 4, 3, 2, COL["K"]); R(hx, hy + 6, 2, 1, COL["K"])
        R(hx + 6, hy + 5, 6, 4, COL["K"]); R(hx + 11, hy + 5, 2, 2, COL["E"])
        if tongue:
            R(hx + 7, hy + 9, 5, 1, COL["K"]); R(hx + 8, hy + 9, 2, 3, COL["PK"])
        else:
            R(hx + 6, hy + 9, 5, 1, COL["CR"])
        if glasses:
            R(hx + 3, hy + 2, 5, 4, "#1f2b4d"); R(hx + 4, hy + 3, 3, 2, "#bfe3ff"); R(hx, hy + 3, 3, 1, "#1f2b4d")
        R(hx + 4, hy + 2, 3, 1, COL["K"])
        if closed or blink:
            R(hx + 4, hy + 4, 3, 1, COL["E"])
        elif happy:
            R(hx + 4, hy + 4, 1, 1, COL["E"]); R(hx + 5, hy + 3, 1, 1, COL["E"]); R(hx + 6, hy + 4, 1, 1, COL["E"])
        else:
            R(hx + 4, hy + 3, 2, 2, COL["E"]); R(hx + 4, hy + 3, 1, 1, COL["W"])
        R(hx - 2, hy + 7, 5, 2, COL["RD"]); R(hx, hy + 9, 2, 2, COL["GD"])

    if pose == "sit":
        R(1, 22 - (f % 2), 5, 2, COL["K"])
        R(5, 14, 10, 9, COL["T"]); R(5, 13, 5, 6, COL["K"]); R(13, 12, 6, 11, COL["T"])
        R(7, 22, 7, 2, COL["CR"]); R(18, 18, 2, 5, COL["TD"]); R(18, 23, 4, 1, COL["CR"])
        R(15, 18, 3, 5, COL["T"]); R(15, 23, 5, 1, COL["CR"])
        head(16, 3)
        return
    if pose == "sleep":
        b = f % 2
        R(0, 21, 4, 3, COL["K"])
        R(3, 17 - b, 16, 7 + b, COL["T"]); R(4, 17 - b, 12, 3, COL["K"]); R(13, 22, 7, 2, COL["CR"])
        hx, hy = 19, 15
        R(hx - 2, hy + 3, 5, 5, COL["T"]); R(hx, hy + 1, 8, 6, COL["T"])
        R(hx - 1, hy + 1, 3, 5, COL["TD"]); R(hx - 1, hy + 4, 3, 2, COL["K"])
        R(hx + 5, hy + 3, 6, 4, COL["K"]); R(hx + 10, hy + 3, 2, 2, COL["E"]); R(hx + 4, hy + 3, 3, 1, COL["E"])
        R(hx + 3, hy + 7, 9, 2, COL["CR"]); R(hx - 2, hy + 3, 2, 5, COL["RD"]); R(hx - 2, hy + 7, 2, 2, COL["GD"])
        return
    run, walk = pose == "run", pose == "walk"
    bob = -1 if (run and f % 2) else 0
    up = (f % 2) if (happy or run) else 1
    R(3, 10 + bob, 3, 2, COL["K"])
    if up:
        R(2, 8 + bob, 2, 3, COL["K"])
    else:
        R(1, 11 + bob, 3, 2, COL["K"])
    R(5, 11 + bob, 15, 7, COL["T"]); R(6, 11 + bob, 13, 3, COL["K"]); R(7, 17 + bob, 10, 1, COL["CR"])
    legs = [(9, 1), (15, 1), (6, 0), (18, 0)]
    lift = [[0, 1, 1, 0], [0, 0, 0, 0], [1, 0, 0, 1], [0, 0, 0, 0]][f % 4] if walk else [0, 0, 0, 0]
    dxs = ([1, -1, 2, -2] if f % 2 else [-2, 1, -2, 2]) if run else [0, 0, 0, 0]
    for i, (x, far) in enumerate(legs):
        lx = x + dxs[i]
        top = 18 + bob
        end = 23 - lift[i] - (1 if (run and i in (1, 3) and f % 2) else 0)
        R(lx, top, 3, max(1, end - top), COL["TD"] if far else COL["T"])
        R(lx, end, 4, 1, COL["CR"])
    head(19, 4 + bob)


# ---------- parsing helpers ----------
UNIT_S = {"h": 3600, "hr": 3600, "hrs": 3600, "hour": 3600, "hours": 3600, "m": 60, "min": 60, "mins": 60, "minute": 60, "minutes": 60,
          "s": 1, "sec": 1, "secs": 1, "second": 1, "seconds": 1}
DUR_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(hours?|hrs?|h|minutes?|mins?|m|seconds?|secs?|s)\b")
LABEL_JUNK = {"set", "start", "create", "make", "add", "new", "timer", "timers", "alarm", "reminder", "remind", "me", "to", "for", "in", "of", "a", "an",
              "the", "my", "please", "called", "named", "about", "every", "again", "repeat", "repeating", "charlie", "hey", "can", "you", "could", "i", "want",
              "need", "countdown", "that", "this", "it", "stop", "cancel", "delete", "remove", "clear", "end", "kill", "dismiss", "turn", "off", "switch",
              "disable", "pause", "resume", "continue", "unpause", "extend", "all", "number", "no", "and", "then", "also", "with", "is", "be", "after", "when"}
NUDGE_KEYS = {"water": r"water|drink|hydrat", "sleep": r"sleep|bedtime|\bbed\b", "break": r"\bbreaks?\b|stretch|stand up|walk around",
              "eyes": r"\beyes?\b|screen rest|20-20-20", "food": r"\bfood\b|\beat\b|\bmeals?\b|lunch|dinner|snack|hungry"}


def fmt(sec):
    sec = max(0, int(round(sec)))
    h, rem = divmod(sec, 3600)
    return (f"{h}:{rem // 60:02d}:{rem % 60:02d}") if h else f"{rem // 60:02d}:{rem % 60:02d}"


def human(sec):
    sec = int(round(sec))
    if sec >= 3600:
        h, m = divmod(sec // 60, 60)
        return f"{h} h" + (f" {m} min" if m else "")
    if sec >= 60:
        return f"{sec // 60} min" + (f" {sec % 60} sec" if sec % 60 else "")
    return f"{sec} sec"


def parse_dur(q, bare_minutes=False):
    """Return (seconds or None, remaining text). Understands '1h 30m', 'half an hour', '90 sec', bare numbers as minutes."""
    total, found = 0.0, False
    for pat, val in ((r"\bhalf an hour\b", 1800), (r"\ban hour and a half\b", 5400), (r"\b(?:an|one) hour\b", 3600), (r"\b(?:a|one) minute\b", 60)):
        if re.search(pat, q):
            total += val; found = True; q = re.sub(pat, " ", q, count=1)
    for m in DUR_RE.finditer(q):
        total += float(m.group(1)) * UNIT_S[m.group(2)]; found = True
    q = DUR_RE.sub(" ", q)
    if not found and bare_minutes:
        m = re.search(r"\b(\d+(?:\.\d+)?)\b", q)
        if m:
            total = float(m.group(1)) * 60; found = True; q = q[:m.start()] + " " + q[m.end():]
    return (total if found else None), q


def clean_label(q):
    words = [w for w in re.findall(r"[\w'+-]+", q) if w not in LABEL_JUNK]
    return " ".join(words).strip()


def parse_clock(q):
    m = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b", q)
    if not m or not (m.group(2) or m.group(3)):
        m2 = re.search(r"\b(\d{1,2})\s*(?:o'?clock)?\b", q)
        if not m2:
            return None
        h, mi, ap = int(m2.group(1)), 0, None
    else:
        h, mi, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if ap == "pm" and h < 12:
        h += 12
    if ap == "am" and h == 12:
        h = 0
    if not (0 <= h < 24 and 0 <= mi < 60):
        return None
    return f"{h:02d}:{mi:02d}"


def nudge_type(q):
    for t, pat in NUDGE_KEYS.items():
        if re.search(pat, q):
            return t
    return None


CHAT = [
    (r"^(hi|hey|hello|yo|sup|hiya|wassup)\b", ["yooo what's good", "hiii bestie", "sup. ready to be productive or nah", "*tail goes brrr* hey!!"]),
    (r"how (are|r) (you|u)|hbu", ["living my best pixel life fr", "vibing. ears are a 10/10", "doing great. a treat would make it ten out of ten"]),
    (r"good (boy|dog|puppy|pup)|cutie|love you|so cute", ["stoppp i'm blushing under all this fur", "say it again, louder", "ok that is the nicest thing since the last treat"]),
    (r"thank|thx", ["anytime fam", "no worries, that's what pups are for"]),
    (r"bored", ["say zoomies. i dare you", "we could do a study session? glasses look good on me"]),
    (r"sad|stressed|anxious|bad day|tired|exhausted|overwhelmed|lonely", ["hey, i'm here. want a quiet sit together? say focus mode", "rough one huh. water, stretch, then one tiny task", "you don't have to be productive to be loved. also i love you"]),
    (r"joke", ["what do you call a pile of kittens? a meowtain. sorry i'm a dog", "i told my human a joke about a bone. it was humerus"]),
    (r"who are you|your name", ["Charlie. rottweiler-husky mix pup. professional nudger"]),
    (r"bye|goodnight|good night|gtg", ["later! i'll guard the corner", "night night. hydrate first"]),
]
FALLBACK = ["ok fr fr", "say more, i'm listening with both floppy ears", "valid. try a command like sit or zoomies", "no thoughts, just vibes", "bark. (translation: i agree)"]
HELP_TEXT = """What I understand (say it however you like):
TIMERS   set timer 10 tea | remind me to stretch in 20 minutes | remind me every 30 min to drink water
         stop timer / stop timer tea / stop all timers | pause timer | resume timer | add 5 minutes to timer | list timers
STUDY    study | study 50 minutes | study 25/5/4 | study for 45 min with 10 min break and 3 sessions
         pause study | resume study | skip break | stop study
MODES    focus mode | stop focus | do not disturb on/off | mute / unmute
NUDGES   turn off water reminders | turn on eye reminders | turn off all nudges
         set water reminder every 30 minutes | set bedtime to 10:30pm | vibe chill / funny / unhinged
         add line drink up champ to water | list my lines | clear water lines
HOME     home corner right | stop following | follow my cursor | follow me (1 min)
PLAY     fetch (throws a ball, Charlie brings it back) | sit | walk | zoomies | sleep | go home | spin | roll | jump | pet | stop
CLAUDE   add your API key (chat window > API key), then just talk: ask anything, or say 'open edge', 'how much battery do i have', 'find my resume'
EXTRA    status | settings | quit
Chain things: "sit and then sleep", "set timer 10 tea and turn off water reminders"."""
VERBS = r"(?:turn|set|stop|start|sit|walk|run|go|sleep|follow|enable|disable|cancel|pause|resume|remind|add|change|switch|study|focus|timer|spin|roll|jump|mute|unmute|clear|list|show|skip|make|vibe|come|pet|zoomies|fetch|throw)"
SPLIT_RE = re.compile(r"\s*(?:;|,?\s+and\s+then\s+|,?\s+then\s+|,?\s+and\s+also\s+|\s+and\s+(?=" + VERBS + r"\b))\s*", re.I)


class Charlie:
    def __init__(self):
        self.cfg = load_cfg()
        self.root = tk.Tk()
        r = self.root
        r.title("Charlie")
        r.overrideredirect(True)
        r.attributes("-topmost", True)
        r.config(bg=KEY)
        try:
            r.attributes("-transparentcolor", KEY)
        except tk.TclError:
            pass
        self.s = max(3, int(round(4 * SC)))
        self.DW, self.DH = 32 * self.s, 30 * self.s
        self.WW, self.WH = int(380 * SC), int(250 * SC)
        self.DX, self.DY = self.WW // 2 - self.DW // 2, self.WH - self.DH
        self.cv = tk.Canvas(r, width=self.WW, height=self.WH, bg=KEY, highlightthickness=0, bd=0)
        self.cv.pack()
        self.L, self.T, self.R, self.B = work_area()
        hx, hy = self.home()
        self.x, self.y = float(hx), float(hy)
        self.face = 1 if self.cfg["home"] == "left" else -1
        self.pose, self.rest, self.frame, self.ft = "stand", "stand", 0, 0.0
        self.goal = None; self.script = []; self.cur = None
        self.sleeping = False; self.sleep_auto = False; self.sleep_start = 0
        self.focus = False; self.follow_until = 0.0; self.fx = None
        self.last_act = time.time(); self.happy_until = 0.0; self.open_until = 0.0
        self.last_ptr = self.root.winfo_pointerxy(); self.last_move = 0.0; self.fg = ""
        self.bubble = None; self.hearts = []; self.drawn = None; self.geo = None
        self.log = []; self.chat_text = None
        self.wins = {}; self.menu_open = False
        self.chain = False; self.chain_started = False; self.pending = None
        self.ball = None; self.ball_win = None; self.BS = int(22 * SC)
        self.uiq = queue.Queue(); self.busy = False; self.chat_status = None; self.key_hint = False
        self.agent = agentmod.Agent(self.api_key, _AgentUI(self)) if agentmod else None
        now = time.time()
        # timers survive restarts; drop the ones that already ran out
        self.timers = [t for t in self.cfg.get("timers", []) if t.get("paused") or t.get("repeat") or t.get("end", 0) > now]
        self.study = {"phase": "idle", "left": 0, "round": 0, "paused": False}
        self.nx = {}
        for t in ("water", "break", "eyes", "food"):
            self.reset_nx(t)
        self.sleep_next = 0.0
        self.last = now
        self.build_menu()
        self.cv.bind("<Button-1>", self.on_click)
        self.cv.bind("<Button-3>", self.on_menu)
        r.protocol("WM_DELETE_WINDOW", self.quit)
        self.apply_geometry(force=True)
        self.say("hi!! i'm Charlie. click me for pets, right-click for the menu.", 6)
        self.tick()
        self.sec()
        self.keep_on_top()
        self.pump()

    # ----- geometry -----
    def home(self):
        if self.cfg["home"] == "left":
            x = self.L + int(14 * SC)
        else:
            x = self.R - int(14 * SC) - self.DW
        return x, self.B - self.DH

    def at_home(self):
        hx, hy = self.home()
        return abs(self.x - hx) < 8 and abs(self.y - hy) < 8

    def apply_geometry(self, force=False):
        yoff = 0
        if self.fx and self.fx[0] == "jump":
            p = min(1.0, (time.time() - self.fx[1]) / self.fx[2])
            yoff = -int(60 * SC * 4 * p * (1 - p))
        wx, wy = int(self.x) - self.DX, int(self.y) - self.DY + yoff
        g = f"{self.WW}x{self.WH}+{wx}+{wy}"
        if force or g != self.geo:
            self.geo = g
            self.root.geometry(g)

    def keep_on_top(self):
        """Charlie stays above normal windows, but our own dialogs always sit above him."""
        try:
            self.root.attributes("-topmost", True)
            self.root.lift()
            if self.ball_win is not None:
                self.ball_win.lift()
            for w in self.open_wins():
                w.attributes("-topmost", True)
                w.lift()
        except tk.TclError:
            pass
        self.root.after(1500, self.keep_on_top)

    # ----- dialogs -----
    def open_wins(self):
        alive = []
        for name, w in list(self.wins.items()):
            try:
                if w.winfo_exists():
                    alive.append(w); continue
            except tk.TclError:
                pass
            self.wins.pop(name, None)
        return alive

    def ui_open(self):
        return self.menu_open or bool(self.open_wins())

    def reuse(self, name):
        w = self.wins.get(name)
        try:
            if w is not None and w.winfo_exists():
                w.deiconify(); w.lift(); w.focus_force(); return True
        except tk.TclError:
            pass
        return False

    def dialog(self, name, title):
        d = tk.Toplevel(self.root)
        d.title(title); d.attributes("-topmost", True)
        self.wins[name] = d
        self.goal = None  # Charlie steps out of the way while a window is open

        def center():
            try:
                d.update_idletasks()
                ww, hh = d.winfo_width(), d.winfo_height()
                off = 34 * max(0, len(self.open_wins()) - 1)  # cascade when several are open
                d.geometry(f"+{max(self.L, (self.L + self.R - ww) // 2 + off)}+{max(self.T, (self.T + self.B - hh) // 2 - 40 + off)}")
                d.lift(); d.focus_force()
            except tk.TclError:
                pass
        d.after(40, center)
        return d

    # ----- state helpers -----
    def study_work(self):
        return self.study["phase"] == "work"

    def blocked(self):
        return self.cfg["dnd"] or self.focus or self.study_work()

    def quiet_now(self):
        return self.focus or self.study_work() or (self.cfg["workQuiet"] and self.fg in QUIET_APPS)

    def save(self):
        self.cfg["timers"] = self.timers
        save_cfg(self.cfg)

    # ----- speech -----
    def say(self, text, secs=5.0, force=True, log=True, important=False):
        if not force and self.blocked():
            return False
        if self.cfg["bubbles"] or important:
            self.bubble = (text, time.time() + secs, important)
        if log:
            self.add_log("Charlie", text)
        return True

    def add_log(self, who, text):
        self.log.append((who, text))
        self.log = self.log[-300:]
        if self.chat_text is not None:
            try:
                self.chat_text.config(state="normal")
                self.chat_text.insert("end", f"{who}: {text}\n")
                self.chat_text.see("end")
                self.chat_text.config(state="disabled")
            except tk.TclError:
                self.chat_text = None

    # ----- movement -----
    def go(self, x, y, sp):
        self.goal = (min(max(x, self.L), self.R - self.DW), min(max(y, self.T), self.B - self.DH), sp * SC)

    def cancel(self):
        self.ball_clear()
        self.script = []; self.cur = None; self.goal = None; self.fx = None; self.rest = "stand"

    def wake(self):
        if self.sleeping:
            self.sleeping = False; self.sleep_auto = False; self.rest = "stand"; self.last_act = time.time()

    def start(self, steps):
        self.wake()
        if self.chain:  # several commands in one message run one after another
            if not self.chain_started:
                self.cancel(); self.chain_started = True
            self.script.extend(steps)
        else:
            self.cancel(); self.script = steps
        self.last_act = time.time()

    def run_script(self, now):
        if not self.script:
            return False
        st = self.script[0]
        if st is not self.cur:
            self.cur = st
            k = st["k"]
            if k == "go":
                x, y = st["xy"]() if "xy" in st else (st["x"], st["y"])
                self.go(x, y, st["sp"])
            elif k == "wait":
                st["end"] = now + st["t"]
            elif k == "rest":
                self.rest = st["p"]
            elif k == "say":
                self.say(st["text"], st.get("secs", 3))
            elif k == "fx":
                self.fx = (st["name"], now, st["t"]); st["end"] = now + st["t"]
            elif k == "call":
                st["fn"]()
        k = st["k"]
        done = (k == "go" and self.goal is None) or (k in ("wait", "fx") and now >= st["end"]) or k in ("rest", "say", "call")
        if done:
            if k == "fx":
                self.fx = None
            self.script.pop(0); self.cur = None
            if not self.script:
                self.rest = "stand"; self.last_act = now
        return True

    def rand_spot(self):
        return (random.uniform(self.L, self.R - self.DW), random.uniform(self.T + 120, self.B - self.DH))

    # ----- actions -----
    def cmd_home(self):
        hx, hy = self.home()
        self.start([{"k": "say", "text": "heading home!", "secs": 2}, {"k": "go", "x": hx, "y": hy, "sp": 520}])

    def cmd_sit(self):
        self.start([{"k": "rest", "p": "sit"}, {"k": "say", "text": "sitting like a pro", "secs": 3}, {"k": "wait", "t": 8}])

    def cmd_walk(self, fast):
        sp = 800 if fast else 320
        steps = [{"k": "say", "text": "ZOOMIES!" if fast else "walkies!", "secs": 2}]
        for _ in range(3 if fast else 2):
            x, y = self.rand_spot()
            steps += [{"k": "go", "x": x, "y": y, "sp": sp}, {"k": "wait", "t": 0.3 if fast else 0.8}]
        hx, hy = self.home()
        steps.append({"k": "go", "x": hx, "y": hy, "sp": sp})
        steps.append({"k": "call", "fn": lambda: setattr(self, "happy_until", time.time() + 3)})
        self.start(steps)
        if fast and self.cfg["sound"]:
            play(BARK)

    def cmd_sleep(self):
        hx, hy = self.home()
        self.start([{"k": "say", "text": "nap time... zzz", "secs": 3}, {"k": "go", "x": hx, "y": hy, "sp": 400},
                    {"k": "call", "fn": self.begin_sleep}])

    def begin_sleep(self):
        self.script = []; self.cur = None; self.rest = "sleep"; self.sleeping = True; self.sleep_auto = False

    def cmd_trick(self, name):
        self.start([{"k": "say", "text": {"spin": "wheee!", "roll": "roll roll roll!", "jump": "hup!"}[name], "secs": 2},
                    {"k": "fx", "name": name, "t": 0.9}])
        if self.cfg["sound"]:
            play([(880, 60), (1320, 80)])

    # ----- fetch the ball -----
    def ball_ensure(self):
        try:
            if self.ball_win is not None and self.ball_win.winfo_exists():
                return
        except tk.TclError:
            pass
        bs = self.BS
        w = tk.Toplevel(self.root)
        w.overrideredirect(True); w.attributes("-topmost", True); w.config(bg=KEY)
        try:
            w.attributes("-transparentcolor", KEY)
        except tk.TclError:
            pass
        cv = tk.Canvas(w, width=bs, height=bs, bg=KEY, highlightthickness=0, bd=0)
        cv.pack()
        lw = max(2, int(SC * 1.5))
        cv.create_oval(2, 2, bs - 2, bs - 2, fill="#b6e04a", outline="#4f6a10", width=lw)
        cv.create_arc(int(bs * .22), int(bs * .2), int(bs * .8), int(bs * .8), start=30, extent=120, style="arc", outline="#f6ffd0", width=lw)
        w.geometry(f"{bs}x{bs}+-300+-300")
        self.ball_win = w

    def ball_place(self, x, y):
        try:
            self.ball_win.geometry(f"+{int(x - self.BS / 2)}+{int(y - self.BS / 2)}")
        except (tk.TclError, AttributeError):
            pass

    def ball_clear(self):
        self.ball = None
        if self.ball_win is not None:
            try:
                self.ball_win.destroy()
            except tk.TclError:
                pass
            self.ball_win = None

    def ball_fly(self, x1, y1, dur, arc):
        b = self.ball
        if b:
            b["carried"] = False
            b["fly"] = (b["x"], b["y"], x1, y1, time.time(), dur, arc * SC)

    def ball_update(self, now):
        b = self.ball
        if not b:
            return
        if b["carried"]:
            b["x"] = self.x + self.DW / 2 + self.face * self.DW * 0.40
            b["y"] = self.y + self.DH * 0.55
        elif b["fly"]:
            x0, y0, x1, y1, t0, dur, arc = b["fly"]
            p = min(1.0, (now - t0) / dur)
            b["x"] = x0 + (x1 - x0) * p
            b["y"] = y0 + (y1 - y0) * p - arc * 4 * p * (1 - p)
            if p >= 1.0:
                b["fly"] = None
        self.ball_place(b["x"], b["y"])

    def ball_start(self, hx, hy, tx, ty):
        self.ball_ensure()
        self.ball = {"x": hx, "y": hy, "fly": None, "carried": False}
        self.ball_fly(tx, ty, 0.9, 150)
        self.face = 1 if tx >= self.x + self.DW / 2 else -1
        if self.cfg["sound"]:
            play([(500, 40), (800, 60)])

    def ball_pickup(self):
        if self.ball:
            self.ball["carried"] = True; self.ball["fly"] = None
        self.say("got it!", 2)
        if self.cfg["sound"]:
            play(BARK)

    def ball_drop(self):
        if self.ball:
            self.ball_fly(self.ball["x"] + self.face * 40 * SC, self.y + self.DH - 6 * SC, 0.45, 40)
        self.happy_until = time.time() + 4
        for i in range(4):
            self.hearts.append({"x": random.uniform(-30, 30) * SC, "t": time.time() + i * 0.12})
        self.say(random.choice(["fetched! who's a good boy? (me)", "again again again!", "ball delivered. treat?", "i am built for this"]), 4)
        if self.cfg["sound"]:
            play(JINGLE)

    def cmd_fetch(self):
        px, py = self.root.winfo_pointerxy()
        tx = ty = 0.0
        for _ in range(30):
            tx = random.uniform(self.L + self.DW, max(self.L + self.DW + 1, self.R - self.DW))
            ty = random.uniform(self.T + self.DH * 1.3, max(self.T + self.DH * 1.3 + 1, self.B - 24 * SC))
            if ((tx - px) ** 2 + (ty - py) ** 2) ** 0.5 > 320 * SC:
                break
        side = 1 if px < (self.L + self.R) / 2 else -1  # Charlie waits on the inner side of your hand

        def back():
            qx, qy = self.root.winfo_pointerxy()
            return qx - self.DW / 2 + side * 90 * SC, qy - self.DH + 30 * SC
        hx, hy = self.home()
        self.start([
            {"k": "say", "text": random.choice(["BALL?! yes!!", "throw it throw it", "i'm on it!"]), "secs": 2},
            {"k": "call", "fn": lambda: self.ball_start(px, py, tx, ty)},
            {"k": "wait", "t": 0.9},
            {"k": "go", "x": tx - self.DW / 2, "y": ty - self.DH + 8 * SC, "sp": 900},
            {"k": "call", "fn": self.ball_pickup},
            {"k": "go", "xy": back, "sp": 700},
            {"k": "call", "fn": self.ball_drop},
            {"k": "wait", "t": 1.8},
            {"k": "call", "fn": self.ball_clear},
            {"k": "go", "x": hx, "y": hy, "sp": 400},
        ])

    def cmd_follow(self):
        self.wake(); self.cancel(); self.follow_until = time.time() + 60
        self.say("on your heels for the next minute, boss", 4)

    def stop_moving(self):
        self.wake(); self.cancel(); self.follow_until = 0.0; self.last_act = time.time()

    def pet(self):
        if self.focus:
            self.set_focus(False, nudged=True); return
        if self.sleeping:
            self.wake(); self.say("huh? i'm up!", 3); return
        self.last_act = time.time(); self.happy_until = time.time() + 4
        self.cfg["pets"] += 1
        for i in range(4):
            self.hearts.append({"x": random.uniform(-30, 30) * SC, "t": time.time() + i * 0.12})
        if self.cfg["sound"]:
            play(JINGLE)
        if random.random() < 0.35:
            self.say(random.choice(["yesss right there", "best human fr", "my bell is ringing, i'm so happy", "*tail helicopter*"]), 3, log=False)

    def set_focus(self, on, nudged=False):
        if on == self.focus:
            return
        self.focus = on
        self.wake(); self.cancel()
        if on:
            self.bubble = None
            self.add_log("Charlie", "Focus mode on. I'll sit silently. Click me or type 'stop focus' to nudge me back.")
            self.say("shhh. focus mode.", 2, log=False)
        else:
            self.last_act = time.time()
            self.say("yo you nudged me! focus mode off. proud of you", 4)
            if self.cfg["sound"]:
                play(BARK)

    # ----- timers -----
    def new_timer(self, label, seconds, repeat=False):
        t = {"id": "%x" % random.getrandbits(32), "label": (label or "Timer")[:40], "end": time.time() + seconds, "period": float(seconds),
             "repeat": bool(repeat), "paused": False, "left": float(seconds)}
        self.timers.append(t)
        self.save(); self.refresh_timer_win()
        return t

    def remaining(self, t):
        return t["left"] if t["paused"] else max(0.0, t["end"] - time.time())

    def pause_timer(self, t):
        if not t["paused"]:
            t["left"] = self.remaining(t); t["paused"] = True
        self.save(); self.refresh_timer_win()

    def resume_timer(self, t):
        if t["paused"]:
            t["end"] = time.time() + t["left"]; t["paused"] = False
        self.save(); self.refresh_timer_win()

    def extend_timer(self, t, seconds):
        if t["paused"]:
            t["left"] += seconds
        else:
            t["end"] += seconds
        self.save(); self.refresh_timer_win()

    def remove_timer(self, t):
        if t in self.timers:
            self.timers.remove(t)
        self.save(); self.refresh_timer_win()

    def describe_timer(self, t):
        return f"{t['label']}: {fmt(self.remaining(t))}" + (" (paused)" if t["paused"] else "") + (f", repeats every {human(t['period'])}" if t["repeat"] else "")

    def find_timers(self, q):
        """Timers named in the text: by number ('timer 2'), by position, or by a label word. Empty list = none named."""
        if not self.timers:
            return []
        m = re.search(r"(?:timer|number|#)\s*(\d+)\b|\b(\d+)(?:st|nd|rd|th)\b", q)
        if m:
            i = int(m.group(1) or m.group(2)) - 1
            return [self.timers[i]] if 0 <= i < len(self.timers) else []
        if re.search(r"\b(last|latest|newest)\b", q):
            return [self.timers[-1]]
        if re.search(r"\b(first|oldest)\b", q):
            return [self.timers[0]]
        words = clean_label(q).split()
        hits = [t for t in self.timers if any(w in t["label"].lower() for w in words)] if words else []
        return hits

    def timers_cmd(self, q):
        """Stop, pause, resume, extend and list timers. Returns True if the text was about timers."""
        has_timer = re.search(r"\b(timers?|alarms?|countdowns?)\b", q)
        stop_v = r"\b(stop|cancel|delete|remove|clear|end|kill|dismiss|turn off|switch off|disable|get rid of)\b"
        if has_timer and re.search(stop_v, q):
            if not self.timers:
                self.say("there are no timers running.", 4); return True
            if re.search(r"\ball\b|\beveryone\b|\bevery\b|\beverything\b", q):
                n = len(self.timers); self.timers.clear(); self.save(); self.refresh_timer_win()
                self.say(f"stopped all {n} timer{'s' if n != 1 else ''}.", 4); return True
            hits = self.find_timers(q)
            if not hits and len(self.timers) == 1:
                hits = list(self.timers)
            if not hits and not clean_label(q):
                hits = list(self.timers) if len(self.timers) == 1 else []
            if not hits:
                names = ", ".join(t["label"] for t in self.timers)
                self.say(f"which timer? you have: {names}. say 'stop timer {self.timers[0]['label']}' or 'stop all timers'.", 8); return True
            for t in hits:
                self.remove_timer(t)
            self.say("stopped: " + ", ".join(t["label"] for t in hits), 4); return True
        if has_timer and re.search(r"\b(pause|hold|freeze)\b", q) or (not has_timer and re.match(r"^(pause|hold on)$", q) and self.timers and self.study["phase"] == "idle"):
            hits = self.find_timers(q) or (list(self.timers) if len(self.timers) == 1 or re.search(r"\ball\b", q) else [])
            if not self.timers:
                self.say("no timers to pause.", 3); return True
            if not hits:
                self.say("which timer should i pause? " + ", ".join(t["label"] for t in self.timers), 6); return True
            for t in hits:
                self.pause_timer(t)
            self.say("paused: " + ", ".join(t["label"] for t in hits), 4); return True
        if has_timer and re.search(r"\b(resume|unpause|continue|restart|start again)\b", q):
            hits = self.find_timers(q) or [t for t in self.timers if t["paused"]]
            if not hits:
                self.say("no paused timers.", 3); return True
            for t in hits:
                self.resume_timer(t)
            self.say("resumed: " + ", ".join(t["label"] for t in hits), 4); return True
        if re.search(r"\b(add|extend|plus|more)\b", q) and has_timer and re.search(r"\d", q) and not re.search(r"\b(set|new|create)\b", q):
            d, rest = parse_dur(q, bare_minutes=True)
            hits = self.find_timers(rest) or (list(self.timers) if len(self.timers) == 1 else [])
            if d and hits:
                for t in hits:
                    self.extend_timer(t, d)
                self.say(f"added {human(d)} to {', '.join(t['label'] for t in hits)}", 4); return True
            if d:
                self.say("which timer? " + ", ".join(t["label"] for t in self.timers), 5); return True
        if re.search(r"\b(list|show|what|which|any|how much)\b.*\b(timers?|alarms?|time left)\b|\btimers? (left|status|list)\b|\btime left\b", q):
            if not self.timers:
                self.say("no timers running. say 'set timer 10 tea' to start one.", 5)
            else:
                msg = "\n".join(f"{i + 1}. {self.describe_timer(t)}" for i, t in enumerate(self.timers))
                self.add_log("Charlie", "Timers:\n" + msg)
                self.say("; ".join(self.describe_timer(t) for t in self.timers), 10, log=False)
            return True
        return False

    def set_timer_cmd(self, q):
        d, rest = parse_dur(q, bare_minutes=bool(re.search(r"\btimer\b", q)))
        repeat = bool(re.search(r"\bevery\b|\brepeat", q))
        label = clean_label(rest)
        if d is None or d <= 0:
            self.pending = {"label": label, "repeat": repeat, "until": time.time() + 60}
            self.say("how long should the timer run? (like 10 min)", 8); return True
        if repeat:
            nt = nudge_type(q)
            if nt and nt != "sleep":
                n = self.cfg["nudge"][nt]
                n["on"] = True; n["min"] = max(1, round(d / 60)); self.reset_nx(nt); self.save()
                self.say(f"done. i'll remind you about {nt} every {human(d)}. (that's my built-in {NUDGE_LABEL[nt].lower()} nudge, edit it in settings)", 8); return True
        t = self.new_timer(label or "Timer", d, repeat)
        self.say(f"timer '{t['label']}' set for {human(d)}" + (" and it repeats" if repeat else "") + ". say 'stop timer' to cancel it.", 6)
        return True

    def tick_timers(self, now):
        for t in list(self.timers):
            if t["paused"] or now < t["end"]:
                continue
            self.say(f"timer up: {t['label']}!", 12, important=True)
            if self.cfg["sound"]:
                play(JINGLE * 2)
            if t["repeat"]:
                t["end"] += t["period"] * (1 + int((now - t["end"]) // t["period"]))
            else:
                self.timers.remove(t)
            self.save(); self.refresh_timer_win()

    # ----- study -----
    def start_study(self, work=None, brk=None, goal=None):
        st = self.cfg["study"]
        if work:
            st["work"] = max(1, min(240, int(work)))
        if brk:
            st["brk"] = max(1, min(60, int(brk)))
        if goal:
            st["goal"] = max(1, min(20, int(goal)))
        self.save()
        self.set_focus(False)
        self.cancel(); self.wake()
        self.study.update(phase="work", left=st["work"] * 60, round=0, paused=False)
        self.say(f"glasses on. session 1 of {st['goal']}: {st['work']} min work, {st['brk']} min breaks. let's go.", 7, important=True)
        self.refresh_study_win()

    def stop_study(self):
        was = self.study["phase"] != "idle"
        self.study.update(phase="idle", left=0, round=0, paused=False)
        self.refresh_study_win()
        return was

    def pause_study(self, pause=None):
        if self.study["phase"] == "idle":
            return False
        self.study["paused"] = (not self.study["paused"]) if pause is None else pause
        self.refresh_study_win()
        return True

    def skip_phase(self):
        if self.study["phase"] == "idle":
            return False
        self.study["left"] = 1; self.study["paused"] = False
        self.tick_study()
        return True

    def tick_study(self):
        s = self.study
        if s["phase"] == "idle" or s["paused"]:
            return
        s["left"] -= 1
        if s["left"] > 0:
            self.refresh_study_win(); return
        st = self.cfg["study"]
        if s["phase"] == "work":
            s["round"] += 1; self.cfg["sessions"] += 1
            if s["round"] >= st["goal"]:
                s["phase"] = "idle"; self.say(f"GOAL HIT. {st['goal']} sessions done. so proud!", 10, important=True)
            else:
                s["phase"] = "break"; s["left"] = st["brk"] * 60
                self.say(f"session {s['round']} done! break for {st['brk']} min.", 9, important=True)
            if self.cfg["sound"]:
                play(JINGLE)
        else:
            s["phase"] = "work"; s["left"] = st["work"] * 60
            self.say(f"break over. session {s['round'] + 1} of {st['goal']}. glasses back on.", 6, important=True)
        self.refresh_study_win()

    def parse_study(self, q):
        w = b = g = None
        m = re.search(r"(\d+)\s*/\s*(\d+)(?:\s*/\s*(\d+))?", q)
        if m:
            w, b, g = int(m.group(1)), int(m.group(2)), int(m.group(3)) if m.group(3) else None
            return w, b, g
        m = re.search(r"(\d+)\s*(?:sessions?|rounds?|pomodoros?|times|cycles)\b|\b(?:sessions?|rounds?|goal)\s*(?:of|to|is|:)?\s*(\d+)", q)
        if m:
            g = int(m.group(1) or m.group(2)); q = q[:m.start()] + " " + q[m.end():]
        m = re.search(r"\bbreaks?\s*(?:of|for|is|to|:)?\s*(\d+(?:\.\d+)?)\s*(?:min\w*)?|(\d+(?:\.\d+)?)\s*(?:min\w*\s*)?breaks?\b", q)
        if m:
            b = int(float(m.group(1) or m.group(2))); q = q[:m.start()] + " " + q[m.end():]
        d, _ = parse_dur(re.sub(r"\b(?:break|sessions?)\b", " ", q), bare_minutes=True)
        if d:
            w = max(1, int(round(d / 60)))
        return w, b, g

    def study_cmd(self, q):
        if not re.search(r"\b(study|studying|pomodoro|pomo)\b|\b(skip|end)\b.*\b(break|session)\b", q):
            if re.match(r"^(pause|resume|continue)$", q) and self.study["phase"] != "idle" and not self.timers:
                pass
            else:
                return False
        off_words = r"(?:stop|end|quit|cancel|exit|finish|finished|done|off|disable|disabled|kill|abort|leave|shut|close|no more|turn off|switch off|get out of)"
        study_words = r"(?:study|studying|studies|pomodoro|pomo)"
        if re.search(rf"\b{off_words}\b.*\b{study_words}\b|\b{study_words}\b.*\b{off_words}\b", q) and not re.search(r"\b(skip|end|finish)\b.*\bbreak\b", q):
            self.say("study mode over. nice work!" if self.stop_study() else "study mode isn't running.", 4); return True
        if re.search(r"\bskip\b", q) or re.search(r"\b(end|finish)\b.*\bbreak\b", q):
            if self.study["phase"] == "idle":
                self.say("study mode isn't running.", 3)
            elif "break" in q and self.study["phase"] != "break":
                self.say("you're mid-session, not on a break. keep going, you've got this.", 4)
            else:
                self.skip_phase()
            return True
        if re.search(r"\b(pause|hold|break from)\b", q) and not re.search(r"\bbreak\b.*\d", q):
            self.say("study paused. say 'resume study' when ready." if self.pause_study(True) else "study mode isn't running.", 4); return True
        if re.search(r"\b(resume|continue|unpause)\b", q):
            self.say("back to it!" if self.pause_study(False) else "study mode isn't running.", 4); return True
        if re.search(r"\b(status|left|remaining|how long)\b", q) and self.study["phase"] != "idle":
            self.say(self.study_status(), 8); return True
        w, b, g = self.parse_study(q)
        editing = re.search(r"\b(set|change|make|edit|update|default)\b", q) and self.study["phase"] != "idle"
        if editing and (w or b or g):
            st = self.cfg["study"]
            if w: st["work"] = w
            if b: st["brk"] = b
            if g: st["goal"] = g
            self.save(); self.refresh_study_win()
            self.say(f"updated for the next rounds: {st['work']} min work, {st['brk']} min break, {st['goal']} sessions.", 7); return True
        if self.study["phase"] != "idle" and not (w or b or g):
            self.say(self.study_status(), 8); return True
        self.start_study(w, b, g)
        return True

    def study_status(self):
        s, st = self.study, self.cfg["study"]
        if s["phase"] == "idle":
            return "study mode isn't running."
        return f"{'working' if s['phase'] == 'work' else 'on break'}: {fmt(s['left'])} left, session {min(s['round'] + 1, st['goal'])} of {st['goal']}" + (" (paused)" if s["paused"] else "")

    # ----- nudges -----
    def reset_nx(self, t):
        self.nx[t] = time.time() + self.cfg["nudge"][t]["min"] * 60

    def pick_line(self, t):
        pool = list(LINES[t][self.cfg["vibe"]]) + list(self.cfg["custom"].get(t, []))
        return random.choice(pool)

    def fire_nudge(self, t):
        self.say(self.pick_line(t), 9)
        self.happy_until = time.time() + 2; self.open_until = time.time() + 1.5
        if self.cfg["sound"]:
            play(BARK)

    def tick_nudges(self, now):
        for t in ("water", "break", "eyes", "food"):
            n = self.cfg["nudge"][t]
            if not n["on"] or now < self.nx[t]:
                continue
            if self.blocked():
                self.nx[t] = now + 60
            else:
                self.reset_nx(t); self.fire_nudge(t)
        n = self.cfg["nudge"]["sleep"]
        if n["on"] and not self.blocked():
            try:
                hh, mm = [int(p) for p in n["at"].split(":")]
            except ValueError:
                hh, mm = 23, 0
            lt = time.localtime(now)
            at = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, hh, mm, 0, 0, 0, -1))
            if 0 <= now - at < 3 * 3600 and now >= self.sleep_next:
                self.sleep_next = now + 30 * 60; self.fire_nudge("sleep")

    # ----- 1 second loop -----
    def sec(self):
        now = time.time()
        try:
            self.fg = fg_exe()
            self.tick_nudges(now)
            self.tick_timers(now)
            self.tick_study()
            self.refresh_timer_win()
            if self.sleeping and self.sleep_auto and now - self.sleep_start > 90:
                self.wake()
            if time.strftime("%Y-%m-%d") != self.cfg["day"]:
                self.cfg["day"] = time.strftime("%Y-%m-%d"); self.cfg["pets"] = 0; self.cfg["sessions"] = 0
            self.save()
        except Exception as e:  # never let the loop die
            print("sec error:", repr(e), file=sys.stderr)
        self.root.after(1000, self.sec)

    # ----- brain -----
    def brain(self, now):
        px, py = self.cv.winfo_pointerxy()
        if (px, py) != self.last_ptr:
            self.last_ptr = (px, py); self.last_move = now
        if self.script or self.sleeping:
            return
        forced = now < self.follow_until
        if self.ui_open() and not forced:
            # a menu or dialog is open: stay in the corner so Charlie never covers it
            # (but sit, not stand, while studying / in focus mode)
            self.rest = "sit"  # chat/menu open: Charlie sits quietly in his corner and answers
            self.last_act = now
            if not self.at_home() and not self.goal:
                hx, hy = self.home(); self.go(hx, hy, 520)
            return
        if self.quiet_now() and not forced:
            self.rest = "sit"
            hx, hy = self.home()
            if not self.at_home() and not self.goal:
                self.go(hx, hy, 320)
            return
        if (self.cfg["follow"] or forced) and now - self.last_move < 4:
            self.last_act = now; self.rest = "stand"
            dist = abs(px - (self.x + self.DW / 2)) + abs(py - (self.y + self.DH))
            if dist > 150 * SC:
                side = -1 if px > self.x + self.DW / 2 else 1
                self.go(px - self.DW // 2 + side * 90 * SC, py - self.DH + 30 * SC, 700 if dist > 500 * SC else 320)
            else:
                self.goal = None; self.face = 1 if px >= self.x + self.DW / 2 else -1
            return
        if self.goal:
            return
        if now - self.last_act > 6 and not self.at_home():
            hx, hy = self.home(); self.go(hx, hy, 320); self.rest = "stand"; return
        if not self.cfg["fidgets"]:
            self.rest = "stand"; return
        idle = now - self.last_act
        if idle > 10 and self.rest == "stand":
            self.rest = "sit"
        if random.random() < 0.01:
            self.open_until = now + 1.4
        if idle > 120 and self.at_home():
            self.rest = "sleep"; self.sleeping = True; self.sleep_auto = True; self.sleep_start = now

    # ----- main loop -----
    def tick(self):
        now = time.time(); dt = min(0.1, now - self.last); self.last = now
        try:
            self.run_script(now)
            self.brain(now)
            self.move(dt)
            self.ball_update(now)
            self.render(now)
        except Exception as e:
            print("tick error:", repr(e), file=sys.stderr)
        self.root.after(33, self.tick)

    def move(self, dt):
        moving = False; sp = 0
        if self.goal:
            gx, gy, gs = self.goal
            dx, dy = gx - self.x, gy - self.y
            d = (dx * dx + dy * dy) ** 0.5; step = gs * dt
            if d <= step or d < 1:
                self.x, self.y = gx, gy; self.goal = None
            else:
                self.x += dx / d * step; self.y += dy / d * step; moving = True; sp = gs / SC
                if abs(dx) > 2:
                    self.face = 1 if dx > 0 else -1
        self.pose = ("run" if sp >= 130 else "walk") if moving else self.rest
        if self.fx and self.fx[0] in ("spin", "roll"):
            self.face = 1 if int((time.time() - self.fx[1]) * 8) % 2 == 0 else -1
        self.ft += dt
        fd = 0.09 if self.pose == "run" else 0.15 if self.pose == "walk" else 0.9 if self.pose == "sleep" else 0.28
        if self.ft >= fd:
            self.ft = 0.0; self.frame = (self.frame + 1) % 4
        self.x = min(max(self.x, self.L), self.R - self.DW); self.y = min(max(self.y, self.T), self.B - self.DH)

    def render(self, now):
        self.apply_geometry()
        happy = now < self.happy_until
        tongue = self.pose == "run" or now < self.open_until or (happy and self.pose not in ("sleep", "walk"))
        blink = (now % 4.3) < 0.13
        key = (self.pose, self.frame, self.face, happy, tongue, self.study_work(), blink)
        if key != self.drawn:
            self.drawn = key
            self.cv.delete("dog")
            draw_dog(self.cv, self.DX, self.DY, self.s, self.face, self.pose, self.frame, happy, tongue, self.study_work(), blink)
            self.cv.tag_lower("dog")
        self.cv.delete("ui")
        if self.bubble:
            text, until, important = self.bubble
            if now > until or (self.focus and not important):
                self.bubble = None
            else:
                self.draw_bubble(text)
        alive = []
        for h in self.hearts:
            age = now - h["t"]
            if age < 0:
                alive.append(h); continue
            if age < 1.2:
                alive.append(h)
                self.cv.create_text(self.DX + self.DW // 2 + h["x"], self.DY - 6 * SC - age * 40 * SC, text="\u2665", fill="#ff5f87", font=("Segoe UI Symbol", int(16 * SC), "bold"), tags="ui")
        self.hearts = alive
        if self.sleeping and int(now * 0.6) % 2 == 0:
            self.cv.create_text(self.DX + self.DW // 2 + 30 * SC, self.DY + 10 * SC, text="Z z", fill="#cfe3ff", font=("Consolas", int(14 * SC), "bold"), tags="ui")
        if self.study["phase"] != "idle":
            lab = f"{'study' if self.study['phase'] == 'work' else 'break'} {fmt(self.study['left'])}" + (" (paused)" if self.study["paused"] else "")
            self.cv.create_text(self.DX + self.DW // 2, self.WH - self.DH - 2, text=lab, fill="#ffcf40", font=("Consolas", int(11 * SC), "bold"), anchor="s", tags="ui")

    def draw_bubble(self, text):
        maxw = int(230 * SC)
        left_half = (self.x + self.DW / 2) < (self.L + self.R) / 2
        ax = self.DX if left_half else self.DX + self.DW
        anchor = "nw" if left_half else "ne"
        item = self.cv.create_text(ax + (10 * SC if left_half else -10 * SC), 0, text=text, width=maxw, anchor=anchor, fill="#1b1d36",
                                   font=("Segoe UI", int(10 * SC), "bold"), tags="ui")
        x1, y1, x2, y2 = self.cv.bbox(item)
        top = max(4, self.WH - self.DH - (y2 - y1) - 34 * SC)
        self.cv.move(item, 0, top - y1)
        x1, y1, x2, y2 = self.cv.bbox(item)
        r = self.cv.create_rectangle(x1 - 8 * SC, y1 - 6 * SC, x2 + 8 * SC, y2 + 6 * SC, fill="#ffffff", outline="#0d1230", width=3, tags="ui")
        tx = x1 + 14 * SC if left_half else x2 - 14 * SC
        tail = self.cv.create_polygon(tx - 6 * SC, y2 + 6 * SC, tx + 6 * SC, y2 + 6 * SC, tx, y2 + 18 * SC, fill="#ffffff", outline="#0d1230", width=3, tags="ui")
        self.cv.tag_raise(tail); self.cv.tag_raise(item)
        self.cv.tag_lower(r, item)

    # ----- chat: understanding what you type -----
    @staticmethod
    def norm(s):
        q = re.sub(r"\s+", " ", re.sub(r"[!?.]+$", "", s.lower())).strip()
        return re.sub(r"^(?:hey |hi |ok |okay |please |pls |charlie,? |can you |could you |would you |will you |i want you to |i need you to |lets |let's )+", "", q).strip()

    def on_chat(self, text):
        text = text.strip()
        if not text:
            return
        self.add_log("You", text)
        q = self.norm(text)
        if self.pending:
            p, self.pending = self.pending, None
            if time.time() < p["until"]:
                d, rest = parse_dur(q, bare_minutes=True)
                if d:
                    t = self.new_timer(p["label"] or clean_label(rest) or "Timer", d, p["repeat"])
                    self.say(f"timer '{t['label']}' set for {human(d)}.", 5); return
        if self.focus:
            if re.search(r"focus.*(off|stop|end)|\b(stop|end|exit|wake|nudge|off|done|finished|quit|cancel|disable|enough|back|hello|hi|hey|wake up|stop it)\b", q):
                self.set_focus(False, nudged=True)
            else:
                self.add_log("sys", "Charlie is in focus mode. Type 'stop focus' or click him to nudge him awake.")
            return
        # stop/off requests for study, focus, timers, DND are always handled locally and instantly,
        # so the AI can never misread "stop study mode" and start the timer + glasses
        if re.search(r"\b(stop|end|quit|cancel|exit|finish|done|off|disable|kill|abort|enough|no more|don'?t|dont|not|never)\b", q) \
                and re.search(r"\b(study|studying|pomodoro|pomo|focus|timers?|alarms?|dnd|do not disturb|everything)\b|don'?t disturb", q):
            try:
                self.chain = False
                if self.command(q, text):
                    self.save(); return
            except Exception as e:
                print("local stop error:", repr(e), file=sys.stderr)
        if self.agent and self.api_key():
            self.ask_claude(text); return  # Claude handles everything, and drives Charlie through its 'charlie' tool
        raw_parts = [p for p in SPLIT_RE.split(text) if p and p.strip()] or [text]
        self.chain = len(raw_parts) > 1; self.chain_started = False
        handled_any = False
        try:
            for rp in raw_parts:
                if self.command(self.norm(rp), rp):
                    handled_any = True
                elif len(raw_parts) > 1:
                    self.add_log("sys", f"(i didn't understand: '{rp}')")
        finally:
            self.chain = False
        if handled_any:
            self.save(); return
        for pat, replies in CHAT:
            if re.search(pat, q):
                self.say(random.choice(replies), 5); return
        if re.search(r"\b(timer|remind|study|focus|turn|set|stop|start|reminder|nudge|pause|resume)\b", q):
            self.say("hmm, i didn't get that one. type 'help' and i'll show you what i understand.", 6)
        else:
            self.say(random.choice(FALLBACK), 5)
        if self.agent and not self.key_hint:
            self.key_hint = True
            self.add_log("sys", "To chat about anything and control this PC (open apps, search, files, settings), click 'API key' below and paste a free Gemini key (aistudio.google.com/apikey).")

    # ----- Claude brain -----
    def api_key(self):
        return (os.environ.get("ANTHROPIC_API_KEY") or self.cfg.get("apiKey") or "").strip()

    def ask_key(self):
        parent = self.wins.get("chat") or self.root
        k = simpledialog.askstring("Claude API key", "Paste your FREE Google Gemini key (starts with AIza, get it at aistudio.google.com/apikey)\nor an Anthropic key (sk-ant-).\nIt is stored only on this PC, in Charlie's settings file.",
                                   show="*", parent=parent)
        if k and k.strip().lower() == "remove":
            self.cfg["apiKey"] = ""; self.save()
            self.add_log("sys", "API key removed.")
        elif k and k.strip():
            self.cfg["apiKey"] = k.strip(); self.save()
            self.add_log("sys", "API key saved. Ask me anything now, or tell me to do something on your laptop.")
        elif k is not None:
            self.add_log("sys", "No key entered, so the saved key was kept. (Type 'remove' to delete it.)")

    def ask_claude(self, text):
        if self.busy:
            self.add_log("sys", "Still working on your last message, one moment.")
            return
        self.busy = True
        self.set_status("thinking...")

        def work():
            try:
                self.uiq.put(("reply", self.agent.ask(text)))
            except Exception as e:
                self.uiq.put(("err", str(e) or repr(e)))
        threading.Thread(target=work, daemon=True).start()

    def set_status(self, text):
        if self.chat_status is not None:
            try:
                self.chat_status.set(text)
            except tk.TclError:
                self.chat_status = None

    def pump(self):
        """Runs on the UI thread: handle messages from the Claude worker thread."""
        try:
            while True:
                item = self.uiq.get_nowait()
                kind = item[0]
                if kind == "status":
                    self.set_status(item[1])
                elif kind == "reply":
                    self.busy = False; self.set_status("")
                    self.add_log("Claude", item[1]); self.say(item[1][:140], 6, log=False)
                elif kind == "err":
                    self.busy = False; self.set_status("")
                    self.add_log("sys", item[1])
                elif kind == "charlie":
                    box = item[2]
                    try:
                        self.chain = False
                        box["out"] = "Charlie did it." if self.command(self.norm(item[1]), item[1]) else "Charlie didn't understand that command."
                    except Exception as e:
                        box["out"] = f"Charlie failed: {e}"
                    box["ev"].set()
                elif kind == "confirm":
                    self.confirm_dialog(item[1], item[2], item[3])
        except queue.Empty:
            pass
        except Exception as e:
            print("pump error:", repr(e), file=sys.stderr)
        self.root.after(100, self.pump)

    def confirm_dialog(self, cmd, reason, box):
        self.open_chat()
        w = self.dialog("confirm", "Claude wants to run a command")
        ttk.Label(w, text=reason or "Claude wants to run this PowerShell command:", wraplength=520, font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=12, pady=(10, 4))
        t = tk.Text(w, width=70, height=min(12, max(3, cmd.count("\n") + 2)), wrap="word", font=("Consolas", 10), bg="#101426", fg="#e8ecff")
        t.insert("1.0", cmd); t.config(state="disabled"); t.pack(padx=12, pady=4)
        done = []

        def answer(a):
            if done:
                return
            done.append(a); box["ans"] = a; box["ev"].set()
            try:
                w.destroy()
            except tk.TclError:
                pass
        row = ttk.Frame(w); row.pack(pady=10)
        ttk.Button(row, text="Run", command=lambda: answer("yes")).pack(side="left", padx=4)
        ttk.Button(row, text="Always allow this session", command=lambda: answer("always")).pack(side="left", padx=4)
        ttk.Button(row, text="Cancel", command=lambda: answer("no")).pack(side="left", padx=4)
        w.protocol("WM_DELETE_WINDOW", lambda: answer("no"))

    def show_help(self):
        self.open_chat()
        self.add_log("Charlie", HELP_TEXT)
        self.say("all the commands are in the chat window!", 4, log=False)

    def status_text(self):
        c = self.cfg
        lines = []
        lines.append("Timers: " + ("; ".join(self.describe_timer(t) for t in self.timers) if self.timers else "none"))
        lines.append("Study: " + self.study_status())
        lines.append("Focus mode: " + ("on" if self.focus else "off") + " | Do not disturb: " + ("on" if c["dnd"] else "off") + " | Sounds: " + ("on" if c["sound"] else "off"))
        nud = []
        for t in ("water", "break", "eyes", "food"):
            n = c["nudge"][t]; nud.append(f"{t} " + (f"every {n['min']} min" if n["on"] else "off"))
        n = c["nudge"]["sleep"]; nud.append("sleep " + (f"at {n['at']}" if n["on"] else "off"))
        lines.append("Nudges: " + ", ".join(nud) + f" | vibe: {c['vibe']}")
        lines.append(f"Follow cursor: {'on' if c['follow'] else 'off'} | Home corner: {c['home']} | Pets today: {c['pets']} | Study sessions today: {c['sessions']}")
        return "\n".join(lines)

    OFF_RE = re.compile(r"\b(off|stop|stopping|end|ending|quit|cancel|exit|finish|finished|done|disable|disabled|kill|abort|leave|shut|close|enough|no more|not|don'?t|dont|without|never|over|pause|halt|get rid|go away|turn it off|switch it off)\b")
    ON_RE = re.compile(r"\b(on|start|begin|enable|enabled|activate|resume|again|back on|let'?s|lets|want|need|going to|gonna|time to|help me|with me)\b")
    TOPICS = (
        ("study", r"\b(study|studying|studies|pomodoro|pomo|revise|revision|homework|exam)\b"),
        ("focus", r"\b(focus|focusing|focused|concentrate|concentrating|deep work|no distractions?)\b"),
        ("dnd", r"do not disturb|don'?t disturb|\bdnd\b|quiet mode|silent mode|leave me alone|be quiet|shut up|stay quiet"),
        ("sound", r"\b(sounds?|audio|barking|barks?|noise|volume)\b"),
        ("follow", r"\b(follow|following|chasing|chase)\b.*\b(cursor|mouse|pointer)\b|\b(cursor|mouse|pointer)\b.*\b(follow|following|chase)\b"),
    )

    def smart_cmd(self, q):
        """Free-form on/off for the main modes, whatever the wording or word order."""
        topic = next((t for t, rx in self.TOPICS if re.search(rx, q)), None)
        if not topic:
            return False
        c = self.cfg
        off = bool(self.OFF_RE.search(q)) and not (topic == "dnd" and re.search(r"leave me alone|be quiet|shut up|stay quiet", q) and not self.OFF_RE.search(re.sub(r"leave me alone|be quiet|shut up|stay quiet", "", q)))
        strong = re.search(r"\b(off|stop|stopping|end|ending|quit|cancel|exit|finish|finished|done|disable|disabled|kill|abort|shut|enough|no more|over|halt)\b", q)
        if topic in ("study", "focus"):
            off = bool(strong) or bool(re.search(r"\b(don'?t|dont|do not|not|no|never|without|nope)\b", q))
        if topic == "study":
            if off:
                self.say("study mode over. nice work!" if self.stop_study() else "study mode isn't running.", 4); return True
            if re.search(r"\b(pause|hold)\b", q):
                self.say("study paused." if self.pause_study(True) else "study mode isn't running.", 4); return True
            return False  # starting / settings: study_cmd handles it
        if topic == "focus":
            if off:
                if self.focus: self.set_focus(False, nudged=True)
                else: self.say("focus mode isn't on.", 3)
                return True
            self.set_focus(True); return True
        if topic == "dnd":
            c["dnd"] = not off; self.save()
            self.say("DND on. i'll be quiet until you say so." if c["dnd"] else "DND off. nudges are back!", 4); return True
        if topic == "sound":
            if re.search(r"\b(mute|silence|quiet|off|stop|disable|no|without|shut)\b", q) or off:
                c["sound"] = False; self.save(); self.say("muted. no more barking (out loud).", 4)
            else:
                c["sound"] = True; self.save(); self.say("sound is back on!", 3); play(JINGLE)
            return True
        if topic == "follow":
            c["follow"] = not off; self.save()
            if off: self.stop_moving(); self.go(*self.home()[:2], 400); self.say("ok, i'll stay in my corner.", 4)
            else: self.say("i'll trot after your cursor.", 4)
            return True
        return False

    def command(self, q, raw):
        c = self.cfg
        m = None
        if re.match(r"^(help|commands|what can you do|what do you understand|how do i)", q):
            self.show_help(); return True
        if re.match(r"^(status|what'?s running|what is running|show settings|settings summary|summary)$", q):
            self.add_log("Charlie", self.status_text()); self.say("here's where things stand, check the chat.", 4, log=False); self.open_chat(); return True
        if re.match(r"^(settings|options|preferences|open settings|edit settings)$", q):
            self.open_settings(); return True
        if re.search(r"\b(open|show|manage)\b.*\btimers?\b$|^timers$", q):
            self.open_timers(); return True
        if self.smart_cmd(q):
            return True
        # --- do not disturb, mute
        if re.search(r"do not disturb|don'?t disturb|\bdnd\b|quiet mode|silent mode", q):
            c["dnd"] = not re.search(r"\b(off|disable|stop|end|exit)\b", q); self.save()
            self.say("DND on. i'll be quiet until you say so." if c["dnd"] else "DND off. nudges are back!", 4); return True
        if re.match(r"^(mute|silence)( yourself| charlie| sounds?)?$|^(turn off|disable) (the )?(sounds?|sound effects|audio)$", q):
            c["sound"] = False; self.save(); self.say("muted. no more barking (out loud).", 4); return True
        if re.match(r"^unmute|^(turn on|enable) (the )?(sounds?|audio)$", q):
            c["sound"] = True; self.save(); self.say("sound is back on!", 3)
            play(JINGLE); return True
        if re.search(r"\b(timers?|alarms?|countdowns?)\b", q) and self.timers_cmd(q):
            return True
        if re.match(r"^(pause|hold on)$", q) and self.timers and self.study["phase"] == "idle":
            return self.timers_cmd(q)
        if self.study_cmd(q):
            return True
        # --- focus
        if re.search(r"\b(stop|end|quit|exit|leave|disable|turn off)\b.*\bfocus|\bfocus\b.*\b(off|stop|end)", q):
            if self.focus:
                self.set_focus(False, nudged=True)
            else:
                self.say("focus mode isn't on.", 3)
            return True
        if re.search(r"\bfocus\b", q):
            self.set_focus(True); return True
        # --- vibe, corner
        m = re.search(r"\b(chill|funny|unhinged)\b", q)
        if m and (re.search(r"\b(vibe|mode|tone|style|personality)\b", q) or re.match(r"^(be |go |switch to |change to |make it )?(chill|funny|unhinged)$", q)):
            c["vibe"] = m.group(1); self.save(); self.say("vibe set to " + m.group(1) + (" \U0001F480" if m.group(1) == "unhinged" else ""), 3); return True
        m = re.search(r"\b(left|right)\b", q)
        if m and re.search(r"\b(corner|side|home|live|stay|move|go to)\b", q) and not re.search(r"\b(sit|walk|run|follow)\b", q):
            c["home"] = m.group(1); self.save(); self.cmd_home(); self.say(f"home is the {m.group(1)} corner now.", 4); return True
        # --- custom lines
        if re.search(r"\b(list|show)\b.*\b(lines|messages|quotes)\b", q):
            n = [f"{t}: {x}" for t in c["custom"] for x in c["custom"][t]]
            self.add_log("Charlie", "Your lines:\n" + ("\n".join(n) if n else "(none yet. try: add line drink up champ to water)")); self.open_chat(); return True
        m = re.search(r"\b(clear|delete|remove)\b.*\b(?:(water|sleep|break|eyes?|food|all)\b.*)?\b(lines|messages)\b", q)
        if m:
            t = nudge_type(q)
            if t:
                c["custom"][t] = []
            else:
                for k in c["custom"]:
                    c["custom"][k] = []
            self.save(); self.say(f"cleared your {t or 'custom'} lines.", 3); return True
        m = re.match(r"^add\b.*?\b(?:line|message|quote|phrase)\b\s*[:\-]?\s*(.+?)(?:\s+(?:to|for)\s+(?:the\s+)?(water|sleep|break|eyes?|food)\b.*)?$", raw.strip(), re.I)
        if m:
            t = nudge_type(m.group(2) or q) or "water"
            line = m.group(1).strip().strip("\"'")[:120]
            if line:
                c["custom"][t].append(line); self.save(); self.say(f"added to my {t} nudges: \"{line}\"", 5); return True
        # --- stop
        if re.match(r"^(stop|stay|freeze|enough|that'?s enough|calm down|stop everything|cancel everything)$", q):
            self.stop_moving()
            if "everything" in q:
                had = bool(self.timers) or self.study["phase"] != "idle"
                self.timers.clear(); self.stop_study(); self.set_focus(False); self.refresh_timer_win()
                self.say("stopped everything" + (" (timers and study too)." if had else "."), 4)
            else:
                self.say("ok ok, stopping.", 3)
            return True
        # --- nudge settings (interval / bedtime / on-off)
        nt = nudge_type(q)
        verbs_edit = re.search(r"\b(every|each|per|set|change|make|edit|update|move|at)\b", q)
        if nt and verbs_edit and not re.search(r"\b(turn|switch)\s+(on|off)\b|\b(enable|disable)\b|\btimers?\b", q) and not re.search(r"\b(sit|walk)\b", q):
            if nt == "sleep":
                clock = parse_clock(re.sub(r"\b(sleep|bedtime|reminders?|nudges?|set|change|make|to|at)\b", " ", q))
                if clock:
                    c["nudge"]["sleep"].update(at=clock, on=True); self.nx_reset_sleep(); self.save()
                    self.say(f"bedtime nudge is now at {clock}.", 4); return True
            else:
                d, _ = parse_dur(q, bare_minutes=True)
                if d and d >= 60:
                    c["nudge"][nt].update(min=int(round(d / 60)), on=True); self.reset_nx(nt); self.save()
                    self.say(f"{nt} nudge is now every {human(d)}.", 4); return True
        if self.feature_cmd(q):
            return True
        if re.search(r"\b(timer|remind me|alarm|countdown|reminder)\b", q) and not re.search(r"\b(turn|switch)\s+(on|off)\b", q):
            return self.set_timer_cmd(q)
        # --- movement
        if re.search(r"\b(stop|don'?t|no more|quit)\b.*\bfollow", q):
            c["follow"] = False; self.stop_moving(); self.save(); self.go(*self.home()[:2], 400); self.say("ok, i'll stay in my corner. (say 'follow my cursor' to undo)", 5); return True
        if re.search(r"\bfollow (my )?(cursor|mouse)\b", q) or re.search(r"\b(start|keep|resume)\b.*\bfollowing\b", q):
            c["follow"] = True; self.save(); self.say("i'll trot after your cursor.", 4); return True
        if re.search(r"\b(fetch|ball|throw)\b", q):
            self.cmd_fetch(); return True
        if re.search(r"go home|\bhome\b|your corner|your spot|go back", q):
            self.cmd_home(); return True
        if re.search(r"follow me|come here|\bcome\b|\bfollow\b", q):
            self.cmd_follow(); return True
        if re.search(r"\b(sleep|nap|goodnight|good night|bedtime|go to bed)\b", q):
            self.cmd_sleep(); return True
        if re.search(r"\brun\b|zoom|zoomies", q):
            self.cmd_walk(True); return True
        if re.search(r"\bwalk\b", q):
            self.cmd_walk(False); return True
        if re.search(r"\bsit\b", q):
            self.cmd_sit(); return True
        for t in ("spin", "roll", "jump"):
            if re.search(r"\b" + t + r"\b", q):
                self.cmd_trick(t); return True
        if re.search(r"\b(pet|pat|scratch|belly)\b", q):
            self.pet(); return True
        if re.match(r"^(quit|exit|close|bye bye|shut down)( charlie)?$", q):
            self.quit(); return True
        return False

    def nx_reset_sleep(self):
        self.sleep_next = 0.0

    def feature_cmd(self, q):
        """turn on/off: water/sleep/break/eyes/food nudges, all nudges, follow, sounds, bubbles, fidgets, work-quiet, everything."""
        c = self.cfg
        m = re.search(r"\b(turn|switch)\s+(on|off)\b", q)
        if m:
            on = m.group(2) == "on"
        elif re.search(r"\b(enable|unmute|start|resume|activate|allow)\b", q):
            on = True
        elif re.search(r"\b(disable|mute|silence|stop|pause|quit|deactivate)\b|\b(don'?t|do not|no more)\b", q):
            on = False
        else:
            m2 = re.search(r"\b(off|on)\b", q)
            if not m2:
                return False
            on = m2.group(1) == "on"
        nt = nudge_type(q)
        if nt:
            c["nudge"][nt]["on"] = on
            if on and nt != "sleep":
                self.reset_nx(nt)
            self.save(); self.say(f"{NUDGE_LABEL[nt].lower()} nudges {'on' if on else 'off'}.", 3); return True
        if re.search(r"\b(nudges?|reminders?|notifications?)\b", q):
            for k in c["nudge"]:
                c["nudge"][k]["on"] = on
                if on and k != "sleep":
                    self.reset_nx(k)
            self.save(); self.say("all nudges " + ("on." if on else "off."), 3); return True
        if re.search(r"\bfollow", q):
            c["follow"] = on; self.save(); self.say("following your cursor: " + ("on" if on else "off"), 3)
            if not on:
                self.stop_moving()
            return True
        if re.search(r"\b(sounds?|audio|bark|barking|noise|bell)\b", q):
            c["sound"] = on; self.save(); self.say("sounds " + ("on" if on else "off"), 3); return True
        if re.search(r"\b(bubbles?|speech|talking)\b", q):
            c["bubbles"] = on; self.save(); self.add_log("Charlie", "speech bubbles " + ("on" if on else "off (i'll still show timers, and answer in this chat)")); return True
        if re.search(r"\b(fidgets?|idle|yawn\w*)\b", q):
            c["fidgets"] = on; self.save(); self.say("idle fidgets " + ("on" if on else "off"), 3); return True
        if re.search(r"\b(work|vs ?code|quiet|office)\b", q) and re.search(r"\b(quiet|sit|work|vs ?code)\b", q):
            c["workQuiet"] = on; self.save(); self.say("sitting quietly in work apps: " + ("on" if on else "off"), 4); return True
        if re.search(r"\b(everything|all)\b", q):
            c["dnd"] = not on; self.save(); self.say("DND " + ("off. i'm back on duty!" if on else "on. everything's quiet."), 4); return True
        return False

    # ----- UI: clicks, menu -----
    def on_click(self, _e):
        self.pet()

    def build_menu(self):
        self.m = tk.Menu(self.root, tearoff=0)
        self.v_follow = tk.BooleanVar(value=self.cfg["follow"])
        self.v_dnd = tk.BooleanVar(value=self.cfg["dnd"])
        self.v_focus = tk.BooleanVar(value=False)
        self.v_sound = tk.BooleanVar(value=self.cfg["sound"])
        m = self.m
        m.add_command(label="Chat with Charlie...", command=self.open_chat)
        m.add_separator()
        m.add_command(label="Timers...", command=self.open_timers)
        m.add_command(label="Study with me...", command=self.open_study)
        m.add_checkbutton(label="Focus mode (silent)", variable=self.v_focus, command=lambda: self.set_focus(self.v_focus.get()))
        m.add_separator()
        play_m = tk.Menu(m, tearoff=0)
        for label, fn in (("Fetch the ball", self.cmd_fetch), ("Sit", self.cmd_sit), ("Walk", lambda: self.cmd_walk(False)), ("Zoomies", lambda: self.cmd_walk(True)),
                          ("Spin", lambda: self.cmd_trick("spin")), ("Jump", lambda: self.cmd_trick("jump")), ("Roll", lambda: self.cmd_trick("roll")),
                          ("Sleep", self.cmd_sleep), ("Go home", self.cmd_home), ("Follow me for a minute", self.cmd_follow), ("Stop", self.stop_moving)):
            play_m.add_command(label=label, command=fn)
        m.add_cascade(label="Play with Charlie", menu=play_m)
        m.add_separator()
        m.add_checkbutton(label="Follow my cursor", variable=self.v_follow, command=self.menu_follow)
        m.add_checkbutton(label="Do not disturb", variable=self.v_dnd, command=self.menu_dnd)
        m.add_checkbutton(label="Sounds", variable=self.v_sound, command=self.menu_sound)
        m.add_command(label="Settings and nudges...", command=self.open_settings)
        m.add_command(label="What can I say? (help)", command=self.show_help)
        m.add_separator()
        m.add_command(label="Quit Charlie", command=self.quit)

    def on_menu(self, e):
        self.v_focus.set(self.focus); self.v_follow.set(self.cfg["follow"]); self.v_dnd.set(self.cfg["dnd"]); self.v_sound.set(self.cfg["sound"])
        self.menu_open = True; self.goal = None
        try:
            self.m.tk_popup(e.x_root, e.y_root)
        finally:
            self.m.grab_release()
            self.root.after(400, self.menu_closed)

    def menu_closed(self):
        self.menu_open = False

    def menu_follow(self):
        self.cfg["follow"] = self.v_follow.get(); self.save()

    def menu_sound(self):
        self.cfg["sound"] = self.v_sound.get(); self.save()

    def menu_dnd(self):
        self.cfg["dnd"] = self.v_dnd.get(); self.save()
        if self.cfg["dnd"]:
            self.bubble = None

    # ----- windows: chat -----
    def open_chat(self):
        if self.reuse("chat"):
            return
        w = self.dialog("chat", "Chat with Charlie")
        self.chat_text = tk.Text(w, width=62, height=16, wrap="word", state="disabled", bg="#0f1330", fg="#eef0ff", relief="flat", padx=8, pady=6, font=("Segoe UI", 10))
        sb = ttk.Scrollbar(w, command=self.chat_text.yview); self.chat_text.config(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y", pady=(6, 0))
        self.chat_text.pack(fill="both", expand=True, padx=(6, 0), pady=(6, 0))
        self.chat_status = tk.StringVar(value="thinking..." if self.busy else "")
        ttk.Label(w, textvariable=self.chat_status, foreground="#6b7280").pack(side="bottom", anchor="w", padx=8)
        row = ttk.Frame(w); row.pack(side="bottom", fill="x", padx=6, pady=6)
        self.chat_entry = ttk.Entry(row); self.chat_entry.pack(side="left", fill="x", expand=True)

        def send(*_):
            v = self.chat_entry.get(); self.chat_entry.delete(0, "end"); self.on_chat(v)
        ttk.Button(row, text="Send", command=send).pack(side="left", padx=(6, 0))
        if self.agent:
            ttk.Button(row, text="API key", command=self.ask_key).pack(side="left", padx=(6, 0))
            ttk.Button(row, text="New chat", command=lambda: (self.agent.reset(), self.add_log("sys", "Started a fresh conversation."))).pack(side="left", padx=(6, 0))
        self.chat_entry.bind("<Return>", send); self.chat_entry.focus_set()
        self.chat_text.config(state="normal")
        for who, t in self.log[-60:]:
            self.chat_text.insert("end", f"{who}: {t}\n")
        if not self.log:
            self.chat_text.insert("end", ("Charlie: ask me anything, or tell me what to do on your laptop. I can play fetch too!\n" if self.api_key() else
                                          "Charlie: type 'help' to see commands. Click 'API key' to chat like Claude and control your PC.\n"))
        self.chat_text.config(state="disabled"); self.chat_text.see("end")

    # ----- windows: timers -----
    def open_timers(self):
        if self.reuse("timers"):
            return
        w = self.dialog("timers", "Timers")
        w.minsize(430, 0)
        ttk.Label(w, text="Running timers (select one to change it)").pack(anchor="w", padx=10, pady=(10, 2))
        self.tm_list = tk.Listbox(w, height=7, activestyle="none", font=("Consolas", 11), exportselection=False)
        self.tm_list.pack(fill="both", expand=True, padx=10)
        self.tm_ids = []
        bar = ttk.Frame(w); bar.pack(fill="x", padx=10, pady=6)

        def sel():
            i = self.tm_list.curselection()
            return self.timers[i[0]] if i and i[0] < len(self.timers) else (self.timers[0] if len(self.timers) == 1 else None)

        def need(fn):
            t = sel()
            if t:
                fn(t)
            else:
                self.say("select a timer in the list first.", 3)
        ttk.Button(bar, text="Stop", command=lambda: need(self.remove_timer)).pack(side="left")
        ttk.Button(bar, text="Pause / Resume", command=lambda: need(lambda t: self.resume_timer(t) if t["paused"] else self.pause_timer(t))).pack(side="left", padx=4)
        ttk.Button(bar, text="+5 min", command=lambda: need(lambda t: self.extend_timer(t, 300))).pack(side="left")
        ttk.Button(bar, text="Stop all", command=lambda: (self.timers.clear(), self.save(), self.refresh_timer_win())).pack(side="right")
        ttk.Separator(w).pack(fill="x", padx=10, pady=4)
        ttk.Label(w, text="New timer").pack(anchor="w", padx=10)
        row = ttk.Frame(w); row.pack(fill="x", padx=10, pady=4)
        ttk.Label(row, text="Label").pack(side="left")
        self.tm_label = ttk.Entry(row, width=16); self.tm_label.pack(side="left", padx=6); self.tm_label.insert(0, "tea")
        ttk.Label(row, text="Minutes").pack(side="left")
        self.tm_min = ttk.Entry(row, width=6); self.tm_min.pack(side="left", padx=6); self.tm_min.insert(0, "10")
        self.tm_rep = tk.BooleanVar(value=False)
        ttk.Checkbutton(row, text="Repeat", variable=self.tm_rep).pack(side="left")

        def start(minutes=None):
            try:
                mins = float(minutes if minutes is not None else self.tm_min.get())
            except ValueError:
                self.say("type minutes as a number, like 10 or 1.5", 4); return
            if mins <= 0:
                return
            t = self.new_timer(self.tm_label.get().strip() or "Timer", mins * 60, self.tm_rep.get())
            self.say(f"timer '{t['label']}' set for {human(mins * 60)}", 4)
        ttk.Button(row, text="Start", command=start).pack(side="left", padx=6)
        pre = ttk.Frame(w); pre.pack(fill="x", padx=10, pady=(0, 10))
        ttk.Label(pre, text="Quick:").pack(side="left")
        for mn in (1, 5, 10, 15, 25, 30, 60):
            ttk.Button(pre, text=f"{mn}m", width=4, command=lambda mn=mn: start(mn)).pack(side="left", padx=2)
        self.tm_label.focus_set(); w.bind("<Return>", lambda _e: start())
        self.refresh_timer_win()

    def refresh_timer_win(self):
        w = self.wins.get("timers")
        try:
            if w is None or not w.winfo_exists():
                return
            lb = self.tm_list
            cur = lb.curselection()
            keep = cur[0] if cur else None
            lb.delete(0, "end")
            for i, t in enumerate(self.timers):
                lb.insert("end", f"{i + 1}. {t['label'][:22]:<22} {fmt(self.remaining(t)):>8}" + ("  paused" if t["paused"] else "") + ("  repeat" if t["repeat"] else ""))
            if not self.timers:
                lb.insert("end", "No timers running.")
            elif keep is not None and keep < len(self.timers):
                lb.selection_set(keep)
        except tk.TclError:
            pass

    # ----- windows: study -----
    def open_study(self):
        if self.reuse("study"):
            return
        w = self.dialog("study", "Study with me")
        st = self.cfg["study"]
        ttk.Label(w, text="Charlie keeps you company with glasses on and a Pomodoro timer.").pack(anchor="w", padx=12, pady=(10, 4))
        grid = ttk.Frame(w); grid.pack(padx=12, pady=4, anchor="w")
        self.st_vars = {}
        for r, (key, label, lo, hi) in enumerate((("work", "Work (minutes)", 1, 240), ("brk", "Break (minutes)", 1, 60), ("goal", "Sessions", 1, 20))):
            ttk.Label(grid, text=label).grid(row=r, column=0, sticky="w", pady=3)
            v = tk.StringVar(value=str(st[key])); self.st_vars[key] = v
            ttk.Spinbox(grid, from_=lo, to=hi, textvariable=v, width=6).grid(row=r, column=1, padx=10)
        self.st_status = ttk.Label(w, text="", font=("Consolas", 11)); self.st_status.pack(anchor="w", padx=12, pady=6)
        bar = ttk.Frame(w); bar.pack(padx=12, pady=(0, 10), fill="x")

        def vals():
            out = []
            for k, lo, hi in (("work", 1, 240), ("brk", 1, 60), ("goal", 1, 20)):
                try:
                    out.append(max(lo, min(hi, int(float(self.st_vars[k].get())))))
                except ValueError:
                    out.append(st[k])
            return out

        def start():
            wk, bk, gl = vals(); self.start_study(wk, bk, gl)

        def apply():
            wk, bk, gl = vals(); st.update(work=wk, brk=bk, goal=gl); self.save(); self.say("saved. new study lengths apply to the next rounds.", 4); self.refresh_study_win()
        ttk.Button(bar, text="Start", command=start).pack(side="left")
        ttk.Button(bar, text="Pause / Resume", command=lambda: self.pause_study()).pack(side="left", padx=4)
        ttk.Button(bar, text="Skip", command=self.skip_phase).pack(side="left")
        ttk.Button(bar, text="Stop", command=self.stop_study).pack(side="left", padx=4)
        ttk.Button(bar, text="Save lengths", command=apply).pack(side="right")
        self.refresh_study_win()

    def refresh_study_win(self):
        w = self.wins.get("study")
        try:
            if w is None or not w.winfo_exists():
                return
            self.st_status.config(text=self.study_status())
        except tk.TclError:
            pass

    # ----- windows: settings -----
    def open_settings(self):
        if self.reuse("settings"):
            return
        w = self.dialog("settings", "Charlie settings")
        c = self.cfg
        pad = dict(padx=12, pady=3)

        def check(key, label):
            v = tk.BooleanVar(value=c[key])
            ttk.Checkbutton(w, text=label, variable=v, command=lambda: (c.__setitem__(key, v.get()), self.save())).pack(anchor="w", **pad)
        check("follow", "Follow my cursor in normal apps")
        check("workQuiet", "Sit quietly in VS Code, Office and other work apps")
        check("fidgets", "Idle fidgets (sit, yawn, nap)")
        check("sound", "Sounds (bark, bell jingle, timer alarms)")
        check("bubbles", "Speech bubbles")
        check("dnd", "Do not disturb (no nudges)")
        r = ttk.Frame(w); r.pack(anchor="w", **pad)
        ttk.Label(r, text="Home corner").pack(side="left")
        hv = tk.StringVar(value=c["home"])
        for val in ("left", "right"):
            ttk.Radiobutton(r, text=val, variable=hv, value=val, command=lambda: (c.__setitem__("home", hv.get()), self.save(), self.cmd_home())).pack(side="left", padx=6)
        r = ttk.Frame(w); r.pack(anchor="w", **pad)
        ttk.Label(r, text="Vibe").pack(side="left")
        vv = tk.StringVar(value=c["vibe"])
        for val in ("chill", "funny", "unhinged"):
            ttk.Radiobutton(r, text=val, variable=vv, value=val, command=lambda: (c.__setitem__("vibe", vv.get()), self.save())).pack(side="left", padx=6)
        ttk.Separator(w).pack(fill="x", pady=6)
        head = ttk.Frame(w); head.pack(fill="x", **pad)
        ttk.Label(head, text="Nudges").pack(side="left")
        nvars = {}

        def all_nudges(on):
            for k, v in nvars.items():
                v.set(on); c["nudge"][k]["on"] = on
            self.save()
        ttk.Button(head, text="All off", width=7, command=lambda: all_nudges(False)).pack(side="right")
        ttk.Button(head, text="All on", width=7, command=lambda: all_nudges(True)).pack(side="right", padx=4)
        for t in ("water", "sleep", "break", "eyes", "food"):
            n = c["nudge"][t]
            row = ttk.Frame(w); row.pack(fill="x", **pad)
            ov = tk.BooleanVar(value=n["on"]); nvars[t] = ov
            ttk.Checkbutton(row, text=NUDGE_LABEL[t], variable=ov, width=10, command=lambda n=n, ov=ov: (n.__setitem__("on", ov.get()), self.save())).pack(side="left")
            if t == "sleep":
                ttk.Label(row, text="bedtime").pack(side="left")
                e = ttk.Entry(row, width=7); e.insert(0, n["at"]); e.pack(side="left", padx=4)

                def setat(_ev=None, n=n, e=e):
                    v = parse_clock(e.get().lower()) or n["at"]
                    n["at"] = v; e.delete(0, "end"); e.insert(0, v); self.nx_reset_sleep(); self.save()
                e.bind("<FocusOut>", setat); e.bind("<Return>", setat)
            else:
                ttk.Label(row, text="every").pack(side="left")
                e = ttk.Entry(row, width=5); e.insert(0, str(n["min"])); e.pack(side="left", padx=4)
                ttk.Label(row, text="min").pack(side="left")

                def setmin(_ev=None, n=n, e=e, t=t):
                    try:
                        n["min"] = max(1, min(720, int(float(e.get()))))
                    except ValueError:
                        pass
                    e.delete(0, "end"); e.insert(0, str(n["min"])); self.reset_nx(t); self.save()
                e.bind("<FocusOut>", setmin); e.bind("<Return>", setmin)
            ttk.Button(row, text="Test", width=5, command=lambda t=t: self.fire_nudge(t)).pack(side="right")
        ttk.Separator(w).pack(fill="x", pady=6)
        ttk.Label(w, text="My own lines (mixed in with Charlie's)").pack(anchor="w", **pad)
        row = ttk.Frame(w); row.pack(fill="x", **pad)
        tv = tk.StringVar(value="water")
        ttk.Combobox(row, textvariable=tv, values=list(NUDGE_LABEL), width=8, state="readonly").pack(side="left")
        le = ttk.Entry(row, width=30); le.pack(side="left", padx=6, fill="x", expand=True)
        lines_lb = tk.Listbox(w, height=4, activestyle="none", exportselection=False)

        def fill():
            lines_lb.delete(0, "end")
            for t in c["custom"]:
                for x in c["custom"][t]:
                    lines_lb.insert("end", f"{t}: {x}")

        def addline():
            t = le.get().strip()[:120]
            if t:
                c["custom"][tv.get()].append(t); self.save(); le.delete(0, "end"); fill()

        def delline():
            i = lines_lb.curselection()
            if not i:
                return
            flat = [(t, k) for t in c["custom"] for k in range(len(c["custom"][t]))]
            t, k = flat[i[0]]
            del c["custom"][t][k]; self.save(); fill()
        ttk.Button(row, text="Add", command=addline).pack(side="left")
        lines_lb.pack(fill="x", padx=12)
        ttk.Button(w, text="Delete selected line", command=delline).pack(anchor="e", padx=12, pady=3)
        fill()
        ttk.Separator(w).pack(fill="x", pady=6)
        sv = tk.BooleanVar(value=os.path.exists(STARTUP_VBS))
        ttk.Checkbutton(w, text="Start Charlie when Windows starts", variable=sv, command=lambda: self.set_autostart(sv.get())).pack(anchor="w", **pad)
        ttk.Button(w, text="Close", command=w.destroy).pack(pady=8)

    def set_autostart(self, on):
        try:
            if on:
                pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
                exe = pyw if os.path.exists(pyw) else sys.executable
                with open(STARTUP_VBS, "w", encoding="utf-8") as fh:
                    fh.write('CreateObject("WScript.Shell").Run """%s"" ""%s""", 0, False\n' % (exe, os.path.join(HERE, "charlie_desktop.py")))
                self.say("ok, i'll start with Windows", 3)
            elif os.path.exists(STARTUP_VBS):
                os.remove(STARTUP_VBS); self.say("ok, no more autostart", 3)
        except OSError as e:
            self.say("couldn't change autostart: " + str(e), 5)

    def quit(self):
        self.save()
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    def run(self):
        self.root.mainloop()


class _AgentUI:
    """Bridge used by the Claude worker thread. Everything touching Tk goes through the app's queue."""

    def __init__(self, app):
        self.app = app

    def status(self, text):
        self.app.uiq.put(("status", text))

    def confirm(self, cmd, reason):
        box = {"ev": threading.Event(), "ans": "no"}
        self.app.uiq.put(("confirm", cmd, reason, box))
        box["ev"].wait(600)
        return box["ans"]

    def charlie(self, cmd):
        box = {"ev": threading.Event(), "out": "Charlie did not respond."}
        self.app.uiq.put(("charlie", cmd, box))
        box["ev"].wait(15)
        return box["out"]


if __name__ == "__main__":
    Charlie().run()
