from pathlib import Path

from mdcx.config.manager import copy_config_for_import


def test_mdcx_config_import_is_a_copy_and_never_overwrites_source(tmp_path: Path):
    source_dir = tmp_path / "MDCx"
    destination = tmp_path / "MediaMetaX"
    source_dir.mkdir()
    source = source_dir / "config.json"
    source.write_text('{"original": true}', encoding="utf-8")

    imported = copy_config_for_import(source, destination)
    imported.write_text('{"imported": true}', encoding="utf-8")

    assert imported.parent == destination
    assert imported != source
    assert source.read_text(encoding="utf-8") == '{"original": true}'


def test_repeated_imports_get_unique_names(tmp_path: Path):
    source = tmp_path / "MDCx.config.ini"
    source.write_text("[common]", encoding="utf-8")
    destination = tmp_path / "MediaMetaX"

    first = copy_config_for_import(source, destination)
    second = copy_config_for_import(source, destination)

    assert first != second
    assert first.exists() and second.exists()
