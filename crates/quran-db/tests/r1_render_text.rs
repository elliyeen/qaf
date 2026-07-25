//! R1 integrity harness (migrations 0012–0013, ruled by Abdullah 2026-07-03).
//!
//! The marks-bearing quran.com/QPC Uthmani text is the rendering text:
//! `ayahs.text_qpc` at ayah level, `word_layout.text` at word level (derived
//! from text_qpc by scripts/load_word_text.py — see its header for the
//! standalone-mark attachment and merge rules). `ayahs.text_uthmani` (QAC,
//! checksummed) remains the alignment/morphology key.
//!
//! Loader-side letter-equivalence proofs live in reports/qpc-text-manifest.json
//! and reports/word-text-manifest.json; these tests pin the invariants so any
//! later data change breaks the build, not the mushaf.

use sqlx::sqlite::SqlitePoolOptions;
use sqlx::{Row, SqlitePool};

/// (codepoint, expected total count) for every annotation mark the Madani
/// mushaf prints and the Hafs QPC text carries. U+06DD (end-of-ayah) is
/// intentionally absent: the medallion is rendered from word_layout
/// char_type='end' rows, whose text is the ayah number in Arabic-Indic digits.
const MARK_COUNTS: [(char, i64, &str); 8] = [
    ('\u{06D6}', 1682, "waqf sala"),
    ('\u{06D7}', 603, "waqf qala"),
    ('\u{06D8}', 22, "waqf meem"),
    ('\u{06D9}', 68, "waqf la"),
    ('\u{06DA}', 1972, "waqf jeem"),
    ('\u{06DB}', 12, "waqf three dots"),
    ('\u{06DE}', 199, "rub el hizb"),
    ('\u{06E9}', 15, "sajdah"),
];

/// Complete codepoint whitelist for text_qpc: the QAC base inventory
/// (phase0_integrity::CODEPOINT_WHITELIST, duplicated here as an independent
/// gate) plus the eight structural marks and U+06E7 small high yeh (QPC's
/// encoding of QAC's U+06E6 small yeh — R6). Any codepoint outside this set
/// is a genuine corruption signal and must fail loudly.
const QPC_WHITELIST: [char; 70] = [
    ' ',
    // base letters
    'ء', 'أ', 'ؤ', 'إ', 'ئ', 'ا', 'ب', 'ة', 'ت', 'ث', 'ج', 'ح', 'خ', 'د',
    'ذ', 'ر', 'ز', 'س', 'ش', 'ص', 'ض', 'ط', 'ظ', 'ع', 'غ', 'ف', 'ق', 'ك',
    'ل', 'م', 'ن', 'ه', 'و', 'ى', 'ي', 'ٱ',
    // tatweel
    'ـ',
    // harakat + tanwin
    'ً', 'ٌ', 'ٍ', 'َ', 'ُ', 'ِ', 'ّ', 'ْ',
    // combining hamza, maddah, superscript alef
    'ٓ', 'ٔ', 'ٰ',
    // Quranic annotation small letters / stops
    '\u{06DC}', '\u{06DF}', '\u{06E0}', '\u{06E2}', '\u{06E3}', '\u{06E5}',
    '\u{06E6}', '\u{06E8}', '\u{06EA}', '\u{06EB}', '\u{06EC}', '\u{06ED}',
    // marks-bearing additions (QPC only)
    '\u{06D6}', '\u{06D7}', '\u{06D8}', '\u{06D9}', '\u{06DA}', '\u{06DB}',
    '\u{06DE}', '\u{06E7}', '\u{06E9}',
];

async fn pool() -> SqlitePool {
    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../qaf.db")
        .canonicalize()
        .expect("qaf.db not found at workspace root");
    SqlitePoolOptions::new()
        .max_connections(1)
        .connect(&format!("sqlite:{}?mode=ro", root.display()))
        .await
        .expect("failed to open qaf.db read-only")
}

#[tokio::test]
async fn text_qpc_present_with_exact_mark_inventory() {
    let db = pool().await;
    let texts: Vec<String> = sqlx::query_scalar("SELECT text_qpc FROM ayahs")
        .fetch_all(&db)
        .await
        .expect("text_qpc must be non-null on every ayah");
    assert_eq!(texts.len(), 6236);
    for (mark, expected, name) in MARK_COUNTS {
        let n: i64 = texts
            .iter()
            .map(|t| t.chars().filter(|c| *c == mark).count() as i64)
            .sum();
        assert_eq!(n, expected, "{name} (U+{:04X}) count", mark as u32);
    }
}

#[tokio::test]
async fn text_qpc_codepoints_within_whitelist() {
    let db = pool().await;
    let texts: Vec<String> = sqlx::query_scalar("SELECT text_qpc FROM ayahs")
        .fetch_all(&db)
        .await
        .unwrap();
    let whitelist: std::collections::HashSet<char> =
        QPC_WHITELIST.iter().copied().collect();
    let mut unknown = std::collections::BTreeMap::new();
    for t in &texts {
        for ch in t.chars() {
            if !whitelist.contains(&ch) {
                *unknown.entry(ch).or_insert(0u32) += 1;
            }
        }
    }
    assert!(
        unknown.is_empty(),
        "codepoints outside QPC whitelist: {:?}",
        unknown
            .iter()
            .map(|(c, n)| format!("U+{:04X} x{}", *c as u32, n))
            .collect::<Vec<_>>()
    );
}

#[tokio::test]
async fn word_layout_text_complete_and_marks_match_ayah_text() {
    let db = pool().await;
    let nulls: i64 = sqlx::query_scalar("SELECT COUNT(*) FROM word_layout WHERE text IS NULL")
        .fetch_one(&db)
        .await
        .unwrap();
    assert_eq!(nulls, 0, "every word_layout row must carry rendering text");

    // The word tokens must contain exactly the marks the ayah text contains —
    // nothing dropped, nothing duplicated by the attachment rules.
    let word_texts: Vec<String> =
        sqlx::query_scalar("SELECT text FROM word_layout WHERE char_type = 'word'")
            .fetch_all(&db)
            .await
            .unwrap();
    assert_eq!(word_texts.len(), 77_429);
    for (mark, expected, name) in MARK_COUNTS {
        let n: i64 = word_texts
            .iter()
            .map(|t| t.chars().filter(|c| *c == mark).count() as i64)
            .sum();
        assert_eq!(n, expected, "{name} (U+{:04X}) count over word tokens", mark as u32);
    }
}

#[tokio::test]
async fn end_markers_are_ayah_numbers_in_arabic_indic_digits() {
    let db = pool().await;
    let rows = sqlx::query(
        "SELECT ayah, text FROM word_layout WHERE char_type = 'end'",
    )
    .fetch_all(&db)
    .await
    .unwrap();
    assert_eq!(rows.len(), 6_236);
    const DIGITS: [char; 10] = ['٠', '١', '٢', '٣', '٤', '٥', '٦', '٧', '٨', '٩'];
    for row in &rows {
        let ayah: i64 = row.get("ayah");
        let text: String = row.get("text");
        let expected: String = ayah
            .to_string()
            .chars()
            .map(|d| DIGITS[d.to_digit(10).unwrap() as usize])
            .collect();
        assert_eq!(text, expected, "end marker for ayah {ayah}");
    }
}

#[tokio::test]
async fn word_render_spot_checks() {
    let db = pool().await;
    let get = |s: i64, a: i64, p: i64| {
        let db = db.clone();
        async move {
            sqlx::query_scalar::<_, String>(
                "SELECT text FROM word_layout WHERE surah=? AND ayah=? AND position=?",
            )
            .bind(s)
            .bind(a)
            .bind(p)
            .fetch_one(&db)
            .await
            .unwrap()
        }
    };
    assert_eq!(get(1, 1, 1).await, "بِسْمِ");
    // rub el hizb prefixes its word (first rub mark, 2:26)
    assert!(get(2, 26, 1).await.starts_with("\u{06DE} "), "2:26:1 must start with ۞");
    // saktah attaches to its word (18:1 عِوَجَا — mark is part of the token)
    assert!(get(18, 1, 11).await.contains('\u{06DC}'), "18:1:11 must carry saktah");
    // QAC one-position/two-rasm-units words keep their internal space
    assert_eq!(get(37, 130, 3).await, "إِلْ يَاسِينَ");
    assert_eq!(get(2, 181, 3).await, "بَعْدَ مَا");
}
