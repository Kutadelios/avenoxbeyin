# Bir uzun notta üç güncel kararı bulma

[#1596](https://github.com/avenoxai/avenoxbeyin/issues/1596) için dokuz kurgu notu kullanan çevrimdışı deney. Depo kökünde Python 3.12 ile çalıştırın.

```sh
python -B bench/dated_probe/measure.py > dated-results.json
```

Her notta altı tarihli bölüm var. `gold`, tekil soruların sırasıyla hedeflediği üç bölümün sıfırdan başlayan indislerini verir. Betik dolgu metnini bir ve dört kez kullanır, her sürümü verilen sırayla ve ters sırayla sınar. Böylece 36 ayrı geçici kasa oluşturur. Her kasaya yalnız `atlas.md` yazılır. CLI `context` ve Codex `hook run prompt-context` aynı soruları alır. Zaman aşımı deneyi durdurur.

Her hedef cümlenin dönen not metninde eksiksiz bulunması bir isabet sayılır. `combined` birleşik soruyu, `single` her hedefin kendi sorusunu, `union` hedefin üç tekil yanıttan herhangi birinde bulunmasını ölçer. `hits` bulunan cümleleri, `complete` üç hedefin de bulunduğu örnekleri sayar. Eski bilgiyle güncel bilginin birlikte gelmesi puanı azaltmaz. Ölçüm, modelin doğru cevabı seçip seçmediğini göstermez.

## Örnek sonuç

Windows ve Python 3.12.2 ile `89509f59` tabanında her satır 18 örnek ve 54 hedef içeriyor. Hücrelerde sırasıyla `combined / single / union` isabetleri var.

| Not | Arama | Ham | Metin sınırıyla |
| --- | --- | --- | --- |
| Kısa | CLI ve hook ayrı ayrı | 54 / 54 / 54 | 54 / 27 / 27 |
| Uzun | CLI | 27 / 39 / 41 | 27 / 4 / 16 |
| Uzun | Hook | 25 / 52 / 52 | 25 / 28 / 30 |

`raw` motorun döndürdüğü `atlas.md` metninin tamamını kullanır. `capped` aynı sonuçlarda birleşik yanıtın ilk 4.500 karakterini, tekil yanıtların ilk 1.500’er karakterini tutar. Tekrarlanan içerik de yer kaplar. Kullanılmayan pay aktarılmaz. Kesimden sonra başlayan veya yarıda kalan hedefler kaçırılır.

Bu kontrol yalnız toplam karakter üst sınırını eşitler. Uzun notlarda CLI her iki tarafta toplam 81.000 karakter sundu. Hook birleşik sorularda 62.834, tekillerde 81.000 karakter sundu. Üç arama hâlâ üç kez çalışır. Hesap maliyeti ve token sayısı eşitlenmez. `results` içindeki `chars` değerleri kesim öncesi uzunlukları verir.
