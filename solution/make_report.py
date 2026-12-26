# -*- coding: utf-8 -*-
"""生成《钻机抽芯平台作业平台角度测量》课程设计报告 docx（随后用 Word 更新目录并导出 PDF）。"""
import json
import os
import sys

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ROW_HEIGHT_RULE, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor, Emu

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
RES = os.path.join(HERE, "results")
FIG = os.path.join(HERE, "figures")
OUT = os.path.join(HERE, "..", "课程设计报告_钻机平台边缘角度测量.docx")
OUT = os.path.abspath(OUT)

STU = dict(school="示例大学", college="示例学院", major="XX专业",
           cls="XX班", name="张三", sid="0000000000", teacher="          ",
           date="20XX 年 XX 月")


def cjk_font(run, cn="宋体", size=12, bold=False, ascii_="Times New Roman", color=None):
    run.font.name = ascii_
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts"); rPr.append(rFonts)
    rFonts.set(qn("w:eastAsia"), cn)
    rFonts.set(qn("w:ascii"), ascii_)
    rFonts.set(qn("w:hAnsi"), ascii_)


def shade(element, fill):
    shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), fill)
    element.append(shd)


def set_cell_shading(cell, fill):
    shade(cell._tc.get_or_add_tcPr(), fill)


def add_field(paragraph, instr, placeholder=""):
    r = paragraph.add_run()
    fld1 = OxmlElement("w:fldChar"); fld1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = instr
    fld2 = OxmlElement("w:fldChar"); fld2.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t"); t.text = placeholder
    fld3 = OxmlElement("w:fldChar"); fld3.set(qn("w:fldCharType"), "end")
    r._r.append(fld1); r._r.append(it); r._r.append(fld2); r._r.append(t); r._r.append(fld3)


def para(doc, text="", size=12, cn="宋体", bold=False, align=None, indent=True, space_before=0, space_after=4, line=1.45):
    p = doc.add_paragraph()
    r = p.add_run(text)
    cjk_font(r, cn=cn, size=size, bold=bold)
    pf = p.paragraph_format
    pf.space_before = Pt(space_before); pf.space_after = Pt(space_after)
    pf.line_spacing = line
    if indent:
        pf.first_line_indent = Pt(size * 2)
    if align is not None:
        p.alignment = align
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def head(doc, text, level=1):
    p = doc.add_paragraph(style="Heading %d" % level)
    r = p.add_run(text)
    if level == 1:
        cjk_font(r, cn="黑体", size=15, bold=True, color=(0, 0, 0))
        p.paragraph_format.space_before = Pt(14); p.paragraph_format.space_after = Pt(7)
    elif level == 2:
        cjk_font(r, cn="黑体", size=13, bold=True, color=(0, 0, 0))
        p.paragraph_format.space_before = Pt(9); p.paragraph_format.space_after = Pt(4)
    else:
        cjk_font(r, cn="黑体", size=11.5, bold=True, color=(0, 0, 0))
        p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.2
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    return p


def caption(doc, text, before=False, size=9):
    p = doc.add_paragraph()
    r = p.add_run(text)
    cjk_font(r, cn="宋体", size=size, bold=False)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2 if not before else 4); p.paragraph_format.space_after = Pt(4 if not before else 2)
    p.paragraph_format.line_spacing = 1.0
    return p


def figure(doc, filename, width_cm, cap):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(os.path.join(FIG, filename), width=Cm(width_cm))
    caption(doc, cap)


def table(doc, cap, headers, rows, widths_cm=None, font_size=9, header_fill="D9E2F3"):
    caption(doc, cap, before=True)
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h); cjk_font(r, cn="宋体", size=font_size, bold=True)
        set_cell_shading(hdr[i], header_fill)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i > 0 else WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(str(val)); cjk_font(r, cn="宋体", size=font_size)
    if widths_cm:
        for row in t.rows:
            for i, w in enumerate(widths_cm):
                if i < len(row.cells):
                    row.cells[i].width = Cm(w)
        grid = t._tbl.tblGrid
        for i, w in enumerate(widths_cm):
            if i < len(grid.gridCol_lst):
                grid.gridCol_lst[i].set(qn("w:w"), str(int(Cm(w).twips)))
    # repeat header
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def code_block(doc, code, size=8.5):
    for line in code.split("\n"):
        p = doc.add_paragraph()
        r = p.add_run(line if line else " ")
        cjk_font(r, cn="宋体", size=size, ascii_="Consolas")
        pf = p.paragraph_format
        pf.space_before = Pt(0); pf.space_after = Pt(0); pf.line_spacing = 1.0
        pf.left_indent = Cm(0.2)
        pPr = p._p.get_or_add_pPr(); shade(pPr, "F2F2F2")


def page_break(doc):
    doc.add_page_break()


def add_page_number_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld1 = OxmlElement("w:fldChar"); fld1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = " PAGE "
    fld2 = OxmlElement("w:fldChar"); fld2.set(qn("w:fldCharType"), "end")
    run._r.append(fld1); run._r.append(it); run._r.append(fld2)
    cjk_font(run, size=9)


def main():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0); sec.page_height = Cm(29.7)
    sec.left_margin = Cm(2.5); sec.right_margin = Cm(2.3); sec.top_margin = Cm(2.3); sec.bottom_margin = Cm(2.2)
    # Normal style
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"; st.font.size = Pt(12)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    # Heading colors black
    for lvl in (1, 2, 3):
        hs = doc.styles["Heading %d" % lvl]
        hs.font.color.rgb = RGBColor(0, 0, 0)
        hs.font.name = "Times New Roman"
        hs.element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
    add_page_number_footer(sec)

    # ============ 封面（按《课程设计报告（模板）-计算机控制系统》格式） ============
    for _ in range(2):
        b = doc.add_paragraph(); b.paragraph_format.space_after = Pt(0)

    def _cover_center(text, size, cn, bold, space_before=0, space_after=0, line=1.0):
        pp = doc.add_paragraph(); pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pp.paragraph_format.space_before = Pt(space_before)
        pp.paragraph_format.space_after = Pt(space_after)
        pp.paragraph_format.line_spacing = line
        rr = pp.add_run(text); cjk_font(rr, cn=cn, size=size, bold=bold)
        return pp

    def _cover_blank(line=2.0):
        bb = doc.add_paragraph(); bb.paragraph_format.line_spacing = line
        bb.paragraph_format.space_before = Pt(0); bb.paragraph_format.space_after = Pt(0)

    _cover_center(STU["school"], 36, "楷体", True)
    _cover_center(STU["college"], 36, "楷体", True)
    _cover_blank(2.0); _cover_blank(2.0)
    _cover_center("计算机控制系统课程设计报告", 22, "宋体", True, line=1.5)
    _cover_blank(2.0); _cover_blank(2.0)

    # 封面字段用无边框 2 列表格实现：右列为固定宽度单元格，仅加底边框（下划线）；
    # 六行底边框完全等长，字段值在单元格内水平居中，标签右对齐，整张表在页面内居中。
    cover_fields = [("题    目：", "钻机抽芯平台作业平台角度测量"),
                    ("专    业：", STU["major"]),
                    ("班    级：", STU["cls"]),
                    ("姓    名：", STU["name"]),
                    ("学    号：", STU["sid"]),
                    ("指导教师：", "")]
    ft = doc.add_table(rows=len(cover_fields), cols=2)
    ft.alignment = WD_TABLE_ALIGNMENT.CENTER
    ft.autofit = False
    widths_ft = [Cm(3.0), Cm(10.0)]
    grid_ft = ft._tbl.tblGrid
    for ci, wcm in enumerate(widths_ft):
        if ci < len(grid_ft.gridCol_lst):
            grid_ft.gridCol_lst[ci].set(qn("w:w"), str(int(wcm.twips)))
    for ri, (lab, val) in enumerate(cover_fields):
        row = ft.rows[ri]
        row.height = Cm(1.02)
        row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
        c0, c1 = row.cells
        c0.width = Cm(3.0); c1.width = Cm(10.0)
        c0.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        c1.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p0 = c0.paragraphs[0]; p0.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p0.paragraph_format.space_before = Pt(0); p0.paragraph_format.space_after = Pt(0)
        r0 = p0.add_run(lab); cjk_font(r0, cn="宋体", size=14, bold=True)
        p1 = c1.paragraphs[0]; p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p1.paragraph_format.space_before = Pt(0); p1.paragraph_format.space_after = Pt(0)
        if val:
            r1 = p1.add_run(val); cjk_font(r1, cn="宋体", size=14, bold=True)
        # 仅右列单元格加底边框（等价于等长下划线）
        tcPr = c1._tc.get_or_add_tcPr()
        tcB = OxmlElement("w:tcBorders")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single"); bottom.set(qn("w:sz"), "6")
        bottom.set(qn("w:space"), "0"); bottom.set(qn("w:color"), "000000")
        tcB.append(bottom); tcPr.append(tcB)
    b = doc.add_paragraph(); b.paragraph_format.line_spacing = 1.0; b.paragraph_format.space_after = Pt(0)
    _cover_center("20XX 年 XX 月 XX 日", 14, "黑体", True, space_before=6, line=1.0)
    page_break(doc)

    # ============ 课程设计任务书（按《计算机控制系统课程设计任务书1》版式；位于封面与摘要之间） ============
    def _tb_center(text, size, cn, bold, line=None):
        pp = doc.add_paragraph(); pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = pp.paragraph_format
        pf.space_before = Pt(0); pf.space_after = Pt(0)
        if line is not None:
            pf.line_spacing = line
        rr = pp.add_run(text); cjk_font(rr, cn=cn, size=size, bold=bold)
        return pp

    _tb_center("示例学院", 26, "黑体", False)
    _tb_center("课程设计任务书", 26, "黑体", False)
    _tb_center("2026 — 2027 学年第 一 学期", 16, "宋体", True, line=Pt(24))

    def _tb_line(segments, bold=False, first=None, left=None, line=Pt(20), align=None):
        pp = doc.add_paragraph()
        pf = pp.paragraph_format
        pf.line_spacing = line
        pf.space_before = Pt(0); pf.space_after = Pt(0)
        if first is not None:
            pf.first_line_indent = first
        if left is not None:
            pf.left_indent = left
        if align is not None:
            pp.alignment = align
        for txt, und in segments:
            rr = pp.add_run(txt); cjk_font(rr, cn="宋体", size=10.5, bold=bold); rr.font.underline = und
        return pp

    _tb_line([("专业：", False), ("XX专业", True), ("    班级：", False), ("XX班", True),
              ("    学号：", False), ("0000000000", True), ("    姓名：", False), ("张三", True), ("  ", True)], line=Pt(20))
    _tb_line([("课程设计名称：", False), ("  计算机控制系统课程设计  ", True)], line=Pt(20))
    _tb_line([("设计题目：", False), ("       钻机抽芯平台作业平台角度测量               ", True)], line=Pt(20))
    _tb_line([("完成期限：自 ", False), ("2026", True), (" 年 ", False), ("11", True), (" 月 ", False), ("16", True),
              (" 日至 ", False), ("2026", True), (" 年 ", False), ("12", True), (" 月 ", False), ("27", True),
              (" 日共 ", False), ("6", True), (" 周", False)], line=Pt(20))
    _tb_line([("设计依据、要求及主要内容（可另加附页）：", False)], line=Pt(20))

    _tb_line([("要求：", False)], bold=True, line=Pt(18))
    _tb_line([("分割获得这个平台的支架边缘，测量出这个边缘在这个图像中的角度，换任意其他图片，旋转一定的角度，还是能测量出支架的边缘角度", False)], first=Pt(21), line=Pt(18))

    _tb_line([("难点：", False)], bold=True, line=Pt(18))
    for t in ("（1）场景复杂，各种线条干扰非常多",
              "（2）边缘并不是完全的直线，图像存在一定的形变",
              "（3）支架的颜色也与环境的存在一定的相似而且支架还有涂成其他颜色的可能。"):
        _tb_line([(t, False)], first=Pt(21), line=Pt(18))

    _tb_line([("任务：", False)], bold=True, line=Pt(18))
    for t in ("（1）打印彩色图像，采用实验室电脑实时获取图像，主要解锁海康威视工业相机图像采集技能",
              "（2）对平台进行目标检测，然后对图像进行预处理，尽量只保留支架。图像处理算法",
              "（3）对图像支架进行边缘提取，对不连续的连续化，对其进行角度测量。",
              "（4）联机调试，不同图像旋转角度，然后检测出角度，并给出角度信息。",
              "（5）完成答辩和课程设计报告"):
        _tb_line([(t, False)], first=Pt(21), line=Pt(18))

    for _ in range(3):
        bb = doc.add_paragraph(); bb.paragraph_format.line_spacing = Pt(20)
        bb.paragraph_format.space_before = Pt(0); bb.paragraph_format.space_after = Pt(0)
    _tb_line([("指导教师（签字）：", False), ("                ", True), (" ", False)], line=Pt(20))
    _tb_line([("批准日期：       年   月    日", False)], line=Pt(20))
    page_break(doc)

    # ============ 摘要 ============
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("摘  要"); cjk_font(r, cn="黑体", size=16, bold=True)
    p.paragraph_format.space_after = Pt(12)
    abstract = ("针对钻机抽芯平台作业平台的支架边缘角度测量任务，本文在尽量不使用深度学习的前提下实现了一套完整的经典图像处理系统。"
                "针对现场场景线条干扰多、边缘不连续且并非理想直线、支架颜色与背景相近等难点，提出“ROI 粗定位—CLAHE 预处理—LSD 直线段检测—共线线段连接—加权总体最小二乘拟合—法向梯度亚像素精化—角度输出”的技术路线。"
                "算法先由操作者在平台/支架边缘附近框选 ROI，抑制场景中大量无关直线；再用 LSD 提取亚像素短线段，依据方向差、法向距离和沿边间隙三条判据把断开的线段连成链，用迭代加权 TLS 拟合候选直线并按长度、跨度评分选优；最后沿法向搜索梯度峰值并剔除残差较大的点进行二次拟合，从而减轻不规则边缘带来的角度偏差。"
                "在 7 张 1920×1080 现场图像上全部完成测角，单张耗时约 0.06～0.10 s；将每张图绕中心旋转 −30°～+30°（13 个角度，共 91 次试验）后，测得角度随旋转同向变化，平均绝对误差 0.96°、最大误差 3.47°。"
                "系统还提供海康威视工业相机 MVS SDK 采集、普通 USB 相机后备、实时预览/冻结、ROI 交互框选、一键旋转复测、标注图保存与 CSV 导出功能；已在实验室海康 MV-CE013-50GC 工业相机（GigE，1280×960）上完成真实取流与实时预览验证（手动曝光 16 ms、Gain 0 dB，画面灰度均值约 133），可直接用于实验室答辩演示。结果表明该方法无需训练数据、可解释性强、在 CPU 上实时，适合作为现场快速角度初测手段。")
    para(doc, abstract, size=11.5, line=1.5)
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(10)
    r = p.add_run("关键词："); cjk_font(r, cn="黑体", size=11.5, bold=True)
    r = p.add_run("钻机作业平台；边缘角度测量；LSD 直线段检测；共线连接；总体最小二乘；海康工业相机")
    cjk_font(r, cn="宋体", size=11.5)
    page_break(doc)

    # ============ 目录 ============
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("目  录"); cjk_font(r, cn="黑体", size=16, bold=True)
    p.paragraph_format.space_after = Pt(12)
    p = doc.add_paragraph()
    add_field(p, ' TOC \\o "1-3" \\h \\z \\u ', "（在 Word 中右键此处→更新域，生成目录）")
    page_break(doc)

    # ============ 1 绪论 ============
    head(doc, "第一章  绪论", 1)
    head(doc, "1.1  题目背景与任务", 2)
    para(doc, "钻机抽芯作业在基坑工程中需要搭设钢制作业平台，平台、底座承力钢梁及支架的安装姿态直接关系到钻机受力与人员站立安全。"
              "在工地远程监控或实验室模拟中，常用可见光相机拍摄平台侧面或端部，通过图像测量平台支架边缘相对于图像水平线的倾角，以快速判断平台是否倾斜、沉降或安装不正。"
              "该任务的实质是一个小目标、强干扰场景下的直线边缘方向测量问题，而不是常见的二维码、字符或人脸识别问题。")
    para(doc, "题目要求完成以下工作：（1）打印彩色钻机图像，使用实验室海康威视工业相机实时采集图像，掌握工业相机的接线、上电、MVS 预览、曝光与对焦等基本操作；"
              "（2）对作业平台进行目标检测和区域分割，并做图像预处理，尽量只保留支架区域；（3）对支架边缘做边缘提取，将不连续边缘连续化，并测量其角度；"
              "（4）联机调试：更换不同图像、旋转一定角度后仍能检测出支架边缘角度并输出角度信息；（5）完成答辩和课程设计报告。")
    para(doc, "任务书给出的主要难点有三个：一是场景复杂，脚手架、钢筋、栏杆、标识牌、管材、反光水渍等都含大量直线，容易把检测结果“带偏”；"
              "二是支架边缘并非完全直线，透视、镜头畸变、边缘磨损和拍摄角度会使一条边呈轻微折线或曲线；三是支架与背景颜色接近，支架还可能被涂成其他颜色，基于固定颜色的分割方法并不可靠。"
              "此外，实际拍摄中平台台面/底架可能被管材、工具、人员遮挡，只在部分区段可见。")
    head(doc, "1.2  研究目标与技术指标", 2)
    para(doc, "本文的目标是：在普通 CPU 上，用纯经典图像处理（不使用深度学习、无需训练数据）实现一个可现场运行、可解释、可交互的支架边缘角度测量程序，并给出可复现的实验结果。具体指标如下：")
    for t in ("① 对输入图片（1920×1080 彩色图或实验室相机实时帧）完成读取、显示和预处理；",
              "② 能提取平台/支架边缘上的不连续短线段并将其连接为完整直边，输出相对图像水平轴的角度；",
              "③ 对同一图片做已知角度旋转（−30°～+30°）后，测量值应按已知旋转量变化，平均偏差控制在 1° 量级；",
              "④ 提供界面完成“打开图片/相机采集→框选 ROI→自动测角→旋转复测→保存/导出”的完整闭环，单次测角在 0.2 s 内完成；",
              "⑤ 报告给出算法原理、实现细节、实验数据、误差分析与改进方向，并具备用于答辩的演示素材。"):
        para(doc, t, indent=False, space_after=2)
    head(doc, "1.3  本文工作与技术路线", 2)
    para(doc, "本文的主要工作包括：（1）搭建基于 Tkinter + OpenCV 的桌面测量工具，封装海康威视 MVS Python SDK 实时取流与普通 USB 摄像头后备；"
              "（2）提出面向复杂工业现场的“ROI 粗定位 + LSD + 共线连接 + TLS 拟合 + 梯度精化”测角算法；"
              "（3）在 7 张现场图像上完成全部测角与旋转鲁棒性试验（共 91 次旋转测试），并做无梯度精化的消融对比；"
              "（4）分析失败案例、误差来源和现场使用注意事项，给出答辩演示流程。")
    para(doc, "技术路线可概括为：用“目标的几何属性（直线）”而不是“颜色”或“语义外观”作为主要线索；用“ROI + 最长共线链”解决干扰多的问题；"
              "用“共线线段连接 + TLS 平均”解决边缘不完全连续、不完全直的问题；用“梯度峰值亚像素精化”提高直线定位精度；用“ROI 随图旋转”保证旋转后仍能复测。")
    head(doc, "1.4  报告结构", 2)
    para(doc, "全文共七章：第二章介绍总体方案与难点对策；第三章介绍海康威视工业相机采集；第四章详细介绍支架边缘角度测量算法；"
              "第五章给出 7 张现场图与旋转鲁棒性实验结果；第六章介绍软件使用与实验室操作流程；第七章总结全文并展望改进方向。参考文献与附录列于文后。")

    # ============ 2 总体方案 ============
    head(doc, "第二章  系统总体方案", 1)
    head(doc, "2.1  需求分析与方案比选", 2)
    para(doc, "从图像中测量一条边缘的角度，常见技术路线有：① 颜色/阈值分割后求轮廓再拟合直线；② Canny 边缘 + Hough 直线变换；③ LSD 直线段检测 + 几何融合；④ 语义分割/目标检测网络；⑤ 边缘梯度 + RANSAC 拟合。"
              "路线①依赖颜色与背景分离，而题目明确指出支架颜色与背景相似且可能被涂成其他颜色，容易失效；②的 Hough 变换在强纹理图像上会产生大量“贯穿整幅图”的虚假高票直线（实测在 960×540 图上参数稍低时会得到上千条候选），且角度量化受投票网格限制；"
              "④需要大量标注数据与 GPU 训练，现场只有 7 张图且老师明确要求尽量不用深度学习；⑤的 RANSAC 能抗外点，但仍需先把搜索范围约束在目标边缘附近，否则仍会被栏杆、脚手架直线淹没。")
    para(doc, "因此本文选择“人工粗定位 ROI + 经典梯度/线段检测 + 几何连接 + 最小二乘拟合”的路线：ROI 是一种人机协同的目标区域检测——操作者只需用鼠标框住平台/支架边缘附近的大致区域，不需要精确点选，后续的线段检测、共线连接、候选评分和角度计算全部自动完成。"
              "这样既避开了全场景多直线干扰，又保留了算法对光照、颜色变化不敏感的优点。")
    head(doc, "2.2  难点与本方案的对策", 2)
    table(doc, "表 2-1  任务难点、技术对策与验证方式",
          ["任务难点", "本方案对策", "验证方式 / 效果"],
          [["场景直线干扰非常多", "操作者框选 ROI 缩小搜索域；LSD 后按共线判据连链；候选按总长度与跨度评分，只保留一条最优链", "094540 图全图 LSD 得 2497 条原始线段、634 条≥14 px；ROI 内连接后仅 2 条内点段参与最终拟合"],
           ["边缘不完全连续、不完全是直线", "共线线段连接（角度≤7°、法向距≤9 px、沿向间隙≤75 px）；迭代加权 TLS 拟合 + 残差剔除；法向梯度峰值亚像素精化", "7 图均可输出角度；旋转试验 MAE 0.96°"],
           ["颜色接近、支架可能改色", "不使用颜色分割/颜色阈值；全部基于灰度、梯度与几何关系", "7 张图光照、色温、表面材质（锈蚀、湿润、反光）各异仍可用"],
           ["图像旋转后角度改变", "角度定义不含方向先验；旋转后 ROI 随图像同步变换，重新检测拟合；界面可±5°/±15°一键演示", "−30°～+30° 共 91 次试验，角度随旋转同向变化"],
           ["平台可能被遮挡，只有局部边缘可见", "允许 ROI 只框取可见的一段清晰边缘；用局部拟合跨度与内点段数评估可信度，短边/低支持度时人工复核", "094540 仅 2 条内点段、跨度 293 px，误差相对较大（MAE 1.73°），在报告中如实说明"]],
          [3.2, 7.4, 5.8], font_size=8.6)
    head(doc, "2.3  系统组成与开发环境", 2)
    para(doc, "系统由图像获取层、算法层和人机交互层组成。图像获取层支持三种来源：① 海康威视工业相机（MVS Python SDK）；② 普通 USB/笔记本摄像头（OpenCV VideoCapture 后备）；③ 本地图片（含打印照片的翻拍图、老师提供的图片）。"
              "算法层为独立的 platform_angle.py，可被 GUI、批处理实验脚本和命令行调用。交互层为 Tkinter 桌面程序 measure_app.py，负责显示、框选 ROI、测量、旋转复测、保存和导出。")
    para(doc, "开发环境：Windows 11，Python 3.12，OpenCV 4.12，NumPy，Pillow（Tkinter 显示），Matplotlib（实验图表）；全部为 CPU 计算，不依赖 GPU 或深度学习框架。")
    head(doc, "2.4  总体处理流程", 2)
    para(doc, "系统总体流程如图 1-1 所示，可分为七个环节：图像获取 → ROI 粗定位 → 预处理 → LSD 直线段检测 → 共线连接与拟合 → 梯度精化 → 角度计算与输出。"
              "其中第 2、5、6 步分别对应题目中的“目标检测/区域分割”“边缘连续化”与“角度测量”。")
    figure(doc, "fig1_pipeline.png", 15.8, "图 1-1  钻机平台边缘角度测量总体流程（自制）")

    # ============ 3 相机采集 ============
    head(doc, "第三章  海康威视工业相机图像采集", 1)
    head(doc, "3.1  工业相机接线与 MVS 基本操作", 2)
    para(doc, "实验室使用的是海康机器人面阵工业相机，接口为 GigE 千兆网口或 USB3.0。以 GigE 相机为例，基本步骤为：① 用专用网线将相机接到电脑网口，接通 12 V 电源；② 在 MVS 客户端中刷新设备列表，按实验室给定的网段为相机配置 IP，使相机与电脑网卡在同一子网；③ 打开相机，调整曝光时间（ExposureTime）与增益（Gain），避免打印纸反光造成过曝；④ 调整镜头光圈与对焦，使平台边缘清晰；⑤ 关闭自动白平衡/自动曝光锁定后采集，保存图片。")
    para(doc, "相机采集的图像为 1920×1080 左右的分辨率。图像顶部叠加了设备编号与时间戳（OSD），它们包含大量字符边缘，若不处理会被 LSD 当成线段干扰，因此算法中默认屏蔽图像顶部 10% 高度的区域，不参与边缘检测。")
    head(doc, "3.2  MVS Python SDK 取流流程", 2)
    para(doc, "海康机器人 MVS 安装包自带 Python 示例工程，其核心是 ctypes 封装的 MvCameraControl_class.py（位于 MVS 安装目录的开发示例 MvImport 文件夹中）。"
              "本文将其封装为 hik_camera.py 的 HikCamera 类，主要调用链为：")
    code_block(doc, "MvCamera.MV_CC_Initialize()\n"
                    "MvCamera.MV_CC_EnumDevices(MV_GIGE_DEVICE | MV_USB_DEVICE, stDevList)\n"
                    "stDeviceInfo = cast(stDevList.pDeviceInfo[0], POINTER(MV_CC_DEVICE_INFO)).contents\n"
                    "cam = MvCamera();  cam.MV_CC_CreateHandle(stDeviceInfo)\n"
                    "cam.MV_CC_OpenDevice(MV_ACCESS_Exclusive, 0)\n"
                    "nPkt = cam.MV_CC_GetOptimalPacketSize(); cam.MV_CC_SetIntValue('GevSCPSPacketSize', int(nPkt))\n"
                    "cam.MV_CC_SetEnumValue('TriggerMode', 0)\n"
                    "cam.MV_CC_SetEnumValue('PixelFormat', PixelType_Gvsp_RGB8_Packed)   # 实测 0x02180014\n"
                    "cam.MV_CC_SetEnumValue('ExposureAuto', 0); cam.MV_CC_SetFloatValue('Gain', 0.0)\n"
                    "cam.MV_CC_SetFloatValue('ExposureTime', 16000.0)\n"
                    "cam.MV_CC_StartGrabbing()\n"
                    "ret = cam.MV_CC_GetImageBuffer(stOutFrame, 1000)   # 1280x960, RGB8, 3686400 bytes\n"
                    "arr = np.ctypeslib.as_array(stOutFrame.pBufAddr, shape=(n,)).copy()\n"
                    "cam.MV_CC_FreeImageBuffer(stOutFrame)\n"
                    "cam.MV_CC_StopGrabbing(); cam.MV_CC_CloseDevice(); cam.MV_CC_DestroyHandle(); MvCamera.MV_CC_Finalize()")
    para(doc, "取流后将缓冲区数据转为 NumPy 数组即得到 OpenCV 可直接处理的 BGR 图像；界面用 Tkinter 的 after 定时器周期性调用 read() 刷新预览，点击“冻结当前帧”时停止预览并把该帧作为待测图像。"
              "若电脑未识别到海康相机或 MVS 未安装，程序会弹出错误提示；此时可改用普通 USB 摄像头或直接打开图片，算法部分完全相同。")
    para(doc, "实验室实机验证（2026-12-24）：相机型号 MV-CE013-50GC，序列号 XXXXXXXXXXXX，GigE Vision，IP 192.168.1.253；主机以太网口设为 192.168.1.250/24 后 ping 通（约 1 ms）。安装官方 MVS V5.1.2（SDK 版本 0x04090102）后，SDK 枚举到 1 台设备，设为 RGB8_Packed 后取流成功，帧尺寸 1280×960、每像素 3 字节、PayloadSize=3,686,400 字节。实测相机默认自动曝光（约 4.3 ms）画面偏暗（灰度均值约 11）；改为手动曝光 Gain=0 dB、ExposureTime=16 ms 后画面均值约 133，并在 open() 中读若干帧按画面均值自适应调整曝光（合格区间 70～190）。实时预览界面截图见 solution/docs/app_live_camera.png。"
              "若电脑未识别到海康相机或 MVS 未安装，程序会弹出错误提示；此时可改用普通 USB 摄像头或直接打开图片，算法部分完全相同。")
    head(doc, "3.3  采集注意事项", 2)
    for t in ("对焦：打印纸上的细小纹理不要成为主要边缘；建议让平台边缘清晰、背景适当虚化，可减少无用短线段。",
              "曝光：湿钢台面反光强烈，可适当降低曝光/增益或调整布光角度，避免高光溢出把边缘“洗掉”。",
              "视角：尽量使相机光轴近似垂直于平台边缘所在平面（正对拍摄），既能减少透视变形，也便于读数；旋转实验时固定相机，仅转动打印纸。",
              "分辨率：使用相机全分辨率采集；算法内部会统一缩放到 960×540 工作尺度处理，原图仍完整保留用于标注。",
              "OSD：相机自带的编号/时间戳覆盖层不可关闭时，算法默认屏蔽顶部 OSD 区域；如果图像上下翻转或加白边，需要在 rois.json 中调整 ROI/OSD 参数。"):
        para(doc, "• " + t, indent=False, size=11, space_after=2)

    # ============ 4 算法 ============
    head(doc, "第四章  平台支架边缘角度测量算法", 1)
    head(doc, "4.1  目标定义与 ROI 粗定位", 2)
    para(doc, "本文要测的物理量定义为：作业平台钢制台面或承力支架上一条可见长直边在图像平面中的方向角 α，规定以图像水平向右为 0°，逆时针（向上倾斜）为正，向下倾斜为负，取值范围 (−90°, 90°]。"
              "角度只描述该边缘在图像中的方向，并不等同于平台在真实三维空间中的倾角；若需换算真实倾角，还须做相机内参标定与平面单应性校正。")
    para(doc, "目标检测/粗定位采用 ROI 框选：操作者在图像上拖拽一个矩形框，框住要测边缘及其附近区域。ROI 不必紧贴边缘（可宽可窄），只要把目标边包含在内且尽量不包含其他强直线即可。"
              "程序把 ROI 内（线段中点落在多边形内部）的 LSD 线段作为候选，再用最长共线链评分自动选出目标；ROI 之外的所有线段一概不参与，这就相当于先在场景中把“平台支架”这一目标区域分割出来，再只对目标区域做精细处理。")
    para(doc, "本文 7 张图使用的 ROI（960×540 工作坐标）与目标边如表 4-1 所示。需要说明：其中 3 张图（113147 的台面被泥土/管件遮挡、094756 的台面被工具遮挡、110403 的反光台面边界较模糊）以钻机底座承力钢梁/台面可见直边作为替代目标，它们同属平台结构的支架边缘；所有 ROI 都是操作者在原图分辨率下按“属于平台结构、边缘清晰、可见长度尽量长”的原则框选的。")
    table(doc, "表 4-1  7 张现场图的 ROI 与目标边缘说明",
          ["#", "图片", "目标边缘", "ROI（x1,y1,x2,y2）@960×540"],
          [["1", "20261218_144915", "上层锈蚀钢台面前缘", "220,385,850,430"],
           ["2", "20261219_110403", "湿钢台面前缘（反光边界）", "430,345,780,380"],
           ["3", "20261219_113147", "钻机底座承力钢梁下缘（平台支架）", "380,235,580,280"],
           ["4", "20261221_094538", "平台台面前侧直边", "480,430,950,475"],
           ["5", "20261221_094540", "钻机平台矩形钢台面前缘", "340,380,640,415"],
           ["6", "20261221_094756", "钻机底座支架前侧钢梁上缘", "430,270,700,320"],
           ["7", "20261221_094845", "平台台面大钢板前缘", "45,360,350,400"]],
          [0.6, 3.3, 6.4, 5.7], font_size=8.8)
    head(doc, "4.2  图像预处理", 2)
    para(doc, "预处理在 960×540 工作图像上进行，目标是在尽量保留边缘位置的同时压制噪声与无用纹理：① 将原始 BGR 图转换为灰度图；② 屏蔽顶部 10% 高度的 OSD 区域，不参与线段检测；"
              "③ 用 GaussianBlur(5×5, σ=1.0) 抑制细碎噪声；④ 用限制对比度自适应直方图均衡（CLAHE，clipLimit=2.0，8×8 网格）增强局部对比度，使湿滑、低对比度的钢边更清晰；"
              "⑤ 再做一次 GaussianBlur(3×3, σ=0.8) 以稳定 LSD 的梯度计算。CLAHE 只改变对比度，不移动边缘位置，因此对角度测量没有几何偏差。")
    head(doc, "4.3  LSD 直线段检测", 2)
    para(doc, "LSD（Line Segment Detector）由 Von Gioi 等提出，是一种无参数的亚像素直线段检测算法[1]。它在每个像素计算梯度方向与梯度幅值，将方向相近的相邻像素聚合成区域，"
              "再用矩形近似该区域并检验其“矩形化程度”，通过对比度准则与亥姆霍兹原理控制虚警，最后对每个区域拟合最小外接矩形并输出一条带方向、长度与亚像素端点的线段。"
              "与 Canny+Hough 相比，LSD 直接得到线段端点、无需累加器投票，不存在角度网格量化误差，且对边缘不连续不敏感（不连续会被输出为多条短线段，正好适合后续“共线连接”）。")
    para(doc, "本文使用 OpenCV 的 cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD).detect()，过滤掉长度小于 14 px（工作尺度）的极短线段以及中点落在 OSD 区域的线段。"
              "以 20261221_094540.jpg 为例，全图检测到 2497 条原始线段，其中长≥14 px 的有 634 条——可见如果直接在整幅图上找“最长直线”，必然被脚手架、栏杆、标牌等干扰主导；这从数据上说明了 ROI 粗定位与共线链评分的必要性。")
    head(doc, "4.4  不连续边缘的共线连接", 2)
    para(doc, "设第 i 条线段的方向角为 a_i、长度为 L_i，其端点为 p1、p2。以某条线段的中点 (x0,y0) 和单位方向 (vx,vy) 建立候选直线，定义线段与直线的方向差和端点到直线的法向距离：")
    para(doc, "Δa = min(|a_i − a| mod 180°, 180° − |a_i − a| mod 180°)，  d⊥ = |−(p_x − x0)·vy + (p_y − y0)·vx|", indent=False, align=WD_ALIGN_PARAGRAPH.CENTER, size=11)
    para(doc, "当 Δa ≤ 7°、线段两个端点及中点到直线的距离均 ≤ 9 px、且线段在直线方向投影与当前链的间隙 ≤ 75 px 时，认为该线段与候选直线共线并可以连入同一条链；"
              "若间隙过大则把链断开（防止把标牌底边、另一条管道边误连到同一直线）。把每条线段依次作为种子执行上述过程，得到若干候选链；对每条链用其所有端点做总体最小二乘（TLS）直线拟合，再重新收集内点并迭代 3 次，直到内点集稳定。"
              "TLS 最小化的是各点到直线的垂直距离平方和，其方向向量就是散射矩阵最小特征值对应的特征向量，等价于主成分方向；相比普通 y=kx+b 回归，它不会因直线接近垂直而失效。")
    para(doc, "候选链按“总内点长度 + 0.5×沿向跨度”评分：这个分数既奖励线段多（连续性好），也奖励覆盖范围长（角度估计更稳）。在紧 ROI 中得分最高者即目标边缘。无 ROI 的全自动模式还额外乘上位置先验（中点要落在图像下半部、方向接近水平），但本文发现该自动先验在复杂背景中仅 2/7 能与 ROI 基准一致（见 5.5 节），因此正式流程采用操作者 ROI 粗定位。")
    head(doc, "4.5  法向梯度精化与角度计算", 2)
    para(doc, "LSD 的端点与拟合直线之间可能有 1～2 px 的偏差，且边缘附近的纹理、反光可能使不同旋转角下选中的短线段端点略有不同。为提高直线的位置与方向精度，本文在粗拟合直线两侧做法向梯度峰值搜索：")
    para(doc, "沿拟合线方向每隔 1.5 px 取一个采样点，在其法向 ±4.5 px 范围内以 0.5 px 为步长搜索 |∇I·n| 最大处；丢弃梯度幅值小于 8 的采样点；对所有峰值点做 TLS 拟合，剔除垂直残差大于 1.2 px 的点后重新拟合，迭代 3 次。", indent=False)
    para(doc, "最终拟合直线的单位方向向量 (vx,vy) 满足 vx>0，则角度为：α = atan2(−vy, vx)，并归一化到 (−90°, 90°]。其中负号是因为图像坐标 y 轴向下，而角度定义取逆时针为正（数学坐标 y 轴向上）。若图像绕中心逆时针旋转 θ，边缘方向在数学坐标下也增加 θ，故理论上有 α_rot = α0 + θ（超过 90° 时按 180° 周期归一化）。")
    head(doc, "4.6  算法复杂度与实时性", 2)
    para(doc, "设 ROI 内过滤后的 LSD 线段数为 N（典型 10～30 条），每条线段作为种子执行一次链搜索，每次搜索与拟合为 O(N log N) 量级；N 很小时可忽略。实测在普通 CPU 上，一张 1920×1080 图像缩到 960×540 后完整处理（含 LSD、连接、拟合、精化、绘制）耗时 0.06～0.10 s，界面预览与测量无需 GPU 即可流畅运行。")

    # ============ 5 实验 ============
    head(doc, "第五章  实验与结果分析", 1)
    head(doc, "5.1  实验数据与评价指标", 2)
    para(doc, "实验数据为题目文件夹中的 7 张现场彩色图像，分辨率均为 1920×1080，编号与拍摄时间由图像顶部 OSD 给出（DH23、DH49、DH96、DH08、DH66、DH59、DH63），拍摄时间为 2026-12-18 至 2026-12-21。"
              "这些图像包含逆光、雨雾、湿钢反光、泥土飞溅、人员遮挡、管材交叉等典型现场干扰，能较好地检验算法的鲁棒性。")
    para(doc, "评价指标有两个：① 单张图的测量角度 α（单位度）与参与最终拟合的内点线段数、拟合跨度（像素）、边缘支持度；② 旋转鲁棒性：把原图绕中心逆时针旋转 θ（θ 取 −30°、−25°、…、0°、…、+30° 共 13 个值，OpenCV warpAffine，边界镜像填充），ROI 四角按同一仿射矩阵变换后重新测量得 α_rot，定义误差 e = α_rot − (α0 + θ)（按 180° 周期归一化到 (−90°,90°]），统计平均绝对误差 MAE 与最大误差。")
    head(doc, "5.2  七张现场图的测角结果", 2)
    with open(os.path.join(RES, "results.csv"), encoding="utf-8-sig") as f:
        import csv
        rows = list(csv.DictReader(f))
    trs = [[str(r["no"]), r["file"], r["target"], "%+.2f" % float(r["angle_deg"]), r["span_px_orig"], r["n_inlier_segments"], r["support"]] for r in rows]
    table(doc, "表 5-1  7 张现场图的边缘角度测量结果",
          ["#", "图片", "目标边缘", "α/(°)", "跨度/px", "内点段", "支持度"], trs,
          [0.55, 2.55, 5.15, 1.2, 1.4, 1.25, 1.15], font_size=7.9)
    para(doc, "结果表显示：7 张图均成功测出支架/台面边缘角度，角度范围为 −4.07°～+4.29°（均在水平线附近数度以内，符合“立在地面的钢台面大致水平、略有透视倾斜”的直观看感）。"
              "其中 094540 图采用 146 px（原图 293 px）的短边，内点段仅 2 条但支持度高达 0.94，拟合跨度短意味着其角度不确定度自然更大；094845 图的大钢板前缘跨度 600 px、内点 6 段、支持度 0.75，结果较稳健。"
              "图 5-1 给出了全部 7 张图的最终标识别结果：红线为最终拟合的支架边缘，方块为两端点，绿线为参与拟合的共线段，黄框为 ROI。")
    figure(doc, "fig3_results_grid.png", 16.0, "图 5-1  7 张现场图的 ROI、共线内点与最终拟合边缘（自制）")
    para(doc, "图 5-2 以 094540 图为例给出算法各阶段的可视化：原始图→灰度+CLAHE→LSD 原始线段（青色）→ROI 内共线连接与最终拟合。"
              "可以看到全图 LSD 的 634 条长线段中绝大多数属于树木、栏杆、标尺文字、地面纹理，如果直接在全图做直线拟合会被这些干扰淹没；而在 ROI 内经过共线连接后只保留真正共线的少量线段，拟合结果稳定落在钢台面前缘上。")
    figure(doc, "fig2_steps.png", 16.0, "图 5-2  典型图像（20261221_094540）的处理过程：预处理、LSD 原始线段与最终结果（自制）")
    head(doc, "5.3  旋转鲁棒性实验", 2)
    para(doc, "按 5.1 节方法对 7 张图各旋转 13 个角度，共完成 91 次独立测量。每张图的基准角 α0、平均绝对误差 MAE 与最大误差如表 5-2 所示；实测角度与理论 α0+θ 的对比曲线及误差曲线见图 5-3。")
    summary = json.load(open(os.path.join(RES, "summary.json"), encoding="utf-8"))
    trs2 = []
    for name in sorted(summary["per_image"]):
        s = summary["per_image"][name]
        trs2.append([name, "%+.2f" % s["base_angle_deg"], "%.2f" % s["mae_deg"], "%.2f" % s["max_abs_err_deg"]])
    trs2.append(["合计（91 次）", "—", "%.2f" % summary["overall"]["mae_deg"], "%.2f" % summary["overall"]["max_abs_err_deg"]])
    table(doc, "表 5-2  旋转鲁棒性试验统计（每张图 13 个旋转角）",
          ["图片", "基准角 α0/(°)", "MAE/(°)", "最大绝对误差/(°)"], trs2,
          [4.3, 3.0, 2.8, 4.2], font_size=9)
    figure(doc, "fig4_rotation.png", 16.0, "图 5-3  旋转复测结果：(a) 实测角与理论 α0+θ 对比；(b) 误差 e 随旋转角的变化（自制）")
    para(doc, "由图 5-3 可见，7 条实测曲线均与虚线（理论值）基本平行且斜率为 1，说明算法并没有把“水平线”当作默认答案，而是真正测量边缘方向并随图像旋转同向变化（这部分重合的虚线是 7 张图各自的 α0+θ）。"
              "整体 MAE 为 0.96°，最大绝对误差 3.47°。误差较小于 1° 的图像有 094845（0.42°）、110403（0.49°）、094538（0.64°）；误差相对较大的为 094540（1.73°，最大 2.70°）与 094756（1.14°，最大 3.47°）。"
              "原因在于这两张图的 ROI 内目标边较短（094540 跨度 293 px、内点段仅 2），或旋转插值后短线段端点归属发生变化，导致拟合直线的微小方向偏移；094540 的直线本身稍带弯曲/反光，不同旋转角度下梯度峰值可能被吸附到边缘的不同亚像素侧。")
    head(doc, "5.4  消融对比：是否使用梯度精化", 2)
    abl = json.load(open(os.path.join(RES, "ablation.json"), encoding="utf-8"))
    trs3 = [["仅 LSD 共线链 + TLS 拟合（不精化）", "%.3f" % abl["raw_lsd_tls"]["overall_mae"], "%.3f" % abl["raw_lsd_tls"]["overall_max"]],
            ["LSD 共线链 + TLS + 法向梯度精化（本文）", "%.3f" % abl["gradient_refine"]["overall_mae"], "%.3f" % abl["gradient_refine"]["overall_max"]]]
    table(doc, "表 5-3  梯度精化消融对比（同一 ROI 与同一 91 次旋转试验）",
          ["方案", "MAE/(°)", "最大误差/(°)"], trs3, [8.0, 3.0, 3.2], font_size=9)
    para(doc, "可见梯度精化使 91 次旋转试验的平均绝对误差由 1.058° 降到 0.957°（约改善 0.10°），但最大误差由 2.900° 略增为 3.466°。"
              "这说明梯度精化对绝大多数样本能更准确地落在真实灰度边缘上，但在短边、反光或边缘弯曲处可能吸附到不同的亚像素局部极值；因此它并不是“越精化一定越好”，实际系统保留该步骤但同时对短边/低支持度结果给出人工复核提示。")
    head(doc, "5.5  无 ROI 全自动模式与失败案例分析", 2)
    para(doc, "为检验“不给 ROI、全图自动选边”的可行性，本文关闭 ROI 限制并启用全图候选评分（仅按长度/位置/水平先验）。在 7 张图上，只有 20261218_144915（给出 +0.88°，与 ROI 基准一致）和 20261221_094538（−0.91°，一致）共 2 张选中正确边缘；其余 5 张分别选中了脚手架（113147）、湿钢反光纹理（110403）、背景护栏（094540、094845）或管材（094756）。")
    para(doc, "典型失败原因如下：（1）场景中真正平台的边缘长度不如背景栏杆/脚手架线长；（2）湿钢表面反光形成的亮带有很强的直线梯度，与真实边缘同色同质； （3）台面被工具、管材、泥土遮挡时目标边不完整，最长链漂移到别的直线上。"
              "这从实验上说明：在当前任务的数据条件下，“全场景全自动语义级目标检测”用纯传统方法很难稳定解决；采用操作者框选 ROI 的半自动方式更符合现场实际（操作者知道哪条边是平台支架），同时仍然满足“自动提取边缘、连续性连接、角度测量”的核心要求。")
    head(doc, "5.6  误差来源与适用范围", 2)
    for t in ("① 图像透视与镜头畸变：相机光轴不垂直平台平面时，矩形台面呈梯形，同一条边在画面不同位置方向不同，本文用整条可见边拟合出的平均方向，只代表“图像平面内”的边缘角度；",
              "② 边缘非直/弯曲：钢边磨损、反光、锈蚀会造成灰度边缘锯齿状起伏，LSD 将其拆成多段近似共线短段，TLS 拟合会给出一条平均直线，其角度与“任意两点的局部切线角”可能相差 0.5°～2°；",
              "③ 亚像素定位与旋转插值：warpAffine 重采样会轻微改变梯度分布与 LSD 端点归属，短边影响更大；",
              "④ ROI 选取：ROI 内混入其他直线（如管道、标牌底边）时，候选评分可能误选更长的那条，因此现场应把 ROI 框在目标边缘附近且避开平行强边；",
              "⑤ OSD/水印：顶部编号与时间戳字符会形成大量短线段，若未被屏蔽或图像经裁剪/拼接改变了其位置，需要相应调整屏蔽区域。"):
        para(doc, t, indent=False, size=11, space_after=2)
    para(doc, "适用范围：边缘与背景有可辨认灰度/梯度对比、目标边长在图像中大于约 100 px、只要求图像平面内方向角且允许 ±1°～±3° 误差的快速初测场景。若需要真实三维倾角的定量测量（精度 0.1° 级），应增加相机标定、单应性校正，并采用更高分辨率/更长焦距镜头与受控光照。")

    # ============ 6 软件与实验室操作 ============
    head(doc, "第六章  软件设计、实验室操作与答辩流程", 1)
    head(doc, "6.1  桌面工具功能与界面", 2)
    para(doc, "桌面工具 measure_app.py 基于 Tkinter 编写，界面左侧为 960×540 图像显示区，右侧为“测量结果”“图像来源”“框选 ROI 自动测角 / 旋转演示”“本次测量记录”四个区域。界面运行截图如图 6-1 所示。操作者只需三步：打开图片或采集冻结 → 在图上拖一个矩形 ROI → 读取右侧角度；旋转按钮与保存/导出按钮在同一界面完成全部演示。")
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(os.path.join(HERE, "docs", "app_screenshot.png"), width=Cm(15.8))
    caption(doc, "图 6-1  测量工具运行界面（094540 图，测得 α=−0.28°）")
    head(doc, "6.2  实验室现场操作步骤", 2)
    steps = [
        "把笔记本接到实验室海康相机（或先打开 MVS 确认相机能出图），在 MVS 里完成对焦、曝光调整；",
        "双击“启动_角度测量工具.bat”，点“海康相机”，看到实时预览；调整打印图片的位置/角度使平台边缘清晰，点击“冻结当前帧（拍照）”；",
        "在左侧图像上按住鼠标左键拖一个矩形 ROI，框住平台/支架要测的那条直边；右侧显示 α、内点段数、跨度；",
        "点 +15°（或 −15°）记录旋转后的角度；再点复位。也可把打印纸手动旋转一个角度后重新用相机拍，重新框 ROI 测角；",
        "点“保存标注图”保存结果截图；点“导出 CSV”保存本次测量记录；",
        "若老师给了新的图片：点“打开图片…”直接选择该文件，重新框 ROI 即可；处理流程与上述完全相同。",
    ]
    for i, st in enumerate(steps, 1):
        para(doc, "%d. %s" % (i, st), indent=False, size=11.5, space_after=3)
    head(doc, "6.3  答辩演示脚本（约 3 分钟）", 2)
    for t in ("① 开场：说明题目与难点（干扰线多、边缘不直、颜色相近、存在遮挡），强调本方案全程经典 CV、不使用深度学习；",
              "② 演示：打开 094540 图 → 鼠标框选台面前缘 → 得到 α≈−0.28°，解释红线（拟合边）、绿线（共线段）、黄框（ROI）；",
              "③ 旋转：点 +15° → 显示 α≈+17.34°，与理论值 +14.72° 偏差约 2.6°；复位回 −0.28°；说明角度随旋转同向改变；",
              "④ 换图：打开 094845 图并框选大钢板前缘 → α≈−3.15°；说明换图后不需要改参数；",
              "⑤ 总结：给出 7 图结果表与 91 次旋转试验 MAE 0.96° 的统计，说明 ROI 粗定位 + 共线连接的有效性，并如实说明全自动无 ROI 仅 2/7 成功、短边误差较大及后续改进方向。"):
        para(doc, t, indent=False, size=11.5, space_after=3)

    # ============ 7 结论 ============
    head(doc, "第七章  结论与展望", 1)
    head(doc, "7.1  结论", 2)
    para(doc, "本文围绕“钻机抽芯平台作业平台支架边缘角度测量”任务，完成了一套不依赖深度学习的经典图像处理解决方案，得到以下结论：")
    for t in ("（1）以 LSD 亚像素直线段检测为基础，通过方向差≤7°、法向距离≤9 px、间隙≤75 px 的共线连接，可以把不连续的支架边缘短线段连成稳定直线链，再用 TLS 拟合得到角度；对 7 张现场复杂图像均成功给出测量结果；",
              "（2）用“ROI 粗定位 + 最长共线链评分”解决强干扰问题：全图 LSD 虽有数百条长线段，但 ROI 内最终参与拟合的仅为少量真正共线的线段，结果可视化清楚、可解释；",
              "（3）旋转鲁棒性试验（7 图 × 13 个角度 = 91 次）平均绝对误差 0.96°、最大误差 3.47°，说明测量结果随图像旋转按几何规律变化，而非把图像水平当默认答案；",
              "（4）梯度亚像素精化使平均误差略有改善（1.058°→0.957°）但会增大个别短边样本的最大误差，需结合跨度/支持度判断可信度；",
              "（5）全自动无 ROI 的纯传统方法在当前复杂场景下仅 2/7 正确，说明语义级全自动目标检测仍是难点；本文采用操作者 ROI 粗定位 + 自动精测量的半自动方案更稳健，也符合“尽量不用深度学习”的要求。"):
        para(doc, t, indent=False, size=11.5, space_after=3)
    head(doc, "7.2  不足与改进方向", 2)
    for t in ("① 目标区域粗定位目前依赖操作者 ROI；后续可尝试用轻量颜色/纹理分割、直线结构投票或模板匹配做自动 ROI 建议，但仍应保留人工复核；",
              "② 角度仅代表图像平面的边缘方向，若需真实空间倾角，应加入棋盘格/圆点标定与单应性变换，将像素直线反投影到平台平面；",
              "③ 对弯曲边缘可研究分段共线拟合（如按弧长分段拟合再取平均）、二次曲线拟合或基于边缘点云的整体朝向估计；",
              "④ 可结合 RANSAC 提高对残余离群线段的鲁棒性，或对 ROI 内点到直线的支持度做更精细评分，降低短边误差；",
              "⑤ 相机采集已在实验室海康 MV-CE013-50GC 上实测通过（GigE 1280×960、MVS V5.1.2、16 ms/0 dB 曝光），后续可补充相机内参标定、镜头畸变校正与真实平台倾角换算。"):
        para(doc, t, indent=False, size=11.5, space_after=3)

    # ============ 参考文献 ============
    head(doc, "参考文献", 1)
    refs = [
        "Von Gioi R G, Jakubowicz J, Morel J M, Randall G. LSD: A fast line segment detector with a false detection control[J]. IEEE Transactions on Pattern Analysis and Machine Intelligence, 2010, 32(4): 722-732. DOI: 10.1109/TPAMI.2008.300.",
        "Canny J. A computational approach to edge detection[J]. IEEE Transactions on Pattern Analysis and Machine Intelligence, 1986, 8(6): 679-698. DOI: 10.1109/TPAMI.1986.4767851.",
        "Fischler M A, Bolles R C. Random sample consensus: a paradigm for model fitting with applications to image analysis and automated cartography[J]. Communications of the ACM, 1981, 24(6): 381-395. DOI: 10.1145/358669.358692.",
        "Hough P V C. Method and means for recognizing complex patterns: US3069654[P]. 1962-12-18.",
        "Zuiderveld K. Contrast limited adaptive histogram equalization[C]//Graphics Gems IV. San Diego: Academic Press, 1994: 474-485.",
        "Bradski G. The OpenCV library[J]. Dr. Dobb's Journal of Software Tools, 2000, 25(11): 120, 122-125.",
        "Hartley R, Zisserman A. Multiple view geometry in computer vision[M]. 2nd ed. Cambridge: Cambridge University Press, 2004.",
        "OpenCV. OpenCV 4.x documentation: line segment detector and Hough line transform[EB/OL]. https://docs.opencv.org/4.x/ (accessed 2026-12-22).",
        "Hikrobot. Machine vision software download: MVS client[EB/OL]. https://www.hikrobotics.com/en/machinevision/service/download/ (accessed 2026-12-22).",
    ]
    for i, r in enumerate(refs, 1):
        p = doc.add_paragraph()
        rr = p.add_run("[%d] %s" % (i, r))
        cjk_font(rr, cn="宋体", size=9.5)
        pf = p.paragraph_format; pf.left_indent = Cm(0.75); pf.first_line_indent = Cm(-0.75)
        pf.line_spacing = 1.2; pf.space_after = Pt(2); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    # ============ 附录 ============
    doc.add_page_break()
    head(doc, "附录 A  核心程序与数据文件说明", 1)
    para(doc, "全部程序、结果表格与标注图已随报告提交，位于 solution 目录。以下列出核心文件与主要函数。", indent=True)
    table(doc, "表 A-1  交付程序文件清单",
          ["文件", "作用"],
          [["platform_angle.py", "核心算法：预处理、LSD、共线链、TLS、梯度精化、角度与绘制"],
           ["measure_app.py", "Tkinter 交互工具：打开图片/相机、框选 ROI、旋转复测、保存与导出"],
           ["hik_camera.py", "海康威视 MVS Python SDK 采集封装（HikCamera）及 USB 相机后备（UsbCamera）"],
           ["run_experiments.py", "批量复现 7 图测角与 91 次旋转试验，输出 results/*.csv、summary.json"],
           ["make_figures.py", "生成报告插图"],
           ["rois.json", "7 张现场图的 ROI 与目标边缘说明"],
           ["results/annotated", "7 张最终标注结果图（1920×1080）"],
           ["results/rotation_results.csv", "91 次旋转试验明细（含每角度测量值、理论值、误差）"]],
          [4.2, 12.2], font_size=9)
    head(doc, "A.1  直线拟合与角度计算的核心代码", 2)
    code_block(doc, "def _line_angle(dx, dy):\n"
                    "    a = math.degrees(math.atan2(-dy, dx))\n"
                    "    if a > 90: a -= 180\n"
                    "    if a <= -90: a += 180\n"
                    "    return a\n\n"
                    "def _fit(segs):                     # 加权 TLS：对全部端点做正交距离最小二乘\n"
                    "    pts = []\n"
                    "    for s in segs: pts += [(s['x1'], s['y1']), (s['x2'], s['y2'])]\n"
                    "    vx, vy, x0, y0 = cv2.fitLine(np.array(pts, np.float32), cv2.DIST_L2, 0, .01, .01).ravel()\n"
                    "    if vx < 0: vx, vy = -vx, -vy\n"
                    "    return float(x0), float(y0), float(vx), float(vy)\n\n"
                    "# 共线判据：方向差<=7°、端点到直线最大距离<=9 px、沿直线投影间隙<=75 px\n"
                    "# 链评分：score = total_len(inliers) + 0.5 * span；取最高分为目标边\n")
    head(doc, "A.2  界面操作与结果复现", 2)
    para(doc, "双击“启动_角度测量工具.bat”即可打开图形界面；双击“重跑全部实验.bat”可重新执行 run_experiments.py 与 make_figures.py，生成 results 与 figures 下全部结果。所有随机图像旋转均由程序按固定角度序列生成，可完全复现。")

    doc.save(OUT)
    print("saved:", OUT)


if __name__ == "__main__":
    main()
