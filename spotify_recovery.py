import json
import os
import subprocess
import time
import urllib.request
import websocket
from datetime import datetime

DEBUG_URL = "http://127.0.0.1:9222/json/list"
SPOTIFY_URL = "https://open.spotify.com"
MAC = "41:42:8A:36:70:4F"
LOG = "/home/shehan/logs/spotify-recovery.log"

CHECK_INTERVAL = 30
FAIL_LIMIT = 3
REPAIR_COOLDOWN = 180

failures = {}
last_repair = {}
was_offline = False
last_progress = None
stalled_count = 0


def log(message):
    line = f"[{datetime.now().astimezone().isoformat(timespec='seconds')}] {message}"
    print(line, flush=True)


def command(args, timeout=10):
    try:
        return subprocess.run(
            args, capture_output=True, text=True,
            timeout=timeout
        )
    except Exception as error:
        log(f"Command failed {args[0]}: {error}")
        return None


def internet_available():
    try:
        urllib.request.urlopen(SPOTIFY_URL, timeout=8).close()
        return True
    except Exception:
        return False


def chromium_running():
    result = command(["pgrep", "-f", "chromium"])
    return result is not None and result.returncode == 0


def get_tab():
    try:
        with urllib.request.urlopen(DEBUG_URL, timeout=5) as response:
            tabs = json.load(response)

        for tab in tabs:
            if (tab.get("type") == "page" and
                    "open.spotify.com" in tab.get("url", "")):
                return tab

        return None
    except Exception:
        return None


def evaluate(tab, expression):
    ws = None
    try:
        ws = websocket.create_connection(
            tab["webSocketDebuggerUrl"],
            timeout=8,
            suppress_origin=True
        )
        ws.send(json.dumps({
            "id": 1,
            "method": "Runtime.evaluate",
            "params": {
                "expression": expression,
                "returnByValue": True,
                "awaitPromise": True
            }
        }))

        while True:
            response = json.loads(ws.recv())
            if response.get("id") == 1:
                result = response.get("result", {}).get("result", {})
                return result.get("value")
    except Exception as error:
        log(f"Spotify page inspection failed: {error}")
        return None
    finally:
        if ws:
            ws.close()


def navigate_or_refresh(tab=None):
    if tab is None:
        tab = get_tab()

    if tab is None:
        log("Spotify tab unavailable; cannot refresh it.")
        return False

    ws = None
    try:
        ws = websocket.create_connection(
            tab["webSocketDebuggerUrl"],
            timeout=8,
            suppress_origin=True
        )

        if "open.spotify.com" in tab.get("url", ""):
            method = "Page.reload"
            params = {"ignoreCache": True}
            log("Refreshing Spotify page.")
        else:
            method = "Page.navigate"
            params = {"url": SPOTIFY_URL}
            log("Opening Spotify.")

        ws.send(json.dumps({
            "id": 1,
            "method": method,
            "params": params
        }))
        return True
    except Exception as error:
        log(f"Spotify navigation failed: {error}")
        return False
    finally:
        if ws:
            ws.close()


def bluetooth_connected():
    result = command(["bluetoothctl", "info", MAC])
    return (
        result is not None and
        "Connected: yes" in result.stdout
    )


def bluetooth_reconnect():
    log("Attempting Bluetooth reconnection.")
    command(["bluetoothctl", "connect", MAC], timeout=20)


def a2dp_active():
    result = command(["pactl", "list", "cards"])
    if result is None:
        return False

    text = result.stdout
    marker = "Name: bluez_card." + MAC.replace(":", "_")
    start = text.find(marker)

    if start < 0:
        return False

    end = text.find("\nCard #", start + 1)
    card = text[start:end if end >= 0 else len(text)]
    return "Active Profile: a2dp-sink" in card or \
           "Active Profile: a2dp-sink-sbc_xq" in card


def audio_stream_present():
    result = command(["pactl", "list", "sink-inputs"])
    if result is None or result.returncode != 0:
        return False

    streams = result.stdout.split("Sink Input #")[1:]

    for stream in streams:
        details = stream.lower()
        if (
            'application.name = "chromium"' in details
            or 'application.process.binary = "chromium"' in details
        ):
            return True

    return False


def repair_allowed(name):
    now = time.time()
    if now - last_repair.get(name, 0) < REPAIR_COOLDOWN:
        return False

    last_repair[name] = now
    return True


def repair_browser():
    if not repair_allowed("browser"):
        log("Browser repair skipped: cooldown active.")
        return

    log("Restarting Spotify browser service.")
    command([
        "systemctl", "--user", "restart", "spotify-browser.service"
    ])


def inspect_spotify():
    global last_progress, stalled_count

    tab = get_tab()

    if tab is None:
        log("Spotify page not found.")
        return False

    state = evaluate(tab, """
    (() => {
        const button = document.querySelector(
            '[data-testid="control-button-playpause"]'
        );
        const position = document.querySelector(
            '[data-testid="playback-position"]'
        );
        return {
            title: document.title,
            play: button ? button.getAttribute('aria-label') : null,
            position: position ? position.textContent.trim() : null
        };
    })()
    """)

    if not isinstance(state, dict):
        log("Spotify page did not return playback information.")
        return False

    log(
        "Spotify: "
        + str(state.get("title"))
        + " | button=" + str(state.get("play"))
        + " | position=" + str(state.get("position"))
    )

    if state.get("play") != "Pause":
        last_progress = None
        stalled_count = 0
        log("Spotify is paused or not reporting active playback.")
        return True

    position = state.get("position")

    if not position:
        return True

    try:
        parts = [int(part) for part in position.split(":")]
        seconds = parts[0] * 60 + parts[1] if len(parts) == 2 else None
    except Exception:
        seconds = None

    if seconds is None:
        return True

    if last_progress is not None and seconds == last_progress:
        stalled_count += 1
        log(f"Playback position unchanged ({stalled_count} checks).")
    else:
        stalled_count = 0

    last_progress = seconds

    if stalled_count >= 4:
        if repair_allowed("stalled"):
            log("Playback appears stuck; refreshing Spotify.")
            navigate_or_refresh(tab)
        else:
            log("Playback repair skipped: cooldown active.")

        stalled_count = 0

    return True


def check_failure(name, healthy, repair):
    if healthy:
        if failures.get(name, 0):
            log(f"{name}: recovered.")
        failures[name] = 0
        return

    failures[name] = failures.get(name, 0) + 1
    log(f"{name}: failure {failures[name]}/{FAIL_LIMIT}")

    if failures[name] >= FAIL_LIMIT:
        repair()
        failures[name] = 0


def main():
    global was_offline

    log("Spotify automatic diagnosis and recovery started.")

    while True:
        try:
            online = internet_available()

            if not online:
                if not was_offline:
                    log("Internet connection lost.")
                was_offline = True
                time.sleep(CHECK_INTERVAL)
                continue

            if was_offline:
                log("Internet restored.")
                time.sleep(5)
                navigate_or_refresh()
                was_offline = False

            check_failure(
                "Chromium",
                chromium_running(),
                repair_browser
            )

            check_failure(
                "Spotify page",
                get_tab() is not None,
                lambda: navigate_or_refresh()
            )

            check_failure(
                "Bluetooth",
                bluetooth_connected(),
                bluetooth_reconnect
            )

            if bluetooth_connected():
                check_failure(
                    "A2DP profile",
                    a2dp_active(),
                    lambda: log(
                        "A2DP profile unavailable; manual diagnosis needed."
                    )
                )

            check_failure(
                "Chromium audio stream",
                audio_stream_present(),
                lambda: log(
                    "Chromium audio stream missing; checking again next cycle."
                )
            )

            if get_tab() is not None:
                inspect_spotify()

        except Exception as error:
            log(f"Monitor error: {error}")

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
