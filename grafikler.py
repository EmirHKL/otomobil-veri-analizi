"""Rapor ve defter için eğitim ve test grafiklerini üretir."""
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib import rc_context
from matplotlib.colors import to_rgb
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

import regresyon
import siniflandirma

KOK = Path(__file__).resolve().parent
SONUC = KOK / "sonuclar"
KLASOR = KOK / "grafikler"
LACIVERT, TURKUAZ = "#183654", "#007B77"
TURUNCU, MAVI, GRI = "#B64B24", "#3D6EAB", "#536778"
ACIK = "#D9E3E8"
RENK = [LACIVERT, TURKUAZ, "#D68E31", "#8F5496"]
ETIKET = ["Uygun değil", "Uygun", "İyi", "Çok iyi"]
KISA = ["unacc", "acc", "good", "vgood"]


def tr(sayi, hane=1):
    return f"{sayi:.{hane}f}".replace(".", ",")


def panel(basliklar, boy=3.7, oranlar=(1, 1), bosluk=0.30):
    fig = Figure(figsize=(10, boy), layout="constrained")
    fig.get_layout_engine().set(w_pad=0.08, h_pad=0.11, wspace=bosluk / 2)
    eksenler = fig.subplots(1, 2, width_ratios=oranlar)
    for ax, baslik in zip(eksenler, basliklar):
        ax.set_title(baslik, loc="left", pad=12, weight="bold", size=13)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color=ACIK, lw=0.75)
        ax.tick_params(length=0, pad=7)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#A9BCCA")
    return fig, *eksenler


def kaydet(fig, ad):
    fig.savefig(KLASOR / f"{ad}.png", dpi=200, facecolor="white")


def regresyon_kesif():
    veri, _ = regresyon.bol(regresyon.veri_oku())
    fig, a, b = panel(["Yakıt verimliliği dağılımı", "Ağırlık ile verimlilik ilişkisi"])
    a.hist(veri.mpg, bins=np.arange(8, 49, 4), color=TURKUAZ, edgecolor="white", lw=1.2)
    orta = veri.mpg.median()
    a.axvline(orta, color=TURUNCU, lw=2, ls="--")
    a.text(orta+1.5, a.get_ylim()[1]*0.93, f"Medyan {tr(orta)}", color=TURUNCU, weight="bold")
    a.set(xticks=range(8, 49, 8), xlabel="Verimlilik (MPG)", ylabel="Kayıt sayısı")
    b.scatter(veri.weight, veri.mpg, color=MAVI, s=22, edgecolors="white", linewidths=0.35, alpha=0.76)
    r = veri.weight.corr(veri.mpg)
    b.text(0.96, 0.90, f"r = {tr(r, 2)}", color=LACIVERT, ha="right", transform=b.transAxes, weight="bold")
    b.set(xlabel="Araç ağırlığı (lb)", ylabel="Verimlilik (MPG)", xticks=[2000, 3000, 4000, 5000])
    kaydet(fig, "01_regresyon_kesif")


def regresyon_sonuclar():
    veri = pd.read_csv(SONUC / "regresyon_tahminler.csv")
    fig, a, b = panel(["Gerçek ve tahmin edilen değerler", "Tahmine göre artıklar"])
    a.plot([8, 48], [8, 48], ls="--", color=GRI, lw=1.35, zorder=1)
    a.scatter(veri.gercek, veri.tahmin, color=TURKUAZ, s=38, edgecolors="white", linewidths=0.6, alpha=0.88)
    a.set(xlim=(8, 48), ylim=(8, 48), xticks=[10, 20, 30, 40], yticks=[10, 20, 30, 40],
          xlabel="Gerçek değer (MPG)", ylabel="Tahmin (MPG)")
    b.axhline(0, ls="--", color=GRI, lw=1.35)
    b.scatter(veri.tahmin, veri.artik, c=np.where(veri.artik.abs() > 3, TURUNCU, MAVI),
              s=38, edgecolors="white", linewidths=0.6, alpha=0.9)
    b.set(xlabel="Tahmin (MPG)", ylabel="Gerçek − tahmin (MPG)", ylim=(-10.5, 12.5),
          xticks=[10, 15, 20, 25, 30, 35, 40], yticks=[-10, -5, 0, 5, 10])
    en_buyuk = veri.loc[veri.artik.abs().idxmax()]
    b.annotate(en_buyuk.arac.title().replace("Glc", "GLC"), (en_buyuk.tahmin, en_buyuk.artik),
               xytext=(-12, -3), textcoords="offset points", ha="right", weight="bold", color=TURUNCU)
    kaydet(fig, "02_regresyon_sonuclar")


def siniflandirma_kesif():
    veri, _ = siniflandirma.bol(siniflandirma.veri_oku())
    fig, a, b = panel(["Sınıf dağılımı", "Güvenlik düzeyine göre sınıf payı"], boy=3.45, oranlar=(1, 1.1))
    sayilar = veri["class"].value_counts().reindex(KISA)
    a.grid(False)
    a.barh(ETIKET, sayilar, color=RENK, height=0.59)
    for i, adet in enumerate(sayilar):
        a.text(adet+25, i, str(adet), va="center", weight="bold")
    a.set(xlim=(0, 1150), xlabel="Profil sayısı", xticks=[0, 250, 500, 750, 1000])
    a.invert_yaxis()

    pay = pd.crosstab(veri.safety, veri["class"], normalize="index").loc[["low", "med", "high"], KISA] * 100
    b.grid(False)
    sol = np.zeros(3)
    for sutun, renk in zip(KISA, RENK):
        b.barh(["Düşük", "Orta", "Yüksek"], pay[sutun], left=sol, color=renk, height=0.58)
        for i, deger in enumerate(pay[sutun]):
            if deger >= 14:
                b.text(sol[i] + deger/2, i, "%" + tr(deger, 0), ha="center", va="center",
                       color="white", weight="bold", size=10)
        sol += pay[sutun].to_numpy()
    b.set(xlim=(0, 100), xlabel="Grup içindeki oran (%)", xticks=[0, 25, 50, 75, 100])
    b.invert_yaxis()
    kaydet(fig, "03_siniflandirma_kesif")


def siniflandirma_sonuclar():
    matris = pd.read_csv(SONUC / "siniflandirma_matris.csv", index_col=0).loc[KISA, KISA]
    puan = pd.read_csv(SONUC / "siniflandirma_siniflar.csv", index_col=0).loc[KISA]
    fig, a, b = panel(["Karışıklık matrisi", "Sınıf bazında F1"], boy=3.65, bosluk=0.28)
    # Rengin yoğunluğu satır içindeki oranı, hücredeki sayı gözlem adedini verir.
    zemin = np.array(to_rgb("#F0F4F6"))
    oran = matris.div(matris.sum(axis=1), axis=0).to_numpy()
    renkler = zemin + (np.array(to_rgb(TURKUAZ)) - zemin) * oran[:, :, None]
    a.grid(False)
    a.imshow(renkler, aspect="auto")
    for i, satir in enumerate(matris.to_numpy()):
        for j, n in enumerate(satir):
            renk = "white" if i == j else TURUNCU if n else "#778995"
            a.text(j, i, str(n), ha="center", va="center", color=renk,
                   size=13, weight="bold" if n else "normal")
    a.set(xticks=range(4), yticks=range(4), xticklabels=KISA, yticklabels=KISA,
          xlabel="Tahmin edilen sınıf", ylabel="Gerçek sınıf")
    a.spines["bottom"].set_visible(False)
    b.grid(False)
    b.barh(ETIKET, puan.f1, color=RENK, height=0.55)
    for i, deger in enumerate(puan.f1):
        b.text(deger-0.035, i, tr(deger, 3), va="center", ha="right", weight="bold", color="white")
    b.set(xlim=(0, 1), xticks=np.arange(0, 1.01, 0.25), xlabel="F1 puanı")
    b.xaxis.set_major_formatter(FuncFormatter(lambda x, _: tr(x, 2)))
    b.invert_yaxis()
    kaydet(fig, "04_siniflandirma_sonuclar")


def model_karsilastir():
    fig, a, b = panel(["Regresyon", "Sınıflandırma"], boy=3.35, bosluk=0.25)
    for ax, problem, olcut, etiket in [
        (a, "regresyon", "cv_mae", "Ortalama MAE (MPG)"),
        (b, "siniflandirma", "cv_f1", "Ortalama makro F1"),
    ]:
        d = pd.read_csv(SONUC / f"{problem}_modeller.csv")
        secim = d[olcut].idxmin() if ax == a else d[olcut].idxmax()
        ax.grid(False)
        ax.grid(axis="x", color=ACIK, lw=0.75)
        for i, satir in d.iterrows():
            renk = TURKUAZ if i == secim else MAVI
            ax.errorbar(satir[olcut], i, xerr=satir.cv_std, color=renk, lw=2.3, capsize=4,
                        fmt="o", ms=9 if i == secim else 7)
        ax.set(yticks=range(len(d)), yticklabels=d.model, ylim=(3.55, -0.55), xlabel=etiket)
        ax.get_yticklabels()[secim].set_color(TURKUAZ)
        ax.get_yticklabels()[secim].set_weight("bold")
        if ax == a:
            ax.set(xlim=(0, 8), xticks=[0, 2, 4, 6, 8])
        else:
            ax.set(xlim=(0, 1.02), xticks=[0, 0.25, 0.5, 0.75, 1])
            ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: tr(x, 2)))
    kaydet(fig, "05_model_karsilastirma")


STIL = {
    "font.family": "DejaVu Sans", "font.size": 11, "text.color": LACIVERT,
    "axes.labelcolor": LACIVERT, "axes.labelpad": 8, "axes.titlesize": 13,
    "xtick.color": GRI, "ytick.color": GRI, "xtick.labelsize": 10.5, "ytick.labelsize": 10.5,
}


def calistir():
    KLASOR.mkdir(exist_ok=True)
    with rc_context(STIL):
        regresyon_kesif()
        regresyon_sonuclar()
        siniflandirma_kesif()
        siniflandirma_sonuclar()
        model_karsilastir()


if __name__ == "__main__":
    calistir()
