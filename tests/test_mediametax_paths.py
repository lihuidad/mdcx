from pathlib import Path

from mdcx.consts import APP_NAME, resolve_data_paths


def test_windows_data_paths_are_isolated_from_mdcx(tmp_path: Path):
    env = {
        "APPDATA": str(tmp_path / "Roaming"),
        "LOCALAPPDATA": str(tmp_path / "Local"),
        "USERPROFILE": str(tmp_path),
    }

    roaming, local, portable = resolve_data_paths(
        system="Windows",
        executable_dir=tmp_path / "bin",
        environ=env,
    )

    assert roaming == tmp_path / "Roaming" / APP_NAME
    assert local == tmp_path / "Local" / APP_NAME
    assert "MDCx" not in str(roaming)
    assert portable is False


def test_portable_marker_keeps_data_beside_executable(tmp_path: Path):
    executable_dir = tmp_path / "MediaMetaX"
    executable_dir.mkdir()
    (executable_dir / "MediaMetaX.portable").touch()

    roaming, local, portable = resolve_data_paths(
        system="Windows",
        executable_dir=executable_dir,
        environ={},
    )

    assert roaming == executable_dir
    assert local == executable_dir
    assert portable is True
