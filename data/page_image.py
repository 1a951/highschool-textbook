"""仿真课本内页图生成器。

为每个章节生成一张「仿真课本内页」SVG（矢量图，浏览器直接渲染），
包含：页眉（教材名/章节）、章节标题、课文排版（多段文字行）、页码、版式装饰。

设计目标：
  - 不依赖 Pillow 等第三方库，纯字符串生成 SVG；
  - 输出 data URL，直接嵌入 <img> 或 CSS background；
  - 后续若有真实教材扫描图（本地 assets/ 或远程 URL），阅读器会优先使用真实图。

图片来源优先级（在阅读器中实现）：
  1. 本地 assets/<科目>/<书名>/<序号>.png|jpg
  2. 章节对象中显式指定的 image 字段（远程 URL）
  3. 本模块生成的仿真内页图（兜底）
"""

import base64
import re
import textwrap
import html as _html

# 内页尺寸（比例接近 16 开课本，竖版）
PAGE_W = 760
PAGE_H = 1020

# 页面留白
MARGIN_X = 72
MARGIN_TOP = 70
MARGIN_BOTTOM = 70

# 正文字体
BODY_FONT = 26
BODY_LINE = 44
CHARS_PER_LINE = 26  # 每行字数

# 从章节标题里截取一小段「课文正文」的示例句库（仅作排版占位，非教材原文）
_SAMPLE_PARAS = [
    "这一段是示例排版文字，用于展示课本内页的版式效果。待导入正式教材内容后，此处的文字将被替换为真实的课文与知识点讲解。",
    "学习本节内容，应先把握核心概念，理解其内涵与外延；再结合典型例题，掌握分析与应用的基本方法，做到举一反三。",
    "阅读时注意圈画关键词句，体会作者的表达方式与思想情感，并联系自己的生活经验进行思考与迁移。",
    "完成本节学习后，请回顾本课要点，梳理知识脉络，尝试用自己的语言复述核心内容，巩固所学。",
]


def _gen_paragraph_text(title, para_idx, total_paras):
    """生成占位段落文字，配合标题让每页看起来更自然。"""
    base = _SAMPLE_PARAS[para_idx % len(_SAMPLE_PARAS)]
    return base


def _escape(s):
    return _html.escape(str(s), quote=False)


def _wrap(text, chars_per_line):
    """把一段文字按每行字数折行。"""
    lines = []
    cur = ""
    for ch in text:
        cur += ch
        if len(cur) >= chars_per_line:
            lines.append(cur)
            cur = ""
    if cur:
        lines.append(cur)
    return lines


def _book_short_name(book_title):
    """从书名里取一个短的标识（用于页眉），如 '语文·必修上册'。"""
    return book_title.replace("·", " ")


def build_page_svg(subject, book_title, chapter_title, chapter_content, color, page_no, total,
                   knowledge=None):
    """生成一张仿真内页 SVG 字符串。

    knowledge: 知识点 dict（含 concept/points/formula/example/caution），
               若提供则优先渲染知识点结构，否则用 chapter_content。
    """
    c = color.lstrip("#")
    title_text = _escape(chapter_title)

    # 组装 SVG
    s = []
    s.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{PAGE_W}" height="{PAGE_H}" '
             f'viewBox="0 0 {PAGE_W} {PAGE_H}" font-family="STSong, SimSun, serif">')
    # 纸张底色
    s.append(f'<rect width="{PAGE_W}" height="{PAGE_H}" fill="#fdfbf5"/>')

    # 页眉线 + 页眉文字
    s.append(f'<line x1="{MARGIN_X}" y1="48" x2="{PAGE_W - MARGIN_X}" y2="48" '
             f'stroke="#{c}" stroke-width="3"/>')
    s.append(f'<text x="{MARGIN_X}" y="38" font-size="20" fill="#888">{_escape(_book_short_name(book_title))}</text>')

    # 章节标题
    title_len = len(chapter_title)
    if title_len <= 8:
        title_fs = 44
    elif title_len <= 16:
        title_fs = 38
    else:
        title_fs = 30
    title_y = 130
    s.append(f'<text x="{MARGIN_X}" y="{title_y}" font-size="{title_fs}" font-weight="bold" fill="#222">'
             f'{title_text}</text>')
    s.append(f'<line x1="{MARGIN_X}" y1="{title_y + 18}" x2="{MARGIN_X + 120}" y2="{title_y + 18}" '
             f'stroke="#{c}" stroke-width="4"/>')

    y = title_y + 60

    if knowledge:
        y = _render_knowledge(s, knowledge, c, y)
    else:
        y = _render_plain_text(s, chapter_content, c, y)

    # 底部：进度条 + 页码
    bar_x = MARGIN_X
    bar_w = PAGE_W - 2 * MARGIN_X
    bar_y = PAGE_H - 64
    bar_h = 8
    progress = (page_no / total) if total else 0
    # 进度条底槽
    s.append(f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" fill="#eee" rx="4"/>')
    # 进度条填充
    fill_w = int(bar_w * progress)
    if fill_w > 0:
        s.append(f'<rect x="{bar_x}" y="{bar_y}" width="{fill_w}" height="{bar_h}" fill="#{c}" rx="4"/>')
    # 页码文字（右侧）
    s.append(f'<text x="{PAGE_W - MARGIN_X}" y="{bar_y - 10}" font-size="22" fill="#999" '
             f'text-anchor="end">{page_no} / {total}</text>')

    # 左下角科目色小色块装饰
    s.append(f'<rect x="{MARGIN_X}" y="{PAGE_H - 52}" width="16" height="16" fill="#{c}" rx="3"/>')

    s.append('</svg>')
    return "".join(s)


def _render_knowledge(s, k, c, start_y):
    """渲染知识点结构：概念 / 要点 / 公式 / 例题 / 易错点。"""
    y = start_y
    # 核心概念（段落，自动折行）
    concept = k.get("concept", "")
    if concept:
        s.append(_label(s, "核心概念", c, y))
        y += 34
        for line in _wrap_text(concept, CHARS_PER_LINE - 2):
            if y > PAGE_H - MARGIN_BOTTOM - 20:
                return y
            s.append(f'<text x="{MARGIN_X}" y="{y}" font-size="25" fill="#3a3a3a">{_escape(line)}</text>')
            y += 40
        y += 14

    # 知识要点
    points = k.get("points", [])
    if points:
        s.append(_label(s, "知识要点", c, y))
        y += 34
        for p in points:
            for line in _wrap_text("· " + p, CHARS_PER_LINE - 1):
                if y > PAGE_H - MARGIN_BOTTOM - 20:
                    return y
                s.append(f'<text x="{MARGIN_X}" y="{y}" font-size="24" fill="#4a4a4a">{_escape(line)}</text>')
                y += 38
        y += 14

    # 公式 / 定理
    formula = k.get("formula", [])
    if formula:
        s.append(_label(s, "公式·定理", c, y))
        y += 36
        for f in formula:
            if y > PAGE_H - MARGIN_BOTTOM - 30:
                return y
            # 公式用浅灰底圆角框 + 左侧科目色竖条突出
            box_h = 40
            s.append(f'<rect x="{MARGIN_X}" y="{y - 28}" width="{PAGE_W - 2 * MARGIN_X}" height="{box_h}" '
                     f'fill="#f1f3f5" rx="6"/>')
            s.append(f'<rect x="{MARGIN_X}" y="{y - 28}" width="6" height="{box_h}" fill="#{c}" rx="3"/>')
            s.append(f'<text x="{MARGIN_X + 20}" y="{y - 2}" font-size="23" fill="#222" '
                     f'font-weight="bold">{_escape(f)}</text>')
            y += 50
        y += 12

    # 典型例题
    example = k.get("example", [])
    if example:
        s.append(_label(s, "典型例题", c, y))
        y += 36
        for e in example:
            for line in _wrap_text("💡 " + e, CHARS_PER_LINE - 2):
                if y > PAGE_H - MARGIN_BOTTOM - 30:
                    return y
                s.append(f'<text x="{MARGIN_X}" y="{y}" font-size="23" fill="#555">{_escape(line)}</text>')
                y += 38
        y += 14

    # 易错点（红色感叹号 + 浅红底色块）
    caution = k.get("caution", [])
    if caution:
        s.append(_label(s, "易错提醒", c, y))
        y += 36
        for ct in caution:
            # 计算该条易错点占用的行数，绘制浅红底色块
            wrapped = _wrap_text(ct, CHARS_PER_LINE - 3)
            block_h = len(wrapped) * 38 + 16
            if y - 8 + block_h > PAGE_H - MARGIN_BOTTOM:
                break
            s.append(f'<rect x="{MARGIN_X}" y="{y - 24}" width="{PAGE_W - 2 * MARGIN_X}" height="{block_h}" '
                     f'fill="#fdecea" rx="6"/>')
            s.append(f'<rect x="{MARGIN_X}" y="{y - 24}" width="6" height="{block_h}" fill="#e74c3c" rx="3"/>')
            for line in wrapped:
                if y > PAGE_H - MARGIN_BOTTOM - 30:
                    break
                s.append(f'<text x="{MARGIN_X + 24}" y="{y}" font-size="23" fill="#c0392b">{_escape(line)}</text>')
                y += 38
            y += 8
    return y


def _render_plain_text(s, text, c, start_y):
    """渲染普通正文（无知识点结构时）。"""
    body_text = re.sub(r"【[^】]*】", "", (text or ""))
    body_text = re.sub(r"\s+", "", body_text)
    if not body_text:
        body_text = "本节内容待补充。"
    paras = []
    step = 120
    for i in range(0, len(body_text), step):
        chunk = body_text[i:i + step]
        if chunk:
            paras.append(chunk)
        if len(paras) >= 6:
            break
    y = start_y
    for p in paras:
        for line in _wrap(p, CHARS_PER_LINE):
            if y > PAGE_H - MARGIN_BOTTOM - 20:
                return y
            s.append(f'<text x="{MARGIN_X}" y="{y}" font-size="{BODY_FONT}" fill="#3a3a3a">{_escape(line)}</text>')
            y += BODY_LINE
        y += BODY_LINE // 2
    return y


def _label(s, text, c, y):
    """绘制小标签（如「核心概念」），带科目色胶囊底。"""
    # 估算标签宽度（中文每字约 24px）
    label_w = len(text) * 26 + 28
    s.append(f'<rect x="{MARGIN_X}" y="{y - 22}" width="{label_w}" height="30" fill="#{_tint(c)}" rx="15"/>')
    s.append(f'<circle cx="{MARGIN_X + 12}" cy="{y - 7}" r="4" fill="#{c}"/>')
    s.append(f'<text x="{MARGIN_X + 24}" y="{y - 4}" font-size="23" font-weight="bold" fill="#{c}">'
             f'{_escape(text)}</text>')
    return ""


def _tint(hex_color):
    """把颜色调成很浅的底色。"""
    r = int(int(hex_color[0:2], 16) + (255 - int(hex_color[0:2], 16)) * 0.85)
    g = int(int(hex_color[2:4], 16) + (255 - int(hex_color[2:4], 16)) * 0.85)
    b = int(int(hex_color[4:6], 16) + (255 - int(hex_color[4:6], 16)) * 0.85)
    return f"{r:02x}{g:02x}{b:02x}"


def _wrap_text(text, chars_per_line):
    """按每行字数折行，返回行列表。"""
    lines = []
    cur = ""
    for ch in text:
        cur += ch
        if len(cur) >= chars_per_line:
            lines.append(cur)
            cur = ""
    if cur:
        lines.append(cur)
    return lines


def svg_to_data_url(svg_str):
    """SVG 字符串 -> data URL（UTF-8）。"""
    encoded = base64.b64encode(svg_str.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def generate_page_image(subject, book_title, chapter, color, page_no, total, knowledge=None):
    """生成单章仿真内页图，返回 data URL 字符串。"""
    chapter_title = chapter.get("title", "章节")
    chapter_content = chapter.get("content", "")
    svg = build_page_svg(subject, book_title, chapter_title, chapter_content,
                         color, page_no, total, knowledge=knowledge)
    return svg_to_data_url(svg)


def cover_svg(subject, book_title, color):
    """生成书本封面 SVG（可选，当前封面由 CSS 渐变实现，暂未使用）。"""
    c = color.lstrip("#")
    s = []
    s.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="520" height="460" '
             f'viewBox="0 0 520 460" font-family="STSong, SimSun, serif">')
    s.append(f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
             f'<stop offset="0" stop-color="#{c}"/>'
             f'<stop offset="1" stop-color="#{_darken(c)}"/></linearGradient></defs>')
    s.append(f'<rect width="520" height="460" fill="url(#g)"/>')
    s.append(f'<rect x="0" y="0" width="26" height="460" fill="rgba(0,0,0,0.2)"/>')
    s.append(f'<text x="260" y="210" font-size="52" font-weight="bold" fill="#fff" text-anchor="middle">'
             f'{_escape(subject)}</text>')
    s.append(f'<text x="260" y="270" font-size="30" fill="#fff" text-anchor="middle">'
             f'{_escape(book_title)}</text>')
    s.append('</svg>')
    return "".join(s)


def _darken(hex_color, factor=0.6):
    """颜色变暗。"""
    r = int(int(hex_color[0:2], 16) * factor)
    g = int(int(hex_color[2:4], 16) * factor)
    b = int(int(hex_color[4:6], 16) * factor)
    return f"{r:02x}{g:02x}{b:02x}"
