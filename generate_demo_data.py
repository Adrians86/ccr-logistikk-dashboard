"""
Genererer syntetiske ukentlige etterspørselsdata for CIS-relaterte
materiellkomponenter på tre lokasjoner (Kolsås, Reitan, Eggemoen).

VIKTIG: Alle tall her er syntetiske demo-data. Ingen reelle data fra
Forsvaret, Cyberforsvaret eller andre arbeidsgivere er brukt.
"""

import numpy as np
import pandas as pd

LOCATIONS = ["Kolsås", "Reitan", "Eggemoen"]

COMPONENTS = [
    {"sku_id": "RAD-2201", "name": "Radioenhet (VHF/UHF)", "base_demand": 14, "lead_time_weeks": 6},
    {"sku_id": "SAT-1140", "name": "Satellittterminal", "base_demand": 5, "lead_time_weeks": 10},
    {"sku_id": "FIB-3305", "name": "Fiberkonverter", "base_demand": 22, "lead_time_weeks": 3},
    {"sku_id": "RDL-4420", "name": "Radiolinje-node", "base_demand": 9, "lead_time_weeks": 8},
]

N_WEEKS = 156  # 3 år historikk


def generate_demand_data(seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.date_range(end=pd.Timestamp.today().normalize(), periods=N_WEEKS, freq="W-MON")
    n = len(dates)

    rows = []
    for loc_idx, loc in enumerate(LOCATIONS):
        loc_factor = [1.0, 0.7, 0.55][loc_idx]  # Kolsås størst, deretter Reitan, Eggemoen
        for comp in COMPONENTS:
            trend = np.linspace(0, rng.uniform(-0.15, 0.35), n)
            season = 1 + 0.18 * np.sin(2 * np.pi * (dates.isocalendar().week.values / 52))
            noise = rng.normal(0, 0.12, n)
            demand = comp["base_demand"] * loc_factor * season * (1 + trend) * (1 + noise)
            demand = np.clip(np.round(demand), 0, None).astype(int)

            for d, val in zip(dates, demand):
                rows.append(
                    {
                        "date": d,
                        "location": loc,
                        "sku_id": comp["sku_id"],
                        "component_name": comp["name"],
                        "weekly_demand": int(val),
                        "lead_time_weeks": comp["lead_time_weeks"],
                    }
                )

    df = pd.DataFrame(rows)

    # Injiser noen realistiske datakvalitetsproblemer (for Datakvalitet-fanen)
    dq_rng = np.random.default_rng(seed + 1)
    missing_idx = dq_rng.choice(df.index, size=int(0.015 * len(df)), replace=False)
    df.loc[missing_idx, "weekly_demand"] = np.nan

    dup_rows = df.sample(n=8, random_state=seed).copy()
    df = pd.concat([df, dup_rows], ignore_index=True)

    return df


if __name__ == "__main__":
    data = generate_demand_data()
    data.to_csv("demo_demand_data.csv", index=False)
    print(f"Generert {len(data)} rader, {data['date'].min()} – {data['date'].max()}")
