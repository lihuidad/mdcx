# MediaMetaX Windows 测试指南

## 项目定位

MediaMetaX 是基于 `sqzw-x/mdcx` 当前源码修改的独立 Windows 增强版，
并非从零重写。原有 GUI、Pydantic 配置、crawler、NFO、图片下载、日志、
代理、任务队列及 PyInstaller 打包流程继续保留。

原 MDCX 可继续负责现有 JAV 刮削；MediaMetaX 重点处理 STRM、里番、
欧美内容、复杂命名和多个媒体共用的公共目录。两者拥有不同配置标记文件、
默认配置目录、缓存目录、日志目录和可执行文件名，可以同时运行。

## 与原版 MDCX 的主要差异

| 项目 | 原版 MDCX | MediaMetaX |
|---|---|---|
| Windows 程序名 | `MDCx.exe` | `MediaMetaX.exe` |
| 默认配置 | 程序目录或 MDCx 标记文件 | `%APPDATA%\MediaMetaX` |
| 缓存和日志 | 跟随原配置数据目录 | `%LOCALAPPDATA%\MediaMetaX` |
| 便携模式 | 原 MDCX 方式 | EXE 旁放置 `MediaMetaX.portable` |
| STRM | 作为普通扩展名处理能力有限 | 读取 URL 真实文件名、解码、过滤广告、跳过 Hash |
| 媒体分流 | 以番号和少量路径关键词为主 | 多特征分类并返回类型、置信度和依据 |
| 欧美匹配 | 首个结果或相似度规则 | 厂牌、日期、演员、标题、集数综合评分 |
| 里番 | 主要依赖 `getchu/里番/裏番` 路径 | 支持話数、EP、OVA、前后篇、商品编号等 |
| 公共目录 | 简单图片名可能覆盖 | 自动切换为每个媒体独立的 sidecar 名称 |
| 安全预览 | 无独立报告 | 仅分析模式及 JSON/CSV 导出 |
| 导入 MDCX 配置 | 直接选择配置可能回写 | 复制到 MediaMetaX 后再加载 |

## 配置目录

默认模式：

```text
%APPDATA%\MediaMetaX\
├─ MediaMetaX.config
└─ config.json

%LOCALAPPDATA%\MediaMetaX\
├─ cache\
└─ logs\
```

便携模式：在 `MediaMetaX.exe` 同目录创建空文件 `MediaMetaX.portable`，
配置、缓存和日志会留在该目录。程序不会自动搜索或读取原 MDCX 配置。

## 构建方法

要求 Windows 10/11 和 Python 3.13.4 或更高版本。

```powershell
uv sync --dev
uv run ruff check .
uv run pytest -q
uv run build
```

Windows 构建入口仍为上游 `scripts/build.py`，使用 PyInstaller 单文件模式。
默认产物：

```text
dist\MediaMetaX.exe
```

构建脚本会写入 Windows PE 信息，包括产品名、文件说明、文件版本和原始文件名。

## 测试方法

全部不依赖外部网络的核心测试：

```powershell
uv run pytest -q --ignore=tests/test_video.py
```

STRM、分类、评分、公共目录、分析报告和日志安全测试：

```powershell
uv run pytest -q `
  tests/test_strm_parser.py `
  tests/test_media_classifier.py `
  tests/test_hentai_parser.py `
  tests/test_western_scoring.py `
  tests/test_shared_folder.py `
  tests/test_analysis_report.py `
  tests/test_log_privacy.py
```

视频元数据测试需要系统 PATH 中存在 `ffmpeg`：

```powershell
uv run pytest -q tests/test_video.py
```

## 安全行为

- `.strm` 不参与 oshash。
- 广告和说明 STRM 默认跳过，不删除、不改写。
- STRM 原文件不移动、不重命名、不修改内容。
- 公共目录中不输出可能覆盖其他媒体的通用图片名。
- 低于自动采用阈值的欧美候选不会自动写入 NFO。
- 仅分析模式禁止 NFO、图片、移动、重命名和删除操作。
- 日志统一隐藏 URL token、签名、认证参数、API Key、Bearer 和代理密码。

## 当前已知问题

- 当前测试机没有系统 `ffmpeg`，因此依赖它生成临时视频的 14 个测试无法执行；
  其他测试已通过。
- crawler 的在线结果会受网站可用性、地区限制、代理和用户 Token 影响；
  自动化测试使用本地虚拟数据，没有保存真实链接或密钥。
- MediaMetaX 第一阶段复用上游图标图稿，仅使用独立的
  `resources/Img/MediaMetaX.ico` 路径；后续可替换为专用视觉设计。
- 人工确认阶段当前通过分析报告和日志呈现候选，不包含完整的多候选可视化编辑器。

## 后续 Docker 化建议

本阶段没有创建 Dockerfile、Compose 或镜像。后续若需要 Docker 化，建议：

1. 保持 Windows 桌面版和无界面分析核心分层；
2. 复用 `analysis_report`、STRM parser、分类器和评分器；
3. 将 crawler 调用封装为明确的任务 API；
4. 配置、缓存、日志和媒体目录使用独立挂载；
5. Token 只通过环境变量或 secret 注入；
6. 继续保留原 MDCX，不把 Docker 版作为强制替代。

## 许可证与版权

MediaMetaX 保留仓库中的 GPL-3.0 `LICENSE`、原 MDCX 作者及上游项目说明。
发布修改版源码或可执行文件时，必须继续遵守 GPL-3.0，并明确说明本项目基于
`sqzw-x/mdcx` 修改。
