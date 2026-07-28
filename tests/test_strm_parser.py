from pathlib import Path

import pytest

from mdcx.base.file import movie_lists
from mdcx.config.models import Config
from mdcx.core.file import get_file_info_v2
from mdcx.core.strm_parser import is_hash_eligible, parse_strm, sanitize_url


def write_strm(tmp_path: Path, name: str, content: str) -> Path:
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return path


def test_extracts_media_filename_from_url_path(tmp_path: Path):
    path = write_strm(
        tmp_path,
        "视频1.strm",
        "\nhttp://server/api/play/Blacked.23.02.04.Agatha.Vega.Lika.Star.1080p.mp4?token=secret\n",
    )

    result = parse_strm(path)

    assert result.url_media_filename == "Blacked.23.02.04.Agatha.Vega.Lika.Star.1080p.mp4"
    assert result.selected_source == "url_media_filename"
    assert "secret" not in result.safe_url
    assert "token=%2A%2A%2A" in result.safe_url


def test_percent_decodes_url_filename(tmp_path: Path):
    path = write_strm(tmp_path, "本地.strm", "https://example.test/media/%E4%BD%9C%E5%93%81%20EP01.mkv")

    result = parse_strm(path)

    assert result.url_media_filename == "作品 EP01.mkv"
    assert result.decoded_url_path == "/media/作品 EP01.mkv"


def test_extracts_filename_from_query_when_play_path_has_no_extension(tmp_path: Path):
    path = write_strm(
        tmp_path,
        "本地.strm",
        "https://example.test/api/play?id=1&filename=Vixen.2023.02.04.Actor.Title.2160p.mkv&sign=abc",
    )

    result = parse_strm(path)

    assert result.url_media_filename == "Vixen.2023.02.04.Actor.Title.2160p.mkv"
    assert result.selected_filename == result.url_media_filename
    assert "abc" not in result.safe_url


def test_falls_back_to_local_filename_for_url_without_media_filename(tmp_path: Path):
    path = write_strm(tmp_path, "作品.strm", "https://example.test/api/play/12345?token=secret")

    result = parse_strm(path)

    assert result.url_media_filename is None
    assert result.selected_filename == "作品.strm"
    assert result.selected_source == "local_filename"


def test_advertisement_is_skipped_but_file_is_not_deleted(tmp_path: Path):
    path = write_strm(tmp_path, "最新地址_扫码加入群.strm", "https://example.test/ad.mp4")

    result = parse_strm(path)

    assert result.should_skip is True
    assert "疑似广告" in result.skip_reason
    assert path.exists()


def test_short_ad_token_does_not_match_inside_blacked(tmp_path: Path):
    path = write_strm(tmp_path, "Blacked.strm", "https://example.test/Blacked.Scene.mp4")

    result = parse_strm(path)

    assert result.should_skip is False


def test_strm_is_never_hash_eligible():
    assert is_hash_eligible("movie.strm") is False
    assert is_hash_eligible("movie.STRM") is False
    assert is_hash_eligible("movie.mp4") is True


def test_strm_is_enabled_in_default_media_types():
    assert ".strm" in Config().media_type


def test_sanitize_url_redacts_all_sensitive_parameters():
    safe = sanitize_url("https://example.test/video.mp4?token=one&sign=two&auth=three&key=four&quality=high")

    assert all(secret not in safe for secret in ("one", "two", "three", "four"))
    assert "quality=high" in safe


@pytest.mark.asyncio
async def test_url_filename_is_forwarded_to_existing_crawler_pipeline(tmp_path: Path):
    path = write_strm(
        tmp_path,
        "本地占位名.strm",
        "https://example.test/Blacked.23.02.04.Agatha.Vega.Lika.Star.1080p.mp4?token=secret",
    )

    info = await get_file_info_v2(path, copy_sub=False)

    assert info.search_file_path is not None
    assert info.search_file_path.name == "Blacked.23.02.04.Agatha.Vega.Lika.Star.1080p.mp4"
    assert info.crawler_file_path == info.search_file_path
    assert "secret" not in str(info.crawler_file_path)


@pytest.mark.asyncio
async def test_directory_scan_skips_ad_strm_without_deleting_it(tmp_path: Path):
    movie = write_strm(tmp_path, "Movie.strm", "https://example.test/Movie.mp4")
    advertisement = write_strm(tmp_path, "广告_扫码.strm", "https://example.test/ad.mp4")

    result = await movie_lists([], [".strm"], tmp_path)

    assert result == [movie]
    assert advertisement.exists()
