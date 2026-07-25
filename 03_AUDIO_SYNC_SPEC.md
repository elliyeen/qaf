# 03_AUDIO_SYNC_SPEC.md

# Audio Architecture

Reciter:

Abdur Rashid Sufi

Riwayah:

Khalaf ʿan Hamzah

---

# Source

QuranicAudio

---

# Folder Structure

audio/

001.mp3

002.mp3

...

114.mp3

---

# Timestamp Schema

```json
{
  "surah":1,
  "ayah":1,
  "start_ms":0,
  "end_ms":4500
}
```

---

# Synchronization

Audio

↓

Current timestamp

↓

Find ayah

↓

Highlight ayah

↓

Auto-scroll

---

# Playback Features

* Play
* Pause
* Repeat ayah
* Repeat page
* Repeat range

---

# Speeds

0.5x

0.75x

1.0x

1.25x

1.5x

---

# Future

Word-level timestamps

Tajwīd highlighting

Memorization mode
