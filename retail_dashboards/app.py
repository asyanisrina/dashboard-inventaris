"""Dashboard Inventaris Toko Anugrah – Retail Copilot (Streamlit)."""
import ast
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from packaging.version import Version

st.set_page_config(page_title="Dashboard Inventaris Toko Anugrah", page_icon="🛒", layout="wide")

# Kompatibel dengan Streamlit versi lama (use_container_width) dan baru (width="stretch")
W = {"width": "stretch"} if Version(st.__version__) >= Version("1.49") else {"use_container_width": True}

DATA_DIR = Path(__file__).parent / "data"
C_IN, C_OUT = "#2f6fdc", "#e5484d"
COLORS_DS = {"ATK": "#2f6fdc", "SERAGAM": "#f5a524"}
_UNUSED = {
    "stock_store": "Toko (stock_store)",
    "stock_home": "Seragam – Rumah (stock_home)",
    "stock_inv": "ATK – Inventori (stock_inv)",
}


def rp(x):
    return "Rp" + f"{x:,.0f}".replace(",", ".")


# ----------------------------------------------------------------- data
@st.cache_data
def load_data():
    ser = pd.read_csv(DATA_DIR / "seragam_cleaned.csv", dtype={"size": str})
    atk = pd.read_csv(DATA_DIR / "atk_cleaned.csv", dtype={"variant_name": str})
    return ser, atk


@st.cache_data
def build_master(ser, atk):
    s = ser.rename(columns={"size": "variant"}).assign(dataset="SERAGAM", synonyms="")
    s["stock_inv"] = float("nan")
    s["stock_toko"] = s["stock_store"]  # seragam: stok toko = stock_store
    a = atk.rename(columns={"variant_name": "variant"}).assign(dataset="ATK")
    a["synonyms"] = a["category_synonyms"].apply(
        lambda v: " ".join(ast.literal_eval(v)) if isinstance(v, str) and v.startswith("[") else ""
    )
    a["stock_home"] = float("nan")
    # ATK: stock_inv = etalase (tetap berada di toko) -> stok toko = etalase + stock_store
    a["stock_toko"] = a["stock_inv"] + a["stock_store"]
    cols = ["dataset", "product_id", "variant_id", "category", "product_name", "variant",
            "price", "stock_toko", "stock_store", "stock_inv", "stock_home", "synonyms"]
    m = pd.concat([s[cols], a[cols]], ignore_index=True)
    m["search"] = (m[["product_id", "variant_id", "category", "product_name", "variant", "synonyms"]]
                   .astype(str).agg(" ".join, axis=1).str.lower())
    return m


def stock_long(df):
    """Satu baris per varian x lokasi stok: Toko (seragam), Rumah (seragam), Toko (ATK = etalase + toko)."""
    sr, at = df[df.dataset == "SERAGAM"], df[df.dataset == "ATK"]
    out = pd.concat([
        sr.assign(source="Seragam · Toko", quantity=sr["stock_toko"]),
        sr.assign(source="Seragam · Rumah", quantity=sr["stock_home"]),
        at.assign(source="ATK · Toko", quantity=at["stock_toko"]),
    ], ignore_index=True)
    out["status"] = out["quantity"].apply(lambda q: "Tersedia" if q > 0 else "Kosong")
    return out


ser_raw, atk_raw = load_data()
master = build_master(ser_raw, atk_raw)

# -------------------------------------------------------------- sidebar
with st.sidebar:
    st.title("🛒 Retail Copilot")
    st.caption("Toko Anugrah · Dashboard Inventaris")

    ds = st.multiselect("Jenis produk", ["SERAGAM", "ATK"], default=["SERAGAM", "ATK"])
    cats_avail = sorted(master[master["dataset"].isin(ds)]["category"].unique())
    cats = st.multiselect("Kategori", cats_avail, placeholder="Semua kategori")

    pmin, pmax = int(master["price"].min()), int(master["price"].max())
    price_range = st.slider("Rentang harga (Rp)", pmin, pmax, (pmin, pmax), step=250, format="Rp %d")

    src_opts = {"Toko (ATK: etalase + toko)": "toko", "Rumah (khusus seragam)": "rumah"}
    src_choice = st.selectbox("Sumber stok untuk filter status", list(src_opts))
    status = st.multiselect("Status stok", ["Tersedia", "Kosong"], default=["Tersedia", "Kosong"])

    query = st.text_input("🔍 Cari produk / varian", placeholder='mis. "baju pramuka 8" atau "pensil 2B"')
    st.divider()
    st.caption("Sumber: seragam_cleaned.csv, atk_cleaned.csv")

f = master[master["dataset"].isin(ds)]
if cats:
    f = f[f["category"].isin(cats)]
f = f[f["price"].between(*price_range)]
col = "stock_toko" if src_opts[src_choice] == "toko" else "stock_home"
if col == "stock_home":  # ATK tidak punya stok rumah
    f = f[f["stock_home"].notna()]
f = f[((f[col] > 0) & ("Tersedia" in status)) | ((f[col] <= 0) & ("Kosong" in status))]
for tok in query.lower().split():
    f = f[f["search"].str.contains(tok, regex=False)]

st.title("Dashboard Inventaris Toko Anugrah")
st.caption("Pantau ketersediaan, harga, dan sebaran produk ATK & seragam sekolah")

if f.empty:
    st.warning("Tidak ada data yang cocok dengan filter. Coba longgarkan filter di sidebar.")
    st.stop()

sl = stock_long(f)
tabs = st.tabs(["Ringkasan", "Stok", "Harga", "Katalog Produk", "Kualitas Data"])

# ------------------------------------------------------------- Ringkasan
with tabs[0]:
    n_var = len(f)
    empty_store = int((f["stock_toko"] <= 0).sum())
    k = st.columns(5)
    k[0].metric("Total Produk", f["product_id"].nunique(),
                f"{f[f.dataset=='SERAGAM'].product_id.nunique()} seragam · {f[f.dataset=='ATK'].product_id.nunique()} ATK",
                delta_color="off")
    k[1].metric("Total Varian", n_var,
                f"{(f.dataset=='SERAGAM').sum()} seragam · {(f.dataset=='ATK').sum()} ATK", delta_color="off")
    k[2].metric("Varian kosong di toko", empty_store, f"{empty_store / n_var:.1%} dari varian", delta_color="inverse")
    for c_, name in zip(k[3:], ["ATK", "SERAGAM"]):
        sub = f[f.dataset == name]["price"]
        c_.metric(f"Median harga {name.title() if name=='SERAGAM' else name}",
                  rp(sub.median()) if len(sub) else "–",
                  f"{rp(sub.min())} – {rp(sub.max())}" if len(sub) else None, delta_color="off")

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Status stok per sumber")
        st.caption("Jumlah varian tersedia vs kosong. Sumber stok tidak dijumlahkan.")
        g = sl.groupby(["source", "status"]).size().reset_index(name="varian")
        fig = px.bar(g, y="source", x="varian", color="status", orientation="h", barmode="stack",
                     color_discrete_map={"Tersedia": C_IN, "Kosong": C_OUT}, text="varian")
        fig.update_layout(yaxis_title=None, xaxis_title="Jumlah varian", legend_title=None,
                          height=320, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, **W)
    with c2:
        st.subheader("Jumlah varian per kategori")
        g = f.groupby(["category", "dataset"]).size().reset_index(name="varian")
        order = g.groupby("category")["varian"].sum().sort_values().tail(12).index
        g = g[g.category.isin(order)]
        fig = px.bar(g, y="category", x="varian", color="dataset", orientation="h",
                     color_discrete_map=COLORS_DS, category_orders={"category": list(order)})
        fig.update_layout(yaxis_title=None, xaxis_title="Jumlah varian", legend_title=None,
                          height=320, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, **W)

    c3, c4 = st.columns(2)
    with c3:
        st.subheader("Distribusi harga")
        fig = px.histogram(f, x="price", color="dataset", nbins=30, color_discrete_map=COLORS_DS,
                           facet_row="dataset", facet_row_spacing=0.12)
        fig.update_yaxes(matches=None, title="Varian")
        fig.update_xaxes(title="Harga (Rp)")
        fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
        fig.update_layout(showlegend=False, height=340, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, **W)
    with c4:
        st.subheader("Varian stok kosong (toko)")
        e = f[f["stock_toko"] <= 0][["variant_id", "product_name", "variant", "price"]].rename(
            columns={"variant_id": "Varian", "product_name": "Produk", "variant": "Ukuran/Varian", "price": "Harga"})
        st.dataframe(e, hide_index=True, **W, height=300,
                     column_config={"Harga": st.column_config.NumberColumn(format="Rp %d")})
        st.download_button("⬇️ Unduh CSV", e.to_csv(index=False).encode(), "varian_kosong_toko.csv", "text/csv")
    st.info("Stok toko ATK = `stock_inv` (etalase) + `stock_store`, keduanya berada di toko. Stok rumah hanya ada "
            "untuk seragam dan tidak dijumlahkan dengan stok toko. Belum ada label “low stock” karena batas "
            "minimum belum ditetapkan pemilik toko.", icon="⚠️")

# ------------------------------------------------------------------ Stok
with tabs[1]:
    sources = sorted(sl["source"].unique())
    pick = st.selectbox("Sumber stok", sources, key="stok_src")
    s1 = sl[sl["source"] == pick]
    a, b, c = st.columns(3)
    a.metric("Varian tersedia", int((s1.quantity > 0).sum()))
    b.metric("Varian kosong", int((s1.quantity <= 0).sum()))
    c.metric("Total unit di sumber ini", f"{int(s1.quantity.sum()):,}".replace(",", "."))

    l, r = st.columns(2)
    with l:
        st.subheader("Persentase varian kosong per kategori")
        g = s1.groupby("category").agg(varian=("variant_id", "count"),
                                       kosong=("quantity", lambda q: (q <= 0).sum())).reset_index()
        g["pct_kosong"] = g["kosong"] / g["varian"] * 100
        fig = px.bar(g.sort_values("pct_kosong"), y="category", x="pct_kosong", orientation="h",
                     text=g.sort_values("pct_kosong").apply(lambda r: f"{int(r.kosong)}/{int(r.varian)}", axis=1),
                     color_discrete_sequence=[C_OUT])
        fig.update_layout(yaxis_title=None, xaxis_title="% varian kosong", xaxis_range=[0, 105],
                          height=max(300, 26 * len(g)), margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, **W)
    with r:
        st.subheader("Total unit per kategori")
        st.caption("Hanya dalam satu sumber stok yang dipilih.")
        g2 = s1.groupby("category")["quantity"].sum().reset_index().sort_values("quantity")
        fig = px.bar(g2, y="category", x="quantity", orientation="h", color_discrete_sequence=[C_IN])
        fig.update_layout(yaxis_title=None, xaxis_title="Unit", height=max(300, 26 * len(g2)),
                          margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, **W)

    if pick == "ATK · Toko":
        st.caption(f"Rincian ATK: etalase (stock_inv) {int(f[f.dataset=='ATK'].stock_inv.sum()):,} unit + "
                   f"toko (stock_store) {int(f[f.dataset=='ATK'].stock_store.sum()):,} unit.".replace(",", "."))
    st.subheader("Varian kosong di semua lokasi stok")
    both = f[(f.stock_toko <= 0) & (f.stock_home.fillna(0) <= 0)][
        ["variant_id", "dataset", "category", "product_name", "variant", "price"]]
    st.caption(f"{len(both)} varian tercatat nol di toko dan (untuk seragam) di rumah.")
    st.dataframe(both, hide_index=True, **W,
                 column_config={"price": st.column_config.NumberColumn("Harga", format="Rp %d")})

    st.subheader("Seragam: kosong di toko tapi ada di rumah")
    st.caption("Kandidat untuk dibawa ke toko.")
    mv = f[(f.stock_toko <= 0) & (f.stock_home > 0)][
        ["variant_id", "category", "product_name", "variant", "stock_home"]]
    st.dataframe(mv, hide_index=True, **W,
                 column_config={"stock_home": "Stok rumah"})

# ----------------------------------------------------------------- Harga
with tabs[2]:
    l, r = st.columns(2)
    with l:
        st.subheader("Sebaran harga per kategori")
        fig = px.box(f, x="category", y="price", color="dataset", color_discrete_map=COLORS_DS, points="outliers")
        fig.update_layout(xaxis_title=None, yaxis_title="Harga (Rp)", legend_title=None,
                          height=400, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, **W)
    with r:
        st.subheader("Ringkasan harga")
        sm = f.groupby("dataset")["price"].agg(["count", "min", "median", "mean", "max"]).round(0)
        sm.columns = ["Varian", "Min", "Median", "Rata-rata", "Maks"]
        st.dataframe(sm.style.format({c: "Rp {:,.0f}" for c in sm.columns[1:]}), **W)
        st.subheader("Rentang harga per kategori")
        rg = f.groupby("category")["price"].agg(Min="min", Median="median", Maks="max").reset_index()
        st.dataframe(rg, hide_index=True, **W, height=250,
                     column_config={c: st.column_config.NumberColumn(format="Rp %d") for c in ["Min", "Median", "Maks"]})
    l, r = st.columns(2)
    cfg = {"price": st.column_config.NumberColumn("Harga", format="Rp %d")}
    show = ["variant_id", "product_name", "variant", "price"]
    l.subheader("10 varian termahal")
    l.dataframe(f.nlargest(10, "price")[show], hide_index=True, **W, column_config=cfg)
    r.subheader("10 varian termurah")
    r.dataframe(f.nsmallest(10, "price")[show], hide_index=True, **W, column_config=cfg)

# --------------------------------------------------------------- Katalog
with tabs[3]:
    st.caption(f"{len(f)} varian dari {f.product_id.nunique()} produk (mengikuti filter & pencarian di sidebar)")
    prod = f.groupby(["product_id", "product_name", "category", "dataset"]).agg(
        Varian=("variant_id", "count"), Harga_min=("price", "min"), Harga_maks=("price", "max"),
        Varian_kosong_toko=("stock_toko", lambda s: int((s <= 0).sum()))).reset_index()
    st.subheader("Produk")
    st.dataframe(prod, hide_index=True, **W, height=280, column_config={
        "Harga_min": st.column_config.NumberColumn("Harga min", format="Rp %d"),
        "Harga_maks": st.column_config.NumberColumn("Harga maks", format="Rp %d"),
        "Varian_kosong_toko": "Varian kosong (toko)"})
    st.subheader("Detail varian")
    opts = prod.apply(lambda r: f"{r.product_id} · {r.product_name} ({r.category})", axis=1).tolist()
    sel = st.selectbox("Pilih produk", opts)
    pid = sel.split(" · ")[0]
    d = f[f.product_id == pid][["variant_id", "variant", "price", "stock_toko", "stock_inv", "stock_store", "stock_home"]].copy()
    d["Status toko"] = d["stock_toko"].apply(lambda q: "✅ Tersedia" if q > 0 else "❌ Kosong")
    st.dataframe(d, hide_index=True, **W, column_config={
        "variant_id": "Varian ID", "variant": "Ukuran/Varian",
        "price": st.column_config.NumberColumn("Harga", format="Rp %d"),
        "stock_toko": "Stok toko (total)", "stock_inv": "Etalase (ATK)", "stock_store": "Stok toko (stock_store)",
        "stock_home": "Stok rumah (seragam)"})
    st.download_button("⬇️ Unduh katalog (CSV)",
                       f.drop(columns=["search"]).to_csv(index=False).encode(), "katalog_terfilter.csv", "text/csv")

# --------------------------------------------------------- Kualitas Data
with tabs[4]:
    st.caption("Pemeriksaan dijalankan pada seluruh data (tidak terpengaruh filter).")
    rows = []
    for name, df, scols in [("SERAGAM", ser_raw, ["stock_home", "stock_store"]),
                            ("ATK", atk_raw, ["stock_inv", "stock_store"])]:
        prefix_bad = int((~df.apply(lambda r: str(r.variant_id).startswith(str(r.product_id)), axis=1)).sum())
        rows.append({
            "Dataset": name, "Baris": len(df), "Produk unik": df.product_id.nunique(),
            "Varian unik": df.variant_id.nunique(),
            "Missing value": int(df.isna().sum().sum()),
            "variant_id duplikat": int(df.variant_id.duplicated().sum()),
            "Prefix ID tidak sesuai": prefix_bad,
            "Harga ≤ 0": int((df.price <= 0).sum()),
            "Stok negatif": int((df[scols] < 0).sum().sum()),
            "Stok non-bulat": int((df[scols] % 1 != 0).sum().sum()),
        })
    qr = pd.DataFrame(rows).set_index("Dataset")
    st.dataframe(qr.T, **W)
    issues = int(qr.drop(columns=["Baris", "Produk unik", "Varian unik"]).sum().sum())
    (st.success if issues == 0 else st.error)(
        "Semua pemeriksaan lolos." if issues == 0 else f"Ditemukan {issues} masalah data. Periksa tabel di atas.")

    st.subheader("Missing value per kolom")
    mv = pd.concat([ser_raw.isna().sum().rename("SERAGAM"), atk_raw.isna().sum().rename("ATK")], axis=1).astype("Int64")
    st.dataframe(mv, **W)

    st.subheader("Catatan untuk tim")
    st.markdown(
        "- Stok toko ATK = `stock_inv` (etalase) + `stock_store`; asumsi keduanya hitungan terpisah, bukan saling menumpuk.\n"
        "- Stok rumah (`stock_home`) hanya ada untuk seragam dan tidak dijumlahkan dengan stok toko.\n"
        "- Belum ada batas minimum stok, sehingga tidak ada status *low stock*.\n"
        "- Produk dengan nama mirip tetapi `product_id` berbeda (mis. Fox Stick Glue vs Fox Lem Putih) adalah produk berbeda.\n"
        "- Pada ATK, `variant_name` bisa berupa kode, ukuran, atau ketebalan (mis. `0.1`), bukan angka untuk dihitung.")
