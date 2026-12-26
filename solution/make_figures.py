# -*- coding: utf-8 -*-
"""生成课程设计报告与答辩所需插图（全部基于本程序真实运行结果）。"""
import json
import os
import sys

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")
sys.path.insert(0, HERE)
import platform_angle as pa  # noqa: E402

plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei"]
plt.rcParams["axes.unicode_minus"] = False


def rgb(im):
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)


def fig_pipeline():
    fig, ax = plt.subplots(figsize=(13.2, 5.0), dpi=180)
    ax.set_xlim(0, 100); ax.set_ylim(0, 46); ax.axis("off")
    steps = [
        ("① 图像来源", "海康工业相机\n打印图片 / 现场图"),
        ("② ROI 粗定位", "操作者框选\n平台/支架边缘区域\n（目标检测环节）"),
        ("③ 预处理", "屏蔽顶部 OSD\n灰度 · CLAHE\n高斯/双边去噪"),
        ("④ LSD 直线段", "亚像素线段检测\n长度≥14 px\n得大量短线段"),
        ("⑤ 共线连接", "方向差≤7°\n法向距≤9 px\n间隙≤75 px\n连成候选链"),
        ("⑥ 拟合与精化", "加权 TLS 拟合\n法向梯度峰值\n亚像素重拟合"),
        ("⑦ 角度输出", "α=atan2(-Δy,Δx)\n标注/CSV/界面\n旋转复测"),
    ]
    w, gap = 12.0, 1.67
    for i, (title, body) in enumerate(steps):
        x = 1.0 + i * (w + gap)
        box = FancyBboxPatch((x, 9), w, 27, boxstyle="round,pad=0.35,rounding_size=1.2",
                             linewidth=1.4, edgecolor="#1f4e79", facecolor="#eaf2fb")
        ax.add_patch(box)
        ax.text(x + w / 2, 32.0, title, ha="center", va="center", fontsize=11.5, fontweight="bold", color="#123b5d")
        ax.text(x + w / 2, 20.5, body, ha="center", va="center", fontsize=9.2, linespacing=1.45, color="#222222")
        if i < len(steps) - 1:
            ax.add_patch(FancyArrowPatch((x + w + 0.1, 22.5), (x + w + gap - 0.1, 22.5), arrowstyle="-|>",
                                         mutation_scale=13, linewidth=1.3, color="#1f4e79"))
    ax.text(50, 3.2, "全程经典图像处理：不含深度学习模型 / 无需训练数据 / 现场可解释、可调参",
            ha="center", va="center", fontsize=11, color="#8b0000")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig1_pipeline.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig_steps():
    name = "20261221_094540.jpg"
    cfg = json.load(open(os.path.join(HERE, "rois.json"), encoding="utf-8"))
    item = next(x for x in cfg["images"] if x["file"] == name)
    img = pa.imread_unicode(os.path.join(BASE, name))
    work = cv2.resize(img, (960, 540), interpolation=cv2.INTER_AREA)
    gray_enh, gray = pa.preprocess(work)
    segs = pa.detect_segments(gray_enh)
    rect = item["roi_960"]
    x1, y1, x2, y2 = [v * (img.shape[1] / 960.0) for v in rect]
    r = pa.measure(img, roi_poly=[[x1, y1], [x2, y1], [x2, y2], [x1, y2]])

    fig, axes = plt.subplots(2, 2, figsize=(12.5, 8.6), dpi=180)
    axes = axes.ravel()
    axes[0].imshow(rgb(work)); axes[0].set_title("(a) 原始图像（960×540 工作尺度）", fontsize=11)
    axes[1].imshow(gray_enh, cmap="gray"); axes[1].set_title("(b) 预处理：灰度 + CLAHE（顶部 OSD 区域不参与检测）", fontsize=11)
    vis_seg = work.copy()
    n_long = 0
    for s in segs:
        if s["L"] >= pa.SEG_MIN_LEN and s["y1"] > 54 and s["y2"] > 54:
            cv2.line(vis_seg, (int(s["x1"]), int(s["y1"])), (int(s["x2"]), int(s["y2"])), (255, 255, 0), 1, cv2.LINE_AA)
            n_long += 1
    axes[2].imshow(rgb(vis_seg)); axes[2].set_title("(c) LSD 原始线段：%d 条（长≥14px，含大量干扰）" % n_long, fontsize=11)
    vis = pa.draw_result(r["work"], r)
    axes[3].imshow(rgb(vis)); axes[3].set_title("(d) ROI + 共线连接 + 拟合精化：α = %+.2f°（内点 %d 段）" % (r["angle"], r["nseg"]), fontsize=11)
    for a in axes:
        a.axis("off")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig2_steps.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)
    # PPT 用双联图：(a) LSD 原始线段 (b) 最终结果
    figp, axp = plt.subplots(1, 2, figsize=(11.6, 3.45), dpi=180)
    axp[0].imshow(rgb(vis_seg)); axp[0].set_title("(a) LSD 原始线段：%d 条（含大量干扰）" % n_long, fontsize=12); axp[0].axis("off")
    axp[1].imshow(rgb(vis)); axp[1].set_title("(b) ROI + 共线连接 + 拟合精化：α = %+.2f°" % r["angle"], fontsize=12); axp[1].axis("off")
    figp.tight_layout()
    figp.savefig(os.path.join(FIG, "fig2_steps_ppt.png"), bbox_inches="tight", facecolor="white")
    plt.close(figp)
    return dict(raw_segments=len(segs), long_segments=n_long, base=r["angle"])


def fig_results_grid():
    cfg = json.load(open(os.path.join(HERE, "rois.json"), encoding="utf-8"))
    with open(os.path.join(RES, "results.csv"), encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    fig, axes = plt.subplots(4, 2, figsize=(12.6, 15.6), dpi=170)
    axes = axes.ravel()
    for i, r in enumerate(rows):
        im = pa.imread_unicode(os.path.join(RES, "annotated", "angle_" + r["file"]))
        im = cv2.resize(im, (960, 540), interpolation=cv2.INTER_AREA)
        axes[i].imshow(rgb(im))
        axes[i].set_title("%s  |  α = %+.2f°  |  %s" % (r["file"], float(r["angle_deg"]), r["target"]), fontsize=10.2)
        axes[i].axis("off")
    axes[7].axis("off")
    txt = ("测量结果（图像坐标系，逆时针为正）\n\n"
           "7 张现场图全部完成 ROI 粗定位 → 自动测角\n"
           "结果为：\n" + "\n".join("  %s：%+.2f°" % (r["file"][-10:-4], float(r["angle_deg"])) for r in rows) +
           "\n\n红：最终拟合直线  绿：参与拟合的共线段\n黄框：操作者框选的 ROI（粗定位）")
    axes[7].text(0.02, 0.94, txt, va="top", ha="left", fontsize=11.2, linespacing=1.75, color="#111111")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig3_results_grid.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig_rotation():
    with open(os.path.join(RES, "rotation_results.csv"), encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    names = sorted(set(r["file"] for r in rows))
    fig, axes = plt.subplots(1, 2, figsize=(13.0, 5.0), dpi=180)
    cmap = plt.get_cmap("tab10")
    for i, n in enumerate(names):
        rr = [r for r in rows if r["file"] == n and r["measured_deg"] != ""]
        th = [float(r["theta_deg"]) for r in rr]
        meas = [float(r["measured_deg"]) for r in rr]
        exp = [float(r["expected_deg"]) for r in rr]
        err = [float(r["error_deg"]) for r in rr]
        axes[0].plot(th, meas, "o-", color=cmap(i % 10), linewidth=1.3, markersize=3.5,
                     label=n[-10:-4] + " 实测")
        axes[0].plot(th, exp, "--", color=cmap(i % 10), linewidth=0.9, alpha=0.65)
        axes[1].plot(th, err, "s-", color=cmap(i % 10), linewidth=1.3, markersize=3.5, label=n[-10:-4])
    axes[0].set_xlabel("图像旋转角 θ / (°)"); axes[0].set_ylabel("测得边缘角 α / (°)")
    axes[0].set_title("(a) 实测角度（实线）与理论 α0+θ（虚线）", fontsize=11)
    axes[0].grid(alpha=0.3); axes[0].legend(fontsize=7.5, ncol=2, loc="upper left")
    axes[1].axhline(0, color="k", linewidth=0.8)
    axes[1].set_xlabel("图像旋转角 θ / (°)"); axes[1].set_ylabel("误差 e = α-α0-θ / (°)")
    axes[1].set_title("(b) 旋转复测误差（13 个旋转角 × 7 张图 = 91 次）", fontsize=11)
    axes[1].grid(alpha=0.3); axes[1].legend(fontsize=7.5, ncol=2, loc="upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "fig4_rotation.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    import csv
    os.makedirs(FIG, exist_ok=True)
    fig_pipeline()
    info = fig_steps()
    fig_results_grid()
    fig_rotation()
    print("figures saved:", FIG, info)
