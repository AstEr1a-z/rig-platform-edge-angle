# -*- coding: utf-8 -*-
"""
钻机抽芯平台作业平台 —— 支架/台面边缘角度测量核心算法
================================================================
流程：
  1. 读取图像（兼容中文路径），统一缩放到工作宽度 960 px；
  2. 预处理：屏蔽顶部 OSD 字符、灰度化、高斯去噪、限制对比度自适应均衡（CLAHE）；
  3. 直线段检测：OpenCV LSD（Line Segment Detector），得到大量短线段；
  4. 目标区域约束（ROI，粗定位；也支持全图自动模式）；
  5. 共线线段连接：角度差 + 法向距离 + 沿直线方向间隙三项判据，
     把断开的短线段连成“链”，并迭代加权总体最小二乘拟合；
  6. 对候选链按 总长度/跨度/边缘支持度 评分，选最优；
  7. 输出拟合直线、两端点、角度（相对水平线，逆时针为正，单位度）。

角度定义（图像坐标系 x 向右、y 向下，换算为数学坐标系 y 向上）：
    alpha = atan2(-(y2-y1), x2-x1) ，归一化到 (-90°, 90°]。
    图像逆时针旋转 theta 后，alpha 增加 theta（模 180°）。
"""
import argparse
import json
import math
import os
import sys

import cv2
import numpy as np

WORK_WIDTH = 960
OSD_MASK_H = 0.10          # 顶部 10% 为编号/时间戳 OSD，不参与检测
SEG_MIN_LEN = 14.0         # LSD 线段最短长度（工作像素）
ANGLE_TOL = 7.0            # 共线判定：方向角差（度）
DIST_TOL = 9.0             # 共线判定：端点到拟合线最大允许法向距离（px）
GAP_TOL = 75.0             # 共线链：相邻线段沿直线方向最大间隙（px）
MIN_CHAIN_LEN = 28.0       # 候选链最小总长度（px）


def imread_unicode(path):
    data = np.fromfile(path, dtype=np.uint8)
    img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(path)
    return img


def imwrite_unicode(path, img, quality=92):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    ext = os.path.splitext(path)[1].lower()
    params = [cv2.IMWRITE_JPEG_QUALITY, quality] if ext in (".jpg", ".jpeg") else []
    ok, buf = cv2.imencode(ext or ".jpg", img, params)
    if not ok:
        raise RuntimeError("imencode failed: %s" % path)
    buf.tofile(path)


def preprocess(img, use_clahe=True):
    """返回 灰度增强图 (用于 LSD)、原始灰度图。"""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    g = cv2.GaussianBlur(gray, (5, 5), 1.0)
    if use_clahe:
        g = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(g)
        g = cv2.GaussianBlur(g, (3, 3), 0.8)
    return g, gray


def detect_segments(gray_enh):
    lsd = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD)
    res = lsd.detect(gray_enh)[0]
    segs = []
    if res is None:
        return segs
    for l in res[:, 0]:
        x1, y1, x2, y2 = map(float, l)
        L = math.hypot(x2 - x1, y2 - y1)
        segs.append(dict(x1=x1, y1=y1, x2=x2, y2=y2, L=L))
    return segs


def _line_angle(dx, dy):
    """数学坐标（y 向上）下方向角，范围 (-90, 90]。"""
    a = math.degrees(math.atan2(-dy, dx))
    if a > 90:
        a -= 180
    if a <= -90:
        a += 180
    return a


def _seg_dir(s):
    dx, dy = s["x2"] - s["x1"], s["y2"] - s["y1"]
    L = math.hypot(dx, dy) or 1.0
    return dx / L, dy / L


def _angdiff(a, b):
    d = abs(a - b) % 180.0
    return min(d, 180.0 - d)


def _fit(segs):
    pts = []
    for s in segs:
        pts.extend([(s["x1"], s["y1"]), (s["x2"], s["y2"])])
    pts = np.array(pts, dtype=np.float32)
    vx, vy, x0, y0 = cv2.fitLine(pts, cv2.DIST_L2, 0, 0.01, 0.01).ravel()
    vx, vy = float(vx), float(vy)
    if vx < 0:  # 统一方向：x 分量向右
        vx, vy = -vx, -vy
    return float(x0), float(y0), vx, vy


def _perp_dist(px, py, x0, y0, vx, vy):
    return abs(-(px - x0) * vy + (py - y0) * vx)


def _project(s, x0, y0, vx, vy):
    t1 = (s["x1"] - x0) * vx + (s["y1"] - y0) * vy
    t2 = (s["x2"] - x0) * vx + (s["y2"] - y0) * vy
    return (min(t1, t2), max(t1, t2))


def _chain_from(seed_line, segs, gap=GAP_TOL):
    """围绕给定直线，找与之共线且沿方向连通的线段，返回 (inliers, tmin, tmax)。"""
    x0, y0, vx, vy = seed_line
    a0 = _line_angle(vx, vy)
    cand = []
    for s in segs:
        sa = _line_angle(s["x2"] - s["x1"], s["y2"] - s["y1"])
        if _angdiff(sa, a0) > ANGLE_TOL:
            continue
        if s["L"] < SEG_MIN_LEN * 0.6:
            continue
        d1 = _perp_dist(s["x1"], s["y1"], x0, y0, vx, vy)
        d2 = _perp_dist(s["x2"], s["y2"], x0, y0, vx, vy)
        dm = _perp_dist((s["x1"] + s["x2"]) / 2, (s["y1"] + s["y2"]) / 2, x0, y0, vx, vy)
        if max(d1, d2, dm) > DIST_TOL:
            continue
        t1, t2 = _project(s, x0, y0, vx, vy)
        cand.append((t1, t2, s))
    if not cand:
        return [], 0.0, 0.0
    cand.sort(key=lambda z: z[0])
    # 按间隙分段，取总长度最大的段
    chains, cur = [], [cand[0]]
    for c in cand[1:]:
        if c[0] - cur[-1][1] > gap:
            chains.append(cur)
            cur = [c]
        else:
            cur.append(c)
    chains.append(cur)
    best = max(chains, key=lambda ch: sum(z[2]["L"] for z in ch))
    tmin = min(z[0] for z in best)
    tmax = max(z[1] for z in best)
    return [z[2] for z in best], tmin, tmax


def chain_candidates(segs, roi_poly=None, auto=False, work_h=540):
    """从所有线段生成共线链候选。roi_poly 为 960 工作坐标系多边形 Nx2。"""
    H, W = int(work_h), WORK_WIDTH
    segs = [s for s in segs if s["L"] >= SEG_MIN_LEN and s["y1"] > H * OSD_MASK_H and s["y2"] > H * OSD_MASK_H]
    if roi_poly is not None:
        poly = np.array(roi_poly, dtype=np.float32)
        inside = []
        for s in segs:
            mx, my = (s["x1"] + s["x2"]) / 2, (s["y1"] + s["y2"]) / 2
            if cv2.pointPolygonTest(poly, (float(mx), float(my)), False) >= 0:
                inside.append(s)
        segs = inside
    elif not auto:
        # 未给 ROI 且非自动模式：默认取图像下半部（作业平台先验）
        segs = [s for s in segs if ((s["y1"] + s["y2"]) / 2) > H * 0.45]
    if len(segs) < 1:
        return []
    out = []
    seen = []
    for seed in sorted(segs, key=lambda s: -s["L"]):
        x0, y0 = (seed["x1"] + seed["x2"]) / 2, (seed["y1"] + seed["y2"]) / 2
        vx, vy = _seg_dir(seed)
        line = (x0, y0, vx, vy)
        inl, tmin, tmax = _chain_from(line, segs)
        if len(inl) < 1:
            continue
        for _ in range(3):
            if not inl:
                break
            line = _fit(inl)
            inl2, tmin, tmax = _chain_from(line, segs)
            if len(inl2) < 1:
                break
            inl = inl2
        x0, y0, vx, vy = line
        ang = _line_angle(vx, vy)
        tot = sum(s["L"] for s in inl)
        span = max(tmax - tmin, 1e-6)
        # 去重：角度、法向位置、跨度中心均接近则视为同一候选
        rho = -vy * x0 + vx * y0  # 法向（-vy, vx）上的截距
        mid = (tmin + tmax) / 2
        mx, my = x0 + mid * vx, y0 + mid * vy
        dup = False
        for c in out:
            if _angdiff(c["ang"], ang) < 1.0 and abs(c["rho"] - rho) < 4.0 and abs(c["mx"] - mx) < 30:
                dup = True
                if tot > c["total_len"]:
                    c.update(dict(ang=ang, rho=rho, total_len=tot, span=span, nseg=len(inl),
                                  p1=(x0 + tmin * vx, y0 + tmin * vy), p2=(x0 + tmax * vx, y0 + tmax * vy),
                                  mx=mx, my=my, inliers=inl, tmin=tmin, tmax=tmax, line=line))
                break
        if dup:
            continue
        if tot < MIN_CHAIN_LEN or span < 20:
            continue
        out.append(dict(ang=ang, rho=rho, total_len=tot, span=span, nseg=len(inl),
                        p1=(x0 + tmin * vx, y0 + tmin * vy), p2=(x0 + tmax * vx, y0 + tmax * vy),
                        mx=mx, my=my, inliers=inl, tmin=tmin, tmax=tmax, line=line))
    out.sort(key=lambda c: -(c["total_len"] + 0.5 * c["span"]))
    return out


def refine_by_gradient(gray, cand, half_window=4.5, step=0.5, sample_step=1.5, residual_tol=1.2):
    """沿粗拟合线做法向梯度最大值搜索，再用 TLS + 残差剔除重新拟合（亚像素级）。
    返回 (x0,y0,vx,vy)，若有效点太少则返回原直线。"""
    x0, y0, vx, vy = cand["line"]
    tmin, tmax = cand["tmin"], cand["tmax"]
    nx, ny = -vy, vx
    g = cv2.GaussianBlur(gray, (3, 3), 0.7).astype(np.float32)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    H, W = gray.shape[:2]
    pts = []
    if tmax - tmin < 5:
        return (x0, y0, vx, vy)
    for t in np.arange(tmin, tmax + 1e-6, sample_step):
        best_mag, best_s = -1.0, 0.0
        for s in np.arange(-half_window, half_window + 1e-6, step):
            x = x0 + t * vx + s * nx
            y = y0 + t * vy + s * ny
            xi, yi = int(round(x)), int(round(y))
            if not (2 <= xi < W - 2 and 2 <= yi < H - 2):
                continue
            # 法向梯度（亚像素线性插值太复杂，这里取最近像素）
            mag = abs(gx[yi, xi] * nx + gy[yi, xi] * ny)
            if mag > best_mag:
                best_mag, best_s = mag, s
        if best_mag < 8.0:
            continue
        pts.append((x0 + t * vx + best_s * nx, y0 + t * vy + best_s * ny))
    if len(pts) < 8:
        return (x0, y0, vx, vy)
    pts = np.array(pts, dtype=np.float32)
    for _ in range(3):
        vx2, vy2, x2, y2 = cv2.fitLine(pts, cv2.DIST_L2, 0, 0.01, 0.01).ravel()
        if vx2 < 0:
            vx2, vy2 = -vx2, -vy2
        res = -(pts[:, 0] - x2) * vy2 + (pts[:, 1] - y2) * vx2
        keep = np.abs(res) < residual_tol
        if keep.sum() < 8:
            break
        pts = pts[keep]
    vx2, vy2, x2, y2 = cv2.fitLine(pts, cv2.DIST_L2, 0, 0.01, 0.01).ravel()
    if vx2 < 0:
        vx2, vy2 = -vx2, -vy2
    return (float(x2), float(y2), float(vx2), float(vy2))


def support_score(gray_enh, cand, n=80):
    """沿候选线采样：Canny 边缘命中率 + 两侧对比度（0~1 支持度，仅作诊断）。"""
    x0, y0, vx, vy = cand["line"]
    tmin, tmax = cand["tmin"], cand["tmax"]
    ed = cv2.Canny(gray_enh, 40, 120)
    ed = cv2.dilate(ed, np.ones((3, 3), np.uint8))
    hit = 0
    for i in range(n):
        t = tmin + (tmax - tmin) * i / max(n - 1, 1)
        x = int(round(x0 + t * vx)); y = int(round(y0 + t * vy))
        if 0 <= x < ed.shape[1] and 0 <= y < ed.shape[0] and ed[y, x] > 0:
            hit += 1
    return hit / n


def measure(img_bgr, roi_poly=None, auto=False, use_clahe=True, refine=True):
    """输入 BGR 原图；返回结果 dict。
    roi_poly: 原图坐标下的多边形点列表 [[x,y],...] 或 None。
    """
    H0, W0 = img_bgr.shape[:2]
    scale = WORK_WIDTH / float(W0)
    work = cv2.resize(img_bgr, (WORK_WIDTH, int(round(H0 * scale))), interpolation=cv2.INTER_AREA)
    gray_enh, gray = preprocess(work, use_clahe=use_clahe)
    segs = detect_segments(gray_enh)
    rp = None
    if roi_poly is not None:
        rp = [(float(x) * scale, float(y) * scale) for x, y in roi_poly]
    cands = chain_candidates(segs, roi_poly=rp, auto=auto, work_h=work.shape[0])
    if not cands:
        return dict(ok=False, reason="no candidate", roi=rp, scale=scale, work=work)
    # 评分：总长度 + 0.5 跨度（ROI 紧时已足够；自动模式追加先验）
    def score(c):
        s = c["total_len"] + 0.5 * c["span"]
        if auto:
            # 自动模式先验：偏下、靠近水平、长
            yfrac = c["my"] / work.shape[0]
            s *= (1.0 if yfrac > 0.58 else 0.45)
            if abs(c["ang"]) > 25:
                s *= 0.3
        return s
    cands.sort(key=lambda c: -score(c))
    best = dict(cands[0])
    # 亚像素梯度精化：沿法向搜索梯度峰值并 TLS 重拟合
    if refine:
        x0r, y0r, vxr, vyr = refine_by_gradient(gray, best)
        best["line"] = (x0r, y0r, vxr, vyr)
        best["ang"] = _line_angle(vxr, vyr)
        tvals = []
        for s in best["inliers"]:
            tvals.extend(_project(s, x0r, y0r, vxr, vyr))
        if tvals:
            best["tmin"], best["tmax"] = min(tvals), max(tvals)
            best["p1"] = (x0r + best["tmin"] * vxr, y0r + best["tmin"] * vyr)
            best["p2"] = (x0r + best["tmax"] * vxr, y0r + best["tmax"] * vyr)
            best["span"] = best["tmax"] - best["tmin"]
    best["support"] = support_score(gray_enh, best)
    best["score"] = score(best)
    best["all"] = cands
    best["work"] = work
    best["roi"] = rp
    best["scale"] = scale
    best["ok"] = True
    # 换算回原图坐标
    inv = 1.0 / scale
    best["p1_orig"] = (best["p1"][0] * inv, best["p1"][1] * inv)
    best["p2_orig"] = (best["p2"][0] * inv, best["p2"][1] * inv)
    best["angle"] = best["ang"]
    return best


# --------------------------- 绘制 ---------------------------
def draw_result(work_img, res, title=None):
    """在 960 工作图上绘制：ROI、全部候选（灰）、入选边缘（绿/红）、角度弧。"""
    im = work_img.copy()
    if res.get("roi") is not None:
        pts = np.array(res["roi"], dtype=np.int32).reshape(-1, 1, 2)
        cv2.polylines(im, [pts], True, (0, 200, 255), 1, cv2.LINE_AA)
    if not res.get("ok"):
        return im
    for c in res.get("all", [])[1:8]:
        p1, p2 = c["p1"], c["p2"]
        cv2.line(im, (int(p1[0]), int(p1[1])), (int(p2[0]), int(p2[1])), (160, 160, 160), 1, cv2.LINE_AA)
    p1, p2 = res["p1"], res["p2"]
    cv2.line(im, (int(p1[0]), int(p1[1])), (int(p2[0]), int(p2[1])), (0, 0, 255), 2, cv2.LINE_AA)
    for p in res.get("inliers", []):
        cv2.line(im, (int(p["x1"]), int(p["y1"])), (int(p["x2"]), int(p["y2"])), (0, 255, 0), 1, cv2.LINE_AA)
    # 端点
    for p in (p1, p2):
        cv2.circle(im, (int(p[0]), int(p[1])), 4, (255, 0, 255), -1, cv2.LINE_AA)
    # 角度弧 + 水平虚线参考
    mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
    cv2.line(im, (int(mx) - 60, int(my)), (int(mx) + 60, int(my)), (255, 255, 0), 1, cv2.LINE_AA)
    a1 = math.atan2(-(p2[1] - p1[1]), p2[0] - p1[0])
    a2 = 0.0
    rad = 46
    cv2.ellipse(im, (int(mx), int(my)), (rad, rad), 0, -math.degrees(a1) if a1 > 0 else 0,
                -math.degrees(min(a1, a2)) if a1 > 0 else -math.degrees(a1), (0, 165, 255), 2, cv2.LINE_AA)
    label = "angle = %.2f deg" % res["angle"]
    (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)
    x0 = int(max(5, min(mx - tw / 2, im.shape[1] - tw - 10)))
    y0 = int(max(th + 8, min(my - 52, im.shape[0] - 8)))
    cv2.rectangle(im, (x0 - 4, y0 - th - 6), (x0 + tw + 4, y0 + 6), (255, 255, 255), -1)
    cv2.putText(im, label, (x0, y0), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2, cv2.LINE_AA)
    if title:
        cv2.putText(im, title, (10, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (0, 255, 255), 2, cv2.LINE_AA)
    return im


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="钻机平台边缘角度测量")
    ap.add_argument("image")
    ap.add_argument("--roi", nargs=4, type=float, metavar=("X1", "Y1", "X2", "Y2"),
                    help="目标区域矩形（原始图像像素）")
    ap.add_argument("--auto", action="store_true", help="无 ROI 全图自动候选")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    img = imread_unicode(a.image)
    roi = None
    if a.roi:
        x1, y1, x2, y2 = a.roi
        roi = [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]
    r = measure(img, roi_poly=roi, auto=a.auto)
    if not r["ok"]:
        print("FAILED:", r["reason"]); sys.exit(1)
    print("angle = %.3f deg | span = %.1f px | inliers = %d | support = %.2f" %
          (r["angle"], r["span"], r["nseg"], r["support"]))
    if a.out:
        out = draw_result(r["work"], r)
        imwrite_unicode(a.out, out)
