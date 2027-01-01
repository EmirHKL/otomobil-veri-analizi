"""Tahminlerle özetlerin ve saklanan veri ayrımlarının tutarlılık testleri."""
import hashlib
import json
from pathlib import Path
import unittest

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score, confusion_matrix, f1_score, mean_absolute_error,
    r2_score, root_mean_squared_error,
)

import regresyon
import siniflandirma

SONUC = Path(__file__).resolve().parent / "sonuclar"


def oku(ad):
    return pd.read_csv(SONUC / f"{ad}.csv")


class AnalizTesti(unittest.TestCase):
    def test_uci_dosyalari(self):
        """UCI arşivlerindeki ham dosyalar yerel kopyalarla aynı olmalı."""
        beklenen = {
            "auto-mpg.data": "48b830e11feee5572525f8f1691ddb9d38d3d7b7063edcd8fca672c2a5e17d8d",
            "car.data": "b703a9ac69f11e64ce8c223c0a40de4d2e9d769f7fb20be5f8f2e8a619893d83",
        }
        for dosya, iz in beklenen.items():
            with self.subTest(dosya=dosya):
                ham = (SONUC.parent / "veri" / dosya).read_bytes()
                self.assertEqual(hashlib.sha256(ham).hexdigest(), iz)

    def deney(self, modul, hedef, puan, ortalama, en_iyi):
        ad = modul.__name__
        df = modul.veri_oku()
        egitim, test = modul.bol(df)
        bolum = oku(f"{ad}_bolum").set_index("satir")
        self.assertTrue(bolum.index.is_unique)
        self.assertEqual(set(bolum.index), set(df.index))
        self.assertTrue((bolum.loc[egitim.index, "kume"] == "egitim").all())
        self.assertTrue((bolum.loc[test.index, "kume"] == "test").all())
        self.assertNotIn(hedef, modul.GIRDILER)

        ozet = json.loads((SONUC / f"{ad}_ozet.json").read_text(encoding="utf-8"))
        modeller = oku(f"{ad}_modeller").set_index("model")
        self.assertTrue(modeller.index.is_unique)
        katlar = oku(f"{ad}_katlar").pivot(index="model", columns="kat", values=puan)
        self.assertEqual(katlar.shape, (4, 5))
        self.assertFalse(katlar.isna().any().any())
        katlar = katlar.loc[modeller.index]
        np.testing.assert_allclose(modeller[ortalama], katlar.mean(axis=1))
        np.testing.assert_allclose(modeller.cv_std, katlar.std(axis=1, ddof=0))
        secim = en_iyi(modeller[ortalama])
        self.assertEqual(secim, ozet.get("secilen", ozet.get("secilen_model")))

        tahminler = oku(f"{ad}_tahminler").set_index("satir")
        self.assertTrue(tahminler.index.is_unique)
        self.assertEqual(set(tahminler.index), set(test.index))
        np.testing.assert_array_equal(tahminler.gercek, test.loc[tahminler.index, hedef])
        return egitim, test, tahminler, modeller.loc[secim]

    def test_regresyon(self):
        eg, test, t, m = self.deney(regresyon, "mpg", "mae", "cv_mae", pd.Series.idxmin)
        self.assertTrue(set(eg.car_name).isdisjoint(test.car_name))
        self.assertNotIn("car_name", regresyon.GIRDILER)
        np.testing.assert_allclose(t.gercek - t.tahmin, t.artik, atol=1e-10)
        self.assertAlmostEqual(mean_absolute_error(t.gercek, t.tahmin), m.mae)
        self.assertAlmostEqual(root_mean_squared_error(t.gercek, t.tahmin), m.rmse)
        self.assertAlmostEqual(r2_score(t.gercek, t.tahmin), m.r2)

    def test_siniflandirma(self):
        _, _, t, m = self.deney(siniflandirma, "class", "makro_f1", "cv_f1", pd.Series.idxmax)
        self.assertAlmostEqual(accuracy_score(t.gercek, t.tahmin), m.dogruluk)
        self.assertAlmostEqual(f1_score(t.gercek, t.tahmin, average="macro"), m.makro_f1)
        etiketler = siniflandirma.SINIFLAR
        matris = oku("siniflandirma_matris").set_index("gercek").loc[etiketler, etiketler]
        yeni = confusion_matrix(t.gercek, t.tahmin, labels=etiketler)
        np.testing.assert_array_equal(matris.to_numpy(), yeni)
        siniflar = oku("siniflandirma_siniflar").set_index("sinif").loc[etiketler]
        np.testing.assert_array_equal(siniflar.destek, yeni.sum(axis=1))
        np.testing.assert_allclose(siniflar.f1, f1_score(t.gercek, t.tahmin, labels=etiketler, average=None))


if __name__ == "__main__":
    unittest.main(verbosity=2)
