# Reading PDFs on this machine

> All modes and skills: read before extracting text from or rendering a PDF. `/drill`
> and the LMS skill (institution-specific, not included in this public copy) load this at their first PDF operation, not at every session boot.

Native `Read` with a `pages` range (`pages: "3"`, `pages: "1-5"`) returns PDF pages as images on this machine (verified 2026-09-28, Claude Code 2.1.283). `pages` takes one page or one range per call: a list such as `"1,4"` is rejected, so separate pages take separate calls. Pick the route by what you need:
- **A figure, a layout or an exact glyph** → `Read` the PDF with `pages`.
- **Text / formulas / labels** → extract: `python -I -X utf8 -c "import pypdf; r=pypdf.PdfReader('f.pdf'); print(r.pages[N].extract_text())"` (`-X utf8` because `-I` alone prints cp949: `_claude/guides/shell_guide.md`; ⚠ drops `√` and some math glyphs — cross-check against another source).
- **A PNG for another program, or a `Read` that fails** → `pdftoppm -png -r 150 -f <N> -l <N> "f.pdf" "<scratchpad>/p"` (MiKTeX's `pdftoppm.exe` is on PATH) → produces `p-<N>.png`.
