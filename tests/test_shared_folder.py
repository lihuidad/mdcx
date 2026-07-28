from pathlib import Path

from mdcx.core.shared_folder import is_shared_folder, output_paths_for_media, valid_media_files


def test_multiple_strm_files_get_independent_outputs(tmp_path: Path):
    a = tmp_path / "A.strm"
    b = tmp_path / "B.strm"
    a.write_text("https://example.test/A.mp4", encoding="utf-8")
    b.write_text("https://example.test/B.mp4", encoding="utf-8")

    assert is_shared_folder(a)
    a_outputs = output_paths_for_media(a, shared_folder=True)
    b_outputs = output_paths_for_media(b, shared_folder=True)

    assert a_outputs.nfo.name == "A.nfo"
    assert a_outputs.poster.name == "A-poster.jpg"
    assert a_outputs.fanart.name == "A-fanart.jpg"
    assert set(a_outputs.all()).isdisjoint(b_outputs.all())


def test_advertisement_strm_does_not_make_folder_shared(tmp_path: Path):
    movie = tmp_path / "Movie.strm"
    ad = tmp_path / "广告_扫码.strm"
    movie.write_text("https://example.test/Movie.mp4", encoding="utf-8")
    ad.write_text("https://example.test/ad.mp4", encoding="utf-8")

    assert valid_media_files(tmp_path) == [movie]
    assert is_shared_folder(movie) is False


def test_force_safe_mode_uses_per_media_names(tmp_path: Path):
    movie = tmp_path / "Only One.strm"
    movie.write_text("https://example.test/Only.One.mp4", encoding="utf-8")

    assert is_shared_folder(movie, force_safe_mode=True)
    outputs = output_paths_for_media(movie, shared_folder=True)
    assert outputs.nfo == tmp_path / "Only One.nfo"
