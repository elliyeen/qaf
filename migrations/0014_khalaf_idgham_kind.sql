-- 0014: add kind 'idgham' to khalaf_deltas (pilot finding M2, approved by
-- Abdullah 2026-07-04 with the pilot sign-off).
--
-- Ḥamzah's major idghāms (هَلْ تَرَىٰ، قَدْ جَآءَنَا، وَلَقَدْ زَيَّنَّا …) are riwāyah
-- divergences from Hafs and belong in the cited delta layer, but 0012's CHECK
-- had no 'idgham' kind. SQLite cannot ALTER a CHECK constraint, so rebuild.

CREATE TABLE khalaf_deltas_new (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    surah     INTEGER NOT NULL,
    ayah      INTEGER NOT NULL,
    position  INTEGER,
    kind      TEXT NOT NULL CHECK (kind IN
        ('rasm','vocalization','sakt','imalah','tashil','ishmam','naql',
         'basmalah','madd','idgham')),
    hafs      TEXT,
    khalaf    TEXT,
    citation  TEXT NOT NULL,
    status    TEXT NOT NULL DEFAULT 'candidate'
                   CHECK (status IN ('candidate','confirmed','rejected')),
    note      TEXT
);

INSERT INTO khalaf_deltas_new
    SELECT id, surah, ayah, position, kind, hafs, khalaf, citation, status, note
    FROM khalaf_deltas;

DROP TABLE khalaf_deltas;
ALTER TABLE khalaf_deltas_new RENAME TO khalaf_deltas;

CREATE INDEX idx_khalaf_deltas_ayah ON khalaf_deltas (surah, ayah);
