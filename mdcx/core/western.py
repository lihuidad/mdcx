from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import date
from difflib import SequenceMatcher
from enum import StrEnum
from pathlib import Path
from typing import Any

from ..manual import ManualConfig

WESTERN_NOISE = {
    "1080P",
    "2160P",
    "4K",
    "8K",
    "AAC",
    "BLURAY",
    "GROUP",
    "H264",
    "H265",
    "HEVC",
    "KTR",
    "MKV",
    "MP4",
    "RARBG",
    "REPACK",
    "UNCENSORED",
    "WEB-DL",
    "WEBDL",
    "WEBRIP",
    "X264",
    "X265",
    "XXX",
}
_DATE_RE = re.compile(r"(?<!\d)(?P<year>20\d{2}|\d{2})[-_.](?P<month>\d{2})[-_.](?P<day>\d{2})(?!\d)")
_RESOLUTION_RE = re.compile(r"(?<!\d)(?P<value>1080P|2160P|4K|8K)(?!\d)", re.IGNORECASE)
_CODEC_RE = re.compile(r"(?<![A-Z0-9])(?P<value>HEVC|H\.?26[45]|X26[45])(?=$|[^A-Z0-9])", re.IGNORECASE)
_SCENE_RE = re.compile(r"(?:PART|EPISODE|SCENE)[ ._-]*(?P<value>\d+)", re.IGNORECASE)


class MatchAction(StrEnum):
    AUTO_ACCEPT = "auto_accept"
    MANUAL_REVIEW = "manual_review"
    UNRELIABLE = "unreliable"


@dataclass(slots=True)
class WesternName:
    raw: str
    studio: str | None = None
    release_date: str | None = None
    actor_candidates: list[str] = field(default_factory=list)
    title_tokens: list[str] = field(default_factory=list)
    scene_number: str | None = None
    resolution: str | None = None
    codec: str | None = None
    release_group: str | None = None

    @property
    def searchable_title(self) -> str:
        return " ".join(self.title_tokens)


@dataclass(slots=True)
class ScoredCandidate:
    candidate: Mapping[str, Any]
    score: int
    score_details: list[str]


@dataclass(slots=True)
class CandidateDecision:
    best_candidate: Mapping[str, Any] | None
    score: int
    score_details: list[str]
    alternative_candidates: list[ScoredCandidate]
    action: MatchAction


_LAST_CANDIDATE_DECISION: ContextVar[CandidateDecision | None] = ContextVar(
    "mediametax_last_candidate_decision",
    default=None,
)


def set_last_candidate_decision(decision: CandidateDecision | None) -> None:
    _LAST_CANDIDATE_DECISION.set(decision)


def get_last_candidate_decision() -> CandidateDecision | None:
    return _LAST_CANDIDATE_DECISION.get()


def _normalize(value: str | None) -> str:
    return re.sub(r"[^a-z0-9]", "", (value or "").casefold())


def canonical_studio(value: str | None) -> str | None:
    normalized = _normalize(value)
    if not normalized:
        return None
    for alias, canonical in ManualConfig.OUMEI_NAME.items():
        if normalized in {_normalize(alias), _normalize(canonical)}:
            return canonical
    return value.strip() if value else None


def _format_date(match: re.Match[str]) -> str | None:
    year = int(match["year"])
    year += 2000 if year < 100 else 0
    try:
        return date(year, int(match["month"]), int(match["day"])).isoformat()
    except ValueError:
        return None


def parse_western_name(path: str | Path) -> WesternName:
    raw = Path(path).stem
    result = WesternName(raw=raw)
    if date_match := _DATE_RE.search(raw):
        result.release_date = _format_date(date_match)
    if resolution := _RESOLUTION_RE.search(raw):
        result.resolution = resolution["value"].upper()
    if codec := _CODEC_RE.search(raw):
        result.codec = codec["value"].upper().replace(".", "")
    if scene := _SCENE_RE.search(raw):
        result.scene_number = scene["value"]

    tokens = [token for token in re.split(r"[.\s_-]+", raw) if token]
    if tokens:
        result.studio = canonical_studio(tokens[0])

    date_span = date_match.span() if date_match else None
    title_source = raw[date_span[1] :] if date_span else raw
    title_tokens = [token for token in re.split(r"[.\s_-]+", title_source) if token]
    result.title_tokens = [token for token in title_tokens if token.upper() not in WESTERN_NOISE]

    bracket_groups = re.findall(r"\[([^\]]+)]", raw)
    if bracket_groups:
        result.release_group = bracket_groups[-1]
    elif tokens and tokens[-1].upper() in {"KTR", "RARBG", "GROUP"}:
        result.release_group = tokens[-1]
    return result


def _candidate_studio(candidate: Mapping[str, Any]) -> str | None:
    if candidate.get("studio"):
        return str(candidate["studio"])
    site = candidate.get("site")
    if isinstance(site, Mapping):
        return str(site.get("short_name") or site.get("name") or "")
    return None


def _candidate_actors(candidate: Mapping[str, Any]) -> list[str]:
    values = candidate.get("performers") or candidate.get("actors") or []
    result = []
    for value in values:
        if isinstance(value, Mapping):
            name = value.get("name")
        else:
            name = value
        if name:
            result.append(str(name))
    return result


def _candidate_date(candidate: Mapping[str, Any]) -> str | None:
    value = candidate.get("date") or candidate.get("release_date") or candidate.get("release")
    if not value:
        return None
    match = _DATE_RE.search(str(value))
    return _format_date(match) if match else str(value)[:10]


def _name_contains(full_text: str, value: str) -> bool:
    return _normalize(value) in _normalize(full_text)


def score_candidate(parsed: WesternName, candidate: Mapping[str, Any]) -> ScoredCandidate:
    score = 0
    details: list[str] = []

    parsed_studio = canonical_studio(parsed.studio)
    candidate_studio = canonical_studio(_candidate_studio(candidate))
    if parsed_studio and candidate_studio:
        if parsed_studio.casefold() == candidate_studio.casefold():
            score += 30
            details.append("+30 厂牌完全一致")
        elif _normalize(parsed_studio) == _normalize(candidate_studio):
            score += 25
            details.append("+25 厂牌别名一致")
        else:
            score -= 40
            details.append("-40 厂牌明显冲突")

    candidate_date = _candidate_date(candidate)
    if parsed.release_date and candidate_date:
        if parsed.release_date == candidate_date:
            score += 30
            details.append("+30 日期完全一致")
        elif parsed.release_date[:4] == candidate_date[:4]:
            score += 10
            details.append("+10 年份一致")
        else:
            score -= 35
            details.append("-35 日期冲突")

    actors = _candidate_actors(candidate)
    actor_hits = [actor for actor in actors if _name_contains(parsed.raw, actor)]
    if actors and len(actor_hits) == len(actors):
        score += 25
        details.append("+25 演员全部命中")
    elif actor_hits:
        actor_score = 10 + round(10 * len(actor_hits) / len(actors))
        score += actor_score
        details.append(f"+{actor_score} 演员部分命中 ({len(actor_hits)}/{len(actors)})")
    elif actors:
        score -= 30
        details.append("-30 演员完全冲突")

    candidate_title = str(candidate.get("title") or "")
    if candidate_title:
        parsed_title_normalized = _normalize(parsed.searchable_title)
        candidate_title_normalized = _normalize(candidate_title)
        # 演员顺序是独立评分维度，从标题相似度中移除，避免同一场景因演员
        # 排列不同被重复扣分。
        for actor in actors:
            actor_normalized = _normalize(actor)
            parsed_title_normalized = parsed_title_normalized.replace(actor_normalized, "")
            candidate_title_normalized = candidate_title_normalized.replace(actor_normalized, "")
        similarity = SequenceMatcher(None, parsed_title_normalized, candidate_title_normalized).ratio()
        if similarity > 0.85:
            score += 20
            details.append(f"+20 标题相似度 {similarity:.2f}")
        elif similarity >= 0.65:
            score += 10
            details.append(f"+10 标题相似度 {similarity:.2f}")

    candidate_scene = candidate.get("scene_number") or candidate.get("episode")
    if parsed.scene_number and candidate_scene and str(candidate_scene) == parsed.scene_number:
        score += 10
        details.append("+10 集数一致")

    return ScoredCandidate(candidate=candidate, score=max(0, min(100, score)), score_details=details)


def choose_candidate(
    parsed: WesternName,
    candidates: Iterable[Mapping[str, Any]],
    *,
    auto_accept_score: int = 85,
    manual_review_score: int = 65,
) -> CandidateDecision:
    scored = sorted(
        (score_candidate(parsed, candidate) for candidate in candidates), key=lambda item: item.score, reverse=True
    )
    if not scored:
        return CandidateDecision(None, 0, ["没有候选结果"], [], MatchAction.UNRELIABLE)
    best, alternatives = scored[0], scored[1:]
    if best.score >= auto_accept_score:
        action = MatchAction.AUTO_ACCEPT
    elif best.score >= manual_review_score:
        action = MatchAction.MANUAL_REVIEW
    else:
        action = MatchAction.UNRELIABLE
    return CandidateDecision(best.candidate, best.score, best.score_details, alternatives, action)
