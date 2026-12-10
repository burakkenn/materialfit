# MaterialFit

Çekme deneyi verisinden malzeme parametrelerini çıkaran ve ANSYS'e girilecek plastisite tablosunu üreten bir PC aracı.

*English: A local tool that turns tensile-test data into E, Rp0.2, UTS, elongations, true stress–strain, Hollomon/Ludwik hardening fits, and an ANSYS Workbench multilinear isotropic hardening table (plus APDL `TB,PLAS,,,,MISO` commands).*

![Örnek veriyle ekran](docs/ekran-ornek-veri.jpg)

## Açma
Masaüstündeki **MaterialFit** kısayoluna çift tıkla. Kendi penceresinde açılır (Edge uygulama modu: sekme ve adres çubuğu yok); pencereyi kapatınca arkadaki sunucu da kapanır. İnternete bağlanmaz, her şey bilgisayarında çalışır.

`launcher.pyw` bu işi yapar; sorun olursa kayıtlar `%LOCALAPPDATA%\MaterialFit\` içinde. Yedek yol: `MaterialFit.bat` (siyah pencereyle açar, tarayıcıyı kendisi açar: http://127.0.0.1:8502).

## Kullanım (4 adım)
1. **Veriyi yükle** — CSV/TXT/Excel. İki tür veri:
   - *Kuvvet–uzama*: kuvvet (N) ve uzama (mm) sütunları + numune kesit alanı A₀ (mm²) ve ölçü boyu L₀ (mm).
   - *Gerilme–gerinim*: gerilme (MPa) ve gerinim (yüzde verilirse otomatik 100'e bölünür).
   - Türkçe Excel çıktısı (`;` ayraç, virgüllü ondalık) okunur. Kopma sonrası veri otomatik kesilir.
   - *Aynı malzemenin birkaç deneyi*: dosyaları birlikte bırak (en fazla 30). Ana ekranda ortalama ± sapma ve eğrinin etrafında sapma bandı çıkar; **Numune ekle** ile sonradan deney eklenir; **Numuneler** tuşu tek tek inceletir, tiki kaldırılan ortalamaya girmez. ANSYS'e ekranda görünen gider.
2. **Elastik bölgeyi kontrol et** — E otomatik bulunur; kırmızı doğru eğrinin düz kısmına oturmuyorsa kaydırıcıyla aralığı düzelt.
   - **E sabit:** malzemenin E'sini biliyorsan (el kitabı, ekstensometreli deney, modal test) üstteki kutuya yaz; Rp0.2 ve ANSYS tablosu bu E ile hesaplanır. Ölçülen E girilenin yarısından azsa (sadece makine uzaması olan dosyalar) makinenin kendi esnemesi uzamadan çıkarılır (makine esnekliği düzeltmesi).
3. **Sonuçlar ve modeller** — E, Rp0.2, UTS, uniform ve kopma uzaması, belirgin akma varsa üst/alt akma; Hollomon ve Ludwik parametreleri, R².
   - **UTS sonrası (tahmin):** boyun vermeden sonrası makine verisinde yok. Eğri Swift (artmaya devam eder) ile Voce (doyar) karışımıyla uzatılır: α·Swift + (1−α)·Voce. Labdan kesit daralması **Z%** gelirse kopma noktası (Bridgman düzeltmesi, boyun şekli Le Roy bağıntısı; yuvarlak numune için geliştirildi, yassı numunede yaklaşık) hesaplanır ve α buna göre otomatik bulunur; yoksa α = 0.5 ve kaydırıcıyla değiştirilebilir.
4. **ANSYS'e aktar** — Tablo plastik gerinim 1.0'a kadar uzanır ("tahmin" satırları UTS sonrası). Workbench CSV'yi indir; Engineering Data → Plasticity → Multilinear Isotropic Hardening tablosuna yapıştır. APDL komutları da var.

## Doğrulama durumu
- 300'ü aşkın otomatik test (pytest, vitest, Playwright/Edge); GitHub'a her gönderimde kendiliğinden çalışır. Değerleri bilinen sentetik eğrilerle (E = 200 GPa, Ludwik σ₀ = 300, K = 600, n = 0.4), gürültü ve çene boşluğu (toe) dahil. Araç bu değerleri %1–5 içinde geri buluyor.
- Belirgin akmalı (Lüders) çeliklerde ANSYS tablosu alt akmadan başlar, plato düz tutulur.
- 5 açık veri setindeki gerçek makine dosyalarıyla (S355, bakır, Eurofer, polimer, döngülü bakır) denendi: E ortanca hata %0,6, Rp0.2 %0,2, Rm %0,04; bkz. `validation/robust/README.md`. E'si eğrinin başında bükülen bakırda lab E'si girilince Rp0.2 raporla tutar (334/334, 351/352).
- Gerçek açık veriyle (Al 6061-T651, QP1000 çelik) denendi, sonuçlar el kitabı değerleriyle tutarlı: bkz. `validation/README.md`.
- UTS sonrası kısım bir tahmindir; ters FE (ANSYS ile deneyi tekrar üretme) ileride SimLink ile yapılacak.

## Sınırlar
- Johnson-Cook yok (yüksek gerinim hızı / sıcaklık deneyi gerekir).
- Ekstansometre olmadan (travers verisiyle) ölçülen E genelde düşük çıkar; program 40–450 GPa dışında uyarı verir.
- Ölçülen gerçek eğri boyun vermeye (UTS) kadar geçerlidir; sonrası Swift–Voce tahminidir.
- Poisson oranı çekme deneyinden bulunmaz; elle girilir (varsayılan 0.30, en fazla 0.49).
- Gevrek malzemede (%0.2 akmaya ulaşmadan kopma) sadece E, UTS ve uzama verilir; plastisite tablosu üretilmez.
- Analiz için en az 20 veri noktası gerekir.

## Geliştirici notu
Arayüz: Svelte 5 (`web/`), sunucu: FastAPI (`server/`). Sunucu hazır derlenmiş `web/dist/` klasörünü sunar; bu klasör repoda tutulur, kısayol için Node gerekmez.
```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
npm --prefix web install
```
**Geliştirme** (iki terminal):
```
.venv\Scripts\python -m uvicorn server.main:app --port 8599
npm --prefix web run dev
```
Arayüz değişince `npm --prefix web run build` ile `web/dist/` yeniden üretilip commit'lenir.

**Testler**
```
.venv\Scripts\pytest -q            # Python (hesaplar + sunucu)
npm --prefix web test               # arayüz birim testleri
npm --prefix web run build          # önce derle
npm --prefix web run e2e            # uçtan uca duman testi (Edge, 127.0.0.1:8599)
```
Hesaplar `materialfit/` paketinde, arayüzden bağımsız (`materialfit.pipeline.analyze`).

