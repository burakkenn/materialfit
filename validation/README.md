# Gerçek veriyle doğrulama

`raw/` git'e eklenmez; aşağıdaki kaynaklardan yeniden indirilir. Çalıştırma: `.venv\Scripts\python validation\run_validation.py` → `results.csv`.

| Veri | Kaynak | Kullanılan |
|---|---|---|
| Al 6061-T651, 9 lot, DIC gerinimi, 2 inç ölçü boyu | Mendeley Data rd6jm9tyb6 v2 | `T_020_*` (oda sıcaklığı, tek eksenli, 19 numune) |
| QP1000 / Q&P 980 çelik, RD/DD/TD yönleri | Zenodo 14609769 (CC-BY-4.0; Li et al., JMRT 30 (2024) 9395) | `QP1000_Uniaxial_Biaxial_Strain_Stress_R.csv`, mühendislik eğrileri (gerinim %) |

Not: Zenodo'daki `..._Displacment_Force.csv` çentikli/kesme kırılma numunelerine ait; standart çekme numunesi olmadığı için kullanılmadı.

## Sonuç (2026-12-03)
- QP1000: E 199–206 GPa (çelik için beklenen ~200–210), Rp0.2 735–775 MPa, UTS 1077–1085 MPa (Q&P 980 sınıfı: UTS ≥ 980). Yüzde gerinim otomatik algılandı.
- Al 6061-T651: E 56–71 GPa (ort. ~64; el kitabı 68.9), Rp0.2 239–302 MPa, UTS 266–331 MPa (el kitabı tipik 276 / 310), uniform uzama %5–11.
- E dağılımı (±%12) DIC gerinim gürültüsünden; aynı lot içinde bile 59–71 GPa. Akma ve UTS lot farklarını tutarlı izliyor.
