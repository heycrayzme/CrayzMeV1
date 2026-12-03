"""Idempotent seeder for the CRAYZME South India Trekking Master Catalogue (207 candidate experiences)."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import psycopg

from app.core.config import get_settings


PORTAL_DIRECTORY: dict[str, tuple[str, str, str]] = {
    "KA1": ("Karnataka", "Karnataka Aranya Vihaara", "https://aranyavihaara.karnataka.gov.in/"),
    "KA2": ("Karnataka", "Karnataka Tourism", "https://karnatakatourism.org/"),
    "KA3": ("Karnataka", "Karnataka Forest Department", "https://aranya.gov.in/"),
    "KA4": ("Karnataka", "Kudremukh National Park", "https://www.kudremukhanationalpark.in/"),
    "TN1": ("Tamil Nadu", "Trek Tamil Nadu (Official trail catalogue)", "https://trektamilnadu.com/trail"),
    "TN2": ("Tamil Nadu", "Tamil Nadu Trekking Atlas (April 2025 PDF)", "https://trektamilnadu.com/public/pdf/All_trails_2025_april.pdf"),
    "TN3": ("Tamil Nadu", "Tamil Nadu Forest Department", "https://www.forests.tn.gov.in/"),
    "TN4": ("Tamil Nadu", "Tamil Nadu Tourism", "https://www.tamilnadutourism.tn.gov.in/"),
    "KL1": ("Kerala", "Kerala Tourism", "https://www.keralatourism.org/ecotourism/trekking-programs"),
    "KL2": ("Kerala", "Kerala Forest Department", "https://forest.kerala.gov.in/"),
    "KL3": ("Kerala", "Kerala Forest Ecotourism", "https://keralaforestecotourism.com/"),
    "KL4": ("Kerala", "Kerala Forest Development Corporation", "https://kfdc.kerala.gov.in/"),
    "KL5": ("Kerala", "Periyar Tiger Reserve", "https://www.periyartigerreserve.org/"),
    "AP1": ("Andhra Pradesh", "Andhra Pradesh Tourism", "https://tourism.ap.gov.in/"),
    "AP2": ("Andhra Pradesh", "Andhra Pradesh Forest Department", "https://forest.ap.gov.in/"),
    "AP3": ("Andhra Pradesh", "Tirumala Tirupati Devasthanams", "https://www.tirumala.org/"),
    "TS1": ("Telangana", "Telangana Tourism", "https://tourism.telangana.gov.in/"),
    "TS2": ("Telangana", "Telangana Forest Department", "https://forests.telangana.gov.in/"),
}


@dataclass(frozen=True, slots=True)
class TrekCandidateSpec:
    trek_code: str
    state: str
    subregion: str
    title: str
    location_or_district: str
    from_hub_km: str | None
    trek_distance_km: str | None
    duration_text: str | None
    difficulty: str
    official_fee_inr: int | None
    highlights: str
    terrain: str | None
    route_type: str | None
    tags: tuple[str, ...]
    portal_ids: tuple[str, ...]
    access_considerations: str
    data_quality_note: str | None = None
    linked_experience_slug: str | None = None


def _ka(
    code: str,
    subregion: str,
    title: str,
    loc: str,
    from_blr: str | None,
    km: str | None,
    hrs: str | None,
    diff: str,
    portals: tuple[str, ...],
    highlights: str,
    tags: tuple[str, ...],
    access: str,
    note: str | None = None,
    linked_slug: str | None = None,
) -> TrekCandidateSpec:
    return TrekCandidateSpec(
        trek_code=code,
        state="Karnataka",
        subregion=subregion,
        title=title,
        location_or_district=loc,
        from_hub_km=f"{from_blr} from Bengaluru" if from_blr and from_blr != "—" else None,
        trek_distance_km=None if not km or km == "—" else f"{km} km",
        duration_text=None if not hrs or hrs == "—" else f"{hrs} hrs",
        difficulty=diff,
        official_fee_inr=None,
        highlights=highlights,
        terrain="Granite / forest hill trail" if "Ghats" not in subregion else "Western Ghats mountain / shola forest",
        route_type=None,
        tags=tags,
        portal_ids=portals,
        access_considerations=access,
        data_quality_note=note,
        linked_experience_slug=linked_slug,
    )


def _tn(
    code: str,
    subregion: str,
    title: str,
    district: str,
    km: str | None,
    hrs: str | None,
    diff: str,
    fee: int | None,
    portals: tuple[str, ...],
    highlights: str,
    terrain: str | None,
    route_type: str | None,
    tags: tuple[str, ...],
    access: str,
    note: str | None = None,
    linked_slug: str | None = None,
) -> TrekCandidateSpec:
    return TrekCandidateSpec(
        trek_code=code,
        state="Tamil Nadu",
        subregion=subregion,
        title=title,
        location_or_district=district,
        from_hub_km=None,
        trek_distance_km=None if not km or km == "—" else (km if "km" in km else f"{km} km"),
        duration_text=None if not hrs or hrs == "—" else f"{hrs} hrs",
        difficulty=diff,
        official_fee_inr=fee,
        highlights=highlights,
        terrain=terrain,
        route_type=route_type,
        tags=tags,
        portal_ids=portals,
        access_considerations=access,
        data_quality_note=note,
        linked_experience_slug=linked_slug,
    )


def _kl(
    code: str,
    subregion: str,
    title: str,
    district: str,
    km: str | None,
    dur: str | None,
    diff: str,
    portals: tuple[str, ...],
    highlights: str,
    tags: tuple[str, ...],
    access: str,
    note: str | None = None,
    linked_slug: str | None = None,
) -> TrekCandidateSpec:
    return TrekCandidateSpec(
        trek_code=code,
        state="Kerala",
        subregion=subregion,
        title=title,
        location_or_district=district,
        from_hub_km=None,
        trek_distance_km=None if not km or km == "—" else (km if "Route" in km else f"{km} km"),
        duration_text=None if not dur or dur == "—" else (dur if ("hr" in dur or "day" in dur) else f"{dur} hrs"),
        difficulty=diff,
        official_fee_inr=None,
        highlights=highlights,
        terrain="Kerala Western Ghats / forest / coastal",
        route_type=None,
        tags=tags,
        portal_ids=portals,
        access_considerations=access,
        data_quality_note=note,
        linked_experience_slug=linked_slug,
    )


def _ap(
    code: str,
    subregion: str,
    title: str,
    loc: str,
    from_blr: str | None,
    km: str | None,
    hrs: str | None,
    diff: str,
    portals: tuple[str, ...],
    highlights: str,
    tags: tuple[str, ...],
    access: str,
    note: str | None = None,
    linked_slug: str | None = None,
) -> TrekCandidateSpec:
    return TrekCandidateSpec(
        trek_code=code,
        state="Andhra Pradesh",
        subregion=subregion,
        title=title,
        location_or_district=loc,
        from_hub_km=f"{from_blr} from Bengaluru" if from_blr else None,
        trek_distance_km=None if not km or km == "—" else (km if "Route" in km else f"{km} km"),
        duration_text=None if not hrs or hrs == "—" else f"{hrs} hrs",
        difficulty=diff,
        official_fee_inr=None,
        highlights=highlights,
        terrain="Eastern Ghats / rocky hills / dry forest",
        route_type=None,
        tags=tags,
        portal_ids=portals,
        access_considerations=access,
        data_quality_note=note,
        linked_experience_slug=linked_slug,
    )


def _ts(
    code: str,
    subregion: str,
    title: str,
    district: str,
    from_hyd: str | None,
    km: str | None,
    hrs: str | None,
    diff: str,
    portals: tuple[str, ...],
    highlights: str,
    tags: tuple[str, ...],
    access: str,
    note: str | None = None,
) -> TrekCandidateSpec:
    return TrekCandidateSpec(
        trek_code=code,
        state="Telangana",
        subregion=subregion,
        title=title,
        location_or_district=district,
        from_hub_km=f"{from_hyd} from Hyderabad" if from_hyd else None,
        trek_distance_km=None if not km or km == "—" else (km if "Route" in km else f"{km} km"),
        duration_text=None if not hrs or hrs == "—" else f"{hrs} hrs",
        difficulty=diff,
        official_fee_inr=None,
        highlights=highlights,
        terrain="Granite hills / dry forest / rocky plateaus",
        route_type=None,
        tags=tags,
        portal_ids=portals,
        access_considerations=access,
        data_quality_note=note,
        linked_experience_slug=None,
    )


TREKS_207: tuple[TrekCandidateSpec, ...] = (
    # =========================================================================
    # 1. KARNATAKA (60 entries: KA001 - KA060)
    # 1.1 Bengaluru and surrounding districts (KA001 - KA025)
    # =========================================================================
    _ka("KA001", "Bengaluru and surrounding districts", "Skandagiri", "Chikkaballapur", "60 km", "8", "5–6", "Moderate", ("KA1",), "Sunrise, clouds, hill fort ruins", ("Sunrise", "Photography", "Friends"), "Advance forest booking", linked_slug="skandagiri-sunrise-trek"),
    _ka("KA002", "Bengaluru and surrounding districts", "Nandi Hills", "Chikkaballapur", "60 km", "3–5", "2–3", "Easy", ("KA2",), "Historic hill station, viewpoints", ("Family", "Photography", "Beginner"), "Designated visitor paths", linked_slug="nandi-hills-hilltop-walk-sunrise-viewpoints-fort-heritage-walk-20"),
    _ka("KA003", "Bengaluru and surrounding districts", "Channagiri", "Nandi region", "60 km", "5–6", "3–4", "Moderate", ("KA1", "KA3"), "Rocky ridges and Nandi landscape", ("Adventure", "Sunrise"), "Forest access confirmation"),
    _ka("KA004", "Bengaluru and surrounding districts", "Brahmagiri", "Nandi region", "60 km", "4–5", "2–3", "Moderate", ("KA3",), "Hill walking and panoramic views", ("Nature", "Photography"), "Confirm exact trail", linked_slug="brahmagiri-hills-nandi"),
    _ka("KA005", "Bengaluru and surrounding districts", "Chandragiri", "Nandi region", "60 km", "—", "—", "Moderate", ("KA3",), "Rocky hill landscape", ("Exploration", "Adventure"), "Route identity and access pending"),
    _ka("KA006", "Bengaluru and surrounding districts", "Makalidurga", "Doddaballapur", "60 km", "4–5", "3–4", "Moderate", ("KA1",), "Hill fort overlooking a lake and railway", ("History", "Sunrise", "Adventure"), "Check official slots", linked_slug="makalidurga-fort-hill-trek-lake-and-railway-side-landscape-62"),
    _ka("KA007", "Bengaluru and surrounding districts", "Savandurga", "Magadi", "60 km", "4–5", "3–4", "Moderate", ("KA1",), "Large granite monolith", ("Fitness", "Adventure", "Photography"), "Steep exposed rock; regulated access", linked_slug="savandurga"),
    _ka("KA008", "Bengaluru and surrounding districts", "Shivagange", "Dabaspet", "55 km", "4–5", "3–4", "Moderate", ("KA2",), "Temple hill and rock formations", ("Spiritual", "Heritage", "Fitness"), "Monkeys and steep sections", linked_slug="shivagange-hill"),
    _ka("KA009", "Bengaluru and surrounding districts", "Antaragange", "Kolar", "70 km", "3–5", "3–4", "Moderate", ("KA1", "KA2"), "Boulder caves and rocky terrain", ("Caves", "Exploration", "Adventure"), "Guide advisable; check permits", linked_slug="antaragange"),
    _ka("KA010", "Bengaluru and surrounding districts", "Uttari Betta", "Kunigal", "70 km", "4–5", "2–3", "Easy", ("KA3",), "Fort walls and sunrise viewpoints", ("Beginner", "Sunrise"), "Also known as Hutridurga; deduplicate", note="KA010 and KA011: Uttari Betta and Hutridurga generally refer to the same trekking destination.", linked_slug="hutridurga-trek-fort-hill-trek-historic-ramparts-and-views-49"),
    _ka("KA011", "Bengaluru and surrounding districts", "Hutridurga", "Kunigal", "75 km", "4–5", "3–4", "Moderate", ("KA3",), "Historic fort gates and rocky summit", ("Heritage", "Sunrise"), "Potential duplicate of KA010", note="KA010 and KA011: Potential duplicate of Uttari Betta (KA010).", linked_slug="hutridurga-trek-fort-hill-trek-historic-ramparts-and-views-49"),
    _ka("KA012", "Bengaluru and surrounding districts", "Kabbaladurga", "Kanakapura", "80 km", "4–5", "3–4", "Moderate", ("KA3",), "Hilltop fort and steep granite slopes", ("Fitness", "Adventure"), "Access and weather checks", linked_slug="kabbaladurga-trek-rocky-hill-trek-fort-ruins-and-summit-views-41"),
    _ka("KA013", "Bengaluru and surrounding districts", "Ramadevara Betta", "Ramanagara", "55 km", "2–3", "2–3", "Easy", ("KA2", "KA3"), "Rocky hills and vulture habitat", ("Wildlife", "Photography"), "Protected habitat restrictions", linked_slug="ramanagara-ramadevara-betta"),
    _ka("KA014", "Bengaluru and surrounding districts", "Revanasiddeshwara Betta", "Ramanagara", "65 km", "2–3", "2", "Easy", ("KA2",), "Hill temple and countryside views", ("Spiritual", "Family"), "Temple access timings"),
    _ka("KA015", "Bengaluru and surrounding districts", "Bilikal Rangaswamy Betta", "Kanakapura", "75 km", "7–10", "4–5", "Moderate", ("KA3",), "Forest-edge hill landscape", ("Forest", "Wildlife"), "Forest approval essential"),
    _ka("KA016", "Bengaluru and surrounding districts", "Narayanagiri", "Ramanagara", "65 km", "4–5", "3–4", "Moderate", ("KA3",), "Hilltop ruins and granite terrain", ("Sunrise", "Adventure"), "Confirm permitted route"),
    _ka("KA017", "Bengaluru and surrounding districts", "Bananthimari Betta", "Kanakapura", "65 km", "4–5", "3–4", "Moderate", ("KA3",), "Rural landscape and rocky hills", ("Nature", "Exploration"), "Local access confirmation"),
    _ka("KA018", "Bengaluru and surrounding districts", "Handi Gundi Betta", "Ramanagara", "55 km", "4–5", "3–4", "Moderate", ("KA3",), "Boulder formations and open countryside", ("Photography", "Fitness"), "Confirm land access"),
    _ka("KA019", "Bengaluru and surrounding districts", "Kaurava Kunda", "Chikkaballapur", "65 km", "4–5", "3–4", "Moderate", ("KA3",), "Rocky twin-hill landscape", ("Sunrise", "Adventure"), "Check forest restrictions"),
    _ka("KA020", "Bengaluru and surrounding districts", "Hulukudi Betta", "Doddaballapur", "65 km", "3–4", "2–3", "Easy", ("KA3",), "Hill temple and panoramic views", ("Spiritual", "Beginner"), "Confirm local route"),
    _ka("KA021", "Bengaluru and surrounding districts", "Kaiwara Betta", "Chikkaballapur", "70 km", "5–7", "3–4", "Moderate", ("KA1",), "Hill climbing and panoramic views", ("Fitness", "Adventure"), "Check government booking"),
    _ka("KA022", "Bengaluru and surrounding districts", "Bidirukatte", "Ramanagara region", "60 km", "—", "—", "Easy", ("KA3",), "Nature exploration", ("Beginner", "Nature"), "Exact trail needs verification"),
    _ka("KA023", "Bengaluru and surrounding districts", "Harihara Betta", "Chikkaballapur", "70 km", "4–5", "3–4", "Moderate", ("KA3",), "Rocky hill and countryside", ("Adventure", "Photography"), "Check legal access"),
    _ka("KA024", "Bengaluru and surrounding districts", "Varlakonda Fort", "Chikkaballapur", "85 km", "3–4", "2–3", "Easy", ("KA2",), "Historic hill fort", ("History", "Photography"), "Local access confirmation"),
    _ka("KA025", "Bengaluru and surrounding districts", "Halu Chilume Gange", "Doddaballapur", "65 km", "4–5", "3–4", "Moderate", ("KA3",), "Forest-edge rocky hill", ("Nature", "Fitness"), "Forest permission check"),
    # 1.2 Tumakuru, Mandya and surrounding districts (KA026 - KA034)
    _ka("KA026", "Tumakuru, Mandya and surrounding districts", "Madhugiri Fort", "Tumakuru", "105 km", "4–5", "3–4", "Hard", ("KA2",), "Granite monolith and historic fort", ("History", "Challenging", "Photography"), "Steep exposed slopes", linked_slug="madhugiri-fort-trek"),
    _ka("KA027", "Tumakuru, Mandya and surrounding districts", "Channarayana Durga", "Tumakuru", "100 km", "4–5", "3–4", "Moderate", ("KA2",), "Ruined fort and hilltop views", ("Heritage", "Adventure"), "Avoid slippery rock"),
    _ka("KA028", "Tumakuru, Mandya and surrounding districts", "Siddara Betta", "Tumakuru", "100 km", "3–4", "2–3", "Easy", ("KA2",), "Temple, caves and rocky terrain", ("Spiritual", "Caves", "Family"), "Supervised cave exploration"),
    _ka("KA029", "Tumakuru, Mandya and surrounding districts", "Devarayanadurga", "Tumakuru", "80 km", "3–5", "2–3", "Easy", ("KA2", "KA3"), "Temples and forested hills", ("Nature", "Spiritual", "Family"), "Stay on designated paths", linked_slug="devarayana-durga-hill-temples-temple-to-temple-walk-viewpoints-nearby-namada-chilume-51"),
    _ka("KA030", "Tumakuru, Mandya and surrounding districts", "Huliyurdurga", "Kunigal", "95 km", "3–4", "2–3", "Moderate", ("KA3",), "Rocky hill and rural views", ("Adventure", "Exploration"), "Confirm access"),
    _ka("KA031", "Tumakuru, Mandya and surrounding districts", "Chinaga Betta", "Tumakuru", "90 km", "—", "—", "Moderate", ("KA3",), "Less-commercialised hill landscape", ("Offbeat", "Exploration"), "Route verification pending"),
    _ka("KA032", "Tumakuru, Mandya and surrounding districts", "Kunti Betta", "Pandavapura", "125 km", "4–5", "3–4", "Moderate", ("KA2",), "Twin hills and lake views", ("Sunrise", "Adventure", "Friends"), "Check access restrictions", linked_slug="kunti-betta-trek-and-kayaking"),
    _ka("KA033", "Tumakuru, Mandya and surrounding districts", "Gudibande Fort", "Chikkaballapur", "95 km", "2–3", "2", "Easy", ("KA2",), "Historic fort and reservoir views", ("History", "Beginner", "Photography"), "Designated paths"),
    _ka("KA034", "Tumakuru, Mandya and surrounding districts", "Chitradurga Fort", "Chitradurga", "200 km", "3–5", "3–4", "Easy", ("KA2",), "Historic fortified complex", ("Heritage", "Family", "Walking"), "Monument entry ticket", linked_slug="chitradurga-fort-and-bouldering"),
    # 1.3 Western Ghats and Coorg (KA035 - KA060)
    _ka("KA035", "Western Ghats and Coorg", "Kudremukh", "Chikkamagaluru", "335 km", "18–22", "8–10", "Hard", ("KA1", "KA4"), "Grassland mountains, streams and shola forests", ("Mountain", "Endurance", "Photography"), "Forest permit and approved guide", linked_slug="kudremukh-national-park-trek"),
    _ka("KA036", "Western Ghats and Coorg", "Netravati Peak", "Western Ghats", "330 km", "12–15", "6–8", "Moderate–Hard", ("KA1", "KA4"), "Rolling grasslands and panoramic summit", ("Mountain", "Photography"), "Regulated trekking", linked_slug="kudremukh-national-park-trek"),
    _ka("KA037", "Western Ghats and Coorg", "Kurinjal Peak", "Kudremukh", "340 km", "12–14", "6–7", "Moderate", ("KA4",), "Grassland ridges and forest scenery", ("Nature", "Mountain"), "National park booking", linked_slug="kudremukh-national-park-trek"),
    _ka("KA038", "Western Ghats and Coorg", "Gangadikal Peak", "Kudremukh", "340 km", "7–10", "4–6", "Moderate", ("KA4",), "Forest and mountain landscape", ("Nature", "Offbeat"), "National park booking"),
    _ka("KA039", "Western Ghats and Coorg", "Ballalarayana Durga", "Mudigere", "310 km", "5–8", "3–5", "Moderate", ("KA1", "KA3"), "Historic hill fort and mountain ridges", ("Heritage", "Mountain"), "Forest access check", note="KA039 and KA040: Ballalarayana Durga and Bandaje can form one combined trek."),
    _ka("KA040", "Western Ghats and Coorg", "Bandaje Falls", "Western Ghats", "310 km", "14–18", "7–9", "Hard", ("KA1", "KA4"), "Waterfall and grassland plateau", ("Waterfall", "Endurance"), "Regulated route; cliff hazards", note="KA039 and KA040: Ballalarayana Durga and Bandaje can form one combined trek."),
    _ka("KA041", "Western Ghats and Coorg", "Ettina Bhuja", "Mudigere", "260 km", "5–6", "3–4", "Moderate", ("KA1",), "Distinctive ox-hump-shaped peak", ("Mountain", "Photography"), "Forest booking check"),
    _ka("KA042", "Western Ghats and Coorg", "Mullayanagiri", "Chikkamagaluru", "270 km", "3–5", "2–4", "Moderate", ("KA2",), "Karnataka's highest peak", ("Summit", "Photography"), "Route-specific restrictions", linked_slug="mullayanagiri-peak-walk-trek-91"),
    _ka("KA043", "Western Ghats and Coorg", "Baba Budangiri", "Chikkamagaluru", "280 km", "6–10", "4–6", "Moderate", ("KA2", "KA3"), "Mountain ridges and pilgrimage landscape", ("Spiritual", "Mountain"), "Confirm permitted trails", linked_slug="mullayanagiri-peak-walk-trek-91"),
    _ka("KA044", "Western Ghats and Coorg", "Z Point", "Kemmangundi", "280 km", "5–6", "3–4", "Moderate", ("KA2",), "Scenic ridge and valley views", ("Nature", "Photography"), "Narrow exposed paths"),
    _ka("KA045", "Western Ghats and Coorg", "Merthi Gudda", "Chikkamagaluru", "320 km", "8–12", "5–7", "Moderate", ("KA3",), "Western Ghats mountain landscape", ("Offbeat", "Endurance"), "Forest permission"),
    _ka("KA046", "Western Ghats and Coorg", "Karshi Gudda", "Chikkamagaluru region", "—", "—", "—", "Moderate", ("KA3",), "Mountain exploration", ("Offbeat",), "Exact route verification pending", note="KA046, KA054: Exact mountain identity and trailhead require verification."),
    _ka("KA047", "Western Ghats and Coorg", "Amedikallu", "Charmadi", "310 km", "12–15", "7–9", "Hard", ("KA3",), "Rugged mountain and dense forest", ("Endurance", "Expert"), "Forest permission essential"),
    _ka("KA048", "Western Ghats and Coorg", "Tadiandamol", "Kodagu", "290 km", "12–15", "6–8", "Moderate", ("KA1",), "Highest peak in Kodagu", ("Mountain", "Photography"), "Regulated access", linked_slug="tadiandamol-guided-trek-92"),
    _ka("KA049", "Western Ghats and Coorg", "Kumara Parvatha", "Subrahmanya/Beedahalli", "280–300 km", "14–28", "8–16", "Hard", ("KA1",), "Long mountain ascent and Pushpagiri landscape", ("Endurance", "Challenge"), "Advance booking; route-specific limits", note="KA049: Should have separate route variants for different trailheads (Subrahmanya vs Beedahalli)."),
    _ka("KA050", "Western Ghats and Coorg", "Nishani Motte", "Kodagu", "280 km", "12–15", "6–8", "Moderate", ("KA1",), "Forest and grassland ridge", ("Nature", "Photography"), "Regulated access"),
    _ka("KA051", "Western Ghats and Coorg", "Brahmagiri Peak", "Kodagu", "290 km", "10–15", "6–8", "Hard", ("KA1", "KA3"), "Wildlife-rich forest and mountain terrain", ("Wildlife", "Endurance"), "Sanctuary restrictions"),
    _ka("KA052", "Western Ghats and Coorg", "Kopatty Hills", "Kodagu", "290 km", "10–14", "5–7", "Moderate", ("KA3",), "Coffee plantations and mountain grasslands", ("Nature", "Mountain"), "Land and forest access"),
    _ka("KA053", "Western Ghats and Coorg", "Kotebetta", "Kodagu", "275 km", "10–12", "5–6", "Moderate", ("KA3",), "Coffee country and hilltop views", ("Nature", "Photography"), "Confirm trail permission"),
    _ka("KA054", "Western Ghats and Coorg", "Aane Gudda", "Western Ghats", "—", "—", "—", "Moderate", ("KA3",), "Offbeat mountain landscape", ("Exploration",), "Exact trail verification pending", note="KA046, KA054: Exact mountain identity and trailhead require verification."),
    _ka("KA055", "Western Ghats and Coorg", "Kodachadri", "Shivamogga", "400 km", "12–15", "6–8", "Hard", ("KA1", "KA2"), "Mountain summit and Western Ghats scenery", ("Mountain", "Endurance"), "Approved route and transport", linked_slug="kodachadri-hidlumane-falls-trek"),
    _ka("KA056", "Western Ghats and Coorg", "Narasimha Parvatha", "Agumbe", "350 km", "14–20", "8–10", "Hard", ("KA4",), "Rainforest and grassland mountain", ("Rainforest", "Endurance"), "National park booking", linked_slug="agumbe-narasimha-parvatha-rainforest"),
    _ka("KA057", "Western Ghats and Coorg", "Kavaledurga Fort", "Shivamogga", "350 km", "4–6", "3–4", "Moderate", ("KA2",), "Forested historic fort", ("History", "Nature"), "Monument access check"),
    _ka("KA058", "Western Ghats and Coorg", "Hidlumane Falls", "Shivamogga", "400 km", "6–10", "4–6", "Moderate–Hard", ("KA3",), "Forest waterfalls and mountain streams", ("Waterfall", "Nature"), "Seasonal hazards", linked_slug="kodachadri-hidlumane-falls-trek"),
    _ka("KA059", "Western Ghats and Coorg", "Kumta–Gokarna Beach Trek", "Uttara Kannada", "470 km", "15–20", "7–10", "Moderate", ("KA2",), "Coastal cliffs, beaches and headlands", ("Beach", "Endurance"), "Tides, heat and coastal access"),
    _ka("KA060", "Western Ghats and Coorg", "Chincholi Forest Trek", "Kalaburagi", "600 km", "—", "—", "Moderate", ("KA3",), "Dry forest and Eastern Deccan landscape", ("Wildlife", "Offbeat"), "Sanctuary access confirmation"),

    # =========================================================================
    # 2. TAMIL NADU (45 entries: TN001 - TN045)
    # 2.1 Nilgiris and Coimbatore (TN001 - TN015)
    # =========================================================================
    _tn("TN001", "Nilgiris and Coimbatore", "Cairn Hill", "Nilgiris", "3", "2", "Easy", 649, ("TN1", "TN2"), "Forest walking near Ooty", "Woodland", "One way", ("Family-friendly", "Woodland", "Ooty"), "Official Trek Tamil Nadu guided programme", linked_slug="ooty-nilgiris-riding-biking-mudumalai"),
    _tn("TN002", "Nilgiris and Coimbatore", "Gene Pool", "Nilgiris", "4", "4–5", "Easy", 699, ("TN1", "TN2"), "Biodiversity and forest exploration", "Forest", "Return", ("Family-friendly", "Forest"), "Official Trek Tamil Nadu guided programme"),
    _tn("TN003", "Nilgiris and Coimbatore", "Longwood Shola", "Nilgiris", "3", "2", "Easy", 699, ("TN1", "TN2"), "Native shola forest ecosystem", "Shola forest", "Return", ("Family-friendly", "Shola", "Nature"), "Official Trek Tamil Nadu guided programme"),
    _tn("TN004", "Nilgiris and Coimbatore", "Avalanche–Kolaribetta", "Nilgiris", "11", "6", "Moderate", 1999, ("TN1", "TN2"), "High-altitude grasslands and mountains", "Mountain, shola", "Return", ("Mountain", "Shola", "Photography"), "Official Trek Tamil Nadu guided programme"),
    _tn("TN005", "Nilgiris and Coimbatore", "Avalanche–Devarbetta", "Nilgiris", "13", "6", "Hard", 2699, ("TN1", "TN2"), "Remote high-altitude landscape", "Mountain", "One way", ("Mountain", "Endurance"), "Official Trek Tamil Nadu guided programme"),
    _tn("TN006", "Nilgiris and Coimbatore", "Karikaiyur–Porivarai", "Nilgiris", "6", "3", "Moderate", 1099, ("TN1", "TN2"), "Ancient rock paintings and tribal heritage", "Forest, rocky", "Return", ("Heritage", "Rock Art", "Forest"), "Official Trek Tamil Nadu guided programme"),
    _tn("TN007", "Nilgiris and Coimbatore", "Karikaiyur–Rangasamy Peak", "Nilgiris", "8", "4", "Moderate", 1299, ("TN1", "TN2"), "Mountain summit and cultural landscape", "Mountain", "Return", ("Mountain", "Heritage"), "Official Trek Tamil Nadu guided programme"),
    _tn("TN008", "Nilgiris and Coimbatore", "Rockwood Peak", "Nilgiris", "4", "5", "Moderate", 1499, ("TN1", "TN2"), "Nilgiri mountain and forest views", "Forest, mountain", "One way", ("Mountain", "Forest"), "Official Trek Tamil Nadu guided programme"),
    _tn("TN009", "Nilgiris and Coimbatore", "Parsons Valley–Mukurthi Hut", "Nilgiris", "20", "8", "Hard", 1599, ("TN1", "TN2"), "Remote mountain hut and wilderness", "Mountain, grassland", "Return", ("Wilderness", "Endurance"), "Official Trek Tamil Nadu guided programme"),
    _tn("TN010", "Nilgiris and Coimbatore", "Aliyar Canal Bank", "Coimbatore", "—", "3", "Easy", 999, ("TN1", "TN2"), "Canal-side nature walking", "Riverside", "Confirm", ("Riverside", "Beginner", "Family"), "Official Trek Tamil Nadu guided programme"),
    _tn("TN011", "Nilgiris and Coimbatore", "Manambolly", "Coimbatore", "16", "5", "Moderate", 1099, ("TN1", "TN2"), "Forest and wildlife habitat", "Forest", "Return", ("Wildlife", "Forest"), "Official Trek Tamil Nadu guided programme"),
    _tn("TN012", "Nilgiris and Coimbatore", "Sembukarai–Perumalmudi", "Coimbatore", "—", "6", "Moderate", 1399, ("TN1", "TN2"), "Mountain and forest landscape", "Forest, mountain", "Confirm", ("Mountain", "Forest"), "Official Trek Tamil Nadu guided programme"),
    _tn("TN013", "Nilgiris and Coimbatore", "Topslip–Pandaravarai", "Coimbatore", "—", "4", "Moderate", 1249, ("TN1", "TN2"), "Anamalai forest ecosystem", "Forest", "Confirm", ("Wildlife", "Forest"), "Official Trek Tamil Nadu guided programme"),
    _tn("TN014", "Nilgiris and Coimbatore", "Sadivayal–Siruvani", "Coimbatore", "—", "8", "Hard", 1799, ("TN1", "TN2"), "Challenging Western Ghats forest route", "Forest, mountain", "Confirm", ("Endurance", "Forest"), "Official Trek Tamil Nadu guided programme"),
    _tn("TN015", "Nilgiris and Coimbatore", "Chinnar–Kottar", "Tiruppur", "5", "2", "Easy", 699, ("TN1", "TN2"), "Dry forest and wildlife habitat", "Dry forest", "Return", ("Wildlife", "Dry forest", "Beginner"), "Official Trek Tamil Nadu guided programme"),
    # 2.2 Kodaikanal, Theni and southern Tamil Nadu (TN016 - TN030)
    _tn("TN016", "Kodaikanal, Theni and southern Tamil Nadu", "Observatory–Gundar Zero Point", "Dindigul", "—", "—", "Easy", None, ("TN1", "TN2"), "Kodaikanal woodland and mountain streams", "Forest", None, ("Forest", "Beginner"), "Confirm exact official route"),
    _tn("TN017", "Kodaikanal, Theni and southern Tamil Nadu", "Kodaikanal–Vellagavi", "Dindigul", "12", "6", "Moderate", None, ("TN1", "TN2"), "Remote village and mountain trails", "Forest, village", None, ("Forest", "Village"), "Official guided programme", note="TN017: Day trek and overnight camp packages should be distinguished."),
    _tn("TN018", "Kodaikanal, Theni and southern Tamil Nadu", "Kodaikanal–Vellagavi–Kumbakarai", "Dindigul", "14", "12*", "Hard", 2999, ("TN1", "TN2"), "Mountain descent through Vellagavi", "Forest, mountain", None, ("Endurance", "Camping"), "Official camp package (*camp-stay package listing)", note="TN018 and TN019: Same traverse in opposite directions; valid as separate route variants."),
    _tn("TN019", "Kodaikanal, Theni and southern Tamil Nadu", "Kumbakarai–Vellagavi–Kodaikanal", "Dindigul/Theni", "—", "12*", "Hard", 2999, ("TN1", "TN2"), "Long uphill traverse to Kodaikanal", "Mountain", None, ("Endurance", "Camping"), "Official camp package (*camp-stay package listing)", note="TN018 and TN019: Same traverse in opposite directions; valid as separate route variants."),
    _tn("TN020", "Kodaikanal, Theni and southern Tamil Nadu", "Kurangani–Sambaralu", "Theni", "5", "3", "Easy", None, ("TN1", "TN2"), "Mountain foothills and streams", "Forest, mountain", None, ("Forest", "Beginner"), "Approved route only"),
    _tn("TN021", "Kodaikanal, Theni and southern Tamil Nadu", "Shenbagathoppu Easy Trail", "Virudhunagar", "—", "2", "Easy", 549, ("TN1", "TN2"), "Forest nature walk", "Forest", None, ("Forest", "Beginner"), "Official guided programme"),
    _tn("TN022", "Kodaikanal, Theni and southern Tamil Nadu", "Shenbagathoppu Extended Trail", "Virudhunagar", "9 km**", "4**", "Moderate", None, ("TN1", "TN2"), "Extended forest exploration", "Forest", None, ("Forest", "Exploration"), "Confirm route variant (**older govt atlas values for W. Pudhupatti route)"),
    _tn("TN023", "Kodaikanal, Theni and southern Tamil Nadu", "Courtallam–Shenbagadevi Falls", "Tenkasi", "—", "—", "Easy", None, ("TN1", "TN2"), "Waterfall and pilgrimage landscape", "Forest, waterfall", None, ("Waterfall", "Spiritual"), "Seasonal access confirmation"),
    _tn("TN024", "Kodaikanal, Theni and southern Tamil Nadu", "Theerthaparai", "Tenkasi", "6", "3", "Easy", None, ("TN1", "TN2"), "Forest and mountain landscape", "Forest", None, ("Forest", "Beginner"), "Government programme"),
    _tn("TN025", "Kodaikanal, Theni and southern Tamil Nadu", "Karaiyar–Moolakasam", "Tirunelveli", "4", "3", "Easy", None, ("TN1", "TN2"), "Western Ghats forest ecosystem", "Forest", None, ("Forest", "Beginner"), "Government programme"),
    _tn("TN026", "Kodaikanal, Theni and southern Tamil Nadu", "Injikadavu", "Kanyakumari", "18", "7", "Moderate", None, ("TN1", "TN2"), "Long forest traverse", "Forest, mountain", None, ("Forest", "Endurance"), "Government programme"),
    _tn("TN027", "Kodaikanal, Theni and southern Tamil Nadu", "Kalikesam–Balamore", "Kanyakumari", "14", "6", "Moderate", None, ("TN1", "TN2"), "Forest and plantation landscapes", "Forest", None, ("Forest", "Plantation"), "Government programme"),
    _tn("TN028", "Kodaikanal, Theni and southern Tamil Nadu", "Kalikesam–Maramalai", "Kanyakumari", "12", "4", "Moderate", None, ("TN1", "TN2"), "Forested mountain terrain", "Forest", None, ("Forest", "Mountain"), "Government programme"),
    _tn("TN029", "Kodaikanal, Theni and southern Tamil Nadu", "Kutladampatti Easy Trail", "Madurai", "—", "2", "Easy", 699, ("TN1", "TN2"), "Short waterfall nature walk", "Waterfall", None, ("Waterfall", "Beginner"), "Government programme"),
    _tn("TN030", "Kodaikanal, Theni and southern Tamil Nadu", "Kutladampatti–Thadagai Trail", "Madurai", "8", "4", "Moderate", None, ("TN1", "TN2"), "Extended hill and waterfall trail", "Forest, waterfall", None, ("Waterfall", "Forest"), "Government programme"),
    # 2.3 Eastern Ghats and northern Tamil Nadu (TN031 - TN045)
    _tn("TN031", "Eastern Ghats and northern Tamil Nadu", "Amirthi–Perumal Koil", "Vellore", "—", "—", "Easy", None, ("TN1", "TN2"), "Temple and woodland exploration", "Woodland", None, ("Spiritual", "Nature"), "Government portal confirmation required"),
    _tn("TN032", "Eastern Ghats and northern Tamil Nadu", "Amirthi Falls", "Vellore", "—", "—", "Moderate", None, ("TN1", "TN2"), "Waterfall-side hiking", "Waterfall", None, ("Waterfall", "Nature"), "Government portal confirmation required"),
    _tn("TN033", "Eastern Ghats and northern Tamil Nadu", "Gudiyam Caves Heritage Trail", "Tiruvallur", "9", "4", "Easy", 849, ("TN1", "TN2"), "Prehistoric cave heritage", "Forest, caves", None, ("History", "Caves", "Family"), "Official Trek Tamil Nadu guided programme"),
    _tn("TN034", "Eastern Ghats and northern Tamil Nadu", "Nagalur–Sanniyasimalai", "Salem", "5", "2", "Easy", None, ("TN1", "TN2"), "Hill summit and Yercaud landscape", "Mountain", None, ("Mountain", "Beginner"), "Government portal confirmation required", linked_slug="yercaud-hills-trek-zipline-biking"),
    _tn("TN035", "Eastern Ghats and northern Tamil Nadu", "Yercaud–Gundur Limestone Cave", "Salem", "—", "3", "Easy", 649, ("TN1", "TN2"), "Limestone cave exploration", "Caves, geology", None, ("Caves", "Geology"), "Official Trek Tamil Nadu guided programme", linked_slug="yercaud-hills-trek-zipline-biking"),
    _tn("TN036", "Eastern Ghats and northern Tamil Nadu", "Kondappanaikanpatti–Gundur", "Salem", "5", "3", "Moderate", None, ("TN1", "TN2"), "Eastern Ghats traverse", "Forest, mountain", None, ("Forest", "Fitness"), "Government portal confirmation required"),
    _tn("TN037", "Eastern Ghats and northern Tamil Nadu", "Yelagiri–Swamimalai", "Tirupattur", "6", "3", "Easy", None, ("TN1", "TN2"), "Yelagiri summit", "Mountain", None, ("Sunrise", "Beginner"), "Government portal confirmation required", linked_slug="yelagiri-hills-trek-paragliding-atv"),
    _tn("TN038", "Eastern Ghats and northern Tamil Nadu", "Jalagamparai", "Tirupattur", "4", "3", "Moderate", None, ("TN1", "TN2"), "Waterfall trail", "Waterfall", None, ("Waterfall", "Photography"), "Government portal confirmation required", linked_slug="yelagiri-hills-trek-paragliding-atv"),
    _tn("TN039", "Eastern Ghats and northern Tamil Nadu", "Biligundulu–Rasimanal", "Krishnagiri", "14", "5", "Moderate", None, ("TN1", "TN2"), "Cauvery river landscape", "Riverside", None, ("Riverside", "Wilderness"), "Government portal confirmation required"),
    _tn("TN040", "Eastern Ghats and northern Tamil Nadu", "Guthirayan Peak", "Krishnagiri", "11", "6", "Hard", 1599, ("TN1", "TN2"), "Challenging Eastern Ghats summit", "Mountain", None, ("Endurance", "Mountain"), "Official Trek Tamil Nadu guided programme"),
    _tn("TN041", "Eastern Ghats and northern Tamil Nadu", "Renugambal Temple–Kullar Caves", "Tiruvannamalai", "12*", "6", "Easy*", None, ("TN1", "TN2"), "Caves and cultural landscape", "Caves, heritage", None, ("Caves", "Heritage"), "Difficulty and distance from older government atlas; confirm route"),
    _tn("TN042", "Eastern Ghats and northern Tamil Nadu", "Senbakam", "Tiruchirappalli", "—", "2", "Easy", 499, ("TN1", "TN2"), "Short nature exploration", "Forest", None, ("Beginner", "Family"), "Official Trek Tamil Nadu guided programme"),
    _tn("TN043", "Eastern Ghats and northern Tamil Nadu", "Mamarathu Solai", "Tiruchirappalli", "—", "—", "Moderate", None, ("TN1", "TN2"), "Forest nature trail", "Forest", None, ("Nature", "Exploration"), "Government portal confirmation required"),
    _tn("TN044", "Eastern Ghats and northern Tamil Nadu", "Loris Trail", "Dindigul", "—", "1", "Easy", 499, ("TN1", "TN2"), "Slender loris habitat", "Forest, wildlife", None, ("Wildlife", "Nature"), "Official Trek Tamil Nadu guided programme"),
    _tn("TN045", "Eastern Ghats and northern Tamil Nadu", "Kolli Hills", "Namakkal", "—", "—", "Route dependent", None, ("TN1", "TN3", "TN4"), "Mountain and waterfall landscapes", "Mountain, waterfall", None, ("Mountain", "Waterfall"), "Confirm permitted trail", linked_slug="kolli-hills-agaya-gangai-motorcycle-trek"),

    # =========================================================================
    # 3. KERALA (57 entries: KL001 - KL057)
    # 3.1 Wayanad and northern Kerala (KL001 - KL013)
    # =========================================================================
    _kl("KL001", "Wayanad and northern Kerala", "Chembra Peak", "Wayanad", "4–7", "3–4", "Moderate", ("KL1", "KL3"), "Heart-shaped lake and mountain grasslands", ("Mountain", "Photography"), "Do not assume summit access", note="KL001: Chembra tourist trekking access should not be described as unrestricted summit access.", linked_slug="wayanad-zipline-chembra-caves-safari"),
    _kl("KL002", "Wayanad and northern Kerala", "Banasura Hill", "Wayanad", "8–12", "5–7", "Hard", ("KL2",), "Mountain ranges and reservoir views", ("Endurance", "Mountain"), "Forest permission"),
    _kl("KL003", "Wayanad and northern Kerala", "Pakshipathalam", "Wayanad", "12–16", "6–8", "Hard", ("KL2",), "Rock caves and bird habitat", ("Wildlife", "Caves"), "Restricted forest access"),
    _kl("KL004", "Wayanad and northern Kerala", "Brahmagiri–Thirunelli", "Wayanad", "10–15", "6–8", "Hard", ("KL2",), "Mountain forest and pilgrimage region", ("Nature", "Spiritual"), "Forest permission"),
    _kl("KL005", "Wayanad and northern Kerala", "Edakkal Caves", "Wayanad", "1–2", "1–2", "Easy–Moderate", ("KL1",), "Ancient rock engravings", ("Heritage", "Caves"), "Visitor entry ticket", note="KL005 and KL007: Edakkal Caves and Ambukuthi Mala may overlap geographically.", linked_slug="wayanad-zipline-chembra-caves-safari"),
    _kl("KL006", "Wayanad and northern Kerala", "Kurumbalakotta", "Wayanad", "2–4", "1–2", "Easy", ("KL1",), "Sunrise and rolling hills", ("Sunrise", "Photography"), "Local access"),
    _kl("KL007", "Wayanad and northern Kerala", "Ambukuthi Mala", "Wayanad", "—", "—", "Moderate", ("KL2",), "Rocky hill landscape", ("Adventure",), "Possible overlap with Edakkal area", note="KL005 and KL007: Edakkal Caves and Ambukuthi Mala may overlap geographically."),
    _kl("KL008", "Wayanad and northern Kerala", "Thusharagiri", "Kozhikode", "Route dependent", "3–6", "Moderate–Hard", ("KL1", "KL3"), "Forest waterfalls", ("Waterfall", "Nature"), "Seasonal restrictions"),
    _kl("KL009", "Wayanad and northern Kerala", "Vellarimala", "Kozhikode", "15–20", "8–12", "Hard", ("KL2",), "Rugged mountain wilderness", ("Expert", "Endurance"), "Forest permission essential"),
    _kl("KL010", "Wayanad and northern Kerala", "Paithalmala", "Kannur", "5–7", "3–4", "Moderate", ("KL1", "KL3"), "Mountain grasslands", ("Mountain", "Photography"), "Ecotourism access check"),
    _kl("KL011", "Wayanad and northern Kerala", "Palakkayam Thattu", "Kannur", "2–4", "1–2", "Easy", ("KL1",), "Scenic hilltop and countryside", ("Family", "Photography"), "Designated visitor areas"),
    _kl("KL012", "Wayanad and northern Kerala", "Ranipuram", "Kasaragod", "4–6", "3–4", "Moderate", ("KL1", "KL3"), "Grasslands and forest", ("Nature", "Mountain"), "Ecotourism access check"),
    _kl("KL013", "Wayanad and northern Kerala", "Bekal Beach Walk", "Kasaragod", "3–5", "1–2", "Easy", ("KL1",), "Beach and fort landscape", ("Coastal", "Family"), "Public coastal access"),
    # 3.2 Munnar, Idukki and central Kerala (KL014 - KL029)
    _kl("KL014", "Munnar, Idukki and central Kerala", "Meesapulimala", "Munnar", "8–15", "5–8", "Hard", ("KL4",), "High-altitude grasslands and mountain ridges", ("Summit", "Endurance"), "KFDC package"),
    _kl("KL015", "Munnar, Idukki and central Kerala", "Chokramudi", "Munnar", "5–8", "3–5", "Moderate", ("KL2", "KL4"), "Rocky mountain peak", ("Mountain", "Photography"), "Approved guide and access check"),
    _kl("KL016", "Munnar, Idukki and central Kerala", "Lakshmi Hills", "Munnar", "6–10", "4–5", "Moderate", ("KL1",), "Tea gardens and mountain views", ("Plantation", "Photography"), "Estate access"),
    _kl("KL017", "Munnar, Idukki and central Kerala", "Chithirapuram Hills", "Munnar", "4–6", "2–3", "Moderate", ("KL1",), "Tea country and rolling hills", ("Nature", "Beginner"), "Local guide"),
    _kl("KL018", "Munnar, Idukki and central Kerala", "Kolukkumalai", "Kerala–Tamil Nadu border", "4–8", "3–5", "Moderate", ("KL1", "TN3"), "High-altitude tea plantations", ("Sunrise", "Plantation"), "Cross-border access", note="KL018: Kolukkumalai requires correct cross-border geographical classification (Kerala-Tamil Nadu border)."),
    _kl("KL019", "Munnar, Idukki and central Kerala", "Mathikettan Shola", "Idukki", "Route dependent", "4–6", "Moderate–Hard", ("KL2", "KL3"), "Protected shola forest", ("Rainforest", "Wildlife"), "Forest programme only"),
    _kl("KL020", "Munnar, Idukki and central Kerala", "Chinnar Wildlife Sanctuary", "Marayoor", "Route dependent", "2–5", "Moderate", ("KL2", "KL3"), "Dry forest and wildlife", ("Wildlife", "Nature"), "Authorised guide"),
    _kl("KL021", "Munnar, Idukki and central Kerala", "Thoovanam Waterfalls", "Marayoor", "6–8", "3–4", "Moderate", ("KL3",), "Forest waterfall", ("Waterfall", "Adventure"), "Sanctuary guide"),
    _kl("KL022", "Munnar, Idukki and central Kerala", "Ramakkalmedu", "Idukki", "2–4", "1–2", "Easy", ("KL1",), "Windy hilltop and valley views", ("Photography", "Family"), "Designated viewpoints"),
    _kl("KL023", "Munnar, Idukki and central Kerala", "Parunthumpara", "Idukki", "2–4", "1–2", "Easy", ("KL1",), "Grassland viewpoints", ("Nature", "Family"), "Cliff safety"),
    _kl("KL024", "Munnar, Idukki and central Kerala", "Illikkal Kallu", "Kottayam", "2–4", "1–3", "Moderate", ("KL1",), "Distinctive rocky peak", ("Photography", "Adventure"), "Restricted summit areas"),
    _kl("KL025", "Munnar, Idukki and central Kerala", "Vagamon Hills", "Idukki", "3–8", "2–4", "Easy–Moderate", ("KL1",), "Grasslands and pine landscapes", ("Family", "Nature"), "Designated trails"),
    _kl("KL026", "Munnar, Idukki and central Kerala", "Ulipooni", "Vagamon", "—", "—", "Moderate", ("KL2",), "Forest and plantation countryside", ("Offbeat", "Nature"), "Land and forest permissions"),
    _kl("KL027", "Munnar, Idukki and central Kerala", "Periyar Nature Walk", "Thekkady", "4–5", "3", "Easy", ("KL5",), "Guided wildlife observation", ("Wildlife", "Beginner"), "Reserve booking"),
    _kl("KL028", "Munnar, Idukki and central Kerala", "Periyar Border Hiking", "Thekkady", "10–15", "7–8", "Hard", ("KL5",), "Long wilderness hike", ("Wildlife", "Endurance"), "Reserve booking"),
    _kl("KL029", "Munnar, Idukki and central Kerala", "Periyar Tiger Trail", "Thekkady", "Route dependent", "1–2 days", "Hard", ("KL5",), "Overnight wilderness experience", ("Camping", "Wildlife", "Endurance"), "Reserve-organised programme"),
    # 3.3 Southern Kerala and Palakkad (KL030 - KL035)
    _kl("KL030", "Southern Kerala and Palakkad", "Agasthyarkoodam", "Thiruvananthapuram", "35–50", "2–3 days", "Hard", ("KL2", "KL3"), "Biodiversity-rich mountain wilderness", ("Endurance", "Wildlife", "Mountain"), "Seasonal government permit mandatory"),
    _kl("KL031", "Southern Kerala and Palakkad", "Ponmudi", "Thiruvananthapuram", "Route dependent", "2–4 hrs", "Moderate", ("KL1", "KL3"), "Mountain ridges and grasslands", ("Mountain", "Nature"), "Approved trails only"),
    _kl("KL032", "Southern Kerala and Palakkad", "Varayadumotta", "Thiruvananthapuram", "12–18", "7–10 hrs", "Hard", ("KL2",), "Challenging ridge and wildlife habitat", ("Wildlife", "Endurance"), "Special forest access confirmation"),
    _kl("KL033", "Southern Kerala and Palakkad", "Kallar–Meenmutty Falls", "Thiruvananthapuram", "4–6", "2–3 hrs", "Moderate", ("KL3",), "Forest streams and waterfalls", ("Waterfall", "Forest"), "Seasonal ecotourism access"),
    _kl("KL034", "Southern Kerala and Palakkad", "Dhoni Waterfalls", "Palakkad", "7–8", "3–4 hrs", "Moderate", ("KL1", "KL3"), "Forest waterfall and hill trails", ("Waterfall", "Forest"), "Forest ecotourism programme"),
    _kl("KL035", "Southern Kerala and Palakkad", "Nelliyampathy Hills", "Palakkad", "Route dependent", "3–6 hrs", "Moderate", ("KL1", "KL3"), "Mountain plantations and forest scenery", ("Plantation", "Nature"), "Estate and forest permissions"),
    # 6. Additional government-documented Kerala destinations (KL036 - KL057)
    _kl("KL036", "Additional Kerala Tourism Trekking Directory", "Aralam Wildlife Sanctuary", "Kannur", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Forest trekking (official Kerala Tourism trekking directory)", ("Forest", "Wildlife"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL037", "Additional Kerala Tourism Trekking Directory", "Arippa", "Thiruvananthapuram/Kollam region", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Forest exploration (official Kerala Tourism trekking directory)", ("Forest", "Exploration"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL038", "Additional Kerala Tourism Trekking Directory", "Bhoothathankettu", "Ernakulam", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Forest nature walk (official Kerala Tourism trekking directory)", ("Forest", "Nature"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL039", "Additional Kerala Tourism Trekking Directory", "Chimmony Wildlife Sanctuary", "Thrissur", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Wildlife trekking (official Kerala Tourism trekking directory)", ("Wildlife", "Forest"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL040", "Additional Kerala Tourism Trekking Directory", "Eravikulam National Park", "Idukki", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Mountain nature walks (official Kerala Tourism trekking directory)", ("Mountain", "Wildlife"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL041", "Additional Kerala Tourism Trekking Directory", "Gavi", "Pathanamthitta", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Wilderness exploration (official Kerala Tourism trekking directory)", ("Wilderness", "Forest"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL042", "Additional Kerala Tourism Trekking Directory", "Kakkayam", "Kozhikode", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Forest trekking (official Kerala Tourism trekking directory)", ("Forest", "Adventure"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL043", "Additional Kerala Tourism Trekking Directory", "Konni–Adavi", "Pathanamthitta", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Forest adventure (official Kerala Tourism trekking directory)", ("Forest", "Adventure"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL044", "Additional Kerala Tourism Trekking Directory", "Kottur", "Thiruvananthapuram", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Nature exploration (official Kerala Tourism trekking directory)", ("Nature", "Exploration"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL045", "Additional Kerala Tourism Trekking Directory", "Neyyar", "Thiruvananthapuram", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Wildlife trekking (official Kerala Tourism trekking directory)", ("Wildlife", "Forest"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL046", "Additional Kerala Tourism Trekking Directory", "Nedumkayam", "Malappuram", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Rainforest exploration (official Kerala Tourism trekking directory)", ("Rainforest", "Forest"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL047", "Additional Kerala Tourism Trekking Directory", "Palaruvi", "Kollam", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Waterfall nature trail (official Kerala Tourism trekking directory)", ("Waterfall", "Nature"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL048", "Additional Kerala Tourism Trekking Directory", "Pambadum Shola", "Idukki", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Shola forest trekking (official Kerala Tourism trekking directory)", ("Shola", "Rainforest"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL049", "Additional Kerala Tourism Trekking Directory", "Paniyeli Poru", "Ernakulam", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Riverside nature walking (official Kerala Tourism trekking directory)", ("Riverside", "Nature"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL050", "Additional Kerala Tourism Trekking Directory", "Parambikulam Tiger Reserve", "Palakkad", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Guided wilderness trekking (official Kerala Tourism trekking directory)", ("Wildlife", "Wilderness"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL051", "Additional Kerala Tourism Trekking Directory", "Peppara Wildlife Sanctuary", "Thiruvananthapuram", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Forest trekking (official Kerala Tourism trekking directory)", ("Wildlife", "Forest"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL052", "Additional Kerala Tourism Trekking Directory", "Shendurney", "Kollam", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Rainforest trekking (official Kerala Tourism trekking directory)", ("Rainforest", "Wildlife"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL053", "Additional Kerala Tourism Trekking Directory", "Silent Valley National Park", "Palakkad", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Regulated nature exploration (official Kerala Tourism trekking directory)", ("Rainforest", "Wildlife"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL054", "Additional Kerala Tourism Trekking Directory", "Siruvani", "Palakkad", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Forest nature trails (official Kerala Tourism trekking directory)", ("Forest", "Nature"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL055", "Additional Kerala Tourism Trekking Directory", "Thattekkad", "Ernakulam", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Birdwatching trails (official Kerala Tourism trekking directory)", ("Wildlife", "Birding"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL056", "Additional Kerala Tourism Trekking Directory", "Thenmala", "Kollam", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Ecotourism adventure (official Kerala Tourism trekking directory)", ("Adventure", "Nature"), "Specific bookable trail, duration and access rules need to be obtained"),
    _kl("KL057", "Additional Kerala Tourism Trekking Directory", "Abhayaranyam", "Ernakulam", None, None, "Route dependent", ("KL1", "KL2", "KL3"), "Nature exploration (official Kerala Tourism trekking directory)", ("Nature", "Forest"), "Specific bookable trail, duration and access rules need to be obtained"),

    # =========================================================================
    # 4. ANDHRA PRADESH (25 entries: AP001 - AP025)
    # 4.1 Rayalaseema and southern Andhra Pradesh (AP001 - AP015)
    # =========================================================================
    _ap("AP001", "Rayalaseema and southern Andhra Pradesh", "Gandikota Gorge", "Kadapa", "280 km", "3–5", "2–3", "Easy–Moderate", ("AP1",), "Pennar river gorge and historic fort", ("Canyon", "Heritage", "Photography"), "Designated areas"),
    _ap("AP002", "Rayalaseema and southern Andhra Pradesh", "Ahobilam Nava Narasimha", "Nandyal", "350 km", "10–15", "6–8", "Moderate–Hard", ("AP1", "AP2"), "Forest temples and pilgrimage routes", ("Spiritual", "Forest"), "Route-specific permission"),
    _ap("AP003", "Rayalaseema and southern Andhra Pradesh", "Ugra Stambham", "Ahobilam", "350 km", "5–8", "4–5", "Hard", ("AP1", "AP2"), "Steep sacred mountain", ("Spiritual", "Endurance"), "Local guide and access check"),
    _ap("AP004", "Rayalaseema and southern Andhra Pradesh", "Horsley Hills", "Madanapalle", "165 km", "3–5", "2–3", "Easy", ("AP1",), "Hill station and forest views", ("Family", "Beginner"), "Visitor trails", linked_slug="horsley-hills-hill-station-viewpoints-nature-walk-short-hikes-52"),
    _ap("AP005", "Rayalaseema and southern Andhra Pradesh", "Nagari Nose", "Chittoor region", "270 km", "—", "—", "Moderate", ("AP2",), "Distinctive rocky mountain", ("Adventure", "Photography"), "Permission check", note="AP005 and AP006: Nagari Nose and Nagari Summit require route differentiation."),
    _ap("AP006", "Rayalaseema and southern Andhra Pradesh", "Nagari Summit", "Chittoor region", "270 km", "—", "—", "Hard", ("AP2",), "Mountain summit exploration", ("Endurance",), "Possible duplicate of AP005", note="AP005 and AP006: Nagari Nose and Nagari Summit require route differentiation."),
    _ap("AP007", "Rayalaseema and southern Andhra Pradesh", "Talakona Waterfalls", "Tirupati", "250 km", "3–5", "2–3", "Moderate", ("AP2",), "Forest waterfall", ("Waterfall", "Family"), "Ecotourism entry"),
    _ap("AP008", "Rayalaseema and southern Andhra Pradesh", "Tada Falls", "Tirupati district", "330 km", "6–10", "4–5", "Moderate", ("AP2",), "Streams and rocky waterfall trail", ("Waterfall", "Adventure"), "Seasonal forest access"),
    _ap("AP009", "Rayalaseema and southern Andhra Pradesh", "Kailasakona Falls", "Tirupati district", "290 km", "1–3", "1–2", "Easy", ("AP1",), "Waterfall and temple landscape", ("Family", "Spiritual"), "Visitor access"),
    _ap("AP010", "Rayalaseema and southern Andhra Pradesh", "Seshachalam Hills", "Tirupati", "250 km", "—", "—", "Hard", ("AP2",), "Protected Eastern Ghats wilderness", ("Wildlife", "Forest"), "Do not publish without approval"),
    _ap("AP011", "Rayalaseema and southern Andhra Pradesh", "Srivari Mettu", "Tirupati", "250 km", "2–3", "2–3", "Moderate", ("AP3",), "Pilgrimage stairway", ("Spiritual", "Fitness"), "TTD timings"),
    _ap("AP012", "Rayalaseema and southern Andhra Pradesh", "Alipiri Footpath", "Tirupati", "250 km", "9–11", "3–5", "Moderate", ("AP3",), "Long pilgrimage walking route", ("Spiritual", "Endurance"), "TTD timings"),
    _ap("AP013", "Rayalaseema and southern Andhra Pradesh", "Penukonda Fort", "Sri Sathya Sai", "140 km", "3–5", "2–3", "Moderate", ("AP1",), "Historic hill fort", ("Heritage", "Photography"), "Local access"),
    _ap("AP014", "Rayalaseema and southern Andhra Pradesh", "Gooty Fort", "Anantapur", "270 km", "3–4", "2–3", "Moderate", ("AP1",), "Fortified rocky hill", ("Heritage", "Adventure"), "Local access"),
    _ap("AP015", "Rayalaseema and southern Andhra Pradesh", "Udayagiri Fort", "Nellore", "370 km", "5–8", "3–5", "Moderate–Hard", ("AP1", "AP2"), "Historic mountain fort", ("Heritage", "Endurance"), "Access confirmation"),
    # 4.2 Central and northern Andhra Pradesh (AP016 - AP025)
    _ap("AP016", "Central and northern Andhra Pradesh", "Kondaveedu Fort", "Palnadu", None, "3–5", "2–3", "Moderate", ("AP1",), "Hill fort and Eastern Ghats views", ("History", "Photography"), "Monument access"),
    _ap("AP017", "Central and northern Andhra Pradesh", "Kondapalli Fort", "Vijayawada", None, "2–4", "2–3", "Easy–Moderate", ("AP1",), "Historic fort and forest landscape", ("History", "Family"), "Visitor timings"),
    _ap("AP018", "Central and northern Andhra Pradesh", "Jindhagada Peak", "Araku region", None, "12–18", "7–10", "Hard", ("AP2",), "Remote Eastern Ghats mountain", ("Endurance", "Offbeat"), "Forest and local approval"),
    _ap("AP019", "Central and northern Andhra Pradesh", "Madagada Hills", "Araku", None, "4–6", "2–4", "Moderate", ("AP1", "AP2"), "Mountain grasslands and tribal landscape", ("Nature", "Photography"), "Community and land access"),
    _ap("AP020", "Central and northern Andhra Pradesh", "Galikonda", "Araku", None, "6–10", "4–6", "Moderate–Hard", ("AP2",), "High mountain and valley views", ("Mountain", "Adventure"), "Confirm legal trail"),
    _ap("AP021", "Central and northern Andhra Pradesh", "Vanjangi Hills", "Paderu", None, "3–5", "2–3", "Moderate", ("AP1",), "Sunrise and cloud-covered valleys", ("Sunrise", "Photography"), "Local access"),
    _ap("AP022", "Central and northern Andhra Pradesh", "Lambasingi Hills", "Chintapalli", None, "Route dependent", "2–4", "Moderate", ("AP1", "AP2"), "Misty mountain countryside", ("Nature", "Camping"), "Private land and forest access"),
    _ap("AP023", "Central and northern Andhra Pradesh", "Kambalakonda Forest Trail", "Visakhapatnam", None, "3–6", "2–3", "Moderate", ("AP2",), "Wildlife sanctuary and nature trails", ("Wildlife", "Nature"), "Official sanctuary access", note="AP023 and AP024: Possible naming or location duplication."),
    _ap("AP024", "Central and northern Andhra Pradesh", "Kambhamkonda Hill", "Visakhapatnam", None, "—", "—", "Moderate", ("AP2",), "Forested hill landscape", ("Nature", "Adventure"), "Verify possible AP023 overlap", note="AP023 and AP024: Possible naming or location duplication."),
    _ap("AP025", "Central and northern Andhra Pradesh", "Nallamala Forest Trails", "Srisailam region", None, "Route dependent", "3–6", "Moderate–Hard", ("AP2",), "Tiger reserve and forest wilderness", ("Wildlife", "Exploration"), "Approved forest programmes only"),

    # =========================================================================
    # 5. TELANGANA (20 entries: TS001 - TS020)
    # 5.1 Hyderabad and surrounding districts (TS001 - TS011)
    # =========================================================================
    _ts("TS001", "Hyderabad and surrounding districts", "Ananthagiri Hills", "Vikarabad", "80 km", "4–8", "2–4", "Moderate", ("TS1", "TS2"), "Forested hills and nature trails", ("Nature", "Camping"), "Approved routes"),
    _ts("TS002", "Hyderabad and surrounding districts", "Rachakonda Fort", "Yadadri Bhuvanagiri", "65 km", "4–6", "3–4", "Moderate", ("TS1",), "Historic ruins and granite hills", ("Heritage", "Adventure"), "Local access"),
    _ts("TS003", "Hyderabad and surrounding districts", "Bhongir Fort", "Yadadri Bhuvanagiri", "50 km", "2–3", "2–3", "Moderate", ("TS1",), "Granite monolith and fort", ("History", "Photography"), "Visitor access"),
    _ts("TS004", "Hyderabad and surrounding districts", "Koilkonda Fort", "Mahabubnagar", "130 km", "4–6", "3–4", "Moderate", ("TS1",), "Fort walls and rocky terrain", ("Heritage", "Fitness"), "Local access"),
    _ts("TS005", "Hyderabad and surrounding districts", "Khilla Ghanpur", "Wanaparthy", "120 km", "3–5", "2–3", "Moderate", ("TS1",), "Historic hill fort", ("Heritage", "Exploration"), "Local access"),
    _ts("TS006", "Hyderabad and surrounding districts", "Devarakonda Fort", "Nalgonda", "110 km", "3–5", "2–3", "Moderate", ("TS1",), "Fort ruins and countryside views", ("Heritage", "Adventure"), "Local access"),
    _ts("TS007", "Hyderabad and surrounding districts", "Medak Fort", "Medak", "100 km", "2–3", "1–2", "Easy–Moderate", ("TS1",), "Hilltop fort", ("Heritage", "Family"), "Visitor access"),
    _ts("TS008", "Hyderabad and surrounding districts", "Golconda Fort", "Hyderabad", "12 km", "2–4", "2–3", "Easy", ("TS1",), "Historic fort complex", ("Heritage", "Family"), "Monument ticket"),
    _ts("TS009", "Hyderabad and surrounding districts", "Moula Ali Hill", "Hyderabad", "15 km", "1–2", "1–2", "Easy", ("TS1",), "Hill shrine and city views", ("Spiritual", "Fitness"), "Shrine timings"),
    _ts("TS010", "Hyderabad and surrounding districts", "Khajaguda Rock Trails", "Hyderabad", "15 km", "2–4", "2–3", "Moderate", (), "Urban granite boulders", ("Bouldering", "Photography"), "Local authorities: Land access verification"),
    _ts("TS011", "Hyderabad and surrounding districts", "Durgam Cheruvu Rock Trails", "Hyderabad", "15 km", "2–4", "1–2", "Easy", (), "Lake and urban rocky landscape", ("Nature", "Family"), "Local authorities: Designated public paths"),
    # 5.2 Forest and waterfall treks (TS012 - TS020)
    _ts("TS012", "Forest and waterfall treks", "Mallela Theertham", "Nagarkurnool", "180 km", "1–3", "1–2", "Moderate", ("TS2",), "Forest waterfall and stairway descent", ("Waterfall", "Nature"), "Seasonal access"),
    _ts("TS013", "Forest and waterfall treks", "Amrabad Forest Trails", "Nagarkurnool", "180 km", "Route dependent", "—", "Moderate", ("TS2",), "Tiger reserve wilderness", ("Wildlife", "Forest"), "Official programme only"),
    _ts("TS014", "Forest and waterfall treks", "Farahabad Nature Trails", "Nagarkurnool", "190 km", "Route dependent", "—", "Moderate", ("TS2",), "Forest plateau and viewpoints", ("Wildlife", "Photography"), "Reserve restrictions"),
    _ts("TS015", "Forest and waterfall treks", "Kuntala Waterfalls", "Adilabad", "260 km", "1–3", "1–2", "Easy–Moderate", ("TS1", "TS2"), "Large waterfall and forest landscape", ("Waterfall", "Family"), "Designated visitor areas"),
    _ts("TS016", "Forest and waterfall treks", "Pochera Waterfalls", "Adilabad", "250 km", "1–2", "1–2", "Easy", ("TS1",), "Waterfall and rocky landscape", ("Waterfall", "Photography"), "Visitor access"),
    _ts("TS017", "Forest and waterfall treks", "Gayatri Waterfalls", "Adilabad", "270 km", "4–8", "3–5", "Moderate–Hard", ("TS2",), "Remote waterfall and forest trail", ("Waterfall", "Adventure"), "Guide and permission check"),
    _ts("TS018", "Forest and waterfall treks", "Bogatha Waterfalls", "Mulugu", "280 km", "1–3", "1–2", "Easy", ("TS1", "TS2"), "Broad waterfall and forest scenery", ("Waterfall", "Family"), "Seasonal access"),
    _ts("TS019", "Forest and waterfall treks", "Eturnagaram Forest Trails", "Mulugu", "260 km", "Route dependent", "—", "Moderate", ("TS2",), "Wildlife sanctuary landscape", ("Wildlife", "Forest"), "Approved forest programmes"),
    _ts("TS020", "Forest and waterfall treks", "Pandavula Gutta", "Jayashankar Bhupalpally", "220 km", "3–5", "2–4", "Moderate", ("TS1", "TS2"), "Rock formations and ancient rock art", ("Heritage", "Geology", "Adventure"), "Guided access confirmation"),
)


DDL_SQL = """
CREATE TABLE IF NOT EXISTS south_india_trekking_portals (
    portal_id TEXT PRIMARY KEY,
    state TEXT NOT NULL,
    portal_name TEXT NOT NULL,
    website_url TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS south_india_trekking_catalogue (
    trek_code TEXT PRIMARY KEY,
    state TEXT NOT NULL,
    subregion TEXT NOT NULL,
    title TEXT NOT NULL,
    location_or_district TEXT NOT NULL,
    from_hub_km TEXT,
    trek_distance_km TEXT,
    duration_text TEXT,
    difficulty TEXT NOT NULL,
    official_fee_inr INTEGER,
    highlights TEXT NOT NULL,
    terrain TEXT,
    route_type TEXT,
    tags TEXT[] NOT NULL DEFAULT '{}',
    portal_ids TEXT[] NOT NULL DEFAULT '{}',
    portal_urls JSONB NOT NULL DEFAULT '{}'::jsonb,
    access_considerations TEXT NOT NULL,
    data_quality_note TEXT,
    catalogue_status TEXT NOT NULL,
    linked_experience_slug TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""


def main() -> None:
    assert len(TREKS_207) == 207, f"Expected 207 treks, got {len(TREKS_207)}"
    url = get_settings().database_url.replace("postgresql+psycopg://", "postgresql://")

    with psycopg.connect(url) as conn:
        with conn.cursor() as cur:
            cur.execute(DDL_SQL)

            for pid, (state, name, website) in PORTAL_DIRECTORY.items():
                cur.execute(
                    """
                    INSERT INTO south_india_trekking_portals (portal_id, state, portal_name, website_url)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (portal_id) DO UPDATE SET
                        state = EXCLUDED.state,
                        portal_name = EXCLUDED.portal_name,
                        website_url = EXCLUDED.website_url
                    """,
                    (pid, state, name, website),
                )

            verified_linked = 0
            official_tn = 0
            candidate_unverified = 0
            unverified_synced = 0

            for spec in TREKS_207:
                portal_map = {
                    pid: PORTAL_DIRECTORY[pid][2]
                    for pid in spec.portal_ids
                    if pid in PORTAL_DIRECTORY
                }
                if spec.linked_experience_slug:
                    cat_status = "VERIFIED_IN_EXPERIENCES"
                    verified_linked += 1
                elif spec.official_fee_inr is not None and spec.state == "Tamil Nadu":
                    cat_status = "OFFICIAL_GOVT_CATALOGUE"
                    official_tn += 1
                else:
                    cat_status = "CANDIDATE_UNVERIFIED"
                    candidate_unverified += 1

                cur.execute(
                    """
                    INSERT INTO south_india_trekking_catalogue (
                        trek_code, state, subregion, title, location_or_district,
                        from_hub_km, trek_distance_km, duration_text, difficulty,
                        official_fee_inr, highlights, terrain, route_type,
                        tags, portal_ids, portal_urls, access_considerations,
                        data_quality_note, catalogue_status, linked_experience_slug
                    )
                    VALUES (
                        %s, %s, %s, %s, %s,
                        %s, %s, %s, %s,
                        %s, %s, %s, %s,
                        %s, %s, %s::jsonb, %s,
                        %s, %s, %s
                    )
                    ON CONFLICT (trek_code) DO UPDATE SET
                        state = EXCLUDED.state,
                        subregion = EXCLUDED.subregion,
                        title = EXCLUDED.title,
                        location_or_district = EXCLUDED.location_or_district,
                        from_hub_km = EXCLUDED.from_hub_km,
                        trek_distance_km = EXCLUDED.trek_distance_km,
                        duration_text = EXCLUDED.duration_text,
                        difficulty = EXCLUDED.difficulty,
                        official_fee_inr = EXCLUDED.official_fee_inr,
                        highlights = EXCLUDED.highlights,
                        terrain = EXCLUDED.terrain,
                        route_type = EXCLUDED.route_type,
                        tags = EXCLUDED.tags,
                        portal_ids = EXCLUDED.portal_ids,
                        portal_urls = EXCLUDED.portal_urls,
                        access_considerations = EXCLUDED.access_considerations,
                        data_quality_note = EXCLUDED.data_quality_note,
                        catalogue_status = EXCLUDED.catalogue_status,
                        linked_experience_slug = EXCLUDED.linked_experience_slug,
                        updated_at = NOW()
                    """,
                    (
                        spec.trek_code,
                        spec.state,
                        spec.subregion,
                        spec.title,
                        spec.location_or_district,
                        spec.from_hub_km,
                        spec.trek_distance_km,
                        spec.duration_text,
                        spec.difficulty,
                        spec.official_fee_inr,
                        spec.highlights,
                        spec.terrain,
                        spec.route_type,
                        list(spec.tags),
                        list(spec.portal_ids),
                        json.dumps(portal_map),
                        spec.access_considerations,
                        spec.data_quality_note,
                        cat_status,
                        spec.linked_experience_slug,
                    ),
                )

                # Sync non-linked candidate treks into experiences_unverified so they remain
                # tracked as candidate leads until route-level access & safety are verified.
                if not spec.linked_experience_slug:
                    unv_slug = f"trek-{spec.trek_code.lower()}-{''.join(ch if ch.isalnum() else '-' for ch in spec.title.lower()).strip('-')}"[:110]
                    portal_str = ", ".join(f"{pid} ({PORTAL_DIRECTORY[pid][2]})" for pid in spec.portal_ids if pid in PORTAL_DIRECTORY) or "Local authority"
                    reason = (
                        f"Candidate trek ({spec.trek_code}, {spec.state} — {spec.difficulty}). "
                        f"{spec.access_considerations}."
                        + (f" Official fee listed: ₹{spec.official_fee_inr}." if spec.official_fee_inr else " Route-level GPS, current fees, and operational status unverified.")
                    )
                    checklist = (
                        f"Portals: {portal_str}. "
                        f"Verify permitted trailhead, current slot/fee, guide requirement, and seasonal access."
                        + (f" Note: {spec.data_quality_note}" if spec.data_quality_note else "")
                    )
                    cur.execute(
                        """
                        INSERT INTO experiences_unverified (
                            slug, title, cluster, category, locality,
                            address_or_location, contact, reason_unverified, verification_checklist
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (slug) DO UPDATE SET
                            title = EXCLUDED.title,
                            cluster = EXCLUDED.cluster,
                            category = EXCLUDED.category,
                            locality = EXCLUDED.locality,
                            address_or_location = EXCLUDED.address_or_location,
                            contact = EXCLUDED.contact,
                            reason_unverified = EXCLUDED.reason_unverified,
                            verification_checklist = EXCLUDED.verification_checklist,
                            updated_at = NOW()
                        """,
                        (
                            unv_slug,
                            f"{spec.title} ({spec.trek_code})",
                            f"South India Trekking — {spec.state}",
                            "adventure",
                            spec.location_or_district,
                            f"{spec.location_or_district}, {spec.state}" + (f" ({spec.from_hub_km})" if spec.from_hub_km else ""),
                            portal_str,
                            reason,
                            checklist,
                        ),
                    )
                    unverified_synced += 1

        conn.commit()
        with conn.cursor() as cur:
            cur.execute("SELECT state, COUNT(*) FROM south_india_trekking_catalogue GROUP BY state ORDER BY state")
            by_state = cur.fetchall()
            cur.execute("SELECT COUNT(*) FROM south_india_trekking_catalogue")
            total_cat = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM experiences_unverified")
            total_unv = cur.fetchone()[0]

    print(
        "South India Trekking Master Catalogue seed result:",
        {
            "total_catalogue": total_cat,
            "by_state": dict(by_state),
            "verified_linked": verified_linked,
            "official_tn_priced": official_tn,
            "candidate_unverified": candidate_unverified,
            "unverified_table_synced": unverified_synced,
            "total_experiences_unverified": total_unv,
        },
    )


if __name__ == "__main__":
    main()
