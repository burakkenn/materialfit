"""MaterialFit — Streamlit arayüzü (4 adım, tek sütun)."""
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from materialfit.ansys_export import apdl_snippet, workbench_csv
from materialfit.elastic import auto_elastic_range
from materialfit.extrapolate import extend
from materialfit.hardening import predict
from materialfit.io import guess_columns, load_table, to_engineering
from materialfit.pipeline import analyze, check_points

SAMPLE = Path(__file__).parent / "samples" / "ornek_celik.csv"
EXT_KEYS = ("tahmin", "Z%", "uzatılamadı", "Swift–Voce aralığının")

st.set_page_config(page_title="MaterialFit", page_icon=str(Path(__file__).parent / "assets" / "icon.png"), layout="centered")
st.title("MaterialFit")
st.caption("Çekme deneyi verisinden malzeme parametreleri ve ANSYS girdisi")


def _fig(title, xlab, ylab):
    f = go.Figure()
    f.update_layout(title=title, xaxis_title=xlab, yaxis_title=ylab, height=380,
                    margin=dict(l=10, r=10, t=40, b=10),
                    legend=dict(orientation="h", y=-0.2))
    return f


# ---------------- 1. Veriyi yükle ----------------
with st.container(border=True):
    st.subheader("1. Veriyi yükle")
    up = st.file_uploader("CSV, TXT veya Excel dosyası", type=["csv", "txt", "xlsx", "xls"])
    if st.button("Örnek veriyi kullan"):
        st.session_state["use_sample"] = True
    if up is not None:
        st.session_state["use_sample"] = False

    df = None
    try:
        if up is not None:
            df = load_table(up, up.name)
            src_name = up.name
        elif st.session_state.get("use_sample"):
            df = load_table(str(SAMPLE), SAMPLE.name)
            src_name = "Örnek: düşük karbonlu çelik benzeri sentetik veri (A₀ 78.5 mm², L₀ 50 mm)"
    except Exception as exc:  # noqa: BLE001 — show any read error to the user
        st.error(f"Dosya okunamadı: {exc}")
        df = None

    curve = None
    if df is not None:
        st.success(f"Yüklendi: {src_name} — {len(df)} satır")
        if df.shape[1] < 2:
            st.error("Dosyada en az iki sayısal sütun olmalı.")
        else:
            mode_label = st.radio("Veri türü", ["Kuvvet–uzama", "Gerilme–gerinim"], horizontal=True)
            mode = "force_extension" if mode_label == "Kuvvet–uzama" else "stress_strain"
            cols = list(df.columns)
            xi, yi = guess_columns(cols)
            c1, c2 = st.columns(2)
            x_col = c1.selectbox("Uzama (mm)" if mode == "force_extension" else "Gerinim", cols, index=xi)
            y_col = c2.selectbox("Kuvvet (N)" if mode == "force_extension" else "Gerilme (MPa)", cols, index=yi)
            A0 = L0 = None
            c3, c4, c5 = st.columns(3)
            if mode == "force_extension":
                # pre-filled only for the sample; own files must enter their own geometry
                sample = up is None
                A0 = c3.number_input("A₀ (mm²)", min_value=0.0, value=78.5 if sample else 0.0,
                                     step=0.1, format="%.2f", key=f"A0_{src_name}",
                                     help="Numunenin ilk kesit alanı. Ø d mm yuvarlak için π·d²/4.")
                L0 = c4.number_input("L₀ (mm)", min_value=0.0, value=50.0 if sample else 0.0,
                                     step=1.0, format="%.1f", key=f"L0_{src_name}",
                                     help="Ölçü boyu (uzamanın ölçüldüğü uzunluk).")
            nu = c5.number_input("Poisson oranı ν", min_value=0.0, max_value=0.49, value=0.30,
                                 step=0.01, format="%.2f",
                                 help="Çekme deneyinden bulunmaz; malzemeye göre gir (çelik ≈ 0.30).")
            try:
                curve = to_engineering(df, mode, x_col, y_col, A0=A0, L0=L0)
            except ValueError as exc:
                st.error(str(exc))

if curve is None:
    st.info("Devam etmek için bir dosya yükle veya örnek veriyi kullan.")
    st.stop()

# ---------------- 2. Elastik bölge ----------------
with st.container(border=True):
    st.subheader("2. Elastik bölgeyi kontrol et")
    smax = float(curve.stress.max())
    try:
        check_points(curve)
        auto_lo, auto_hi = auto_elastic_range(curve.strain, curve.stress)
    except ValueError as exc:
        st.error(f"Veri analiz edilemedi: {exc} Doğru sütunları ve veri türünü seçtiğinden emin ol.")
        st.stop()
    key = f"range_{len(curve.stress)}_{smax:.3f}"
    lo, hi = st.slider("E için kullanılan gerilme aralığı (MPa)", 0.0, round(smax, 1),
                       (round(auto_lo, 1), round(auto_hi, 1)), step=1.0, key=key,
                       help="Otomatik seçildi. Kırmızı doğru mavi eğrinin düz kısmına oturmalı.")
    try:
        a = analyze(curve, stress_range=(lo, hi), nu=nu)
    except ValueError as exc:
        st.error(f"Hesaplanamadı: {exc} Aralığı değiştirmeyi dene.")
        st.stop()

    E, b = a.elastic.E, a.elastic.intercept
    brittle = a.yld is None
    view = (curve.strain <= max(a.yld.strain_at_rp02 * 3, 0.01)) if not brittle         else np.ones(len(curve.strain), bool)
    f = _fig("Mühendislik gerilme–gerinim (başlangıç)", "Gerinim (-)", "Gerilme (MPa)")
    f.add_scatter(x=curve.strain[view], y=curve.stress[view], name="Veri", mode="lines")
    ex = np.array([(lo - b) / E, (hi - b) / E])
    f.add_scatter(x=ex, y=[lo, hi], name="E doğrusu", mode="lines", line=dict(color="red", width=4))
    if not brittle:
        ox = np.array([0.002 + (0 - b) / E, a.yld.strain_at_rp02 * 1.3])
        f.add_scatter(x=ox, y=E * (ox - 0.002) + b, name="%0.2 offset", mode="lines",
                      line=dict(color="red", dash="dash"))
        f.add_scatter(x=[a.yld.strain_at_rp02], y=[a.yld.rp02], name="Rp0.2", mode="markers",
                      marker=dict(size=11, color="orange", line=dict(width=1, color="white")))
    st.plotly_chart(f, use_container_width=True)
    st.markdown(f"**E = {E / 1000:.1f} GPa** (R² = {a.elastic.r2:.4f})")
    for w in a.warnings:
        if any(k in w for k in EXT_KEYS):
            continue  # shown in step 3 next to the extension
        (st.info if "kesildi" in w else st.warning)(w)

# ---------------- 3. Sonuçlar ----------------
with st.container(border=True):
    st.subheader("3. Sonuçlar ve modeller")
    m = st.columns(3)
    m[0].metric("E", f"{E / 1000:.1f} GPa")
    m[1].metric("Rp0.2", "—" if brittle else f"{a.yld.rp02:.0f} MPa")
    m[2].metric("UTS", f"{a.props.uts:.0f} MPa")
    m = st.columns(3)
    m[0].metric("Uniform uzama", f"%{a.props.uniform_elongation * 100:.1f}")
    m[1].metric("Kopma uzaması", f"%{a.props.fracture_elongation * 100:.1f}")
    if not brittle and a.yld.upper_yield is not None:
        m[2].metric("Üst / alt akma", f"{a.yld.upper_yield:.0f} / {a.yld.lower_yield:.0f} MPa")

    if brittle:
        st.info("Gevrek davranış: malzeme akmadan koptu. Plastik bölge, sertleşme modelleri ve "
                "UTS sonrası uzatma yok.")
    else:
        f = _fig("Gerçek gerilme – gerçek plastik gerinim", "Plastik gerinim (-)", "Gerçek gerilme (MPa)")
        f.add_scatter(x=a.eps_p, y=a.sigma_p, name="Veri", mode="markers", marker=dict(size=4))
        grid = np.linspace(max(a.eps_p[1] if len(a.eps_p) > 1 else 1e-4, 1e-4), a.eps_p.max(), 200)
        rows = []
        for fit, label in ((a.hollomon, "Hollomon σ = K·εₚⁿ"), (a.ludwik, "Ludwik σ = σ₀ + K·εₚⁿ")):
            if fit is None:
                continue
            f.add_scatter(x=grid, y=predict(fit, grid), name=label, mode="lines")
            p = fit.params
            rows.append({"Model": label, "σ₀ (MPa)": f"{p['sigma0']:.1f}" if "sigma0" in p else "—",
                         "K (MPa)": f"{p['K']:.1f}", "n": f"{p['n']:.3f}", "R²": f"{fit.r2:.4f}"})
        st.plotly_chart(f, use_container_width=True)
        if rows:
            st.table(rows)
        st.caption("Gerçek eğri boyun vermeye (UTS) kadar hesaplanır; sonrası tek eksenli değildir.")

        st.markdown("**UTS sonrası (tahmin)**")
        c1, c2 = st.columns(2)
        z_pct = c1.number_input("Kesit daralması Z (%)", min_value=0.0, max_value=99.0, value=0.0,
                                step=1.0, format="%.1f",
                                help="Kırık numunenin en ince yerinden ölçülen kesit daralması. "
                                     "Bilmiyorsan 0 bırak.")
        # always shown: used when Z% is empty or turns out unusable
        alpha_in = c2.slider("α (0 = Voce, 1 = Swift)", 0.0, 1.0, 0.5, 0.05,
                             help="Voce: gerilme bir değerde doyar (temkinli). Swift: artmaya devam eder "
                                  "(iyimser). Geçerli bir Z% girilirse α otomatik bulunur ve bu kaydırıcı "
                                  "kullanılmaz.")
        a = analyze(curve, stress_range=(lo, hi), nu=nu,
                    reduction_area=z_pct / 100 if z_pct > 0 else None, alpha=alpha_in)
        x = a.extrap
        for w in a.warnings:
            if any(k in w for k in EXT_KEYS):
                st.warning(w)
        if x is not None:
            if x.alpha_source == "Z":
                st.info(f"α = {x.alpha:.2f} — Z%'den otomatik bulundu (kaydırıcı kullanılmıyor).")
            g = np.concatenate([[x.eps_end], x.eps])
            f = _fig("UTS sonrası uzatma", "Plastik gerinim (-)", "Gerçek gerilme (MPa)")
            f.add_scatter(x=a.eps_p, y=a.sigma_p, name="Ölçülen", mode="lines", line=dict(width=3))
            for al, label in ((1.0, "Swift (üst sınır)"), (0.0, "Voce (alt sınır)")):
                f.add_scatter(x=g, y=extend(x.eps_end, x.sig_end, x.swift, x.voce, al, g), name=label,
                              mode="lines", opacity=0.35)
            f.add_scatter(x=g, y=extend(x.eps_end, x.sig_end, x.swift, x.voce, x.alpha, g),
                          name=f"Kullanılan (α = {x.alpha:.2f})", mode="lines",
                          line=dict(dash="dash", color="orange", width=3))
            if x.fracture is not None:
                f.add_scatter(x=[x.fracture[0]], y=[x.fracture[1]], name="Kopma noktası (Z%)",
                              mode="markers", marker=dict(size=12, symbol="x", color="red"))
            st.plotly_chart(f, use_container_width=True)
            st.caption("Boyun vermeden sonra makine verisi yerel gerilmeyi göstermez; bu kısım tahmin. "
                       "Kopma noktası Bridgman düzeltmesiyle hesaplanır.")

# ---------------- 4. ANSYS ----------------
with st.container(border=True):
    st.subheader("4. ANSYS'e aktar")
    if brittle:
        st.info(f"Plastisite tablosu yok (gevrek malzeme). Engineering Data → Isotropic Elasticity: "
                f"E = {E:.0f} MPa, ν = {nu:.2f} gir; plastisite ekleme.")
    else:
        st.dataframe(a.table, use_container_width=True, hide_index=True)
        st.caption("“tahmin” satırları UTS sonrası uzatmadan gelir. İndirilen dosyada Kaynak sütunu yoktur.")
        st.download_button("Workbench CSV indir", workbench_csv(a.table),
                           file_name="materialfit_ansys.csv", mime="text/csv", type="primary")
        st.caption(f"Engineering Data → Isotropic Elasticity: E = {E:.0f} MPa, ν = {nu:.2f}. "
                   "Plasticity → Multilinear Isotropic Hardening tablosuna bu iki sütunu yapıştır.")
    st.warning("Birim kontrolü: yapıştırmadan önce Engineering Data'da gerilme sütununun birimini "
               "**MPa** yap (veya Units menüsünden mm-t-N-s sistemini seç). Workbench varsayılan "
               "olarak Pa kullanıyorsa değerler 10⁶ kat küçük girilir.")
    with st.expander("APDL komutları"):
        st.code(apdl_snippet(E, nu, a.table), language="text")
