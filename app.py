import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from forecasting import train_and_evaluate
from generate_demo_data import generate_demand_data
from ssb_client import fetch_maintenance_cost_index, to_weekly

NAVY = "#0B2545"
GOLD = "#C9A227"
LIGHT_BG = "#F5F6F8"

st.set_page_config(page_title="Materiell & Logistikk Readiness | AS North Advisory", layout="wide")

st.markdown(
    f"""
    <style>
    .stApp {{ background-color: {LIGHT_BG}; }}
    .an-header {{
        background-color: {NAVY}; padding: 1.4rem 1.8rem; border-radius: 8px;
        margin-bottom: 1.2rem; border-left: 6px solid {GOLD};
    }}
    .an-header h1 {{ color: white; margin: 0; font-size: 1.5rem; }}
    .an-header p {{ color: #C8D2E0; margin: 0.3rem 0 0 0; font-size: 0.9rem; }}
    .an-kpi {{
        background: white; border-radius: 8px; padding: 1rem; border-top: 3px solid {GOLD};
        box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    }}
    .an-badge-live {{ background:#1E7A46; color:white; padding:2px 10px; border-radius:12px; font-size:0.75rem; }}
    .an-badge-demo {{ background:#9C6B00; color:white; padding:2px 10px; border-radius:12px; font-size:0.75rem; }}
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="an-header">
        <h1>Materiell &amp; Logistikk Readiness Dashboard</h1>
        <p>AS North Advisory &nbsp;|&nbsp; ERP/SAP-basert etterspørselsprognose med ekstern markedskontekst fra SSB</p>
    </div>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_demand_data():
    return generate_demand_data()


@st.cache_data(ttl=3600)
def load_ssb_data():
    return fetch_maintenance_cost_index()


@st.cache_data
def run_model(_df, _ssb_weekly):
    return train_and_evaluate(_df, _ssb_weekly)


demand_df = load_demand_data()
ssb_result = load_ssb_data()
ssb_weekly = to_weekly(ssb_result["df"])
model_result = run_model(demand_df, ssb_weekly)

# ---------- Sidebar ----------
st.sidebar.header("Filter")
locations = st.sidebar.multiselect(
    "Lokasjon", options=sorted(demand_df["location"].unique()), default=sorted(demand_df["location"].unique())
)
components = st.sidebar.multiselect(
    "Komponent", options=sorted(demand_df["component_name"].unique()), default=sorted(demand_df["component_name"].unique())
)

filtered = demand_df[demand_df["location"].isin(locations) & demand_df["component_name"].isin(components)]

st.sidebar.markdown("---")
badge = "🟢 Live SSB-data" if ssb_result["is_live"] else "🟡 Demo-data (fallback)"
st.sidebar.caption(f"SSB-kilde: {badge}")
st.sidebar.caption(f"Kategori: {ssb_result['label']}")
st.sidebar.markdown("---")
st.sidebar.caption(
    "⚠️ All driftsdata (etterspørsel, lokasjon, komponenter) er syntetiske "
    "demo-data generert for portefølje-formål. Ingen reelle data fra "
    "Forsvaret eller andre arbeidsgivere er brukt. Prisindeksen er hentet "
    "fra offentlig SSB-statistikk (CC BY 4.0)."
)

tab1, tab2, tab3, tab4 = st.tabs(
    ["📊 Oversikt", "📈 Etterspørselsprognose", "🌍 Markedskontekst (SSB)", "🔍 Datakvalitet"]
)

# ---------- TAB 1: Oversikt ----------
with tab1:
    c1, c2, c3, c4 = st.columns(4)
    total_demand = int(filtered["weekly_demand"].sum(skipna=True))
    avg_lead = filtered["lead_time_weeks"].mean()
    n_locations = filtered["location"].nunique()
    n_skus = filtered["sku_id"].nunique()

    for col, label, val in zip(
        [c1, c2, c3, c4],
        ["Total etterspørsel (3 år)", "Snitt ledetid", "Lokasjoner", "Komponenttyper"],
        [f"{total_demand:,}".replace(",", " "), f"{avg_lead:.1f} uker", n_locations, n_skus],
    ):
        col.markdown(f'<div class="an-kpi"><div style="color:#888;font-size:0.8rem">{label}</div>'
                      f'<div style="font-size:1.6rem;font-weight:700;color={NAVY!r}">{val}</div></div>',
                      unsafe_allow_html=True)

    st.markdown("####")
    weekly_total = filtered.groupby("date", as_index=False)["weekly_demand"].sum()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=weekly_total["date"], y=weekly_total["weekly_demand"],
                              line=dict(color=NAVY, width=2), name="Ukentlig etterspørsel"))
    fig.update_layout(title="Total ukentlig etterspørsel — valgte lokasjoner/komponenter",
                       plot_bgcolor="white", height=380, margin=dict(t=50))
    st.plotly_chart(fig, use_container_width=True)

    by_loc = filtered.groupby("location", as_index=False)["weekly_demand"].sum().sort_values("weekly_demand")
    fig2 = go.Figure(go.Bar(x=by_loc["weekly_demand"], y=by_loc["location"], orientation="h",
                             marker_color=GOLD))
    fig2.update_layout(title="Etterspørsel per lokasjon", plot_bgcolor="white", height=300, margin=dict(t=50))
    st.plotly_chart(fig2, use_container_width=True)

# ---------- TAB 2: Prognose ----------
with tab2:
    st.metric("Modellnøyaktighet (MAPE, holdout 12 uker)", f"{model_result['mape']*100:.1f} %")
    st.caption(
        "Random Forest med lag-features, rullerende gjennomsnitt, sesongvariabler "
        "og SSB-prisindeks for vedlikehold/reparasjon som ekstern variabel."
    )

    test_res = model_result["test_results"]
    fig3 = go.Figure()
    fig3.add_trace(go.Scatter(x=test_res["date"], y=test_res["weekly_demand"],
                               name="Faktisk", line=dict(color=NAVY, width=2)))
    fig3.add_trace(go.Scatter(x=test_res["date"], y=test_res["predicted"],
                               name="Prognose", line=dict(color=GOLD, width=2, dash="dash")))
    fig3.update_layout(title="Faktisk vs. prognostisert etterspørsel (test-periode)",
                        plot_bgcolor="white", height=380, margin=dict(t=50))
    st.plotly_chart(fig3, use_container_width=True)

    st.markdown("**Viktigste forklaringsvariabler (feature importance)**")
    imp = model_result["importances"].head(10).sort_values()
    fig4 = go.Figure(go.Bar(x=imp.values, y=imp.index, orientation="h", marker_color=NAVY))
    fig4.update_layout(plot_bgcolor="white", height=350, margin=dict(t=10))
    st.plotly_chart(fig4, use_container_width=True)

    if "ssb_maintenance_index" in model_result["importances"].index:
        rank = list(model_result["importances"].index).index("ssb_maintenance_index") + 1
        st.info(
            f"SSB-prisindeksen for vedlikehold/reparasjon rangerer som **#{rank} av "
            f"{len(model_result['importances'])}** forklaringsvariabler i modellen — "
            "et eksternt, offentlig datapunkt brukt sammen med interne etterspørselsmønstre."
        )

# ---------- TAB 3: Markedskontekst ----------
with tab3:
    badge_html = (
        '<span class="an-badge-live">LIVE FRA SSB</span>' if ssb_result["is_live"]
        else '<span class="an-badge-demo">DEMO-FALLBACK (ingen nettverkstilgang i dette miljøet)</span>'
    )
    st.markdown(f"**Kilde:** Statistisk sentralbyrå (SSB), tabell 12538 &nbsp; {badge_html}", unsafe_allow_html=True)
    st.caption(f"Kategori vist: {ssb_result['label']} · Basisperiode 4. kvartal 2021 = 100")

    fig5 = go.Figure()
    fig5.add_trace(go.Scatter(x=ssb_result["df"]["date"], y=ssb_result["df"]["index_value"],
                               line=dict(color=NAVY, width=3), name="Kostnadsindeks"))
    fig5.update_layout(title="Kostnadsindeks — vedlikehold/reparasjon, transport (SSB)",
                        plot_bgcolor="white", height=400, margin=dict(t=50))
    st.plotly_chart(fig5, use_container_width=True)

    st.markdown(
        """
        **Hvorfor dette er relevant for materiellforvaltning:**
        En stigende kostnadsindeks for vedlikehold/reparasjon signaliserer økt press på
        delelagre og kortere levetid før utskifting — nyttig som ledende indikator når
        man planlegger innkjøp og kapasitet på tvers av flere lokasjoner.

        API: `https://data.ssb.no/api/v0/no/table/12538` — åpent, gratis, CC BY 4.0.
        """
    )

# ---------- TAB 4: Datakvalitet ----------
with tab4:
    st.caption("Tilsvarende sjekker som AS North Advisorys ERP Assessment Agent, kjørt på dette datasettet.")
    total_rows = len(demand_df)
    missing = demand_df["weekly_demand"].isna().sum()
    dupes = demand_df.duplicated(subset=["date", "location", "sku_id"]).sum()
    completeness = 100 * (1 - missing / total_rows)

    c1, c2, c3 = st.columns(3)
    c1.metric("Rader totalt", f"{total_rows:,}".replace(",", " "))
    c2.metric("Manglende verdier", missing, delta=f"-{missing}", delta_color="inverse")
    c3.metric("Duplikater (dato+lokasjon+SKU)", dupes, delta=f"-{dupes}", delta_color="inverse")

    st.progress(completeness / 100, text=f"Datakvalitet/kompletthet: {completeness:.1f} %")

    st.markdown("**Rader med manglende verdier (utdrag):**")
    st.dataframe(demand_df[demand_df["weekly_demand"].isna()].head(10), use_container_width=True)

    st.markdown("**Duplikatrader (utdrag):**")
    dup_mask = demand_df.duplicated(subset=["date", "location", "sku_id"], keep=False)
    st.dataframe(demand_df[dup_mask].sort_values(["date", "location", "sku_id"]).head(10), use_container_width=True)

st.markdown("---")
st.caption(
    "Prototype bygget av AS North Advisory (asnorth.no) — demonstrasjon av SAP/ERP-basert "
    "materiellanalyse kombinert med eksterne offentlige datakilder. Ikke et offisielt produkt "
    "knyttet til Forsvaret."
)
