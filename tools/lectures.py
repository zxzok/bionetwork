#!/usr/bin/env python3
"""Publish the lecture video series (课程视频) to the site.

    .venv/bin/python tools/lectures.py            # scan, encode new episodes, upload, write the manifest
    .venv/bin/python tools/lectures.py --no-upload

Source: ../课程视频/<series>/课堂版/NN_<title>_课堂版.mp4 (the classroom edition replaced the public one on 2026-11-17),
with NN_<title>.vtt/.txt/.jpg beside it, 分集大纲.md (episode table) and 讲稿/epNN.md ("本集要点").
Each episode is re-encoded for streaming (720p H.264, faststart) into video/lectures_web/ and uploaded as an
asset of the GitHub release RELEASE_TAG; small files (captions, transcript, poster) go to site/lectures/ and are
served by the site itself. Episodes listed in the outline but not yet rendered appear as "制作中".
Writes content/lectures.json, which build.py turns into courses.html.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT.parent / "课程视频"
WEB = ROOT / "video" / "lectures_web" / "classroom"
EDITION, SUFFIX = "课堂版", "_课堂版"  # the site serves the classroom edition (footage licensed)
SMALL = ROOT / "site" / "lectures"
MANIFEST = ROOT / "content" / "lectures.json"
REPO = "zxzok/bionetwork"
RELEASE_TAG = "lecture-videos"
URL = f"https://github.com/{REPO}/releases/download/{RELEASE_TAG}/"

SERIES = [
    {"n": 1, "dir": "绪论", "title": "绪论", "en": "Introduction",
     "dek": "什么是网络，生物医学为什么需要网络：从蚂蚁、神经元到疾病和药物，看见系统背后的连接。",
     "topics": ["network-basics"]},
    {"n": 2, "dir": "图论", "title": "图论基础", "en": "Graph theory",
     "dek": "从哥尼斯堡七桥出发，学会用图描述网络：邻接矩阵、路径与连通、度、距离与聚集。",
     "topics": ["network-basics", "network-metrics"]},
    {"n": 3, "dir": "网络模型", "title": "网络模型", "en": "Network models",
     "dek": "随机网络、小世界与无标度：用模型回答“真实网络的这些数字正常吗”。",
     "topics": ["network-metrics", "network-models", "robustness"]},
    {"n": 4, "dir": "社团发现", "title": "社团发现", "en": "Community detection",
     "dek": "弱关系、社团与模块度：从社会网络到蛋白质复合物和脑功能网络。",
     "topics": ["community-structure"]},
    {"n": 5, "dir": "传播", "title": "网络上的传播", "en": "Spreading on networks",
     "dek": "从黑死病到新冠：SI、SIS、SIR 模型，枢纽为何先被感染、阈值为何消失，以及疫苗应该先给谁。",
     "topics": ["spreading", "robustness"]},
    {"n": 6, "dir": "网络控制", "title": "网络控制", "en": "Network control",
     "dek": "能不能只推动少数几个节点，就把整张网络带到想要的状态：可控性、驱动节点与生物医学中的控制。",
     "topics": ["controllability"]},
    {"n": 7, "dir": "脑网络构建与分析", "title": "脑网络构建与分析", "en": "Building and analysing brain networks",
     "dek": "从定义节点和边开始构建脑网络：脑图谱、结构/功能/有效连接、阈值、高阶网络，以及小世界、模块、枢纽与疾病中的脑网络。",
     "topics": ["brain-connectome", "dynamic-brain-networks"]},
    {"n": 8, "dir": "脑影像数据与脑网络实践", "title": "脑影像数据与脑网络实践", "en": "Brain imaging data in practice",
     "dek": "从扫描仪到连接矩阵：BOLD 信号与 GLM、预处理与头动、DICOM/NIfTI/BIDS、fMRIPrep 与 nilearn，以及组间比较和分类中的统计陷阱。",
     "topics": ["fmri-data-practice", "brain-connectome"]},
    {"n": 9, "dir": "精神卫生的症状网络分析", "title": "精神卫生的症状网络分析", "en": "Symptom networks in mental health",
     "dek": "把精神障碍看成症状之间相互作用的网络：网络理论、EBICglasso 与 Ising 模型、中心性与稳健性检验、研究案例与争议。",
     "topics": ["symptom-networks"]},
    {"n": 10, "dir": "基因调控网络推断", "title": "基因调控网络推断", "en": "Gene regulatory network inference",
     "dek": "从表达数据推断“谁调控谁”：共表达与 WGCNA、互信息与 GENIE3、布尔网络与微分方程、单细胞方法，以及怎样评价推断结果。",
     "topics": ["gene-network-inference", "molecular-networks"]},
]


def outline(d):
    """Episode rows of 分集大纲.md: {ep: {title, ppt, content}}."""
    rows = {}
    f = SRC / d / "分集大纲.md"
    if not f.exists():
        return rows
    for line in f.read_text(encoding="utf-8").splitlines():
        p = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(p) >= 3 and p[0].isdigit() and not re.match(r"^\d+:\d+$", p[1]):
            rows.setdefault(int(p[0]), {"title": p[1], "ppt": p[2], "content": p[3] if len(p) > 3 else ""})
    return rows


def keypoints(d, ep):
    f = SRC / d / "讲稿" / f"ep{ep:02d}.md"
    if not f.exists():
        return ""
    m = re.search(r"本集要点[：:]\s*(.+)", f.read_text(encoding="utf-8"))
    return m.group(1).strip() if m else ""


def duration(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    try:
        return round(float(r.stdout.strip()), 1)
    except ValueError:
        return None


def encode(src, out):
    """Classroom renders are already 1080p H.264 at ~1 Mbit/s: copy the streams, moving the index to the front for streaming."""
    if out.exists() and out.stat().st_mtime >= src.stat().st_mtime:
        return
    tmp = out.with_suffix(".part.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-map", "0:v:0", "-map", "0:a:0", "-c", "copy",
                    "-movflags", "+faststart", str(tmp)], check=True)
    tmp.rename(out)


def poster(src, out):
    """A 640-wide still: the render's own .jpg if there is one, otherwise a frame 20 s in."""
    jpg = src.with_suffix(".jpg")
    base = jpg if jpg.exists() else src
    if out.exists() and out.stat().st_mtime >= base.stat().st_mtime:
        return
    seek = [] if jpg.exists() else ["-ss", "20"]
    subprocess.run(["ffmpeg", "-y", "-v", "error", *seek, "-i", str(base), "-frames:v", "1", "-vf", "scale=640:-2", "-q:v", "4", str(out)], check=True)


def released():
    r = subprocess.run(["gh", "release", "view", RELEASE_TAG, "-R", REPO, "--json", "assets"], capture_output=True, text=True)
    if r.returncode:
        subprocess.run(["gh", "release", "create", RELEASE_TAG, "-R", REPO, "--title", "课程视频",
                        "--notes", "《生物医学网络科学》网站“课程视频”栏目的视频文件。"], check=True)
        return {}
    return {a["name"]: a["size"] for a in json.loads(r.stdout)["assets"]}


def main():
    upload = "--no-upload" not in sys.argv
    WEB.mkdir(parents=True, exist_ok=True)
    SMALL.mkdir(parents=True, exist_ok=True)
    have = released() if upload else {}
    old = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    old_eps = {e["id"]: e for s in old.get("series", []) for e in s["episodes"]}
    series = []
    for s in SERIES:
        rows = outline(s["dir"])
        files = {int(m.group(1)): p for p in sorted((SRC / s["dir"] / EDITION).glob(f"[0-9][0-9]_*{SUFFIX}.mp4"))
                 if (m := re.match(r"(\d\d)_", p.name)) and p.with_suffix(".vtt").exists()}
        eps = []
        for ep in sorted(set(rows) | set(files)):
            eid = f"L{s['n']}-{ep:02d}"
            row = rows.get(ep, {})
            src = files.get(ep)
            title = src.stem.split("_", 1)[1].removesuffix(SUFFIX) if src else row.get("title", "")
            e = {"id": eid, "ep": ep, "title": title, "full_title": row.get("title", title), "ppt": row.get("ppt", ""),
                 "content": row.get("content", ""), "points": keypoints(s["dir"], ep), "ready": False}
            if src:
                web = WEB / f"{eid}.mp4"
                print(f"{eid} {title}: encoding", flush=True)
                encode(src, web)
                for ext in ("vtt", "txt"):
                    (SMALL / f"{eid}.{ext}").write_bytes(src.with_suffix(f".{ext}").read_bytes())
                poster(src, SMALL / f"{eid}.jpg")
                size = web.stat().st_size
                if upload and have.get(web.name) != size:
                    print(f"{eid}: uploading {size / 1e6:.0f} MB", flush=True)
                    subprocess.run(["gh", "release", "upload", RELEASE_TAG, str(web), "-R", REPO, "--clobber"], check=True)
                    have[web.name] = size
                if have.get(web.name) == size or (not upload and old_eps.get(eid, {}).get("ready")):
                    e.update(ready=True, duration=duration(web), size=size, src=URL + web.name)
            eps.append(e)
        series.append({k: s[k] for k in ("n", "title", "en", "dek", "topics")} | {"episodes": eps})
        print(f"第{s['n']}课 {s['title']}: {sum(e['ready'] for e in eps)}/{len(eps)} ready", flush=True)
    MANIFEST.write_text(json.dumps({"release": URL, "series": series}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", MANIFEST.relative_to(ROOT))


if __name__ == "__main__":
    main()
