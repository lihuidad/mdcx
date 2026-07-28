from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

_EPISODE_PATTERNS = (
    re.compile(r"第\s*0*(?P<episode>\d+)\s*[話话]", re.IGNORECASE),
    re.compile(r"(?<![A-Z])EP(?:ISODE)?[ ._-]*0*(?P<episode>\d+)", re.IGNORECASE),
    re.compile(r"OVA[ ._-]*0*(?P<episode>\d+)", re.IGNORECASE),
)
_PARTS = {
    "上巻": "上巻",
    "下巻": "下巻",
    "前編": "前編",
    "後編": "後編",
}
_PRODUCT_CODE_RE = re.compile(r"(?<![A-Z0-9])(?:RJ|DLID|DMM)[-_ ]?\d{5,}(?!\d)", re.IGNORECASE)
_YEAR_RE = re.compile(r"(?<!\d)(?:19|20)\d{2}(?!\d)")
_NOISE_RE = re.compile(
    r"(?<![A-Z0-9])(?:1080P|2160P|4K|8K|WEB[-_. ]?DL|BLURAY|HEVC|H26[45]|X26[45])(?![A-Z0-9])",
    re.IGNORECASE,
)


@dataclass(slots=True)
class HentaiName:
    title_candidates: list[str] = field(default_factory=list)
    episode: int | None = None
    part: str | None = None
    release_year: int | None = None
    product_code: str | None = None
    studio_candidates: list[str] = field(default_factory=list)


def _clean_title(value: str) -> str:
    title = Path(value).stem
    for pattern in _EPISODE_PATTERNS:
        title = pattern.sub(" ", title)
    for marker in _PARTS:
        title = title.replace(marker, " ")
    title = _PRODUCT_CODE_RE.sub(" ", title)
    title = _NOISE_RE.sub(" ", title)
    title = re.sub(r"[\[\]【】()（）]", " ", title)
    title = re.sub(r"[._-]+", " ", title)
    return re.sub(r"\s+", " ", title).strip()


def parse_hentai_name(path: str | Path, *, filename: str | None = None) -> HentaiName:
    media_path = Path(path)
    selected_name = filename or media_path.name
    searchable = f"{media_path.parent.name} {selected_name}"
    result = HentaiName()

    for pattern in _EPISODE_PATTERNS:
        if match := pattern.search(selected_name):
            result.episode = int(match["episode"])
            break
    for marker, value in _PARTS.items():
        if marker in selected_name:
            result.part = value
            break
    if year_match := _YEAR_RE.search(searchable):
        result.release_year = int(year_match.group())
    if code_match := _PRODUCT_CODE_RE.search(searchable):
        result.product_code = re.sub(r"[-_ ]", "", code_match.group()).upper()

    brackets = re.findall(r"(?:\[|【)([^]】]+)(?:]|】)", selected_name)
    result.studio_candidates = [value.strip() for value in brackets if value.strip()]

    candidates = [_clean_title(selected_name), _clean_title(media_path.parent.name)]
    result.title_candidates = list(dict.fromkeys(value for value in candidates if value))
    return result
