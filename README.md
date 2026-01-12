# Sayıyı Binliğe Yuvarlama

```
$sayi        = 10,347;
$sayikontrol = str_replace(',', '', $sayi);

  if ($sayikontrol > 999) {
      echo number_format(str_replace(',', '.', $sayi), 1) . "K";
  }
  else {
      echo $sayi;
  }
```

##### Eğer sayı 1000 veya üzerinde ise
Ekran Çıktısı

```
10.3K
```

##### Sayı 1000'in altında ise
Ekran Çıktısı

```
10,347
```

---

## 2048×1080 Pepech görseli üretme

Bu repo içine (ör. `input.png` adıyla) ürün görselini koyduktan sonra aşağıdaki komutlarla **2048×1080** banner çıktısı alabilirsiniz:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python tools/make_pepech_banner.py --input input.png --output pepech_2048x1080.png
```

Not: Ürünleri daha çok öne çıkarmak için foreground kırpmasını şu parametreyle ayarlayabilirsiniz:

```bash
python tools/make_pepech_banner.py --input input.png --output pepech_2048x1080.png --crop 0.00,0.18,1.00,0.98
```
