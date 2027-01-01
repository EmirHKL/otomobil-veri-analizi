"""İki deneyi, çıktıları ve PDF raporu tek komutla yeniden üretir."""
import grafikler
import rapor
import regresyon
import siniflandirma


if __name__ == "__main__":
    reg = regresyon.calistir()
    sin = siniflandirma.calistir()
    print("Regresyon için seçilen model", reg["secilen"])
    print("Sınıflandırma için seçilen model", sin["secilen_model"])
    grafikler.calistir()
    rapor.olustur()
    print("Grafikler, sonuç tabloları ve Rapor.pdf oluşturuldu.")
