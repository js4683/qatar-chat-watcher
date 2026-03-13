#!/usr/bin/env python3
"""Retry Qatar live chat in the current Chrome tab until a real queue state appears."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime
from typing import Any, Dict, List


DEFAULT_URL = "https://www.qatarairways.com/en-us/help.html"
DEFAULT_BLOCKED_PHRASES = [
    "our live chat is currently experiencing a high volume of enquiries",
    "find contact number",
    "to connect with us, please give us a call",
]
DEFAULT_TIMER_HINTS = [
    "connecting you to an agent",
    "estimated wait time",
    "queue position",
    "you are in queue",
    "connecting you",
    "minutes",
    "seconds",
]


def run_osascript(script: str) -> str:
    completed = subprocess.run(
        ["/usr/bin/osascript", "-e", script],
        check=True,
        capture_output=True,
        text=True,
    )
    return completed.stdout.strip()


def apple_quote(value: str) -> str:
    return json.dumps(value)


def ensure_page(url: str) -> None:
    script = f"""
    tell application "Google Chrome"
        activate
        if (count of windows) = 0 then
            make new window
            set URL of active tab of front window to {apple_quote(url)}
        else
            set URL of active tab of front window to {apple_quote(url)}
        end if
    end tell
    """
    run_osascript(script)


def activate_chrome() -> None:
    script = """
    tell application "Google Chrome"
        activate
    end tell
    """
    run_osascript(script)


def get_chrome_window_bounds() -> Dict[str, int]:
    script = """
    tell application "Google Chrome"
        activate
        set winBounds to bounds of front window
    end tell
    return (item 1 of winBounds as string) & "," & (item 2 of winBounds as string) & "," & (item 3 of winBounds as string) & "," & (item 4 of winBounds as string)
    """
    raw = run_osascript(script)
    left, top, right, bottom = [int(part.strip()) for part in raw.split(",")]
    return {
        "left": left,
        "top": top,
        "right": right,
        "bottom": bottom,
        "width": right - left,
        "height": bottom - top,
    }


def click_screen_point(x: int, y: int) -> None:
    script = f"""
    do shell script "/usr/bin/swift -e " & quoted form of "
import CoreGraphics
let point = CGPoint(x: {x}, y: {y})
let move = CGEvent(mouseEventSource: nil, mouseType: .mouseMoved, mouseCursorPosition: point, mouseButton: .left)!
let down = CGEvent(mouseEventSource: nil, mouseType: .leftMouseDown, mouseCursorPosition: point, mouseButton: .left)!
let up = CGEvent(mouseEventSource: nil, mouseType: .leftMouseUp, mouseCursorPosition: point, mouseButton: .left)!
move.post(tap: .cghidEventTap)
down.post(tap: .cghidEventTap)
up.post(tap: .cghidEventTap)
"
    """
    run_osascript(script)


def click_chat_close_native() -> str:
    bounds = get_chrome_window_bounds()
    candidates = [
        (bounds["right"] - 40, bounds["top"] + 115),
        (bounds["right"] - 24, bounds["top"] + 115),
        (bounds["right"] - 56, bounds["top"] + 115),
        (bounds["right"] - 40, bounds["top"] + 145),
        (bounds["right"] - 32, bounds["top"] + 132),
        (bounds["right"] - 48, bounds["top"] + 132),
    ]
    last_error = ""
    for x, y in candidates:
        try:
            click_screen_point(x, y)
            return f"native point {x},{y}"
        except subprocess.CalledProcessError as exc:
            last_error = exc.stderr.strip() if exc.stderr else "native click failed"
    return last_error or "native click failed"


def send_escape_to_chrome() -> None:
    script = """
    tell application "Google Chrome" to activate
    tell application "System Events"
        key code 53
    end tell
    """
    run_osascript(script)


def refresh_page() -> None:
    script = """
    tell application "Google Chrome"
        tell active tab of front window to reload
    end tell
    """
    run_osascript(script)


def run_page_js(js_code: str) -> Dict[str, Any]:
    script = f"""
    tell application "Google Chrome"
        set rawResult to execute active tab of front window javascript {apple_quote(js_code)}
    end tell
    return rawResult
    """
    raw = run_osascript(script)
    return json.loads(raw) if raw else {}


def build_probe_js(blocked_phrases: List[str], timer_hints: List[str]) -> str:
    blocked_json = json.dumps([phrase.lower() for phrase in blocked_phrases])
    return f"""
;(function () {{
  function getDocuments() {{
    var docs = [document];
    var frames = document.getElementsByTagName("iframe");
    var i;
    for (i = 0; i < frames.length; i += 1) {{
      try {{
        if (frames[i].contentDocument) docs.push(frames[i].contentDocument);
      }} catch (e) {{
      }}
    }}
    return docs;
  }}

  function normalize(value) {{
    return (value || "").replace(/\\s+/g, " ").replace(/^\\s+|\\s+$/g, "");
  }}

  function lc(value) {{
    return normalize(value).toLowerCase();
  }}

  var blockedPhrases = {blocked_json};

  function isBlockedText(text) {{
    var value = lc(text);
    if (!value) return false;
    return value.indexOf("our live chat is currently experiencing a high volume of enquiries") !== -1 ||
      (value.indexOf("find contact number") !== -1 && value.indexOf("please give us a call") !== -1);
  }}

  function isVisible(node) {{
    var style;
    var rect;
    if (!node || !node.getBoundingClientRect) return false;
    style = window.getComputedStyle(node);
    rect = node.getBoundingClientRect();
    return style && style.display !== "none" && style.visibility !== "hidden" &&
      rect.width > 0 && rect.height > 0;
  }}

  function clickNode(node, label) {{
    if (!node || !isVisible(node)) return "";
    node.dispatchEvent(new MouseEvent("mouseover", {{ bubbles: true }}));
    node.dispatchEvent(new MouseEvent("mousedown", {{ bubbles: true }}));
    node.dispatchEvent(new MouseEvent("mouseup", {{ bubbles: true }}));
    node.click();
    return label || "";
  }}

  function clickByText(selectors, texts) {{
    var wanted = [];
    var docs = getDocuments();
    var i;
    var j;
    var k;
    for (i = 0; i < texts.length; i += 1) wanted.push(texts[i].toLowerCase());
    for (k = 0; k < docs.length; k += 1) {{
      var nodes = docs[k].querySelectorAll(selectors);
      for (i = 0; i < nodes.length; i += 1) {{
        var text = lc(nodes[i].innerText || nodes[i].textContent || nodes[i].getAttribute("aria-label"));
        if (!text) continue;
        for (j = 0; j < wanted.length; j += 1) {{
          if (text.indexOf(wanted[j]) !== -1) {{
            nodes[i].click();
            return text;
          }}
        }}
      }}
    }}
    return "";
  }}

  function findBlockedContainer() {{
    var docs = getDocuments();
    var i;
    for (i = 0; i < docs.length; i += 1) {{
      var unavailable = docs[i].getElementById("waitingpnlmain");
      if (unavailable && isVisible(unavailable) && isBlockedText(unavailable.innerText || unavailable.textContent || "")) {{
        return unavailable;
      }}
    }}
    return null;
  }}

  function getConversationRoot() {{
    var docs = getDocuments();
    var i;
    for (i = 0; i < docs.length; i += 1) {{
      var node = docs[i].getElementById("conversation");
      if (node) return node;
    }}
    return null;
  }}

  function getCloseButton() {{
    var docs = getDocuments();
    var i;
    for (i = 0; i < docs.length; i += 1) {{
      var node = docs[i].getElementById("btn-iframe-chat-close");
      if (node) return node;
    }}
    return null;
  }}

  function getMessagesContainer() {{
    var conversation = getConversationRoot();
    if (!conversation) return null;
    return conversation.querySelector(".messages-container");
  }}

  function isActuallyVisible(node) {{
    if (!node || !isVisible(node)) return false;
    return window.getComputedStyle(node).display !== "none";
  }}

  function forceHideConversation() {{
    var conversation = getConversationRoot();
    var messages = getMessagesContainer();
    var blockedContainer = findBlockedContainer();
    var targets = [];
    var i;
    if (blockedContainer) targets.push(blockedContainer);
    if (messages) targets.push(messages);
    if (conversation) {{
      targets.push(conversation);
      if (conversation.parentElement) targets.push(conversation.parentElement);
    }}
    for (i = 0; i < targets.length; i += 1) {{
      if (!targets[i] || !targets[i].style) continue;
      targets[i].style.display = "none";
      targets[i].style.visibility = "hidden";
      targets[i].style.pointerEvents = "none";
      targets[i].setAttribute("data-codex-hidden", "true");
    }}
    return targets.length ? "forced-hide conversation" : "";
  }}

  function clickClose() {{
    var blockedContainer = findBlockedContainer();
    var conversation = getConversationRoot();
    var closeButton = getCloseButton();
    var searchRoot = conversation || blockedContainer || document;
    var nodes = searchRoot.querySelectorAll('button, [role="button"], [aria-label], [title], [data-testid], span, div');
    var i;
    var closeNeedles = ["close", "dismiss", "minimize", "collapse", "chat-close"];

    if (closeButton && isVisible(closeButton)) {{
      return clickNode(closeButton, "btn-iframe-chat-close");
    }}

    for (i = 0; i < nodes.length; i += 1) {{
      var node = nodes[i];
      var className = "";
      var label = "";
      var j;
      if (!isVisible(node)) continue;
      if (typeof node.className === "string") className = node.className;
      label = lc(
        (node.innerText || "") + " " +
        (node.textContent || "") + " " +
        (node.getAttribute("aria-label") || "") + " " +
        (node.getAttribute("title") || "") + " " +
        (node.getAttribute("data-testid") || "") + " " +
        className
      );
      for (j = 0; j < closeNeedles.length; j += 1) {{
        if (label.indexOf(closeNeedles[j]) !== -1 || label === "x") {{
          return clickNode(node, label || "close control");
        }}
      }}
    }}

    if (blockedContainer && isVisible(blockedContainer)) {{
      var rect = blockedContainer.getBoundingClientRect();
      var allNodes = document.querySelectorAll('button, [role="button"], [aria-label], span, div');
      var bestNode = null;
      var bestScore = -999999;
      for (i = 0; i < allNodes.length; i += 1) {{
        var candidate = allNodes[i];
        var candidateRect;
        var score;
        if (!isVisible(candidate) || !candidate.getBoundingClientRect) continue;
        candidateRect = candidate.getBoundingClientRect();
        if (candidateRect.width > 80 || candidateRect.height > 80) continue;
        if (candidateRect.right < rect.right - 80 || candidateRect.right > rect.right + 20) continue;
        if (candidateRect.top < rect.top - 20 || candidateRect.top > rect.top + 80) continue;
        score = candidateRect.right - candidateRect.top;
        if (score > bestScore) {{
          bestScore = score;
          bestNode = candidate;
        }}
      }}
      if (bestNode) {{
        return clickNode(bestNode, "top-right control");
      }}
    }}

    if (blockedContainer && isVisible(blockedContainer) && document.elementFromPoint) {{
      var popupRect = (conversation && isVisible(conversation)) ? conversation.getBoundingClientRect() : blockedContainer.getBoundingClientRect();
      var offsets = [
        {{ x: popupRect.right - 12, y: popupRect.top + 12 }},
        {{ x: popupRect.right - 20, y: popupRect.top + 16 }},
        {{ x: popupRect.right - 28, y: popupRect.top + 20 }},
        {{ x: popupRect.right - 36, y: popupRect.top + 24 }}
      ];
      for (i = 0; i < offsets.length; i += 1) {{
        var point = offsets[i];
        var target = document.elementFromPoint(point.x, point.y);
        if (target) {{
          var clicked = clickNode(target, "top-right point");
          if (clicked) return clicked;
          if (target.parentElement) {{
            clicked = clickNode(target.parentElement, "top-right parent");
            if (clicked) return clicked;
          }}
        }}
      }}
    }}

    if (blockedContainer || conversation) {{
      var hidden = forceHideConversation();
      if (hidden) return hidden;
    }}

    document.dispatchEvent(new KeyboardEvent("keydown", {{ key: "Escape", bubbles: true }}));
    document.dispatchEvent(new KeyboardEvent("keyup", {{ key: "Escape", bubbles: true }}));
    return "escape";
  }}

  var clickedLabel = clickByText(
    'button, a, [role="button"], [aria-label], span',
    ["let's chat", "lets chat", "live help", "chat"]
  );
  var bodyText = lc(document.body ? document.body.innerText : "");
  var conversation = getConversationRoot();
  var closeButton = getCloseButton();
  var messages = getMessagesContainer();
  var blockedContainer = findBlockedContainer();
  var blockedText = lc(blockedContainer ? blockedContainer.innerText || blockedContainer.textContent || "" : "");
  var blockedMatches = [];
  var conversationText = lc(conversation ? conversation.innerText || conversation.textContent || "" : "");
  var closedLabel = "";
  var connectingState = false;
  var messagesVisible = isActuallyVisible(messages);
  var closeButtonVisible = isActuallyVisible(closeButton);
  var agentJoined = false;
  var i;

  for (i = 0; i < blockedPhrases.length; i += 1) {{
    if (blockedText.indexOf(blockedPhrases[i]) !== -1) blockedMatches.push(blockedPhrases[i]);
  }}

  agentJoined =
    conversationText.indexOf("has joined the chat") !== -1 ||
    conversationText.indexOf("welcome to qatar airways") !== -1 ||
    conversationText.indexOf("how can i help you") !== -1;

  connectingState =
    messagesVisible &&
    (
      conversationText.indexOf("connecting you to an agent") !== -1 ||
      conversationText.indexOf("connecting you") !== -1 ||
      conversationText.indexOf("our agents will be with you shortly") !== -1 ||
      conversationText.indexOf("hello human") !== -1 ||
      agentJoined
    );

  if (blockedMatches.length || (closeButtonVisible && !messagesVisible)) closedLabel = clickClose();

  return JSON.stringify({{
    clickedLabel: clickedLabel,
    closedLabel: closedLabel,
    blockedMatches: blockedMatches,
    connectingState: connectingState,
    timerHintsFound: [],
    timerMatches: [],
    timerContexts: [],
    messagesVisible: messagesVisible,
    closeButtonVisible: closeButtonVisible,
    agentJoined: agentJoined,
    inIframe: !!(conversation && conversation.ownerDocument && conversation.ownerDocument !== document),
    blockedText: normalize(blockedText).slice(0, 300),
    conversationText: normalize(conversationText).slice(0, 300),
    title: document.title || "",
    url: window.location.href,
    bodySnippet: normalize(bodyText).slice(0, 400)
  }});
}})();
    """


def notify(title: str, message: str) -> None:
    safe_title = apple_quote(title)
    safe_message = apple_quote(message)
    script = f"""
    display notification {safe_message} with title {safe_title}
    beep 3
    """
    run_osascript(script)


def log(message: str) -> None:
    stamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{stamp}] {message}", flush=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Retry the Qatar Airways live chat until it looks available."
    )
    parser.add_argument("--url", default=DEFAULT_URL, help="Support page to watch.")
    parser.add_argument(
        "--interval",
        type=int,
        default=10,
        help="Seconds between attempts. Default: 10",
    )
    parser.add_argument(
        "--refresh-every",
        type=int,
        default=0,
        help="Reload the page every N attempts. Default: 0 (disabled)",
    )
    parser.add_argument(
        "--blocked-text",
        action="append",
        default=[],
        help="Extra text that means chat is still unavailable. Can be passed multiple times.",
    )
    parser.add_argument(
        "--timer-text",
        action="append",
        default=[],
        help="Extra text near the queue timer. Can be passed multiple times.",
    )
    parser.add_argument(
        "--open-only",
        action="store_true",
        help="Open Chrome to the page and exit without watching.",
    )
    parser.add_argument(
        "--open-page",
        action="store_true",
        help="Navigate the current Chrome tab to --url before watching.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    blocked_phrases = DEFAULT_BLOCKED_PHRASES + args.blocked_text
    timer_hints = DEFAULT_TIMER_HINTS + args.timer_text

    activate_chrome()

    if args.open_page:
        log(f"Opening Google Chrome at {args.url}")
        ensure_page(args.url)
        time.sleep(8)
    else:
        log("Using the current Chrome tab. No navigation will be performed.")
        time.sleep(2)

    if args.open_only:
        if args.open_page:
            log("Page opened. Exiting because --open-only was set.")
        else:
            log("Chrome activated. Exiting because --open-only was set.")
        return 0

    probe_js = build_probe_js(blocked_phrases, timer_hints)
    log(
        "Watching for the live chat timer. "
        "Leave Chrome open on the Qatar page so the watcher can keep retrying."
    )

    attempt = 0
    while True:
        attempt += 1
        if args.refresh_every > 0 and attempt > 1 and (attempt - 1) % args.refresh_every == 0:
            log("Refreshing the page before the next retry.")
            refresh_page()
            time.sleep(6)

        try:
            result = run_page_js(probe_js)
        except subprocess.CalledProcessError as exc:
            stderr = exc.stderr.strip() if exc.stderr else "unknown AppleScript error"
            log(f"Chrome probe failed: {stderr}")
            time.sleep(args.interval)
            continue
        except json.JSONDecodeError:
            log("Chrome returned an unexpected response. Retrying.")
            time.sleep(args.interval)
            continue

        blocked = bool(result.get("blockedMatches"))
        timer_visible = bool(result.get("timerMatches")) and bool(result.get("timerHintsFound"))
        connecting_state = bool(result.get("connectingState"))
        clicked_label = result.get("clickedLabel") or "nothing clickable found"
        closed_label = result.get("closedLabel") or "nothing to close"
        iframe_note = (
            f" inIframe={result.get('inIframe')} "
            f"closeButtonVisible={result.get('closeButtonVisible')} "
            f"messagesVisible={result.get('messagesVisible')}"
        )
        proactive_close_note = ""

        if clicked_label != "nothing clickable found":
            time.sleep(2)
            try:
                proactive_result = click_chat_close_native()
                proactive_close_note = f" Proactive native close: {proactive_result}."
            except Exception as exc:
                proactive_close_note = f" Proactive native close failed: {exc}."

        if blocked:
            native_close_note = ""
            try:
                native_result = click_chat_close_native()
                native_close_note = f" Native close: {native_result}."
            except Exception as exc:
                native_close_note = f" Native close failed: {exc}."
            escape_note = ""
            try:
                send_escape_to_chrome()
                escape_note = " Sent Escape to Chrome."
            except subprocess.CalledProcessError as exc:
                stderr = exc.stderr.strip() if exc.stderr else "unknown AppleScript error"
                escape_note = f" Escape failed: {stderr}"
            log(
                f"Attempt {attempt}: chat failed after clicking '{clicked_label}'. "
                f"Closed with '{closed_label}'. Matched: {', '.join(result['blockedMatches'])}."
                f"{iframe_note}.{native_close_note}{escape_note}"
            )
        elif connecting_state or timer_visible:
            timer_value = ", ".join(result.get("timerMatches", []))
            state_label = (
                f"queue timer detected ({timer_value})"
                if timer_visible
                else "connecting screen detected"
            )
            log(
                f"Attempt {attempt}: {state_label} after clicking "
                f"'{clicked_label}'.{iframe_note} Contexts: {' | '.join(result.get('timerContexts', []))}. "
                "Sending notification."
            )
            notify(
                "Qatar chat connected",
                (
                    f"Queue timer detected ({timer_value}). Take over in Chrome now."
                    if timer_visible
                    else "The chat reached the 'connecting you to an agent' screen."
                ),
            )
            return 0
        elif result.get("timerHintsFound"):
            log(
                f"Attempt {attempt}: found timer-related text without a visible timer yet after "
                f"clicking '{clicked_label}'. Hints: {', '.join(result['timerHintsFound'])}. "
                f"{iframe_note} Contexts: {' | '.join(result.get('timerContexts', []))}.{proactive_close_note}"
            )
        else:
            log(
                f"Attempt {attempt}: still retrying after clicking '{clicked_label}'. "
                f"{iframe_note} Snippet: {result.get('bodySnippet', '')}.{proactive_close_note}"
            )

        time.sleep(args.interval)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nStopped watcher.", file=sys.stderr)
        raise SystemExit(130)
