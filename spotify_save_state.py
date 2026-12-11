import json
import os
import time
import urllib.request
import websocket

SAVE_FILE = "/home/shehan/.local/share/spotify/last_state.json"

def main():
    with urllib.request.urlopen(
        "http://127.0.0.1:9222/json/list", timeout=5
    ) as response:
        tabs = json.load(response)

    tab = next(
        t for t in tabs
        if t.get("type") == "page"
        and "open.spotify.com" in t.get("url", "")
    )

    ws = websocket.create_connection(
        tab["webSocketDebuggerUrl"],
        timeout=10,
        suppress_origin=True
    )

    js = """
    (() => {
        const w = document.querySelector(
            '[data-testid="now-playing-widget-v2"]'
        );
        const p = document.querySelector(
            '[data-testid="playback-progressbar"] input'
        );
        const b = document.querySelector(
            '[data-testid="control-button-playpause"]'
        );

        if (!w || !p) return null;

        const a = w.querySelector(
            '[data-testid="context-item-link"]'
        );
        const artists = w.querySelector(
            '[data-testid="now-playing-widget-v2-byline"]'
        );

        return {
            label: w.getAttribute('aria-label'),
            album: a ? a.innerText : null,
            album_url: a ? a.href : null,
            artists: artists ? artists.innerText : null,
            position_ms: Number(p.value),
            duration_ms: Number(p.max),
            playback: b ? b.getAttribute('aria-label') : null
        };
    })()
    """

    try:
        ws.send(json.dumps({
            "id": 1,
            "method": "Runtime.evaluate",
            "params": {
                "expression": js,
                "returnByValue": True
            }
        }))

        while True:
            response = json.loads(ws.recv())
            if response.get("id") == 1:
                value = response["result"]["result"].get("value")
                if not value:
                    raise RuntimeError("Spotify player information unavailable")
                break
    finally:
        ws.close()

    os.makedirs(os.path.dirname(SAVE_FILE), exist_ok=True)

    temp = SAVE_FILE + ".tmp"
    with open(temp, "w") as f:
        json.dump(value, f, indent=2)
        f.flush()
        os.fsync(f.fileno())

    os.replace(temp, SAVE_FILE)

    print("SONG SAVED SUCCESSFULLY")
    print(json.dumps(value, indent=2))


if __name__ == "__main__":
    print("Spotify automatic saving started.", flush=True)
    while True:
        try:
            main()
        except Exception as error:
            print("Save error:", error, flush=True)
        time.sleep(5)
