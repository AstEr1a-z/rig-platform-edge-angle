# -*- coding: utf-8 -*-
"""批量实验：7 张现场图的角度测量 + 旋转鲁棒性试验。
运行：python run_experiments.py
输出：solution/results/ 下的 CSV、JSON、标注图。
"""
import csv
import json
import math
import os
import re
import sys
import time

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
RESULTS = os.path.join(HERE, "results")
sys.path.insert(0, HERE)
import platform_angle as pa  # noqa: E402

ROTATIONS = [-30, -25, -20, -15, -10, -5, 0, 5, 10, 15, 20, 25, 30]
ROT_FIG_IMAGES = ["20261218_144915.jpg", "20261221_094540.jpg", "20261221_094845.jpg"]
ROT_FIG_ANGLES = [-20, 20]


def norm_angle(a):
    while a > 90:
        a -= 180
    while a <= -90:
        a += 180
    return a


def fmt_ts(name):
    m = re.match(r"(\d{4})(\d{2})(\d{2})_(\d{2})(\d{2})(\d{2})", name)
    if not m:
        return name
    return "%s-%s-%s %s:%s:%s" % m.groups()


def main():
    os.makedirs(os.path.join(RESULTS, "annotated"), exist_ok=True)
    os.makedirs(os.path.join(RESULTS, "rotation"), exist_ok=True)
    cfg = json.load(open(os.path.join(HERE, "rois.json"), encoding="utf-8"))
    rows = []
    base = {}
    print("=" * 78)
    print("一、7 张现场图角度测量（ROI 粗定位 + LSD 共线连接 + 梯度精化）")
    print("=" * 78)
    for i, item in enumerate(cfg["images"], 1):
        name = item["file"]
        im = pa.imread_unicode(os.path.join(BASE, name))
        H, W = im.shape[:2]
        s = W / 960.0
        x1, y1, x2, y2 = [v * s for v in item["roi_960"]]
        roi = [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]
        t0 = time.time()
        r = pa.measure(im, roi_poly=roi)
        dt = time.time() - t0
        if not r["ok"]:
            print(name, "FAILED", r["reason"])
            continue
        # 标注图保存到原分辨率
        vis = pa.draw_result(r["work"], r, title="")
        vis_full = cv2.resize(vis, (W, H), interpolation=cv2.INTER_CUBIC)
        pa.imwrite_unicode(os.path.join(RESULTS, "annotated", "angle_" + name), vis_full)
        p1, p2 = r["p1_orig"], r["p2_orig"]
        span_orig = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        base[name] = r["angle"]
        row = dict(no=i, file=name, captured=fmt_ts(name), target=item["target"],
                   angle_deg=round(r["angle"], 2),
                   span_px_work=round(r["span"], 1), span_px_orig=round(span_orig, 1),
                   n_inlier_segments=r["nseg"], support=round(r["support"], 2),
                   roi_960="%d,%d,%d,%d" % tuple(item["roi_960"]),
                   roi_orig="%d,%d,%d,%d" % (round(x1), round(y1), round(x2), round(y2)),
                   p1_orig="%.1f,%.1f" % (p1[0], p1[1]),
                   p2_orig="%.1f,%.1f" % (p2[0], p2[1]),
                   time_s=round(dt, 2))
        rows.append(row)
        print("%d. %-24s 角度=%+6.2f°  跨度=%5.1f px(原图)  内点段=%2d  支持度=%.2f 耗时=%.2fs" %
              (i, name, r["angle"], span_orig, r["nseg"], r["support"], dt))
    fieldnames = ["no", "file", "captured", "target", "angle_deg", "span_px_work", "span_px_orig",
                  "n_inlier_segments", "support", "roi_960", "roi_orig", "p1_orig", "p2_orig", "time_s"]
    with open(os.path.join(RESULTS, "results.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    print()
    print("=" * 78)
    print("二、旋转鲁棒性试验：将原图绕中心旋转 θ，ROI 随图变换，比较 α 与 α0+θ")
    print("=" * 78)
    rot_rows = []
    stats = {}
    for item in cfg["images"]:
        name = item["file"]
        im = pa.imread_unicode(os.path.join(BASE, name))
        H, W = im.shape[:2]
        s = W / 960.0
        x1, y1, x2, y2 = [v * s for v in item["roi_960"]]
        roi = [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]
        errs = []
        for th in ROTATIONS:
            M = cv2.getRotationMatrix2D((W / 2.0, H / 2.0), th, 1.0)
            rot = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
            pts = cv2.transform(np.array(roi, np.float32).reshape(-1, 1, 2), M).reshape(-1, 2).tolist()
            r = pa.measure(rot, roi_poly=pts)
            if not r["ok"]:
                rot_rows.append(dict(file=name, theta_deg=th, measured_deg="", expected_deg=round(norm_angle(base[name] + th), 2),
                                     error_deg="", span_px_work="", n_inlier_segments=""))
                continue
            expected = norm_angle(base[name] + th)
            err = norm_angle(r["angle"] - expected)
            errs.append(abs(err))
            rot_rows.append(dict(file=name, theta_deg=th, measured_deg=round(r["angle"], 2),
                                 expected_deg=round(expected, 2), error_deg=round(err, 2),
                                 span_px_work=round(r["span"], 1), n_inlier_segments=r["nseg"]))
            if name in ROT_FIG_IMAGES and th in ROT_FIG_ANGLES:
                vis = pa.draw_result(r["work"], r, title="")
                vis_full = cv2.resize(vis, (W, H), interpolation=cv2.INTER_CUBIC)
                tag = "plus" if th > 0 else "minus"
                pa.imwrite_unicode(os.path.join(RESULTS, "rotation", "%s_rot_%s%d.jpg" % (name[:-4], tag, abs(th))), vis_full)
        if errs:
            stats[name] = dict(base_angle_deg=round(base[name], 2), n=len(errs),
                               mae_deg=round(sum(errs) / len(errs), 3), max_abs_err_deg=round(max(errs), 3))
            print("%-24s 基准=%+6.2f°  MAE=%.2f°  Max|e|=%.2f° (%d 个旋转角)" %
                  (name, base[name], stats[name]["mae_deg"], stats[name]["max_abs_err_deg"], len(errs)))
    with open(os.path.join(RESULTS, "rotation_results.csv"), "w", newline="", encoding="utf-8-sig") as f:
        fn = ["file", "theta_deg", "measured_deg", "expected_deg", "error_deg", "span_px_work", "n_inlier_segments"]
        w = csv.DictWriter(f, fieldnames=fn)
        w.writeheader()
        w.writerows(rot_rows)
    allerr = [abs(float(r["error_deg"])) for r in rot_rows if r["error_deg"] != ""]
    summary = dict(rotation_angles_deg=ROTATIONS, per_image=stats,
                   overall=dict(n_tests=len(allerr), mae_deg=round(sum(allerr) / max(len(allerr), 1), 3),
                                max_abs_err_deg=round(max(allerr), 3)))
    json.dump(summary, open(os.path.join(RESULTS, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("-" * 78)
    print("全部 %d 次旋转试验：MAE=%.2f°，最大误差=%.2f°" %
          (len(allerr), summary["overall"]["mae_deg"], summary["overall"]["max_abs_err_deg"]))
    print("结果已保存至:", RESULTS)


if __name__ == "__main__":
    main()
