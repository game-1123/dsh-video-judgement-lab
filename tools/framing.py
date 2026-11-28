#!/usr/bin/env python3
"""按载体排抽帧时刻（TRIAGE:39 的口径）。

三档（`--profile`）：
  talk    口播：整片 3–6 帧，`min(6, ceil(dur/120) + 3)`；
  text    画面字：1 帧/秒，单次上限 30 帧（TRIAGE 的上界）；
  action  动作/转场：0.5–1 帧/秒，另在每个切点两侧 ±0.2 s 各 1 帧。

返回的时刻统一落在 `1.0 .. dur-2` 之间（片尾两秒躲二维码），去重后升序。
输出只有时刻列表，不写文件；谁用谁去抽帧。
"""
import math
import re
import subprocess


def _clamp(times, dur):
    # 短片没有 1 s 头 + 2 s 尾的余量，否则所有时刻会被夹到同一个点
    if dur <= 6:
        lo, hi = 0.1, max(0.2, dur - 0.15)
    else:
        lo, hi = 1.0, max(1.0, dur - 2)
    out = []
    for t in times:
        t = min(max(t, lo), hi)
        if all(abs(t - p) > 0.05 for p in out):
            out.append(t)
    return sorted(out)


def _span(dur):
    return (0.1, max(0.2, dur - 0.15)) if dur <= 6 else (1.0, max(1.0, dur - 2))


def _spread(dur, n):
    lo, hi = _span(dur)
    return [lo + (hi - lo) * i / (n - 1) for i in range(n)] if n > 1 else [(lo + hi) / 2]


def talk(dur, cap=6):
    n = max(3, min(cap, math.ceil(dur / 120) + 3))
    return _spread(dur, n)


def text(dur, cap=30, fps=1.0):
    n = min(cap, max(6, int(round(dur * fps))))
    return _spread(dur, n)


def _scene_cuts(src, threshold=0.4, max_cuts=40):
    """用 ffmpeg 的 scene 分数找切点（秒）。失败就返回空，不阻塞抽帧。"""
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(src), "-filter_complex",
         f"select='gt(scene,{threshold})',metadata=print", "-f", "null", "-"],
        capture_output=True, text=True)
    cuts = []
    for line in (p.stderr or "").splitlines():
        m = re.search(r"pts_time:([0-9.]+)", line)
        if m:
            cuts.append(float(m.group(1)))
        if len(cuts) >= max_cuts:
            break
    return cuts


def action(dur, src=None, fps=1.0, cap=30):
    """切点优先：先放切点两侧的帧，剩下的预算再用均匀帧填，总数硬封顶 `cap`。"""
    cut_times = []
    if src is not None:
        for c in _scene_cuts(src):
            cut_times += [c - 0.2, c + 0.2]
    cut_times = _clamp(cut_times, dur)
    if len(cut_times) >= cap:
        return cut_times[:cap]              # 切点多得放不下：只留前 cap 个，不靠叠加破界
    n = min(cap - len(cut_times), max(6, int(round(dur * fps))))
    uniform = _spread(dur, n)
    return _clamp(cut_times + uniform, dur)[:cap]


def plan(dur, profile, src=None):
    if profile == "talk":
        return _clamp(talk(dur), dur)
    if profile == "text":
        return _clamp(text(dur), dur)
    if profile == "action":
        return action(dur, src)
    raise ValueError(f"未知 profile: {profile}")
