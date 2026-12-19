# Mobilya Evi · 3D Showroom şablonu

Mobilyacılar için Türkçe tanıtım sitesi şablonu. Açılışta firma tanıtımı, aşağıda 5 bölümlü gerçekçi 3D mağaza:
Oturma Odası, Yatak Odası, Yemek Odası, Beyaz Eşya, Elektronik & Klima.

- Sağ/sol oklar (veya klavye okları) ile bölümler arası geçiş, fareyle/parmakla kamerayı döndürme
- Ürüne tıklayınca odak modu: diğer her şey gizlenir, ürün sürüklenerek her yönden incelenir
- Sağ panelde özellikler, fiyat, renk/kumaş seçimi (model anında boyanır), taksit hesaplayıcı
- WhatsApp'a ürün adı, seçilen renk ve taksitle hazır mesaj; telefon, adres, çalışma saatleri

## Müşteriye uyarlama

Tüm içerik `public/data/magaza.json` dosyasındadır. Yeniden derlemeye gerek kalmadan düzenlenebilir:

- `firma`: ad, slogan, tanıtım metni, telefon, WhatsApp (`905xxxxxxxxx` biçiminde), adres, e-posta, saatler
- `taksit.secenekler`: ay sayısı ve vade farkı oranı (`0.10` = %10)
- `urunler`: ad, fiyat, eski fiyat, etiket, özellikler, renk/kumaş seçenekleri (`renk` = modelin boyanacak rengi)
- `konumlar`: ürünün mağazadaki yeri `[x, z, dönüş(derece), yükseklik]`

## Geliştirme

```bash
npm install
npm run dev
npm run build
```

`main` dalına her gönderimde GitHub Actions siteyi GitHub Pages'e yayınlar
(Repo ayarları → Pages → Source: GitHub Actions).

## 3D modeller

Modeller Sculta ve Blender ile koddan üretilir:

- `modeling/sculta/*.sculta`: beyaz eşya, elektronik, dolap ve masa gövdeleri (Sculta-Pipe)
- `modeling/blender/textures.py`: prosedürel dikişsiz PBR dokular (kumaş, kadife, ceviz, meşe, mermer, karo, halı)
- `modeling/blender/build.py`: kanepe, köşe koltuk, berjer, puf, yatak modellemesi ve Sculta gövdelerinin malzemelendirilmesi
- `modeling/blender/store.py`: 5 bölümlü mağaza ortamı
- `modeling/blender/hero.py`: açılış görseli (Cycles)

Hepsini yeniden üretmek için (Blender 5.3 gerekir):

```bash
BLENDER="/d/Yazilim/Tools/blender-5.3.1-windows-x64/blender.exe" bash modeling/build.sh
```

Her modelde `ANA` adlı malzeme, sitede seçilen renk/kumaşla boyanır. `ekran` adlı malzemeye TV görüntüsü verilir.
