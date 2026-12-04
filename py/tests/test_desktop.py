from pathlib import Path

import pytest
from shared.desktop import binary_name
from shared.util import ScriptError


def _crate(root: Path, folder: str, text: str):
    (root / folder).mkdir(parents=True)
    (root / folder / "Cargo.toml").write_text(text, encoding="utf-8")


def _workspace(root: Path, members: str):
    (root / "Cargo.toml").write_text(f"[workspace]\nmembers = [{members}]\n", encoding="utf-8")


def test_a_package_with_no_bin_table_runs_under_its_own_name(tmp_path: Path):
    (tmp_path / "Cargo.toml").write_text('[package]\nname = "shopping"\n', encoding="utf-8")
    assert binary_name(tmp_path, "shopping") == "shopping"


def test_the_bin_of_a_member_wins_when_another_crate_owns_the_name(tmp_path: Path):
    _workspace(tmp_path, '"crates/*"')
    _crate(
        tmp_path,
        "crates/cli",
        '[package]\nname = "forge-cli"\n\n[[bin]]\nname = "forge"\npath = "src/main.rs"\n',
    )
    _crate(
        tmp_path,
        "crates/gui",
        '[package]\nname = "forge"\n\n[[bin]]\nname = "forge-gui"\npath = "src/main.rs"\n',
    )
    assert binary_name(tmp_path, "forge") == "forge-gui"


def test_a_bin_named_like_the_package_wins_over_side_bins(tmp_path: Path):
    _workspace(tmp_path, '"app"')
    _crate(
        tmp_path,
        "app",
        '[package]\nname = "app"\n\n[[bin]]\nname = "gallery"\n\n[[bin]]\nname = "app"\n',
    )
    assert binary_name(tmp_path, "app") == "app"


def test_a_missing_package_is_an_error(tmp_path: Path):
    _workspace(tmp_path, '"app"')
    _crate(tmp_path, "app", '[package]\nname = "app"\n')
    with pytest.raises(ScriptError, match="no cargo package named other"):
        binary_name(tmp_path, "other")
