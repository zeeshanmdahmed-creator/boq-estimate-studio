"""
boq_engine.py — All quantity / rate calculations for York Infra BOQ & Estimate Studio.

Pure Python (no Streamlit here) so the formulas can be tested on their own.
Units: feet/inches for building sizes, sq.ft for areas, cum/cft for volumes, Rs. for money.
Every function returns plain numbers; the UI shows the formula next to each result.
"""

# ----------------------------------------------------------------------------
# Constants (standard civil-engineering thumb rules)
# ----------------------------------------------------------------------------
DRY_VOLUME_FACTOR = 1.54        # wet concrete volume -> dry volume
MORTAR_DRY_FACTOR = 1.30        # wet mortar volume -> dry volume
CEMENT_DENSITY_KG_CUM = 1440.0  # kg of cement in 1 cum
CEMENT_BAG_KG = 50.0            # one cement bag = 50 kg
CUM_TO_CFT = 35.3147            # 1 cubic metre = 35.3147 cubic feet
SQFT_TO_SQM = 0.092903          # 1 sq.ft = 0.092903 sq.m
INCH_TO_M = 0.0254

# Concrete mix proportions (cement : sand : aggregate) by volume
CONCRETE_GRADES = {
    "M15": (1, 2, 4),
    "M20": (1, 1.5, 3),
    "M25": (1, 1, 2),
}

# Standard brick 9" x 4" x 3" with 10 mm (0.394") mortar joint
BRICK_L_IN, BRICK_W_IN, BRICK_H_IN = 9.0, 4.0, 3.0
MORTAR_JOINT_IN = 0.394


def indian_format(number, decimals=0):
    """Format a number Indian style: 1234567.5 -> '12,34,567.50'."""
    try:
        value = float(number)
    except (TypeError, ValueError):
        return "0"
    sign = "-" if value < 0 else ""
    value = abs(value)
    text = f"{value:.{decimals}f}"
    if "." in text:
        whole, frac = text.split(".")
    else:
        whole, frac = text, ""
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        whole = ",".join(parts + [tail])
    return sign + whole + ("." + frac if frac else "")


def rupees(number, decimals=0):
    """Rs. amount with Indian commas, e.g. 'Rs. 1,23,456'."""
    return "Rs. " + indian_format(number, decimals)


# ----------------------------------------------------------------------------
# Concrete calculator
# ----------------------------------------------------------------------------
def concrete_quantities(grade, wet_volume_cum, water_cement_ratio=0.50):
    """
    Cement bags, sand, aggregate and water for a volume of concrete.
    Formula: dry volume = wet x 1.54, split by mix proportion.
    """
    if wet_volume_cum <= 0:
        return {"cement_bags": 0.0, "cement_kg": 0.0, "sand_cft": 0.0,
                "aggregate_cft": 0.0, "water_litres": 0.0, "dry_volume_cum": 0.0}
    c, s, a = CONCRETE_GRADES.get(grade, CONCRETE_GRADES["M20"])
    total_parts = c + s + a
    dry = wet_volume_cum * DRY_VOLUME_FACTOR
    cement_cum = dry * c / total_parts
    cement_kg = cement_cum * CEMENT_DENSITY_KG_CUM
    return {
        "dry_volume_cum": dry,
        "cement_kg": cement_kg,
        "cement_bags": cement_kg / CEMENT_BAG_KG,
        "sand_cft": dry * s / total_parts * CUM_TO_CFT,
        "aggregate_cft": dry * a / total_parts * CUM_TO_CFT,
        "water_litres": cement_kg * water_cement_ratio,
    }


# ----------------------------------------------------------------------------
# Brickwork calculator
# ----------------------------------------------------------------------------
def brick_volume_with_mortar_cft():
    """Volume of one brick + mortar joint, in cft."""
    l = (BRICK_L_IN + MORTAR_JOINT_IN) / 12.0
    w = (BRICK_W_IN + MORTAR_JOINT_IN) / 12.0
    h = (BRICK_H_IN + MORTAR_JOINT_IN) / 12.0
    return l * w * h


def brick_volume_plain_cft():
    """Volume of one brick without mortar, in cft."""
    return (BRICK_L_IN / 12.0) * (BRICK_W_IN / 12.0) * (BRICK_H_IN / 12.0)


def brickwork_quantities(wall_volume_cft, wastage_pct=5.0, mortar_ratio=(1, 6)):
    """
    Bricks + mortar cement/sand for a brickwork volume (cft).
    Bricks = wall volume / (brick + mortar volume). Mortar = wall - bricks x plain brick.
    """
    if wall_volume_cft <= 0:
        return {"bricks": 0, "mortar_cft": 0.0, "cement_bags": 0.0, "sand_cft": 0.0}
    bricks_exact = wall_volume_cft / brick_volume_with_mortar_cft()
    bricks = int(round(bricks_exact * (1 + wastage_pct / 100.0)))
    mortar_wet_cft = wall_volume_cft - bricks_exact * brick_volume_plain_cft()
    mortar_dry_cum = mortar_wet_cft * MORTAR_DRY_FACTOR / CUM_TO_CFT
    c, s = mortar_ratio
    cement_kg = mortar_dry_cum * c / (c + s) * CEMENT_DENSITY_KG_CUM
    return {
        "bricks": bricks,
        "bricks_exact": bricks_exact,
        "mortar_cft": mortar_wet_cft,
        "cement_bags": cement_kg / CEMENT_BAG_KG,
        "sand_cft": mortar_dry_cum * s / (c + s) * CUM_TO_CFT,
    }


# ----------------------------------------------------------------------------
# Plaster calculator
# ----------------------------------------------------------------------------
def plaster_quantities(area_sqm, thickness_mm=12.0, mortar_ratio=(1, 6)):
    """Cement + sand for plaster. Volume = area x thickness, dry x 1.30."""
    if area_sqm <= 0:
        return {"cement_bags": 0.0, "sand_cft": 0.0, "wet_volume_cum": 0.0}
    wet_cum = area_sqm * (thickness_mm / 1000.0)
    dry_cum = wet_cum * MORTAR_DRY_FACTOR
    c, s = mortar_ratio
    cement_kg = dry_cum * c / (c + s) * CEMENT_DENSITY_KG_CUM
    return {
        "wet_volume_cum": wet_cum,
        "cement_bags": cement_kg / CEMENT_BAG_KG,
        "sand_cft": dry_cum * s / (c + s) * CUM_TO_CFT,
    }


# ----------------------------------------------------------------------------
# Paint calculator
# ----------------------------------------------------------------------------
def paint_litres(area_sqm, coats=2, coverage_sqm_per_litre=10.0):
    """Litres = area x coats / coverage."""
    if area_sqm <= 0 or coverage_sqm_per_litre <= 0:
        return 0.0
    return area_sqm * coats / coverage_sqm_per_litre


# ----------------------------------------------------------------------------
# Steel BBS calculator
# ----------------------------------------------------------------------------
def steel_weight_kg(diameter_mm, length_m, quantity=1):
    """Weight = d^2 / 162 (kg per metre) x length x quantity."""
    if diameter_mm <= 0 or length_m <= 0 or quantity <= 0:
        return 0.0
    return (diameter_mm ** 2 / 162.0) * length_m * quantity


# ----------------------------------------------------------------------------
# Number to words (Indian system: lakh / crore)
# ----------------------------------------------------------------------------
_ONES = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
         "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
         "Seventeen", "Eighteen", "Nineteen"]
_TENS = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]


def _two_digits(n):
    if n < 20:
        return _ONES[n]
    return (_TENS[n // 10] + (" " + _ONES[n % 10] if n % 10 else "")).strip()


def _three_digits(n):
    parts = []
    if n >= 100:
        parts.append(_ONES[n // 100] + " Hundred")
        n %= 100
    if n:
        parts.append(_two_digits(n))
    return " ".join(parts)


def amount_in_words(amount):
    """1234567 -> 'Twelve Lakh Thirty Four Thousand Five Hundred Sixty Seven'."""
    n = int(round(abs(float(amount))))
    if n == 0:
        return "Zero"
    parts = []
    crore, n = divmod(n, 10_000_000)
    lakh, n = divmod(n, 100_000)
    thousand, n = divmod(n, 1_000)
    if crore:
        parts.append(_two_digits(crore) + " Crore")
    if lakh:
        parts.append(_two_digits(lakh) + " Lakh")
    if thousand:
        parts.append(_two_digits(thousand) + " Thousand")
    if n:
        parts.append(_three_digits(n))
    return " ".join(parts)


# ----------------------------------------------------------------------------
# BOQ generator (whole-building quantities from rooms)
# ----------------------------------------------------------------------------
DEFAULT_STEEL_FACTORS = {"slab": 75.0, "beam": 100.0, "column": 125.0, "footing": 75.0}
# Element concrete volumes as a ratio of slab volume (thumb rules, editable in UI)
DEFAULT_VOLUME_RATIOS = {"beam": 0.25, "column": 0.15, "footing": 0.20}


def compute_boq(plot_l_ft, plot_w_ft, floors, floor_height_ft, wall_thickness_in,
                rooms, slab_thickness_in=5.0, concrete_grade="M20",
                steel_factors=None, volume_ratios=None, brick_wastage_pct=5.0):
    """
    rooms: list of dicts {name, length_ft, width_ft, doors, door_w_ft, door_h_ft,
                          windows, win_w_ft, win_h_ft} — rooms are per floor and
    repeat on every floor.
    Returns a dict of quantities + the formula text for each line.
    """
    steel_factors = steel_factors or dict(DEFAULT_STEEL_FACTORS)
    volume_ratios = volume_ratios or dict(DEFAULT_VOLUME_RATIOS)
    floors = max(int(floors), 1)
    wall_t_ft = wall_thickness_in / 12.0

    footprint_sqft = plot_l_ft * plot_w_ft
    built_up_sqft = footprint_sqft * floors

    carpet_per_floor = sum(r["length_ft"] * r["width_ft"] for r in rooms)
    carpet_sqft = carpet_per_floor * floors

    # Wall lengths per floor: outer perimeter + internal partitions.
    # Internal partitions estimated as half the sum of room perimeters
    # (shared walls counted once) minus the outer perimeter already counted.
    outer_perimeter_ft = 2 * (plot_l_ft + plot_w_ft)
    room_perimeters = sum(2 * (r["length_ft"] + r["width_ft"]) for r in rooms)
    internal_wall_ft = max(room_perimeters / 2.0 - outer_perimeter_ft / 2.0, 0.0)
    total_wall_ft_per_floor = outer_perimeter_ft + internal_wall_ft

    # Openings per floor
    openings_sqft_per_floor = sum(
        r.get("doors", 0) * r.get("door_w_ft", 3.0) * r.get("door_h_ft", 7.0)
        + r.get("windows", 0) * r.get("win_w_ft", 4.0) * r.get("win_h_ft", 4.0)
        for r in rooms
    )
    door_widths_ft_per_floor = sum(r.get("doors", 0) * r.get("door_w_ft", 3.0) for r in rooms)

    gross_wall_sqft = total_wall_ft_per_floor * floor_height_ft * floors
    openings_sqft = openings_sqft_per_floor * floors
    net_wall_sqft = max(gross_wall_sqft - openings_sqft, 0.0)

    brickwork_cft = net_wall_sqft * wall_t_ft
    brickwork_cum = brickwork_cft / CUM_TO_CFT
    brick = brickwork_quantities(brickwork_cft, wastage_pct=brick_wastage_pct)

    # Plaster: internal walls both sides, external walls both sides (inside + outside),
    # minus openings on each plastered face. Approx: 2 x net wall area.
    plaster_sqft = 2 * net_wall_sqft
    plaster_sqm = plaster_sqft * SQFT_TO_SQM
    plaster = plaster_quantities(plaster_sqm, thickness_mm=12.0)

    paint_sqft = plaster_sqft
    paint_sqm = plaster_sqm

    flooring_sqft = carpet_sqft
    flooring_order_sqft = flooring_sqft * 1.07  # +7% wastage

    skirting_rft = max(room_perimeters - door_widths_ft_per_floor, 0.0) * floors

    # Concrete: slab each floor (incl. roof slab)
    slab_vol_cft = footprint_sqft * (slab_thickness_in / 12.0) * floors
    slab_vol_cum = slab_vol_cft / CUM_TO_CFT
    beam_vol_cum = slab_vol_cum * volume_ratios.get("beam", 0.25)
    column_vol_cum = slab_vol_cum * volume_ratios.get("column", 0.15)
    footing_vol_cum = slab_vol_cum * volume_ratios.get("footing", 0.20)
    total_concrete_cum = slab_vol_cum + beam_vol_cum + column_vol_cum + footing_vol_cum
    concrete = concrete_quantities(concrete_grade, total_concrete_cum)

    steel_kg = (
        slab_vol_cum * steel_factors.get("slab", 75.0)
        + beam_vol_cum * steel_factors.get("beam", 100.0)
        + column_vol_cum * steel_factors.get("column", 125.0)
        + footing_vol_cum * steel_factors.get("footing", 75.0)
    )

    return {
        "footprint_sqft": footprint_sqft,
        "built_up_sqft": built_up_sqft,
        "carpet_sqft": carpet_sqft,
        "wall_length_ft": total_wall_ft_per_floor * floors,
        "gross_wall_sqft": gross_wall_sqft,
        "openings_sqft": openings_sqft,
        "net_wall_sqft": net_wall_sqft,
        "brickwork_cft": brickwork_cft,
        "brickwork_cum": brickwork_cum,
        "bricks": brick["bricks"],
        "brick_cement_bags": brick["cement_bags"],
        "brick_sand_cft": brick["sand_cft"],
        "plaster_sqft": plaster_sqft,
        "plaster_sqm": plaster_sqm,
        "plaster_cement_bags": plaster["cement_bags"],
        "plaster_sand_cft": plaster["sand_cft"],
        "paint_sqft": paint_sqft,
        "paint_sqm": paint_sqm,
        "flooring_sqft": flooring_sqft,
        "flooring_order_sqft": flooring_order_sqft,
        "skirting_rft": skirting_rft,
        "slab_vol_cum": slab_vol_cum,
        "beam_vol_cum": beam_vol_cum,
        "column_vol_cum": column_vol_cum,
        "footing_vol_cum": footing_vol_cum,
        "total_concrete_cum": total_concrete_cum,
        "concrete_cement_bags": concrete["cement_bags"],
        "concrete_sand_cft": concrete["sand_cft"],
        "concrete_aggregate_cft": concrete["aggregate_cft"],
        "steel_kg": steel_kg,
    }


# Default Hyderabad rates (Rs.) — editable in the UI; verify locally before use.
DEFAULT_RATES = [
    # item, unit, rate
    ("Brickwork (with mortar)", "cum", 7500.0),
    ("Plaster (12 mm)", "sq.m", 230.0),
    ("Paint (2 coats)", "sq.m", 180.0),
    ("Flooring (tiles, incl. laying)", "sq.ft", 130.0),
    ("Skirting", "rft", 90.0),
    ("RCC Concrete (incl. shuttering)", "cum", 9500.0),
    ("Steel (incl. cutting & fixing)", "kg", 95.0),
    ("Cement (material only)", "bag", 420.0),
]
