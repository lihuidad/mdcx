import csv
import json
from pathlib import Path

from mdcx.core.analysis_report import AnalysisReport


def test_analysis_report_exports_json_and_csv_without_writing_sidecars(tmp_path: Path):
    strm = tmp_path / "Scene.strm"
    strm.write_text(
        "https://example.test/Blacked.23.02.04.Actor.Name.Title.1080p.mp4?token=secret",
        encoding="utf-8",
    )
    report = AnalysisReport()
    record = report.add_file(strm)

    json_path = report.export_json(tmp_path / "report.json")
    csv_path = report.export_csv(tmp_path / "report.csv")

    assert record.media_type == "WESTERN_SCENE"
    assert not (tmp_path / "Scene.nfo").exists()
    json_data = json.loads(json_path.read_text(encoding="utf-8"))
    assert json_data[0]["strm_url_filename"].startswith("Blacked")
    assert "secret" not in json.dumps(json_data)
    with csv_path.open(encoding="utf-8-sig") as stream:
        csv_data = list(csv.DictReader(stream))
    assert csv_data[0]["file_path"].endswith("Scene.strm")


def test_advertisement_skip_reason_is_present_in_analysis(tmp_path: Path):
    strm = tmp_path / "广告_扫码.strm"
    strm.write_text("https://example.test/ad.mp4", encoding="utf-8")
    record = AnalysisReport().add_file(strm)
    assert "疑似广告" in record.skip_reason
