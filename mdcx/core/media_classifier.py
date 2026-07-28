from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from ..manual import ManualConfig
from ..models.enums import MediaType
from ..number import is_suren, is_uncensored

_DATE_RE = re.compile(r"(?<!\d)(?:20)?\d{2}[-_.]\d{2}[-_.]\d{2}(?!\d)")
_JAV_NUMBER_RE = re.compile(r"(?<![A-Z0-9])(?:[A-Z]{2,}|[A-Z]+\d+[A-Z]*)[-_ ]?\d{2,}(?!\d)", re.IGNORECASE)
_HENTAI_EPISODE_RE = re.compile(
    r"(?:第\s*0*(?P<cn>\d+)\s*[話话]|(?<![A-Z])EP(?:ISODE)?[ ._-]*0*(?P<ep>\d+)|"
    r"OVA[ ._-]*0*(?P<ova>\d+)|上巻|下巻|前編|後編)",
    re.IGNORECASE,
)
_HENTAI_PATH_TOKENS = ("里番", "裏番", "HENTAI", "ANIME", "OVA", "GETCHU")
_DOMESTIC_RE = re.compile(r"(?<![A-Z])(?:MD[A-Z-]*\d{4,}|MKY-[A-Z]+-\d{3,})", re.IGNORECASE)


@dataclass(slots=True)
class ClassificationResult:
    media_type: MediaType
    confidence: float
    matched_features: list[str] = field(default_factory=list)
    rejected_features: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return {
            "media_type": self.media_type.value,
            "confidence": self.confidence,
            "matched_features": self.matched_features,
            "rejected_features": self.rejected_features,
        }


def _normalized(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.casefold())


def _western_studio(filename: str) -> str | None:
    first_token = re.split(r"[.\s_-]+", Path(filename).stem, maxsplit=1)[0]
    normalized = _normalized(first_token)
    for alias, canonical in ManualConfig.OUMEI_NAME.items():
        if normalized in {_normalized(alias), _normalized(canonical)}:
            return canonical
    return None


def classify_media(path: str | Path, *, filename: str | None = None) -> ClassificationResult:
    media_path = Path(path)
    selected_name = filename or media_path.name
    searchable = f"{media_path.parent} {selected_name}"
    upper = searchable.upper()

    if re.search(r"(?<![A-Z0-9])FC2(?:[-_ ]?PPV)?[-_ ]?\d{5,}", upper):
        return ClassificationResult(MediaType.FC2, 0.99, ["检测到 FC2 番号"])

    hentai_features: list[str] = []
    path_tokens = [token for token in _HENTAI_PATH_TOKENS if token in upper]
    if path_tokens:
        hentai_features.append(f"检测到里番路径特征: {', '.join(path_tokens)}")
    if episode_match := _HENTAI_EPISODE_RE.search(selected_name):
        hentai_features.append(f"检测到动画分集特征: {episode_match.group(0)}")
    if re.search(r"(?:RJ|DLID)\d{5,}", upper):
        hentai_features.append("检测到 Getchu/DLsite 商品编号")
    if len(hentai_features) >= 2 or (path_tokens and episode_match):
        confidence = min(0.98, 0.62 + 0.14 * len(hentai_features))
        return ClassificationResult(MediaType.HENTAI_ANIME, confidence, hentai_features)

    studio = _western_studio(selected_name)
    western_features: list[str] = []
    if studio:
        western_features.append(f"检测到欧美厂牌 {studio}")
    if _DATE_RE.search(selected_name):
        western_features.append("检测到欧美场景日期格式")
    if re.search(r"(?:XXX|1080P|2160P|WEB[-_. ]?DL|X26[45])", upper):
        western_features.append("检测到欧美发布命名噪声")
    if studio and len(western_features) >= 2:
        confidence = min(0.98, 0.68 + 0.1 * len(western_features))
        return ClassificationResult(MediaType.WESTERN_SCENE, confidence, western_features)

    if _DOMESTIC_RE.search(upper):
        return ClassificationResult(MediaType.DOMESTIC, 0.9, ["检测到国产作品编号"])

    number_match = _JAV_NUMBER_RE.search(Path(selected_name).stem)
    if number_match:
        number = number_match.group(0).replace("_", "-").replace(" ", "-")
        if is_suren(number):
            return ClassificationResult(MediaType.JAV_SUREN, 0.9, [f"检测到素人番号 {number}"])
        if is_uncensored(number):
            return ClassificationResult(MediaType.JAV_WUMA, 0.86, [f"检测到无码番号 {number}"])
        return ClassificationResult(MediaType.JAV_YOUMA, 0.84, [f"检测到普通 JAV 番号 {number}"])

    rejected = []
    if len(hentai_features) == 1:
        rejected.append("里番特征不足，未自动分流")
    if studio and not _DATE_RE.search(selected_name):
        rejected.append("检测到欧美厂牌但缺少日期等辅助特征")
    return ClassificationResult(MediaType.UNKNOWN, 0.2, [], rejected)
