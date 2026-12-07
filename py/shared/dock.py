# The `[mac]` table of hilen.toml. `dock = false` marks an app that lives only in
# the menu bar, like one whose `App::tray_only` is true. The Mac packaging then
# writes `LSUIElement` into the bundle, so the system starts the app with no Dock
# icon before any code of the app runs. The engine hides the icon too, but only
# once the app runs. With no table the app shows in the Dock.

from typing import Final

import msgspec

from shared import toml

# The line of a Mac `Info.plist` for inside its top `<dict>`.
PLIST_LINE: Final = "  <key>LSUIElement</key><true/>\n"


class _Mac(msgspec.Struct, frozen=True):
    dock: bool = True


class _Toml(msgspec.Struct, frozen=True):
    mac: _Mac | None = None


def hidden_of(hilen_toml: str) -> bool:
    table = toml.decode(hilen_toml, _Toml, "[mac] table").mac
    return table is not None and not table.dock
