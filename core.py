# -*- coding: utf-8 -*-
"""短视频工坊 ShortVideoForge 核心流水线（原创实现）。

流程：主题 -> 文案 -> 关键词 -> 素材 -> 配音 -> 字幕 -> 背景音乐 -> 合成竖屏短视频。
只用 Python 标准库 + 系统 ffmpeg；不跑本地视频生成模型，普通电脑可运行。
"""
import json
import os
import re
import shutil
import subprocess
import time
import urllib.request
import urllib.parse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VIDEO_EXTS = (".mp4", ".mov", ".mkv", ".webm", ".avi")
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")
WIDTH, HEIGHT = 1080, 1920


def slugify(text):
    s = re.sub(r"[^\w\u4e00-\u9fff]+", "-", text.strip()).strip("-")
    return (s[:40] or "video") + "-" + time.strftime("%H%M%S")


# ---------------- 文案 ----------------
def template_script(topic):
    """无 API Key 时的内置中文文案模板。"""
    return [
        f"今天聊聊{topic}。",
        "很多人第一次接触时，都会觉得无从下手。",
        "其实抓住关键，就能事半功倍。",
        "第一，先弄清楚它到底解决什么问题。",
        "第二，从最简单的一步开始动手。",
        "第三，坚持复盘，慢慢形成自己的方法。",
        f"这就是{topic}的入门思路，你学会了吗？",
    ]


def api_script(topic, base_url, api_key, model):
    """可选：OpenAI 兼容接口生成文案。Key 由用户自填，不写死在代码里。"""
    url = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "你是短视频文案作者。只输出文案正文，每句一行，共6到8句，口语化，适合配音。"},
            {"role": "user", "content": f"主题：{topic}"},
        ],
        "temperature": 0.8,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    text = data["choices"][0]["message"]["content"]
    lines = [ln.strip(" -*0123456789.、") for ln in text.splitlines() if ln.strip()]
    return lines or template_script(topic)


def make_script(topic, cfg, log):
    if cfg.get("api_key") and cfg.get("api_base") and cfg.get("api_model"):
        try:
            lines = api_script(topic, cfg["api_base"], cfg["api_key"], cfg["api_model"])
            log("文案：已用你配置的 API 生成")
            return lines
        except Exception as e:  # noqa
            log(f"文案：API 调用失败（{e}），改用内置模板")
    else:
        log("文案：未配置 API，使用内置模板（免费）")
    return template_script(topic)


def extract_keywords(topic, lines):
    words = re.findall(r"[\u4e00-\u9fff]{2,6}|[A-Za-z]{3,}", topic + " " + " ".join(lines))
    seen, out = set(), []
    for w in words:
        if w not in seen:
            seen.add(w)
            out.append(w)
    return out[:5] or [topic]


# ---------------- 素材 ----------------
def local_materials(folder):
    if not folder or not os.path.isdir(folder):
        return []
    files = []
    for name in sorted(os.listdir(folder)):
        p = os.path.join(folder, name)
        if os.path.isfile(p) and name.lower().endswith(VIDEO_EXTS + IMAGE_EXTS):
            files.append(p)
    return files


def pexels_materials(keywords, api_key, dest_dir, count, log):
    """可选：用用户自己的 Pexels Key 下载竖屏素材。"""
    got = []
    for kw in keywords:
        if len(got) >= count:
            break
        q = urllib.parse.urlencode({"query": kw, "orientation": "portrait", "per_page": 5})
        req = urllib.request.Request(
            f"https://api.pexels.com/videos/search?{q}",
            headers={"Authorization": api_key},
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as e:  # noqa
            log(f"素材：Pexels 查询失败（{e}）")
            break
        for video in data.get("videos", []):
            if len(got) >= count:
                break
            files = sorted(video.get("video_files", []), key=lambda f: f.get("width") or 0)
            pick = next((f for f in files if (f.get("width") or 0) >= 720), files[-1] if files else None)
            if not pick:
                continue
            dest = os.path.join(dest_dir, f"pexels-{video['id']}.mp4")
            try:
                urllib.request.urlretrieve(pick["link"], dest)
                got.append(dest)
            except Exception as e:  # noqa
                log(f"素材：下载失败（{e}）")
    if got:
        log(f"素材：已从 Pexels 下载 {len(got)} 段")
    return got


# ---------------- 配音 / 字幕 ----------------
def make_tts(lines, voice, dest, log):
    """可选 edge-tts 配音；未安装时降级为无配音。"""
    exe = shutil.which("edge-tts")
    if not exe:
        log("配音：未安装 edge-tts，本条为无配音（pip install edge-tts 后可用）")
        return None
    text = " ".join(lines)
    cmd = [exe, "--voice", voice or "zh-CN-XiaoxiaoNeural", "--text", text, "--write-media", dest]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode == 0 and os.path.isfile(dest):
        log("配音：edge-tts 生成完成")
        return dest
    log("配音：edge-tts 生成失败，本条为无配音")
    return None


def probe_duration(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path],
        capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except Exception:
        return None


def _ts(sec):
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s % 1) * 1000):03d}"


def make_srt(lines, total_seconds, dest):
    per = total_seconds / max(len(lines), 1)
    with open(dest, "w", encoding="utf-8") as f:
        for i, line in enumerate(lines):
            f.write(f"{i + 1}\n{_ts(i * per)} --> {_ts((i + 1) * per)}\n{line}\n\n")
    return dest


# ---------------- 合成 ----------------
def compose(topic, cfg, log=print):
    if not shutil.which("ffmpeg"):
        raise RuntimeError("未找到 ffmpeg，请先安装 ffmpeg 并加入 PATH")
    slug = slugify(topic)
    work = os.path.join(BASE_DIR, "outputs", slug)
    os.makedirs(work, exist_ok=True)

    lines = make_script(topic, cfg, log)
    keywords = extract_keywords(topic, lines)
    log(f"关键词：{', '.join(keywords)}")
    with open(os.path.join(work, "script.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    materials = local_materials(cfg.get("materials_dir") or os.path.join(BASE_DIR, "materials"))
    if materials:
        log(f"素材：使用本地素材 {len(materials)} 个")
    elif cfg.get("pexels_key"):
        materials = pexels_materials(keywords, cfg["pexels_key"], work, len(lines), log)
    if not materials:
        log("素材：无本地素材且未配置 Pexels，将使用纯色动态背景")

    voice_path = None
    if cfg.get("use_tts", True):
        voice_path = make_tts(lines, cfg.get("voice"), os.path.join(work, "voice.mp3"), log)
    seg = float(cfg.get("segment_seconds") or 3)
    total = seg * len(lines)
    if voice_path:
        dur = probe_duration(voice_path)
        if dur:
            total = dur
            seg = total / len(lines)
    srt = make_srt(lines, total, os.path.join(work, "subtitles.srt"))
    log("字幕：已生成 subtitles.srt")

    # 组装 ffmpeg 输入：每句一段画面
    inputs, filters = [], []
    n = len(lines)
    for i in range(n):
        if materials:
            src = materials[i % len(materials)]
            if src.lower().endswith(IMAGE_EXTS):
                inputs += ["-loop", "1", "-t", f"{seg:.3f}", "-i", src]
            else:
                inputs += ["-stream_loop", "-1", "-t", f"{seg:.3f}", "-i", src]
        else:
            inputs += ["-f", "lavfi", "-t", f"{seg:.3f}",
                       "-i", f"gradients=s={WIDTH}x{HEIGHT}:r=30:c0=0x1a2a6c:c1=0xb21f1f:c2=0xfdbb2d"]
        filters.append(
            f"[{i}:v]scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
            f"crop={WIDTH}:{HEIGHT},fps=30,format=yuv420p[v{i}]")
    filters.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[vout]")

    audio_idx = n
    maps = ["-map", "[vout]"]
    bgm = cfg.get("bgm_path") or ""
    has_bgm = bool(bgm and os.path.isfile(bgm))
    if voice_path:
        inputs += ["-i", voice_path]
    if has_bgm:
        inputs += ["-stream_loop", "-1", "-i", bgm]
    if voice_path and has_bgm:
        filters.append(f"[{audio_idx}:a]volume=1.0[va];[{audio_idx + 1}:a]volume=0.15[ba];"
                       "[va][ba]amix=inputs=2:duration=first[aout]")
        maps += ["-map", "[aout]"]
        log("音乐：已混入背景音乐（音量15%）")
    elif voice_path:
        maps += ["-map", f"{audio_idx}:a"]
    elif has_bgm:
        filters.append(f"[{audio_idx}:a]volume=0.5[aout]")
        maps += ["-map", "[aout]"]
        log("音乐：已加入背景音乐")
    else:
        inputs += ["-f", "lavfi", "-t", f"{total:.3f}", "-i", "anullsrc=r=44100:cl=stereo"]
        maps += ["-map", f"{audio_idx}:a"]

    out = os.path.join(work, "video.mp4")

    def run(burn_subs):
        flt = list(filters)
        vmap = "[vout]"
        if burn_subs:
            esc = srt.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
            flt.append(f"[vout]subtitles='{esc}':force_style='FontSize=20,PrimaryColour=&HFFFFFF&,"
                       "OutlineColour=&H80000000&,BorderStyle=1,Outline=2,Alignment=2,MarginV=60'[vsub]")
            vmap = "[vsub]"
        cmd = ["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(flt),
               "-map", vmap, *maps[2:], "-t", f"{total:.3f}",
               "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
               "-c:a", "aac", "-shortest", out]
        return subprocess.run(cmd, capture_output=True, text=True)

    r = run(burn_subs=True)
    if r.returncode == 0 and os.path.isfile(out):
        log("字幕：已烧录到画面")
    else:
        r = run(burn_subs=False)
        if r.returncode != 0:
            raise RuntimeError("ffmpeg 合成失败：" + (r.stderr or "")[-500:])
        log("字幕：烧录失败（可能缺字体），已保留外挂 subtitles.srt")
    log(f"完成：{out}")
    return {"topic": topic, "dir": work, "video": out, "script": lines, "keywords": keywords}


def batch(topics, cfg, log=print):
    results = []
    for topic in topics:
        topic = topic.strip()
        if not topic:
            continue
        log(f"=== 主题：{topic} ===")
        try:
            results.append(compose(topic, cfg, log))
        except Exception as e:  # noqa
            log(f"失败：{e}")
            results.append({"topic": topic, "error": str(e)})
    return results
