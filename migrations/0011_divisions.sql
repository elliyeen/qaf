-- 0011: Mushaf divisions — hizb/rub per ayah + per-word page/line layout.
--
-- Division data is the established Madani 604-page convention, loaded from
-- quran.com v4 and cross-verified against Tanzil quran-data.xml (CC-BY);
-- see scripts/verify_divisions.py. Any conflict between the two references
-- halts Phase 0 — do not hand-edit these values.

ALTER TABLE ayahs ADD COLUMN hizb INTEGER;
ALTER TABLE ayahs ADD COLUMN rub  INTEGER;

-- Per-word position on the printed Madani page (QPC layout).
-- char_type 'end' rows are ayah-end markers, which occupy a word slot
-- in the page layout but do not exist in the QAC-derived `words` table.
CREATE TABLE word_layout (
    page      INTEGER NOT NULL CHECK (page BETWEEN 1 AND 604),
    line      INTEGER NOT NULL CHECK (line BETWEEN 1 AND 15),
    surah     INTEGER NOT NULL,
    ayah      INTEGER NOT NULL,
    position  INTEGER NOT NULL,
    char_type TEXT    NOT NULL DEFAULT 'word' CHECK (char_type IN ('word', 'end')),
    PRIMARY KEY (surah, ayah, position)
);

CREATE INDEX idx_word_layout_page ON word_layout (page, line);
