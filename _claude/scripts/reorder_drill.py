"""Reorder problem blocks in a drill .tex file.

Supports three formats (auto-detected):

1. \\prob{N}{...} blocks with FENCED section headers (pre-2026-07 drills):
       % ==========
       %  Pn: topic
       % ==========
       \\prob{n}{
   Mapping: comma-separated integers in NEW order, listing OLD problem numbers.
   e.g., "5,7,1,2,3" means new P1 = old P5, new P2 = old P7, etc.

2. \\examhdr{X.Y}{title} blocks (V/G Ch.8-9 drills, Examples_Master format).
   Mapping: comma-separated labels in NEW order, listing OLD examhdr labels.

3. GENERIC \\prob{N}{...} blocks (2026-07+ calc2 drills): single-line
   "% Pn: topic" header comments (optionally preceded by a "% ----" separator
   and followed by extra % comment lines) directly above \\prob{n}{.
   Used as fallback when format 1 finds no fenced headers. A block = the
   separator/header comment run immediately above \\prob through the start of
   the next block. CAVEAT: free-standing group/tier banner comments between
   problems travel with the PRECEDING block's tail — review banners after
   reordering.

Usage: python reorder_drill.py <tex_file> <mapping>

Preserves preamble + footer verbatim. Format auto-detected from file content.
A source with a duplicated label / problem number is refused before anything is built
and nothing is written -- the file is edited in place, so every check runs first.
"""
import re
import sys
from pathlib import Path


def refuse_duplicates(ids, what):
    """Exit 1 when the SOURCE repeats an id: it would collide in a block dict and silently drop
    the earlier block, which no later comparison can see. Runs before anything is
    built; main() writes only on return, so the file stays untouched."""
    dups = sorted({x for x in ids if ids.count(x) > 1})
    if dups:
        print(f"ERROR: duplicate {what}: {dups} -- fix the source first; nothing written")
        sys.exit(1)


def require_permutation(mapping, n):
    if sorted(mapping) != list(range(1, n + 1)):
        print(f"ERROR: mapping must be a permutation of 1..{n}, got {mapping}")
        sys.exit(1)


def slice_blocks(content, matches, end):
    """(preamble, each block's text from its match to the next match or `end`, footer)."""
    starts = [m.start() for m in matches]
    texts = [content[s:e] for s, e in zip(starts, starts[1:] + [end])]
    return content[:starts[0]], texts, content[end:]


def reorder_examhdr(content, mapping_labels, end_doc_match):
    block_pattern = re.compile(r"\\examhdr\{([^}]+)\}\{[^}]*\}")
    matches = list(block_pattern.finditer(content))
    if not matches:
        return None

    labels = [m.group(1) for m in matches]
    refuse_duplicates(labels, "\\examhdr label(s) in the file")
    preamble, texts, footer = slice_blocks(content, matches, end_doc_match.start())
    blocks = dict(zip(labels, texts))

    existing = set(blocks.keys())
    requested = set(mapping_labels)
    if existing != requested:
        missing = existing - requested
        extra = requested - existing
        print("ERROR: mapping mismatch")
        if missing:
            print(f"  in file but not in mapping: {sorted(missing)}")
        if extra:
            print(f"  in mapping but not in file: {sorted(extra)}")
        sys.exit(1)
    if len(mapping_labels) != len(set(mapping_labels)):
        print("ERROR: duplicate label in mapping")
        sys.exit(1)

    new_parts = [preamble]
    for label in mapping_labels:
        new_parts.append(blocks[label])
    new_parts.append(footer)
    return "".join(new_parts)


def reorder_prob(content, mapping, end_doc_match):
    block_pattern = re.compile(
        r"(% =+\n%\s+P(\d+):\s*([^\n]*)\n% =+\n\\prob\{(\d+)\}\{)",
        re.MULTILINE,
    )
    matches = list(block_pattern.finditer(content))
    if not matches:
        return None

    # same source-identifier check as the examhdr format: a duplicated header
    # number used to surface as a KeyError traceback, not as a message
    refuse_duplicates([int(m.group(2)) for m in matches], "problem number(s) in the file headers")
    require_permutation(mapping, len(matches))
    preamble, texts, footer = slice_blocks(content, matches, end_doc_match.start())

    blocks = {}
    for m, block_text in zip(matches, texts):
        old_num = int(m.group(2))
        topic = m.group(3).strip()
        prob_num = int(m.group(4))
        if prob_num != old_num:
            print(f"WARN: comment P{old_num} but \\prob{{{prob_num}}}")
        # each block opens with its matched header; the body follows it
        blocks[old_num] = (topic, block_text[m.end() - m.start():])

    new_parts = [preamble]
    for new_num, old_num in enumerate(mapping, start=1):
        topic, body = blocks[old_num]
        was_note = f" (was P{old_num})" if new_num != old_num else ""
        new_parts.append(
            "% ==========================================================\n"
            f"%  P{new_num}: {topic}{was_note}\n"
            "% ==========================================================\n"
            f"\\prob{{{new_num}}}{{" + body
        )
    new_parts.append(footer)
    return "".join(new_parts)


SEP_RE = re.compile(r"^%\s*-{5,}\s*$")
HDR_RE = re.compile(r"^%\s*P(\d+)\b")
WAS_RE = re.compile(r"\s*\(was P\d+\)")


def reorder_prob_generic(content, mapping, end_doc_match):
    """Format 3: single-line '% Pn: topic' headers directly above \\prob{n}{."""
    body_end = end_doc_match.start()
    lines = content[:body_end].split("\n")

    prob_line_re = re.compile(r"^(\\prob\{)(\d+)(\}\{.*)$")
    prob_idx = [i for i, ln in enumerate(lines) if prob_line_re.match(ln)]
    if not prob_idx:
        return None

    # Block start = walk up over the contiguous comment/blank run directly above
    # \prob, to the nearest '% Pn' header line; include one '% ----' separator
    # directly above that header. Comment lines above the separator (group
    # banners) stay with the previous block's tail.
    starts = []
    for pi in prob_idx:
        hdr = None
        j = pi - 1
        while j >= 0 and (lines[j].strip() == "" or lines[j].lstrip().startswith("%")):
            if HDR_RE.match(lines[j].strip()):
                hdr = j
                break
            j -= 1
        start = pi if hdr is None else hdr
        if hdr is not None and hdr - 1 >= 0 and SEP_RE.match(lines[hdr - 1].strip()):
            start = hdr - 1
        starts.append(start)

    n_problems = len(prob_idx)
    require_permutation(mapping, n_problems)

    blocks = {}
    for k, pi in enumerate(prob_idx):
        block_lines = lines[starts[k]:(starts[k + 1] if k + 1 < n_problems else len(lines))]
        old_num = int(prob_line_re.match(lines[pi]).group(2))
        blocks[old_num] = block_lines
    if sorted(blocks.keys()) != list(range(1, n_problems + 1)):
        print(f"ERROR: \\prob numbers in file are not 1..{n_problems}: {sorted(blocks.keys())}")
        sys.exit(1)

    out_lines = lines[:starts[0]]
    for new_num, old_num in enumerate(mapping, start=1):
        for ln in blocks[old_num]:
            hdr_m = HDR_RE.match(ln.strip())
            prob_m = prob_line_re.match(ln)
            if prob_m and int(prob_m.group(2)) == old_num:
                out_lines.append(f"{prob_m.group(1)}{new_num}{prob_m.group(3)}")
            elif hdr_m and int(hdr_m.group(1)) == old_num:
                new_ln = WAS_RE.sub("", ln)
                new_ln = re.sub(r"^(%\s*)P\d+\b", rf"\g<1>P{new_num}", new_ln, count=1)
                if new_num != old_num:
                    new_ln += f" (was P{old_num})"
                out_lines.append(new_ln)
            else:
                out_lines.append(ln)
    return "\n".join(out_lines) + content[body_end:]


def main():
    if len(sys.argv) != 3:
        print("Usage: reorder_drill.py <tex_file> <mapping>")
        sys.exit(1)

    tex_path = Path(sys.argv[1])
    raw_mapping = sys.argv[2]
    content = tex_path.read_text(encoding="utf-8")

    end_doc_match = re.search(r"\n\\end\{document\}", content)
    if not end_doc_match:
        print("ERROR: \\end{document} not found")
        sys.exit(1)

    if re.search(r"\\examhdr\{", content):
        mapping_labels = [s.strip() for s in raw_mapping.split(",")]
        new_content = reorder_examhdr(content, mapping_labels, end_doc_match)
        if new_content is None:
            print("ERROR: \\examhdr blocks not found")
            sys.exit(1)
        tex_path.write_text(new_content, encoding="utf-8")
        print(f"OK: {tex_path.name} reordered ({len(mapping_labels)} \\examhdr blocks)")
        print(f"   new order: {', '.join(mapping_labels[:5])}{' ...' if len(mapping_labels) > 5 else ''}")
    elif re.search(r"\\prob\{\d+\}\{", content):
        mapping = [int(x) for x in raw_mapping.split(",")]
        new_content = reorder_prob(content, mapping, end_doc_match)
        fmt = "fenced"
        if new_content is None:
            new_content = reorder_prob_generic(content, mapping, end_doc_match)
            fmt = "generic"
        if new_content is None:
            print("ERROR: \\prob blocks not found")
            sys.exit(1)
        tex_path.write_text(new_content, encoding="utf-8")
        print(f"OK: {tex_path.name} reordered ({len(mapping)} \\prob blocks, {fmt} format)")
        print(f"   mapping: new P1..P{len(mapping)} = old P{mapping[0]}..P{mapping[-1]}")
    else:
        print("ERROR: no \\examhdr or \\prob blocks found")
        sys.exit(1)


if __name__ == "__main__":
    main()
