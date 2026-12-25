# -*- coding: utf-8 -*-
"""
刺绣风新年文化海报 · 提示词生成器
用法:
  python build_prompt.py --word 岁岁平安
  python build_prompt.py --word 平安喜乐 --hint
  python build_prompt.py --from-json custom.json --out ./out
  python build_prompt.py --list
  python build_prompt.py --all ./out
只依赖标准库；加 --card 时调用 make_card.py（需 Pillow + 系统字体）。
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from idioms_data import (ENTRIES, SYMBOLS, USED_BASES, SUGGESTED_BASES,
                         find_entry)

try:
    from make_card import render_card
except Exception:  # Pillow 缺失时允许纯文本模式继续工作
    render_card = None

# ---------------------------------------------------------------------------
# 固定段落（全系列统一，保证风格一致）
# ---------------------------------------------------------------------------
P1 = ("生成一张9:16竖版新年贺岁海报。一整幅平展的真丝绢面铺满画布，正面平视，无装裱边缘。"
      "中国工笔花鸟的构图，苏绣风格的细密丝线，现代美术馆展览海报的排字。保留近一半安静的纯色绢面。"
      "远看是一个极大的绣纹和一个很小的人，近看每一笔都有清晰的丝线走向，柔光下有细微明暗变化。")

P5 = ("只印引号内的文字，不印引号。顶部不加系列名、编号或其他文字。用清瘦的中文宋体，"
      "标题字高约为画面高度的4%，字距略松，小字约为标题的三分之一。文字清晰平整。"
      "不要英文、印章、标志、边框、绣绷、布料褶皱、粗毛线、立体玩偶、金粉光斑或满版装饰。")


def build_prompt(entry, year=2027):
    """五段式提示词：风格总纲 / 主体 / 金线与小人物 / 文字排版 / 限制条款。"""
    p2 = "底色是{}。{}".format(entry["base"], entry["hero"])
    p3 = entry["prop"]
    p4 = ("{}用{}竖排一列“{}”，左邻一列小字“{}”。右下角极小的{}数字“{}”。".format(
        entry["text_side"], entry["title_color"], entry["word"],
        entry["blessing"], entry["year_color"], year))
    return "\n\n".join([P1, p2, p3, p4, P5])


def render_hint(word):
    """词库未命中时，给出推导提示，供模型按 formula.md 现场写 custom.json。"""
    w = (word or "").strip()
    hits = []
    inline = []
    for sym, meaning in SYMBOLS:
        keys = [k.strip() for k in sym.replace("·", "/").split("/")]
        if any(k and k in w for k in keys) and (sym, meaning) not in hits:
            hits.append((sym, meaning))
    lines = []
    lines.append("【推导提示】“{}”不在内置 {} 词词库中，请按下方线索现场写一份 custom.json，再运行 --from-json。".format(w, len(ENTRIES)))
    lines.append("")
    lines.append("1) 字面拆解：先看这个词里有没有可直接绣的实物名词（鱼、鸟、花、果、器物、天象）。")
    if hits:
        lines.append("   谐音/象征候选：")
        for sym, meaning in hits:
            lines.append("   - {} → {}".format(sym, meaning))
    else:
        lines.append("   谐音/象征候选：未直接命中，请从词义出发选一个吉祥物象（例：团圆→月/圆桌/石榴；安康→瓶/竹/松；喜乐→喜鹊/灯笼）。")
        for sym, meaning in SYMBOLS[:8]:
            lines.append("   - 可参考：{} → {}".format(sym, meaning))
    lines.append("   谐音物象对照见 references/homophones.md（或 idioms_data.py 的 SYMBOLS）。")
    lines.append("")
    lines.append("2) 主体选择：只选一个巨大、轮廓完整、容易被模型画对的对象；忌选多主体、忌选人物当主角。")
    lines.append("3) 底色：已用底色 {}；建议换用未用过的：{}。".format(
        "、".join("{}（{}）".format(n, wd) for n, wd in USED_BASES), SUGGESTED_BASES))
    lines.append("4) 金线机关：从主体最自然的一处（须、蒂、瓣、喙、尾、穗尖）抽出一根金线，变成小人物手里的绳/提线/秋千/风筝线。")
    lines.append("5) 副句：写一句大白话的“愿……”，不超过 12 字，要像人说的话（例：愿抬头就有好消息）。")
    lines.append("6) 排版：文字放在主体对侧的留白；深底用象牙白标题 + 浅金色年份，浅底用墨黑色标题 + 赭色年份。")
    lines.append("")
    lines.append("custom.json 字段（全部必填，除 pinyin）：")
    lines.append(json.dumps({
        "word": w, "pinyin": "ke xuan", "category": "花果草木",
        "blessing": "愿……", "base": "底色描述（颜色名＋冷暖倾向）",
        "hero": "第二段：主体位置（画宽%、画高%）、形态、丝线颜色与针法、禁忌",
        "prop": "第三段：金线从哪抽出、怎么垂落、小人物在哪/穿什么/做什么/身高占画高6%、留白与不画什么",
        "text_side": "左侧中部留白里", "title_color": "象牙白", "year_color": "浅金色",
    }, ensure_ascii=False, indent=2))
    return "\n".join(lines)


def default_entry_from_json(data):
    """把外部 JSON 规范成完整条目（默认值兜底）。"""
    e = {
        "word": data["word"].strip(),
        "pinyin": data.get("pinyin", ""),
        "category": data.get("category", "花果草木"),
        "blessing": data["blessing"].strip(),
        "base": data["base"].strip(),
        "hero": data["hero"].strip(),
        "prop": data["prop"].strip(),
        "text_side": data.get("text_side", "左侧中部留白里").strip(),
        "title_color": data.get("title_color", "象牙白").strip(),
        "year_color": data.get("year_color", "浅金色").strip(),
    }
    missing = [k for k in ("word", "blessing", "base", "hero", "prop") if not e.get(k)]
    if missing:
        raise ValueError("custom.json 缺少必填字段: " + ", ".join(missing))
    return e


def write_outputs(entry, prompt, out_dir, year=2027, want_card=False, card_fn=None):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    txt_path = out_dir / "{}提示词.txt".format(entry["word"])
    txt_path.write_text(prompt + "\n", encoding="utf-8")

    md = ["# {} · 刺绣风新年海报提示词".format(entry["word"]), ""]
    if entry.get("pinyin"):
        md.append("> {} ｜ {} ｜ 底色：{} ｜ {}".format(
            entry["pinyin"], entry["category"], entry["base"], year))
        md.append("")
    md.append("## 提示词（复制整段）")
    md.append("")
    for i, para in enumerate(prompt.split("\n\n"), 1):
        md.append("{}. {}".format(i, para))
        md.append("")
    md.append("---")
    md.append("")
    md.append("## 配方拆解")
    md.append("")
    md.append("| 段落 | 作用 | 本图取值 |")
    md.append("| --- | --- | --- |")
    md.append("| 1 风格总纲 | 9:16 绢面 · 苏绣丝线 · 工笔构图 · 美术馆排版 · 极大与极小对比 | 固定 |")
    md.append("| 2 主体 | 底色 + 巨大绣纹（位置/尺度/丝线色/针法/禁忌） | {} · {} |".format(
        entry["base"], entry["hero"][:28].replace("|", "/") + "…"))
    md.append("| 3 金线与小人物 | 一根线把大与小连起来，留白不画多余物 | {} |".format(
        entry["prop"][:28].replace("|", "/") + "…"))
    md.append("| 4 文字排版 | 竖排成语 + 左邻小字副句 + 右下角年份 | 「{}」+「{}」+ {} |".format(
        entry["word"], entry["blessing"], year))
    md.append("| 5 限制条款 | 宋体/字高/只印引号内文字/排除清单 | 固定 |")
    md.append("")
    md_path = out_dir / "{}提示词.md".format(entry["word"])
    md_path.write_text("\n".join(md), encoding="utf-8")

    results = [str(txt_path), str(md_path)]
    if want_card:
        fn = card_fn or render_card
        if fn is None:
            print("[提示] 未安装 Pillow 或缺少字体，跳过提示词卡片生成。")
        else:
            png_path = out_dir / "{}提示词.png".format(entry["word"])
            fn(entry, prompt, str(png_path), year=year)
            results.append(str(png_path))
    return results


def main():
    ap = argparse.ArgumentParser(description="刺绣风新年文化海报 · 五段式提示词生成器")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--word", help="四个字左右的吉祥词，如 岁岁平安")
    g.add_argument("--from-json", help="自定义条目 JSON 文件路径（词库未命中时用）")
    g.add_argument("--all", help="批量导出词库全部提示词到指定目录")
    g.add_argument("--list", action="store_true", help="列出词库")
    ap.add_argument("--hint", action="store_true", help="词库未命中时输出推导线索（不生成提示词）")
    ap.add_argument("--out", default=".", help="输出目录，默认当前目录")
    ap.add_argument("--year", default="2027", help="海报年份，默认 2027")
    ap.add_argument("--card", action="store_true", help="同时生成 3:4 提示词分享卡片 PNG")
    ap.add_argument("--print-only", action="store_true", help="只在终端打印提示词，不写文件")
    ap.add_argument("--quiet", action="store_true", help="只输出文件路径（供脚本调用）")
    args = ap.parse_args()

    if args.list:
        print("{:<6}{:<26}{:<8}{:<22}{}".format("词", "拼音", "类别", "底色", "副句"))
        for e in ENTRIES:
            print("{:<6}{:<26}{:<8}{:<20}{}".format(
                e["word"], e["pinyin"], e["category"], e["base"].split("，")[0], e["blessing"]))
        print("\n共 {} 个词。".format(len(ENTRIES)))
        return

    if args.all:
        out = Path(args.all)
        out.mkdir(parents=True, exist_ok=True)
        for e in ENTRIES:
            p = build_prompt(e, args.year)
            write_outputs(e, p, out, args.year, args.card)
        print("已导出 {} 个词的提示词到：{}".format(len(ENTRIES), out.resolve()))
        return

    if args.from_json:
        data = json.loads(Path(args.from_json).read_text(encoding="utf-8"))
        entry = default_entry_from_json(data)
    elif args.word:
        w = args.word.strip()
        entry = find_entry(w)
        if entry is None:
            print(render_hint(w))
            return
    else:
        ap.print_help()
        return

    prompt = build_prompt(entry, args.year)
    if args.print_only:
        print(prompt)
        return
    files = write_outputs(entry, prompt, args.out, args.year, args.card)
    if args.quiet:
        for f in files:
            print(f)
        return
    print("=" * 60)
    print(prompt)
    print("=" * 60)
    print("已生成：")
    for f in files:
        print("  " + f)


if __name__ == "__main__":
    main()
