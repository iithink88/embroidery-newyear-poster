# -*- coding: utf-8 -*-
"""把五段式提示词渲染成 3:4 比例的分享卡片 PNG（白底 · 蓝色栏目头 · 红色重点词）。"""
import re
from pathlib import Path

FONT_CANDIDATES = {
    "regular": [
        r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simsun.ttc",
        "/System/Library/Fonts/PingFang.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    ],
    "bold": [
        r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc",
        "/System/Library/Fonts/PingFang.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    ],
}

PROP_KEYS = ["金线", "须线", "垂", "变成", "抽出", "系", "拴", "流苏", "秋千", "风车",
             "绣球", "纸鸢", "同心结", "铃铛", "竹篮", "玉坠", "铜钱", "细绳", "提"]
NO_START = "，。；、”：！？）"
NO_END = "“（"

INK = (28, 28, 30)
RED = (192, 57, 43)
BLUE = (31, 78, 158)
GRAY = (110, 110, 116)
LIGHT = (214, 214, 218)


def _font(kind, size):
    from PIL import ImageFont
    for p in FONT_CANDIDATES[kind]:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    raise RuntimeError("找不到中文字体，请安装微软雅黑或思源黑体")


def _is_key_clause(clause):
    return any(k in clause for k in PROP_KEYS)


def _colorize_paragraph(text, entry, para_index):
    """返回 [(char, color)]；para_index: 1..5。"""
    base_name = entry["base"].split("，")[0].strip()
    out = []
    # 先按引号 / 底色名 / 金线小句 三类片段切分
    clauses = re.findall(r"[^，。；]+[，。；]?", text)
    marked = 0
    for ci, clause in enumerate(clauses):
        color = INK
        if para_index == 2 and ci == 0 and base_name in clause:
            color = RED
        elif para_index == 3 and marked < 2 and _is_key_clause(clause):
            color = RED
            marked += 1
        for ch in clause:
            out.append((ch, color))
    # 引号内文字统一红色（覆盖前面的判断）
    chars = [list(x) for x in out]
    inside = False
    for i, (ch, _c) in enumerate(out):
        if ch == "“":
            inside = True
            chars[i][1] = RED
        elif ch == "”":
            inside = False
            chars[i][1] = RED
        elif inside:
            chars[i][1] = RED
    # 底色名在任意位置出现也标红
    for i in range(len(chars) - len(base_name) + 1):
        if "".join(c for c, _ in chars[i:i + len(base_name)]) == base_name:
            for j in range(i, i + len(base_name)):
                chars[j][1] = RED
    return [(c, cc) for c, cc in chars]


def _wrap(chars, font, max_w):
    lines, cur, cur_w = [], [], 0.0
    for ch, color in chars:
        w = font.getlength(ch)
        if ch == "\n":
            lines.append(cur)
            cur, cur_w = [], 0.0
            continue
        if cur_w + w > max_w and cur and ch not in NO_START:
            # 避尾：行尾不能留开引号/开括号，把它挪到下一行
            carry = []
            while cur and cur[-1][0] in NO_END:
                carry.insert(0, cur.pop())
            lines.append(cur)
            cur, cur_w = carry, sum(font.getlength(c) for c, _ in carry)
        cur.append((ch, color))
        cur_w += w
    if cur:
        lines.append(cur)
    return lines


def render_card(entry, prompt, out_path, year=2027, width=1080):
    """entry: 词条 dict；prompt: 五段式提示词全文；out_path: 输出 png 路径。"""
    from PIL import Image, ImageDraw

    pad = 72
    f_head = _font("bold", 28)
    f_title = _font("bold", 74)
    f_sub = _font("regular", 26)
    f_body = _font("regular", 32)
    f_foot = _font("regular", 22)

    line_h, para_gap = 52, 22
    max_w = width - pad * 2
    paras = [p.strip() for p in prompt.split("\n\n") if p.strip()]

    # 预排版，计算总高度
    laid = []
    for idx, p in enumerate(paras, 1):
        chars = _colorize_paragraph(p, entry, idx)
        laid.append(_wrap(chars, f_body, max_w))

    header_h = 150
    title_h = 150
    sub_h = 74
    body_h = sum(len(ls) * line_h for ls in laid) + para_gap * (len(laid) - 1)
    foot_h = 96
    height = header_h + title_h + sub_h + body_h + foot_h + 40

    img = Image.new("RGB", (width, height), (255, 255, 255))
    d = ImageDraw.Draw(img)

    # 栏目头
    d.text((pad, 48), "刺绣风新年文化海报 × 提示词分享", font=f_head, fill=BLUE)
    try:
        num = "{:02d} / {:02d}".format(
            [e["word"] for e in __import__("idioms_data").ENTRIES].index(entry["word"]) + 1,
            len(__import__("idioms_data").ENTRIES))
    except Exception:
        num = "NEW"
    tw = f_head.getlength(num)
    d.text((width - pad - tw, 48), num, font=f_head, fill=(40, 44, 52))
    d.line([(pad, 104), (width - pad, 104)], fill=LIGHT, width=2)

    # 标题
    y = header_h - 6
    d.text((pad, y), entry["word"], font=f_title, fill=(20, 33, 61))
    y += title_h - 26
    d.text((pad, y), "复制下方完整提示词到图像模型即可生成同款海报；红色词可按主题替换。",
           font=f_sub, fill=GRAY)
    y += sub_h

    # 正文
    for ls in laid:
        for line in ls:
            x = pad
            for ch, color in line:
                d.text((x, y), ch, font=f_body, fill=color)
                x += f_body.getlength(ch)
            y += line_h
        y += para_gap

    # 页脚
    y += 12
    d.line([(pad, y), (width - pad, y)], fill=LIGHT, width=1)
    y += 26
    foot = "刺绣风新年文化海报 · {} · {}".format(entry["word"], year)
    fw = f_foot.getlength(foot)
    d.text(((width - fw) / 2, y), foot, font=f_foot, fill=(150, 150, 156))

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(str(out_path), "PNG", optimize=True)
    return str(out_path)


if __name__ == "__main__":
    import sys
    from idioms_data import ENTRIES
    from build_prompt import build_prompt
    w = sys.argv[1] if len(sys.argv) > 1 else "岁岁平安"
    e = next((x for x in ENTRIES if x["word"] == w), ENTRIES[0])
    print(render_card(e, build_prompt(e, "2027"), "{}.png".format(w)))
