# Charlie 🐾

Charlie is a pixel-art Rottweiler-Husky mix puppy who lives on your desktop. He helps you stay healthy, focused and productive, and with AI turned on he can chat with you and do tasks on your PC.

Charlie sits above your windows in a corner of the screen, follows your cursor, plays fetch and naps when you're idle. Behind the cute look is a practical assistant: he reminds you to drink water and rest your eyes, runs timers and study sessions, and with an AI model connected he can answer questions, open apps, search the web and run tasks on your computer. Each PC command needs your approval before it runs.

He's written in pure Python using only the standard library, so there are no third-party packages to install.

---

## Key features

### 🐕 A living desktop pet

- Hand-built pixel art drawn in real time, with walking, running, sitting and sleeping animations
- Expressions: blinking, happy eyes, tongue out, and study glasses during focus sessions
- Interactive tricks: fetch (throw a ball and he brings it back), sit, spin, jump, roll and zoomies
- Follows your cursor, returns to his corner and falls asleep when you're idle
- Scales to your display's DPI, so he stays sharp on high-resolution screens

### 💧 Health reminders

- Reminders for water, breaks, eye rest (20-20-20 rule), meals and bedtime, each with its own interval
- Three moods for the messages, Chill, Funny and Unhinged, plus your own lines
- Quiet while you work: he speaks less when you're in VS Code, Office, Teams, Zoom, Notion and similar apps
- Do not disturb and Focus mode silence him completely

### ⏱️ Timers and study sessions

- Commands in plain English: "set timer 10 tea", "remind me every 30 min to drink water"
- Pause, resume, extend, list or cancel any timer, and timers carry over when Charlie restarts
- A built-in Pomodoro-style study mode (e.g. "study 25/5/4") with break handling and a count of completed sessions

### 🧠 AI assistant that can act on your PC

- Works with Claude (Anthropic), with Google Gemini's free models as a backup
- A full chat assistant for any topic, which can also act on your computer:
  - Open apps and websites, and search the web
  - Read web pages to answer your questions
  - Check system information (battery, disk, Wi-Fi) and manage files and settings with PowerShell
  - Control Charlie himself ("play fetch", "start a study session")
- Safety first: you approve every PowerShell command before it runs, and he warns you before anything that deletes or changes things

### 💬 Understands plain English

- Chain commands: "sit and then sleep", "set timer 10 tea and turn off water reminders"
- Friendly built-in replies, including support when you say you're stressed or tired

---

## Tech stack

| Area | Technology |
|---|---|
| Language | Python 3 (standard library only) |
| Interface | Tkinter: a borderless, transparent window that stays on top |
| Windows integration | ctypes (Win32 API), winsound, winreg |
| AI | Anthropic Messages API (tool use), with Google Gemini as a backup |
| Networking | urllib (no external dependencies) |
| Settings | JSON, saved in `%APPDATA%\Charlie` |

## Getting started

1. Install Python 3 on Windows 10 or 11.
2. Download or clone this repository.
3. Double-click `run_charlie.bat` (or run `pythonw charlie_desktop.py`).
4. Right-click Charlie to open the menu.
5. (Optional) To turn on AI, open **Chat with Charlie**, then **API key**.

## Usage

- Left-click to pet Charlie
- Right-click for the menu: Chat, Timers, Study, Play, Settings, Help
- Type `help` in the chat to see every command

---

Charlie: part pet, part productivity coach, part AI assistant, all good boy. 🐾
