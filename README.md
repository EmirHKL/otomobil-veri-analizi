# Otomobillerde yakıt verimliliği ve kabul edilebilirlik

Bir otomobilin bir galon yakıtla gideceği mesafeyi teknik özelliklerinden tahmin etmek ve bir araç profilini dört değerlendirme sınıfından birine atamak iki ayrı öğrenme problemidir. Bu projede her problem için üç algoritma ve bir referans yöntem karşılaştırılır.

[Beş sayfalık rapor](Rapor.pdf) · [Çalıştırılmış Jupyter defteri](Analiz.ipynb) · [Tüm grafikler](grafikler) · [Sonuç tabloları](sonuclar)

## Bulgular

| Problem | Seçim ölçütü | Seçilen model | Bağımsız test sonucu |
|---|---|---|---|
| Yakıt verimliliği | En düşük ortalama MAE | Rastgele orman | MAE 2,01 MPG, RMSE 2,79 MPG, R² 0,876 |
| Kabul edilebilirlik | En yüksek ortalama makro F1 | Karar ağacı | Doğruluk %97,40, makro F1 0,945 |

Her iki seçim de eğitim verisinde beş katlı çapraz doğrulamayla yapıldı. Çizgiler katlar arasındaki bir standart sapmayı, noktalar ortalamayı gösteriyor.

![Eğitimde karşılaştırılan dört yöntemin ortalama puanları ve standart sapmaları](grafikler/05_model_karsilastirma.png)

### 1. Yakıt verimliliği tahmini

Auto MPG veri setinde 1970–1982 model yıllarından 398 kayıt ve 305 farklı otomobil adı var. Hedef şehir içi yakıt verimliliği, yani galon başına mil (MPG). Girdiler silindir sayısı, motor hacmi, beygir gücü, ağırlık, hızlanma süresi, model yılı ve köken.

- Aynı yazılıştaki araç adları tek grupta tutuldu. Eğitimde 321, testte 77 kayıt kaldı. Araç adı tahmin girdilerinden çıkarıldı.
- Eksik altı güç değeri için her modelin eğitim bölümünden öğrenilen medyan kullanıldı. Köken kategorileri ikili sütunlara dönüştürüldü.
- Medyan tahmini, doğrusal regresyon, karar ağacı ve 300 ağaçlı rastgele orman karşılaştırıldı.

![Eğitim kümesindeki MPG dağılımı ve ağırlıkla ilişkisi](grafikler/01_regresyon_kesif.png)

Eğitimde ağırlık ile MPG arasındaki Pearson korelasyonu −0,84. Testte rastgele orman, medyan tahminine göre ortalama mutlak hatayı %69 azalttı. Gerçek değeri 30 MPG ve üzeri olan 19 araçta MAE 3,14 MPG’ye çıktı. Eski model yılları ve aynı otomobil adının farklı yazımları, bulguların genellenebilirliğini sınırlıyor.

![Rastgele ormanın gerçek ve tahmin edilen MPG değerleri ile artıkları](grafikler/02_regresyon_sonuclar.png)

### 2. Araç profillerinin sınıflandırılması

Car Evaluation veri setinde alım bedeli, bakım maliyeti, kapı sayısı, yolcu kapasitesi, bagaj hacmi ve güvenlik düzeyinin 1.728 birleşimi var. Hedef sınıflar `unacc` (uygun değil), `acc` (uygun), `good` (iyi) ve `vgood` (çok iyi). Etiketleri hiyerarşik bir karar modeli üretti.

- Altı özellikte de eksik değer bulunmadı. Her kategori ayrı bir ikili göstergeye dönüştürüldü.
- Sınıf oranları korunarak eğitim için 1.382, test için 346 profil ayrıldı. Eğitimde profillerin yaklaşık %70’i aynı sınıfta olduğu için makro F1 tercih edildi.
- Çoğunluk sınıfı, lojistik regresyon, karar ağacı ve 200 ağaçlı rastgele orman karşılaştırıldı.

![Sınıf sayıları ve güvenlik seviyelerine göre sınıf oranları](grafikler/03_siniflandirma_kesif.png)

Karar ağacı 337 profili doğru sınıflandırdı. Dokuz hatanın altısı gerçekte `acc` olan profillerde görüldü. Testte rastgele ormanın makro F1 puanı 0,967 ile daha yüksekti. Beş doğrulama katı ortalamasında karar ağacı önde olduğu için önceden yapılan seçim korundu. Sonuçlar karar kurallarının öğrenilmesini ölçer. Gerçek alıcıların tercihlerini incelemek için tüketici verisi gerekir.

![Karar ağacının karışıklık matrisi ve sınıf bazında F1 puanları](grafikler/04_siniflandirma_sonuclar.png)

## Çalıştırma

Python 3.12 ile test edildi. Komutları proje klasöründe çalıştırın. Veri dosyaları depoda yer aldığı için paketlerin kurulmasından sonra analiz çevrimdışı çalışır.

```bash
python -m venv .venv
```

Windows PowerShell üzerinde ortamı `.\.venv\Scripts\Activate.ps1`, macOS veya Linux üzerinde `source .venv/bin/activate` ile etkinleştirin.

```bash
python -m pip install -r requirements.txt
python analiz.py
python dogrula.py
```

`analiz.py` iki modeli seçer, tüm yöntemleri değerlendirir ve grafiklerle PDF raporu yeniden üretir. `dogrula.py` veri ayrımlarını, ölçütleri ve karışıklık matrisini kayıtlı tahminlerden kontrol eder. Sabit rastgelelik tohumu 42’dir. Rapor metni bu veri ve deney düzenine göre yazılmıştır. Girdiler veya algoritmalar değişirse rapor yorumları da gözden geçirilmelidir.

Defterin kaydedilmiş çıktılarını GitHub’da görüntüleyebilirsiniz. Hücreleri yeniden çalıştırmak için aynı ortamda aşağıdaki komutları kullanın.

```bash
python -m pip install jupyterlab
python -m jupyterlab Analiz.ipynb
```

### Dosya rehberi

| Konum | İçerik |
|---|---|
| [regresyon.py](regresyon.py) ve [siniflandirma.py](siniflandirma.py) | Veri okuma, ayrım, ön işleme, beş katlı doğrulama ve test |
| [grafikler.py](grafikler.py) ve [rapor.py](rapor.py) | Beş grafik ve PDF üretimi |
| [veri/](veri) | Özgün, başlıksız UCI dosyaları |
| [sonuclar/](sonuclar) | CSV tabloları, satır bazında tahminler, veri ayrımları, doğrulama katları ve JSON özetleri |

CSV dosyalarında `satir` kaynak dosyadaki sıfırdan başlayan satır indeksidir. `artik` gerçek değerden tahminin çıkarılmasıyla hesaplanır. `cv_std` beş doğrulama puanının standart sapmasıdır.

## Kaynaklar ve lisans

- Quinlan, R. (1993). [Auto MPG](https://doi.org/10.24432/C5859H). UCI Machine Learning Repository. [Veri dosyası](veri/auto-mpg.data).
- Bohanec, M. (1988). [Car Evaluation](https://doi.org/10.24432/C5JP48). UCI Machine Learning Repository. [Veri dosyası](veri/car.data).

İki ham dosya [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) kapsamında değiştirilmeden dağıtılmıştır. İki basamaklı yılın dört basamağa çevrilmesi, eksik değerlerin tamamlanması ve kategorik kodlama analiz sırasında uygulanır. Grafikler ve sonuç tabloları bu verilerden üretilmiştir.

### Kaynak ve sonuç denetimi

[Auto MPG arşivindeki](https://archive.ics.uci.edu/static/public/9/auto+mpg.zip) `auto-mpg.data` ve [Car Evaluation arşivindeki](https://archive.ics.uci.edu/static/public/19/car+evaluation.zip) `car.data` dosyaları yerel kopyalarla bayt düzeyinde karşılaştırıldı. `python dogrula.py` komutu bu dosyaların SHA-256 değerlerini çevrimdışı kontrol eder. Ayrıca eğitim ve test ayrımlarını, doğrulama puanlarını ve seçilen modellerin test ölçütlerini sınar.

UCI, Car Evaluation veri setinin arşive eklenme tarihini 1997, önerilen kaynakçada yayın yılını 1988 olarak verir. Burada UCI’nin önerdiği atıf yılı kullanıldı. Auto MPG için aynı araç adı birden fazla kayıtta bulunabildiğinden grup sayısı doğrudan ham dosyadan hesaplandı.

Yöntemler için scikit-learn 1.7.2 belgelerindeki [çapraz doğrulama](https://scikit-learn.org/1.7/modules/cross_validation.html) ve [model değerlendirme ölçütleri](https://scikit-learn.org/1.7/modules/model_evaluation.html) bölümlerine bakabilirsiniz.
