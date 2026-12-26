# -*- coding: utf-8 -*-
"""生成答辩 PPT（python-pptx）。"""
import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")
OUT = os.path.abspath(os.path.join(HERE, "..", "答辩PPT_钻机平台边缘角度测量.pptx"))

NAVY = RGBColor(0x12, 0x35, 0x5A)
BLUE = RGBColor(0x1F, 0x5C, 0x99)
LIGHT = RGBColor(0xEA, 0xF2, 0xFB)
ORANGE = RGBColor(0xC2, 0x4A, 0x1F)
GRAY = RGBColor(0x44, 0x44, 0x44)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
W, H = prs.slide_width, prs.slide_height


def add_rect(slide, x, y, w, h, color, line=None):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    sh.fill.solid(); sh.fill.fore_color.rgb = color
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
    return sh


def add_text(slide, x, y, w, h, text, size=18, bold=False, color=GRAY, align=PP_ALIGN.LEFT, font="Microsoft YaHei", anchor=MSO_ANCHOR.TOP, line_spacing=1.25):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = Pt(4); tf.margin_right = Pt(4); tf.margin_top = Pt(2); tf.margin_bottom = Pt(2)
    tf.vertical_anchor = anchor
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        r = p.add_run(); r.text = ln
        r.font.name = font; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color
    return tb


def add_bullets(slide, x, y, w, h, items, size=17, color=GRAY, space=8):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = Pt(4); tf.margin_right = Pt(4); tf.margin_top = Pt(2)
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = 1.22
        p.space_after = Pt(space)
        r = p.add_run(); r.text = "• " + item
        r.font.name = "Microsoft YaHei"; r.font.size = Pt(size); r.font.color.rgb = color
    return tb


def slide_header(slide, title, num=None):
    add_rect(slide, 0, 0, W, Inches(0.92), NAVY)
    add_rect(slide, 0, Inches(0.92), W, Inches(0.06), RGBColor(0xE8, 0x9C, 0x2A))
    add_text(slide, Inches(0.45), Inches(0.14), Inches(11.8), Inches(0.68), title, size=25, bold=True, color=WHITE)
    if num:
        add_text(slide, Inches(12.2), Inches(0.26), Inches(0.85), Inches(0.4), str(num), size=14, bold=False, color=RGBColor(0xC8, 0xD8, 0xEE), align=PP_ALIGN.RIGHT)


def footer(slide, text="钻机抽芯平台作业平台角度测量 · 经典图像处理（无深度学习）"):
    add_text(slide, Inches(0.45), Inches(7.16), Inches(10.5), Inches(0.25), text, size=9, color=RGBColor(0x88, 0x88, 0x88))
    add_text(slide, Inches(12.3), Inches(7.16), Inches(0.6), Inches(0.25), "2026.12", size=9, color=RGBColor(0x88, 0x88, 0x88), align=PP_ALIGN.RIGHT)


def add_picture(slide, path, x, y, w=None, h=None):
    return slide.shapes.add_picture(path, x, y, width=w, height=h)


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


# ============ 1 封面 ============
s = prs.slides.add_slide(BLANK)
add_rect(s, 0, 0, W, H, NAVY)
add_rect(s, 0, Inches(5.05), W, Inches(0.09), RGBColor(0xE8, 0x9C, 0x2A))
add_text(s, Inches(0.85), Inches(1.15), Inches(11.8), Inches(0.5), "示例大学 · 示例学院", size=20, color=RGBColor(0xC8, 0xD8, 0xEE))
add_text(s, Inches(0.85), Inches(1.95), Inches(11.7), Inches(1.2), "钻机抽芯平台作业平台角度测量", size=40, bold=True, color=WHITE)
add_text(s, Inches(0.85), Inches(3.18), Inches(11.7), Inches(0.6), "—— 基于 LSD 直线段检测与共线连接的经典图像处理方法", size=22, color=RGBColor(0xE8, 0xF0, 0xFA))
add_text(s, Inches(0.85), Inches(5.45), Inches(11.5), Inches(1.2),
         "答辩人：张三    学号：0000000000    专业：XX专业    班级：XX班\n20XX 年 XX 月", size=18, color=WHITE, line_spacing=1.5)
notes(s, "开场：自我介绍、题目。强调本方案全部为经典图像处理，不使用深度学习。")

# ============ 2 任务与难点 ============
s = prs.slides.add_slide(BLANK); slide_header(s, "1  选题背景、任务与难点", 2); footer(s)
add_text(s, Inches(0.5), Inches(1.25), Inches(6.1), Inches(0.4), "任务要求", size=19, bold=True, color=BLUE)
add_bullets(s, Inches(0.45), Inches(1.72), Inches(6.2), Inches(4.8), [
    "打印彩色图像；用实验室海康威视工业相机实时采集（MVS 安装、接线、曝光、对焦、取流）",
    "对作业平台/支架做目标检测与预处理，尽量只保留支架区域",
    "提取支架边缘，把不连续边缘连续化，并测量边缘角度",
    "换图、把图像旋转一定角度后仍能测出角度，输出角度信息",
    "完成联机调试、答辩和课程设计报告",
], size=16)
add_text(s, Inches(6.95), Inches(1.25), Inches(5.9), Inches(0.4), "题目给出的主要难点", size=19, bold=True, color=ORANGE)
add_bullets(s, Inches(6.9), Inches(1.72), Inches(6.0), Inches(3.0), [
    "场景复杂：脚手架、栏杆、管材、标牌文字、水渍反光都有大量直线",
    "边缘并非完全直线，存在透视、镜头畸变、磨损和弯曲",
    "支架颜色与背景相近，支架还可能被涂成其他颜色",
    "现场存在遮挡：台面/底架可能只露出一小段",
], size=16)
add_rect(s, Inches(6.95), Inches(5.25), Inches(5.85), Inches(1.25), LIGHT)
add_text(s, Inches(7.1), Inches(5.36), Inches(5.55), Inches(1.05),
         "老师补充：尽量不用深度学习\n→ 本方案全程传统 CV：可解释、无需训练数据、CPU 实时", size=15, bold=True, color=NAVY)
notes(s, "说明难点与老师要求。强调我们没有使用任何深度学习模型或训练数据。")

# ============ 3 总体方案 ============
s = prs.slides.add_slide(BLANK); slide_header(s, "2  总体方案：ROI 粗定位 + 经典几何测角", 3); footer(s)
add_picture(s, os.path.join(FIG, "fig1_pipeline.png"), Inches(1.3), Inches(1.08), w=Inches(10.7))
add_bullets(s, Inches(0.5), Inches(5.08), Inches(12.3), Inches(2.0), [
    "图像获取：海康威视工业相机 MVS Python SDK 实时取流 / USB 相机后备 / 本地图片（支持中文路径）",
    "粗定位（目标检测环节）：操作者在图上拖一个矩形 ROI 框住平台/支架要测的那条边附近，排除 ROI 外的所有干扰直线",
    "精测量：灰度 + CLAHE 预处理 → LSD 亚像素线段 → 共线连接 → TLS 拟合 → 法向梯度精化 → 输出 α",
], size=13.2, space=4)
notes(s, "总体流程讲解：ROI 属于人机协同的目标区域粗定位；后续全部自动。")

# ============ 4 采集与预处理 ============
s = prs.slides.add_slide(BLANK); slide_header(s, "3  图像采集与预处理（海康威视 + 经典 CV）", 4); footer(s)
add_text(s, Inches(0.5), Inches(1.2), Inches(6.1), Inches(0.4), "海康威视工业相机采集（hik_camera.py）", size=17, bold=True, color=BLUE)
add_bullets(s, Inches(0.45), Inches(1.65), Inches(6.2), Inches(4.8), [
    "MVS 客户端确认相机出图；GigE/USB3.0 接线与供电",
    "实机已验证：海康 MV-CE013-50GC（GigE，IP 192.168.1.253）→ MVS V5.1.2 → 1280×960 RGB8 实时预览",
    "SDK 5.x 流程：Initialize → EnumDevices → CreateHandle(设备结构体) → OpenDevice(Exclusive) → TriggerMode=Off → PixelFormat=RGB8 → StartGrabbing → GetImageBuffer/FreeImageBuffer",
    "界面实时预览，点击“冻结当前帧（拍照）”得到待测图；无海康相机时可用“USB 相机”或“打开图片”排练",
    "实测图：7 张 1920×1080 现场图；处理时统一缩到 960×540 工作尺度",
], size=15)
add_text(s, Inches(6.95), Inches(1.2), Inches(6.0), Inches(0.4), "预处理（尽量只保留支架信号）", size=17, bold=True, color=BLUE)
add_bullets(s, Inches(6.9), Inches(1.65), Inches(6.05), Inches(4.8), [
    "屏蔽顶部 10% OSD：编号/时间戳字符不参与检测",
    "转灰度，不用颜色先验 → 天然适应“支架改色/与背景同色”",
    "GaussianBlur(5×5) 去噪；CLAHE（clipLimit=2，8×8）增强湿钢/低对比边缘的局部对比度",
    "再用 GaussianBlur(3×3) 稳定梯度，送入 LSD",
    "实测：094540 图全图 LSD 2497 条原始线段、634 条≥14 px → 说明必须在 ROI 内再筛选",
], size=15)
notes(s, "相机采集已实机验证：MV-CE013-50GC、GigE 1280×960、MVS V5.1.2。默认自动曝光偏暗（均值≈11），程序改手动曝光 16ms + Gain 0dB 并自适应调亮度，画面均值≈133。预处理去掉 OSD、用 CLAHE 不用颜色分割。")

# ============ 5 LSD + 共线连接 ============
s = prs.slides.add_slide(BLANK); slide_header(s, "4  核心算法（一）：LSD 边缘与共线连接", 5); footer(s)
add_bullets(s, Inches(0.45), Inches(1.15), Inches(12.4), Inches(2.5), [
    "LSD 亚像素直线段检测：梯度方向区域生长 + 矩形近似 + 虚警控制；直接给出端点与方向，不像 Hough 需投票量化",
    "共线连接（把断开的边缘连成一条边）：方向差 Δa ≤ 7°、端点到直线法向距离 d⊥ ≤ 9 px、沿直线方向相邻段间隙 ≤ 75 px",
    "每条线段作种子 → 收集共线内点 → 迭代加权 TLS 拟合（正交距离最小二乘）→ 取连通链；链总长 ≥ 28 px 为候选",
    "候选评分 score = ΣL(内点) + 0.5×跨度；ROI 内得分最高者为平台目标边",
], size=15.5)
# bottom code/formula box
add_rect(s, Inches(0.5), Inches(4.05), Inches(6.1), Inches(2.55), RGBColor(0xF3, 0xF6, 0xFA), line=RGBColor(0xC0, 0xCC, 0xDD))
add_text(s, Inches(0.65), Inches(4.12), Inches(5.85), Inches(2.4),
         "_line_angle():  α = atan2(−Δy, Δx)\n归一化到 (−90°, 90°]，逆时针为正\n\n_fit(segs):  cv2.fitLine(全部端点, DIST_L2)\n→ 最小化垂直距离平方和（TLS）\n→ 不怕近垂直直线，优于 y=kx+b",
         size=14.5, color=NAVY, line_spacing=1.35)
add_picture(s, os.path.join(HERE, "docs", "app_screenshot.png"), Inches(6.82), Inches(3.75), w=Inches(6.1))
add_text(s, Inches(6.85), Inches(6.65), Inches(6.0), Inches(0.4), "真实界面：黄框 ROI，红线拟合边，绿线为共线内点（094540）", size=10.5, color=GRAY)
notes(s, "重点讲共线三判据与 TLS。LSD 把不连续边拆为短段，共线链把同一物理边重新连起来。")

# ============ 6 精化与角度 ============
s = prs.slides.add_slide(BLANK); slide_header(s, "5  核心算法（二）：亚像素精化与角度定义", 6); footer(s)
add_bullets(s, Inches(0.45), Inches(1.15), Inches(12.35), Inches(2.6), [
    "LSD 端点与 TLS 直线可能有 1～2 px 偏差；沿法向 ±4.5 px、步长 0.5 px 搜索 |∇I·n| 峰值",
    "采样：沿拟合线每 1.5 px 一个点；丢弃梯度<8 的点；TLS 重拟合 → 剔除垂直残差 >1.2 px → 迭代 3 次",
    "角度定义：拟合方向 (vx,vy)（vx>0）→ α = atan2(−vy, vx)，范围 (−90°, 90°]，逆时针为正",
    "旋转关系：图像逆时针旋转 θ → 理论 α_rot = α0 + θ（按 180° 周期归一化）→ 用 91 次试验验证",
], size=15.5)
add_picture(s, os.path.join(FIG, "fig2_steps_ppt.png"), Inches(1.55), Inches(3.36), w=Inches(10.2))
add_text(s, Inches(0.5), Inches(6.55), Inches(12.3), Inches(0.4), "094540 图：(a) LSD 原始线段（青色，干扰很多）  →  (b) ROI 内共线连接 + TLS + 梯度精化（α=−0.28°）", size=11, color=GRAY)
notes(s, "梯度精化原理与角度符号定义；强调图像坐标 y 向下所以取负号。")

# ============ 7 7 图结果 ============
s = prs.slides.add_slide(BLANK); slide_header(s, "6  实验结果（一）：7 张现场图全部完成测角", 7); footer(s)
add_text(s, Inches(0.45), Inches(1.1), Inches(5.9), Inches(0.35), "测量结果（α 相对水平线，逆时针为正）", size=14.5, bold=True, color=BLUE)
rows = [("图片", "α/(°)", "跨度/px", "内点"),
        ("20261218_144915", "+0.88", "918", "22"),
        ("20261219_110403", "−2.73", "405", "11"),
        ("20261219_113147", "−4.07", "321", "5"),
        ("20261221_094538", "−0.91", "926", "17"),
        ("20261221_094540", "−0.28", "293", "2"),
        ("20261221_094756", "+4.29", "481", "14"),
        ("20261221_094845", "−3.15", "600", "6")]
tbl = s.shapes.add_table(len(rows), 4, Inches(0.45), Inches(1.5), Inches(5.9), Inches(4.6)).table
for ci, w in enumerate([2.45, 1.05, 1.25, 1.15]):
    tbl.columns[ci].width = Inches(w)
for ri, row in enumerate(rows):
    for ci, val in enumerate(row):
        cell = tbl.cell(ri, ci); cell.text = ""
        p = cell.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = val; r.font.name = "Microsoft YaHei"; r.font.size = Pt(13 if ri else 13); r.font.bold = (ri == 0); r.font.color.rgb = WHITE if ri == 0 else GRAY
        cell.fill.solid(); cell.fill.fore_color.rgb = BLUE if ri == 0 else (LIGHT if ri % 2 == 0 else WHITE)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
add_bullets(s, Inches(0.45), Inches(6.28), Inches(5.95), Inches(0.8), [
    "单张处理耗时 0.06～0.10 s；全部 7 图成功，范围 −4.07°～+4.29°",
], size=12)
# right: 4 example annotated images 2x2
names = ["20261221_094540.jpg", "20261221_094845.jpg", "20261218_144915.jpg", "20261221_094538.jpg"]
xs = [6.62, 9.78]; ys = [1.35, 3.55]
for k, nm in enumerate(names):
    im = os.path.join(RES, "annotated", "angle_" + nm)
    add_picture(s, im, Inches(xs[k % 2]), Inches(ys[k // 2]), w=Inches(3.02), h=Inches(1.7))
add_text(s, Inches(6.65), Inches(5.35), Inches(6.1), Inches(1.55),
         "左上：094540（α=−0.28°，2 段内点，短边）\n右上：094845（α=−3.15°，600 px 大钢板边）\n左下：144915（α=+0.88°，锈蚀台面）   右下：094538（α=−0.91°）",
         size=12, color=GRAY, line_spacing=1.35)
notes(s, "7 张图全部有结果。094540 是短边、内点少，精度相对低；094845/144915 边缘更长更稳。")

# ============ 8 旋转鲁棒性 ============
s = prs.slides.add_slide(BLANK); slide_header(s, "7  实验结果（二）：旋转鲁棒性（7 图 × 13 角度 = 91 次）", 8); footer(s)
add_picture(s, os.path.join(FIG, "fig4_rotation.png"), Inches(0.5), Inches(1.15), w=Inches(8.65))
add_rect(s, Inches(9.35), Inches(1.3), Inches(3.55), Inches(3.45), LIGHT)
add_text(s, Inches(9.5), Inches(1.42), Inches(3.25), Inches(3.2),
         "核心指标\n\n• 旋转范围：−30°～+30°\n• 试验次数：7×13 = 91\n• 平均绝对误差：0.96°\n• 最大绝对误差：3.47°\n• 基准角度：−4.07°～+4.29°",
         size=15, color=NAVY, line_spacing=1.32)
add_bullets(s, Inches(9.35), Inches(4.95), Inches(3.6), Inches(1.8), [
    "实测曲线与理论 α0+θ 基本平行、斜率≈1 → 不是把水平线当默认答案",
    "偏差较小：094845（0.42°）、110403（0.49°）、094538（0.64°）",
], size=12.5, space=4)
notes(s, "解释误差定义 e=αrot−(α0+θ)。91 次试验 MAE 0.96°、max 3.47°。误差来自短边、反光、插值。")

# ============ 9 消融与失败分析 ============
s = prs.slides.add_slide(BLANK); slide_header(s, "8  消融对比与失败案例分析（如实报告）", 9); footer(s)
add_text(s, Inches(0.5), Inches(1.2), Inches(6.0), Inches(0.4), "梯度精化消融（同一 91 次旋转试验）", size=16, bold=True, color=BLUE)
rows = [("方案", "MAE/(°)", "最大误差/(°)"),
        ("仅 LSD 共线链 + TLS", "1.058", "2.900"),
        ("+ 法向梯度精化（本文）", "0.957", "3.466")]
tbl = s.shapes.add_table(3, 3, Inches(0.5), Inches(1.72), Inches(6.1), Inches(1.55)).table
for ri, row in enumerate(rows):
    for ci, val in enumerate(row):
        cell = tbl.cell(ri, ci); cell.text = ""
        p = cell.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = val; r.font.name = "Microsoft YaHei"; r.font.size = Pt(13); r.font.bold = (ri == 0); r.font.color.rgb = WHITE if ri == 0 else GRAY
        cell.fill.solid(); cell.fill.fore_color.rgb = BLUE if ri == 0 else (LIGHT if ri % 2 == 0 else WHITE)
add_bullets(s, Inches(0.45), Inches(3.5), Inches(6.15), Inches(1.7), [
    "梯度精化让平均误差略降（1.058°→0.957°），但最大误差略升 → 短边/反光处可能吸附不同局部极值",
    "结论：精化不是“越精越好”，短边/低支持度结果要人工复核",
], size=13.5, space=6)
add_text(s, Inches(6.95), Inches(1.2), Inches(5.9), Inches(0.4), "无 ROI 全自动：仅 2/7 选对边缘", size=16, bold=True, color=ORANGE)
add_bullets(s, Inches(6.9), Inches(1.72), Inches(6.0), Inches(4.2), [
    "只用全图最长/位置/水平先验 → 常选到脚手架、护栏、管材、水渍反光带",
    "全自动仅 144915、094538 两张与 ROI 基准一致",
    "根因：真实平台边不一定是最长直线；湿钢反光梯度很强；遮挡使目标边不完整",
    "因此采用“操作者框选 ROI 粗定位 + 程序自动精测量”的半自动方案：现场可行、结果可解释",
    "误差来源：透视/畸变、弯曲/不规则边、亚像素/旋转插值、ROI 混入其他直线、OSD 区域变化",
], size=13.5, space=5)
notes(s, "诚实报告失败案例与局限；老师可能问为何要手工 ROI。回答：传统方法全图语义级目标检测不可靠，ROI 是现场可行的人机协同。")

# ============ 10 软件演示与实验室流程 ============
s = prs.slides.add_slide(BLANK); slide_header(s, "9  演示软件与实验室操作流程", 10); footer(s)
add_picture(s, os.path.join(HERE, "docs", "app_screenshot.png"), Inches(0.45), Inches(1.12), w=Inches(8.25))
add_text(s, Inches(0.5), Inches(5.9), Inches(8.1), Inches(0.5), "软件界面（Tkinter）：黄框 ROI；红线拟合边；右侧角度、内点段数、跨度与测量记录", size=11, color=GRAY)
add_text(s, Inches(8.95), Inches(1.15), Inches(3.9), Inches(0.4), "现场六步", size=17, bold=True, color=BLUE)
steps = "① 接海康相机，MVS 确认出图\n② 双击 启动_角度测量工具.bat\n③ 海康相机 → 预览 → 冻结当前帧\n④ 鼠标拖框 ROI → 自动出角度\n⑤ ±5°/±15° 旋转复测 → 复位\n⑥ 保存标注图 / 导出 CSV"
add_text(s, Inches(8.9), Inches(1.65), Inches(4.0), Inches(2.6), steps, size=13.5, color=GRAY, line_spacing=1.45)
add_rect(s, Inches(8.95), Inches(4.3), Inches(3.85), Inches(2.2), LIGHT)
add_text(s, Inches(9.08), Inches(4.4), Inches(3.6), Inches(2.0),
         "文件：solution\\\nmeasure_app.py 交互工具\nhik_camera.py 海康采集\nplatform_angle.py 核心算法\nresults\\ CSV/标注图",
         size=11.5, color=NAVY, line_spacing=1.28)
notes(s, "演示流程照这一页；海康相机已实机验证：MVS V5.1.2 + MV-CE013-50GC，GigE 1280×960 实时预览正常。")

# ============ 11 结论 ============
s = prs.slides.add_slide(BLANK); slide_header(s, "10  结论与改进方向", 11); footer(s)
add_text(s, Inches(0.5), Inches(1.2), Inches(6.0), Inches(0.4), "结论", size=19, bold=True, color=BLUE)
add_bullets(s, Inches(0.45), Inches(1.72), Inches(6.15), Inches(4.8), [
    "完成纯经典 CV 的钻机平台支架边缘测角系统：CLAHE + LSD + 共线连接 + TLS + 梯度精化",
    "7 张现场图全部测出角度；单张 0.06～0.10 s，CPU 实时，可解释、无训练数据",
    "91 次旋转试验（−30°～+30°）平均绝对误差 0.96°、最大 3.47°，随旋转按几何规律变化",
    "交付桌面工具：海康 MVS 采集、打开图片、ROI 框选、旋转复测、保存标注图、导出 CSV",
    "诚实结论：无 ROI 全自动仅 2/7 正确 → 采用人机协同 ROI 粗定位 + 自动精测量",
], size=15)
add_text(s, Inches(6.95), Inches(1.2), Inches(5.9), Inches(0.4), "不足与改进", size=19, bold=True, color=ORANGE)
add_bullets(s, Inches(6.9), Inches(1.72), Inches(6.0), Inches(4.8), [
    "ROI 目前由人框选：可增加颜色/纹理/结构投票给出自动 ROI 建议，保留人工复核",
    "角度仅为图像平面方向：若需真实空间倾角，需相机标定 + 单应性校正",
    "弯曲边缘：可做分段共线 / 二次曲线拟合，或基于边缘点的整体朝向估计",
    "增强鲁棒性：RANSAC 剔除残余外点；优化短边评分与支持度门槛",
    "实验室 MV 实机已验证：MV-CE013-50GC、GigE 1280×960、MVS V5.1.2、16 ms/0 dB；后续可做相机标定与单应性校正",
], size=15)
notes(s, "总结贡献与不足。最后致谢并请老师提问。")

# ============ 12 致谢 ============
s = prs.slides.add_slide(BLANK)
add_rect(s, 0, 0, W, H, NAVY)
add_text(s, Inches(1.0), Inches(2.3), Inches(11.3), Inches(1.0), "谢谢各位老师！", size=44, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
add_text(s, Inches(1.0), Inches(3.55), Inches(11.3), Inches(0.8), "敬请批评指正", size=26, color=RGBColor(0xE8, 0xF0, 0xFA), align=PP_ALIGN.CENTER)
add_text(s, Inches(1.0), Inches(5.2), Inches(11.3), Inches(0.9), "张三 · 0000000000 · XX专业 · XX班\n20XX 年 XX 月", size=16, color=RGBColor(0xC8, 0xD8, 0xEE), align=PP_ALIGN.CENTER, line_spacing=1.5)

prs.save(OUT)
print("saved:", OUT, "slides:", len(prs.slides))
