"""Write offline homeowner explanations for each payback scenario."""

import math
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def explain(row: Any) -> tuple[str, str]:
    english, telugu = [], []

    def add(en: str, te: str) -> None:
        english.append(en)
        telugu.append(te)

    def number(field: str, digits: int) -> str:
        value = getattr(row, field)
        if not math.isfinite(value):
            raise ValueError(f"Missing or invalid {field} for {row.building_id}")
        return format(value, f",.{digits}f")

    if getattr(row, "estimate_basis", "") == "provisional_RID":
        add(
            "Provisional estimate using a German study of rooftop obstacles. Check space on site.",
            "జర్మనీలోని పైకప్పుల అధ్యయనం ఆధారంగా ప్రాథమిక అంచనా. అందుబాటులో ఉన్న స్థలాన్ని కొలవండి.",
        )
    if row.sizing_basis == "unobstructed_ceiling":
        capacity = number("capacity_ceiling_kwp", 2)
        add(
            f"Before accounting for rooftop obstructions, the roof could fit up to {capacity} kWp of panels. Check usable space on site.",
            f"పైకప్పుపై ఉన్న అడ్డంకులను పరిగణనలోకి తీసుకోకముందు, గరిష్ఠంగా {capacity} kWp సామర్థ్యం గల ప్యానెళ్లు పట్టవచ్చు. అందుబాటులో ఉన్న స్థలాన్ని ప్రత్యక్షంగా కొలవండి.",
        )
    elif row.sizing_basis == "expected":
        capacity = number("capacity_kwp", 2)
        add(f"The estimated roof capacity is {capacity} kWp.", f"ఈ పైకప్పుపై అమర్చగల అంచనా సామర్థ్యం {capacity} kWp.")
    else:
        raise ValueError(f"Unknown sizing basis {row.sizing_basis}")

    if row.status == "unsuitable":
        add(
            "The system would be below the minimum size considered for this scenario.",
            "ఈ సందర్భంలో అమర్చగల వ్యవస్థ సామర్థ్యం పరిశీలనకు తీసుకున్న కనీస పరిమితి కంటే తక్కువ.",
        )
    elif row.status == "requires_non_domestic_tariff":
        add(
            "Use the tariff on your non-domestic electricity bill to assess savings.",
            "ఆదాను అంచనా వేయడానికి మీ గృహేతర విద్యుత్ బిల్లులోని రేటును ఉపయోగించండి.",
        )
    elif row.status in {"assessed", "ceiling_only", "no_savings"}:
        load = number("monthly_load_kwh", 2)
        size = number("scenario_system_kwp", 2)
        energy = number("scenario_annual_kwh", 0)
        add(
            f"If you use {load} units per month on a domestic connection, a {size} kWp system could generate about {energy} units per year if it fits.",
            f"మీ గృహ విద్యుత్ వాడకం నెలకు {load} యూనిట్లు అయితే, పైకప్పుపై స్థలం సరిపోతే {size} kWp వ్యవస్థ ఏటా సుమారు {energy} యూనిట్లు ఉత్పత్తి చేయగలదు.",
        )
        if row.gruha_jyothi_zero_bill:
            add("This assumes a Gruha Jyothi zero bill.", "ఈ అంచనా గృహజ్యోతి కింద సున్నా బిల్లు వస్తుందని భావిస్తుంది.")
        cost = number("benchmark_cost_inr", 0)
        subsidy = number("subsidy_inr", 0)
        savings = number("annual_bill_savings_inr", 0)
        exports = number("annual_export_inr", 0)
        add(
            f"Estimated installation cost is ₹{cost}, with ₹{subsidy} in subsidy assumed. Each year you could save ₹{savings} on bills and earn ₹{exports} from surplus power.",
            f"అంచనా వేసిన ఏర్పాటు ఖర్చు ₹{cost}. ఈ లెక్కలో సబ్సిడీ ₹{subsidy}. ఏటా బిల్లుల్లో ₹{savings} ఆదా కావచ్చు. మిగులు విద్యుత్ అమ్మకం ద్వారా ఏటా ₹{exports} రావచ్చు.",
        )
        if row.status == "no_savings":
            add(
                "This scenario gives no annual financial benefit to recover the cost.",
                "ఈ అంచనా ప్రకారం పెట్టుబడిని తిరిగి పొందేందుకు వార్షిక ఆర్థిక ప్రయోజనం లేదు.",
            )
        else:
            years = number("payback_years", 2)
            add(
                f"At those amounts you could recover your investment in about {years} years. Compare with your bills and an installer’s quote.",
                f"ఈ అంచనాల ప్రకారం సుమారు {years} సంవత్సరాల్లో మీ పెట్టుబడి తిరిగి రావచ్చు. మీ బిల్లులు, అమరికకు ఇచ్చిన ధరతో పోల్చి చూడండి.",
            )
        if pd.notna(getattr(row, "if_eligible_payback_years", None)) and not row.subsidy_inr:
            cfa = number("if_eligible_cfa_inr", 0)
            years = number("if_eligible_payback_years", 2)
            add(
                f"If eligible for a residential subsidy of ₹{cfa}, payback could be {years} years. Confirm eligibility with your electricity provider.",
                f"గృహ సబ్సిడీ ₹{cfa} లభిస్తే, పెట్టుబడి {years} సంవత్సరాల్లో తిరిగి రావచ్చు. విద్యుత్ సంస్థతో అర్హతను తనిఖీ చేయండి.",
            )
    else:
        raise ValueError(f"Unknown payback status {row.status}")
    return " ".join(english), " ".join(telugu)


def run(directory: Path) -> None:
    rows = pd.read_csv(directory / "payback.csv", dtype={"building_id": str})
    keys = ["building_id", "scenario"]
    if rows[keys].isna().any().any() or rows.duplicated(keys).any():
        raise ValueError("Expected a unique building and scenario for every recommendation")
    output = rows[keys].copy()
    output[["english", "telugu"]] = [explain(row) for row in rows.itertuples()]
    output.to_csv(directory / "recommendations.csv", index=False)
    print(f"Buildings {rows.building_id.nunique()}, bilingual recommendations {len(output)}")
