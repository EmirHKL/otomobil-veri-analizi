"""Sabit veri sürümü ve deney düzeni için beş sayfalık Türkçe rapor."""
import json
from pathlib import Path

import matplotlib
import pandas as pd
from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, Table, TableStyle

KOK = Path(__file__).resolve().parent
W, H = A4
L = 44
R = W - L
S = R - L
INK = "#132F48"
TEXT = "#243C50"
TEAL = "#00736E"
NOTE = "#4B6274"
LINE = "#D1DEE4"
RUST = "#AF482A"
FONT = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
for ad, dosya in [("Govde", "DejaVuSans"), ("Kalin", "DejaVuSans-Bold"),
                  ("Baslik", "DejaVuSerif-Bold")]:
    pdfmetrics.registerFont(TTFont(ad, str(FONT / f"{dosya}.ttf")))
pdfmetrics.registerFontFamily("Govde", normal="Govde", bold="Kalin")


def tr(deger, hane=2):
    return f"{deger:.{hane}f}".replace(".", ",")


def sonuc(ad):
    return pd.read_csv(KOK / "sonuclar" / f"{ad}.csv")


def ozet(ad):
    return json.loads((KOK / "sonuclar" / f"{ad}_ozet.json").read_text(encoding="utf-8"))


class Rapor:
    def __init__(self, hedef):
        self.c = Canvas(str(hedef), pagesize=A4, pageCompression=1, invariant=1)
        self.c.setTitle("Otomobillerde yakıt verimliliği ve kabul edilebilirlik")
        self.c.setAuthor("Veri analizi projesi")
        self.c.setSubject("Auto MPG ile regresyon ve Car Evaluation ile sınıflandırma")

    def yazi(self, x, y, metin, boy=10, font="Govde", renk=INK, sag=False):
        self.c.setFillColor(HexColor(renk))
        self.c.setFont(font, boy)
        yaz = self.c.drawRightString if sag else self.c.drawString
        yaz(x, H-y, metin)

    def cizgi(self, y, x=L, son=R, renk=LINE, kalinlik=0.7):
        self.c.setStrokeColor(HexColor(renk))
        self.c.setLineWidth(kalinlik)
        self.c.line(x, H-y, son, H-y)

    def sayfa(self, no, bolum):
        self.yazi(L, 38, "VERİ ANALİZİ", 9.2, "Kalin", TEAL)
        self.yazi(R, 38, bolum, 9.2, "Kalin", NOTE, True)
        self.cizgi(50)
        self.cizgi(788)
        self.yazi(L, 807, "Otomobil verileriyle tahmin modelleri", 8.6, "Govde", NOTE)
        self.yazi(R, 807, f"{no:02d}  /  05", 8.6, "Kalin", TEAL, True)
        self.y = 67

    def baslik(self, metin, boy=22):
        for s in metin.split("\n"):
            if pdfmetrics.stringWidth(s, "Baslik", boy) > S:
                raise ValueError(f"Başlık uzun: {s}")
            self.yazi(L, self.y+boy, s, boy, "Baslik")
            self.y += boy+6
        self.y += 8

    def ara(self, metin):
        self.yazi(L, self.y+14, metin, 13, "Kalin", TEAL)
        self.y += 23

    def p(self, metin, boy=10.4, aralik=15, bos=10, renk=TEXT):
        style = ParagraphStyle("p", fontName="Govde", fontSize=boy, leading=aralik,
                               textColor=HexColor(renk), splitLongWords=False)
        p = Paragraph(metin, style)
        _, yukseklik = p.wrap(S, 1000)
        p.drawOn(self.c, L, H-self.y-yukseklik)
        self.y += yukseklik+bos

    def not_yaz(self, metin, bos=12):
        self.p(metin, 8.8, 12.4, bos, NOTE)

    def sekil(self, no, aciklama):
        dosya = next((KOK / "grafikler").glob(f"{no:02d}_*.png"))
        with Image.open(dosya) as im:
            h = S * im.height / im.width
        self.c.drawImage(str(dosya), L, H-self.y-h, S, h)
        self.y += h+6
        self.not_yaz(aciklama, 14)

    def tablo(self, veri, oranlar, sayisal=1, secim=None, boy=9.5, satir=23):
        genislikler = [S*x/sum(oranlar) for x in oranlar]
        st = [
            ("FONTNAME", (0, 0), (-1, -1), "Govde"),
            ("FONTSIZE", (0, 0), (-1, -1), boy), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ("BACKGROUND", (0, 0), (-1, 0), HexColor(INK)),
            ("TEXTCOLOR", (0, 1), (-1, -1), HexColor(TEXT)),
            ("TEXTCOLOR", (0, 0), (-1, 0), HexColor("#FFFFFF")),
            ("FONTNAME", (0, 0), (-1, 0), "Kalin"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor("#F2F6F8"), HexColor("#FFFFFF")]),
            ("LINEBELOW", (0, -1), (-1, -1), .6, HexColor(LINE)),
        ]
        if sayisal is not None:
            st.append(("ALIGN", (sayisal, 0), (-1, -1), "RIGHT"))
        if secim is not None:
            st += [("BACKGROUND", (0, secim), (-1, secim), HexColor("#DDF2EE")),
                   ("TEXTCOLOR", (0, secim), (-1, secim), HexColor("#035E59")),
                   ("FONTNAME", (0, secim), (-1, secim), "Kalin")]
        for i, row in enumerate(veri):
            for val, width in zip(row, genislikler):
                if pdfmetrics.stringWidth(val, "Kalin" if i in (0, secim) else "Govde", boy) > width-13:
                    raise ValueError(f"Tablo sütunu dar: {val}")
        t = Table(veri, colWidths=genislikler, rowHeights=satir)
        t.setStyle(TableStyle(st))
        _, h = t.wrap(S, H)
        t.drawOn(self.c, L, H-self.y-h)
        self.y += h + 10

    def bitir(self, kaynak=None):
        if kaynak:
            if self.y > 751:
                raise ValueError(f"Kaynak satırına taşma: {self.y}")
            self.y = 755
            self.not_yaz(kaynak, 0)
        if self.y > 788:
            raise ValueError(f"Sayfa sonuna taşma: {self.y}")
        self.c.showPage()


def olustur(hedef=KOK / "Rapor.pdf", ogrenci="", depo=""):
    r = Rapor(hedef)
    reg, sin = sonuc("regresyon_modeller"), sonuc("siniflandirma_modeller")
    rs, ss = ozet("regresyon"), ozet("siniflandirma")
    # Metindeki örnekler belirli bir veri ve model sürümüne dayanır.
    if (rs["secilen"], ss["secilen_model"], ss["dogru"], rs["test"]) != (
            "Rastgele orman", "Karar ağacı", 337, 77):
        raise ValueError("Deney sonuçları değişti. Yorumlar yeniden incelenmeli.")

    r.sayfa(1, "ARAŞTIRMA RAPORU")
    r.baslik("Otomobillerde yakıt verimliliği\nve kabul edilebilirlik", 25)
    if ogrenci:
        r.yazi(L, r.y+10, ogrenci, 10.5, "Kalin", TEAL)
    else:
        r.yazi(L, r.y+10, "Auto MPG ve Car Evaluation veri setleri", 10.5, "Kalin", TEAL)
    r.y += 32
    r.ara("Problem ve amaç")
    r.p("Bir otomobilin teknik özellikleri, şehir içinde bir galon yakıtla kaç mil gideceğini "
        "ne kadar iyi açıklar? İlk analiz bu sayısal değeri tahmin ediyor. İkinci analiz, "
        "fiyat, güvenlik ve kullanım özelliklerinden yola çıkarak bir karar modelinin araca "
        "vereceği dört değerlendirme sınıfından birini tahmin ediyor.", bos=15)
    r.cizgi(r.y)
    for konum, deger, tur, alt in [
        (L, "2,01 MPG", "Regresyon", "Rastgele ormanın ortalama mutlak hatası"),
        (L+S/2+10, "%97,40", "Sınıflandırma", "Karar ağacının test doğruluğu"),
    ]:
        r.yazi(konum, r.y+20, tur, 9.4, "Kalin", NOTE)
        r.yazi(konum, r.y+49, deger, 22, "Baslik", TEAL)
        r.yazi(konum, r.y+68, alt, 9.1, "Govde", TEXT)
    r.y += 84
    r.cizgi(r.y)
    r.y += 14
    r.ara("Modeller nasıl seçildi?")
    r.p("Her problemde üç algoritma ile basit bir referans yöntemi karşılaştırıldı. "
        "Test kayıtları ayrıldıktan sonra eğitim verisi beş parçaya bölündü. Her parça "
        "sırayla doğrulama için kullanıldı. Ön işleme adımları her turda kalan dört parçada öğrenildi.")
    r.sekil(5, "<b>Şekil 1.</b> Noktalar beş doğrulama puanının ortalamasını, çizgiler ±1 standart sapmayı gösterir. "
            "Yeşil renkle işaretlenen model solda en düşük hatayı, sağda en yüksek makro F1 puanını aldı.")
    r.ara("Sonuçlar nasıl okunmalı?")
    r.p("Rastgele orman, her araç için eğitim medyanını tahmin eden yönteme göre test hatasını "
        "<b>%69,0</b> azalttı. Karar ağacı ise <b>346 profilden 337’sini</b> doğru sınıflandırdı. "
        "Seyrek sınıfların da hesaba katıldığı makro F1 puanı <b>0,945</b> oldu.")
    r.not_yaz('Yöntem kaynakları için scikit-learn 1.7.2 belgelerindeki '
              f'<link href="https://scikit-learn.org/1.7/modules/cross_validation.html" color="{TEAL}">çapraz doğrulama</link> ve '
              f'<link href="https://scikit-learn.org/1.7/modules/model_evaluation.html" color="{TEAL}">başarı ölçütleri</link> bölümlerine bakınız.', 6)
    if depo:
        r.not_yaz(f'<b>Proje deposu</b>   <link href="{depo}" color="{TEAL}">{depo}</link> (özel)', 0)
    else:
        r.not_yaz("Veriler, grafikler, model betikleri ve çalıştırılmış Analiz.ipynb dosyası proje klasöründe yer alır.", 0)
    r.bitir()

    r.sayfa(2, "REGRESYON     /     VERİ VE KEŞİF")
    r.baslik("Yakıt verimliliğini neler açıklıyor?")
    r.p("<b>Auto MPG</b> veri setinde 1970–1982 model yıllarına ait 398 kayıt ve yedi girdi bulunuyor. "
        "Hedef, şehir içi sürüşte bir galon yakıtla gidilen mil sayısıdır (MPG). "
        "MPG yükseldikçe aynı miktarda yakıtla daha uzun yol alınır.")
    r.ara("Değişkenler ve veri kalitesi")
    r.tablo([
        ["Rol", "Değişkenler", "Kullanım"],
        ["Hedef", "mpg", "Sürekli sayısal değer"],
        ["Motor", "Silindir sayısı, motor hacmi ve güç", "Sayısal girdi"],
        ["Araç", "Ağırlık, hızlanma süresi ve model yılı", "Sayısal girdi"],
        ["Köken", "origin", "Kategorik girdi"],
        ["Tanımlayıcı", "car_name", "Yalnız gruplama için"],
    ], [22, 48, 30], None, satir=21)
    r.p("Tamamen aynı iki satır yok. Beygir gücü altı kayıtta eksik. Bu alan için medyan "
        "değer her eğitim parçasında ayrı hesaplandı. Köken kodları, kategoriler arasında "
        "sayısal bir sıralama varsaymamak için ikili sütunlara dönüştürüldü.")
    r.ara("Keşifsel veri analizi")
    r.sekil(1, "<b>Şekil 2.</b> Eğitim kümesindeki 321 kayıt. Soldaki kesikli çizgi medyanı, sağdaki her nokta bir araç "
            "kaydını gösterir. Ağırlık libre (lb) cinsindendir.")
    r.p("Ağırlık ile MPG arasında güçlü bir ters ilişki var (Pearson r = −0,84). "
        "3.000 lb altındaki araçlarda ortalama 28,53 MPG, bu sınır ve üzerindekilerde "
        "16,82 MPG ölçüldü. Motor hacmi de ağırlıkla birlikte değişebildiği için bu fark "
        "ağırlığın tek başına etkisini göstermez.")
    r.p("<b>Veri ayrımı.</b> 305 farklı araç adından 244’ü eğitime, 61’i teste ayrıldı. "
        "Aynı adı taşıyan araçlar hem bu ayrımda hem de doğrulama katlarında birlikte tutuldu. "
        "Böylece testte 77 kayıt kaldı. Farklı yazılan adlar ayrı grup sayıldı.", bos=0)
    r.bitir(f'Quinlan, R. (1993). <link href="https://doi.org/10.24432/C5859H" color="{TEAL}">Auto MPG</link>. '
            'UCI Machine Learning Repository. DOI 10.24432/C5859H. CC BY 4.0.')

    r.sayfa(3, "REGRESYON     /     ALGORİTMALAR VE SONUÇLAR")
    r.baslik("Rastgele orman hatayı %69 azalttı")
    r.p("Doğrusal regresyon girdilerin ağırlıklı toplamını kullanır. Karar ağacı, "
        "özellik eşiklerine göre araçları gruplar. Derinliği beşle sınırlanan tek ağacın "
        "yanında, 300 ağacın tahminini ortalayan rastgele orman da denendi.")
    r.ara("Model karşılaştırması")
    tablo = [["Yöntem", "ÇD MAE ± SS", "Test MAE", "Test RMSE", "Test R²"]]
    for d in reg.itertuples():
        tablo.append([d.model, f"{tr(d.cv_mae)} ± {tr(d.cv_std)}", tr(d.mae), tr(d.rmse), tr(d.r2, 3)])
    r.tablo(tablo, [30, 22, 16, 18, 14], secim=4)
    r.not_yaz("ÇD, beş katlı çapraz doğrulamayı, SS ise katlar arası standart sapmayı gösterir. "
              "MAE mutlak hataların ortalaması, RMSE kareli hataların ortalamasının kareköküdür. "
              "Her ikisi de MPG cinsindendir. R², modelin açıkladığı değişim oranını özetler.")
    r.ara("Testteki 77 tahmin")
    r.sekil(2, "<b>Şekil 3.</b> Soldaki köşegen kusursuz tahmini gösterir. Sağda sıfırın üstündeki "
            "noktalar düşük tahminleri, turuncu noktalar mutlak hatası 3 MPG’yi aşan kayıtları gösterir.")
    r.ara("Hata hangi araçlarda büyüdü?")
    r.p("Tahminlerin 60’ı gerçek değere en fazla 3 MPG uzaklıktaydı. Gerçek değeri en az "
        "30 MPG olan 19 araçta ortalama mutlak hata 3,14 MPG’ye çıkarken kalan 58 araçta "
        "1,65 MPG oldu. En büyük sapma 1980 model Mazda GLC’de görüldü. Araç 46,60 MPG "
        "değerine ulaştı, model 36,57 MPG tahmin etti.")
    r.p("<b>Sınır.</b> Eğitimdeki en yüksek değer 44,60 MPG idi. Ağaçların yaprak ortalamaları "
        "bu sınırı aşamaz. Güncel araçlarda kullanımdan önce modelin daha yeni verilerle "
        "yeniden sınanması gerekir.", bos=0)
    r.bitir()

    r.sayfa(4, "SINIFLANDIRMA     /     VERİ VE KEŞİF")
    r.baslik("Bir araç hangi sınıfa girer?")
    r.p("<b>Car Evaluation</b> veri seti, altı kategorik özelliğin tüm olası birleşimlerinden "
        "oluşan 1.728 araç profilini kapsar. Her profile hiyerarşik bir karar modeli dört "
        "etiketten birini vermiştir. Amaç, bu etiketleri yeni özellik birleşimleri için tahmin etmektir.")
    r.ara("Girdiler ve hedef")
    r.tablo([
        ["Alan", "Anlamı", "Olası değerler"],
        ["buying, maint", "Alım ve bakım maliyeti", "Düşük, orta, yüksek, çok yüksek"],
        ["doors", "Kapı sayısı", "2, 3, 4 veya en az 5"],
        ["persons", "Yolcu kapasitesi", "2, 4 veya 4’ten fazla"],
        ["lug_boot", "Bagaj hacmi", "Küçük, orta, büyük"],
        ["safety", "Güvenlik düzeyi", "Düşük, orta, yüksek"],
        ["class", "Değerlendirme sınıfı", "unacc, acc, good, vgood"],
    ], [22, 33, 45], None, satir=21)
    r.p("Eksik değer veya yinelenen profil yok. Her kategori bir ikili gösterge sütununa "
        "dönüştürüldü. Sınıf oranlarını koruyan tabakalı seçimle 1.382 profil eğitime, "
        "346 profil teste ayrıldı. Doğrulama katlarında da bu oranlar korundu.")
    r.ara("Keşifsel veri analizi")
    r.sekil(3, "<b>Şekil 4.</b> Eğitimdeki sınıf sayıları ve her güvenlik düzeyindeki sınıf oranları. "
            "İki grafikte de aynı renk aynı sınıfı belirtir. Sağdaki yüzdeler tam sayıya yuvarlanmıştır.")
    r.p("Eğitimde 968 profil “uygun değil” (unacc), 307 profil “uygun” (acc), 55 profil “iyi” "
        "(good) ve 52 profil “çok iyi” (vgood) etiketini aldı. Düşük güvenlik düzeyindeki "
        "465 profilin tamamı “uygun değil” sınıfına girdi. “Çok iyi” etiketli 52 profilin "
        "tamamında güvenlik düzeyi yüksekti.")
    r.p("<b>Ölçüt seçimi.</b> Model her profile en sık sınıfı atasa bile yaklaşık %70 doğruluk "
        "elde eder. Bu yüzden model seçerken dört sınıfın F1 puanlarına eşit ağırlık veren "
        "makro F1 kullanıldı.", bos=0)
    r.bitir(f'Bohanec, M. (1988). <link href="https://doi.org/10.24432/C5JP48" color="{TEAL}">Car Evaluation</link>. '
            'UCI Machine Learning Repository. DOI 10.24432/C5JP48. CC BY 4.0.')

    r.sayfa(5, "SINIFLANDIRMA     /     ALGORİTMALAR VE SONUÇLAR")
    r.baslik("Karar ağacı 337 profili doğru sınıflandırdı", 20.5)
    r.p("Lojistik regresyon her sınıf için olasılık hesaplar. Karar ağacı özelliklere "
        "göre ardışık ayrımlar yapar. Rastgele orman ise 200 ağacın sınıf olasılıklarını "
        "birleştirir. Referans yöntem her profile “uygun değil” etiketini verir.")
    r.ara("Model karşılaştırması")
    tablo = [["Yöntem", "ÇD makro F1 ± SS", "Doğruluk", "Kesinlik", "Duyarlılık", "Makro F1"]]
    for d in sin.itertuples():
        tablo.append([d.model, f"{tr(d.cv_f1, 3)} ± {tr(d.cv_std, 3)}", "%"+tr(100*d.dogruluk),
                      tr(d.kesinlik, 3), tr(d.duyarlilik, 3), tr(d.makro_f1, 3)])
    r.tablo(tablo, [24, 22, 14, 13, 14, 13], secim=3, boy=9)
    r.not_yaz("ÇD sütunu beş kattaki makro F1 ortalamasını ve standart sapmasını verir. Son dört sütun test "
              "sonuçlarıdır. Kesinlik, duyarlılık ve F1 için sınıf ortalamaları eşit ağırlıkla hesaplandı.")
    r.p("<b>Neden karar ağacı?</b> Eğitimdeki çapraz doğrulamada karar ağacı 0,934, rastgele orman "
        "0,855 makro F1 aldı. Testte rastgele orman öne geçti. Test sonuçlarına bakarak "
        "modeli değiştirmek değerlendirmeyi yanlı hâle getireceği için ilk seçim korundu.")
    r.ara("Dokuz hatanın dağılımı")
    r.sekil(4, "<b>Şekil 5.</b> Matriste satırlar gerçek sınıfı, sütunlar tahmini gösterir. Hücrelerde profil sayısı "
            "yer alır. F1, kesinlik ile duyarlılığın harmonik ortalamasıdır.")
    r.p("Hataların altısı “uygun” sınıfındaydı. Model bu profillerin dördünü “uygun değil”, ikisini "
        "“iyi” saydı. “Çok iyi” sınıfında 13 profilden 11’ini tanıdı. Bu sınıfta tek tahminin "
        "değişmesi bile duyarlılığı yaklaşık 7,7 yüzde puan oynatır.")
    r.p("<b>Yorum.</b> Bu deney, karar modelinin kurallarının yeni profillere ne kadar iyi "
        "aktarıldığını ölçer. Gerçek kullanıcıların satın alma tercihlerine ilişkin bir sonuç "
        "çıkarmak için ayrıca tüketici verisi gerekir.", bos=0)
    r.bitir()
    r.c.save()


if __name__ == "__main__":
    olustur()
