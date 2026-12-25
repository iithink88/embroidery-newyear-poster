# -*- coding: utf-8 -*-
"""把本技能打成可分享的干净副本（脱敏本机路径 + 附安装说明 + zip）。

用法：
  python make_share_copy.py                # 输出到当前用户桌面
  python make_share_copy.py --out D:\分享   # 指定输出目录
产物：
  <out>\\embroidery-newyear-poster\\        解压即用的文件夹（含 安装说明.txt）
  <out>\\embroidery-newyear-poster.zip     同内容压缩包
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # 技能根目录
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from idioms_data import ENTRIES  # noqa: E402

GUIDE = """刺绣风新年文化海报技能（embroidery-newyear-poster）· 安装说明
================================================================

一、安装（二选一）
1. 解压 embroidery-newyear-poster.zip，把里面的 embroidery-newyear-poster 文件夹放到用户级技能目录：
   Windows :  %USERPROFILE%\\.workbuddy\\skills\\embroidery-newyear-poster
   macOS   :  ~/.workbuddy/skills/embroidery-newyear-poster
   放好后重开一个会话（或刷新技能列表）即生效。
2. 也可以直接把文件夹拖进 WorkBuddy，按提示“安装技能”。

二、依赖
- Python 3.9+（只生成提示词时仅用标准库）
- Pillow（可选，用于生成提示词分享卡片 PNG）：pip install pillow
- 出海报成图用 WorkBuddy 自带的出图工具（ImageGen），不需要任何 API Key
- 卡片渲染需要系统中文字体：Windows 微软雅黑 / macOS 苹方 / Linux Noto CJK

三、怎么用
对话里直接说：
  「用刺绣海报技能做一张 岁岁平安」
  「刺绣风新年海报：花开富贵，只要提示词」
  「刺绣新年文化海报：竹报平安，年份 2028」
技能会：命中词库 -> 生成五段式提示词（txt / md / 卡片 png）-> 调 ImageGen 出 9:16 海报 -> 验收交付。
内置 {n} 个吉祥词：{words}。
词库之外的词也能做：技能会先给谐音/象征推导线索，再按公式现场写新词。

四、命令行（想手动跑时）
  cd %USERPROFILE%\\.workbuddy\\skills\\embroidery-newyear-poster\\scripts
  python build_prompt.py --list
  python build_prompt.py --word 岁岁平安 --out D:\\海报 --card
  python build_prompt.py --word 平安喜乐 --hint        （词库未命中时给推导线索）
  python build_prompt.py --from-json custom.json --out D:\\海报 --card
  python build_prompt.py --all D:\\海报\\全部 --card
  python make_share_copy.py --out D:\\分享             （再打一份脱敏分享包）

五、文件夹里有什么
  SKILL.md                 技能入口说明（工作流程、固定段、验收清单）
  README.md                详细使用说明、词库表、加词方法、出图故障排查
  references\\formula.md    五段提示词公式拆解、金线机关表、配色表
  references\\homophones.md 谐音/象征物象对照、已用底色
  references\\examples.md   三张参考海报的完整提示词与共同骨架
  scripts\\build_prompt.py  提示词生成主程序
  scripts\\idioms_data.py   词库 + 谐音推导表
  scripts\\make_card.py     提示词分享卡片渲染
  scripts\\make_share_copy.py 脱敏分享包生成器
  assets\\style-ref\\       参考海报与参考卡片原图（风格锚点）

六、说明
- 提示词、卡片、脚本可自由使用与修改；参考海报图仅作风格示例。
- 若生成图质感变“数码插画”，可把 assets\\style-ref 里一张图作为风格参考一并提交，并注明“只借鉴质感与留白”。
"""


def sanitize_text(text, home):
    """把本机用户名路径换成 %USERPROFILE%，并替换掉写死的 python 解释器路径。"""
    home_s = str(home)
    for h in {home_s, home_s.replace("\\", "/"), home_s.replace("\\", "/").lower()}:
        text = text.replace(h, "%USERPROFILE%")
    text = text.replace("%USERPROFILE%/", "%USERPROFILE%\\")
    # set PY=...python.exe  → set PY=python
    text = re.sub(r"(?m)^(\s*)set PY=[^\r\n]*python(\.exe)?[^\r\n]*$",
                  r"\1set PY=python   （若装了 WorkBuddy 内置 Python，也可指向其自带 python.exe）",
                  text)
    # SKILL.md 解释器句
    text = re.sub(r"脚本解释器（Windows）：`[^`]*`；其它平台用 `python3`。",
                  "脚本解释器：系统 `python` / `python3`（WorkBuddy 自带 Python 也可用 "
                  "`%USERPROFILE%/.workbuddy/binaries/python/envs/default/Scripts/python.exe`）。",
                  text)
    return text


def build(out_dir: Path):
    home = Path.home()
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    dst = out_dir / "embroidery-newyear-poster"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

    for name in ("README.md", "SKILL.md"):
        f = dst / name
        f.write_text(sanitize_text(f.read_text(encoding="utf-8"), home), encoding="utf-8")

    words = "、".join(e["word"] for e in ENTRIES)
    (dst / "安装说明.txt").write_text(
        GUIDE.replace("{n}", str(len(ENTRIES))).replace("{words}", words), encoding="utf-8")

    zp = out_dir / "embroidery-newyear-poster.zip"
    if zp.exists():
        zp.unlink()
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(dst.rglob("*")):
            if p.is_file():
                z.write(p, Path("embroidery-newyear-poster") / p.relative_to(dst))

    # 校验：解压到临时目录做冒烟测试 + 残留个人路径扫描
    tmp = Path(tempfile.mkdtemp())
    with zipfile.ZipFile(zp) as z:
        z.extractall(tmp)
    leftovers = []
    for p in tmp.rglob("*"):
        if p.is_file() and p.suffix.lower() in (".md", ".txt", ".py"):
            t = p.read_text(encoding="utf-8", errors="ignore")
            if home.name and home.name.lower() in t.lower():
                leftovers.append(p.name)
    r = subprocess.run([sys.executable, str(tmp / "embroidery-newyear-poster" / "scripts" / "build_prompt.py"), "--list"],
                       capture_output=True, text=True, encoding="utf-8")
    shutil.rmtree(tmp, ignore_errors=True)
    return {"folder": str(dst), "zip": str(zp), "files": sum(1 for p in dst.rglob("*") if p.is_file()),
            "zip_mb": round(zp.stat().st_size / 1048576, 2), "leftovers": leftovers,
            "smoke": (r.returncode, (r.stdout.strip().splitlines() or [""])[-1])}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="生成脱敏可分享的技能副本与 zip")
    ap.add_argument("--out", default=str(Path.home() / "Desktop"), help="输出目录，默认桌面")
    a = ap.parse_args()
    info = build(a.out)
    print("文件夹：{}（{} 个文件）".format(info["folder"], info["files"]))
    print("压缩包：{}（{} MB）".format(info["zip"], info["zip_mb"]))
    print("个人路径残留：{}".format(info["leftovers"] or "无"))
    print("冒烟测试：rc={} {}".format(info["smoke"][0], info["smoke"][1]))
