"""UCI Car Evaluation verisinden dört kabul edilebilirlik sınıfını tahmin eder."""

import json
from pathlib import Path

import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier

KOK = Path(__file__).resolve().parent
GIRDILER = ["buying", "maint", "doors", "persons", "lug_boot", "safety"]
SINIFLAR = ["unacc", "acc", "good", "vgood"]
TOHUM = 42


def veri_oku():
    """Dosyanın ilk satırı da bir gözlemdir. Özgün satır sırası korunur."""
    df = pd.read_csv(
        KOK / "veri" / "car.data", header=None, names=GIRDILER + ["class"],
        dtype=str, na_values=["?"],
    )
    if df.isna().any().any() or df.duplicated(GIRDILER).any():
        raise ValueError("Eksik veri veya tekrarlanan araç profili bulundu.")
    if set(df["class"]) != set(SINIFLAR):
        raise ValueError("Beklenen dört sınıf bulunamadı.")
    return df


def bol(df):
    """Hem eğitimde hem testte sınıf oranlarını olabildiğince koru."""
    return train_test_split(
        df, test_size=0.20, stratify=df["class"], random_state=TOHUM
    )


def modeller():
    """Her doğrulama katında kodlayıcı yalnızca o katın eğitim verisini görür."""
    adaylar = {
        "Çoğunluk sınıfı": DummyClassifier(strategy="most_frequent"),
        "Lojistik regresyon": LogisticRegression(max_iter=2000),
        "Karar ağacı": DecisionTreeClassifier(random_state=TOHUM),
        "Rastgele orman": RandomForestClassifier(n_estimators=200, random_state=TOHUM),
    }
    return {
        ad: make_pipeline(OneHotEncoder(handle_unknown="ignore"), model)
        for ad, model in adaylar.items()
    }


def calistir():
    """Eğitimde model seç, testte değerlendir ve sonuçları kaydet."""
    cikti = KOK / "sonuclar"
    cikti.mkdir(exist_ok=True)

    def kaydet(tablo, ad):
        tablo.to_csv(cikti / f"siniflandirma_{ad}.csv", index=False, encoding="utf-8")

    df = veri_oku()
    egitim, test = bol(df)
    bolum = pd.DataFrame({"satir": df.index, "kume": "egitim"})
    bolum.loc[test.index, "kume"] = "test"
    kaydet(bolum, "bolum")

    # Makro F1, nadir görülen sınıflara da çoğunluk sınıfıyla aynı ağırlığı verir.
    adaylar = modeller()
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=TOHUM)
    skorlar = {}
    for ad, model in adaylar.items():
        skorlar[ad] = cross_val_score(
            model, egitim[GIRDILER], egitim["class"], cv=cv,
            scoring="f1_macro", error_score="raise",
        )
    secilen = max(skorlar, key=lambda ad: skorlar[ad].mean())
    katlar = [
        {"model": ad, "kat": k, "makro_f1": puan}
        for ad, dizi in skorlar.items()
        for k, puan in enumerate(dizi, start=1)
    ]
    kaydet(pd.DataFrame(katlar), "katlar")

    # Seçim tamamlandı. Test puanları model ayarlamak için kullanılmaz.
    satirlar, tahminler = [], {}
    gercek = test["class"]
    for ad, model in adaylar.items():
        model.fit(egitim[GIRDILER], egitim["class"])
        tahminler[ad] = model.predict(test[GIRDILER])
        kesinlik, duyarlilik, f1, _ = precision_recall_fscore_support(
            gercek, tahminler[ad], labels=SINIFLAR, average="macro", zero_division=0
        )
        satirlar.append({
            "model": ad,
            "cv_f1": skorlar[ad].mean(),
            "cv_std": skorlar[ad].std(ddof=0),
            "dogruluk": accuracy_score(gercek, tahminler[ad]),
            "kesinlik": kesinlik,
            "duyarlilik": duyarlilik,
            "makro_f1": f1,
        })
    kaydet(pd.DataFrame(satirlar), "modeller")

    tahmin = tahminler[secilen]
    sonuc = pd.DataFrame({"satir": test.index, "gercek": gercek, "tahmin": tahmin})
    kaydet(sonuc.sort_values("satir"), "tahminler")
    matris = confusion_matrix(gercek, tahmin, labels=SINIFLAR)
    tablo = pd.DataFrame(matris, index=SINIFLAR, columns=SINIFLAR)
    kaydet(tablo.rename_axis("gercek").reset_index(), "matris")
    kesinlik, duyarlilik, f1, destek = precision_recall_fscore_support(
        gercek, tahmin, labels=SINIFLAR, zero_division=0
    )
    kaydet(pd.DataFrame({
        "sinif": SINIFLAR, "kesinlik": kesinlik, "duyarlilik": duyarlilik,
        "f1": f1, "destek": destek,
    }), "siniflar")

    ozet = {
        "secilen_model": secilen,
        "secim_olcutu": "5 katlı tabakalı çapraz doğrulamada en yüksek ortalama makro F1",
        "tohum": TOHUM,
        "satir": len(df),
        "egitim": len(egitim),
        "test": len(test),
        "dogru": int(matris.trace()),
        "yanlis": int(matris.sum() - matris.trace()),
        "eksik": int(df.isna().sum().sum()),
        "tekrar": int(df.duplicated().sum()),
        "sinif_sayilari": {
            ad: veri["class"].value_counts().reindex(SINIFLAR).to_dict()
            for ad, veri in [("tum", df), ("egitim", egitim), ("test", test)]
        },
    }
    (cikti / "siniflandirma_ozet.json").write_text(
        json.dumps(ozet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return ozet


if __name__ == "__main__":
    print(json.dumps(calistir(), ensure_ascii=False, indent=2))
