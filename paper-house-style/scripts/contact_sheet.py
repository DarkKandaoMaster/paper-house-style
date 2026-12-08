r"""把 PDF 渲染成图片，供逐页目检。

用法：
  python contact_sheet.py paper.pdf out_dir            # 全部页拼成一张总览图 out_dir/contact.png
  python contact_sheet.py paper.pdf out_dir --pages 8-10 --dpi 110   # 另存指定页的单页图 out_dir/p08.png …

总览图用来一眼看出整页空白、标题落单、图表离正文太远；单页图用来看表格对齐、公式后段落缩进等细节。
单页图每次只看需要的几页，不要整本高分辨率渲染。只依赖 PyMuPDF（fitz）。
"""
import argparse
from pathlib import Path

import fitz


def pages_arg(s, n):
    out = []
    for part in s.split(","):
        if "-" in part:
            a, b = part.split("-")
            out += range(int(a), int(b) + 1)
        else:
            out.append(int(part))
    return [p for p in out if 1 <= p <= n]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("out")
    ap.add_argument("--pages")
    ap.add_argument("--dpi", type=int, default=110)
    ap.add_argument("--cols", type=int, default=5)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(a.pdf)
    if a.pages:
        for p in pages_arg(a.pages, len(doc)):
            doc[p - 1].get_pixmap(dpi=a.dpi).save(out / f"p{p:02d}.png")
        print("saved", out)
        return
    thumbs = [pg.get_pixmap(dpi=40) for pg in doc]
    w, h = thumbs[0].width, thumbs[0].height
    rows = (len(thumbs) + a.cols - 1) // a.cols
    sheet = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, a.cols * (w + 6), rows * (h + 6)), False)
    sheet.clear_with(200)
    for i, t in enumerate(thumbs):
        t = fitz.Pixmap(fitz.csRGB, t) if t.n != 3 or t.alpha else t
        x, y = (i % a.cols) * (w + 6), (i // a.cols) * (h + 6)
        t.set_origin(x, y)
        sheet.copy(t, t.irect)
    sheet.save(out / "contact.png")
    print("saved", out / "contact.png", f"({len(thumbs)} pages)")


if __name__ == "__main__":
    main()
