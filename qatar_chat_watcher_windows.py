#!/usr/bin/env python3
"""Windows-compatible Qatar Airways chat watcher using Playwright."""

from __future__ import annotations

import argparse
import ctypes
import sys
import time
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright


DEFAULT_URL = "https://www.qatarairways.com/en-us/help.html"
DEFAULT_PROFILE_DIR = Path(__file__).with_name(".playwright-profile")


def log(message: str) -> None:
    stamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{stamp}] {message}", flush=True)


def notify_connected() -> None:
    for _ in range(3):
        ctypes.windll.user32.MessageBeep(0x00000040)
        time.sleep(0.4)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Retry the Qatar Airways live chat on Windows until a real chat session opens."
    )
    parser.add_argument("--url", default=DEFAULT_URL, help="Qatar help page URL.")
    parser.add_argument(
        "--interval",
        type=int,
        default=10,
        help="Seconds between attempts. Default: 10",
    )
    parser.add_argument(
        "--browser",
        choices=["chrome", "msedge"],
        default="chrome",
        help="Browser channel to use. Default: chrome",
    )
    return parser.parse_args()


def visible(locator) -> bool:
    try:
        return locator.count() > 0 and locator.first.is_visible()
    except Exception:
        return False


def try_click_chat_entry(frame) -> str:
    selectors = [
        "button:has-text(\"Let's chat\")",
        "button:has-text(\"Let’s chat\")",
        "text=Let's chat",
        "text=Let’s chat",
        "text=Live help",
    ]
    for selector in selectors:
        try:
            locator = frame.locator(selector)
            if visible(locator):
                locator.first.click(timeout=1500)
                return selector
        except Exception:
            continue
    return ""


def frame_state(frame) -> dict[str, bool | str]:
    try:
        blocked = visible(frame.locator("#waitingpnlmain"))
        close_button = visible(frame.locator("#btn-iframe-chat-close"))
        conversation = visible(frame.locator("#conversation"))
        messages = visible(frame.locator("#conversation .messages-container"))
        text = ""
        if conversation:
            try:
                text = (frame.locator("#conversation").inner_text(timeout=1000) or "").lower()
            except Exception:
                text = ""
        connected = messages and (
            "has joined the chat" in text
            or "welcome to qatar airways" in text
            or "how can i help you" in text
            or "connecting you to an agent" in text
            or "our agents will be with you shortly" in text
            or "hello human" in text
        )
        return {
            "blocked": blocked,
            "close_button": close_button,
            "conversation": conversation,
            "messages": messages,
            "connected": connected,
            "text": text[:300],
        }
    except Exception:
        return {
            "blocked": False,
            "close_button": False,
            "conversation": False,
            "messages": False,
            "connected": False,
            "text": "",
        }


def try_close_failed_widget(frame) -> str:
    try:
        close_button = frame.locator("#btn-iframe-chat-close")
        if visible(close_button):
            close_button.first.click(timeout=1500)
            return "btn-iframe-chat-close"
    except Exception:
        pass

    try:
        conversation = frame.locator("#conversation")
        if visible(conversation):
            frame.evaluate(
                """
                () => {
                  const conversation = document.getElementById('conversation');
                  const waiting = document.getElementById('waitingpnlmain');
                  const targets = [conversation, waiting, conversation?.parentElement].filter(Boolean);
                  for (const node of targets) {
                    node.style.display = 'none';
                    node.style.visibility = 'hidden';
                    node.style.pointerEvents = 'none';
                  }
                }
                """
            )
            return "forced-hide conversation"
    except Exception:
        pass

    return ""


def all_frames(page):
    return [page] + list(page.frames)


def main() -> int:
    args = parse_args()
    DEFAULT_PROFILE_DIR.mkdir(exist_ok=True)

    with sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(DEFAULT_PROFILE_DIR),
            channel=args.browser,
            headless=False,
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(args.url, wait_until="domcontentloaded")
        page.bring_to_front()

        log(f"Watching Qatar chat in {args.browser}.")
        log("Leave the browser window open on the Qatar help page.")

        attempt = 0
        while True:
            attempt += 1
            clicked = ""

            for frame in all_frames(page):
                clicked = try_click_chat_entry(frame) or clicked

            time.sleep(2)

            connected = False
            blocked = False
            close_result = ""
            conversation_text = ""

            for frame in all_frames(page):
                state = frame_state(frame)
                connected = connected or bool(state["connected"])
                blocked = blocked or bool(state["blocked"])
                if state["text"] and not conversation_text:
                    conversation_text = str(state["text"])
                if state["blocked"]:
                    close_result = try_close_failed_widget(frame) or close_result

            if connected:
                log(f"Attempt {attempt}: chat connected after clicking '{clicked or 'nothing'}'.")
                notify_connected()
                return 0

            if blocked:
                log(
                    f"Attempt {attempt}: busy popup seen after clicking "
                    f"'{clicked or 'nothing'}'. Closed with '{close_result or 'nothing'}'."
                )
            else:
                log(
                    f"Attempt {attempt}: still retrying after clicking "
                    f"'{clicked or 'nothing'}'. Conversation snippet: {conversation_text}"
                )

            time.sleep(args.interval)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nStopped watcher.", file=sys.stderr)
        raise SystemExit(130)
