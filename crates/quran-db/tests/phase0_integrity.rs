//! Phase 0 integrity harness — runs against the real `qaf.db` at the
//! workspace root. These are the machine checks behind EVALS.md §Phase 0:
//! division data (604 pages / 30 juz / 60 hizb / 240 rub), Kufi ayah
//! counts, word-layout alignment, and the character inventory whitelist.
//!
//! Reference fixtures were generated from two independent sources that
//! were first proven to agree (scripts/verify_divisions.py):
//! Tanzil quran-data.xml (CC-BY) and the quran.com v4 API.

use sqlx::sqlite::SqlitePoolOptions;
use sqlx::{Row, SqlitePool};

pub const KUFI_AYAH_COUNTS: [u32; 114] = [
    7, 286, 200, 176, 120, 165, 206, 75, 129, 109, 123, 111, 43, 52, 99, 128,
    111, 110, 98, 135, 112, 78, 118, 64, 77, 227, 93, 88, 69, 60, 34, 30, 73,
    54, 45, 83, 182, 88, 75, 85, 54, 53, 89, 59, 37, 35, 38, 29, 18, 45, 60,
    49, 62, 55, 78, 96, 29, 22, 24, 13, 14, 11, 11, 18, 12, 12, 30, 52, 52,
    44, 28, 28, 20, 56, 40, 31, 50, 40, 46, 42, 29, 19, 36, 25, 22, 17, 19,
    26, 30, 20, 15, 21, 11, 8, 8, 19, 5, 8, 8, 11, 11, 8, 3, 9, 5, 4, 7, 3,
    6, 3, 5, 4, 5, 6,
];

pub const SURAH_START_PAGES: [u32; 114] = [
    1, 2, 50, 77, 106, 128, 151, 177, 187, 208, 221, 235, 249, 255, 262, 267,
    282, 293, 305, 312, 322, 332, 342, 350, 359, 367, 377, 385, 396, 404,
    411, 415, 418, 428, 434, 440, 446, 453, 458, 467, 477, 483, 489, 496,
    499, 502, 507, 511, 515, 518, 520, 523, 526, 528, 531, 534, 537, 542,
    545, 549, 551, 553, 554, 556, 558, 560, 562, 564, 566, 568, 570, 572,
    574, 575, 577, 578, 580, 582, 583, 585, 586, 587, 587, 589, 590, 591,
    591, 592, 593, 594, 595, 595, 596, 596, 597, 597, 598, 598, 599, 599,
    600, 600, 601, 601, 601, 602, 602, 602, 603, 603, 603, 604, 604, 604,
];

pub const JUZ_STARTS: [(u32, u32); 30] = [
    (1, 1), (2, 142), (2, 253), (3, 93), (4, 24), (4, 148), (5, 82), (6, 111),
    (7, 88), (8, 41), (9, 93), (11, 6), (12, 53), (15, 1), (17, 1), (18, 75),
    (21, 1), (23, 1), (25, 21), (27, 56), (29, 46), (33, 31), (36, 28),
    (39, 32), (41, 47), (46, 1), (51, 31), (58, 1), (67, 1), (78, 1),
];

/// Complete codepoint whitelist for the current base text (Hafs Uthmani,
/// QAC-derived, WITHOUT waqf signs / ayah markers — a known Phase 0 gap
/// recorded in RISKS.md R1). Any codepoint outside this set is a genuine
/// text-corruption signal and must fail loudly.
pub const CODEPOINT_WHITELIST: [char; 61] = [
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
    // Quranic annotation small letters / stops present in Hafs base
    '\u{06DC}', // small high seen
    '\u{06DF}', // small high rounded zero
    '\u{06E0}', // small high upright rectangular zero
    '\u{06E2}', // small high meem isolated
    '\u{06E3}', // small low seen
    '\u{06E5}', // small waw
    '\u{06E6}', // small yeh
    '\u{06E8}', // small high noon
    '\u{06EA}', // empty centre low stop (imalah, 11:41)
    '\u{06EB}', // empty centre high stop
    '\u{06EC}', // rounded high stop filled centre (ishmam, 12:11)
    '\u{06ED}', // small low meem
];

async fn pool() -> SqlitePool {
    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../qaf.db")
        .canonicalize()
        .expect("qaf.db not found at workspace root — Phase 0 harness needs the real database");
    SqlitePoolOptions::new()
        .max_connections(1)
        .connect(&format!("sqlite:{}?mode=ro", root.display()))
        .await
        .expect("failed to open qaf.db read-only")
}

#[tokio::test]
async fn surah_ayah_counts_match_kufi_reference() {
    let db = pool().await;
    let rows = sqlx::query(
        "SELECT s.id, s.ayah_count, COUNT(a.id) AS actual
         FROM surahs s JOIN ayahs a ON a.surah_id = s.id
         GROUP BY s.id ORDER BY s.id",
    )
    .fetch_all(&db)
    .await
    .unwrap();
    assert_eq!(rows.len(), 114, "expected 114 surahs");
    let mut total = 0u32;
    for row in &rows {
        let id: i64 = row.get("id");
        let declared: i64 = row.get("ayah_count");
        let actual: i64 = row.get("actual");
        let expected = KUFI_AYAH_COUNTS[(id - 1) as usize] as i64;
        assert_eq!(actual, expected, "surah {id}: ayah count vs Kufi reference");
        assert_eq!(declared, expected, "surah {id}: declared ayah_count");
        total += actual as u32;
    }
    assert_eq!(total, 6236, "total ayah count (Kufi)");
}

#[tokio::test]
async fn all_604_pages_present_with_juz() {
    let db = pool().await;
    let rows = sqlx::query("SELECT id, juz_id FROM pages ORDER BY id")
        .fetch_all(&db)
        .await
        .unwrap();
    assert_eq!(rows.len(), 604, "expected 604 pages");
    let mut prev_juz = 0i64;
    for (i, row) in rows.iter().enumerate() {
        let id: i64 = row.get("id");
        let juz: i64 = row.get("juz_id");
        assert_eq!(id, i as i64 + 1, "pages must be contiguous 1..=604");
        assert!((1..=30).contains(&juz), "page {id}: juz {juz} out of range");
        assert!(juz >= prev_juz, "page {id}: juz decreases");
        prev_juz = juz;
    }
}

#[tokio::test]
async fn every_ayah_has_divisions_and_they_are_monotonic() {
    let db = pool().await;
    let rows = sqlx::query(
        "SELECT surah_id, ayah_number, page_id, juz_id, hizb, rub
         FROM ayahs ORDER BY surah_id, ayah_number",
    )
    .fetch_all(&db)
    .await
    .unwrap();
    assert_eq!(rows.len(), 6236);
    let (mut pp, mut pj, mut ph, mut pr) = (0i64, 0i64, 0i64, 0i64);
    for row in &rows {
        let s: i64 = row.get("surah_id");
        let a: i64 = row.get("ayah_number");
        let page: Option<i64> = row.get("page_id");
        let juz: Option<i64> = row.get("juz_id");
        let hizb: Option<i64> = row.get("hizb");
        let rub: Option<i64> = row.get("rub");
        let (page, juz, hizb, rub) = (
            page.unwrap_or_else(|| panic!("{s}:{a} missing page")),
            juz.unwrap_or_else(|| panic!("{s}:{a} missing juz")),
            hizb.unwrap_or_else(|| panic!("{s}:{a} missing hizb")),
            rub.unwrap_or_else(|| panic!("{s}:{a} missing rub")),
        );
        assert!((1..=604).contains(&page), "{s}:{a} page {page}");
        assert!((1..=30).contains(&juz), "{s}:{a} juz {juz}");
        assert!((1..=60).contains(&hizb), "{s}:{a} hizb {hizb}");
        assert!((1..=240).contains(&rub), "{s}:{a} rub {rub}");
        assert!(page >= pp, "{s}:{a} page decreases");
        assert!(juz >= pj, "{s}:{a} juz decreases");
        assert!(hizb >= ph, "{s}:{a} hizb decreases");
        assert!(rub >= pr, "{s}:{a} rub decreases");
        (pp, pj, ph, pr) = (page, juz, hizb, rub);
    }
    assert_eq!(pp, 604, "last ayah must be on page 604");
    assert_eq!(pj, 30);
    assert_eq!(ph, 60);
    assert_eq!(pr, 240);
}

#[tokio::test]
async fn surah_start_pages_match_reference() {
    let db = pool().await;
    let rows = sqlx::query(
        "SELECT surah_id, page_id FROM ayahs WHERE ayah_number = 1 ORDER BY surah_id",
    )
    .fetch_all(&db)
    .await
    .unwrap();
    assert_eq!(rows.len(), 114);
    for row in &rows {
        let s: i64 = row.get("surah_id");
        let page: i64 = row.get("page_id");
        assert_eq!(
            page,
            SURAH_START_PAGES[(s - 1) as usize] as i64,
            "surah {s} start page"
        );
    }
}

#[tokio::test]
async fn juz_starts_match_reference() {
    let db = pool().await;
    for (i, (s, a)) in JUZ_STARTS.iter().enumerate() {
        let juz_expected = i as i64 + 1;
        let juz: i64 = sqlx::query_scalar(
            "SELECT juz_id FROM ayahs WHERE surah_id = ? AND ayah_number = ?",
        )
        .bind(*s as i64)
        .bind(*a as i64)
        .fetch_one(&db)
        .await
        .unwrap();
        assert_eq!(juz, juz_expected, "juz {juz_expected} must start at {s}:{a}");
        if !(*s == 1 && *a == 1) {
            // the ayah immediately before the boundary belongs to the previous juz
            let prev: i64 = sqlx::query_scalar(
                "SELECT juz_id FROM ayahs WHERE (surah_id, ayah_number) = (
                   SELECT surah_id, ayah_number FROM ayahs
                   WHERE (surah_id < ?) OR (surah_id = ? AND ayah_number < ?)
                   ORDER BY surah_id DESC, ayah_number DESC LIMIT 1)",
            )
            .bind(*s as i64)
            .bind(*s as i64)
            .bind(*a as i64)
            .fetch_one(&db)
            .await
            .unwrap();
            assert_eq!(prev, juz_expected - 1, "ayah before juz {juz_expected} boundary");
        }
    }
}

#[tokio::test]
async fn word_layout_aligns_with_words_table() {
    let db = pool().await;
    let (total, word_rows, end_rows): (i64, i64, i64) = {
        let row = sqlx::query(
            "SELECT COUNT(*) AS t,
                    SUM(char_type = 'word') AS w,
                    SUM(char_type = 'end') AS e
             FROM word_layout",
        )
        .fetch_one(&db)
        .await
        .unwrap();
        (row.get("t"), row.get("w"), row.get("e"))
    };
    assert_eq!(word_rows, 77_429, "layout word count must equal words table");
    assert_eq!(end_rows, 6_236, "one end marker per ayah");
    assert_eq!(total, 83_665);

    let mismatches: i64 = sqlx::query_scalar(
        "SELECT COUNT(*) FROM
           (SELECT surah, ayah, COUNT(*) n FROM words GROUP BY surah, ayah) w
         JOIN
           (SELECT surah, ayah, COUNT(*) n FROM word_layout
            WHERE char_type = 'word' GROUP BY surah, ayah) l
           ON w.surah = l.surah AND w.ayah = l.ayah
         WHERE w.n != l.n",
    )
    .fetch_one(&db)
    .await
    .unwrap();
    assert_eq!(mismatches, 0, "per-ayah QAC vs QPC word-count mismatches");
}

#[tokio::test]
async fn character_inventory_within_whitelist() {
    let db = pool().await;
    let texts: Vec<String> = sqlx::query_scalar("SELECT text_uthmani FROM ayahs")
        .fetch_all(&db)
        .await
        .unwrap();
    assert_eq!(texts.len(), 6236);
    let whitelist: std::collections::HashSet<char> =
        CODEPOINT_WHITELIST.iter().copied().collect();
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
        "codepoints outside whitelist (possible corruption): {:?}",
        unknown
            .iter()
            .map(|(c, n)| format!("U+{:04X} x{}", *c as u32, n))
            .collect::<Vec<_>>()
    );
}
