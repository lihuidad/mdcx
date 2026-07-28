from __future__ import annotations

import csv
import json
import threading
from dataclasses import asdict, dataclass
from pathlib import Path

from ..models.types import CrawlersResult
from .hentai import parse_hentai_name
from .media_classifier import classify_media
from .strm_parser import parse_strm
from .western import MatchAction


@dataclass(slots=True)
class AnalysisRecord:
    file_path: str
    strm_url_filename: str | None
    media_type: str
    confidence: float
    extracted_identifier: str
    candidate_result: str | None
    highest_score: int | None
    recommendation: str
    skip_reason: str | None


class AnalysisReport:
    def __init__(self) -> None:
        self._records: list[AnalysisRecord] = []
        self._lock = threading.Lock()

    @property
    def records(self) -> list[AnalysisRecord]:
        with self._lock:
            return list(self._records)

    def clear(self) -> None:
        with self._lock:
            self._records.clear()

    def add_file(
        self,
        path: str | Path,
        *,
        result: CrawlersResult | None = None,
        highest_score: int | None = None,
        action: MatchAction | None = None,
    ) -> AnalysisRecord:
        media_path = Path(path)
        strm = parse_strm(media_path) if media_path.suffix.casefold() == ".strm" else None
        selected_filename = strm.url_media_filename if strm else None
        identity_path = media_path.parent / selected_filename if selected_filename else media_path
        classification = classify_media(identity_path)
        hentai = parse_hentai_name(identity_path)
        identifier = result.number if result else ""
        if not identifier and hentai.product_code:
            identifier = hentai.product_code
        if not identifier and hentai.title_candidates:
            identifier = hentai.title_candidates[0]
        recommendation = action.value if action else ("matched" if result else "analyze")
        record = AnalysisRecord(
            file_path=str(media_path),
            strm_url_filename=selected_filename,
            media_type=classification.media_type.value,
            confidence=classification.confidence,
            extracted_identifier=identifier,
            candidate_result=result.site_log.strip() if result else None,
            highest_score=highest_score,
            recommendation=recommendation,
            skip_reason=strm.skip_reason if strm else None,
        )
        with self._lock:
            self._records.append(record)
        return record

    def export_json(self, path: str | Path) -> Path:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps([asdict(record) for record in self.records], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return output

    def export_csv(self, path: str | Path) -> Path:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = list(AnalysisRecord.__dataclass_fields__)
        with output.open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(stream, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(asdict(record) for record in self.records)
        return output


analysis_report = AnalysisReport()
