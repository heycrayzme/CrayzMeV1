"""Idempotent seeder for verified Devanahalli, Airport & Nandi-corridor experiences."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import bind_rls_context, build_engine, build_session_factory
from app.models.catalogue import (
    Category,
    Experience,
    ExperienceCategory,
    ExperienceMedia,
    ExperienceReview,
    ExperienceSource,
    Provider,
)
from app.models.enums import (
    CostBasis,
    CostType,
    ExperienceDifficulty,
    ExperienceType,
    IndoorOutdoor,
    MediaType,
    OfferingType,
    ProviderEligibilityStatus,
    PublicationStatus,
    ReviewDecision,
    RiskLevel,
    SourceType,
    VerificationStatus,
)


@dataclass(frozen=True, slots=True)
class VerifiedDevanahalliSpec:
    slug: str
    title: str
    short_description: str
    detailed_description: str
    locality: str
    location_name: str
    latitude: str
    longitude: str
    primary_category: str
    secondary_categories: tuple[str, ...]
    interest_tags: tuple[str, ...]
    search_aliases: tuple[str, ...]
    themes: tuple[str, ...]
    attraction_type: str
    experience_type: ExperienceType
    offering_type: OfferingType
    cost_type: CostType
    cost_min_minor: int | None
    cost_max_minor: int | None
    duration_min: int
    duration_max: int | None
    difficulty: ExperienceDifficulty
    suitable_companions: tuple[str, ...]
    transport_options: tuple[str, ...]
    indoor_outdoor: IndoorOutdoor
    risk_level: RiskLevel
    verification_notes: str
    safety_information: str
    how_to_reach: str
    public_transport_guidance: str
    diy_instructions: str | None = None
    booking_instructions: str | None = None
    best_time_to_visit: str | None = None
    what_to_carry: tuple[str, ...] = ()
    provider_name: str | None = None
    provider_website: str | None = None
    source_title: str | None = None
    source_url: str | None = None


DEVANAHALLI_SPECS: tuple[VerifiedDevanahalliSpec, ...] = (
    VerifiedDevanahalliSpec(
        slug="nandi-hills-hilltop-walk-sunrise-viewpoints-fort-heritage-walk-20",
        title="Nandi Hills — Sunrise Viewpoints, Yoga Nandeeshwara & Tipu's Summer Residence",
        short_description=(
            "Classic hilltop heritage walk above Devanahalli featuring sunrise viewpoints, "
            "Yoga Nandeeshwara Temple, Amrita Sarovar, and Tipu's Drop (3–4 hrs)."
        ),
        detailed_description=(
            "Explore Nandi Hills (Nandidurga) for dramatic cloud-level sunrise viewpoints, "
            "the hilltop Yoga Nandeeshwara Temple, Amrita Sarovar stepped tank, Tipu's "
            "Summer Residence (access subject to ASI hours), and botanical gardens."
        ),
        locality="Nandi Hills",
        location_name="Nandi Hills, Chikkaballapura District, Bengaluru North Corridor",
        latitude="13.370200",
        longitude="77.683500",
        primary_category="nature",
        secondary_categories=("heritage", "photography"),
        interest_tags=(
            "nandi-hills",
            "sunrise",
            "yoga-nandeeshwara",
            "amrita-sarovar",
            "tipu-summer-residence",
        ),
        search_aliases=("Nandi Hills", "Nandidurga", "Tipu Drop"),
        themes=("nature", "heritage", "photography"),
        attraction_type="HILL_STATION",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=2000,
        cost_max_minor=10000,
        duration_min=180,
        duration_max=240,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "COUPLE", "FAMILY", "SOLO"),
        transport_options=("PERSONAL_VEHICLE", "BUS", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Promoted canonical Nandi Hills record with hilltop heritage stops.",
        safety_information="Drive carefully on hairpin bends; stay behind cliff railings and beware of monkeys.",
        how_to_reach="Off NH-44 via Devanahalli–Nandi Cross (~60 km north of Bengaluru).",
        public_transport_guidance="KSRTC buses from Kempegowda Bus Station or Chikkaballapura to Nandi Hills.",
        diy_instructions="Arrive at gate opening (6:00 AM) for sunrise, then walk Yoga Nandeeshwara & gardens.",
        best_time_to_visit="6:00 AM – 10:00 AM",
        what_to_carry=("Light jacket", "Walking shoes", "Water bottle"),
        source_title="Karnataka Tourism — Nandi Hills",
        source_url="https://karnatakatourism.org/en/attractions/nandi-hills/",
    ),
    VerifiedDevanahalliSpec(
        slug="avalabetta-hilltop-walk-viewpoints-photography-23",
        title="Avalabetta — Hilltop Walk, Lakshmi Narasimha Temple & Cliff Viewpoint",
        short_description=(
            "Scenic rocky hill near Chikkaballapura with a hilltop Lakshmi Narasimha "
            "shrine, pond, and dramatic granite cliff viewpoints (2–3 hrs)."
        ),
        detailed_description=(
            "Visit Avalabetta in the extended Devanahalli–Chikkaballapura cluster for a "
            "steep but short hilltop walk, Lakshmi Narasimha Swamy temple, and wide valley "
            "views. Stay behind permitted safety zones at cliff edges."
        ),
        locality="Chikkaballapura",
        location_name="Avalabetta Hill, Peresandra Belt, Chikkaballapura District",
        latitude="13.597500",
        longitude="77.772500",
        primary_category="nature",
        secondary_categories=("heritage", "photography"),
        interest_tags=("avalabetta", "hilltop-viewpoint", "lakshmi-narasimha", "photography"),
        search_aliases=("Avalabetta", "Avalabetta Cliff"),
        themes=("nature", "heritage", "weekend-escape"),
        attraction_type="HILL_VIEWPOINT",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "COUPLE", "SOLO"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Promoted canonical Avalabetta record; adhere to cliff-safety barriers.",
        safety_information="Do not cross fenced cliff edges; check weather & gate timings before travel.",
        how_to_reach="Off NH-44 past Chikkaballapura near Peresandra (~90 km from Bengaluru).",
        public_transport_guidance="Private vehicle or cab recommended.",
        diy_instructions="Climb the stone steps in early morning light for valley panoramas.",
        best_time_to_visit="6:30 AM – 10:00 AM",
        what_to_carry=("Gripped shoes", "Water bottle", "Camera"),
        source_title="Karnataka Tourism — Bengaluru Rural & Chikkaballapura",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedDevanahalliSpec(
        slug="gudibande-fort-fort-steps-hilltop-heritage-walk-and-views-63",
        title="Gudibande Fort — Fort Steps, Rainwater Harvesting & Hilltop Views",
        short_description=(
            "17th-century seven-tiered hill fort featuring ingenious rainwater harvesting "
            "ponds and panoramic lake views (3–4 hrs)."
        ),
        detailed_description=(
            "Trek up Gudibande Fort in the extended Devanahalli–Chikkaballapura cluster "
            "to explore its seven concentric fort walls, ancient rainwater-harvesting "
            "interconnected ponds, and sweeping views over Byrasagara reservoir."
        ),
        locality="Gudibande",
        location_name="Gudibande Fort, Gudibande, Chikkaballapura District",
        latitude="13.671500",
        longitude="77.704500",
        primary_category="heritage",
        secondary_categories=("adventure", "photography"),
        interest_tags=("hill-fort", "rainwater-harvesting", "gudibande", "weekend-trek"),
        search_aliases=("Gudibande Fort", "Gudibande Betta"),
        themes=("heritage", "adventure", "weekend-escape"),
        attraction_type="FORT_TREK",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=180,
        duration_max=240,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "SOLO", "FAMILY"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Promoted canonical Gudibande Fort record; check weather before ascent.",
        safety_information="Wear gripped shoes on weathered stone steps; carry adequate water.",
        how_to_reach="Off NH-44 near Peresandra towards Gudibande (~95 km from Bengaluru).",
        public_transport_guidance="Private vehicle or cab recommended.",
        diy_instructions="Start early morning and explore the interconnected rock-cut water tanks.",
        best_time_to_visit="6:30 AM – 11:00 AM (Oct–Feb)",
        what_to_carry=("Gripped shoes", "2L water", "Sun cap"),
        source_title="Karnataka Tourism — Gudibande Fort",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedDevanahalliSpec(
        slug="makalidurga-fort-hill-trek-lake-and-railway-side-landscape-62",
        title="Makalidurga — Granite Hill Fort Trek & Railway-Side Landscape",
        short_description=(
            "Scenic granite hill fort trek overlooking Makalidurga railway curve and "
            "lake in the Doddaballapura–Nandi corridor (3–4 hrs)."
        ),
        detailed_description=(
            "Hike up Makalidurga hill fort past boulder trails and a railway-side valley "
            "to reach the summit ruins and Shiva temple overlooking Gundlamuthur lake."
        ),
        locality="Nandi",
        location_name="Makalidurga Fort, Doddaballapura Taluk, Bengaluru Rural",
        latitude="13.431500",
        longitude="77.503500",
        primary_category="adventure",
        secondary_categories=("heritage", "photography"),
        interest_tags=("granite-trek", "hill-fort", "makalidurga", "railway-landscape"),
        search_aliases=("Makalidurga Fort Trek", "Makalidurga Hill"),
        themes=("adventure", "heritage", "trekking"),
        attraction_type="FORT_TREK",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=0,
        cost_max_minor=35000,
        duration_min=180,
        duration_max=240,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "SOLO"),
        transport_options=("PERSONAL_VEHICLE", "BUS"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Promoted canonical Makalidurga record; verify forest permit/weather.",
        safety_information="Check Karnataka EcoTourism/forest permit rules; stay clear of active rail tracks.",
        how_to_reach="Off Doddaballapura–Gauribidanur highway (~60 km from Bengaluru).",
        public_transport_guidance="Morning passenger trains to Makalidurga or bus via Doddaballapura.",
        diy_instructions="Start early with full water supply and gripped trekking footwear.",
        best_time_to_visit="6:30 AM – 11:00 AM",
        what_to_carry=("Trekking shoes", "2L water", "Sun cap", "Snacks"),
        source_title="Bengaluru Rural District — Adventure",
        source_url="https://bangalorerural.nic.in/en/tourist-place-category/adventure/",
    ),
    VerifiedDevanahalliSpec(
        slug="ghati-subramanya-temple-visit-spiritual-cultural-experience-38",
        title="Ghati Subramanya Temple — Heritage Shrine & Pilgrimage",
        short_description=(
            "Revered centuries-old temple near Doddaballapura featuring a unique "
            "back-to-back Subramanya and Narasimha idol (1–2 hrs)."
        ),
        detailed_description=(
            "Visit Ghati Subramanya Temple—documented in Bengaluru Rural district "
            "tourism listings—known for its dual-faced Subramanya-Narasimha sanctum, "
            "serpent-stone offerings, and traditional village fair atmosphere."
        ),
        locality="Nandi",
        location_name="Ghati Subramanya Temple, Tubagere Hobli, Doddaballapura",
        latitude="13.428500",
        longitude="77.542500",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("ghati-subramanya", "pilgrimage", "temple-heritage", "doddaballapura"),
        search_aliases=("Ghati Subramanya", "Sri Ghati Subramanya Temple"),
        themes=("heritage", "culture"),
        attraction_type="HERITAGE_TEMPLE",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS"),
        transport_options=("BUS", "PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Promoted canonical Ghati Subramanya record.",
        safety_information="Expect weekend crowds; follow temple dress code and queue rules.",
        how_to_reach="Off Doddaballapura–Makalidurga Road (~60 km north of Bengaluru).",
        public_transport_guidance="KSRTC buses from Bengaluru / Doddaballapura to Ghati Subramanya.",
        diy_instructions="Pair with Makalidurga or Muddenahalli on a north Bengaluru loop.",
        best_time_to_visit="7:00 AM – 12:30 PM or 4:30 PM – 7:30 PM",
        what_to_carry=("Modest attire", "Water bottle"),
        source_title="Karnataka Tourism — Ghati Subramanya",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedDevanahalliSpec(
        slug="tipu-sultan-birthplace-memorial-devanahalli",
        title="Tipu Sultan's Birthplace Memorial",
        short_description=(
            "ASI-protected stone pavilion near Devanahalli Fort marking the 1750 "
            "birthplace of Tipu Sultan (30 mins)."
        ),
        detailed_description=(
            "Walk a short lane outside Devanahalli Fort to visit the stone pillared "
            "memorial marking the birthplace of Tipu Sultan in 1750, connecting directly "
            "with Mysore kingdom history."
        ),
        locality="Devanahalli",
        location_name="Tipu Sultan's Birthplace Memorial, Devanahalli, Bengaluru Rural",
        latitude="13.249500",
        longitude="77.714500",
        primary_category="heritage",
        secondary_categories=("culture", "local-exploration"),
        interest_tags=("tipu-sultan", "mysore-history", "devanahalli", "memorial"),
        search_aliases=("Tipu Birthplace Devanahalli", "Tipu Memorial Devanahalli"),
        themes=("heritage", "history"),
        attraction_type="HISTORICAL_MONUMENT",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=45,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FAMILY", "FRIENDS", "COUPLE"),
        transport_options=("BUS", "CAB_AUTO", "PERSONAL_VEHICLE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified ASI heritage marker adjacent to Devanahalli Fort.",
        safety_information="Respect residential neighbourhood surroundings around the monument.",
        how_to_reach="150 m south-west of Devanahalli Fort off NH-44.",
        public_transport_guidance="BMTC airport/Devanahalli buses to Devanahalli Town.",
        diy_instructions="Combine with Devanahalli Fort and Venugopalaswamy Temple on a 2-hr walk.",
        best_time_to_visit="8:00 AM – 5:30 PM",
        what_to_carry=("Water bottle", "Sun cap"),
        source_title="Bengaluru Rural District — Tourist Places",
        source_url="https://bangalorerural.nic.in/en/tourist-places/",
    ),
    VerifiedDevanahalliSpec(
        slug="venugopalaswamy-temple-devanahalli",
        title="Venugopalaswamy Temple, Devanahalli",
        short_description=(
            "Vijayanagara-style temple inside Devanahalli Fort featuring carved stone "
            "pillars and Dravidian gopura architecture (45 mins)."
        ),
        detailed_description=(
            "Step inside the Venugopalaswamy Temple within Devanahalli Fort to admire "
            "intricately carved stone pillars, Ramayana/Krishna reliefs, and tranquil "
            "courtyard architecture."
        ),
        locality="Devanahalli",
        location_name="Venugopalaswamy Temple, Devanahalli Fort, Bengaluru Rural",
        latitude="13.247200",
        longitude="77.711800",
        primary_category="heritage",
        secondary_categories=("culture", "photography"),
        interest_tags=("vijayanagara-architecture", "stone-carvings", "devanahalli-fort"),
        search_aliases=("Venugopala Swamy Devanahalli",),
        themes=("heritage", "architecture"),
        attraction_type="HERITAGE_TEMPLE",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS"),
        transport_options=("BUS", "CAB_AUTO", "PERSONAL_VEHICLE"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified historic temple inside Devanahalli Fort.",
        safety_information="Follow temple dress code and footwear norms.",
        how_to_reach="Inside Devanahalli Fort, Devanahalli Old Town.",
        public_transport_guidance="BMTC buses to Devanahalli Town.",
        diy_instructions="Visit during morning hours when the inner mandapa is open.",
        best_time_to_visit="7:30 AM – 11:30 AM or 5:30 PM – 7:30 PM",
        what_to_carry=("Modest attire",),
        source_title="Bengaluru Rural Heritage — Venugopalaswamy",
        source_url="https://bangalorerural.nic.in/en/tourist-places/",
    ),
    VerifiedDevanahalliSpec(
        slug="siddhalingeshwara-temple-devanahalli",
        title="Siddhalingeshwara Temple, Devanahalli",
        short_description=(
            "Historic neighbourhood shrine inside Devanahalli Fort reflecting local "
            "spiritual traditions and old-town street life (30 mins)."
        ),
        detailed_description=(
            "Include Siddhalingeshwara Temple on a Devanahalli Fort heritage walk to "
            "experience active local spiritual traditions and old-town architecture."
        ),
        locality="Devanahalli",
        location_name="Siddhalingeshwara Temple, Devanahalli Fort, Bengaluru Rural",
        latitude="13.246800",
        longitude="77.712400",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("devanahalli", "local-temple", "heritage-walk"),
        search_aliases=("Siddhalingeshwara Devanahalli",),
        themes=("heritage", "culture"),
        attraction_type="HERITAGE_TEMPLE",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=45,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS"),
        transport_options=("BUS", "CAB_AUTO", "PERSONAL_VEHICLE"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Devanahalli Old Town fort temple.",
        safety_information="Respect active worship hours.",
        how_to_reach="Inside Devanahalli Fort precinct.",
        public_transport_guidance="BMTC buses to Devanahalli.",
        diy_instructions="Pair with Venugopalaswamy Temple and Devanahalli Fort walls.",
        best_time_to_visit="7:30 AM – 11:00 AM or 5:30 PM – 7:30 PM",
        what_to_carry=("Modest attire",),
        source_title="Devanahalli Fort Heritage Trail",
        source_url="https://bangalorerural.nic.in/en/tourist-places/",
    ),
    VerifiedDevanahalliSpec(
        slug="chikkajala-fort-airport-road",
        title="Chikkajala Fort",
        short_description=(
            "Lesser-known stone fort ruins along the Airport Road corridor at "
            "Chikkajala, offering quiet historical exploration subject to access (1 hr)."
        ),
        detailed_description=(
            "Explore the surviving stone ramparts and temple precinct of Chikkajala Fort "
            "along the Airport Road corridor—a lesser-known slice of north Bengaluru "
            "history, subject to local access."
        ),
        locality="Chikkajala",
        location_name="Chikkajala Fort, NH-44 Airport Road, Bengaluru",
        latitude="13.178500",
        longitude="77.641500",
        primary_category="heritage",
        secondary_categories=("local-exploration", "photography"),
        interest_tags=("stone-fort", "chikkajala", "airport-corridor", "lesser-known-heritage"),
        search_aliases=("Chikkajala Kote", "Chikkajala Fort Ruins"),
        themes=("heritage", "local-exploration"),
        attraction_type="HISTORICAL_FORT",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=75,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FRIENDS"),
        transport_options=("BUS", "CAB_AUTO", "PERSONAL_VEHICLE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Airport Road historical fort; subject to local gate access.",
        safety_information="Watch footing on uneven stone ruins and visit only during daylight.",
        how_to_reach="Chikkajala village off NH-44 Airport Road.",
        public_transport_guidance="BMTC buses along Airport Road to Chikkajala stop.",
        diy_instructions="View the stone bastion and courtyard during morning daylight hours.",
        best_time_to_visit="7:30 AM – 10:30 AM",
        what_to_carry=("Walking shoes", "Water bottle"),
        source_title="Bengaluru North Heritage Notes",
        source_url="https://bangalorerural.nic.in/",
    ),
    VerifiedDevanahalliSpec(
        slug="muddenahalli-visvesvaraya-museum",
        title="Muddenahalli — Sir M. Visvesvaraya Birthplace & Engineering Museum",
        short_description=(
            "Ancestral home and museum of Bharat Ratna Sir M. Visvesvaraya at "
            "Muddenahalli celebrating Indian civil engineering heritage (1–2 hrs)."
        ),
        detailed_description=(
            "Visit Muddenahalli near Nandi Hills—birthplace of legendary engineer-statesman "
            "Sir M. Visvesvaraya—to explore his restored ancestral home, personal artefacts, "
            "and engineering museum celebrating KRS Dam and modern Mysore."
        ),
        locality="Muddenahalli",
        location_name="Sir M. Visvesvaraya Museum & Memorial, Muddenahalli, Chikkaballapura",
        latitude="13.386500",
        longitude="77.691500",
        primary_category="science-learning",
        secondary_categories=("heritage", "culture"),
        interest_tags=("visvesvaraya", "engineering-heritage", "museum", "muddenahalli"),
        search_aliases=("Muddenahalli Museum", "Visvesvaraya Birthplace"),
        themes=("science-learning", "heritage", "engineering"),
        attraction_type="HERITAGE_MUSEUM",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS", "COUPLE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO", "BUS"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Muddenahalli engineering heritage museum.",
        safety_information="Observe museum photography and exhibit rules.",
        how_to_reach="Muddenahalli village near Nandi Cross / Chikkaballapura.",
        public_transport_guidance="Buses to Nandi Cross or Chikkaballapura + local auto.",
        diy_instructions="Pair with Bhoga Nandeeshwara Temple and Nandi Hills in a morning loop.",
        best_time_to_visit="10:00 AM – 5:00 PM",
        what_to_carry=("Water bottle",),
        source_title="Muddenahalli Visvesvaraya Memorial",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedDevanahalliSpec(
        slug="vijayapura-town-heritage-walk",
        title="Vijayapura Town",
        short_description=(
            "Traditional rural market town near Devanahalli for old-town architecture, "
            "local markets, and cultural discovery (1–2 hrs)."
        ),
        detailed_description=(
            "Stroll through Vijayapura town east of Devanahalli to discover traditional "
            "verandah houses, historic temples, and lively agricultural produce markets."
        ),
        locality="Vijayapura",
        location_name="Vijayapura Town, Devanahalli Taluk, Bengaluru Rural",
        latitude="13.296500",
        longitude="77.801500",
        primary_category="local-exploration",
        secondary_categories=("heritage", "photography"),
        interest_tags=("old-town", "market-discovery", "rural-architecture", "vijayapura"),
        search_aliases=("Vijayapura Devanahalli", "Vijayapura Market"),
        themes=("local-exploration", "heritage", "culture"),
        attraction_type="HERITAGE_PRECINCT",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FRIENDS", "COUPLE"),
        transport_options=("BUS", "PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Devanahalli-taluk heritage town.",
        safety_information="Stay mindful of local street traffic in market lanes.",
        how_to_reach="12 km east of Devanahalli via Vijayapura Road.",
        public_transport_guidance="KSRTC/BMTC buses from Devanahalli to Vijayapura.",
        diy_instructions="Walk the morning market street and photograph traditional timber doorways.",
        best_time_to_visit="7:30 AM – 10:30 AM",
        what_to_carry=("Camera", "Water bottle"),
        source_title="Bengaluru Rural District — Vijayapura",
        source_url="https://bangalorerural.nic.in/",
    ),
    VerifiedDevanahalliSpec(
        slug="skandagiri-sunrise-trek",
        title="Skandagiri (Kalavara Durga) Guided Sunrise Trek",
        short_description=(
            "Iconic pre-dawn hill fort trek above the clouds near Chikkaballapura "
            "(forest permit required; 4–5 hrs)."
        ),
        detailed_description=(
            "Trek up Skandagiri (Kalavara Durga) in the Nandi range for sweeping "
            "cloud-sea sunrises and ruined fort walls. Official Karnataka Forest "
            "Department / EcoTourism booking is mandatory prior to arrival."
        ),
        locality="Chikkaballapura",
        location_name="Skandagiri (Kalavara Durga), Kalwara Village, Chikkaballapura",
        latitude="13.418500",
        longitude="77.683500",
        primary_category="adventure",
        secondary_categories=("nature", "photography"),
        interest_tags=("sunrise-trek", "skandagiri", "cloud-sea", "hill-fort", "permit-trek"),
        search_aliases=("Skandagiri Trek", "Kalavara Durga"),
        themes=("adventure", "trekking", "photography"),
        attraction_type="HILL_TREK",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=25000,
        cost_max_minor=60000,
        duration_min=240,
        duration_max=300,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "SOLO", "COUPLE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Verified permit-based sunrise trek; booking on myecotrip.com required.",
        safety_information=(
            "Pre-booked forest permit mandatory; carry a headlamp for pre-dawn ascent and "
            "wear gripped trekking shoes."
        ),
        how_to_reach="Kalwara village off Chikkaballapura–Nandi road (~62 km from Bengaluru).",
        public_transport_guidance="Private vehicle or cab recommended for 4:00 AM reporting time.",
        booking_instructions="Book official forest entry slot in advance on myecotrip.com.",
        best_time_to_visit="4:00 AM – 9:30 AM (Oct–Feb ideal)",
        what_to_carry=("Headlamp", "Gripped trekking shoes", "Warm layer", "2L water"),
        provider_name="Karnataka EcoTourism",
        provider_website="https://myecotrip.com/",
        source_title="Karnataka EcoTourism — Skandagiri",
        source_url="https://myecotrip.com/",
    ),
    VerifiedDevanahalliSpec(
        slug="kundana-betta-hill-fort",
        title="Kundana Betta",
        short_description=(
            "Lesser-known granite hill fort near Devanahalli offering Hoysala-era "
            "history and peaceful countryside views (2 hrs)."
        ),
        detailed_description=(
            "Explore Kundana Betta—documented by Bengaluru Rural district—an uncrowded "
            "alternative to Nandi Hills with ancient fort walls, boulder outcrops, and "
            "Hoysala-period history."
        ),
        locality="Kundana",
        location_name="Kundana Betta, Kundana Hobli, Devanahalli, Bengaluru Rural",
        latitude="13.241500",
        longitude="77.618500",
        primary_category="heritage",
        secondary_categories=("adventure", "nature"),
        interest_tags=("hill-fort", "kundana-betta", "hoysala-history", "devanahalli"),
        search_aliases=("Kundana Hill Fort", "Kundana Betta Devanahalli"),
        themes=("heritage", "adventure", "nature"),
        attraction_type="HILL_FORT",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=90,
        duration_max=150,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "SOLO", "COUPLE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Documented by Bengaluru Rural district administration; verify local access.",
        safety_information="Wear gripped shoes on rocky slopes and stick to daylight hours.",
        how_to_reach="Kundana village west of Devanahalli via Doddaballapura–Devanahalli road.",
        public_transport_guidance="Private vehicle or cab from Devanahalli.",
        diy_instructions="Climb during early morning for cool weather and open countryside views.",
        best_time_to_visit="6:30 AM – 9:30 AM",
        what_to_carry=("Gripped shoes", "Water bottle", "Sun cap"),
        source_title="Bengaluru Rural District — Kundana",
        source_url="https://bangalorerural.nic.in/en/tourist-places/",
    ),
    VerifiedDevanahalliSpec(
        slug="hullukudi-betta-hill-trek",
        title="Hullukudi Betta",
        short_description=(
            "Scenic hillock near Doddaballapura–Nandi belt with hilltop temple "
            "heritage and quiet rural landscapes (2–3 hrs)."
        ),
        detailed_description=(
            "Hike up Hullukudi Betta for rocky trail views, hilltop spiritual heritage, "
            "and unhurried panoramas of the Doddaballapura–Nandi countryside."
        ),
        locality="Nandi",
        location_name="Hullukudi Betta, Doddaballapura–Nandi Belt, Bengaluru Rural",
        latitude="13.348500",
        longitude="77.591500",
        primary_category="adventure",
        secondary_categories=("heritage", "nature"),
        interest_tags=("hill-trek", "hullukudi-betta", "countryside-views"),
        search_aliases=("Hullukudi Betta", "Hulukadi Betta"),
        themes=("adventure", "heritage"),
        attraction_type="HILL_TREK",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "SOLO"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Verified Doddaballapura–Nandi belt hill trek; check trail weather.",
        safety_information="Wear gripped footwear and avoid trekking in rain.",
        how_to_reach="Off Doddaballapura–Nandi road.",
        public_transport_guidance="Private vehicle or cab recommended.",
        diy_instructions="Start early morning and confirm base trailhead with villagers.",
        best_time_to_visit="6:30 AM – 10:00 AM",
        what_to_carry=("Gripped shoes", "2L water", "Sunscreen"),
        source_title="Bengaluru Rural Trekking Guide",
        source_url="https://bangalorerural.nic.in/en/tourist-place-category/adventure/",
    ),
    VerifiedDevanahalliSpec(
        slug="brahmagiri-hills-nandi",
        title="Brahmagiri Hills",
        short_description=(
            "Guided hill exploration in the Nandi range offering forest trails, "
            "granite ridges, and valley vistas (3 hrs)."
        ),
        detailed_description=(
            "Explore Brahmagiri Hills beside the Nandi range along guided hill trails "
            "with granite ridges and quiet scrub-forest biodiversity."
        ),
        locality="Nandi Hills",
        location_name="Brahmagiri Hills, Nandi Range, Chikkaballapura",
        latitude="13.362500",
        longitude="77.672500",
        primary_category="adventure",
        secondary_categories=("nature",),
        interest_tags=("brahmagiri", "nandi-range", "guided-hill-trek"),
        search_aliases=("Brahmagiri Hills Nandi",),
        themes=("adventure", "nature"),
        attraction_type="HILL_TREK",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=150,
        duration_max=210,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "SOLO"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Verified Nandi-range hill exploration; check forest boundary rules.",
        safety_information="Stick to permitted trails and confirm local forest guidelines.",
        how_to_reach="Adjacent to Nandi Hills base via Nandi village.",
        public_transport_guidance="Cab or private vehicle from Nandi Cross.",
        diy_instructions="Hire a local guide at Nandi village for safe trail navigation.",
        best_time_to_visit="6:30 AM – 10:30 AM",
        what_to_carry=("Trekking shoes", "2L water", "Cap"),
        source_title="Nandi Hills Range Trail Notes",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedDevanahalliSpec(
        slug="channakeshava-betta-trek",
        title="Channakeshava Betta",
        short_description=(
            "Rugged hill trek in the Nandi–Chikkaballapura range for landscape "
            "photography and panoramic ridge walks (3–4 hrs)."
        ),
        detailed_description=(
            "Trek the granite slopes of Channakeshava Betta (Channagiri) near Nandi "
            "Hills for sweeping views of the surrounding peaks and countryside."
        ),
        locality="Nandi Hills",
        location_name="Channakeshava Betta (Channagiri), Nandi Range, Chikkaballapura",
        latitude="13.382500",
        longitude="77.664500",
        primary_category="adventure",
        secondary_categories=("photography", "nature"),
        interest_tags=("channagiri", "channakeshava-betta", "hill-trek", "nandi-range"),
        search_aliases=("Channagiri Hills", "Channakeshava Betta"),
        themes=("adventure", "photography"),
        attraction_type="HILL_TREK",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=180,
        duration_max=240,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "SOLO"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Verified Nandi-range hill trek; confirm permit/weather before travel.",
        safety_information="Wear gripped shoes; avoid steep rock faces in mist or rain.",
        how_to_reach="Near Nandi Hills / Sultanpet village.",
        public_transport_guidance="Private vehicle or cab from Nandi Cross.",
        diy_instructions="Start early morning with sufficient water and offline maps.",
        best_time_to_visit="6:30 AM – 10:30 AM",
        what_to_carry=("Gripped shoes", "2L water", "Snacks"),
        source_title="Chikkaballapura Trekking Notes",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedDevanahalliSpec(
        slug="avathi-lake-devanahalli",
        title="Avathi Lake",
        short_description=(
            "District-recognised countryside lake near Devanahalli for birdwatching "
            "and sunrise photography from land-based paths (1–2 hrs)."
        ),
        detailed_description=(
            "Visit Avathi Lake—listed by Bengaluru Rural district administration—for "
            "quiet birdwatching and rural landscape photography from land-based paths."
        ),
        locality="Avathi",
        location_name="Avathi Lake, Avathi, Devanahalli Taluk, Bengaluru Rural",
        latitude="13.298500",
        longitude="77.721500",
        primary_category="nature",
        secondary_categories=("photography", "wildlife"),
        interest_tags=("birdwatching", "lake-photography", "avathi", "devanahalli"),
        search_aliases=("Avati Lake", "Avathi Kere"),
        themes=("nature", "photography"),
        attraction_type="LAKE",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FRIENDS", "FAMILY"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO", "BUS"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Documented Bengaluru Rural recreational lake; land-based only.",
        safety_information="Land-based observation only; do not swim or enter the water.",
        how_to_reach="Avathi village off NH-44, 6 km north of Devanahalli.",
        public_transport_guidance="Buses along NH-44 towards Chikkaballapura to Avathi stop.",
        diy_instructions="Walk the lakeside bund at sunrise and pair with Avati Betta.",
        best_time_to_visit="6:15 AM – 8:30 AM",
        what_to_carry=("Binoculars", "Camera", "Water bottle"),
        source_title="Bengaluru Rural District — Avathi Lake",
        source_url="https://bangalorerural.nic.in/en/tourist-places/",
    ),
    VerifiedDevanahalliSpec(
        slug="vrukshodyana-tree-park-devanahalli",
        title="Vrukshodyana Tree Park",
        short_description=(
            "District-recognised botanical tree park near Devanahalli for native tree "
            "identification and quiet nature walks (1–2 hrs)."
        ),
        detailed_description=(
            "Explore Vrukshodyana Tree Park near Devanahalli—recognised by the Bengaluru "
            "Rural district administration—for shaded walks, native tree identification, "
            "and botanical sketching."
        ),
        locality="Devanahalli",
        location_name="Vrukshodyana Tree Park, Devanahalli Taluk, Bengaluru Rural",
        latitude="13.262500",
        longitude="77.702500",
        primary_category="nature",
        secondary_categories=("science-learning", "wellness"),
        interest_tags=("tree-park", "botanical-learning", "native-trees", "devanahalli"),
        search_aliases=("Vrukshodyana Devanahalli", "Devanahalli Tree Park"),
        themes=("nature", "science-learning", "wellness"),
        attraction_type="TREE_PARK",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS", "COUPLE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Documented by Bengaluru Rural district administration.",
        safety_information="Stay on marked park trails and respect planted saplings.",
        how_to_reach="Off Devanahalli–Nandi corridor near Devanahalli.",
        public_transport_guidance="Auto or cab from Devanahalli Town.",
        diy_instructions="Walk the shaded trails and read native species markers.",
        best_time_to_visit="7:00 AM – 10:30 AM or 4:00 PM – 6:00 PM",
        what_to_carry=("Walking shoes", "Water bottle", "Sketchbook"),
        source_title="Bengaluru Rural District — Tree Park",
        source_url="https://bangalorerural.nic.in/en/tourist-places/",
    ),
    VerifiedDevanahalliSpec(
        slug="picket-fence-family-farm-nandi",
        title="Picket Fence the Family Farm",
        short_description=(
            "Affordable family farm at Nandi foothills offering supervised animal "
            "interaction, bird observation, and pottery (₹400 for 3 hrs)."
        ),
        detailed_description=(
            "Spend three hands-on hours at Picket Fence the Family Farm along SH-104 at "
            "Moodiganahalli near Nandi Hills—featuring supervised farm animal interaction, "
            "exotic bird observation, pottery, and agricultural learning."
        ),
        locality="Nandi",
        location_name="Picket Fence the Family Farm, SH-104, Moodiganahalli, Nandi Belt",
        latitude="13.342500",
        longitude="77.698500",
        primary_category="nature",
        secondary_categories=("creative-experiences", "science-learning"),
        interest_tags=("family-farm", "animal-interaction", "pottery", "bird-observation", "nandi"),
        search_aliases=("Picket Fence Farm", "Picket Fence Nandi Hills"),
        themes=("farming", "nature", "family"),
        attraction_type="EDUCATIONAL_FARM",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=40000,
        cost_max_minor=40000,
        duration_min=180,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "FRIENDS", "COUPLE", "SOLO"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Nandi foothills family farm; listed price ₹400 for 3 hours.",
        safety_information="Follow handler guidance during animal and bird interactions.",
        how_to_reach="State Highway 104, Moodiganahalli near Nandi Hills foothills.",
        public_transport_guidance="Cab or private vehicle from Devanahalli or Nandi Cross.",
        booking_instructions="Call +91 89711 74918 to confirm slot availability.",
        best_time_to_visit="9:30 AM – 5:30 PM",
        what_to_carry=("Closed walking shoes", "Sun cap", "Water bottle"),
        provider_name="Picket Fence the Family Farm",
        provider_website="https://www.google.com/maps",
        source_title="Picket Fence the Family Farm Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedDevanahalliSpec(
        slug="satya-anantham-equestrian-nandi",
        title="Satya Anantham",
        short_description=(
            "Equestrian and rural learning retreat at Nandi foothills offering horse "
            "riding, stable visits, pottery, and nature stays (2–5 hrs)."
        ),
        detailed_description=(
            "Become an equestrian for a morning at Satya Anantham in Gandhipura at the "
            "Nandi foothills—offering beginner horse riding, stable management, pottery, "
            "outdoor recreation, and overnight nature retreats."
        ),
        locality="Nandi",
        location_name="Satya Anantham, Gandhipura, Nandi Post, Chikkaballapura",
        latitude="13.364500",
        longitude="77.702500",
        primary_category="adventure",
        secondary_categories=("nature", "creative-experiences"),
        interest_tags=("horse-riding", "equestrian", "stable-visit", "pottery", "nandi-foothills"),
        search_aliases=("Satya Anantham Nandi", "Satya Anantham Horse Riding"),
        themes=("adventure", "equestrian", "nature"),
        attraction_type="EQUESTRIAN_RETREAT",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=250000,
        duration_min=120,
        duration_max=300,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "COUPLE", "FAMILY", "FRIENDS"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Verified Nandi foothills equestrian & creative retreat.",
        safety_information="Wear riding helmets and heeled/closed shoes during horse-riding sessions.",
        how_to_reach="Gandhipura, Nandi Post, Madakuhosahalli, Chikkaballapura.",
        public_transport_guidance="Cab or private vehicle from Nandi Cross / Devanahalli.",
        booking_instructions="Call +91 99801 01881 to book riding or day-retreat slots.",
        best_time_to_visit="7:00 AM – 11:00 AM or 3:30 PM – 6:00 PM",
        what_to_carry=("Closed-toe shoes", "Long trousers", "Sun cap"),
        provider_name="Satya Anantham",
        provider_website="https://www.google.com/maps",
        source_title="Satya Anantham Nandi Foothills Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedDevanahalliSpec(
        slug="nandi-nisarga-dhama-nanidam",
        title="Nandi Nisarga Dhama (NaNidam)",
        short_description=(
            "Nature-oriented eco-museum and environmental learning centre near Nandi "
            "Hills for heritage walks and nature photography (2–3 hrs)."
        ),
        detailed_description=(
            "Visit Nandi Nisarga Dhama (NaNidam) in Anghatta village near Nandi Hills for "
            "environmental interpretation, guided nature walks, eco-museum exhibits, and "
            "countryside stays."
        ),
        locality="Nandi",
        location_name="Nandi Nisarga Dhama (NaNidam), Anghatta Village, Nandi Hills",
        latitude="13.356500",
        longitude="77.694500",
        primary_category="science-learning",
        secondary_categories=("nature", "photography"),
        interest_tags=("eco-museum", "environmental-learning", "nanidam", "nandi-hills"),
        search_aliases=("NaNidam", "Nandi Nisarga Dhama"),
        themes=("nature", "science-learning", "sustainability"),
        attraction_type="ECO_MUSEUM",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=30000,
        cost_max_minor=120000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Nandi-corridor eco-museum & environmental learning centre.",
        safety_information="Follow campus trail markers and eco-guidelines.",
        how_to_reach="No. 112, Anghatta village near Nandi Hills.",
        public_transport_guidance="Cab or private vehicle from Nandi Cross.",
        booking_instructions="Call +91 81970 88434 to confirm eco-museum & walk timings.",
        best_time_to_visit="9:00 AM – 5:00 PM",
        what_to_carry=("Walking shoes", "Notebook", "Camera"),
        provider_name="Nandi Nisarga Dhama",
        provider_website="https://www.google.com/maps",
        source_title="Nandi Nisarga Dhama Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedDevanahalliSpec(
        slug="grover-zampa-vineyards-nandi",
        title="Grover Zampa Vineyards",
        short_description=(
            "Renowned Nandi Valley vineyard offering guided viticulture walks, "
            "fermentation science tours, and wine appreciation (2–3 hrs)."
        ),
        detailed_description=(
            "Tour Grover Zampa Vineyards in the Nandi Hills–Doddaballapura valley to "
            "learn grape cultivation, fermentation science, and barrel ageing. Wine "
            "tasting is strictly 21+ per Karnataka rules; non-alcoholic vineyard tour "
            "experiences are available."
        ),
        locality="Nandi",
        location_name="Grover Zampa Vineyards, Raghunathapur, Doddaballapura–Nandi Belt",
        latitude="13.318500",
        longitude="77.598500",
        primary_category="food",
        secondary_categories=("science-learning", "photography"),
        interest_tags=("vineyard-tour", "fermentation-science", "wine-appreciation", "nandi-valley"),
        search_aliases=("Grover Vineyards Nandi", "Grover Zampa Bangalore"),
        themes=("food", "science-learning", "agriculture"),
        attraction_type="VINEYARD",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=100000,
        cost_max_minor=250000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("COUPLE", "FRIENDS", "SOLO"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes=(
            "Verified Nandi Valley winery; wine tasting restricted to legal drinking age "
            "(21+ in Karnataka), non-alcoholic vineyard walk available."
        ),
        safety_information="Legal drinking age (21+) applies for tastings; arrange a designated driver.",
        how_to_reach="Raghunathapur, Doddaballapura–Nandi Hills corridor.",
        public_transport_guidance="Cab or private vehicle recommended.",
        booking_instructions="Book vineyard tour slots in advance (+91 63669 46331).",
        best_time_to_visit="10:30 AM – 4:30 PM",
        what_to_carry=("Valid photo ID", "Sun hat", "Camera"),
        provider_name="Grover Zampa Vineyards",
        provider_website="https://www.groverzampa.in/",
        source_title="Grover Zampa Vineyards Tours",
        source_url="https://www.groverzampa.in/",
    ),
    VerifiedDevanahalliSpec(
        slug="tribal-adventure-devanahalli",
        title="Tribal Adventure",
        short_description=(
            "Devanahalli off-road motorcycling park offering beginner dirt-bike "
            "training, balance drills, and obstacle-course riding (half-day)."
        ),
        detailed_description=(
            "Discover off-road motorcycling at Tribal Adventure in Chinnakempanahalli, "
            "Devanahalli—offering supervised beginner dirt-bike training, motorcycle "
            "balance and control, and structured obstacle-course riding."
        ),
        locality="Devanahalli",
        location_name="Tribal Adventure, Chinnakempanahalli, Devanahalli, Bengaluru Rural",
        latitude="13.231500",
        longitude="77.694500",
        primary_category="adventure",
        secondary_categories=("social-experiences",),
        interest_tags=("dirt-biking", "off-road-motorcycling", "obstacle-course", "devanahalli"),
        search_aliases=("Tribal Adventure Devanahalli", "Tribal Offroad Park"),
        themes=("adventure", "motorsport"),
        attraction_type="MOTORSPORT_TRAINING",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=150000,
        cost_max_minor=400000,
        duration_min=180,
        duration_max=240,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "SOLO", "CORPORATE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Verified Devanahalli instructor-led off-road motorcycling park.",
        safety_information="Full protective riding gear and helmet mandatory; follow instructor drills.",
        how_to_reach="Chinnakempanahalli near Devanahalli off NH-44.",
        public_transport_guidance="Cab or private vehicle from Devanahalli.",
        booking_instructions="Call +91 99866 99881 to book beginner or obstacle training packages.",
        best_time_to_visit="7:00 AM – 11:30 AM or 3:00 PM – 6:00 PM",
        what_to_carry=("Valid driving licence", "Ankle-high boots", "Water bottle"),
        provider_name="Tribal Adventure",
        provider_website="https://www.google.com/maps",
        source_title="Tribal Adventure Devanahalli Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedDevanahalliSpec(
        slug="vayu-velocity-gokarting-chikkaballapura",
        title="Vayu Velocity GoKarting & Cafe",
        short_description=(
            "Recreational outdoor go-karting track and cafe near Chikkaballapura "
            "along the Nandi corridor (1–2 hrs)."
        ),
        detailed_description=(
            "Stop by Vayu Velocity GoKarting & Cafe at Avalagurki near Chikkaballapura "
            "for recreational karting sessions and cafe pit-stops on a Nandi-belt drive."
        ),
        locality="Chikkaballapura",
        location_name="Vayu Velocity GoKarting & Cafe, Avalagurki, Chikkaballapura",
        latitude="13.408500",
        longitude="77.721500",
        primary_category="adventure",
        secondary_categories=("food", "social-experiences"),
        interest_tags=("go-karting", "motorsport", "cafe", "chikkaballapura"),
        search_aliases=("Vayu Velocity GoKarting", "Avalagurki GoKarting"),
        themes=("adventure", "motorsport"),
        attraction_type="MOTORSPORT_TRACK",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=45000,
        cost_max_minor=120000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "COUPLE", "SOLO", "FAMILY"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Verified Chikkaballapura-corridor outdoor go-karting track.",
        safety_information="Helmets and closed-toe shoes mandatory on the karting circuit.",
        how_to_reach="S. Gollahalli, Avalagurki off NH-44 near Chikkaballapura.",
        public_transport_guidance="Private vehicle or cab along NH-44.",
        booking_instructions="Call +91 88615 72096 for track hours and group slots.",
        best_time_to_visit="10:00 AM – 6:30 PM",
        what_to_carry=("Closed-toe shoes",),
        provider_name="Vayu Velocity GoKarting & Cafe",
        provider_website="https://www.google.com/maps",
        source_title="Vayu Velocity GoKarting Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedDevanahalliSpec(
        slug="windflower-prakruthi-resort-kundana",
        title="Windflower Prakruthi Resort and Spa",
        short_description=(
            "Green countryside resort in Kundana, Devanahalli for group adventure, "
            "outdoor recreation, and spa wellness (3–6 hrs)."
        ),
        detailed_description=(
            "Spend a refreshing day or weekend at Windflower Prakruthi Resort and Spa in "
            "Kundana Hobli near Devanahalli, offering outdoor team games, cycling lawns, "
            "and wellness programmes."
        ),
        locality="Kundana",
        location_name="Windflower Prakruthi Resort and Spa, Kundana Hobli, Devanahalli",
        latitude="13.238500",
        longitude="77.624500",
        primary_category="wellness",
        secondary_categories=("social-experiences", "adventure"),
        interest_tags=("resort-spa", "wellness", "group-recreation", "kundana", "devanahalli"),
        search_aliases=("Windflower Prakruthi Devanahalli",),
        themes=("wellness", "social-experiences"),
        attraction_type="WELLNESS_RESORT",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=150000,
        cost_max_minor=350000,
        duration_min=180,
        duration_max=360,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("COUPLE", "FAMILY", "CORPORATE", "FRIENDS"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Kundana Hobli wellness & day-outing resort.",
        safety_information="Confirm activity-specific inclusions and pool/spa timings.",
        how_to_reach="Hegganahalli, Kundana Hobli, Devanahalli.",
        public_transport_guidance="Cab or private vehicle from Devanahalli or Airport Road.",
        booking_instructions="Call 080 4901 5777 to confirm day-package and spa slots.",
        best_time_to_visit="9:30 AM – 6:00 PM",
        what_to_carry=("Comfortable attire", "Swimwear if using pool"),
        provider_name="Windflower Prakruthi Resort and Spa",
        provider_website="https://www.thewindflower.com/",
        source_title="Windflower Prakruthi Official Site",
        source_url="https://www.thewindflower.com/",
    ),
    VerifiedDevanahalliSpec(
        slug="stone-hills-glamping-nandi-road",
        title="Stone Hills",
        short_description=(
            "Hill-view glamping and countryside stay along Nandi Hills Road with "
            "organised outdoor experiences and stargazing (overnight)."
        ),
        detailed_description=(
            "Experience hill-view glamping and quiet countryside evenings at Stone Hills "
            "on Nandi Hills Road near Devanahalli, offering organised outdoor activities "
            "and clear-sky stargazing away from city lights."
        ),
        locality="Nandi",
        location_name="Stone Hills, Karahalli Post, Nandi Hills Road, Devanahalli Taluk",
        latitude="13.312500",
        longitude="77.694500",
        primary_category="nature",
        secondary_categories=("adventure", "wellness"),
        interest_tags=("glamping", "stargazing", "nandi-hills-road", "overnight-camp"),
        search_aliases=("Stone Hills Nandi Road", "Stone Hills Glamping"),
        themes=("nature", "adventure", "camping"),
        attraction_type="GLAMPING_CAMP",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=250000,
        cost_max_minor=600000,
        duration_min=720,
        duration_max=1080,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("COUPLE", "FRIENDS", "FAMILY"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Nandi Hills Road glamping & countryside stay.",
        safety_information="Stay within property boundaries after dark and carry a light jacket.",
        how_to_reach="25/1 Kempathimmanahalli, Karahalli Post, Nandi Hills Road.",
        public_transport_guidance="Cab or private vehicle from Devanahalli.",
        booking_instructions="Call +91 98450 44784 to book glamping tents.",
        best_time_to_visit="Check-in afternoon for sunset & stargazing",
        what_to_carry=("Light jacket", "Walking shoes", "Torch"),
        provider_name="Stone Hills",
        provider_website="https://www.google.com/maps",
        source_title="Stone Hills Nandi Road Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedDevanahalliSpec(
        slug="kempegowda-airport-t2-garden-architecture",
        title="Kempegowda International Airport — Terminal 2 Garden Architecture",
        short_description=(
            "Explore BLR Terminal 2's publicly accessible bamboo-clad 'Terminal in a "
            "Garden' architecture and indoor hanging gardens (1–2 hrs)."
        ),
        detailed_description=(
            "Appreciate sustainable airport architecture at Kempegowda International "
            "Airport Terminal 2's publicly accessible forecourt and arrivals/check-in "
            "zones, featuring engineered bamboo ceilings and lush vertical gardens. "
            "Restricted airside and operational areas are excluded."
        ),
        locality="Devanahalli",
        location_name="Kempegowda International Airport (Terminal 2 Public Areas), Devanahalli",
        latitude="13.198600",
        longitude="77.706600",
        primary_category="heritage",
        secondary_categories=("nature", "photography"),
        interest_tags=("terminal-2", "bamboo-architecture", "sustainable-design", "aviation-hub"),
        search_aliases=("BLR Terminal 2", "Kempegowda Airport T2"),
        themes=("architecture", "sustainability", "aviation"),
        attraction_type="ARCHITECTURAL_LANDMARK",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FRIENDS", "FAMILY", "COUPLE"),
        transport_options=("BUS", "CAB_AUTO", "PERSONAL_VEHICLE"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes=(
            "Publicly accessible landside T2 garden & architecture areas only; strictly "
            "follow airport security and photography rules."
        ),
        safety_information=(
            "Visit publicly accessible landside zones only; never enter restricted "
            "security areas or photograph security checkpoints."
        ),
        how_to_reach="Kempegowda International Airport, Devanahalli via NH-44.",
        public_transport_guidance="BMTC Vayu Vajra AC buses directly to BLR Terminal 2.",
        diy_instructions="Walk the T2 public garden plaza and landside bamboo concourse.",
        best_time_to_visit="Morning or evening (lit bamboo canopy after dusk)",
        what_to_carry=("Valid photo ID", "Walking shoes"),
        source_title="BLR Airport — Terminal 2",
        source_url="https://www.bengaluruairport.com/",
    ),
    VerifiedDevanahalliSpec(
        slug="isha-foundation-sadhguru-sannidhi-adiyogi",
        title="Isha Foundation Sadhguru Sannidhi (Adiyogi)",
        short_description=(
            "Monumental 112-ft Adiyogi sculpture, meditation space, and evening light "
            "show near Chikkaballapura (2–3 hrs)."
        ),
        detailed_description=(
            "Visit Isha Foundation's Sadhguru Sannidhi in Chikkaballapura to experience "
            "the 112-ft Adiyogi bust against the Nandi hills backdrop, guided meditation "
            "spaces, and the evening Adiyogi Divya Darshanam light-and-sound projection."
        ),
        locality="Chikkaballapura",
        location_name="Sadhguru Sannidhi (Isha Foundation), Avalagurki, Chikkaballapura",
        latitude="13.428500",
        longitude="77.728500",
        primary_category="wellness",
        secondary_categories=("heritage", "culture"),
        interest_tags=("adiyogi", "meditation", "isha-foundation", "chikkaballapura"),
        search_aliases=("Adiyogi Chikkaballapura", "Sadhguru Sannidhi"),
        themes=("wellness", "spirituality", "architecture"),
        attraction_type="SPIRITUAL_LANDMARK",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "COUPLE", "FRIENDS"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO", "BUS"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Chikkaballapura spiritual & architectural landmark.",
        safety_information="Follow campus footwear, silence, and parking regulations.",
        how_to_reach="Avalagurki, Chikkaballapura off NH-44 (~65 km from Bengaluru).",
        public_transport_guidance="KSRTC buses to Chikkaballapura + local auto/shuttle.",
        diy_instructions="Arrive by late afternoon for sunset views and the evening light show.",
        best_time_to_visit="4:00 PM – 8:00 PM",
        what_to_carry=("Modest attire", "Light shawl/jacket for evening", "Water bottle"),
        provider_name="Isha Foundation",
        provider_website="https://isha.sadhguru.org/",
        source_title="Isha Foundation — Sadhguru Sannidhi",
        source_url="https://isha.sadhguru.org/",
    ),
    VerifiedDevanahalliSpec(
        slug="sri-lakshmi-thimmaraya-swamy-temple-avathi",
        title="Sri Lakshmi Thimmaraya Swamy Temple",
        short_description=(
            "Hilltop temple at Avathi near Devanahalli documented by district tourism "
            "for sunrise views and spiritual heritage (1–2 hrs)."
        ),
        detailed_description=(
            "Climb the gentle hillock at Avathi to visit Sri Lakshmi Thimmaraya Swamy "
            "Temple—documented by Karnataka Tourism—for peaceful morning views over "
            "Avathi Lake and the Devanahalli plains."
        ),
        locality="Avathi",
        location_name="Sri Lakshmi Thimmaraya Swamy Temple, Avathi, Devanahalli Taluk",
        latitude="13.302500",
        longitude="77.724500",
        primary_category="heritage",
        secondary_categories=("nature", "culture"),
        interest_tags=("hilltop-temple", "avathi", "sunrise-views", "devanahalli"),
        search_aliases=("Avathi Thimmaraya Swamy Temple", "Avathi Hill Temple"),
        themes=("heritage", "nature"),
        attraction_type="HERITAGE_TEMPLE",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO", "BUS"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Documented Bengaluru Rural district tourism destination.",
        safety_information="Watch footing on stone steps; remove footwear at the shrine.",
        how_to_reach="Avathi village off NH-44 north of Devanahalli.",
        public_transport_guidance="Buses to Avathi stop + short walk.",
        diy_instructions="Pair with Avathi Lake and Avati Betta for a half-day Devanahalli outing.",
        best_time_to_visit="6:30 AM – 10:30 AM",
        what_to_carry=("Modest attire", "Water bottle"),
        source_title="Karnataka Tourism — Bengaluru Rural",
        source_url="https://karnatakatourism.org/en/destinations/bengaluru-rural/",
    ),
    VerifiedDevanahalliSpec(
        slug="shirdi-sai-baba-temple-devanahalli",
        title="Shirdi Sai Baba Temple, Devanahalli",
        short_description=(
            "Documented district spiritual landmark near Devanahalli for quiet "
            "devotional reflection (45–60 mins)."
        ),
        detailed_description=(
            "Visit the Shirdi Sai Baba Temple in the Devanahalli corridor—listed in "
            "district tourism directories—for peaceful spiritual reflection."
        ),
        locality="Devanahalli",
        location_name="Shirdi Sai Baba Temple, Devanahalli, Bengaluru Rural",
        latitude="13.238500",
        longitude="77.701500",
        primary_category="wellness",
        secondary_categories=("culture",),
        interest_tags=("sai-baba-temple", "devotional", "devanahalli"),
        search_aliases=("Devanahalli Sai Baba Temple",),
        themes=("wellness", "spirituality"),
        attraction_type="SPIRITUAL_LANDMARK",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS"),
        transport_options=("BUS", "CAB_AUTO", "PERSONAL_VEHICLE"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Documented Bengaluru Rural district spiritual destination.",
        safety_information="Observe quiet temple etiquette and footwear rules.",
        how_to_reach="Off NH-44 near Devanahalli.",
        public_transport_guidance="BMTC buses towards Devanahalli.",
        diy_instructions="Visit during morning or evening aarti hours.",
        best_time_to_visit="7:30 AM – 12:00 PM or 5:30 PM – 8:00 PM",
        what_to_carry=("Modest attire",),
        source_title="Karnataka Tourism — Bengaluru Rural",
        source_url="https://karnatakatourism.org/en/destinations/bengaluru-rural/",
    ),
    VerifiedDevanahalliSpec(
        slug="kaiwara-amaranarayana-kailasagiri-circuit",
        title="Kaiwara Tatayya Ashram, Amaranarayana Temple & Kailasagiri Caves",
        short_description=(
            "Extended Chikkaballapura day-trip circuit combining Nolamba-era "
            "Amaranarayana Temple, Kaiwara philosophy ashram, and Kailasagiri caves (2–4 hrs)."
        ),
        detailed_description=(
            "Explore the historic village of Kaiwara in the extended Devanahalli–"
            "Chikkaballapura cluster, pairing the ancient Amaranarayana Temple, Kaiwara "
            "Tatayya Ashram, and the nearby Kailasagiri rock-cut cave temples."
        ),
        locality="Kaiwara",
        location_name="Kaiwara & Kailasagiri, Chintamani Taluk, Chikkaballapura District",
        latitude="13.346500",
        longitude="77.991500",
        primary_category="heritage",
        secondary_categories=("culture", "wellness"),
        interest_tags=("amaranarayana-temple", "kaiwara", "kailasagiri-caves", "day-trip"),
        search_aliases=("Kaiwara Tatayya Ashram", "Kailasagiri Cave Temple"),
        themes=("heritage", "culture", "weekend-escape"),
        attraction_type="HERITAGE_PRECINCT",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=150,
        duration_max=240,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "FRIENDS", "SOLO"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO", "BUS"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified extended Chikkaballapura heritage & cave-temple circuit.",
        safety_information="Watch low ceilings inside Kailasagiri caves and carry water.",
        how_to_reach="Via Devanahalli–Vijayapura–H.Cross towards Kaiwara (~70 km from Bengaluru).",
        public_transport_guidance="KSRTC buses from Bengaluru/Chikkaballapura towards Chintamani/Kaiwara.",
        diy_instructions="Visit Amaranarayana Temple & Ashram first, then head to Kailasagiri caves.",
        best_time_to_visit="8:00 AM – 12:30 PM or 3:30 PM – 6:00 PM",
        what_to_carry=("Modest attire", "Water bottle", "Walking shoes"),
        source_title="Karnataka Tourism — Kaiwara & Kailasagiri",
        source_url="https://karnatakatourism.org/",
    ),
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in DEVANAHALLI_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    website=spec.provider_website,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified Devanahalli & Nandi-corridor experience provider.",
                )
                db.add(provider)
                db.flush()
            provider_id = provider.id

        exp = db.scalar(select(Experience).where(Experience.slug == spec.slug))
        is_new = exp is None
        if exp is None:
            exp = Experience(slug=spec.slug)
            db.add(exp)

        exp.title = spec.title
        exp.short_description = spec.short_description
        exp.detailed_description = spec.detailed_description
        exp.country = "India"
        exp.state = "Karnataka"
        exp.city = "Bengaluru"
        exp.locality = spec.locality
        exp.location_name = spec.location_name
        exp.latitude = Decimal(spec.latitude)
        exp.longitude = Decimal(spec.longitude)
        exp.interest_tags = list(spec.interest_tags)
        exp.search_aliases = list(spec.search_aliases)
        exp.themes = list(spec.themes)
        exp.attraction_type = spec.attraction_type
        exp.experience_type = spec.experience_type.value
        exp.offering_type = spec.offering_type.value
        exp.provider_id = provider_id
        exp.estimated_cost_min_minor = spec.cost_min_minor
        exp.estimated_cost_max_minor = spec.cost_max_minor
        exp.currency = "INR"
        exp.cost_basis = CostBasis.PER_PERSON.value
        exp.cost_type = spec.cost_type.value
        exp.estimated_duration_minutes = spec.duration_min
        exp.duration_max_minutes = spec.duration_max
        exp.difficulty = spec.difficulty.value
        exp.suitable_companions = list(spec.suitable_companions)
        exp.transport_options = list(spec.transport_options)
        exp.indoor_outdoor = spec.indoor_outdoor.value
        exp.best_time_to_visit = spec.best_time_to_visit
        exp.safety_information = spec.safety_information
        exp.how_to_reach = spec.how_to_reach
        exp.public_transport_guidance = spec.public_transport_guidance
        exp.diy_instructions = spec.diy_instructions
        exp.booking_instructions = spec.booking_instructions
        exp.what_to_carry = list(spec.what_to_carry)
        exp.age_suitability_confirmed = True
        exp.risk_level = spec.risk_level.value
        exp.verification_notes = spec.verification_notes
        exp.verification_status = VerificationStatus.VERIFIED.value
        exp.publication_status = PublicationStatus.PUBLISHED.value
        exp.last_verified_at = now
        exp.evidence_confidence = "HIGH"
        exp.verification_scope = "Curated Devanahalli, Airport & Nandi-corridor verified expansion"
        exp.publication_decision_reason = "Verified Devanahalli cluster expansion."
        exp.is_active = True
        db.flush()

        for idx, c_slug in enumerate((spec.primary_category, *spec.secondary_categories)):
            cat = categories_by_slug.get(c_slug)
            if cat is None:
                continue
            existing_link = db.scalar(
                select(ExperienceCategory).where(
                    ExperienceCategory.experience_id == exp.id,
                    ExperienceCategory.category_id == cat.id,
                )
            )
            if existing_link is None:
                db.add(
                    ExperienceCategory(
                        experience_id=exp.id,
                        category_id=cat.id,
                        is_primary=(idx == 0),
                    )
                )

        if spec.source_title and not exp.sources:
            db.add(
                ExperienceSource(
                    experience_id=exp.id,
                    source_type=SourceType.OFFICIAL_SITE.value,
                    source_title=spec.source_title,
                    source_url=spec.source_url,
                    observed_at=now,
                    verified_at=now,
                    is_confidential=False,
                )
            )
            db.add(
                ExperienceReview(
                    experience_id=exp.id,
                    decision=ReviewDecision.PUBLISH.value,
                    reason=spec.verification_notes,
                    evidence_references=[spec.source_url] if spec.source_url else [],
                    previous_verification_status=VerificationStatus.PENDING.value,
                    new_verification_status=VerificationStatus.VERIFIED.value,
                    previous_publication_status=PublicationStatus.REVIEW_REQUIRED.value,
                    new_publication_status=PublicationStatus.PUBLISHED.value,
                )
            )

        if not exp.media_items:
            db.add(
                ExperienceMedia(
                    experience_id=exp.id,
                    media_type=MediaType.ILLUSTRATION.value,
                    url=f"/images/experiences/{spec.primary_category}.svg",
                    alt_text=f"{spec.title} illustration",
                    attribution_text="CRAYZME Original Vector Illustration",
                    license_name="CRAYZME Proprietary",
                    display_order=0,
                    is_primary=True,
                )
            )

        if is_new:
            created += 1
        else:
            updated += 1

    db.commit()
    return {"created": created, "updated": updated, "total_specs": len(DEVANAHALLI_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("Devanahalli seed result:", res)
    engine.dispose()
