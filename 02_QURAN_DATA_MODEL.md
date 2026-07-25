# 02_QURAN_DATA_MODEL.md

# Data Architecture

## Hierarchy

Qur'an
└── Sūrah
└── Āyah

---

# Surah Schema

```json
{
  "id": 1,
  "name_ar": "",
  "name_en": "",
  "revelation": "",
  "ayah_count": 7
}
```

---

# Ayah Schema

```json
{
  "surah": 1,
  "ayah": 1,
  "text_uthmani": "",
  "page": 1,
  "juz": 1,
  "hizb": 1,
  "rub": 1
}
```

---

# Page Schema

```json
{
  "page": 1,
  "surahs": [],
  "ayahs": []
}
```

---

# Navigation Indexes

* Surah Index
* Ayah Index
* Page Index
* Juz Index
* Hizb Index

---

# Search Index

Arabic text

Roots

Keywords

Translations

---

# Metadata

* Sajdah
* Makki/Madani
* Waqf
* Bismillah

---

# Validation

Every ayah must be verified by a Qirāʾāt specialist.
