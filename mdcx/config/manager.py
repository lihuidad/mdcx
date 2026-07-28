import json
import os
import os.path
import shutil
from pathlib import Path

from ..consts import CACHE_PATH, LOG_PATH, MARK_FILE, ROAMING_DATA_PATH
from .computed import Computed
from .models import Config
from .v1 import ConfigV1, load_v1


class ConfigManager:
    def __init__(self):
        ROAMING_DATA_PATH.mkdir(parents=True, exist_ok=True)
        CACHE_PATH.mkdir(parents=True, exist_ok=True)
        LOG_PATH.mkdir(parents=True, exist_ok=True)
        if not MARK_FILE.is_file():  # 标记文件不存在
            self.path = ROAMING_DATA_PATH / "config.json"  # MediaMetaX 独立默认配置
        else:
            self._path = Path(self.read_mark_file())
            self.data_folder, self.file = self._path.parent, self._path.name
        if not os.path.exists(self._path):  # 配置文件不存在, 写入默认值
            if self._path.suffix == ".ini":
                self.path = self._path.with_suffix(".json")
            self.reset()
        self.load()

    @property
    def path(self) -> Path:
        return self._path

    @path.setter
    def path(self, path: str | Path):
        p = Path(path)
        self.data_folder, self.file = p.parent, p.name
        self.write_mark_file(p)  # 更新标记文件路径
        self._path = p

    def load(self) -> list[str]:
        if self._path.suffix == ".ini":  # handle v1 config
            return self.handle_v1()
        try:
            d = json.loads(self._path.read_text(encoding="UTF-8"))
            errors = Config.update(d)
            self.config = Config.model_validate(d)
            self.computed = Computed(self.config)
            return errors
        except Exception as e:
            self.config = Config()
            self.computed = Computed(self.config)
            msg = f" 配置文件 {self._path} 验证失败. 错误信息: \n{str(e)}"
            return msg.splitlines()

    def handle_v1(self):
        v2path = self.path.with_suffix(".v2.json")
        v1path = self.path
        if os.path.exists(v2path):
            self.path = v2path
            return [f"[V1] {v1path} 是旧版配置文件, 对应的新版配置文件已存在, 改为加载新版配置: {v2path}"] + self.load()

        d, errors = load_v1(self.path)
        self.path = v2path
        errors = [
            f"[V1] {v1path} 是旧版配置文件, 将自动转换为新版配置并保存到 {v2path}",
            "[V1] 旧版配置文件不会被删除. 当保存配置时, 仅会写入新版配置文件, 后续会自动使用新版配置文件",
        ] + errors
        config_v1 = ConfigV1(**d)
        config_v1.init()
        self.config = config_v1.to_pydantic_model()
        self.computed = Computed(self.config)
        self.save()
        return errors

    def save(self):
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(self.config.model_dump_json(indent=2), encoding="UTF-8")

    def reset(self):
        """写入默认配置"""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(Config().model_dump_json(indent=2), encoding="UTF-8")

    def list_configs(self) -> list[str]:
        """列出配置文件夹中的所有配置文件名."""
        if not self._path.parent.exists():
            return []
        return [f.name for f in self._path.parent.iterdir() if f.suffix in (".json", ".ini")]

    def import_mdcx_config(self, source: str | Path) -> list[str]:
        """复制导入 MDCx 配置，永不直接读取后回写原文件。"""

        imported = copy_config_for_import(source, ROAMING_DATA_PATH)
        self.path = imported
        return self.load()

    @staticmethod
    def write_mark_file(path: str | Path):
        """写入 MARK_FILE"""
        if not os.path.exists(MARK_FILE):  # 标记文件不存在
            # 确保 MARK_FILE 所在目录存在
            mark_dir = os.path.dirname(MARK_FILE)
            if mark_dir:
                os.makedirs(mark_dir, exist_ok=True)
        with open(MARK_FILE, "w", encoding="UTF-8") as f:
            f.write(str(path))

    @staticmethod
    def read_mark_file() -> str:
        """读取 MARK_FILE"""
        with open(MARK_FILE, encoding="UTF-8") as f:
            return f.read().strip()


def copy_config_for_import(source: str | Path, destination_dir: str | Path) -> Path:
    source_path = Path(source).resolve()
    destination = Path(destination_dir).resolve()
    if source_path.suffix.casefold() not in {".json", ".ini"}:
        raise ValueError("仅支持导入 MDCx 的 .json 或 .ini 配置")
    if not source_path.is_file():
        raise FileNotFoundError(source_path)
    destination.mkdir(parents=True, exist_ok=True)
    base_name = f"imported-mdcx-{source_path.stem}"
    target = destination / f"{base_name}{source_path.suffix.casefold()}"
    counter = 1
    while target.exists():
        target = destination / f"{base_name}-{counter}{source_path.suffix.casefold()}"
        counter += 1
    shutil.copy2(source_path, target)
    return target


manager = ConfigManager()


def get_new_str(a: str, wanted=False):
    return a
