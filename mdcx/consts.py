import os
import platform
import sys
from pathlib import Path

APP_NAME = "MediaMetaX"
APP_SLUG = "MediaMetaX"
LEGACY_APP_NAME = "MDCx"
LOCAL_VERSION = 220250909

os_name = platform.system()
mac_ver = platform.mac_ver()[0]
IS_WINDOWS = os_name == "Windows"
IS_MAC = os_name == "Darwin"
IS_DOCKER = os_name == "Linux" or os_name == "Java"

IS_NFC = True  # unicode NFC normalization
if IS_MAC and mac_ver:
    # 旧版本 mac 使用 NFD
    ver_list = mac_ver.split(".")
    if float(ver_list[0] + "." + ver_list[1]) < 10.12:
        IS_NFC = False

IS_PYINSTALLER = hasattr(sys, "frozen")


"""应用资源目录和独立用户数据目录。

``MAIN_PATH`` 仅用于定位随程序分发的资源。MediaMetaX 的配置、缓存和
日志不再默认写入 MDCx 的程序目录，避免两个程序互相覆盖。
"""
try:  # 从源代码运行时, 为 main.py 所在目录, 根据此文件路径确定, 若移动此文件需修改 i
    MAIN_PATH = Path(__file__).resolve()
    i = 2
    for _ in range(i):
        MAIN_PATH = MAIN_PATH.parent
except Exception:
    MAIN_PATH = Path(sys.path[0]).resolve()

if IS_PYINSTALLER:
    MAIN_PATH = Path(sys.executable).resolve().parent


def resolve_data_paths(
    *,
    system: str | None = None,
    executable_dir: Path | None = None,
    environ: dict[str, str] | None = None,
) -> tuple[Path, Path, bool]:
    """返回 roaming、local 数据目录以及便携模式状态，但不创建目录。"""

    current_system = system or platform.system()
    base = (executable_dir or MAIN_PATH).resolve()
    env = environ if environ is not None else os.environ
    portable = (base / "portable").is_file() or (base / f"{APP_NAME}.portable").is_file()
    if portable:
        return base, base, True
    if current_system == "Windows":
        home = Path(env.get("USERPROFILE", str(Path.home())))
        roaming = Path(env.get("APPDATA", str(home / "AppData" / "Roaming"))) / APP_SLUG
        local = Path(env.get("LOCALAPPDATA", str(home / "AppData" / "Local"))) / APP_SLUG
        return roaming, local, False
    data_home = Path(env.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))
    cache_home = Path(env.get("XDG_CACHE_HOME", str(Path.home() / ".cache")))
    return data_home / APP_SLUG, cache_home / APP_SLUG, False


ROAMING_DATA_PATH, LOCAL_DATA_PATH, IS_PORTABLE = resolve_data_paths()
MARK_FILE = ROAMING_DATA_PATH / f"{APP_NAME}.config"
CACHE_PATH = LOCAL_DATA_PATH / "cache"
LOG_PATH = LOCAL_DATA_PATH / "logs"
