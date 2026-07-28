from mdcx.config.models import Config
from mdcx.core.media_classifier import classify_media
from mdcx.models.enums import MediaType


def test_regular_jav_filename_is_unchanged():
    result = classify_media("D:/JAV/SSIS-123.mp4")
    assert result.media_type is MediaType.JAV_YOUMA
    assert result.confidence >= 0.8


def test_fc2_is_classified_before_other_rules():
    result = classify_media("D:/FC2/FC2-PPV-1234567.mp4")
    assert result.media_type is MediaType.FC2


def test_hentai_episode_features_require_multiple_signals():
    first = classify_media("D:/里番/作品名/作品名 第01話.mkv")
    second = classify_media("D:/里番/作品名/作品名 第02話.mkv")
    assert first.media_type is MediaType.HENTAI_ANIME
    assert second.media_type is MediaType.HENTAI_ANIME
    assert first.matched_features != []


def test_hentai_front_and_back_parts_are_recognized():
    assert classify_media("D:/HENTAI/作品 前編.mkv").media_type is MediaType.HENTAI_ANIME
    assert classify_media("D:/HENTAI/作品 後編.mkv").media_type is MediaType.HENTAI_ANIME


def test_western_studio_and_date_are_recognized():
    result = classify_media("D:/Western/Blacked.23.02.04.Actor.Name.Title.1080p.mp4")
    assert result.media_type is MediaType.WESTERN_SCENE
    assert result.confidence >= 0.8
    assert any("Blacked" in feature for feature in result.matched_features)


def test_single_ambiguous_hentai_feature_does_not_override_jav():
    result = classify_media("D:/OVA/SSIS-123.mp4")
    assert result.media_type is MediaType.JAV_YOUMA


def test_enhanced_matching_thresholds_are_configuration_fields():
    config = Config()
    assert config.auto_accept_score == 85
    assert config.manual_review_score == 65
    assert config.strm_enhanced_parser is True
