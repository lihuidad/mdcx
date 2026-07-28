from mdcx.core.hentai import parse_hentai_name


def test_parses_episode_one_and_two_without_collapsing_titles():
    first = parse_hentai_name("D:/里番/作品名/作品名 第01話.mkv")
    second = parse_hentai_name("D:/里番/作品名/作品名 第02話.mkv")
    assert first.episode == 1
    assert second.episode == 2
    assert first.title_candidates[0] == "作品名"
    assert second.title_candidates[0] == "作品名"


def test_parses_front_and_back_parts():
    assert parse_hentai_name("D:/HENTAI/作品 前編.mkv").part == "前編"
    assert parse_hentai_name("D:/HENTAI/作品 後編.mkv").part == "後編"


def test_parses_ova_and_product_code():
    result = parse_hentai_name("D:/HENTAI/RJ012345/[Studio A] 作品名 OVA2 2024 1080p.mkv")
    assert result.episode == 2
    assert result.product_code == "RJ012345"
    assert result.release_year == 2024
    assert result.studio_candidates == ["Studio A"]
    assert "1080p" not in result.title_candidates[0]
