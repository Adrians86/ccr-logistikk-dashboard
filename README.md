# Materiell & Logistikk Readiness Dashboard
### AS North Advisory — prototyp pod aplikację (Seksjonssjef Logistikk, Forsvaret/CCR)

## Co to jest

Prototyp narzędzia łączącego:
1. **Etterspørselsprognoza** (Random Forest, jak istniejący Moduł B) na syntetycznych
   danych komponentów CIS (radio, satelita, fiber, radiolinje) na 3 lokalizacjach:
   Kolsås, Reitan, Eggemoen — zgodnie ze strukturą z ogłoszenia.
2. **Żywą zewnętrzną zmienną z SSB** (Statistisk sentralbyrå) — indeks kosztów
   vedlikehold/reparasjon (tabela 12538, API: `https://data.ssb.no/api/v0/no/table/12538`)
   jako feature wejściowy do modelu prognostycznego.
3. **Warstwę jakości danych** (jak ERP Assessment Agent) — kompletność, duplikaty.

## WAŻNE — co jest prawdziwe, a co syntetyczne

- ✅ **Prawdziwe**: indeks kosztów z SSB (jeśli środowisko ma dostęp do internetu —
  aplikacja sama spróbuje pobrać dane na żywo; jeśli nie, użyje jasno oznaczonej
  serii zastępczej "DEMO-FALLBACK").
- ❌ **Syntetyczne**: wszystkie dane o etterspørsel/zapasach/lokalizacjach.
  **Żadne realne dane Forsvaret, Danfoss ani innego pracodawcy nie są użyte.**
  To jest jawnie zaznaczone w aplikacji (sidebar + stopka).

## Uruchomienie lokalnie

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Wdrożenie (Streamlit Community Cloud — darmowe)

1. Wrzuć ten folder do repo na GitHubie (np. `ccr-logistikk-dashboard`)
2. Wejdź na share.streamlit.io → "New app" → wskaż repo, branch, plik `app.py`
3. Deploy — w środowisku Streamlit Cloud SSB API będzie dostępne na żywo
   (sandbox, w którym budowałem prototyp, ma ograniczoną sieć — stąd fallback)
4. Link wdrożenia możesz dodać do CV / listu motywacyjnego jako portfolio piece

## Pliki

- `app.py` — dashboard Streamlit (4 zakładki: Oversikt, Prognoza, Markedskontekst SSB, Datakvalitet)
- `forecasting.py` — silnik Random Forest (lag features, sezonowość, SSB jako zmienna zewnętrzna)
- `generate_demo_data.py` — generator syntetycznych danych demo
- `ssb_client.py` — klient SSB PxWebApi z automatycznym fallbackiem
- `requirements.txt`

## Jak to wzmacnia aplikację

Ogłoszenie wymienia: SAP, materielldataforvaltning, fagledelse, koordynację na
wielu lokalizacjach. Ten prototyp pokazuje konkretnie:
- praktyczną znajomość logiki ERP/materiałowej (Twoje 19 lat w SAP MM/PM)
- umiejętność budowania narzędzi analitycznych (Data Science, Random Forest)
- integrację z zewnętrznymi, oficjalnymi źródłami danych (SSB)
- świadomość jakości danych i raportowania — kluczowe dla roli zarządzania sekcją
