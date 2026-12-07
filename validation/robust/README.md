# Sağlamlık testi (gerçek makine dosyaları)

Amaç: MaterialFit'in "temiz örnek" dışındaki gerçek deney dosyalarını (ekstensometre
çıkarılmış, kN/%, birim satırı, Almanca başlık…) doğru okuyup okumadığını görmek.
Ham veriler `validation/raw/robust/` altında (git'e girmez). Çalıştırmak:

    .venv/Scripts/python validation/robust/run_robust.py   # → results.csv

## Kaynaklar (hepsi CC-BY-4.0)

| Veri | Kaynak |
|---|---|
| S355 çelik, Zx2/Zx3/Zx4 (kN + ekstensometre % + crosshead) | Zenodo 6778336 |
| KupferDigital bakır alaşımları, .lis (Almanca, birim satırı) | Zenodo 10820299 |
| Eurofer97, 25 °C / 300 °C | Zenodo 21239964 |
| Cu, yükleme–boşaltma çevrimli | Zenodo 17486793 |
| Polimer, çok bloklu dosya | Zenodo 11393042 |

## Sonuç (devam sütunuyla birleştirilmiş koşular, lab değerlerine göre)

| Değer | Vaka | Medyan |fark| | En büyük |fark| |
|---|---|---|---|
| Rm | 23 | %0.04 | %0.2 |
| Rp0.2 | 20 | %0.2 | %11.4 (Cu B_02: lab 352, biz 392 — E farkından) |
| E | 23 | %0.6 | %18 (Cu B_01/B_02: 86 vs 104–106 GPa) |

Boşaltmalı bakır (9 boşaltma–yükleme döngüsü): önce E 1.6 GPa + yanlış "gevrek";
döngüler ayıklanıp E boşaltma eğimlerinden alınınca E 111 GPa, Rp0.2 22 MPa, Rm 170 MPa
(tavlanmış bakır için makul; veri setinde lab değeri yok).

Polimer (Shimadzu, tek dosyada 5 numune + üstte ölçü/sonuç tabloları): önce okunamıyordu;
şimdi 5 ayrı numune, Rm dosyadaki lab değerleriyle aynı (39.8–40.1). E lab'dan yüksek
(2.2–3.4 vs 1.1–2.1 GPa): polimerde E, ISO 527'deki gibi %0.05–0.25 gerinim aralığından
alınmalı; MaterialFit metaller için yapıldığından bu kapsam dışı.

Başlık ve sütun tahmini: Eurofer'deki 3 satırlık başlık ("Eng. Stress" + "MPa" + "25C")
artık "Eng. Stress 25C (MPa)"; bakırdaki "segments; mm/mm; MPa" birim satırı tanınıyor;
Almanca .lis dosyasında Dehnung/Spannung/Weg kendiliğinden seçiliyor.

E aralığı (2026-12-06): son pencere tahmini Rp0.2'ye göre konuyor (başlangıcı Rp'nin
%10–40'ı, genişliği %30'u; ISO 6892-1 Ek G'deki gibi). Rp tahmini kopma düşüşünü yanlışlıkla
hesaba katıyordu, düzeltildi. Önce E medyan hata %2.9, şimdi %0.6; "+devam" olan ve olmayan
koşular artık aynı E'yi veriyor. Kural seçimi tüm lab-E'li setlerde denendi (bakır 20, S355 3,
QP1000 3, Al6061 18 — Al'de referans el kitabı değeri, DIC gürültüsü yüzünden ±%10 dağınık).

Bilinen zayıf noktalar: Cu B_01/B_02'de lab E'yi eğrinin daha da altından (Rp'nin ~%2–10'u)
almış görünüyor, biz 86 buluyoruz. Eurofer verisinde ilk ~170 MPa'da gerinim hiç artmıyor,
E (115 / 31 GPa) güvenilmez.
