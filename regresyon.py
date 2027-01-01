"""Auto MPG ile şehir içi yakıt verimliliği tahmini."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import GroupKFold, GroupShuffleSplit, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeRegressor

KOK = Path(__file__).resolve().parent
CIKTI = KOK / "sonuclar"
TOHUM = 42
SAYISAL = ["cylinders", "displacement", "horsepower", "weight", "acceleration", "model_year"]
GIRDILER = SAYISAL + ["origin"]


def veri_oku():
    """Tırnak içindeki otomobil adını tek alan olarak oku."""
    df = pd.read_csv(
        KOK / "veri" / "auto-mpg.data", sep=r"\s+", na_values="?",
        names=["mpg", *GIRDILER, "car_name"],
    )
    df["model_year"] += 1900
    df["car_name"] = df["car_name"].str.strip()
    return df


def bol(df):
    # Bir adın farklı yıllardaki kayıtları tek kümede kalmalı.
    ayirici = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=TOHUM)
    egitim, test = next(ayirici.split(df, groups=df["car_name"]))
    return df.iloc[egitim].copy(), df.iloc[test].copy()


def modeller():
    adaylar = {
        "Medyan tahmini": DummyRegressor(strategy="median"),
        "Doğrusal regresyon": LinearRegression(),
        "Karar ağacı": DecisionTreeRegressor(max_depth=5, random_state=TOHUM),
        "Rastgele orman": RandomForestRegressor(n_estimators=300, random_state=TOHUM, n_jobs=1),
    }

    def kur(model):
        # Her katta medyanlar ve kategori kodları sadece eğitim kısmından öğrenilir.
        hazirlik = ColumnTransformer([
            ("sayisal", SimpleImputer(strategy="median"), SAYISAL),
            ("koken", OneHotEncoder(drop="first", handle_unknown="ignore"), ["origin"]),
        ])
        return Pipeline([("hazirlik", hazirlik), ("model", model)])

    return {ad: kur(model) for ad, model in adaylar.items()}


def calistir():
    CIKTI.mkdir(exist_ok=True)
    df = veri_oku()
    egitim, test = bol(df)
    X, y = egitim[GIRDILER], egitim["mpg"]
    gruplar = egitim["car_name"]
    katlar = list(GroupKFold(n_splits=5).split(X, y, groups=gruplar))
    adaylar = modeller()
    puanlar = {}
    for ad, model in adaylar.items():
        puanlar[ad] = -cross_val_score(
            model, X, y, cv=katlar, scoring="neg_mean_absolute_error", error_score="raise"
        )
    secilen = min(puanlar, key=lambda ad: puanlar[ad].mean())

    # Seçim tamamlandıktan sonra test sonuçları tek seferde hesaplanır.
    satirlar = []
    for ad, model in adaylar.items():
        model.fit(X, y)
        tahmin = model.predict(test[GIRDILER])
        satirlar.append({
            "model": ad, "cv_mae": puanlar[ad].mean(), "cv_std": puanlar[ad].std(),
            "mae": mean_absolute_error(test["mpg"], tahmin),
            "rmse": root_mean_squared_error(test["mpg"], tahmin),
            "r2": r2_score(test["mpg"], tahmin),
        })
        if ad == secilen:
            sonuc = pd.DataFrame({
                "satir": test.index, "arac": test["car_name"], "yil": test["model_year"],
                "gercek": test["mpg"], "tahmin": tahmin, "artik": test["mpg"] - tahmin,
            })
            sonuc.to_csv(CIKTI / "regresyon_tahminler.csv", index=False)

    tablo = pd.DataFrame(satirlar)
    tablo.to_csv(CIKTI / "regresyon_modeller.csv", index=False)
    kat_tablosu = pd.DataFrame(puanlar, index=range(1, 6)).rename_axis("kat")
    kat_tablosu.reset_index().melt(id_vars="kat", var_name="model", value_name="mae").to_csv(
        CIKTI / "regresyon_katlar.csv", index=False
    )
    bolum = pd.DataFrame({"satir": df.index, "kume": np.where(df.index.isin(test.index), "test", "egitim")})
    bolum.to_csv(CIKTI / "regresyon_bolum.csv", index=False)
    egitim[["mpg", *SAYISAL]].describe().T.to_csv(CIKTI / "regresyon_betimsel.csv")

    en_iyi = tablo.set_index("model").loc[secilen, "mae"]
    ozet = {
        "secilen": secilen, "satir_sayisi": len(df), "egitim": len(egitim), "test": len(test),
        "ad_sayisi": df["car_name"].nunique(), "egitim_ad": gruplar.nunique(),
        "test_ad": test["car_name"].nunique(), "eksik_hp": int(df["horsepower"].isna().sum()),
        "tekrar": int(df.duplicated().sum()), "agirlik_mpg_r": egitim["weight"].corr(y),
        "mpg_medyan": y.median(), "mpg_ortalama": y.mean(),
        "mae_azalma_yuzde": 100 * (1 - en_iyi / tablo.loc[0, "mae"]),
        "artik_ortalama": sonuc["artik"].mean(),
        "hata_3_mpg_icinde": int((sonuc["artik"].abs() <= 3).sum()),
    }
    (CIKTI / "regresyon_ozet.json").write_text(
        json.dumps(ozet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return ozet


if __name__ == "__main__":
    print(calistir())
