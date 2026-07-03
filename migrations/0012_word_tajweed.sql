-- 0012: R1 + R2 implementation (per RISKS.md, ruled by Abdullah 2026-07-03).
--
-- R1 — the tajwīd layer moves from char-offset spans (tajweed_spans, retained
-- until the word-level layer passes the PDF gate) to word-level classification
-- keyed (recitation, surah, ayah, position), matching the Ground-Truth Protocol
-- which compares word-level color classes against the Khalaf PDF.
-- The marks-bearing quran.com/QPC Uthmani text becomes the rendering text
-- (ayahs.text_qpc); ayahs.text_uthmani (QAC, checksummed) stays the alignment
-- and morphology key — do not overwrite it.
--
-- R2 — Khalaf ʿan Ḥamzah data is DERIVED from the Hafs base plus qirāʾah rules
-- (no machine-readable Khalaf source exists anywhere). Every derivation step is
-- a row in khalaf_deltas carrying a rule citation (Shāṭibiyyah/Ṭayyibah) and an
-- adjudication status; the PDF remains the independent verification oracle.

-- Marks-bearing rendering text (waqf signs, rub al-hizb, sajdah marks).
-- Source: quran.com v4 /quran/verses/uthmani — see reports/qpc-text-manifest.json.
ALTER TABLE ayahs ADD COLUMN text_qpc TEXT;

-- Word-level tajwīd classification. `position` is the QAC word position
-- (words.position / word_layout.position for char_type='word').
-- A word may carry several rules (e.g. a madd letter inside an ikhfa window),
-- hence rule is part of the primary key.
CREATE TABLE word_tajweed (
    recitation_id INTEGER NOT NULL REFERENCES recitations(id) ON DELETE CASCADE,
    surah         INTEGER NOT NULL,
    ayah          INTEGER NOT NULL,
    position      INTEGER NOT NULL,
    rule          TEXT    NOT NULL CHECK (rule IN (
        'ghunnah', 'idgham_ghunnah', 'idgham_bila_ghunnah', 'idgham_shafawi',
        'ikhfa', 'ikhfa_shafawi', 'iqlab', 'izhar', 'izhar_shafawi',
        'madd_tabii', 'madd_muttasil', 'madd_munfasil', 'madd_lazim',
        'madd_arid', 'madd_lin', 'madd_badal', 'qalqalah',
        'sakt', 'imalah', 'tashil', 'naql', 'ishmam'
    )),
    -- Provenance: 'span-derived' (mechanical projection of tajweed_spans),
    -- 'khalaf-delta' (added by a cited khalaf_deltas row), 'manual'.
    source        TEXT    NOT NULL DEFAULT 'span-derived',
    note          TEXT,
    PRIMARY KEY (recitation_id, surah, ayah, position, rule)
);

CREATE INDEX idx_word_tajweed_ayah ON word_tajweed (surah, ayah);

-- The Khalaf delta layer: every difference from the Hafs base is one cited row.
-- `position` NULL means the delta applies at ayah/surah scope (e.g. basmalah
-- handling between consecutive surahs).
CREATE TABLE khalaf_deltas (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    surah     INTEGER NOT NULL,
    ayah      INTEGER NOT NULL,
    position  INTEGER,
    -- What kind of divergence this is:
    --   rasm          — letter-skeleton difference (bucket-c risk if wrong!)
    --   vocalization  — harakah/shaddah/dagger-alif difference
    --   sakt / imalah / tashil / ishmam / naql — Khalaf-specific annotations
    --   basmalah      — surah-junction handling (Hamzah joins without basmalah)
    --   madd          — madd-length class difference (Hamzah reads tul)
    kind      TEXT NOT NULL CHECK (kind IN
        ('rasm','vocalization','sakt','imalah','tashil','ishmam','naql','basmalah','madd')),
    hafs      TEXT,           -- the Hafs form (word or description)
    khalaf    TEXT,           -- the Khalaf form
    citation  TEXT NOT NULL,  -- named rule source (Shatibiyyah bab/line, Tayyibah, ...)
    -- Adjudication workflow (TEST_CASE.md Table 3):
    --   candidate   — proposed from rules, NOT yet verified against the PDF
    --   confirmed   — verified against the PDF by Abdullah
    --   rejected    — wrong; must not be applied
    status    TEXT NOT NULL DEFAULT 'candidate'
                   CHECK (status IN ('candidate','confirmed','rejected')),
    note      TEXT
);

CREATE INDEX idx_khalaf_deltas_ayah ON khalaf_deltas (surah, ayah);
