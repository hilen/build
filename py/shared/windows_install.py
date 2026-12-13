# The `[windows]` table of hilen.toml. `per_machine = true` installs the app for
# every account of the computer into Program Files, with 1 admin prompt. Then
# `start_at_login = true` starts the app at the sign in of every account, and a
# `[windows.service]` table also installs the exe as a service of SYSTEM. The
# service starts at boot and again after a stop with an error, and gets `env`,
# 1 `NAME=value`, which tells the exe to run as the service. With no table the
# install is for 1 user.

import re
from dataclasses import dataclass
from typing import Final

import msgspec

from shared import toml
from shared.util import ScriptError

_SERVICE_NAME: Final = re.compile(r"[A-Za-z][A-Za-z0-9]*")
_ENV: Final = re.compile(r"[A-Z][A-Z0-9_]*=[A-Za-z0-9_.-]+")
# No quote, `$` or backslash, the title goes into the lane script in double quotes.
_TITLE: Final = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._-]*")


class _Service(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    name: str
    title: str
    env: str


class _Windows(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    per_machine: bool = False
    start_at_login: bool = False
    service: _Service | None = None


class _Toml(msgspec.Struct, frozen=True):
    windows: _Windows | None = None


@dataclass(frozen=True, slots=True)
class Service:
    name: str
    title: str
    env: str


@dataclass(frozen=True, slots=True)
class WindowsInstall:
    per_machine: bool
    start_at_login: bool
    service: Service | None

    # The defines of `installer.nsi`, for a line of the lane script. That script
    # runs inside `bash -c '...'`, so a single quote here would end it.
    def nsis_defines(self) -> str:
        defines: list[str] = []
        if self.per_machine:
            defines.append("-DPER_MACHINE")
        if self.start_at_login:
            defines.append("-DSTART_AT_LOGIN")
        if self.service is not None:
            defines += [
                f"-DSERVICE={self.service.name}",
                f"-DSERVICE_TITLE={self.service.title}",
                f"-DSERVICE_ENV={self.service.env}",
            ]
        return "".join(f'"{define}" ' for define in defines)


_PER_USER: Final = WindowsInstall(per_machine=False, start_at_login=False, service=None)


def install_of(hilen_toml: str) -> WindowsInstall:
    table = toml.decode(hilen_toml, _Toml, "[windows] table").windows
    if table is None:
        return _PER_USER
    if not table.per_machine and (table.start_at_login or table.service is not None):
        msg = "[windows] in hilen.toml: a service and start_at_login need per_machine = true"
        raise ScriptError(msg)
    service = None
    if table.service is not None:
        found = table.service
        if _SERVICE_NAME.fullmatch(found.name) is None:
            msg = f"[windows.service] name {found.name!r} must be letters and digits"
            raise ScriptError(msg)
        if _TITLE.fullmatch(found.title) is None:
            msg = (
                f"[windows.service] title {found.title!r} must be letters, digits, "
                "spaces, dots, dashes or underscores"
            )
            raise ScriptError(msg)
        if _ENV.fullmatch(found.env) is None:
            msg = f"[windows.service] env {found.env!r} must be 1 NAME=value with no space"
            raise ScriptError(msg)
        service = Service(found.name, found.title, found.env)
    return WindowsInstall(table.per_machine, table.start_at_login, service)
