# 3D üretim hattı

- `sculta/*.sculta`: beyaz eşya, elektronik, dolap ve masa gövdeleri
- `blender/textures.py`: prosedürel dokular
- `blender/build.py`, `blender/soft.py`: ürünler (döşemeliler kumaş simülasyonlu), ortam kapatma ve zemin gölgesi pişirme
- `blender/store.py`: mağaza ve Cycles ışık haritası
- `blender/hero.py`: açılış görseli

Hepsini yeniden üretmek: `BLENDER=/yol/blender.exe bash modeling/build.sh`

Modelde `ANA` adlı malzeme sitede seçilen renkle boyanır, `ekran` malzemesine TV görüntüsü verilir.
