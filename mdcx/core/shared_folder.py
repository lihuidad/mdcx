from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from .strm_parser import MEDIA_EXTENSIONS, parse_strm


@dataclass(frozen=True, slots=True)
class SafeOutputPaths:
    nfo: Path
    poster: Path
    fanart: Path

    def all(self) -> tuple[Path, Path, Path]:
        return self.nfo, self.poster, self.fanart


def valid_media_files(folder: str | Path, extensions: Iterable[str] | None = None) -> list[Path]:
    directory = Path(folder)
    allowed = {ext.casefold() for ext in (extensions or (MEDIA_EXTENSIONS | {".strm"}))}
    result: list[Path] = []
    if not directory.is_dir():
        return result
    for path in directory.iterdir():
        if not path.is_file() or path.suffix.casefold() not in allowed:
            continue
        if path.suffix.casefold() == ".strm" and parse_strm(path).should_skip:
            continue
        result.append(path)
    return result


def is_shared_folder(
    media_path: str | Path,
    *,
    force_safe_mode: bool = False,
    extensions: Iterable[str] | None = None,
) -> bool:
    if force_safe_mode:
        return True
    path = Path(media_path)
    return len(valid_media_files(path.parent, extensions)) >= 2


def output_paths_for_media(
    media_path: str | Path,
    output_folder: str | Path | None = None,
    *,
    shared_folder: bool,
) -> SafeOutputPaths:
    media = Path(media_path)
    folder = Path(output_folder) if output_folder is not None else media.parent
    if shared_folder:
        stem = media.stem
        return SafeOutputPaths(
            nfo=folder / f"{stem}.nfo",
            poster=folder / f"{stem}-poster.jpg",
            fanart=folder / f"{stem}-fanart.jpg",
        )
    return SafeOutputPaths(
        nfo=folder / "movie.nfo",
        poster=folder / "poster.jpg",
        fanart=folder / "fanart.jpg",
    )


def conflicting_generic_outputs(folder: str | Path) -> list[Path]:
    directory = Path(folder)
    return [path for name in ("movie.nfo", "poster.jpg", "fanart.jpg") if (path := directory / name).exists()]
