from mdcx.core.western import (
    MatchAction,
    choose_candidate,
    get_last_candidate_decision,
    parse_western_name,
    score_candidate,
)
from mdcx.crawlers.theporndb import get_scored_real_url


def candidate(
    *,
    studio: str = "Blacked",
    release_date: str = "2023-02-04",
    performers: tuple[str, ...] = ("Agatha Vega", "Lika Star"),
    title: str = "Agatha Vega Lika Star Night Visit",
):
    return {
        "studio": studio,
        "date": release_date,
        "performers": [{"name": name} for name in performers],
        "title": title,
        "slug": "test-scene",
    }


def test_parses_western_release_fields_and_noise():
    parsed = parse_western_name("Blacked.23.02.04.Agatha.Vega.Lika.Star.Night.Visit.XXX.2160p.H265.MP4-KTR.mkv")
    assert parsed.studio == "Blacked"
    assert parsed.release_date == "2023-02-04"
    assert parsed.resolution == "2160P"
    assert parsed.codec == "H265"
    assert "XXX" not in parsed.title_tokens
    assert "2160p" not in parsed.title_tokens


def test_exact_candidate_is_auto_accepted():
    parsed = parse_western_name("Blacked.23.02.04.Agatha.Vega.Lika.Star.Night.Visit.1080p.mp4")
    result = choose_candidate(parsed, [candidate()])
    assert result.action is MatchAction.AUTO_ACCEPT
    assert result.score >= 85


def test_actor_order_does_not_change_actor_score():
    first = parse_western_name("Blacked.23.02.04.Agatha.Vega.Lika.Star.Night.Visit.mp4")
    second = parse_western_name("Blacked.23.02.04.Lika.Star.Agatha.Vega.Night.Visit.mp4")
    expected = candidate()
    assert score_candidate(first, expected).score == score_candidate(second, expected).score


def test_missing_one_actor_scores_lower_but_remains_a_candidate():
    parsed = parse_western_name("Blacked.23.02.04.Agatha.Vega.Night.Visit.mp4")
    full = score_candidate(
        parse_western_name("Blacked.23.02.04.Agatha.Vega.Lika.Star.Night.Visit.mp4"),
        candidate(),
    )
    partial = score_candidate(parsed, candidate())
    assert 0 < partial.score < full.score
    assert any("演员部分命中" in detail for detail in partial.score_details)


def test_wrong_date_is_never_auto_accepted():
    parsed = parse_western_name("Blacked.23.02.04.Agatha.Vega.Lika.Star.Night.Visit.mp4")
    result = choose_candidate(parsed, [candidate(release_date="2022-01-01")])
    assert result.action is not MatchAction.AUTO_ACCEPT
    assert any("日期冲突" in detail for detail in result.score_details)


def test_alternatives_are_returned_in_score_order():
    parsed = parse_western_name("Blacked.23.02.04.Agatha.Vega.Lika.Star.Night.Visit.mp4")
    result = choose_candidate(
        parsed,
        [
            candidate(studio="Vixen", release_date="2021-01-01"),
            candidate(),
            candidate(performers=("Unknown Person",)),
        ],
    )
    assert result.best_candidate["studio"] == "Blacked"
    assert len(result.alternative_candidates) == 2
    assert result.alternative_candidates[0].score >= result.alternative_candidates[1].score


def test_theporndb_integration_returns_only_auto_accepted_candidate():
    result = get_scored_real_url(
        {
            "data": [
                {
                    **candidate(),
                    "site": {"short_name": "Blacked"},
                }
            ]
        },
        "Blacked.23.02.04.Agatha.Vega.Lika.Star.Night.Visit.mp4",
    )
    assert result == "https://api.theporndb.net/scenes/test-scene"
    assert get_last_candidate_decision().score >= 85


def test_theporndb_integration_rejects_wrong_date():
    result = get_scored_real_url(
        {"data": [candidate(release_date="2022-01-01")]},
        "Blacked.23.02.04.Agatha.Vega.Lika.Star.Night.Visit.mp4",
    )
    assert result is False
