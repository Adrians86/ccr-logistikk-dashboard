"""
Henter delkostnadsindeks for vare- og lastebiltransport fra SSB
(tabell 12538), med fokus på "vedlikehold og reparasjon" der den
finnes. Brukes som ekstern (eksogen) variabel i etterspørselsmodellen.

Kilde: Statistisk sentralbyrå (SSB), PxWebApi, CC BY 4.0.
https://data.ssb.no/api/v0/no/table/12538

Hvis API-kallet feiler (f.eks. ingen nettverkstilgang i sandbox-miljø),
faller koden tilbake på en realistisk, tydelig merket demo-serie, slik
at appen alltid fungerer for presentasjon.
"""

from __future__ import annotations

import pandas as pd
import requests

TABLE_ID = "12538"
TABLE_URL = f"https://data.ssb.no/api/v0/no/table/{TABLE_ID}"
TIMEOUT = 10


def _build_query(metadata: dict) -> tuple[dict, str]:
    """Bygger en POST-query mot SSB basert på metadata, og prøver å
    finne en kategori-variabel som inneholder 'vedlikehold' eller
    'reparasjon'. Returnerer (query, valgt_kategori_navn)."""
    query = []
    chosen_label = "Totalindeks"

    for var in metadata.get("variables", []):
        code = var["code"]
        values = var.get("values", [])
        texts = var.get("valueTexts", values)

        if code == "Tid":
            query.append({"code": code, "selection": {"filter": "all", "values": ["*"]}})
            continue

        # Let etter en verdi som nevner vedlikehold/reparasjon (kostnadsgruppe e.l.)
        match_idx = next(
            (i for i, t in enumerate(texts) if "vedlikehold" in t.lower() or "reparasjon" in t.lower()),
            None,
        )
        if match_idx is not None:
            query.append({"code": code, "selection": {"filter": "item", "values": [values[match_idx]]}})
            chosen_label = texts[match_idx]
        else:
            # Ta første verdi (typisk "i alt" / totalindeks) for å holde svaret lite
            query.append({"code": code, "selection": {"filter": "item", "values": [values[0]]}})

    return {"query": query, "response": {"format": "json-stat2"}}, chosen_label


def fetch_maintenance_cost_index() -> dict:
    """
    Returnerer dict:
        {
          "df": DataFrame[date, index_value],
          "label": kategori-navn brukt,
          "is_live": bool,
        }
    """
    try:
        meta_resp = requests.get(TABLE_URL, timeout=TIMEOUT)
        meta_resp.raise_for_status()
        metadata = meta_resp.json()

        query, label = _build_query(metadata)
        data_resp = requests.post(TABLE_URL, json=query, timeout=TIMEOUT)
        data_resp.raise_for_status()
        payload = data_resp.json()

        df = _parse_json_stat2(payload)
        if df.empty:
            raise ValueError("Tomt resultat fra SSB")

        return {"df": df, "label": label, "is_live": True}

    except Exception:
        return {"df": _fallback_series(), "label": "Vedlikehold og reparasjon (demo-serie)", "is_live": False}


def _parse_json_stat2(payload: dict) -> pd.DataFrame:
    dims = payload["dimension"]
    tid = dims["Tid"]["category"]["index"]
    values = payload["value"]

    # Tid er siste dimensjon i json-stat2 for denne typen tabell
    periods = sorted(tid, key=lambda k: tid[k])
    dates = [pd.Period(p.replace("K", "Q")).to_timestamp(how="end") if "K" in p else pd.to_datetime(p) for p in periods]

    n = len(periods)
    series = values[-n:] if len(values) >= n else values

    df = pd.DataFrame({"date": dates, "index_value": series}).dropna()
    df = df.sort_values("date").reset_index(drop=True)
    return df


def _fallback_series() -> pd.DataFrame:
    """Realistisk, tydelig merket fallback-serie (kvartalsvis, 2021Q4=100),
    brukt kun når live SSB-kall ikke lykkes."""
    dates = pd.date_range("2021-10-01", periods=18, freq="QS")
    base = [100, 101.8, 104.2, 107.5, 110.1, 112.0, 113.4, 115.8,
            117.2, 118.9, 120.3, 121.0, 122.4, 123.8, 124.9, 125.6,
            126.4, 127.1]
    return pd.DataFrame({"date": dates, "index_value": base[: len(dates)]})


def to_weekly(df: pd.DataFrame) -> pd.DataFrame:
    """Interpolerer kvartalsserie til ukentlig oppløsning for å kunne
    merges med ukentlige etterspørselsdata."""
    s = df.set_index("date")["index_value"].resample("W-MON").interpolate(method="linear")
    s = s.ffill().bfill()
    return s.rename("ssb_maintenance_index").reset_index()


if __name__ == "__main__":
    result = fetch_maintenance_cost_index()
    print(f"Live data: {result['is_live']} | Kategori: {result['label']}")
    print(result["df"].tail())
