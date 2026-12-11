
import json
import urllib.request
import websocket
import dbus
import dbus.service
import dbus.mainloop.glib
from gi.repository import GLib

BLUEZ = "org.bluez"
ADAPTER = "/org/bluez/hci0"
PLAYER_PATH = "/org/mpris/MediaPlayer2"

PLAYER_IFACE = "org.mpris.MediaPlayer2.Player"
ROOT_IFACE = "org.mpris.MediaPlayer2"
PROPERTIES_IFACE = "org.freedesktop.DBus.Properties"

def spotify_command(action):
    tabs = json.load(
        urllib.request.urlopen(
            "http://127.0.0.1:9222/json/list", timeout=5
        )
    )

    tab = next(
        t for t in tabs
        if t.get("type") == "page"
        and "open.spotify.com" in t.get("url", "")
    )

    scripts = {
        "Next": """
            document.querySelector(
                '[data-testid="control-button-skip-forward"]'
            )?.click();
        """,
        "Previous": """
            document.querySelector(
                '[data-testid="control-button-skip-back"]'
            )?.click();
        """,
        "PlayPause": """
            document.querySelector(
                '[data-testid="control-button-playpause"]'
            )?.click();
        """,
        "Play": """
            (() => {
                const b = document.querySelector(
                    '[data-testid="control-button-playpause"]'
                );
                if (b && b.getAttribute('aria-label') === 'Play') b.click();
            })();
        """,
        "Pause": """
            (() => {
                const b = document.querySelector(
                    '[data-testid="control-button-playpause"]'
                );
                if (b && b.getAttribute('aria-label') === 'Pause') b.click();
            })();
        """
    }

    ws = websocket.create_connection(
        tab["webSocketDebuggerUrl"], timeout=5
    )

    try:
        ws.send(json.dumps({
            "id": 1,
            "method": "Runtime.evaluate",
            "params": {
                "expression": scripts[action],
                "returnByValue": True
            }
        }))

        while True:
            response = json.loads(ws.recv())
            if response.get("id") == 1:
                if "exceptionDetails" in response.get("result", {}):
                    raise RuntimeError(response["result"]["exceptionDetails"])
                break
    finally:
        ws.close()

    print("Spotify command:", action, flush=True)


class SpotifyPlayer(dbus.service.Object):

    def __init__(self, bus):
        super().__init__(bus, PLAYER_PATH)

    def player_properties(self):
        return dbus.Dictionary({
            "PlaybackStatus": dbus.String("Paused"),
            "LoopStatus": dbus.String("None"),
            "Rate": dbus.Double(1.0),
            "Shuffle": dbus.Boolean(False),
            "Metadata": dbus.Dictionary({}, signature="sv"),
            "Volume": dbus.Double(1.0),
            "Position": dbus.Int64(0),
            "MinimumRate": dbus.Double(1.0),
            "MaximumRate": dbus.Double(1.0),
            "CanGoNext": dbus.Boolean(True),
            "CanGoPrevious": dbus.Boolean(True),
            "CanPlay": dbus.Boolean(True),
            "CanPause": dbus.Boolean(True),
            "CanSeek": dbus.Boolean(False),
            "CanControl": dbus.Boolean(True)
        }, signature="sv")

    def root_properties(self):
        return dbus.Dictionary({
            "Identity": dbus.String("Spotify Web Player"),
            "CanQuit": dbus.Boolean(False),
            "CanRaise": dbus.Boolean(False),
            "HasTrackList": dbus.Boolean(False),
            "SupportedUriSchemes": dbus.Array([], signature="s"),
            "SupportedMimeTypes": dbus.Array([], signature="s")
        }, signature="sv")

    @dbus.service.method(PLAYER_IFACE)
    def Next(self):
        spotify_command("Next")

    @dbus.service.method(PLAYER_IFACE)
    def Previous(self):
        spotify_command("Previous")

    @dbus.service.method(PLAYER_IFACE)
    def Play(self):
        spotify_command("Play")

    @dbus.service.method(PLAYER_IFACE)
    def Pause(self):
        spotify_command("Pause")

    @dbus.service.method(PLAYER_IFACE)
    def PlayPause(self):
        spotify_command("PlayPause")

    @dbus.service.method(PLAYER_IFACE)
    def Stop(self):
        spotify_command("Pause")

    @dbus.service.method(PLAYER_IFACE, in_signature="x")
    def Seek(self, offset):
        pass

    @dbus.service.method(PLAYER_IFACE, in_signature="ox")
    def SetPosition(self, track_id, position):
        pass

    @dbus.service.method(PLAYER_IFACE, in_signature="s")
    def OpenUri(self, uri):
        pass

    @dbus.service.method(PROPERTIES_IFACE, in_signature="ss",
                         out_signature="v")
    def Get(self, interface, name):
        properties = (
            self.root_properties()
            if interface == ROOT_IFACE
            else self.player_properties()
        )
        if name not in properties:
            raise dbus.exceptions.DBusException(
                "Unknown property: " + name
            )
        return properties[name]

    @dbus.service.method(PROPERTIES_IFACE, in_signature="s",
                         out_signature="a{sv}")
    def GetAll(self, interface):
        if interface == ROOT_IFACE:
            return self.root_properties()
        if interface == PLAYER_IFACE:
            return self.player_properties()
        return dbus.Dictionary({}, signature="sv")


def main():
    dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)

    bus = dbus.SystemBus()
    player = SpotifyPlayer(bus)

    media = dbus.Interface(
        bus.get_object(BLUEZ, ADAPTER),
        "org.bluez.Media1"
    )

    media.RegisterPlayer(
        dbus.ObjectPath(PLAYER_PATH),
        player.player_properties()
    )

    print("Spotify AVRCP bridge registered with BlueZ.")
    print("Waiting for car stereo button commands...", flush=True)

    GLib.MainLoop().run()


if __name__ == "__main__":
    main()
