<p align="center"><img src="banner.png" alt="短视频工坊 ShortVideoForge" width="100%"></p>

<p align="center">
<img src="https://img.shields.io/badge/免费-零费用路径-brightgreen" alt="免费">
<img src="https://img.shields.io/badge/平台-Windows%20%7C%20macOS%20%7C%20Linux-blue" alt="平台">
<img src="https://img.shields.io/badge/输出-1080%C3%971920竖屏-orange" alt="竖屏">
<img src="https://img.shields.io/badge/许可证-MIT-purple" alt="MIT">
</p>

<p align="center">原创的 AI 短视频流水线小工具：输入一个主题，自动生成竖屏短视频。步骤式中文界面，本地运行。</p>

## ✨ 功能

| 环节 | 说明 |
|---|---|
| 文案 | 内置中文模板免费可用，也可接 OpenAI 兼容 API |
| 素材 | 本地素材优先，可选 Pexels 自动下载竖屏素材 |
| 配音 | edge-tts 免费配音，未装时自动降级 |
| 字幕 | 自动生成 SRT 并尝试烧录到画面 |
| 背景音乐 | 本地 mp3 混音 |
| 合成 | ffmpeg 输出 1080×1920 竖屏成片，支持多主题批量生成 |

> 原创声明：本项目为独立原创实现，未复制任何现有项目的代码、文案或界面；
> 仅借鉴「主题到成片」的通用流水线理念。

## 界面截图

![短视频工坊界面](screenshot.png)

## 快速开始

1. 安装 [ffmpeg](https://ffmpeg.org/) 并加入系统 PATH（合成视频必需）。
2. Windows 双击 `run.bat`，或命令行运行 `python app.py`。
3. 浏览器打开 http://127.0.0.1:8765 ，按 1→4 步填写后点「开始生成短视频」。
4. 成片在 `outputs/` 文件夹，每条含 `video.mp4`、`script.txt`、`subtitles.srt`。

## 配置要求

- Python 3.10+（只用标准库，界面与流水线零框架依赖）。
- ffmpeg（必需）。
- 电脑配置要求低：不跑本地视频生成模型，普通 CPU 即可合成；
  RTX 3060 6GB 这类显卡完全够用，甚至没有独显也能跑。
- 可选配音：`pip install edge-tts`（见 requirements.txt）；未安装时自动降级为无配音并提示。

## 免费路径（零费用可用）

- 文案：不填 API 时使用内置中文模板。
- 素材：把自己的视频/图片放进 `materials/` 文件夹优先使用；
  没有素材时自动生成纯色动态背景。
- 配音：edge-tts 免费（需联网）。
- 字幕：自动生成 SRT 并尝试烧录到画面，烧录失败时保留外挂字幕文件。
- 背景音乐：填本地 mp3 路径即可混音。

## 可选 API（费用自理）

- 文案模型：支持 OpenAI 兼容接口（自填 base_url / key / model，
  如 DeepSeek、Kimi、通义等）。Key 只在本次运行内存中使用，不写死、不落盘。
  调用产生的费用由使用者自己的账号承担。
- 素材：可填自己的 [Pexels](https://www.pexels.com/api/) API Key（免费申请）
  自动下载竖屏素材；素材版权遵循 Pexels 条款。
- 参考配置见 `config.example.json`。

## 批量生成

第 1 步主题框每行写一个主题，点生成后逐个出片。

## 打赏，谢谢！

如果这个小工具对你有帮助，欢迎打赏支持，谢谢！

| 支付宝 | 微信支付 |
| --- | --- |
| ![支付宝收款码](alipay-qr.jpg) | ![微信收款码](wechat-qr.png) |

## 许可证

MIT，见 LICENSE。
