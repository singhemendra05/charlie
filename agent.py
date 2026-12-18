"""Claude brain for Charlie: chat like Claude and control this Windows PC through tools.

Pure standard library (urllib). No pip installs needed.
The key comes from the ANTHROPIC_API_KEY environment variable or Charlie's settings (apiKey).
"""
import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

try:
    import winreg
except ImportError:  # not on Windows
    winreg = None

API_URL = "https://api.anthropic.com/v1/messages"
MODEL = "claude-sonnet-5-5"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{}:generateContent"
GEMINI_MODELS = ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.8-flash"]  # free-tier models; Google retires/overloads them often, so we fall back in order
MAX_STEPS = 12          # tool-call rounds per message
MAX_HISTORY = 40        # messages kept between turns
NO_WINDOW = 0x08000000  # CREATE_NO_WINDOW

BROWSERS = {  # name -> (exe in App Paths, friendly name)
    "edge": ("msedge.exe", "Microsoft Edge"),
    "chrome": ("chrome.exe", "Google Chrome"),
    "firefox": ("firefox.exe", "Mozilla Firefox"),
    "brave": ("brave.exe", "Brave"),
    "opera": ("opera.exe", "Opera"),
}

TOOLS = [
    {"name": "run_powershell",
     "description": "Run a PowerShell command on the user's Windows laptop and return its output. Use this for anything on the PC: "
                    "files and folders, processes, system info (battery, disk, wifi, time), volume, settings, installing/uninstalling, etc. "
                    "The user is asked to approve each command, so say briefly why in 'reason'. Prefer one command that does the whole job.",
     "input_schema": {"type": "object", "properties": {
         "command": {"type": "string", "description": "PowerShell command(s) to run"},
         "reason": {"type": "string", "description": "One short sentence for the user: what this does"}},
         "required": ["command", "reason"]}},
    {"name": "find_app",
     "description": "Check whether an app is installed (Start menu apps, App Paths). Returns the matches, or says none were found.",
     "input_schema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}},
    {"name": "open_app",
     "description": "Launch an installed app by name (e.g. 'notepad', 'spotify', 'microsoft edge'). Reports 'not installed' if it is missing.",
     "input_schema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}},
    {"name": "list_browsers",
     "description": "List which web browsers (Edge, Chrome, Firefox, Brave, Opera) are installed. Use this when the user says 'open browser' without naming one.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "open_url",
     "description": "Open a web page, or a web search, in a browser. To search, pass https://www.bing.com/search?q=<url-encoded query> "
                    "(or google.com/search?q=). 'browser' is edge, chrome, firefox, brave or opera; leave empty for the Windows default browser.",
     "input_schema": {"type": "object", "properties": {
         "url": {"type": "string"}, "browser": {"type": "string"}}, "required": ["url"]}},
    {"name": "fetch_url",
     "description": "Download a web page and return its readable text (first ~6000 characters). Use it to look things up yourself when the user wants an answer, not a tab.",
     "input_schema": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]}},
    {"name": "charlie",
     "description": "Make Charlie, the pixel Rottweiler-Husky mix desktop pet, do something. Pass a plain command such as 'fetch', 'sit', 'zoomies', "
                    "'spin', 'sleep', 'go home', 'follow me', 'timer 10 tea', 'study 25/5/4', 'focus mode', 'do not disturb on', 'status'.",
     "input_schema": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}},
]


def system_prompt(who="Claude"):
    return (
        f"You are {who}, chatting with the user inside Charlie, a small desktop app on their Windows 11 laptop. "
        "Chat the way a great AI assistant does: warm, direct, helpful, any topic. You are not limited to PC tasks. "
        "You can also act on the laptop with your tools, so when the user asks for something to be done (open something, "
        "find a file, change a setting, check the battery), do it with the tools instead of explaining how.\n"
        "Rules for acting:\n"
        "- If a request is ambiguous, ask a short question first. Example: 'open browser' -> call list_browsers, then ask which of the installed ones.\n"
        "- If the user names an app or browser that is not installed, say plainly that it is not installed. Never pretend.\n"
        "- Prefer open_app / open_url for launching things; use run_powershell for everything else. The user approves each PowerShell command.\n"
        "- Be careful with anything destructive (deleting, formatting, registry, killing processes): say what will happen, and keep the scope narrow.\n"
        "- After acting, report the result in one or two plain sentences. Do not paste long raw output.\n"
        "- You are on Windows only. Use PowerShell syntax, not bash.\n"
        "- Charlie the dog is part of the app; use the 'charlie' tool for requests like 'play fetch', 'throw the ball', 'sit', or timers.\n"
        f"Today is {time.strftime('%A, %d %B %Y')} and the local time is {time.strftime('%H:%M')}. "
        f"User profile folder: {os.environ.get('USERPROFILE', '')}. Reply in plain text (no markdown tables); keep replies short."
    )


# ---------- tool implementations ----------
def _ps(script, env=None, timeout=60):
    e = dict(os.environ)
    e.update(env or {})
    full = "[Console]::OutputEncoding=[Text.Encoding]::UTF8;$ProgressPreference='SilentlyContinue';" + script
    try:
        p = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", full],
                           capture_output=True, timeout=timeout, env=e, creationflags=NO_WINDOW)
    except subprocess.TimeoutExpired:
        return 1, f"(timed out after {timeout}s)"
    except OSError as ex:
        return 1, f"(could not start PowerShell: {ex})"
    out = p.stdout.decode("utf-8", "replace").strip()
    err = p.stderr.decode("utf-8", "replace").strip()
    return p.returncode, (out + ("\n" + err if err else "")).strip()


def _clip(s, n=8000):
    return s if len(s) <= n else s[:n] + f"\n...(cut, {len(s) - n} more characters)"


def app_path(exe):
    """Full path of an exe registered under App Paths, or None."""
    if winreg is None:
        return None
    sub = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\\" + exe
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            try:
                with winreg.OpenKey(hive, sub, 0, winreg.KEY_READ | view) as k:
                    p = winreg.QueryValueEx(k, "")[0]
                    if p and os.path.exists(p.strip('"')):
                        return p.strip('"')
            except OSError:
                continue
    return None


def installed_browsers():
    return {key: (name, path) for key, (exe, name) in BROWSERS.items() for path in [app_path(exe)] if path}


def find_apps(name):
    """Start-menu apps whose name contains `name` -> list of (Name, AppID)."""
    _, out = _ps("Get-StartApps | Where-Object { $_.Name -like ('*' + $env:APPQ + '*') } | Select-Object -First 8 | "
                 "ForEach-Object { $_.Name + '|' + $_.AppID }", {"APPQ": name})
    res = []
    for line in out.splitlines():
        if "|" in line:
            n, a = line.split("|", 1)
            res.append((n.strip(), a.strip()))
    return res


def t_find_app(a):
    name = (a.get("name") or "").strip()
    if not name:
        return "No app name given."
    hits = find_apps(name)
    if hits:
        return "Installed: " + "; ".join(n for n, _ in hits)
    key = name.lower().replace("microsoft ", "").replace("google ", "").strip()
    if key in BROWSERS:
        p = app_path(BROWSERS[key][0])
        return f"Installed: {BROWSERS[key][1]}" if p else f"{BROWSERS[key][1]} is NOT installed on this PC."
    return f"'{name}' is NOT installed (nothing in the Start menu matches)."


def t_open_app(a):
    name = (a.get("name") or "").strip()
    if not name:
        return "No app name given."
    key = name.lower().replace("microsoft ", "").replace("google ", "").replace("mozilla ", "").strip()
    if key in BROWSERS:
        p = app_path(BROWSERS[key][0])
        if not p:
            return f"{BROWSERS[key][1]} is NOT installed on this PC."
        subprocess.Popen([p], creationflags=NO_WINDOW)
        return f"Opened {BROWSERS[key][1]}."
    hits = find_apps(name)
    if not hits:
        return f"'{name}' is NOT installed (nothing in the Start menu matches)."
    exact = [h for h in hits if h[0].lower() == name.lower()]
    distinct = {n.lower() for n, _ in hits}
    if not exact and len(distinct) > 1:
        return f"Several apps match '{name}': {', '.join(n for n, _ in hits)}. Ask the user which one."
    pick = exact[0] if exact else hits[0]
    subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + pick[1]], creationflags=NO_WINDOW)
    return f"Opened {pick[0]}."


def t_list_browsers(_a):
    b = installed_browsers()
    if not b:
        return "No known browsers (Edge, Chrome, Firefox, Brave, Opera) were found."
    missing = [BROWSERS[k][1] for k in BROWSERS if k not in b]
    return "Installed browsers: " + ", ".join(v[0] for v in b.values()) + ("." if not missing else f". Not installed: {', '.join(missing)}.")


def t_open_url(a):
    url = (a.get("url") or "").strip()
    if not re.match(r"^https?://", url, re.I):
        if re.match(r"^[\w.-]+\.[a-z]{2,}(/|$)", url, re.I):
            url = "https://" + url
        else:
            return "Only http(s) addresses can be opened."
    br = (a.get("browser") or "").strip().lower().replace("microsoft ", "").replace("google ", "").replace("mozilla ", "")
    if br:
        if br not in BROWSERS:
            return f"I don't know a browser called '{br}'. Known: {', '.join(BROWSERS)}."
        p = app_path(BROWSERS[br][0])
        if not p:
            return f"{BROWSERS[br][1]} is NOT installed on this PC. Nothing was opened."
        subprocess.Popen([p, url], creationflags=NO_WINDOW)
        return f"Opened {url} in {BROWSERS[br][1]}."
    os.startfile(url)
    return f"Opened {url} in the default browser."


class _Text(__import__("html.parser", fromlist=["HTMLParser"]).HTMLParser):
    def __init__(self):
        super().__init__(); self.out = []; self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg") and self.skip:
            self.skip -= 1

    def handle_data(self, d):
        if not self.skip and d.strip():
            self.out.append(d.strip())


def t_fetch_url(a):
    url = (a.get("url") or "").strip()
    if not re.match(r"^https?://", url, re.I):
        return "Only http(s) addresses can be fetched."
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) CharlieDesktop/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read(1_500_000)
            ctype = r.headers.get("Content-Type", "")
    except Exception as ex:
        return f"Could not fetch: {ex}"
    txt = raw.decode("utf-8", "replace")
    if "html" in ctype.lower() or txt.lstrip().startswith("<"):
        p = _Text(); p.feed(txt); txt = " ".join(p.out)
    return _clip(re.sub(r"\s+", " ", txt), 6000)


# ---------- the agent ----------
class Agent:
    """Runs on a worker thread. `ui` supplies: confirm(command, reason)->bool, charlie(cmd)->str, status(text)."""

    def __init__(self, get_key, ui):
        self.get_key, self.ui = get_key, ui
        self.msgs = []
        self.gmsgs = []
        self.gmodel = 0
        self.always_allow = False

    def reset(self):
        self.msgs = []
        self.gmsgs = []

    def _call(self, key):
        body = json.dumps({"model": MODEL, "max_tokens": 2048, "system": system_prompt(), "tools": TOOLS, "messages": self.msgs}).encode()
        req = urllib.request.Request(API_URL, data=body, method="POST", headers={
            "content-type": "application/json", "x-api-key": key, "anthropic-version": "2023-06-01"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = json.loads(e.read().decode("utf-8")).get("error", {}).get("message", "")
            except Exception:
                pass
            if e.code == 401:
                raise RuntimeError("The API key was rejected (401). Use the 'API key' button in chat to set a valid one.")
            if e.code == 429:
                raise RuntimeError("Rate limited (429). Try again in a moment.")
            raise RuntimeError(f"API error {e.code}: {detail or e.reason}")
        except urllib.error.URLError as e:
            raise RuntimeError(f"Can't reach the Claude API (check your internet): {e.reason}")

    def run_tool(self, name, a):
        try:
            if name == "run_powershell":
                cmd = (a.get("command") or "").strip()
                if not cmd:
                    return "Empty command."
                if not self.always_allow:
                    ans = self.ui.confirm(cmd, a.get("reason", ""))
                    if ans == "always":
                        self.always_allow = True
                    elif ans != "yes":
                        return "The user declined to run this command. Do not retry it; ask what they would like instead."
                self.ui.status("running a command...")
                code, out = _ps(cmd)
                return _clip(f"(exit code {code})\n{out}" if out else f"(exit code {code}, no output)")
            if name == "find_app":
                return t_find_app(a)
            if name == "open_app":
                return t_open_app(a)
            if name == "list_browsers":
                return t_list_browsers(a)
            if name == "open_url":
                return t_open_url(a)
            if name == "fetch_url":
                return t_fetch_url(a)
            if name == "charlie":
                return self.ui.charlie(a.get("command", ""))
            return f"Unknown tool {name}"
        except Exception as ex:
            return f"Tool error: {ex}"

    def ask(self, text):
        """Send one user message; returns Claude's final reply text. Raises RuntimeError on API problems."""
        key = self.get_key()
        if not key:
            raise RuntimeError("no key")
        key = key.strip().strip("\"'")
        if not key.startswith("sk-ant"):  # Google keys come as AIza... or the newer AQ.... format
            return self.ask_gemini(text, key)
        n0 = len(self.msgs)
        self.msgs.append({"role": "user", "content": text})
        try:
            for _ in range(MAX_STEPS):
                self.ui.status("thinking...")
                resp = self._call(key)
                content = resp.get("content", [])
                self.msgs.append({"role": "assistant", "content": content})
                uses = [b for b in content if b.get("type") == "tool_use"]
                if resp.get("stop_reason") != "tool_use" or not uses:
                    return "\n".join(b.get("text", "") for b in content if b.get("type") == "text").strip() or "(no reply)"
                results = []
                for b in uses:
                    self.ui.status(f"using {b['name']}...")
                    results.append({"type": "tool_result", "tool_use_id": b["id"], "content": self.run_tool(b["name"], b.get("input") or {})})
                self.msgs.append({"role": "user", "content": results})
            return "I stopped after too many steps. Tell me how you'd like to continue."
        except BaseException:
            del self.msgs[n0:]  # an interrupted turn must not leave a dangling tool_use behind
            raise
        finally:
            # keep history bounded, and never start with an orphaned tool_result
            if len(self.msgs) > MAX_HISTORY:
                self.msgs = self.msgs[-MAX_HISTORY:]
                while self.msgs and not (self.msgs[0]["role"] == "user" and isinstance(self.msgs[0]["content"], str)):
                    self.msgs.pop(0)

    # ----- Google Gemini (free key from aistudio.google.com) -----
    def _gemini_tools(self):
        decls = []
        for t in TOOLS:
            d = {"name": t["name"], "description": t["description"]}
            if t["input_schema"].get("properties"):
                d["parameters"] = t["input_schema"]
            decls.append(d)
        return [{"functionDeclarations": decls}]

    def _gcall(self, key):
        body = json.dumps({"systemInstruction": {"parts": [{"text": system_prompt("Charlie's AI assistant")}]},
                           "contents": self.gmsgs, "tools": self._gemini_tools()}).encode()
        tried = 0
        while True:
            url = GEMINI_URL.format(GEMINI_MODELS[self.gmodel])
            req = urllib.request.Request(url, data=body, method="POST",
                                         headers={"content-type": "application/json", "x-goog-api-key": key})

            def next_model():
                nonlocal tried
                tried += 1
                if tried >= len(GEMINI_MODELS):
                    return False
                self.gmodel = (self.gmodel + 1) % len(GEMINI_MODELS)
                return True
            try:
                with urllib.request.urlopen(req, timeout=40) as r:
                    return json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                detail = ""
                try:
                    detail = json.loads(e.read().decode("utf-8")).get("error", {}).get("message", "")
                except Exception:
                    pass
                if e.code in (404, 500, 502, 503, 504) and next_model():
                    continue
                if e.code in (400, 403) and ("API key" in detail or "API_KEY" in detail or e.code == 403):
                    raise RuntimeError("Google rejected the API key. Click 'API key' in chat and paste a valid one from aistudio.google.com.")
                if e.code == 429:
                    raise RuntimeError("Free-tier limit reached (429). Wait a minute and try again.")
                raise RuntimeError(f"Gemini error {e.code}: {detail or e.reason}")
            except urllib.error.URLError as e:
                raise RuntimeError(f"Can't reach Google (check your internet): {e.reason}")
            except OSError:  # read timeout: that model is stuck, try the next one
                if next_model():
                    continue
                raise RuntimeError("Google's free models are not answering right now. Try again in a minute.")

    def ask_gemini(self, text, key):
        n0 = len(self.gmsgs)
        self.gmsgs.append({"role": "user", "parts": [{"text": text}]})
        try:
            for _ in range(MAX_STEPS):
                self.ui.status("thinking...")
                resp = self._gcall(key)
                cands = resp.get("candidates") or []
                if not cands:
                    raise RuntimeError("Gemini gave no answer (it may have been blocked). Try rephrasing.")
                content = cands[0].get("content") or {"role": "model", "parts": []}
                content["role"] = "model"
                parts = content.get("parts", [])
                self.gmsgs.append(content)
                calls = [p["functionCall"] for p in parts if "functionCall" in p]
                if not calls:
                    return "\n".join(p.get("text", "") for p in parts if "text" in p and not p.get("thought")).strip() or "(no reply)"
                out = []
                for c in calls:
                    self.ui.status(f"using {c['name']}...")
                    out.append({"functionResponse": {"name": c["name"], "response": {"result": self.run_tool(c["name"], c.get("args") or {})}}})
                self.gmsgs.append({"role": "user", "parts": out})
            return "I stopped after too many steps. Tell me how you'd like to continue."
        except BaseException:
            del self.gmsgs[n0:]
            raise
        finally:
            if len(self.gmsgs) > MAX_HISTORY:
                self.gmsgs = self.gmsgs[-MAX_HISTORY:]
                while self.gmsgs and not (self.gmsgs[0]["role"] == "user" and "text" in self.gmsgs[0]["parts"][0]):
                    self.gmsgs.pop(0)
