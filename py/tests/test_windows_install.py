import pytest
from shared.util import ScriptError
from shared.windows_install import Service, WindowsInstall, install_of

_PER_MACHINE = "[windows]\nper_machine = true\n"


def test_no_table_installs_for_1_user():
    install = install_of('project_name = "app"\n')
    assert install == WindowsInstall(per_machine=False, start_at_login=False, service=None)
    assert install.nsis_defines() == ""


def test_a_service_install_gives_its_defines():
    install = install_of(
        "[windows]\nper_machine = true\nstart_at_login = true\n"
        '[windows.service]\nname = "RemoteAdmin"\ntitle = "Remote Admin"\n'
        'env = "REMOTE_ADMIN_SERVICE=1"\n'
    )
    assert install.service == Service("RemoteAdmin", "Remote Admin", "REMOTE_ADMIN_SERVICE=1")
    assert install.nsis_defines() == (
        "-DPER_MACHINE -DSTART_AT_LOGIN -DSERVICE=RemoteAdmin "
        "'-DSERVICE_TITLE=Remote Admin' -DSERVICE_ENV=REMOTE_ADMIN_SERVICE=1 "
    )


@pytest.mark.parametrize(
    "table",
    [
        "[windows]\nstart_at_login = true\n",
        '[windows.service]\nname = "A"\ntitle = "A"\nenv = "A=1"\n',
        f'{_PER_MACHINE}[windows.service]\nname = "A B"\ntitle = "A"\nenv = "A=1"\n',
        f'{_PER_MACHINE}[windows.service]\nname = "A"\ntitle = "A"\nenv = "a b"\n',
        f'{_PER_MACHINE}[windows.service]\nname = "A"\ntitle = " "\nenv = "A=1"\n',
        "[windows]\nper_machine = true\nother = 1\n",
    ],
)
def test_a_wrong_windows_table_is_an_error(table: str):
    with pytest.raises(ScriptError):
        install_of(table)
