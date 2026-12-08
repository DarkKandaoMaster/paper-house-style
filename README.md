# paper-house-style 技能：用户须知

这份文档写给使用者本人看。技能本身的说明见 `paper-house-style/SKILL.md`。

## 它做什么

把师兄、导师对论文的批注整理成一份规则清单（每条注明谁、哪天提的），并规定交付 PDF 前的自查流程：编译后用脚本量每个图表离正文几页、把 PDF 渲染成图逐页看。

## 怎么叫它

改论文、按批注改稿、出 PDF、调排版时会自动用上。也可以直接说"用 paper-house-style 检查一下这份 PDF"。

## 脚本

- `scripts/float_distance.py paper.pdf`：列出每个图、表、算法的题注页和最近引用页，超过 1 页的标 [超距]。
- `scripts/contact_sheet.py paper.pdf out/`：整本 PDF 拼成一张总览图；加 `--pages 9-12` 另存指定页的单页图。

两个脚本只依赖 PyMuPDF（`pip install pymupdf`）。

## 怎么补规则

收到新批注后，让 Claude 按 SKILL.md 末节把普遍性的规矩补进去即可。
