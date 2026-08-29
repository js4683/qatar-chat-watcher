# Qatar Chat Watcher

Qatar Chat Watcher is a small tool that keeps retrying the Qatar Airways live chat until a real chat session opens, then alerts you with a beep.

This project is Qatar-specific on purpose. It is meant for the Qatar Airways help page and live chat widget.

## Who this is for

This README is written for someone with zero coding experience.

If you can:

- open Terminal, PowerShell, or Command Prompt
- copy and paste a command
- keep Google Chrome open

then you can use this tool.

## What this tool does

- Works with the Qatar Airways help page.
- Keeps clicking the Qatar live chat entry point.
- Detects common busy or unavailable chat states.
- Tries to close the failed chat popup and retry.
- Alerts you when the chat looks connected.

## What this tool does not do

- It does not bypass the queue.
- It does not hack the website.
- It does not use your private information.
- It does not need your Qatar booking details to run.

## Which script should I use?

- Mac: `qatar_chat_watcher.py`
- Windows: `qatar_chat_watcher_windows.py`

## Before you start

You need:

- a Mac or Windows computer
- Google Chrome
- Python 3

## Step-by-step setup

### 1. Download this project

If someone sent you this folder already, you can skip this step.

If you downloaded it from GitHub, place the folder somewhere easy to find, like your Desktop.

### 2. Open a command window

On Mac:

1. Press `Command + Space`
2. Type `Terminal`
3. Press `Return`

On Windows:

1. Press `Windows`
2. Type `PowerShell`
3. Press `Enter`

### 3. Go into the project folder

If the folder is on your Desktop and named `qatar-chat-watcher`, run:

On Mac:

```bash
cd ~/Desktop/qatar-chat-watcher
```

On Windows:

```powershell
cd "$HOME\Desktop\qatar-chat-watcher"
```

If your folder has a different name or location, change the path to match.

### 4. Open the Qatar Airways help page in Chrome

Open Google Chrome and go to:

[Qatar Airways Help](https://www.qatarairways.com/en-us/help.html)

Stay on the page where the live chat button is shown.

## Mac instructions

Run:

```bash
python3 qatar_chat_watcher.py
```

The Mac script uses your current Chrome tab.

If you want the script to open the Qatar page itself:

```bash
python3 qatar_chat_watcher.py --open-page
```

The first time you run the Mac script, macOS may ask if Terminal is allowed to control Google Chrome. If you see that prompt, click `OK` or `Allow`.

## Windows instructions

The Windows script needs one extra setup step.

### 1. Install the Windows dependency

Run:

```powershell
python -m pip install -r requirements-windows.txt
python -m playwright install chrome
```

### 2. Start the Windows watcher

Run:

```powershell
python qatar_chat_watcher_windows.py
```

The Windows script opens its own Chrome window with a local browser profile stored in this project folder.

## What you should expect

When it is running, the script will print updates such as:

- it clicked the chat button
- it found the busy state
- it closed the widget and retried
- it detected that an agent or real chat session appeared

When a chat session appears, the script will alert you with a beep.

## Useful commands

Run more often or less often:

Mac:

```bash
python3 qatar_chat_watcher.py --interval 10
```

Windows:

```powershell
python qatar_chat_watcher_windows.py --interval 10
```

Open the Qatar page automatically first on Mac:

```bash
python3 qatar_chat_watcher.py --open-page --url "https://www.qatarairways.com/en-us/help.html"
```

Use Microsoft Edge instead of Chrome on Windows:

```powershell
python qatar_chat_watcher_windows.py --browser msedge
```

## Troubleshooting

### Nothing happens

Make sure:

- Google Chrome is open
- you are on the Qatar help page
- you allowed automation permissions on Mac

### The script keeps retrying

That usually means the live chat is still unavailable or the widget is still showing the failed state.

### You want to stop the script

Press `Control + C`.

## Files in this project

- `qatar_chat_watcher.py`: the macOS script
- `qatar_chat_watcher_windows.py`: the Windows script
- `requirements-windows.txt`: the Windows dependency list
- `manual_test_fixture.html`: a local test page for manual checks
- `README.md`: these instructions

## Privacy

This repository does not need your:

- name
- email
- phone number
- booking reference

Do not paste personal travel details into the code before uploading it anywhere.
