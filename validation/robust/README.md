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
| Rm | 23 | %0.04 | %0.16 |
| Rp0.2 | 20 | %0.44 | %17.7 (Cu B_01: lab 334, biz 393 — labın ReH/Rp tanımı farklı olabilir, incelenmedi) |
| E | 23 | %2.9 | %36 (Cu C_09: 43.9 vs 68.5 — elastik bölge kısa ve eğri, aralık seçimi zor) |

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

Bilinen zayıf noktalar: başı kavisli eğrilerde E (Cu B_01 75.6 vs 104 GPa, Cu C_09);
Eurofer verisinde ilk ~170 MPa'da gerinim hiç artmıyor, E (103 / 40 GPa) güvenilmez.
