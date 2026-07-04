# TAJWID_ADJUDICATION — Khalaf ʿan Ḥamzah delta queue (pilot scope)

Every row is a **candidate** derived from qirāʾah rules (RISKS.md R2 path).
Nothing is applied beyond the pilot until Abdullah confirms it against the
PDF (`data/reference/khalaf-an-hamzah.pdf`). Citations are from memory and
MUST be verified against a printed Shāṭibiyyah — [VERIFY] marks each one.

Rulings: edit `khalaf_deltas.status` → 'confirmed' or 'rejected', then
re-run `scripts/derive_khalaf.py` consumers. Madd lengths (Ḥamzah reads
muttasil/munfasil bi-l-tul) are a class-level difference, not per-word
rows; waqf-specific Ḥamzah hamz changes (tashil etc.) apply at pause sites
only and are deferred to rendering — both noted here so the pilot's ΔE
diff explains them if the PDF marks them.

| ID | Ayah | Word | Kind | Hafs | Khalaf | Citation | Status |
|----|------|------|------|------|--------|----------|--------|
| ADJ-164 | 1:4 | 1 | vocalization | مَٰلِكِ | مَلِكِ | al-Shāṭibiyyah, farsh Umm al-Qurʾān: مالك بالألف لعاصم والكسائي — Ḥamzah (Khalaf) reads مَلِكِ without alif [VERIFY line] | PENDING — Abdullah |
| ADJ-165 | 1:6 | 2 | ishmam | ٱلصِّرَٰطَ | ishmām al-ṣād zāyan | al-Shāṭibiyyah, farsh Umm al-Qurʾān: الصراط — Khalaf ʿan Ḥamzah with ishmām of ṣād toward zāy [VERIFY line] | PENDING — Abdullah |
| ADJ-166 | 1:7 | 1 | ishmam | صِرَٰطَ | ishmām al-ṣād zāyan | same rule as 1:6 (صراط wherever it occurs) [VERIFY] | PENDING — Abdullah |
| ADJ-167 | 1:7 | 4 | vocalization | عَلَيْهِمْ | عَلَيْهُمْ | al-Shāṭibiyyah, usul: عليهم/إليهم/لديهم بضم الهاء لحمزة وصلاً ووقفاً [VERIFY line] | PENDING — Abdullah |
| ADJ-168 | 1:7 | 7 | vocalization | عَلَيْهِمْ | عَلَيْهُمْ | al-Shāṭibiyyah, usul: عليهم/إليهم/لديهم بضم الهاء لحمزة وصلاً ووقفاً [VERIFY line] | PENDING — Abdullah |
| ADJ-200 | 67:1 | — | basmalah | basmalah printed at surah head (Hafs convention) | no basmalah — Hamzah joins consecutive surahs | al-Shāṭibiyyah, bāb al-basmalah: Ḥamzah joins consecutive sūrahs (Mulk follows Taḥrīm) without basmalah [VERIFY] | PENDING — Abdullah |
| ADJ-169 | 67:1 | 8 | sakt | شَىْءٍ | sakt on شيء: شَىْءٍ | Khalaf ʿan Ḥamzah: sakt on شيء (al-Shāṭibiyyah) [VERIFY] | PENDING — Abdullah |
| ADJ-170 | 67:2 | 5 | sakt | لِيَبْلُوَكُمْ | sakt (mafsul) at لِيَبْلُوَكُمْ ← أَيُّكُمْ | Khalaf ʿan Ḥamzah: sakt on al-mafsul before hamz — bi-khulf per Shāṭibiyyah; PDF decides which way this edition prints [VERIFY] | PENDING — Abdullah |
| ADJ-171 | 67:2 | 6 | sakt | أَيُّكُمْ | sakt (mafsul) at أَيُّكُمْ ← أَحْسَنُ | Khalaf ʿan Ḥamzah: sakt on al-mafsul before hamz — bi-khulf per Shāṭibiyyah; PDF decides which way this edition prints [VERIFY] | PENDING — Abdullah |
| ADJ-173 | 67:3 | 7 | imalah | تَرَىٰ | imālah kubrā on تَرَىٰ | Ḥamzah wa-l-Kisāʾī: imālah of alif from yāʾ (al-Shāṭibiyyah, bāb al-imālah) [VERIFY scope] | PENDING — Abdullah |
| ADJ-172 | 67:3 | 12 | vocalization | تَفَٰوُتٍ | تَفَوُّتٍ | al-Shāṭibiyyah, farsh al-Mulk: تفاوت بالقصر وتشديد الواو لحمزة والكسائي [VERIFY line] | PENDING — Abdullah |
| ADJ-174 | 67:3 | 15 | idgham | هَلْ | idghām: هَلْ ← تَرَىٰ | Ḥamzah wa-l-Kisāʾī: idghām of lām of هَلْ into tāʾ (هَلْ تَرَىٰ) — al-Shāṭibiyyah, bāb idghām hal wa-bal [VERIFY line + scope] | PENDING — Abdullah |
| ADJ-175 | 67:3 | 16 | imalah | تَرَىٰ | imālah kubrā on تَرَىٰ | Ḥamzah wa-l-Kisāʾī: imālah of alif from yāʾ (al-Shāṭibiyyah, bāb al-imālah) [VERIFY scope] | PENDING — Abdullah |
| ADJ-176 | 67:4 | 5 | sakt | يَنقَلِبْ | sakt (mafsul) at يَنقَلِبْ ← إِلَيْكَ | Khalaf ʿan Ḥamzah: sakt on al-mafsul before hamz — bi-khulf per Shāṭibiyyah; PDF decides which way this edition prints [VERIFY] | PENDING — Abdullah |
| ADJ-177 | 67:5 | 1 | idgham | وَلَقَدْ | idghām: وَلَقَدْ ← زَيَّنَّا | Ḥamzah: idghām of dāl of قَدْ into the following letter (جذزسشصضظ) — al-Shāṭibiyyah, bāb idghām dāl qad [VERIFY line + letter set] | PENDING — Abdullah |
| ADJ-178 | 67:5 | 4 | imalah | ٱلدُّنْيَا | imālah on ٱلدُّنْيَا | Ḥamzah wa-l-Kisāʾī: imālah of ٱلدُّنْيَا (dhawāt al-yāʾ, fuʿlā form) — al-Shāṭibiyyah, bāb al-imālah [VERIFY line] | PENDING — Abdullah |
| ADJ-179 | 67:9 | 2 | imalah | بَلَىٰ | imālah kubrā on بَلَىٰ | Ḥamzah wa-l-Kisāʾī: imālah of alif from yāʾ (al-Shāṭibiyyah, bāb al-imālah) [VERIFY scope] | PENDING — Abdullah |
| ADJ-180 | 67:9 | 3 | idgham | قَدْ | idghām: قَدْ ← جَآءَنَا | Ḥamzah: idghām of dāl of قَدْ into the following letter (جذزسشصضظ) — al-Shāṭibiyyah, bāb idghām dāl qad [VERIFY line + letter set] | PENDING — Abdullah |
| ADJ-181 | 67:9 | 4 | imalah | جَآءَنَا | imālah on جَآءَنَا | Ḥamzah wa-Ibn Dhakwān: imālah of جاء (alif from yāʾ, ajwaf verb) — al-Shāṭibiyyah, bāb al-imālah [VERIFY line] | PENDING — Abdullah |
| ADJ-182 | 67:9 | 12 | sakt | شَىْءٍ | sakt on شيء: شَىْءٍ | Khalaf ʿan Ḥamzah: sakt on شيء (al-Shāṭibiyyah) [VERIFY] | PENDING — Abdullah |
| ADJ-183 | 67:9 | 12 | sakt | شَىْءٍ | sakt (mafsul) at شَىْءٍ ← إِنْ | Khalaf ʿan Ḥamzah: sakt on al-mafsul before hamz — bi-khulf per Shāṭibiyyah; PDF decides which way this edition prints [VERIFY] | PENDING — Abdullah |
| ADJ-184 | 67:9 | 13 | sakt | إِنْ | sakt (mafsul) at إِنْ ← أَنتُمْ | Khalaf ʿan Ḥamzah: sakt on al-mafsul before hamz — bi-khulf per Shāṭibiyyah; PDF decides which way this edition prints [VERIFY] | PENDING — Abdullah |
| ADJ-185 | 67:9 | 14 | sakt | أَنتُمْ | sakt (mafsul) at أَنتُمْ ← إِلَّا | Khalaf ʿan Ḥamzah: sakt on al-mafsul before hamz — bi-khulf per Shāṭibiyyah; PDF decides which way this edition prints [VERIFY] | PENDING — Abdullah |
| ADJ-201 | 78:1 | — | basmalah | basmalah printed at surah head (Hafs convention) | no basmalah — Hamzah joins consecutive surahs | al-Shāṭibiyyah, bāb al-basmalah: Ḥamzah joins consecutive sūrahs (Nabaʾ follows Mursalāt) without basmalah [VERIFY] | PENDING — Abdullah |
| ADJ-186 | 78:6 | 3 | sakt | ٱلْأَرْضَ | sakt on أل before hamzah in ٱلْأَرْضَ | Khalaf ʿan Ḥamzah: sakt on أل before hamz (al-Shāṭibiyyah, bāb waqf Ḥamzah wa-Hishām) [VERIFY] | PENDING — Abdullah |
| ADJ-187 | 78:8 | 1 | sakt | وَخَلَقْنَٰكُمْ | sakt (mafsul) at وَخَلَقْنَٰكُمْ ← أَزْوَٰجًا | Khalaf ʿan Ḥamzah: sakt on al-mafsul before hamz — bi-khulf per Shāṭibiyyah; PDF decides which way this edition prints [VERIFY] | PENDING — Abdullah |
| ADJ-188 | 78:16 | 1 | sakt | وَجَنَّٰتٍ | sakt (mafsul) at وَجَنَّٰتٍ ← أَلْفَافًا | Khalaf ʿan Ḥamzah: sakt on al-mafsul before hamz — bi-khulf per Shāṭibiyyah; PDF decides which way this edition prints [VERIFY] | PENDING — Abdullah |
| ADJ-189 | 78:16 | 2 | sakt | أَلْفَافًا | sakt (mafsul) at أَلْفَافًا ← إِنَّ | Khalaf ʿan Ḥamzah: sakt on al-mafsul before hamz — bi-khulf per Shāṭibiyyah; PDF decides which way this edition prints [VERIFY] | PENDING — Abdullah |
| ADJ-190 | 78:19 | 3 | sakt | فَكَانَتْ | sakt (mafsul) at فَكَانَتْ ← أَبْوَٰبًا | Khalaf ʿan Ḥamzah: sakt on al-mafsul before hamz — bi-khulf per Shāṭibiyyah; PDF decides which way this edition prints [VERIFY] | PENDING — Abdullah |
| ADJ-191 | 78:20 | 3 | idgham | فَكَانَتْ | idghām tāʾ al-taʾnīth: فَكَانَتْ ← سَرَابًا | Ḥamzah: idghām of tāʾ al-taʾnīth into ثجزسصظ — al-Shāṭibiyyah, bāb idghām ḥurūf qarubat makhārijuhā [VERIFY line + exact letter set] | PENDING — Abdullah |
| ADJ-192 | 78:20 | 4 | sakt | سَرَابًا | sakt (mafsul) at سَرَابًا ← إِنَّ | Khalaf ʿan Ḥamzah: sakt on al-mafsul before hamz — bi-khulf per Shāṭibiyyah; PDF decides which way this edition prints [VERIFY] | PENDING — Abdullah |
| ADJ-193 | 78:23 | 1 | vocalization | لَّٰبِثِينَ | لَّبِثِينَ | al-Shāṭibiyyah, farsh ʿAmma: لابثين بغير ألف لحمزة [VERIFY line + whether al-Kisāʾī shares it] | PENDING — Abdullah |
| ADJ-194 | 78:24 | 6 | sakt | شَرَابًا | sakt (mafsul) at شَرَابًا ← إِلَّا | Khalaf ʿan Ḥamzah: sakt on al-mafsul before hamz — bi-khulf per Shāṭibiyyah; PDF decides which way this edition prints [VERIFY] | PENDING — Abdullah |
| ADJ-195 | 78:26 | 2 | sakt | وِفَاقًا | sakt (mafsul) at وِفَاقًا ← إِنَّهُمْ | Khalaf ʿan Ḥamzah: sakt on al-mafsul before hamz — bi-khulf per Shāṭibiyyah; PDF decides which way this edition prints [VERIFY] | PENDING — Abdullah |
| ADJ-196 | 78:29 | 2 | sakt | شَىْءٍ | sakt on شيء: شَىْءٍ | Khalaf ʿan Ḥamzah: sakt on شيء (al-Shāṭibiyyah) [VERIFY] | PENDING — Abdullah |
| ADJ-197 | 78:29 | 2 | sakt | شَىْءٍ | sakt (mafsul) at شَىْءٍ ← أَحْصَيْنَٰهُ | Khalaf ʿan Ḥamzah: sakt on al-mafsul before hamz — bi-khulf per Shāṭibiyyah; PDF decides which way this edition prints [VERIFY] | PENDING — Abdullah |
| ADJ-198 | 78:30 | 3 | sakt | نَّزِيدَكُمْ | sakt (mafsul) at نَّزِيدَكُمْ ← إِلَّا | Khalaf ʿan Ḥamzah: sakt on al-mafsul before hamz — bi-khulf per Shāṭibiyyah; PDF decides which way this edition prints [VERIFY] | PENDING — Abdullah |
| ADJ-199 | 78:30 | 5 | sakt | عَذَابًا | sakt (mafsul) at عَذَابًا ← إِنَّ | Khalaf ʿan Ḥamzah: sakt on al-mafsul before hamz — bi-khulf per Shāṭibiyyah; PDF decides which way this edition prints [VERIFY] | PENDING — Abdullah |
