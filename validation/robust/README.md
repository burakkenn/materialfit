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

Henüz çözülmeyenler (sonraki adımlar): boşaltma çevrimleri (Cu, E çok küçük + yanlış
"gevrek"), çok bloklu polimer dosyası (ham LinAlgError), Eurofer başlık adları,
dosya seçicide .lis, Almanca sütun ipuçları.
