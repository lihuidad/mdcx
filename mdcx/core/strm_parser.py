from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path, PurePosixPath
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit, urlunsplit

MEDIA_EXTENSIONS = {
    ".3gp",
    ".avi",
    ".flv",
    ".m2ts",
    ".m4v",
    ".mkv",
    ".mov",
    ".mp4",
    ".mpeg",
    ".mpg",
    ".rm",
    ".rmvb",
    ".ts",
    ".vob",
    ".webm",
    ".wmv",
}

_QUERY_FILENAME_KEYS = {
    "file",
    "filename",
    "media",
    "name",
    "path",
    "play",
    "source",
    "src",
    "url",
}
_SENSITIVE_QUERY_KEYS = {
    "access_token",
    "api_key",
    "apikey",
    "auth",
    "authorization",
    "key",
    "password",
    "secret",
    "sign",
    "signature",
    "token",
}
_AD_KEYWORDS = {
    "广告",
    "公告",
    "备用网址",
    "最新地址",
    "官网",
    "试看",
    "预览",
    "宣传",
    "扫码",
    "二维码",
    "加入群",
    "客服",
    "防失联",
    "下载APP",
    "推广",
    "片头",
    "片尾",
    "说明",
}
_AD_LATIN_TOKENS = {
    "AD",
    "ADVERTISEMENT",
    "PREVIEW",
    "PROMO",
    "README",
    "SAMPLE",
    "TRAILER",
}
_URL_RE = re.compile(r"(?P<url>(?:https?|ftp)://[^\s\"'<>]+)", re.IGNORECASE)


@dataclass(slots=True)
class StrmAnalysis:
    path: Path
    local_filename: str
    parent_name: str
    first_content: str | None = None
    url: str | None = None
    safe_url: str | None = None
    decoded_url_path: str | None = None
    url_media_filename: str | None = None
    selected_filename: str = ""
    selected_source: str = "local_filename"
    is_advertisement: bool = False
    skip_reason: str | None = None
    matched_advertisement_features: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def should_skip(self) -> bool:
        return self.is_advertisement

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["path"] = str(self.path)
        data["should_skip"] = self.should_skip
        return data


def sanitize_url(url: str) -> str:
    """隐藏 URL 查询参数中的凭据，避免日志泄漏。"""

    try:
        parts = urlsplit(url)
        safe_query = []
        for key, value in parse_qsl(parts.query, keep_blank_values=True):
            safe_query.append((key, "***" if key.casefold() in _SENSITIVE_QUERY_KEYS else value))
        return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(safe_query), parts.fragment))
    except ValueError:
        return "<invalid-url>"


def is_hash_eligible(path: str | Path) -> bool:
    """STRM 是文本指针，不能参与 oshash 或其他真实视频 Hash。"""

    return Path(path).suffix.casefold() != ".strm"


def _read_first_nonblank(path: Path) -> tuple[str | None, list[str]]:
    errors: list[str] = []
    for encoding in ("utf-8-sig", "utf-16", "gb18030"):
        try:
            with path.open("r", encoding=encoding) as stream:
                for line in stream:
                    value = line.strip()
                    if value:
                        return value, errors
            return None, errors
        except UnicodeError:
            continue
        except OSError as exc:
            errors.append(f"STRM 读取失败: {exc}")
            return None, errors
    errors.append("STRM 编码无法识别")
    return None, errors


def _find_url(content: str | None) -> str | None:
    if not content:
        return None
    match = _URL_RE.search(content)
    if match:
        return match.group("url")
    value = content.strip()
    return value if "://" in value else None


def _basename_from_value(value: str) -> str | None:
    decoded = unquote(value).strip().strip("\"'")
    if "://" in decoded:
        nested = urlsplit(decoded)
        decoded = unquote(nested.path)
    normalized = decoded.replace("\\", "/")
    name = PurePosixPath(normalized).name
    if not name:
        return None
    return name if Path(name).suffix.casefold() in MEDIA_EXTENSIONS else None


def _url_media_filename(url: str) -> tuple[str | None, str]:
    parts = urlsplit(url)
    decoded_path = unquote(parts.path)
    query_items = parse_qsl(parts.query, keep_blank_values=True)

    for key, value in query_items:
        if key.casefold() in _QUERY_FILENAME_KEYS:
            filename = _basename_from_value(value)
            if filename:
                return filename, decoded_path

    path_filename = _basename_from_value(decoded_path)
    if path_filename:
        return path_filename, decoded_path

    for _, value in query_items:
        filename = _basename_from_value(value)
        if filename:
            return filename, decoded_path
    return None, decoded_path


def detect_advertisement(*names: str | None) -> list[str]:
    matched: list[str] = []
    text = " ".join(name for name in names if name)
    folded = text.casefold()
    for keyword in sorted(_AD_KEYWORDS):
        if keyword.casefold() in folded:
            matched.append(keyword)
    latin_tokens = {token.upper() for token in re.findall(r"[A-Za-z]+", text)}
    matched.extend(sorted(latin_tokens & _AD_LATIN_TOKENS))
    return matched


def parse_strm(path: str | Path) -> StrmAnalysis:
    strm_path = Path(path)
    result = StrmAnalysis(
        path=strm_path,
        local_filename=strm_path.name,
        parent_name=strm_path.parent.name,
        selected_filename=strm_path.name,
    )
    if strm_path.suffix.casefold() != ".strm":
        result.errors.append("文件扩展名不是 .strm")
        return result

    result.first_content, result.errors = _read_first_nonblank(strm_path)
    result.url = _find_url(result.first_content)
    if result.url:
        result.safe_url = sanitize_url(result.url)
        try:
            result.url_media_filename, result.decoded_url_path = _url_media_filename(result.url)
        except ValueError as exc:
            result.errors.append(f"STRM URL 解析失败: {exc}")
    if result.url_media_filename:
        result.selected_filename = result.url_media_filename
        result.selected_source = "url_media_filename"

    result.matched_advertisement_features = detect_advertisement(
        result.local_filename,
        result.url_media_filename,
    )
    if result.matched_advertisement_features:
        result.is_advertisement = True
        features = "、".join(result.matched_advertisement_features)
        result.skip_reason = f"疑似广告/说明文件: {features}"
    return result
