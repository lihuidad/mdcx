from pathlib import Path

from scripts.build import BuildManager


def test_windows_version_file_contains_mediametax_metadata(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    manager = BuildManager("MediaMetaX", "220250909", create_dmg=False, debug=True)

    version_file = manager._write_windows_version_file()
    content = version_file.read_text(encoding="utf-8")

    assert "ProductName', 'MediaMetaX" in content
    assert "OriginalFilename', 'MediaMetaX.exe" in content
    assert "FileVersion', '2.2025.9.9" in content
