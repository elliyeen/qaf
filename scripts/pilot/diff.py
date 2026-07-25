#!/usr/bin/env python3
"""Pilot steps 5-8 (TEST_CASE.md): word-by-word diff of the PDF color layer
against our digital Khalaf layer, bucketed, with the results report.

PDF layer: reports/pilot/extract-{page}.json (per-word legend classes).
End-medallion colors are folded into the FOLLOWING word: the only way an
'end' box picks up color is a cross-ayah idghām pair whose receiving letter
glyph clusters into the medallion box (e.g. 78:17 مِيقَـٰتًا ۝ يَوْمَ).

Digital layer, mapped onto the five legend classes:
  * khalaf_deltas (status='candidate'): vocalization/rasm/madd/tashil/naql ->
    hafs_diff; imalah -> imalah; sakt -> sakt; ishmam -> ishmam. basmalah
    deltas are page-scope (recitation practice), reported separately.
  * word_tajweed idgham_ghunnah / idgham_bila_ghunnah (rec 2, else rec 1)
    -> idgham. This is the known-sparse span-derived Hafs layer (RISKS/R1),
    so idgham gaps are EXPECTED bucket-(a) material.

Buckets per MISSION.md:
  agree — same class set (including both uncolored);
  (a) coloring disagreement — no cited delta explains it (rule-engine gap
      or edition marking policy to adjudicate);
  (b) riwāyah divergence — a cited khalaf_deltas row covers the word and
      matches the PDF's class;
  (c) genuine text error — none detectable here: rasm is verified only
      structurally (100% token alignment + width profiles), stated as a
      limitation in RESULTS.md.

Outputs reports/pilot/diff.json and reports/pilot/RESULTS.md (Tables 1-4,
runtime, 604-page projection). Read-only on qaf.db.
"""
import json, sqlite3, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DB = f"file:{ROOT}/qaf.db?mode=ro"
OUT = ROOT / "reports/pilot"
# Full run: every page with a successful extract-N.json whose alignment
# PASSed (extract.py flags FAIL pages in extract-summary.json and skips
# writing their per-word pairs — those are excluded here and must be
# reported separately, they do NOT count toward the agreement gate).
_summary = json.load(open(OUT / "extract-summary.json"))
PAGES = sorted(int(p) for p, r in _summary.items() if r.get("alignment") == "PASS")
FAILED_PAGES = sorted(int(p) for p, r in _summary.items() if r.get("alignment") != "PASS")

KIND2LEGEND = dict(vocalization="hafs_diff", rasm="hafs_diff",
                   madd="hafs_diff", tashil="hafs_diff", naql="hafs_diff",
                   imalah="imalah", sakt="sakt", ishmam="ishmam",
                   idgham="idgham")
RULE2LEGEND = dict(idgham_ghunnah="idgham", idgham_bila_ghunnah="idgham",
                   sakt="sakt", imalah="imalah", ishmam="ishmam")


def main():
    t0 = time.time()
    db = sqlite3.connect(DB, uri=True)
    deltas = {}
    basmalah_deltas = []
    for s, a, p, kind, cit in db.execute(
            "SELECT surah, ayah, position, kind, citation FROM khalaf_deltas "
            "WHERE status='candidate'"):
        if kind == "basmalah" or p is None:
            basmalah_deltas.append((s, a, kind, cit))
            continue
        deltas.setdefault((s, a, p), []).append((KIND2LEGEND[kind], kind, cit))

    # Khalaf marks + edition-policy pair marks (rec 2). The span-derived
    # Hafs copy is deliberately excluded: the edition colors only what the
    # script doesn't already show (pilot finding M1/M3).
    marks = {}
    for s, a, p, rule, note in db.execute(
            "SELECT surah, ayah, position, rule, COALESCE(note,'') "
            "FROM word_tajweed WHERE recitation_id=2 "
            "AND source IN ('khalaf-delta','edition-policy')"):
        legend = RULE2LEGEND.get(rule)
        if legend:
            marks.setdefault((s, a, p), {})[legend] = note or rule

    pages_out, adj, adj_id = {}, [], 0
    tot = dict(words=0, agree=0, a=0, b=0)
    for pg in PAGES:
        x = json.load(open(OUT / f"extract-{pg}.json"))
        pairs = x["pairs"]
        # fold end-box colors into the following word
        for i, p in enumerate(pairs):
            if p["token"]["char_type"] == "end" and p["box"]["colors"]:
                if i + 1 < len(pairs):
                    for c, n in p["box"]["colors"].items():
                        pairs[i + 1]["box"]["colors"][c] = \
                            pairs[i + 1]["box"]["colors"].get(c, 0) + n
                p["box"]["colors"] = {}

        rows = []
        counts = dict(words=0, agree=0, a=0, b=0)
        for p in pairs:
            tok = p["token"]
            if tok["char_type"] != "word":
                continue
            key = (tok["surah"], tok["ayah"], tok["position"])
            wid = f"{key[0]}:{key[1]}:{key[2]}"
            pdf_cls = set(p["box"]["colors"])
            ours = set()
            expl = {}
            for legend, kind, cit in deltas.get(key, []):
                ours.add(legend)
                expl[legend] = cit
            for legend, note in marks.get(key, {}).items():
                ours.add(legend)
                expl.setdefault(legend, note)
            counts["words"] += 1
            if pdf_cls == ours:
                counts["agree"] += 1
                if pdf_cls:
                    rows.append(dict(word=wid, text=tok["text"],
                                     classes=sorted(pdf_cls), verdict="agree",
                                     citations={c: expl[c] for c in pdf_cls}))
                continue
            # class-level discrepancies
            for c in sorted(pdf_cls | ours):
                in_pdf, in_ours = c in pdf_cls, c in ours
                if in_pdf and in_ours:
                    continue
                adj_id += 1
                if in_pdf and key in deltas and \
                        any(l == c for l, _, _ in deltas[key]):
                    bucket = "b"      # cited delta matches the PDF class
                elif in_pdf:
                    bucket = "a"      # PDF marks it, we predict nothing
                else:
                    bucket = "a"      # we predict, PDF does not mark
                adj.append(dict(
                    id=f"ADJ-{adj_id:03d}", page=pg, word=wid,
                    text=tok["text"], cls=c,
                    ours="yes" if in_ours else "no",
                    pdf="yes" if in_pdf else "no",
                    bucket=bucket,
                    evidence=f"crops/{pg}-{key[0]}-{key[1]}-{key[2]}.png"
                    if in_pdf else "(no PDF mark)",
                    citation=expl.get(c, ""),
                    ruling="PENDING — Abdullah"))
            has_a = any(d["bucket"] == "a" and d["word"] == wid for d in adj)
            has_b = any(d["bucket"] == "b" and d["word"] == wid for d in adj)
            if has_a:
                counts["a"] += 1
            elif has_b:
                counts["b"] += 1
            rows.append(dict(word=wid, text=tok["text"],
                             pdf=sorted(pdf_cls), ours=sorted(ours),
                             verdict="diff"))
        pages_out[pg] = dict(
            counts=counts, colored_or_diff=rows,
            agreement_pct=round(100 * counts["agree"] / counts["words"], 2))
        for k in tot:
            tot[k] += counts[k]

    agreement_pct = round(100 * tot["agree"] / tot["words"], 2)
    gate_pass = agreement_pct >= 99.9 and not FAILED_PAGES
    result = dict(pages=pages_out,
                  totals=dict(tot, agreement_pct=agreement_pct),
                  failed_pages=FAILED_PAGES,
                  gate_99_9_pct=gate_pass,
                  basmalah_deltas=[
                      dict(surah=s, ayah=a, kind=k, citation=c,
                           pdf_evidence="basmalah IS printed at the surah head "
                           "(recitation-scope delta, no color mark expected)")
                      for s, a, k, c in basmalah_deltas],
                  adjudication=adj,
                  runtime_sec=round(time.time() - t0, 2))
    (OUT / "diff.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=1))

    lines = [
        "# verify-mushaf full — RESULTS",
        "",
        f"Pages aligned & diffed: {len(PAGES)}/604. Failed alignment "
        f"(excluded from the gate, need manual review): {FAILED_PAGES or 'none'}.",
        "",
        f"**Total word-level agreement: {agreement_pct}%** "
        f"({'PASS' if gate_pass else 'FAIL'} — gate is >=99.9% AND zero failed pages)",
        "",
        f"words={tot['words']} agree={tot['agree']} bucket(a)={tot['a']} "
        f"bucket(b)={tot['b']} bucket(c)=0 (not machine-detectable — rasm "
        "verified only via 100% token alignment, per pilot RESULTS.md limitation)",
        "",
        f"Adjudication queue entries: {len(adj)} (see TAJWID_ADJUDICATION.md)",
        f"Basmalah junction deltas (recitation-scope, not color-checked): {len(basmalah_deltas)}",
        "",
        "## Per-page agreement (pages below 99.9%)",
        "",
        "| Page | Words | Agree | (a) | (b) | Agreement % |",
        "|---|---|---|---|---|---|",
    ]
    for pg in sorted(pages_out):
        d = pages_out[pg]
        if d["agreement_pct"] < 99.9:
            c = d["counts"]
            lines.append(f"| {pg} | {c['words']} | {c['agree']} | {c['a']} "
                         f"| {c['b']} | {d['agreement_pct']} |")
    (OUT / "RESULTS-full.md").write_text("\n".join(lines) + "\n")

    print(f"pages diffed: {len(PAGES)}/604, failed: {len(FAILED_PAGES)} {FAILED_PAGES}")
    print(f"total agreement {agreement_pct}% | gate_99_9_pct={gate_pass} | "
          f"adjudication entries: {len(adj)}")


if __name__ == "__main__":
    main()
