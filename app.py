"""
app.py — York Infra BOQ & Estimate Studio (Streamlit).

Run:  streamlit run app.py
Tabs: BOQ Generator | Calculators | Rate Analysis | PDF Estimate | About & Help
All calculations live in boq_engine.py; PDF building in pdf_estimate.py.
"""

import io
from datetime import date

import pandas as pd
import streamlit as st

import boq_engine as eng
from pdf_estimate import build_estimate_pdf

st.set_page_config(page_title="York Infra BOQ & Estimate Studio",
                   page_icon="🏗️", layout="wide")

# --- Cream + serif professional theme (same family as his other tools) -------
st.markdown("""
<style>
  .stApp { background-color: #F7F3EC; }
  h1, h2, h3 { font-family: Georgia, 'Times New Roman', serif; color: #1A1A1A; }
  .block-container { padding-top: 1.2rem; }
  section[data-testid="stSidebar"] { background-color: #1A1A1A; }
  section[data-testid="stSidebar"] * { color: #F5EFE6 !important; }
  div[data-testid="stMetric"] { background: #FFFFFF; border: 1px solid #E5DDCF;
    border-top: 3px solid #FF7A00; border-radius: 8px; padding: 10px; }
  .stButton > button, .stDownloadButton > button {
    background-color: #FF7A00; color: #FFFFFF; border: none; border-radius: 6px; }
  .formula { color: #6B6459; font-size: 0.85rem; font-style: italic; }
</style>
""", unsafe_allow_html=True)


def formula_note(text):
    st.markdown(f'<div class="formula">Formula: {text}</div>', unsafe_allow_html=True)


def to_excel_bytes(df, sheet_name="BOQ"):
    """pandas DataFrame -> .xlsx bytes (openpyxl)."""
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name=sheet_name, index=False)
    return buffer.getvalue()


def default_rooms():
    return [
        {"name": "Living Room", "length_ft": 12.0, "width_ft": 10.0,
         "doors": 1, "door_w_ft": 3.0, "door_h_ft": 7.0,
         "windows": 2, "win_w_ft": 4.0, "win_h_ft": 4.0},
        {"name": "Bedroom", "length_ft": 11.0, "width_ft": 10.0,
         "doors": 1, "door_w_ft": 3.0, "door_h_ft": 7.0,
         "windows": 1, "win_w_ft": 4.0, "win_h_ft": 4.0},
        {"name": "Kitchen", "length_ft": 9.0, "width_ft": 7.0,
         "doors": 1, "door_w_ft": 2.5, "door_h_ft": 7.0,
         "windows": 1, "win_w_ft": 3.0, "win_h_ft": 4.0},
        {"name": "Toilet", "length_ft": 6.0, "width_ft": 4.0,
         "doors": 1, "door_w_ft": 2.5, "door_h_ft": 7.0,
         "windows": 1, "win_w_ft": 2.0, "win_h_ft": 2.0},
    ]


if "rooms" not in st.session_state:
    st.session_state.rooms = default_rooms()
if "rates" not in st.session_state:
    st.session_state.rates = [list(r) for r in eng.DEFAULT_RATES]
if "estimate_items" not in st.session_state:
    st.session_state.estimate_items = []

# --- Sidebar navigation -------------------------------------------------------
st.sidebar.title("🏗️ York Infra")
st.sidebar.caption("BOQ & Estimate Studio")
page = st.sidebar.radio(
    "Navigate",
    ["BOQ Generator", "Calculators", "Rate Analysis", "PDF Estimate", "About & Help"],
)
st.sidebar.markdown("---")
st.sidebar.caption("Estimates are approximate — verify quantities and rates on site.")

# ============================================================================
# PAGE 1 — BOQ GENERATOR
# ============================================================================
if page == "BOQ Generator":
    st.title("BOQ Generator")
    st.write("Enter the building and rooms. Quantities, rates and totals update live.")

    col1, col2, col3 = st.columns(3)
    with col1:
        project_name = st.text_input("Project name", value="G+1 Residence")
        plot_l = st.number_input("Plot / building length (ft)", min_value=0.0, value=40.0, step=0.5)
        plot_w = st.number_input("Plot / building width (ft)", min_value=0.0, value=30.0, step=0.5)
    with col2:
        floors_label = st.selectbox("Floors", ["G", "G+1", "G+2", "G+3", "G+4", "G+5"], index=1)
        floors = {"G": 1, "G+1": 2, "G+2": 3, "G+3": 4, "G+4": 5, "G+5": 6}[floors_label]
        floor_height = st.number_input("Floor height (ft)", min_value=0.0, value=10.5, step=0.5)
        wall_thickness = st.selectbox("Wall thickness", [9.0, 4.5], index=0,
                                      format_func=lambda v: f'{v:g}"')
    with col3:
        slab_thickness = st.number_input("Slab thickness (inches)", min_value=0.0, value=5.0, step=0.5)
        grade = st.selectbox("Concrete grade", ["M15", "M20", "M25"], index=1)
        brick_wastage = st.number_input("Brick wastage %", min_value=0.0, value=5.0, step=0.5)

    with st.expander("Steel factors (kg per cum) — editable"):
        sf = {}
        c1, c2, c3, c4 = st.columns(4)
        sf["slab"] = c1.number_input("Slab", value=75.0, min_value=0.0)
        sf["beam"] = c2.number_input("Beam", value=100.0, min_value=0.0)
        sf["column"] = c3.number_input("Column", value=125.0, min_value=0.0)
        sf["footing"] = c4.number_input("Footing", value=75.0, min_value=0.0)

    st.subheader("Rooms (per floor — repeat on every floor)")
    rooms_df = pd.DataFrame(st.session_state.rooms)
    edited = st.data_editor(
        rooms_df, num_rows="dynamic", use_container_width=True,
        column_config={
            "name": st.column_config.TextColumn("Room"),
            "length_ft": st.column_config.NumberColumn("Length (ft)", min_value=0.0),
            "width_ft": st.column_config.NumberColumn("Width (ft)", min_value=0.0),
            "doors": st.column_config.NumberColumn("Doors", min_value=0, step=1),
            "door_w_ft": st.column_config.NumberColumn("Door W (ft)", min_value=0.0),
            "door_h_ft": st.column_config.NumberColumn("Door H (ft)", min_value=0.0),
            "windows": st.column_config.NumberColumn("Windows", min_value=0, step=1),
            "win_w_ft": st.column_config.NumberColumn("Win W (ft)", min_value=0.0),
            "win_h_ft": st.column_config.NumberColumn("Win H (ft)", min_value=0.0),
        },
        key="rooms_editor",
    )
    rooms = edited.fillna(0).to_dict("records")
    st.session_state.rooms = rooms

    if plot_l <= 0 or plot_w <= 0 or not rooms:
        st.warning("Please enter plot size and at least one room to see quantities.")
        st.stop()

    q = eng.compute_boq(plot_l, plot_w, floors, floor_height, wall_thickness, rooms,
                        slab_thickness_in=slab_thickness, concrete_grade=grade,
                        steel_factors=sf, brick_wastage_pct=brick_wastage)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Carpet area", f"{eng.indian_format(q['carpet_sqft'], 1)} sq.ft")
    m2.metric("Built-up area", f"{eng.indian_format(q['built_up_sqft'], 1)} sq.ft")
    m3.metric("Bricks", eng.indian_format(q["bricks"]))
    m4.metric("Steel", f"{eng.indian_format(q['steel_kg'], 1)} kg")

    qty_rows = [
        ("Carpet area", q["carpet_sqft"], "sq.ft", "Σ room L×W × floors"),
        ("Built-up area", q["built_up_sqft"], "sq.ft", "plot L×W × floors"),
        ("Brickwork", q["brickwork_cum"], "cum", "net wall area × thickness ÷ 35.3147"),
        ("Bricks (with wastage)", q["bricks"], "nos", "wall vol ÷ brick+mortar vol (0.081 cft)"),
        ("Brickwork cement", q["brick_cement_bags"], "bags", "mortar 1:6, dry ×1.30"),
        ("Brickwork sand", q["brick_sand_cft"], "cft", "mortar 1:6"),
        ("Plaster", q["plaster_sqm"], "sq.m", "2 × net wall area (both faces)"),
        ("Plaster cement", q["plaster_cement_bags"], "bags", "area × 12mm × 1.30, 1:6"),
        ("Paint", q["paint_sqm"], "sq.m", "plaster area (edit in estimate if needed)"),
        ("Flooring", q["flooring_sqft"], "sq.ft", "carpet area"),
        ("Flooring order (+7%)", q["flooring_order_sqft"], "sq.ft", "flooring × 1.07"),
        ("Skirting", q["skirting_rft"], "rft", "room perimeters − door widths"),
        ("Concrete (slab+beam+col+footing)", q["total_concrete_cum"], "cum",
         "slab vol × (1 + 0.25 + 0.15 + 0.20)"),
        ("Concrete cement", q["concrete_cement_bags"], "bags", f"{grade} mix, dry vol ×1.54"),
        ("Concrete sand", q["concrete_sand_cft"], "cft", f"{grade} mix proportions"),
        ("Concrete aggregate", q["concrete_aggregate_cft"], "cft", f"{grade} mix proportions"),
        ("Steel", q["steel_kg"], "kg", "Σ element vol × kg/cum factor"),
    ]
    qty_df = pd.DataFrame(qty_rows, columns=["Item", "Quantity", "Unit", "Formula"])
    qty_df["Quantity"] = qty_df["Quantity"].round(2)
    st.subheader("Quantities")
    st.dataframe(qty_df, use_container_width=True, hide_index=True)

    st.subheader("Rates & Amounts (Hyderabad defaults — edit freely)")
    rates_df = pd.DataFrame(st.session_state.rates, columns=["Item", "Unit", "Rate (Rs.)"])
    rates_edited = st.data_editor(rates_df, num_rows="dynamic", use_container_width=True,
                                  key="rates_editor")
    st.session_state.rates = rates_edited.fillna(0).values.tolist()

    # Map quantities onto rate items for amounts
    qty_map = {
        "Brickwork (with mortar)": q["brickwork_cum"],
        "Plaster (12 mm)": q["plaster_sqm"],
        "Paint (2 coats)": q["paint_sqm"],
        "Flooring (tiles, incl. laying)": q["flooring_order_sqft"],
        "Skirting": q["skirting_rft"],
        "RCC Concrete (incl. shuttering)": q["total_concrete_cum"],
        "Steel (incl. cutting & fixing)": q["steel_kg"],
        "Cement (material only)": q["brick_cement_bags"] + q["plaster_cement_bags"]
                                  + q["concrete_cement_bags"],
    }
    amount_rows = []
    grand_total = 0.0
    for item, unit, rate in st.session_state.rates:
        qty = float(qty_map.get(item, 0.0))
        amount = qty * float(rate or 0)
        grand_total += amount
        amount_rows.append({"Item": item, "Qty": round(qty, 2), "Unit": unit,
                            "Rate (Rs.)": rate, "Amount (Rs.)": round(amount, 2)})
    amount_df = pd.DataFrame(amount_rows)
    st.dataframe(amount_df, use_container_width=True, hide_index=True)
    st.success(f"**Grand Total: {eng.rupees(grand_total, 2)}** "
               f"(Rupees {eng.amount_in_words(grand_total)} Only)")

    if st.button("➡️ Send these items to PDF Estimate"):
        st.session_state.estimate_items = [
            {"item": r["Item"], "qty": r["Qty"], "unit": r["Unit"], "rate": r["Rate (Rs.)"]}
            for r in amount_rows if r["Qty"] > 0
        ]
        st.session_state.estimate_project = project_name
        st.success("Sent! Open the PDF Estimate tab.")

    d1, d2 = st.columns(2)
    d1.download_button("⬇️ Download BOQ Excel", to_excel_bytes(amount_df, "BOQ"),
                       file_name="york-infra-boq.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    d2.download_button("⬇️ Download BOQ CSV", amount_df.to_csv(index=False).encode(),
                       file_name="york-infra-boq.csv", mime="text/csv")

# ============================================================================
# PAGE 2 — CALCULATORS
# ============================================================================
elif page == "Calculators":
    st.title("Calculators")
    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        ["Concrete Mix", "Brickwork", "Plaster", "Paint", "Steel BBS"])

    with tab1:
        st.subheader("Concrete Mix Calculator")
        c1, c2, c3 = st.columns(3)
        grade = c1.selectbox("Grade", ["M15", "M20", "M25"], index=1, key="cc_grade")
        vol = c2.number_input("Concrete volume (cum)", min_value=0.0, value=1.0, step=0.1)
        wc = c3.number_input("Water-cement ratio", min_value=0.3, max_value=0.8,
                             value=0.50, step=0.05)
        r = eng.concrete_quantities(grade, vol, wc)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Cement", f"{r['cement_bags']:.2f} bags")
        m2.metric("Sand", f"{r['sand_cft']:.1f} cft")
        m3.metric("Aggregate", f"{r['aggregate_cft']:.1f} cft")
        m4.metric("Water", f"{r['water_litres']:.0f} litres")
        mix = eng.CONCRETE_GRADES[grade]
        formula_note(f"Dry volume = {vol:g} × 1.54 = {r['dry_volume_cum']:.2f} cum; "
                     f"mix {mix[0]}:{mix[1]}:{mix[2]}; cement kg = dry × {mix[0]}/{sum(mix)} × 1440; "
                     f"bags = kg ÷ 50; water = cement kg × {wc:g}.")

    with tab2:
        st.subheader("Brickwork Calculator")
        c1, c2, c3, c4 = st.columns(4)
        length = c1.number_input("Wall length (ft)", min_value=0.0, value=10.0)
        height = c2.number_input("Wall height (ft)", min_value=0.0, value=10.0)
        thick = c3.selectbox("Thickness", [9.0, 4.5], format_func=lambda v: f'{v:g}"')
        wastage = c4.number_input("Wastage %", min_value=0.0, value=5.0)
        wall_cft = length * height * (thick / 12.0)
        r = eng.brickwork_quantities(wall_cft, wastage_pct=wastage)
        m1, m2, m3 = st.columns(3)
        m1.metric("Bricks", eng.indian_format(r["bricks"]))
        m2.metric("Cement", f"{r['cement_bags']:.2f} bags")
        m3.metric("Sand", f"{r['sand_cft']:.1f} cft")
        formula_note(f"Wall volume = {length:g} × {height:g} × {thick / 12:.2f} = {wall_cft:.1f} cft; "
                     f"brick+mortar = {eng.brick_volume_with_mortar_cft():.4f} cft; "
                     f"bricks = volume ÷ brick volume × (1 + {wastage:g}%); mortar 1:6.")

    with tab3:
        st.subheader("Plaster Calculator")
        c1, c2, c3 = st.columns(3)
        area = c1.number_input("Plaster area (sq.m)", min_value=0.0, value=100.0)
        thick_mm = c2.selectbox("Thickness (mm)", [12.0, 20.0])
        ratio_label = c3.selectbox("Mortar ratio", ["1:6", "1:4"])
        ratio = (1, 6) if ratio_label == "1:6" else (1, 4)
        r = eng.plaster_quantities(area, thick_mm, ratio)
        m1, m2 = st.columns(2)
        m1.metric("Cement", f"{r['cement_bags']:.2f} bags")
        m2.metric("Sand", f"{r['sand_cft']:.1f} cft")
        formula_note(f"Wet volume = {area:g} × {thick_mm / 1000:.3f} = {r['wet_volume_cum']:.2f} cum; "
                     f"dry × 1.30; split {ratio_label}; cement 1440 kg/cum, 50 kg bags.")

    with tab4:
        st.subheader("Paint Calculator")
        c1, c2, c3 = st.columns(3)
        area = c1.number_input("Paint area (sq.m)", min_value=0.0, value=100.0)
        coats = c2.number_input("Coats", min_value=1, value=2, step=1)
        coverage = c3.number_input("Coverage (sq.m / litre / coat)",
                                   min_value=1.0, value=10.0, step=0.5)
        litres = eng.paint_litres(area, coats, coverage)
        st.metric("Paint required", f"{litres:.1f} litres")
        formula_note(f"Litres = {area:g} × {coats:g} ÷ {coverage:g}.")

    with tab5:
        st.subheader("Steel BBS (Bar Bending Schedule)")
        if "bbs_rows" not in st.session_state:
            st.session_state.bbs_rows = [
                {"Bar dia (mm)": 12.0, "Length (m)": 10.0, "Quantity": 4},
                {"Bar dia (mm)": 8.0, "Length (m)": 6.0, "Quantity": 20},
            ]
        bbs_df = pd.DataFrame(st.session_state.bbs_rows)
        bbs_edited = st.data_editor(bbs_df, num_rows="dynamic", use_container_width=True,
                                    key="bbs_editor")
        st.session_state.bbs_rows = bbs_edited.fillna(0).to_dict("records")
        weights = []
        for row in st.session_state.bbs_rows:
            w = eng.steel_weight_kg(float(row.get("Bar dia (mm)", 0) or 0),
                                    float(row.get("Length (m)", 0) or 0),
                                    int(row.get("Quantity", 0) or 0))
            weights.append(round(w, 2))
        out = bbs_edited.copy()
        out["Weight (kg)"] = weights
        st.dataframe(out, use_container_width=True, hide_index=True)
        st.success(f"**Total steel: {eng.indian_format(sum(weights), 2)} kg**")
        formula_note("Weight per metre = d² ÷ 162 (d in mm); total = kg/m × length × quantity.")
        st.download_button("⬇️ Download BBS CSV", out.to_csv(index=False).encode(),
                           file_name="steel-bbs.csv", mime="text/csv")

# ============================================================================
# PAGE 3 — RATE ANALYSIS
# ============================================================================
elif page == "Rate Analysis":
    st.title("Rate Analysis")
    st.write("Build any item's rate from material + labour, then add overhead and profit.")

    PRESETS = {
        "Brickwork (per cum)": {
            "unit": "cum",
            "material": [("Bricks", 500, "nos", 9.0), ("Cement", 1.1, "bag", 420.0),
                         ("Sand", 9.0, "cft", 60.0)],
            "labour": [("Mason", 1.0, "day", 900.0), ("Helper", 1.5, "day", 600.0)],
        },
        "Plaster 12mm (per sq.m)": {
            "unit": "sq.m",
            "material": [("Cement", 0.09, "bag", 420.0), ("Sand", 0.55, "cft", 60.0)],
            "labour": [("Mason", 0.12, "day", 900.0), ("Helper", 0.12, "day", 600.0)],
        },
        "Concrete M20 (per cum)": {
            "unit": "cum",
            "material": [("Cement", 8.06, "bag", 420.0), ("Sand", 15.4, "cft", 60.0),
                         ("Aggregate", 30.8, "cft", 75.0)],
            "labour": [("Mason", 1.0, "day", 900.0), ("Helper", 3.0, "day", 600.0),
                       ("Mixer & vibrator", 1.0, "day", 1500.0)],
        },
    }
    if "ra_saved" not in st.session_state:
        st.session_state.ra_saved = {}

    choice = st.selectbox("Start from", list(PRESETS.keys()) + ["Custom (blank)"]
                          + list(st.session_state.ra_saved.keys()))
    if choice in PRESETS:
        base = PRESETS[choice]
    elif choice in st.session_state.ra_saved:
        base = st.session_state.ra_saved[choice]
    else:
        base = {"unit": "cum", "material": [], "labour": []}

    item_name = st.text_input("Item name", value=choice if choice != "Custom (blank)" else "")
    unit = st.text_input("Rate per unit", value=base.get("unit", "cum"))

    st.subheader("Material")
    mat_df = pd.DataFrame(base["material"], columns=["Item", "Qty", "Unit", "Rate (Rs.)"])
    mat_edited = st.data_editor(mat_df, num_rows="dynamic", use_container_width=True,
                                key="ra_material")
    mat_edited["Amount (Rs.)"] = (mat_edited["Qty"].fillna(0)
                                  * mat_edited["Rate (Rs.)"].fillna(0))
    mat_total = float(mat_edited["Amount (Rs.)"].sum())
    st.write(f"Material total: **{eng.rupees(mat_total, 2)}**")

    st.subheader("Labour")
    lab_df = pd.DataFrame(base["labour"], columns=["Item", "Qty", "Unit", "Rate (Rs.)"])
    lab_edited = st.data_editor(lab_df, num_rows="dynamic", use_container_width=True,
                                key="ra_labour")
    lab_edited["Amount (Rs.)"] = (lab_edited["Qty"].fillna(0)
                                  * lab_edited["Rate (Rs.)"].fillna(0))
    lab_total = float(lab_edited["Amount (Rs.)"].sum())
    st.write(f"Labour total: **{eng.rupees(lab_total, 2)}**")

    c1, c2 = st.columns(2)
    overhead_pct = c1.number_input("Overhead %", min_value=0.0, value=5.0)
    profit_pct = c2.number_input("Profit %", min_value=0.0, value=10.0)
    subtotal = mat_total + lab_total
    final_rate = subtotal * (1 + overhead_pct / 100.0) * (1 + profit_pct / 100.0)
    st.success(f"**Rate for {item_name or 'item'}: {eng.rupees(final_rate, 2)} per {unit}**")
    formula_note(f"({eng.rupees(mat_total, 0)} + {eng.rupees(lab_total, 0)}) "
                 f"× (1 + {overhead_pct:g}%) × (1 + {profit_pct:g}%).")

    if st.button("💾 Save this analysis"):
        if item_name.strip():
            st.session_state.ra_saved[item_name] = {
                "unit": unit,
                "material": mat_edited[["Item", "Qty", "Unit", "Rate (Rs.)"]].values.tolist(),
                "labour": lab_edited[["Item", "Qty", "Unit", "Rate (Rs.)"]].values.tolist(),
            }
            st.success(f"Saved '{item_name}'. It now appears in the 'Start from' list.")
        else:
            st.warning("Please type an item name first.")

    combined = pd.concat([
        mat_edited.assign(Type="Material"),
        lab_edited.assign(Type="Labour"),
    ], ignore_index=True)
    st.download_button("⬇️ Download analysis CSV", combined.to_csv(index=False).encode(),
                       file_name="rate-analysis.csv", mime="text/csv")

# ============================================================================
# PAGE 4 — PDF ESTIMATE
# ============================================================================
elif page == "PDF Estimate":
    st.title("PDF Estimate")
    st.write("Fill client details, check the items, download a branded York Infra PDF.")

    c1, c2 = st.columns(2)
    with c1:
        project_name = st.text_input("Project name",
                                     value=st.session_state.get("estimate_project", ""))
        client_name = st.text_input("Client name", value="")
        client_address = st.text_area("Client address", value="", height=80)
    with c2:
        estimate_no = st.text_input("Estimate no.",
                                    value=f"YI-{date.today().strftime('%Y%m%d')}-01")
        estimate_date = st.date_input("Date", value=date.today())

    st.subheader("Estimate items")
    if not st.session_state.estimate_items:
        st.info("No items yet — use the BOQ Generator tab and press "
                "'Send these items to PDF Estimate', or add rows below.")
        st.session_state.estimate_items = [
            {"item": "Brickwork (with mortar)", "qty": 10.0, "unit": "cum", "rate": 7500.0},
        ]
    items_df = pd.DataFrame(st.session_state.estimate_items)
    items_edited = st.data_editor(items_df, num_rows="dynamic", use_container_width=True,
                                  key="estimate_editor")
    items_edited = items_edited.fillna(0)
    items_edited["amount"] = items_edited["qty"] * items_edited["rate"]
    st.session_state.estimate_items = items_edited[["item", "qty", "unit", "rate"]].to_dict("records")
    total = float(items_edited["amount"].sum())
    st.success(f"**Grand Total: {eng.rupees(total, 2)}** "
               f"(Rupees {eng.amount_in_words(total)} Only)")
    formula_note("Payment schedule 40/30/20/10 is added automatically in the PDF.")

    pdf_bytes = build_estimate_pdf(project_name, client_name, client_address,
                                   estimate_no, st.session_state.estimate_items,
                                   estimate_date)
    d1, d2 = st.columns(2)
    d1.download_button("⬇️ Download Estimate PDF", pdf_bytes,
                       file_name=f"York-Infra-Estimate-{estimate_no}.pdf",
                       mime="application/pdf")
    d2.download_button("⬇️ Download Estimate Excel", to_excel_bytes(items_edited, "Estimate"),
                       file_name=f"York-Infra-Estimate-{estimate_no}.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# ============================================================================
# PAGE 5 — ABOUT & HELP
# ============================================================================
else:
    st.title("About & Help")
    st.markdown("""
### How to use
1. **BOQ Generator** — enter plot, floors and rooms. Quantities and amounts appear below.
   Edit rates in the table; press *Send these items to PDF Estimate* when happy.
2. **Calculators** — quick single-item checks (concrete, bricks, plaster, paint, steel).
3. **Rate Analysis** — build a rate from material + labour + overhead + profit; save your own.
4. **PDF Estimate** — client details + items → branded PDF with 40/30/20/10 payment schedule.

### Formula reference
| Item | Formula |
|---|---|
| Concrete cement | dry vol (wet × 1.54) × cement share × 1440 kg ÷ 50 kg/bag |
| Bricks | wall volume ÷ 0.081 cft (9"×4"×3" brick + 10 mm mortar), + wastage % |
| Mortar | wall volume − bricks × plain brick volume; dry × 1.30 |
| Plaster | area × thickness; dry × 1.30 |
| Paint | area × coats ÷ coverage (default 10 sq.m/litre/coat) |
| Steel | weight/m = d² ÷ 162 (d in mm) |
| Steel in BOQ | element volume × kg/cum (slab 75, beam 100, column 125, footing 75) |

### Notes & disclaimer
- Default rates are Hyderabad starting points — **always verify current local rates**.
- Internal wall length is estimated from room perimeters; check against your plan.
- **Estimates are approximate; verify on site** before ordering material or quoting finally.
- This tool does not replace a structural design or a licensed engineer's approval.
""")
