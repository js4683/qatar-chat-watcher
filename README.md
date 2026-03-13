# Qatar Chat Watcher

Qatar Chat Watcher is a small macOS tool that keeps retrying the Qatar Airways live chat in Google Chrome until a real chat session opens, then alerts you with a notification and a beep.

This project is Qatar-specific on purpose. It is meant for the Qatar Airways help page and live chat widget.

## Who this is for

This README is written for someone with zero coding experience.

If you can:

- open Terminal
- copy and paste a command
- keep Google Chrome open

then you can use this tool.

## What this tool does

- Works with the Qatar Airways help page.
- Uses your current Google Chrome tab by default.
- Clicks the Qatar live chat entry point over and over.
- Detects common busy or unavailable chat states.
- Tries to close the failed chat popup and retry.
- Alerts you when the chat looks connected.

## What this tool does not do

- It does not bypass the queue.
- It does not hack the website.
- It does not use your private information.
- It does not need your Qatar booking details to run.

## Before you start

You need:

- a Mac
- Google Chrome
- Python 3

Python 3 is already installed on many Macs. If you are not sure, the steps below will tell you exactly what to do.

## Step-by-step setup

### 1. Download this project

If someone sent you this folder already, you can skip this step.

If you downloaded it from GitHub, place the folder somewhere easy to find, like your Desktop.

### 2. Open Terminal

To open Terminal:

1. Press `Command + Space`
2. Type `Terminal`
3. Press `Return`

### 3. Go into the project folder

If the folder is on your Desktop and named `qatar-chat-watcher`, run:

```bash
cd ~/Desktop/qatar-chat-watcher
```

If your folder has a different name or location, change the path to match.

### 4. Open the Qatar Airways help page in Chrome

Open Google Chrome and go to:

[Qatar Airways Help](https://www.qatarairways.com/en-us/help.html)

Stay on the page where the live chat button is shown.

### 5. Start the watcher

Run this command in Terminal:

```bash
python3 qatar_chat_watcher.py
```

The script will use your current Chrome tab and start retrying every 10 seconds by default.

## What you should expect

When it is running, Terminal will print status updates such as:

- it clicked the chat button
- it found the busy state
- it closed the widget and retried
- it detected that an agent or real chat session appeared

When a chat session appears, macOS will notify you and play a beep.

## First-run permission prompts

The first time you run the script, macOS may ask if Terminal is allowed to control Google Chrome.

If you see that prompt:

- click `OK` or `Allow`

Without that permission, the script cannot click the chat for you.

## If the script does not use your current tab

By default, it uses the current Chrome tab.

If you want the script to open the Qatar page itself, run:

```bash
python3 qatar_chat_watcher.py --open-page
```

## Useful commands

Run more often or less often:

```bash
python3 qatar_chat_watcher.py --interval 10
```

Open the Qatar page automatically first:

```bash
python3 qatar_chat_watcher.py --open-page --url "https://www.qatarairways.com/en-us/help.html"
```

If Qatar changes the busy message text in the future:

```bash
python3 qatar_chat_watcher.py \
  --blocked-text "agents are busy" \
  --timer-text "estimated wait time"
```

## Troubleshooting

### Nothing happens

Make sure:

- Google Chrome is open
- you are on the Qatar help page
- you allowed macOS automation permissions

### Terminal says `python3: command not found`

Install Python 3 first, then try again.

### The script keeps retrying

That usually means the live chat is still unavailable or the widget is still showing the failed state.

### You want to stop the script

Press `Control + C` in Terminal.

## Files in this project

- `qatar_chat_watcher.py`: the main script
- `README.md`: these instructions

## Privacy

This repository does not need your:

- name
- email
- phone number
- booking reference

Do not paste personal travel details into the code before uploading it to GitHub.

## License

Add a license before publishing if you want other people to reuse or modify it.
