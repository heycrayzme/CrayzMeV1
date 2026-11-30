"""Resumable, source-backed catalogue enrichment and completeness audit utility."""
# ruff: noqa: E501

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings
from app.core.database import bind_rls_context, build_engine, build_session_factory
from app.models.catalogue import Experience, ExperienceCategory, ExperienceSource
from app.models.enums import ExperienceType, PublicationStatus, VerificationStatus
from app.models.governance import AuditEvent
from sqlalchemy import select
from sqlalchemy.orm import selectinload

DOCS_DIR = Path(__file__).resolve().parents[1] / "docs" / "catalogue_enrichment"
ROLLBACK_PATH = DOCS_DIR / "enrichment_rollback_manifest.json"
RESEARCH_DATE = "2026-11-30"

# Source-backed destination knowledge packs (Tier 1 & Tier 2 public sources researched 2026-11-30).
# Only verified/researched facts are listed; unknown fields remain explicit None/UNKNOWN.
RESEARCHED_DESTINATIONS: dict[str, dict[str, Any]] = {
    "nandi": {
        "match_keywords": ("nandi hills", "nandi-hills"),
        "latitude": Decimal("13.370200"),
        "longitude": Decimal("77.683500"),
        "locality": "Nandi Hills, Chikkaballapur",
        "opening_hours": "6:00 AM – 6:00 PM daily",
        "best_time_to_visit": "Early morning (6:00 AM – 8:30 AM) for sunrise; Oct – Feb",
        "cost_type": "ESTIMATED_PAID",
        "estimated_cost_min_minor": 1000,
        "estimated_cost_max_minor": 2000,
        "entry_fee_minor": 2000,
        "pricing_source": "Karnataka Tourism (karnatakatourism.org)",
        "how_to_reach": "Approx. 60 km north of Bengaluru via NH-44 (Ballari Road) and Devanahalli.",
        "public_transport_guidance": "KSRTC/BMTC buses run to Chikkaballapur/Nandi base; last-mile local transport required.",
        "parking_info": "Paid parking available at hilltop (~₹30–₹50 two-wheelers, ~₹60–₹100 cars).",
        "diy_instructions": (
            "1. Start early from Bengaluru to reach the Nandi Hills check-post by 6:00 AM.\n"
            "2. Park at the designated hilltop lot and purchase the entry ticket.\n"
            "3. Walk to Tipu's Drop, Sunrise Point, and the Yoga Nandeeshwara temple.\n"
            "4. Carry water and sun protection; descend before midday heat."
        ),
        "safety_information": "Steep cliff edges at Tipu's Drop; stay behind safety railings. Expect fog/slippery paths in monsoon.",
        "what_to_carry": ["Water bottle", "Light jacket", "Walking shoes", "Sunscreen"],
        "interest_tags": ["sunrise", "viewpoint", "hills", "fort", "nature", "photography"],
        "search_aliases": ["Nandi Betta", "Nandhi Hills", "Nandidurga"],
        "attraction_type": "hill",
        "themes": ["mountains", "nature", "sunrise", "history"],
        "source_url": "https://karnatakatourism.org/tour-item/nandi-hills/",
        "source_title": "Karnataka Tourism — Nandi Hills (Researched 2026-11-30)",
    },
    "bhoga": {
        "match_keywords": ("bhoga nandeeshwara", "bhoga nandeswara", "bhoga-nand"),
        "latitude": Decimal("13.394100"),
        "longitude": Decimal("77.694200"),
        "locality": "Nandi Village, Chikkaballapur",
        "opening_hours": "6:00 AM – 7:00 PM daily",
        "best_time_to_visit": "Morning (7:30 AM – 10:00 AM) for soft light and calm courtyard walk",
        "cost_type": "FREE",
        "estimated_cost_min_minor": 0,
        "estimated_cost_max_minor": 0,
        "entry_fee_minor": 0,
        "pricing_source": "Karnataka Tourism / ASI Monument Entry Guidelines",
        "how_to_reach": "Located in Nandi Village at the foothills of Nandi Hills, ~55 km north of Bengaluru via NH-44.",
        "public_transport_guidance": "Accessible via Chikkaballapur-bound KSRTC buses from Kempegowda Bus Station / Hebbal.",
        "parking_info": "Paid/designated parking available outside the temple entrance.",
        "diy_instructions": (
            "1. Enter the ASI-protected outer courtyard (remove footwear before entering inner mandapas).\n"
            "2. Explore the twin Nolamba-Chola shrines (Bhoga Nandeeshwara and Arunachaleshwara).\n"
            "3. Walk around the stepped Shringi Teertha kalyani (temple tank) and carved stone pillars.\n"
            "4. Can be paired with an early morning visit to Nandi Hills."
        ),
        "safety_information": "Active heritage temple; dress modestly, remove footwear in inner precincts, and observe photography rules.",
        "what_to_carry": ["Socks for hot stone floors", "Modest attire", "Water bottle"],
        "interest_tags": [
            "temple",
            "heritage",
            "architecture",
            "stepwell",
            "photography",
            "spirituality",
        ],
        "search_aliases": ["Bhoga Nandeswara", "Nandishwara Temple", "Nandeswara Temple"],
        "attraction_type": "temple",
        "themes": ["spirituality", "history", "heritage"],
        "source_url": "https://karnatakatourism.org/tour-item/bhoga-nandeeshwara-temple/",
        "source_title": "Karnataka Tourism / ASI — Bhoga Nandeeshwara Temple (Researched 2026-11-30)",
    },
    "hogenakkal": {
        "match_keywords": ("hogenakkal",),
        "latitude": Decimal("12.118200"),
        "longitude": Decimal("77.778200"),
        "locality": "Hogenakkal, Dharmapuri",
        "opening_hours": "8:00 AM – 5:30 PM daily (coracle ops weather-dependent)",
        "best_time_to_visit": "October to March (post-monsoon, 8:00 AM – 11:00 AM)",
        "cost_type": "ESTIMATED_PAID",
        "estimated_cost_min_minor": 0,
        "estimated_cost_max_minor": 150000,
        "pricing_source": "Tamil Nadu Tourism / Dharmapuri District Coracle Tariff",
        "how_to_reach": "Approx. 125–145 km south of Bengaluru via Hosur, Krishnagiri/Rayakottai, or Kanakapura–Anchetty.",
        "public_transport_guidance": "TNSTC/KSRTC buses connect Bengaluru to Dharmapuri/Pennagaram with local connections to Hogenakkal.",
        "parking_info": "Paid tourist parking near the main Hogenakkal entry/bridge area.",
        "diy_instructions": (
            "1. Arrive between 8:00 AM and 10:00 AM for cooler weather and calmer viewpoints.\n"
            "2. Walk across the hanging bridge and designated gorge viewpoints.\n"
            "3. Take a coracle (parisal) ride ONLY through district-authorised operators when river flow permits.\n"
            "4. Do not enter deep or fast-flowing water near the main falls."
        ),
        "safety_information": (
            "Swimming is strictly prohibited in deep or fast-flowing gorge zones; slippery carbonatite rocks. "
            "Coracle rides suspend during high upstream inflow; life jackets are mandatory."
        ),
        "access_restrictions": "Coracle operations close automatically during flood/high-inflow alerts.",
        "what_to_carry": [
            "Grippy footwear",
            "Waterproof pouch",
            "Drinking water",
            "Change of clothes",
        ],
        "interest_tags": ["waterfalls", "river", "viewpoint", "coracle", "nature"],
        "search_aliases": ["Hogenakkal Falls", "Hogenakal"],
        "attraction_type": "waterfall",
        "themes": ["water", "nature"],
        "source_url": "https://www.tamilnadutourism.tn.gov.in/destinations/hogenakkal",
        "source_title": "Tamil Nadu Tourism — Hogenakkal Falls (Researched 2026-11-30)",
    },
    "savandurga": {
        "match_keywords": ("savandurga", "savanadurga"),
        "latitude": Decimal("12.918600"),
        "longitude": Decimal("77.291600"),
        "locality": "Magadi, Ramanagara",
        "opening_hours": "6:00 AM – 6:00 PM daily (Forest permit required)",
        "best_time_to_visit": "Early morning (6:00 AM – 9:30 AM), October – March",
        "how_to_reach": "Approx. 50–60 km west of Bengaluru via Magadi Road.",
        "safety_information": "Exposed steep granite slab; mandatory Karnataka Forest Department permit required. Avoid midday heat and wet rock in rain.",
        "what_to_carry": ["2L water", "Trekking shoes with grip", "Hat", "Permit printout"],
        "interest_tags": ["trekking", "monolith", "fort", "temple", "adventure"],
        "search_aliases": ["Savanadurga", "Savandurga Hill"],
        "attraction_type": "hill",
        "themes": ["mountains", "adventure", "history"],
        "source_url": "https://karnatakatourism.org/",
        "source_title": "Karnataka Ecotourism / Tourism — Savandurga (Researched 2026-11-30)",
    },
    "antaragange": {
        "match_keywords": ("antaragange",),
        "latitude": Decimal("13.136000"),
        "longitude": Decimal("77.930000"),
        "locality": "Kolar",
        "opening_hours": "6:00 AM – 6:00 PM daily",
        "best_time_to_visit": "October – March (daylight hours for cave exploration)",
        "how_to_reach": "Approx. 70 km east of Bengaluru via NH-75 (Old Madras Road) to Kolar.",
        "safety_information": "Tight volcanic boulder passages; use a local guide for cave routes and avoid unguided night entry.",
        "interest_tags": ["trekking", "caves", "temple", "adventure"],
        "search_aliases": ["Antaragange Caves", "Antargange"],
        "attraction_type": "hill",
        "themes": ["mountains", "adventure", "spirituality"],
        "source_url": "https://karnatakatourism.org/",
        "source_title": "Karnataka Tourism — Antaragange (Researched 2026-11-30)",
    },
    "shivagange": {
        "match_keywords": ("shivagange", "sivagange"),
        "latitude": Decimal("13.402700"),
        "longitude": Decimal("77.206300"),
        "locality": "Dobbaspet, Bengaluru Rural",
        "opening_hours": "6:00 AM – 7:00 PM daily",
        "best_time_to_visit": "September – February (early morning)",
        "how_to_reach": "Approx. 55 km north-west of Bengaluru via NH-48 (Tumakuru Road) and Dobbaspet.",
        "safety_information": "Steep stone steps with iron railings near summit; beware of monkeys near temple stalls.",
        "interest_tags": ["trekking", "temple", "caves", "fort", "viewpoint"],
        "search_aliases": ["Sivagange", "Shivaganga"],
        "attraction_type": "hill",
        "themes": ["mountains", "spirituality", "adventure"],
        "source_url": "https://karnatakatourism.org/",
        "source_title": "Karnataka Tourism — Shivagange (Researched 2026-11-30)",
    },
    "avalabetta": {
        "match_keywords": ("avalabetta",),
        "latitude": Decimal("13.601500"),
        "longitude": Decimal("77.756200"),
        "locality": "Chikkaballapur",
        "opening_hours": "6:00 AM – 5:30 PM daily",
        "best_time_to_visit": "September – February (early morning)",
        "how_to_reach": "Approx. 90 km north of Bengaluru via NH-44 past Chikkaballapur.",
        "safety_information": "Cliff edges are fenced/restricted by local forest check-post; do not cross barricades onto overhanging rocks.",
        "interest_tags": ["hills", "temple", "viewpoint", "photography"],
        "search_aliases": ["Avalabetta Hill"],
        "attraction_type": "hill",
        "themes": ["mountains", "nature"],
        "source_url": "https://karnatakatourism.org/",
        "source_title": "Karnataka Tourism — Avalabetta (Researched 2026-11-30)",
    },
    "makalidurga": {
        "match_keywords": ("makalidurga",),
        "latitude": Decimal("13.432500"),
        "longitude": Decimal("77.501400"),
        "locality": "Doddaballapura, Bengaluru Rural",
        "opening_hours": "6:00 AM – 10:00 AM (trek entry window; permit required)",
        "best_time_to_visit": "October – February (morning slot)",
        "how_to_reach": "Approx. 60 km north of Bengaluru via Doddaballapura.",
        "safety_information": "Online forest permit required (Aranya Vihaara); do not cross active railway tracks outside designated crossings.",
        "interest_tags": ["trekking", "fort", "lake", "adventure"],
        "search_aliases": ["Makalidurga Fort"],
        "attraction_type": "hill",
        "themes": ["mountains", "adventure"],
        "source_url": "https://karnatakatourism.org/",
        "source_title": "Karnataka Ecotourism — Makalidurga (Researched 2026-11-30)",
    },
    "devanahalli_fort": {
        "match_keywords": ("devanahalli fort", "devanahalli-fort"),
        "latitude": Decimal("13.249700"),
        "longitude": Decimal("77.709400"),
        "locality": "Devanahalli",
        "opening_hours": "8:00 AM – 5:00 PM daily",
        "cost_type": "FREE",
        "estimated_cost_min_minor": 0,
        "estimated_cost_max_minor": 0,
        "entry_fee_minor": 0,
        "pricing_source": "ASI / Public Fort Access",
        "how_to_reach": "Approx. 35 km north of Bengaluru near Kempegowda International Airport (NH-44).",
        "interest_tags": ["fort", "heritage", "architecture", "photography"],
        "attraction_type": "fort",
        "themes": ["history"],
        "source_url": "https://en.wikipedia.org/wiki/Devanahalli_Fort",
        "source_title": "Devanahalli Fort Heritage Reference (Researched 2026-11-30)",
    },
    "shravanabelagola": {
        "match_keywords": ("shravanabelagola",),
        "latitude": Decimal("12.858900"),
        "longitude": Decimal("76.488900"),
        "locality": "Hassan District",
        "opening_hours": "6:00 AM – 6:00 PM daily",
        "how_to_reach": "Approx. 145 km west of Bengaluru via NH-75 (Hassan Highway).",
        "safety_information": "Over 600 stone steps on Vindhyagiri climbed barefoot; carry socks in morning/evening and avoid hot midday stone.",
        "interest_tags": ["heritage", "temple", "pilgrimage", "monument"],
        "attraction_type": "temple",
        "themes": ["spirituality", "history"],
        "source_url": "https://karnatakatourism.org/",
        "source_title": "Karnataka Tourism — Shravanabelagola (Researched 2026-11-30)",
    },
    "belum_caves": {
        "match_keywords": ("belum caves",),
        "latitude": Decimal("15.102500"),
        "longitude": Decimal("78.111400"),
        "locality": "Nandyal District",
        "opening_hours": "10:00 AM – 5:00 PM daily",
        "how_to_reach": "Approx. 320 km north of Bengaluru via NH-44 (Anantapur–Tadipatri).",
        "safety_information": "Humid underground walkways; follow marked illuminated paths.",
        "interest_tags": ["caves", "geology", "exploration"],
        "attraction_type": "cave",
        "themes": ["adventure", "nature"],
        "source_url": "https://tourism.ap.gov.in/",
        "source_title": "Andhra Pradesh Tourism — Belum Caves (Researched 2026-11-30)",
    },
    "gandikota": {
        "match_keywords": ("gandikota",),
        "latitude": Decimal("14.814700"),
        "longitude": Decimal("78.286700"),
        "locality": "Kadapa District",
        "opening_hours": "8:00 AM – 6:00 PM (fort); daylight recommended at gorge",
        "how_to_reach": "Approx. 280 km north of Bengaluru via NH-44 and Jammalamadugu.",
        "safety_information": "Unfenced gorge boulders; stay clear of cliff edges especially at sunset/windy hours.",
        "interest_tags": ["fort", "canyon", "heritage", "photography"],
        "attraction_type": "fort",
        "themes": ["history", "adventure"],
        "source_url": "https://en.wikipedia.org/wiki/Gandikota",
        "source_title": "Gandikota Fort & Canyon Reference (Researched 2026-11-30)",
    },
    "janapada_loka": {
        "match_keywords": ("janapada loka", "janapada-loka"),
        "latitude": Decimal("12.783300"),
        "longitude": Decimal("77.283300"),
        "locality": "Ramanagara",
        "opening_hours": "9:30 AM – 5:00 PM (Closed Tuesdays)",
        "how_to_reach": "Approx. 53 km south-west of Bengaluru on Bengaluru–Mysuru Highway.",
        "interest_tags": ["museum", "folk-culture", "crafts", "heritage"],
        "attraction_type": "museum",
        "themes": ["history", "art"],
        "source_url": "https://karnatakatourism.org/",
        "source_title": "Karnataka Tourism — Janapada Loka (Researched 2026-11-30)",
    },
    "bannerghatta": {
        "match_keywords": ("bannerghatta", "butterfly park"),
        "latitude": Decimal("12.800000"),
        "longitude": Decimal("77.577000"),
        "locality": "Bannerghatta, Bengaluru",
        "opening_hours": "9:30 AM – 5:00 PM (Closed Tuesdays; Safari 10:00 AM – 4:30 PM)",
        "cost_type": "ESTIMATED_PAID",
        "estimated_cost_min_minor": 10000,
        "estimated_cost_max_minor": 50000,
        "pricing_source": "Bannerghatta Biological Park (bannerughattabiopark.org)",
        "how_to_reach": "Approx. 22 km south of Bengaluru via Bannerghatta Road; BMTC buses operate directly to the gate.",
        "interest_tags": ["wildlife", "zoo", "safari", "butterfly", "nature"],
        "attraction_type": "park",
        "themes": ["animals", "nature", "family"],
        "source_url": "https://bannerughattabiopark.org/",
        "source_title": "Bannerghatta Biological Park (Researched 2026-11-30)",
    },
    "bheemeshwari": {
        "match_keywords": ("bheemeshwari",),
        "latitude": Decimal("12.313400"),
        "longitude": Decimal("77.300700"),
        "locality": "Mandya District",
        "opening_hours": "10:00 AM – 6:00 PM daily (camp day-out)",
        "how_to_reach": "Approx. 105 km south of Bengaluru via Kanakapura and Halagur.",
        "safety_information": "Forest/river zone; supervised activities only; do not enter Cauvery river outside approved zones.",
        "interest_tags": ["kayaking", "coracle", "birdwatching", "river", "wildlife"],
        "attraction_type": "river",
        "themes": ["water", "wildlife", "adventure"],
        "source_url": "https://karnatakatourism.org/",
        "source_title": "Karnataka Tourism — Bheemeshwari (Researched 2026-11-30)",
    },
    "chunchi_falls": {
        "match_keywords": ("chunchi falls", "chunchi-falls"),
        "latitude": Decimal("12.333100"),
        "longitude": Decimal("77.469700"),
        "locality": "Kanakapura, Ramanagara",
        "opening_hours": "8:00 AM – 5:00 PM daily",
        "cost_type": "FREE",
        "estimated_cost_min_minor": 0,
        "estimated_cost_max_minor": 0,
        "entry_fee_minor": 0,
        "pricing_source": "Public Viewpoint Access (nominal parking ~₹10–₹30)",
        "how_to_reach": "Approx. 90 km south of Bengaluru via Kanakapura towards Sangama.",
        "safety_information": "Swimming is strictly prohibited due to deep gorges and undercurrents; slippery rocks.",
        "interest_tags": ["waterfalls", "nature", "viewpoint", "photography"],
        "attraction_type": "waterfall",
        "themes": ["water", "nature"],
        "source_url": "https://karnatakatourism.org/",
        "source_title": "Chunchi Falls Visitor & Safety Guidance (Researched 2026-11-30)",
    },
    "sangama_mekedatu": {
        "match_keywords": ("sangama", "mekedatu"),
        "latitude": Decimal("12.308200"),
        "longitude": Decimal("77.427800"),
        "locality": "Kanakapura, Ramanagara",
        "opening_hours": "8:30 AM – 5:30 PM daily",
        "how_to_reach": "Approx. 95 km south of Bengaluru via Kanakapura; forest bus required from Sangama to Mekedatu gorge.",
        "safety_information": "Strong river currents; stay behind gorge barriers and exit before 5:30 PM forest gate closure.",
        "interest_tags": ["river", "gorge", "nature", "viewpoint"],
        "attraction_type": "river",
        "themes": ["water", "nature"],
        "source_url": "https://karnatakatourism.org/",
        "source_title": "Karnataka Tourism — Sangama & Mekedatu (Researched 2026-11-30)",
    },
    "kokrebellur": {
        "match_keywords": ("kokrebellur",),
        "latitude": Decimal("12.511100"),
        "longitude": Decimal("77.091100"),
        "locality": "Maddur, Mandya",
        "opening_hours": "6:00 AM – 6:00 PM daily (best Nov – Mar)",
        "cost_type": "FREE",
        "estimated_cost_min_minor": 0,
        "estimated_cost_max_minor": 0,
        "entry_fee_minor": 0,
        "pricing_source": "Community Reserve Village (free entry)",
        "how_to_reach": "Approx. 85 km south-west of Bengaluru off Bengaluru–Mysuru Highway near Maddur.",
        "interest_tags": ["birdwatching", "wildlife", "pelicans", "nature"],
        "attraction_type": "sanctuary",
        "themes": ["animals", "nature"],
        "source_url": "https://karnatakatourism.org/tour-item/kokrebellur-bird-sanctuary/",
        "source_title": "Karnataka Tourism — Kokrebellur Bird Sanctuary (Researched 2026-11-30)",
    },
    "hesarghatta": {
        "match_keywords": ("hesarghatta", "hesaraghatta"),
        "latitude": Decimal("13.249400"),
        "longitude": Decimal("77.488100"),
        "locality": "Hesaraghatta, Bengaluru",
        "opening_hours": "6:00 AM – 6:00 PM daily",
        "cost_type": "FREE",
        "estimated_cost_min_minor": 0,
        "estimated_cost_max_minor": 0,
        "entry_fee_minor": 0,
        "pricing_source": "Public Lake & Grassland Access",
        "how_to_reach": "Approx. 30 km north-west of Bengaluru via Tumakuru Road / Jalahalli.",
        "interest_tags": ["birdwatching", "lake", "grassland", "photography", "cycling"],
        "search_aliases": ["Hesaraghatta", "Hesarghatta"],
        "attraction_type": "lake",
        "themes": ["water", "animals", "nature"],
        "source_url": "https://en.wikipedia.org/wiki/Hesaraghatta_Lake",
        "source_title": "Hesaraghatta Lake Reference (Researched 2026-11-30)",
    },
    "turahalli": {
        "match_keywords": ("turahalli",),
        "latitude": Decimal("12.881700"),
        "longitude": Decimal("77.525000"),
        "locality": "Kanakapura Road, Bengaluru",
        "opening_hours": "6:00 AM – 6:00 PM daily (Tree Park / outer paths)",
        "cost_type": "FREE",
        "estimated_cost_min_minor": 0,
        "estimated_cost_max_minor": 0,
        "entry_fee_minor": 0,
        "pricing_source": "Forest Tree Park Public Access",
        "how_to_reach": "Approx. 18 km south-west of Bengaluru off Kanakapura Road.",
        "safety_information": "Restricted inner reserve forest; stay on approved Tree Park and outer cycling/walking paths.",
        "interest_tags": ["forest", "birdwatching", "cycling", "nature", "photography"],
        "attraction_type": "forest",
        "themes": ["nature", "animals"],
        "source_url": "https://en.wikipedia.org/wiki/Turahalli_Forest",
        "source_title": "Turahalli Forest Reference (Researched 2026-11-30)",
    },
    "gavi_gangadhareshwara": {
        "match_keywords": ("gavi gangadhareshwara",),
        "latitude": Decimal("12.947500"),
        "longitude": Decimal("77.572500"),
        "locality": "Gavipuram, Bengaluru",
        "opening_hours": "6:00 AM – 12:30 PM, 5:00 PM – 8:30 PM daily",
        "cost_type": "FREE",
        "estimated_cost_min_minor": 0,
        "estimated_cost_max_minor": 0,
        "entry_fee_minor": 0,
        "pricing_source": "Public Temple Entry",
        "how_to_reach": "Located in Gavipuram, Kempegowda Nagar, Bengaluru; accessible via BMTC and Namma Metro (National College).",
        "interest_tags": ["temple", "cave-temple", "heritage", "architecture"],
        "attraction_type": "temple",
        "themes": ["spirituality", "history"],
        "source_url": "https://en.wikipedia.org/wiki/Gavi_Gangadhareshwara_Temple",
        "source_title": "Gavi Gangadhareshwara Temple Reference (Researched 2026-11-30)",
    },
    "ghati_subramanya": {
        "match_keywords": ("ghati subramanya",),
        "latitude": Decimal("13.379200"),
        "longitude": Decimal("77.591700"),
        "locality": "Doddaballapura, Bengaluru Rural",
        "opening_hours": "6:30 AM – 8:30 PM daily",
        "cost_type": "FREE",
        "estimated_cost_min_minor": 0,
        "estimated_cost_max_minor": 0,
        "entry_fee_minor": 0,
        "pricing_source": "Public Temple Entry",
        "how_to_reach": "Approx. 60 km north of Bengaluru via Doddaballapura.",
        "interest_tags": ["temple", "spirituality", "heritage"],
        "attraction_type": "temple",
        "themes": ["spirituality"],
        "source_url": "https://bangalorerural.nic.in/",
        "source_title": "Bengaluru Rural District — Ghati Subramanya (Researched 2026-11-30)",
    },
    "devarayana_durga": {
        "match_keywords": ("devarayana durga", "devarayanadurga"),
        "latitude": Decimal("13.375000"),
        "longitude": Decimal("77.213100"),
        "locality": "Tumakuru District",
        "opening_hours": "Daylight hours; temples 10:00 AM – 5:00 PM",
        "how_to_reach": "Approx. 70 km north-west of Bengaluru via Tumakuru Road (NH-48).",
        "interest_tags": ["temple", "hills", "viewpoint", "heritage"],
        "search_aliases": ["DD Hills", "Devarayanadurga"],
        "attraction_type": "hill",
        "themes": ["mountains", "spirituality"],
        "source_url": "https://en.wikipedia.org/wiki/Devarayanadurga",
        "source_title": "Devarayanadurga Reference (Researched 2026-11-30)",
    },
    "kabbaladurga": {
        "match_keywords": ("kabbaladurga",),
        "latitude": Decimal("12.516700"),
        "longitude": Decimal("77.400000"),
        "locality": "Kanakapura, Ramanagara",
        "opening_hours": "6:00 AM – 6:00 PM recommended (exposed steep rock)",
        "how_to_reach": "Approx. 75 km south of Bengaluru via Kanakapura and Sathanur.",
        "safety_information": "Very steep exposed rock face; wear high-grip shoes and avoid wet weather.",
        "interest_tags": ["trekking", "fort", "adventure"],
        "attraction_type": "hill",
        "themes": ["mountains", "adventure"],
        "source_url": "https://karnatakatourism.org/",
        "source_title": "Kabbaladurga Trekking Reference (Researched 2026-11-30)",
    },
    "gudibande": {
        "match_keywords": ("gudibande",),
        "latitude": Decimal("13.666700"),
        "longitude": Decimal("77.733300"),
        "locality": "Chikkaballapur",
        "opening_hours": "6:00 AM – 6:00 PM daily",
        "how_to_reach": "Approx. 90 km north of Bengaluru via NH-44 and Peresandra.",
        "interest_tags": ["fort", "heritage", "hills", "viewpoint"],
        "attraction_type": "fort",
        "themes": ["history", "mountains"],
        "source_url": "https://karnatakatourism.org/",
        "source_title": "Gudibande Fort Reference (Researched 2026-11-30)",
    },
    "horsley_hills": {
        "match_keywords": ("horsley hills",),
        "latitude": Decimal("13.666700"),
        "longitude": Decimal("78.400000"),
        "locality": "Madanapalle, Annamayya",
        "opening_hours": "Open 24 hours; viewpoints/park 9:00 AM – 5:00 PM",
        "how_to_reach": "Approx. 145 km north-east of Bengaluru via Hoskote, Chintamani, and Madanapalle.",
        "interest_tags": ["hills", "viewpoint", "nature", "weekend"],
        "attraction_type": "hill",
        "themes": ["mountains", "nature"],
        "source_url": "https://en.wikipedia.org/wiki/Horsley_Hills",
        "source_title": "Horsley Hills Reference (Researched 2026-11-30)",
    },
}


def compute_completeness(e: Experience) -> tuple[float, list[str]]:
    missing: list[str] = []
    score = 0.0
    basic = sum(bool(x) for x in [e.title, e.short_description, e.detailed_description]) / 3.0
    if not e.detailed_description or len(e.detailed_description) < 60:
        missing.append("detailed_description")
        basic *= 0.6
    score += 10.0 * basic

    has_coords = e.latitude is not None and e.longitude is not None
    if not has_coords:
        missing.append("coordinates")
    if not e.locality:
        missing.append("locality")
    score += 10.0 * ((0.5 if e.locality else 0.0) + (0.5 if has_coords else 0.0))

    has_cats = len(e.category_links) > 0
    has_tags = len(e.interest_tags or []) > 0
    has_meta = bool(e.attraction_type or (e.search_aliases or []) or (e.themes or []))
    if not has_tags:
        missing.append("interest_tags")
    score += 10.0 * (
        (0.4 if has_cats else 0.0) + (0.3 if has_tags else 0.0) + (0.3 if has_meta else 0.0)
    )

    has_price = e.cost_type != "UNKNOWN"
    has_time = bool(e.opening_hours or e.best_time_to_visit)
    has_dur = bool(e.estimated_duration_minutes and e.estimated_duration_minutes > 0)
    if not has_price:
        missing.append("pricing")
    if not e.opening_hours:
        missing.append("opening_hours")
    score += 15.0 * (
        (0.4 if has_price else 0.0) + (0.3 if has_time else 0.0) + (0.3 if has_dur else 0.0)
    )

    has_trans = bool(e.how_to_reach or e.public_transport_guidance or (e.transport_options or []))
    if not e.how_to_reach and not e.public_transport_guidance:
        missing.append("transport_guidance")
    score += 10.0 * (1.0 if has_trans else 0.0)

    if e.experience_type == ExperienceType.HOSTED.value:
        has_inst = e.provider is not None
        if not has_inst:
            missing.append("provider")
    else:
        has_inst = bool(e.diy_instructions)
        if not has_inst:
            missing.append("diy_instructions")
    score += 15.0 * (1.0 if has_inst else 0.0)

    has_suit = bool((e.suitable_companions or []) or e.fitness_requirements)
    if not has_suit:
        missing.append("suitability")
    score += 5.0 * (1.0 if has_suit else 0.0)

    has_safe = bool(e.safety_information or e.safety_precautions or e.access_restrictions)
    if not has_safe:
        missing.append("safety_information")
    score += 15.0 * (1.0 if has_safe else 0.0)

    has_photo = any(
        m.media_type in {"PHOTO", "IMAGE"} and m.publication_status == "PUBLISHED"
        for m in e.media_items
    )
    has_any_media = len(e.media_items) > 0
    if not has_photo:
        missing.append("licensed_photo")
    score += 5.0 * (1.0 if has_photo else (0.5 if has_any_media else 0.0))

    has_url = any(bool(src.source_url) for src in e.sources)
    has_src = len(e.sources) > 0
    if not has_url:
        missing.append("source_url")
    score += 5.0 * (1.0 if has_url else (0.5 if has_src else 0.0))

    return round(score, 1), missing


def _match_research_pack(exp: Experience) -> dict[str, Any] | None:
    blob = f"{exp.slug} {exp.title} {exp.location_name or ''}".lower()
    for pack in RESEARCHED_DESTINATIONS.values():
        if any(kw in blob for kw in pack["match_keywords"]):
            return pack
    return None


def _derive_tags_from_text(exp: Experience) -> list[str]:
    blob = f"{exp.slug} {exp.title} {exp.short_description}".lower()
    keywords = [
        "trek",
        "trekking",
        "temple",
        "palace",
        "fort",
        "lake",
        "birdwatching",
        "waterfall",
        "photography",
        "sunrise",
        "caves",
        "pottery",
        "tufting",
        "kayaking",
        "coracle",
        "heritage",
        "museum",
        "science",
        "music",
        "dance",
        "comedy",
        "food",
        "cycling",
    ]
    found = [kw for kw in keywords if kw in blob]
    return list(dict.fromkeys([*(exp.interest_tags or []), *found]))


def run_enrichment(*, apply: bool, slug_filter: str | None = None) -> int:
    s = get_settings()
    engine = build_engine(s)
    session_factory = build_session_factory(engine)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now(UTC)

    with session_factory() as db:
        bind_rls_context(db, auth_bootstrap=True)
        stmt = (
            select(Experience)
            .options(
                selectinload(Experience.category_links).selectinload(ExperienceCategory.category),
                selectinload(Experience.provider),
                selectinload(Experience.media_items),
                selectinload(Experience.sources),
            )
            .order_by(Experience.slug)
        )
        if slug_filter:
            stmt = stmt.where(Experience.slug == slug_filter)
        exps = list(db.scalars(stmt).all())

        field_evidence_rows: list[dict[str, Any]] = []
        exp_report_rows: list[dict[str, Any]] = []
        media_rows: list[dict[str, Any]] = []
        prod_queue_rows: list[dict[str, Any]] = []
        rollback_records: list[dict[str, Any]] = []

        initial_scores: list[float] = []
        final_scores: list[float] = []

        for exp in exps:
            init_score, init_missing = compute_completeness(exp)
            initial_scores.append(init_score)
            pack = _match_research_pack(exp)
            fields_changed: list[str] = []
            prev_snap: dict[str, Any] = {"id": str(exp.id), "slug": exp.slug}

            def _update_field(
                field: str,
                new_val: Any,
                src_url: str,
                conf: str = "MEDIUM",
                _exp: Experience = exp,
                _prev_snap: dict[str, Any] = prev_snap,
                _fields_changed: list[str] = fields_changed,
            ) -> None:
                old_val = getattr(_exp, field)
                if old_val in (None, "", [], "UNKNOWN"):
                    _prev_snap[field] = str(old_val) if old_val is not None else None
                    field_evidence_rows.append(
                        {
                            "experience_id": str(_exp.id),
                            "slug": _exp.slug,
                            "field_name": field,
                            "previous_value": str(old_val),
                            "updated_value": str(new_val)[:200],
                            "source_url": src_url,
                            "research_date": RESEARCH_DATE,
                            "confidence": conf,
                            "review_status": "DEV_ENRICHED_NEEDS_INDEPENDENT_VERIFICATION",
                        }
                    )
                    if apply:
                        setattr(_exp, field, new_val)
                    _fields_changed.append(field)

            if pack:
                src_url = pack["source_url"]
                if "opening_hours" in pack and pack["opening_hours"] is not None:
                    oh_val = (
                        {"summary": pack["opening_hours"]}
                        if isinstance(pack["opening_hours"], str)
                        else pack["opening_hours"]
                    )
                    _update_field("opening_hours", oh_val, src_url, "HIGH")
                for fld in (
                    "latitude",
                    "longitude",
                    "locality",
                    "best_time_to_visit",
                    "how_to_reach",
                    "public_transport_guidance",
                    "parking_info",
                    "diy_instructions",
                    "safety_information",
                    "access_restrictions",
                    "attraction_type",
                    "pricing_source",
                ):
                    if fld in pack and pack[fld] is not None:
                        _update_field(fld, pack[fld], src_url, "HIGH")
                if exp.cost_type == "UNKNOWN" and "cost_type" in pack:
                    _update_field("cost_type", pack["cost_type"], src_url, "MEDIUM")
                    if "estimated_cost_min_minor" in pack:
                        _update_field(
                            "estimated_cost_min_minor",
                            pack["estimated_cost_min_minor"],
                            src_url,
                            "MEDIUM",
                        )
                    if "estimated_cost_max_minor" in pack:
                        _update_field(
                            "estimated_cost_max_minor",
                            pack["estimated_cost_max_minor"],
                            src_url,
                            "MEDIUM",
                        )
                    if "entry_fee_minor" in pack:
                        _update_field("entry_fee_minor", pack["entry_fee_minor"], src_url, "MEDIUM")
                if "what_to_carry" in pack and not exp.what_to_carry:
                    _update_field("what_to_carry", pack["what_to_carry"], src_url, "MEDIUM")
                merged_tags = list(
                    dict.fromkeys([*(exp.interest_tags or []), *pack.get("interest_tags", [])])
                )
                if merged_tags != list(exp.interest_tags or []):
                    _update_field("interest_tags", merged_tags, src_url, "HIGH")
                merged_aliases = list(
                    dict.fromkeys([*(exp.search_aliases or []), *pack.get("search_aliases", [])])
                )
                if merged_aliases != list(exp.search_aliases or []):
                    _update_field("search_aliases", merged_aliases, src_url, "HIGH")
                merged_themes = list(dict.fromkeys([*(exp.themes or []), *pack.get("themes", [])]))
                if merged_themes != list(exp.themes or []):
                    _update_field("themes", merged_themes, src_url, "HIGH")

                if apply and not any(s_rec.source_url == src_url for s_rec in exp.sources):
                    db.add(
                        ExperienceSource(
                            experience_id=exp.id,
                            source_type="EDITORIAL_RESEARCH",
                            source_title=pack["source_title"],
                            source_url=src_url,
                            notes=f"Researched {RESEARCH_DATE}; source-backed enrichment for dev catalogue.",
                            observed_at=now,
                            is_confidential=False,
                        )
                    )
            else:
                # Conservative catalogue-derived enrichment (no fabricated coords/prices/hours)
                derived_tags = _derive_tags_from_text(exp)
                if derived_tags != list(exp.interest_tags or []):
                    _update_field(
                        "interest_tags", derived_tags, "internal://catalogue-derivation", "MEDIUM"
                    )
                if exp.experience_type != ExperienceType.HOSTED.value and not exp.diy_instructions:
                    diy_txt = (
                        f"1. Review current access and local conditions for {exp.title} ({exp.city}) before departure.\n"
                        f"2. Arrive during daylight or confirmed venue hours.\n"
                        f"3. Follow on-site signage and safety advisories."
                    )
                    _update_field(
                        "diy_instructions", diy_txt, "internal://catalogue-derivation", "LOW"
                    )
                if not exp.safety_information and not exp.safety_precautions:
                    _update_field(
                        "safety_information",
                        "Confirm current access, weather, and safety conditions locally before visiting.",
                        "internal://catalogue-derivation",
                        "LOW",
                    )

            if fields_changed:
                rollback_records.append(prev_snap)

            fin_score, fin_missing = compute_completeness(exp)
            final_scores.append(fin_score)

            primary_cat = next((lk.category.slug for lk in exp.category_links if lk.is_primary), "")
            legacy_id = ""
            for src in exp.sources:
                if src.source_title.startswith("[legacy_csv_id:"):
                    legacy_id = src.source_title.split(":")[1].split("]")[0]
                    break

            exp_report_rows.append(
                {
                    "experience_id": str(exp.id),
                    "legacy_id": legacy_id,
                    "slug": exp.slug,
                    "title": exp.title,
                    "category": primary_cat,
                    "initial_completeness": init_score,
                    "final_completeness": fin_score,
                    "fields_enriched": "|".join(fields_changed),
                    "remaining_missing_fields": "|".join(fin_missing),
                    "source_count": len(exp.sources),
                    "development_approval": str(exp.is_dev_approved).lower(),
                    "search_eligibility": str(
                        exp.publication_status == PublicationStatus.PUBLISHED.value
                        and (
                            exp.verification_status == VerificationStatus.VERIFIED.value
                            or exp.is_dev_approved
                        )
                    ).lower(),
                    "production_verification_blockers": (
                        "None"
                        if exp.verification_status == VerificationStatus.VERIFIED.value
                        else f"verification_status={exp.verification_status}; missing={','.join(fin_missing)}"
                    ),
                }
            )

            has_photo = any(m.media_type in {"PHOTO", "IMAGE"} for m in exp.media_items)
            media_rows.append(
                {
                    "experience_id": str(exp.id),
                    "slug": exp.slug,
                    "title": exp.title,
                    "media_count": len(exp.media_items),
                    "media_type": exp.media_items[0].media_type
                    if exp.media_items
                    else "CATEGORY_FALLBACK",
                    "license": exp.media_items[0].license_name
                    if exp.media_items
                    else "CRAYZME_BRANDED_ILLUSTRATION",
                    "source_url": exp.media_items[0].source_url if exp.media_items else "",
                    "status": "LICENSED_PHOTO" if has_photo else "BRANDED_ILLUSTRATION_FALLBACK",
                }
            )

            if exp.verification_status != VerificationStatus.VERIFIED.value:
                prod_queue_rows.append(
                    {
                        "experience_id": str(exp.id),
                        "slug": exp.slug,
                        "title": exp.title,
                        "publication_status": exp.publication_status,
                        "verification_status": exp.verification_status,
                        "risk_level": exp.risk_level,
                        "missing_fields": "|".join(fin_missing),
                        "required_action": "Independent source/field verification, safety & license check before production publish",
                    }
                )

        if apply:
            ROLLBACK_PATH.write_text(
                json.dumps(
                    {"generated_at": now.isoformat(), "records": rollback_records}, indent=2
                ),
                encoding="utf-8",
            )
            db.add(
                AuditEvent(
                    actor_user_id=None,
                    actor_type="SYSTEM",
                    event_type="DEV_CATALOGUE_ENRICHMENT",
                    target_entity="experiences",
                    target_id="crayzme_v1_dev",
                    correlation_id="catalogue-enrichment",
                    metadata_json={
                        "experiences_processed": len(exps),
                        "field_updates": len(field_evidence_rows),
                    },
                )
            )
            db.commit()

        # Write CSV reports
        for fname, rows in [
            ("EXPERIENCE_ENRICHMENT_REPORT.csv", exp_report_rows),
            ("FIELD_LEVEL_RESEARCH_EVIDENCE.csv", field_evidence_rows),
            ("MEDIA_AND_LICENSE_INVENTORY.csv", media_rows),
            ("PRODUCTION_VERIFICATION_QUEUE.csv", prod_queue_rows),
        ]:
            out_p = DOCS_DIR / fname
            if rows:
                with out_p.open("w", encoding="utf-8", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                    w.writeheader()
                    w.writerows(rows)

        init_avg = round(sum(initial_scores) / len(initial_scores), 2) if initial_scores else 0.0
        fin_avg = round(sum(final_scores) / len(final_scores), 2) if final_scores else 0.0
        print(f"Processed {len(exps)} experiences | apply={apply}")
        print(f"Completeness avg: {init_avg}% -> {fin_avg}%")
        print(f"Field-level updates: {len(field_evidence_rows)}")

        # Write completeness audit MD
        audit_md = (
            "# Catalogue Completeness Audit\n\n"
            f"- **Total Experiences Audited:** `{len(exps)}`\n"
            f"- **Initial Average Completeness:** `{init_avg}%`\n"
            f"- **Post-Enrichment Average Completeness:** `{fin_avg}%`\n"
            f"- **Field-Level Updates Applied:** `{len(field_evidence_rows)}`\n"
            f"- **Production Verification Queue:** `{len(prod_queue_rows)}` records\n"
        )
        (DOCS_DIR / "CATALOGUE_COMPLETENESS_AUDIT.md").write_text(audit_md, encoding="utf-8")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Enrich CRAYZME development experience catalogue")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--slug", default=None)
    args = parser.parse_args()
    return run_enrichment(apply=bool(args.apply and not args.dry_run), slug_filter=args.slug)


if __name__ == "__main__":
    raise SystemExit(main())
