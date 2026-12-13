import pytest
from shared.run import capture
from shared.util import ScriptError
from shared.windows_install import Service, WindowsInstall, install_of

_PER_MACHINE = "[windows]\nper_machine = true\n"
_SERVICE = (
    "[windows]\nper_machine = true\nstart_at_login = true\n"
    '[windows.service]\nname = "RemoteAdmin"\ntitle = "Remote Admin"\n'
    'env = "REMOTE_ADMIN_SERVICE=1"\n'
)


def test_no_table_installs_for_1_user():
    install = install_of('project_name = "app"\n')
    assert install == WindowsInstall(per_machine=False, start_at_login=False, service=None)
    assert install.nsis_defines() == ""


def test_a_service_install_gives_its_defines():
    install = install_of(_SERVICE)
    assert install.service == Service("RemoteAdmin", "Remote Admin", "REMOTE_ADMIN_SERVICE=1")
    assert install.nsis_defines() == (
        '"-DPER_MACHINE" "-DSTART_AT_LOGIN" "-DSERVICE=RemoteAdmin" '
        '"-DSERVICE_TITLE=Remote Admin" "-DSERVICE_ENV=REMOTE_ADMIN_SERVICE=1" '
    )


# The lane script runs inside `bash -c '...'` of `docker.run_in`, and a title
# with a space has to reach makensis as 1 argument there.
def test_a_title_with_a_space_stays_1_argument_in_the_lane_script():
    script = f'for define in {install_of(_SERVICE).nsis_defines()}; do echo "$define"; done'
    assert capture(f"bash -c '{script}'").splitlines() == [
        "-DPER_MACHINE",
        "-DSTART_AT_LOGIN",
        "-DSERVICE=RemoteAdmin",
        "-DSERVICE_TITLE=Remote Admin",
        "-DSERVICE_ENV=REMOTE_ADMIN_SERVICE=1",
    ]


@pytest.mark.parametrize(
    "table",
    [
        "[windows]\nstart_at_login = true\n",
        '[windows.service]\nname = "A"\ntitle = "A"\nenv = "A=1"\n',
        f'{_PER_MACHINE}[windows.service]\nname = "A B"\ntitle = "A"\nenv = "A=1"\n',
        f'{_PER_MACHINE}[windows.service]\nname = "A"\ntitle = "A"\nenv = "a b"\n',
        f'{_PER_MACHINE}[windows.service]\nname = "A"\ntitle = " "\nenv = "A=1"\n',
        f'{_PER_MACHINE}[windows.service]\nname = "A"\ntitle = "It\'s on"\nenv = "A=1"\n',
        f'{_PER_MACHINE}[windows.service]\nname = "A"\ntitle = "A $HOME"\nenv = "A=1"\n',
        "[windows]\nper_machine = true\nother = 1\n",
    ],
)
def test_a_wrong_windows_table_is_an_error(table: str):
    with pytest.raises(ScriptError):
        install_of(table)
