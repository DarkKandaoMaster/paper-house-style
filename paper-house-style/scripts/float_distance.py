r"""检查 PDF 里每个图、表、算法和正文引用它的位置隔了几页。

用法：python float_distance.py paper.pdf [--max-gap 1]

做法：逐页抽文字块。以"图 3""Fig. 3""表 2""TABLE II""算法 1""Algorithm 1"开头的文字块
当作题注；正文其它文字块里出现的同名编号当作引用（复数和范围"Tables 2 to 5""Tables 2 and 3"
"表 2 至表 5"里的每个编号都算）。对每个浮动体报告：
  题注所在页、最近一处引用页、全部引用页、题注页减最近引用页的差。
  （用最近一处而不是首次引用，是因为引言里常有"如图 1 所示"之类的概览式提及；
  师兄要的是图表和"解释它的那段"挨着。最近一处若不是解释段，要人工再看。）
差值大于 --max-gap（默认 1，即"同页或相邻页"）或小于 -max-gap 时标 [超距]。
只依赖 PyMuPDF（fitz）。退出码：有超距为 1，否则 0。
"""
import argparse
import re
import sys

import fitz

ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10,
         "XI": 11, "XII": 12, "XIII": 13, "XIV": 14, "XV": 15}
KIND = {"图": "图", "Fig.": "图", "Figure": "图", "Fig": "图",
        "表": "表", "Table": "表", "TABLE": "表",
        "算法": "算法", "Algorithm": "算法"}
NUM = r"(\d+|[IVX]{1,4})"
# 题注：编号后紧跟句点/冒号，或编号单独成行（IEEE 的"TABLE 2""表 2"）；"表 2 报告……"这类正文不算
#（algorithm 宏包的标题是"Algorithm 1 标题文字"，编号后直接跟空格，单独放行）
CAP_RE = re.compile(r"^\s*(?:(图|Fig\.|Figure|表|TABLE|Table)\s*" + NUM + r"(?:\s*[.:：．。]|\s*\n|\s*$)"
                    r"|(算法|Algorithm)\s*" + NUM + r"(?=\s))")
REF_RE = re.compile(r"(图|Fig\.|Figure|表|TABLE|Table|算法|Algorithm)\s*~?\s*" + NUM + r"(?![\d])")
# 复数和范围（2026-12-02 补）："Tables 2 to 5""Tables 2 and 3""Figs. 2, 3 and 4"，以及"表 2 至表 5"的中间编号
PL_KIND = {"Tables": "表", "Figures": "图", "Figs.": "图", "Algorithms": "算法"}
PL_RE = re.compile(r"(Tables|Figures|Figs\.|Algorithms)\s*~?\s*(\d+(?:\s*(?:,\s*and|,|and|to)\s*~?\s*\d+)+)")
ZH_RANGE_RE = re.compile(r"(图|表|算法)\s*(\d+)\s*至\s*(?:图|表|算法)?\s*(\d+)")


def plural_refs(text):
    """→ [(类别, 编号)]：复数写法里的全部编号；"a to b"/"a 至 b"展开成 a..b。"""
    out = []
    for r in PL_RE.finditer(text):
        toks = re.findall(r"to|\d+", r.group(2))
        nums, rng = [], False
        for x in toks:
            if x == "to":
                rng = True
            elif rng and nums:
                nums += list(range(nums[-1] + 1, int(x) + 1)); rng = False
            else:
                nums.append(int(x))
        out += [(PL_KIND[r.group(1)], n) for n in nums]
    for r in ZH_RANGE_RE.finditer(text):   # 两端已由 REF_RE 计入，这里只补中间
        out += [(KIND[r.group(1)], n) for n in range(int(r.group(2)) + 1, int(r.group(3)))]
    return out


def num(s):
    return int(s) if s.isdigit() else ROMAN.get(s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--max-gap", type=int, default=1)
    a = ap.parse_args()
    doc = fitz.open(a.pdf)
    caps, refs = {}, {}
    stop = False
    for pno, page in enumerate(doc, 1):
        for b in page.get_text("blocks"):
            raw = b[4]
            t = raw.replace("\n", " ")
            if re.match(r"^\s*(References|REFERENCES|参考文献)\s*$", t):
                stop = True  # 参考文献之后不再计引用
            m = CAP_RE.match(raw)
            lab, n = (m.group(1) or m.group(3), m.group(2) or m.group(4)) if m else (None, None)
            if m and num(n):
                key = (KIND[lab], num(n))
                caps.setdefault(key, pno)
                rest = raw[m.end():].replace("\n", " ")
            else:
                rest = t
            if stop:
                continue
            for r in REF_RE.finditer(rest):
                n = num(r.group(2))
                if n:
                    refs.setdefault((KIND[r.group(1)], n), []).append(pno)
            for key in plural_refs(rest):
                refs.setdefault(key, []).append(pno)
    bad = 0
    print(f"{'浮动体':<8}{'题注页':>6}{'近引页':>6}{'差':>4}  全部引用页")
    for key in sorted(caps, key=lambda k: ("图表算法".index(k[0][0]), k[1])):
        cp = caps[key]
        rp = sorted(set(refs.get(key, [])))
        if not rp:
            print(f"{key[0]}{key[1]:<6}{cp:>6}{'-':>6}{'-':>4}  [无正文引用]")
            bad += 1
            continue
        near = min(rp, key=lambda p: (abs(cp - p), p))  # 引言里的概览式提及不算，取最近一处讨论
        gap = cp - near
        flag = "  [超距]" if abs(gap) > a.max_gap else ""
        bad += bool(flag)
        print(f"{key[0]}{key[1]:<6}{cp:>6}{near:>6}{gap:>4}  {rp}{flag}")
    print(f"\n共 {len(caps)} 个浮动体，{bad} 个需处理（允许差 ≤ {a.max_gap} 页）。")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
