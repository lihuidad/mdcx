from enum import Enum, StrEnum


class FileMode(Enum):
    Default = 0
    Single = 1
    Again = 2


class MediaType(StrEnum):
    JAV_YOUMA = "JAV_YOUMA"
    JAV_WUMA = "JAV_WUMA"
    JAV_SUREN = "JAV_SUREN"
    FC2 = "FC2"
    HENTAI_ANIME = "HENTAI_ANIME"
    WESTERN_SCENE = "WESTERN_SCENE"
    WESTERN_MOVIE = "WESTERN_MOVIE"
    DOMESTIC = "DOMESTIC"
    UNKNOWN = "UNKNOWN"
