# -*- coding: utf-8 -*-
"""
钻机抽芯平台作业平台边缘角度测量 —— 桌面演示工具（Tkinter）
================================================================
功能：
  · 打开打印图片的翻拍/老师给的任意图片；
  · 海康威视工业相机（MVS Python SDK）实时预览 + 冻结采集；
  · 普通 USB / 笔记本摄像头后备；
  · 鼠标在图上框选“平台支架/台面边缘”的粗定位 ROI，自动完成 LSD 共线连接、
    梯度精化、直线拟合与角度计算；
  · 一键旋转 ±5°/±15°、复位，验证旋转鲁棒性（ROI 随图变换）；
  · 保存标注图、导出测量记录 CSV。
运行：  python measure_app.py
"""
import csv
import os
import sys
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import cv2
import numpy as np
from PIL import Image, ImageTk

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import platform_angle as pa  # noqa: E402
from hik_camera import HikCamera, UsbCamera  # noqa: E402

BASE = os.path.dirname(HERE)
OUT_ROOT = os.path.join(HERE, "results", "gui")
WORK_W, WORK_H = 960, 540
CANVAS_H = 720          # 画布最大高度：同时容纳 16:9（上下留黑边）和 4:3 相机画面


class AngleApp:
    def __init__(self, root):
        self.root = root
        root.title("钻机抽芯平台 · 作业平台边缘角度测量 v1.0（经典图像处理，无深度学习）")
        root.geometry("1360x860")
        root.configure(bg="#f3f4f6")

        # ---------------- 状态 ----------------
        self.base_img = None          # 原始图像（BGR）
        self.img = None               # 当前图像（可能旋转）
        self.base_roi = None          # 原图坐标系的多边形
        self.roi = None
        self.base_angle = None
        self.rotate_total = 0.0
        self.res = None
        self.photo = None
        self.canvas_img = None
        self.base_label = "未加载"
        self.camera = None
        self.previewing = False
        self.live_frame = None
        self._drag_start = None
        self.records = []
        self.auto_after = None
        self.disp_oy = (CANVAS_H - WORK_H) // 2
        self.disp_h = WORK_H

        self._build_ui()
        self._show_hint("步骤：① 打开图片 / 打开相机并冻结 → ② 按住鼠标左键在平台边缘周围拖一个矩形 ROI → ③ 自动测角；可用旋转按钮或换图复测。")

    # ---------------- UI ----------------
    def _build_ui(self):
        main = tk.Frame(self.root, bg="#f3f4f6")
        main.pack(fill="both", expand=True, padx=10, pady=8)

        left = tk.Frame(main, bg="#f3f4f6")
        left.pack(side="left", fill="both")
        self.canvas = tk.Canvas(left, width=WORK_W, height=CANVAS_H, bg="#111827", highlightthickness=1,
                                highlightbackground="#9ca3af", cursor="crosshair")
        self.canvas.pack()
        self.canvas.bind("<ButtonPress-1>", self._on_mouse_down)
        self.canvas.bind("<B1-Motion>", self._on_mouse_move)
        self.canvas.bind("<ButtonRelease-1>", self._on_mouse_up)
        self.canvas_img = self.canvas.create_image(0, 0, anchor="nw")
        self.hint_var = tk.StringVar()
        tk.Label(left, textvariable=self.hint_var, bg="#f3f4f6", fg="#374151", font=("Microsoft YaHei", 10),
                 justify="left", wraplength=960).pack(anchor="w", pady=(6, 0))

        right = tk.Frame(main, bg="#f3f4f6", width=345)
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))

        # 结果卡片
        card = tk.Frame(right, bg="#ffffff", highlightbackground="#d1d5db", highlightthickness=1)
        card.pack(fill="x")
        tk.Label(card, text="测量结果（图像坐标系）", bg="#ffffff", fg="#111827", font=("Microsoft YaHei", 10, "bold")).pack(anchor="w", padx=10, pady=(8, 0))
        self.angle_var = tk.StringVar(value="—")
        tk.Label(card, textvariable=self.angle_var, bg="#ffffff", fg="#b91c1c",
                 font=("Microsoft YaHei", 26, "bold")).pack(anchor="w", padx=10)
        self.detail_var = tk.StringVar(value="尚未测量")
        tk.Label(card, textvariable=self.detail_var, bg="#ffffff", fg="#374151", font=("Microsoft YaHei", 9),
                 justify="left", wraplength=320).pack(anchor="w", padx=10, pady=(0, 9))

        # 文件 / 相机
        grp = tk.LabelFrame(right, text=" 1. 图像来源 ", bg="#f3f4f6", font=("Microsoft YaHei", 10, "bold"))
        grp.pack(fill="x", pady=(8, 4))
        row = tk.Frame(grp, bg="#f3f4f6"); row.pack(fill="x", padx=6, pady=4)
        tk.Button(row, text="打开图片…", command=self.open_image_dialog, width=13).pack(side="left", padx=2)
        tk.Button(row, text="海康相机", command=lambda: self.open_camera(True), width=11).pack(side="left", padx=2)
        tk.Button(row, text="USB 相机", command=lambda: self.open_camera(False), width=11).pack(side="left", padx=2)
        row2 = tk.Frame(grp, bg="#f3f4f6"); row2.pack(fill="x", padx=6, pady=(0, 5))
        tk.Button(row2, text="冻结当前帧（拍照）", command=self.freeze_frame, width=20).pack(side="left", padx=2)
        tk.Button(row2, text="关闭相机", command=self.stop_preview, width=11).pack(side="left", padx=2)
        self.source_var = tk.StringVar(value="来源：未加载")
        tk.Label(grp, textvariable=self.source_var, bg="#f3f4f6", fg="#4b5563", font=("Microsoft YaHei", 9), wraplength=320, justify="left").pack(anchor="w", padx=8, pady=(0, 5))

        # 测量与旋转
        grp2 = tk.LabelFrame(right, text=" 2. 框选 ROI 自动测角 / 旋转演示 ", bg="#f3f4f6", font=("Microsoft YaHei", 10, "bold"))
        grp2.pack(fill="x", pady=4)
        tk.Label(grp2, text="在左侧图像上按住鼠标左键拖一个矩形框，框住要测的平台/支架直边附近区域即可。", bg="#f3f4f6", fg="#374151",
                 font=("Microsoft YaHei", 9), wraplength=320, justify="left").pack(anchor="w", padx=8, pady=3)
        row3 = tk.Frame(grp2, bg="#f3f4f6"); row3.pack(fill="x", padx=6, pady=3)
        for txt, ang in (("−15°", -15), ("−5°", -5), ("+5°", 5), ("+15°", 15)):
            tk.Button(row3, text=txt, command=lambda a=ang: self.rotate(a), width=6).pack(side="left", padx=2)
        row4 = tk.Frame(grp2, bg="#f3f4f6"); row4.pack(fill="x", padx=6, pady=(2, 5))
        tk.Button(row4, text="复位", command=self.reset, width=8).pack(side="left", padx=2)
        tk.Button(row4, text="保存标注图", command=self.save_annotated, width=11).pack(side="left", padx=2)
        tk.Button(row4, text="导出 CSV", command=self.export_csv, width=10).pack(side="left", padx=2)

        # 记录
        grp3 = tk.LabelFrame(right, text=" 3. 本次测量记录 ", bg="#f3f4f6", font=("Microsoft YaHei", 10, "bold"))
        grp3.pack(fill="both", expand=True, pady=4)
        cols = ("no", "file", "rot", "angle", "span")
        self.tree = ttk.Treeview(grp3, columns=cols, show="headings", height=6)
        for c, t, w in zip(cols, ("#", "图像", "旋转", "角度/°", "跨度/px"), (30, 105, 48, 62, 55)):
            self.tree.heading(c, text=t); self.tree.column(c, width=w, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=4, pady=3)
        self._show_plain_title()

    def _show_hint(self, text):
        self.hint_var.set(text)

    def _show_plain_title(self):
        if self.base_img is None:
            tmp = np.full((CANVAS_H, WORK_W, 3), 24, np.uint8)
            cv2.putText(tmp, "Open an image (or camera snapshot), then drag a rectangle around the platform edge.", (30, 330),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.62, (200, 200, 200), 1, cv2.LINE_AA)
            cv2.putText(tmp, "Classical CV: CLAHE + LSD + collinear chaining + TLS + gradient refinement", (30, 362),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (160, 160, 160), 1, cv2.LINE_AA)
            self._display_bgr(tmp)

    # ---------------- 显示 ----------------
    def _display_bgr(self, img_bgr):
        """等比缩放到宽 960，再在 960×720 画布上居中显示（16:9 时上下留黑边，4:3 时铺满）。"""
        if img_bgr is None:
            return
        h, w = img_bgr.shape[:2]
        if w != WORK_W:
            nh = int(round(h * WORK_W / float(w)))
            img_bgr = cv2.resize(img_bgr, (WORK_W, nh), interpolation=cv2.INTER_AREA)
            h = nh
        h = min(h, CANVAS_H)
        img_bgr = img_bgr[:h]
        oy = max(0, (CANVAS_H - h) // 2)
        canvas_img = np.zeros((CANVAS_H, WORK_W, 3), np.uint8)
        canvas_img[oy:oy + h] = img_bgr
        self.disp_oy = oy
        self.disp_h = h
        rgb = cv2.cvtColor(canvas_img, cv2.COLOR_BGR2RGB)
        self.photo = ImageTk.PhotoImage(Image.fromarray(rgb))
        self.canvas.itemconfig(self.canvas_img, image=self.photo)

    def _display_plain(self):
        if self.base_img is None or self.img is None:
            return
        self._display_bgr(self.img)

    def _work_from_canvas(self, x, y):
        wx = max(0.0, min(float(WORK_W), float(x)))
        wy = max(0.0, min(float(self.disp_h), float(y) - self.disp_oy))
        return wx, wy

    # ---------------- 图片来源 ----------------
    def open_image_dialog(self):
        self.stop_preview()
        initial = BASE if os.path.isdir(BASE) else HERE
        path = filedialog.askopenfilename(title="选择钻机平台图片", initialdir=initial,
                                          filetypes=[("图像", "*.jpg *.jpeg *.png *.bmp"), ("所有文件", "*.*")])
        if not path:
            return
        try:
            img = pa.imread_unicode(path)
        except Exception as e:
            messagebox.showerror("打开失败", str(e)); return
        self._set_base_image(img, os.path.basename(path))
        self._show_hint("已打开图片：%s。请在左侧图像上按住鼠标左键，框住平台/支架要测的那条直边附近（矩形可松可紧，尽量把这条边包住）。" % os.path.basename(path))

    def _set_base_image(self, img, label):
        self.stop_preview()
        self.base_img = img.copy()
        self.img = img.copy()
        self.base_label = label
        self.base_roi = None
        self.roi = None
        self.base_angle = None
        self.rotate_total = 0.0
        self.res = None
        h, w = img.shape[:2]
        self.source_var.set("来源：%s（%d×%d）" % (label, w, h))
        self.angle_var.set("—"); self.detail_var.set("尚未测量")
        self._display_plain()

    def open_camera(self, hik=True):
        self.stop_preview()
        try:
            cam = HikCamera() if hik else UsbCamera(0)
            cam.open()
        except Exception as e:
            messagebox.showerror("相机打开失败", str(e))
            return
        self.camera = cam
        self.previewing = True
        self.live_frame = None
        self.source_var.set("来源：%s（实时预览）" % ("海康威视工业相机" if hik else "普通 USB 相机"))
        self._show_hint("相机已打开：预览中。调整镜头/打印图片位置，让平台边缘清楚后，点击“冻结当前帧（拍照）”。")
        self._update_preview()

    def _update_preview(self):
        if not self.previewing or self.camera is None:
            return
        f = self.camera.read(300)
        if f is not None:
            self.live_frame = f
            self._display_bgr(f)
        self.auto_after = self.root.after(15, self._update_preview)

    def stop_preview(self):
        self.previewing = False
        if self.auto_after is not None:
            try:
                self.root.after_cancel(self.auto_after)
            except Exception:
                pass
            self.auto_after = None
        if self.camera is not None:
            try:
                self.camera.close()
            except Exception:
                pass
            self.camera = None
        if self.base_img is not None:
            self._display_plain()

    def freeze_frame(self):
        if not self.previewing or self.live_frame is None:
            # 若已经关闭预览，不做任何事
            if self.live_frame is None:
                messagebox.showinfo("拍照", "请先打开相机并等待预览出现画面。")
            return
        frame = self.live_frame.copy()
        self.stop_preview()
        self._set_base_image(frame, "camera_%s" % time.strftime("%H%M%S"))
        self._show_hint("已冻结当前帧（%d×%d）。现在按住鼠标左键在图上框选平台边缘 ROI，程序自动给出角度。" % (frame.shape[1], frame.shape[0]))

    # ---------------- ROI ----------------
    def _on_mouse_down(self, ev):
        if self.base_img is None or self.previewing:
            return
        wx, wy = self._work_from_canvas(ev.x, ev.y)
        self._drag_start = (ev.x, ev.y)
        self.canvas.delete("rubber")

    def _on_mouse_move(self, ev):
        if self._drag_start is None:
            return
        x0, y0 = self._drag_start
        ey = max(self.disp_oy, min(self.disp_oy + self.disp_h, ev.y))
        self.canvas.delete("rubber")
        self.canvas.create_rectangle(x0, y0, ev.x, ey, outline="#facc15", width=2, tags="rubber")

    def _on_mouse_up(self, ev):
        if self._drag_start is None or self.base_img is None:
            return
        x0, y0 = self._drag_start
        x1, y1 = ev.x, ev.y
        self._drag_start = None
        self.canvas.delete("rubber")
        w0x, w0y = self._work_from_canvas(x0, y0)
        w1x, w1y = self._work_from_canvas(x1, y1)
        xa, xb = sorted((w0x, w1x))
        ya, yb = sorted((w0y, w1y))
        if xb - xa < 12 or yb - ya < 8:
            self._show_hint("框选区域太小；请按住左键拖出一个稍大的矩形。")
            return
        h, w = self.img.shape[:2]
        s = w / float(WORK_W)
        roi = [[xa * s, ya * s], [xb * s, ya * s], [xb * s, yb * s], [xa * s, yb * s]]
        self._measure(roi, is_base=(self.rotate_total == 0.0))

    def _measure(self, roi, is_base=False):
        try:
            r = pa.measure(self.img, roi_poly=roi)
        except Exception as e:
            import traceback; traceback.print_exc()
            messagebox.showerror("测量异常", str(e)); return
        if not r.get("ok"):
            messagebox.showwarning("未找到边缘", "在该 ROI 内没有找到足够长的共线线段，请把矩形框得靠近目标边缘一些，或换旋转角度/换图。")
            return
        self.res = r
        self.roi = roi
        if is_base:
            self.base_roi = [list(p) for p in roi]
            self.base_angle = r["angle"]
        h, w = self.img.shape[:2]
        span_orig = r["span"] * w / 960.0
        self.angle_var.set("%+.2f°" % r["angle"])
        self.detail_var.set("相对水平线角度（逆时针为正）\n内点线段 %d 条 ｜ 拟合跨度 %.0f px（原图）\n当前累计旋转：%+.0f°" % (r["nseg"], span_orig, self.rotate_total))
        vis = pa.draw_result(r["work"], r)
        self._display_bgr(vis)
        rec = dict(no=len(self.records) + 1, time=time.strftime("%H:%M:%S"), file=self.base_label,
                   rot="%+.0f°" % self.rotate_total, angle="%+.2f" % r["angle"], span="%.0f" % span_orig,
                   nseg=r["nseg"], support="%.2f" % r["support"])
        self.records.append(rec)
        self.tree.insert("", "end", values=(rec["no"], rec["file"][:16], rec["rot"], rec["angle"], rec["span"]))
        self.tree.see(self.tree.get_children()[-1])
        if self.rotate_total == 0.0:
            self._show_hint("测量完成：红色线为拟合出的平台边缘，绿色为参与拟合的共线线段。可点“+5°/+15°”验证旋转复测，或点“保存标注图”。")
        else:
            exp = self.base_angle + self.rotate_total if self.base_angle is not None else None
            if exp is not None:
                diff = r["angle"] - exp
                while diff > 90: diff -= 180
                while diff <= -90: diff += 180
                self._show_hint("旋转 %+.0f° 后测得 α=%+.2f°，理论值 α0+θ=%+.2f°，偏差 %+.2f°。ROI 已随图像同步旋转。" % (self.rotate_total, r["angle"], exp, diff))

    # ---------------- 旋转 / 复位 / 保存 ----------------
    def rotate(self, deg):
        if self.base_img is None or self.previewing:
            return
        self.rotate_total += deg
        H, W = self.base_img.shape[:2]
        M = cv2.getRotationMatrix2D((W / 2.0, H / 2.0), self.rotate_total, 1.0)
        self.img = cv2.warpAffine(self.base_img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        if self.base_roi is not None:
            pts = cv2.transform(np.array(self.base_roi, np.float32).reshape(-1, 1, 2), M).reshape(-1, 2).tolist()
            self._measure(pts, is_base=False)
        else:
            self._display_plain()
            self.angle_var.set("—"); self.detail_var.set("旋转后尚未重新框选 ROI：请在图上重新拖框，或复位后先测一次基准。")
            self._show_hint("图像已旋转 %+.0f°。此前没有 ROI，请在图上框选目标边缘。" % self.rotate_total)

    def reset(self):
        if self.base_img is None or self.previewing:
            return
        self.rotate_total = 0.0
        self.img = self.base_img.copy()
        if self.base_roi is not None:
            self._measure([list(p) for p in self.base_roi], is_base=False)
            self._show_hint("已复位到原图并重新测量基准 ROI。")
        else:
            self._display_plain()
            self._show_hint("已复位到原图。请在图上框选平台边缘 ROI。")

    def save_annotated(self):
        if self.res is None or self.img is None:
            messagebox.showinfo("保存", "还没有测量结果可保存。"); return
        os.makedirs(OUT_ROOT, exist_ok=True)
        name = "%s_%s_rot%+03.0f.jpg" % (time.strftime("%Y%m%d_%H%M%S"), os.path.splitext(self.base_label)[0], self.rotate_total)
        out = os.path.join(OUT_ROOT, name)
        pa.imwrite_unicode(out, self.res["work"])
        self._show_hint("标注图已保存：%s" % out)

    def export_csv(self):
        if not self.records:
            messagebox.showinfo("导出", "还没有测量记录。"); return
        os.makedirs(OUT_ROOT, exist_ok=True)
        out = os.path.join(OUT_ROOT, "measure_records_%s.csv" % time.strftime("%Y%m%d_%H%M%S"))
        with open(out, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=["no", "time", "file", "rot", "angle", "span", "nseg", "support"])
            w.writeheader(); w.writerows(self.records)
        self._show_hint("记录已导出：%s" % out)

    def on_close(self):
        self.stop_preview()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = AngleApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()


if __name__ == "__main__":
    main()
