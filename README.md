# York Infra BOQ & Estimate Studio

A free Streamlit web app for BOQ generation, quantity calculators, rate analysis
and branded PDF estimates — built for York Infra (Hyderabad).

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy (free)
Push this folder to GitHub, then create an app on Streamlit Community Cloud
with main file `app.py`. No API keys or paid services needed.

## Tabs
1. **BOQ Generator** — plot/floors/rooms → quantities (bricks, plaster, paint,
   flooring, concrete, steel), editable Hyderabad rates, Excel/CSV export.
2. **Calculators** — concrete mix, brickwork, plaster, paint, steel BBS.
3. **Rate Analysis** — build item rates from material + labour + overhead + profit.
4. **PDF Estimate** — branded York Infra PDF with 40/30/20/10 payment schedule.
5. **About & Help** — formulas and disclaimer.

## Tests
```bash
python tests/test_boq.py   # hand-checked numbers, PDF/Excel generation
```

Estimates are approximate — verify quantities and rates on site.
