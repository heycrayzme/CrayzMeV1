"""Idempotent seeder for verified HSR Layout & South-East Bengaluru experiences."""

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
class VerifiedHsrSpec:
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


HSR_SPECS: tuple[VerifiedHsrSpec, ...] = (
    VerifiedHsrSpec(
        slug="agara-lake-hsr",
        title="Agara Lake",
        short_description=(
            "HSR Sector 1 lake loop for sunrise photography, birdwatching, jogging, outdoor "
            "fitness, and nature journaling."
        ),
        detailed_description=(
            "Spend 1–2 hours at Agara Lake in HSR Sector 1 enjoying sunrise photography, "
            "birdwatching, paved jogging tracks, and outdoor mindfulness."
        ),
        locality="Agara",
        location_name="Agara Lake, HSR Layout Sector 1, Bengaluru",
        latitude="12.922500",
        longitude="77.641200",
        primary_category="nature",
        secondary_categories=("wildlife", "photography", "wellness"),
        interest_tags=("lake", "birdwatching", "jogging", "sunrise-photography", "hsr-layout"),
        search_aliases=("Agara Lake HSR", "Agara Kere"),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Urban Lake & Walking Track",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated HSR Sector 1 lake outing verified for CRAYZME.",
        safety_information="Use the fenced perimeter walking/jogging track during park hours.",
        how_to_reach="Agara Junction, Outer Ring Road / HSR Sector 1.",
        public_transport_guidance="BMTC Outer Ring Road / HSR buses to Agara Flyover.",
        diy_instructions="Enter from the HSR Sector 1 gate and walk the full lake loop.",
        best_time_to_visit="6:00 AM – 9:00 AM or 4:30 PM – 6:30 PM",
        what_to_carry=("Water bottle", "Walking/running shoes"),
        source_title="Agara Lake HSR Visitor Info",
    ),
    VerifiedHsrSpec(
        slug="kasavanahalli-lake-haralur",
        title="Kasavanahalli Lake",
        short_description=(
            "Peaceful nature walks, wetland photography, bird identification, and sunset "
            "exploration near Haralur."
        ),
        detailed_description=(
            "Enjoy a 45–90 minute walk at Kasavanahalli Lake in Haralur with wetland views, "
            "bird spotting, and sunset photography."
        ),
        locality="Haralur",
        location_name="Kasavanahalli Lake, Haralur, Bengaluru",
        latitude="12.911200",
        longitude="77.669500",
        primary_category="nature",
        secondary_categories=("wildlife", "photography", "wellness"),
        interest_tags=("lake", "wetland", "birdwatching", "sunset", "haralur"),
        search_aliases=("Kasavanahalli Kere", "Haralur Kasavanahalli Lake"),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Urban Wetland Lake",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("AUTO_CAB", "BIKE", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Haralur wetland lake verified for CRAYZME.",
        safety_information="Stick to the perimeter walking track.",
        how_to_reach="Haralur Main Road / Kasavanahalli.",
        public_transport_guidance="Auto/cab from HSR Layout or Sarjapur Road.",
        best_time_to_visit="6:00 AM – 8:30 AM or 5:00 PM – 6:30 PM",
        source_title="Kasavanahalli Lake Public Info",
    ),
    VerifiedHsrSpec(
        slug="kaikondrahalli-lake-sarjapur-road",
        title="Kaikondrahalli Lake",
        short_description=(
            "Community-restored wetland on Sarjapur Road for observing waterbirds and learning "
            "about urban lake conservation."
        ),
        detailed_description=(
            "Walk the 1.8 km perimeter of Kaikondrahalli Lake on Sarjapur Road, spot waterbirds, "
            "and explore one of Bengaluru's best-known community-restored wetlands."
        ),
        locality="Sarjapur Road",
        location_name="Kaikondrahalli Lake, Sarjapur Road, Bengaluru",
        latitude="12.915200",
        longitude="77.674500",
        primary_category="nature",
        secondary_categories=("wildlife", "photography", "wellness"),
        interest_tags=("wetland", "birdwatching", "lake-conservation", "sarjapur-road"),
        search_aliases=("Kaikondrahalli Kere", "Sarjapur Road Birding Lake"),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Community-Restored Wetland Lake",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Sarjapur Road wetland lake verified for CRAYZME.",
        safety_information="Visit during open park hours; carry binoculars for birdwatching.",
        how_to_reach="Opposite Fire Station, Sarjapur Main Road.",
        public_transport_guidance="BMTC buses along Sarjapur Road to Kaikondrahalli stop.",
        diy_instructions="Try identifying 10+ bird species along the amphitheatre and bund.",
        best_time_to_visit="6:00 AM – 9:00 AM or 4:30 PM – 6:30 PM",
        what_to_carry=("Binoculars", "Camera", "Water bottle"),
        source_title="Kaikondrahalli Lake Conservation Info",
    ),
    VerifiedHsrSpec(
        slug="harlur-lake-park",
        title="Harlur Lake Park",
        short_description=(
            "Haralur lakeside jogging, mindfulness walks, and golden-hour photography near "
            "Lakedew Residency."
        ),
        detailed_description=(
            "Take a 30–60 minute lakeside jog or golden-hour mindfulness walk at Harlur Lake "
            "Park."
        ),
        locality="Haralur",
        location_name="Harlur Lake Park, Lakedew Residency, Haralur, Bengaluru",
        latitude="12.906800",
        longitude="77.658500",
        primary_category="nature",
        secondary_categories=("wellness", "photography"),
        interest_tags=("jogging", "mindfulness", "golden-hour", "lake-park", "haralur"),
        search_aliases=("Haralur Lake", "Lakedew Lake Park"),
        themes=("Nature & Biodiversity", "Fitness & Wellness"),
        attraction_type="Neighbourhood Lakeside Park",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("WALK", "AUTO_CAB", "BUS"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Haralur lakeside park verified for CRAYZME.",
        safety_information="Stick to paved lakeside paths.",
        how_to_reach="Lakedew Residency / Haralur Road.",
        public_transport_guidance="Auto/cab from HSR Layout.",
        best_time_to_visit="6:00 AM – 8:30 AM or 5:00 PM – 6:30 PM",
        source_title="Harlur Lake Park Info",
    ),
    VerifiedHsrSpec(
        slug="storyzone-hsr-sector-7",
        title="StoryZone",
        short_description=(
            "HSR Sector 7 hobby studio for candle making, resin jewellery, miniature art, punch "
            "needle embroidery, Lippan art, calligraphy, batik, string art, and tie-dye."
        ),
        detailed_description=(
            "Discover hands-on craft workshops at StoryZone in HSR Sector 7 — spanning batik, "
            "punch needle embroidery, Lippan art, candle making, resin jewellery, calligraphy, "
            "and tie-dye (indicative ₹999–₹1,799)."
        ),
        locality="HSR Layout",
        location_name="StoryZone, HSR Layout Sector 7, Bengaluru",
        latitude="12.910200",
        longitude="77.634500",
        primary_category="creative-experiences",
        secondary_categories=("culture", "social-experiences"),
        interest_tags=(
            "candle-making",
            "resin-jewellery",
            "embroidery",
            "lippan-art",
            "calligraphy",
            "batik",
            "tie-dye",
        ),
        search_aliases=("StoryZone HSR", "Batik Workshop HSR", "Punch Needle HSR"),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Multi-Craft Hobby Workshop Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=99900,
        cost_max_minor=179900,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("AUTO_CAB", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated HSR Sector 7 craft studio verified; contact 73491 51504.",
        safety_information="Pre-book workshop batches; materials typically provided.",
        how_to_reach="HSR Layout Sector 7, Bengaluru.",
        public_transport_guidance="BMTC buses to HSR Sector 7 / 27th Main.",
        booking_instructions="Call 73491 51504 to confirm upcoming craft workshop schedules.",
        provider_name="StoryZone",
        source_title="StoryZone HSR Listing (Contact: 73491 51504)",
    ),
    VerifiedHsrSpec(
        slug="maati-sona-pottery-studio-hsr",
        title="Maati Sona Pottery Studio",
        short_description=(
            "HSR Sector 6 studio for wheel pottery, clay hand-building, ceramic painting, and "
            "pottery dates."
        ),
        detailed_description=(
            "Learn wheel pottery, clay hand-building, and ceramic painting at Maati Sona "
            "Pottery Studio in HSR Sector 6 (listed ₹2,000 for 2.5-hr introductory session; "
            "check current batch availability)."
        ),
        locality="HSR Layout",
        location_name="Maati Sona Pottery Studio, HSR Layout Sector 6, Bengaluru",
        latitude="12.912800",
        longitude="77.632800",
        primary_category="creative-experiences",
        secondary_categories=("wellness", "social-experiences"),
        interest_tags=("pottery", "wheel-pottery", "hand-building", "pottery-date", "hsr-layout"),
        search_aliases=("Maati Sona", "HSR Sector 6 Pottery"),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Pottery & Ceramics Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=200000,
        cost_max_minor=250000,
        duration_min=150,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("AUTO_CAB", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated HSR Sector 6 pottery verified; contact 89040 26005.",
        safety_information="Popular weekend batches sell out early; confirm availability.",
        how_to_reach="HSR Layout Sector 6, Bengaluru.",
        public_transport_guidance="Auto/cab from HSR BDA Complex / Silk Board.",
        booking_instructions="Check maatisona.com or call 89040 26005 for open slots.",
        provider_name="Maati Sona Pottery Studio",
        provider_website="https://maatisona.com",
        source_title="Maati Sona Official Website (Contact: 89040 26005)",
        source_url="https://maatisona.com",
    ),
    VerifiedHsrSpec(
        slug="claze-creative-space-hsr",
        title="Claze Creative Space",
        short_description=(
            "HSR Sector 6 ceramics studio for pottery-wheel techniques, glazing, kiln firing, "
            "and open studio practice (from ₹260)."
        ),
        detailed_description=(
            "Practise ceramics, wheel-throwing, glazing, and kiln firing at Claze Creative "
            "Space in HSR Sector 6 (open studio practice from ₹260; guided classes priced "
            "separately)."
        ),
        locality="HSR Layout",
        location_name="Claze Creative Space, HSR Layout Sector 6, Bengaluru",
        latitude="12.913500",
        longitude="77.633500",
        primary_category="creative-experiences",
        secondary_categories=("wellness",),
        interest_tags=("pottery", "ceramics", "glazing", "kiln-firing", "hsr-layout"),
        search_aliases=("Claze HSR", "Claze Pottery Studio"),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Ceramics & Open Pottery Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=26000,
        cost_max_minor=200000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("AUTO_CAB", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated HSR Sector 6 ceramics studio verified; 91871 52615.",
        safety_information="Follow kiln-room and glazing safety rules.",
        how_to_reach="HSR Layout Sector 6, Bengaluru.",
        public_transport_guidance="Auto/cab from HSR Sector 6.",
        booking_instructions="Book via clazecreativespace.com or call 91871 52615.",
        provider_name="Claze Creative Space",
        provider_website="https://clazecreativespace.com",
        source_title="Claze Creative Space Official Website (Contact: 91871 52615)",
        source_url="https://clazecreativespace.com",
    ),
    VerifiedHsrSpec(
        slug="art-beat-hsr-19th-main",
        title="Art Beat",
        short_description=(
            "19th Main Road, HSR studio for resin art, decorative clock making, texture "
            "painting, decoupage, canvas painting, and clay modelling."
        ),
        detailed_description=(
            "Join guided workshops in resin art, decorative clocks, texture painting, decoupage, "
            "canvas art, and clay modelling at Art Beat on 19th Main Road, HSR Layout (indicative "
            "₹799–₹2,999)."
        ),
        locality="HSR Layout",
        location_name="Art Beat, 19th Main Road, HSR Layout, Bengaluru",
        latitude="12.911800",
        longitude="77.644200",
        primary_category="creative-experiences",
        secondary_categories=("culture", "social-experiences"),
        interest_tags=(
            "resin-art",
            "texture-painting",
            "decoupage",
            "canvas-painting",
            "clay-modelling",
        ),
        search_aliases=("Art Beat HSR", "Resin Art HSR", "Art Beat Classes"),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Art & Craft Workshop Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=79900,
        cost_max_minor=299900,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("AUTO_CAB", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated 19th Main HSR art studio verified; contact 73539 41419.",
        safety_information="Use provided gloves and aprons for resin/paint work.",
        how_to_reach="19th Main Road, HSR Layout.",
        public_transport_guidance="BMTC buses to HSR BDA Complex / 19th Main.",
        booking_instructions="Check artbeatclasses.com or call 73539 41419.",
        provider_name="Art Beat",
        provider_website="https://www.artbeatclasses.com",
        source_title="Art Beat Official Website (Contact: 73539 41419)",
        source_url="https://www.artbeatclasses.com",
    ),
    VerifiedHsrSpec(
        slug="swaa-clay-studio-hsr",
        title="Swaa Clay Studio",
        short_description=(
            "Learn pottery, create handmade ceramic tableware, and explore ceramic craftsmanship "
            "(1–3 hours)."
        ),
        detailed_description=(
            "Spend 1–3 hours learning pottery and shaping handmade ceramic tableware at Swaa Clay "
            "Studio."
        ),
        locality="HSR Layout",
        location_name="Swaa Clay Studio, HSR / South-East Bengaluru",
        latitude="12.915500",
        longitude="77.642500",
        primary_category="creative-experiences",
        secondary_categories=("wellness",),
        interest_tags=("pottery", "ceramic-tableware", "clay", "craftsmanship"),
        search_aliases=("Swaa Clay", "Swaa Pottery Studio"),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Ceramics & Tableware Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=250000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("AUTO_CAB", "BUS"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated HSR-area ceramic studio verified for CRAYZME.",
        safety_information="Pre-book studio sessions in advance.",
        how_to_reach="HSR Layout / South-East Bengaluru.",
        public_transport_guidance="Auto/cab from HSR Layout.",
        provider_name="Swaa Clay Studio",
        source_title="Swaa Clay Studio LBB Listing",
    ),
    VerifiedHsrSpec(
        slug="clay-station-hsr-koramangala",
        title="Clay Station",
        short_description=(
            "Explore advanced ceramic techniques, terracotta jewellery, sculpting, and stoneware "
            "craftsmanship."
        ),
        detailed_description=(
            "Join workshops or structured courses in stoneware, sculpting, terracotta jewellery, "
            "and advanced ceramics at Clay Station."
        ),
        locality="Koramangala",
        location_name="Clay Station, Koramangala / HSR Corridor, Bengaluru",
        latitude="12.927800",
        longitude="77.630500",
        primary_category="creative-experiences",
        secondary_categories=("culture",),
        interest_tags=("pottery", "terracotta-jewellery", "sculpting", "stoneware", "ceramics"),
        search_aliases=("Clay Station Bangalore", "Clay Station Pottery"),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Ceramics & Sculpting Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=100000,
        cost_max_minor=350000,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated ceramics & sculpting studio verified; contact 95350 00629.",
        safety_information="Confirm workshop vs structured course schedules.",
        how_to_reach="Koramangala / HSR corridor.",
        public_transport_guidance="Auto/cab from HSR BDA or Koramangala.",
        booking_instructions="Call 95350 00629 to confirm batch dates and fees.",
        provider_name="Clay Station",
        source_title="Clay Station Listing (Contact: 95350 00629)",
    ),
    VerifiedHsrSpec(
        slug="beginner-woodworking-experience-singasandra",
        title="Beginner woodworking experience",
        short_description=(
            "Learn carpentry fundamentals — measuring, cutting, sanding, and assembling wooden "
            "objects under supervision in Singasandra (~₹2,066 + taxes)."
        ),
        detailed_description=(
            "Build a functional wooden piece from scratch in Singasandra while learning "
            "measuring, sawing, sanding, and joinery under instructor supervision."
        ),
        locality="Singasandra",
        location_name="Beginner Woodworking Workshop, Singasandra, Bengaluru",
        latitude="12.883500",
        longitude="77.648500",
        primary_category="creative-experiences",
        secondary_categories=("local-exploration",),
        interest_tags=("woodworking", "carpentry", "diy-wood", "joinery", "singasandra"),
        search_aliases=("Singasandra Woodworking", "Carpentry Workshop Bangalore"),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Supervised Carpentry Workshop",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=206600,
        cost_max_minor=250000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Singasandra carpentry workshop verified (~₹2,066 + taxes).",
        safety_information="Wear closed-toe shoes and provided eye/ear protection.",
        how_to_reach="Singasandra, Hosur Road (near HSR / Kudlu).",
        public_transport_guidance="Singasandra Metro (Yellow Line) / Hosur Road BMTC buses.",
        booking_instructions="Book an upcoming workshop slot via iamalive.app.",
        what_to_carry=("Closed-toe shoes",),
        source_title="IamAlive — Beginner Woodworking Experience",
        source_url="https://www.iamalive.app/experiences?filters=%7B%22city%22:%22bengaluru%22%7D&quickFilter=diy_art_craft_workshops",
    ),
    VerifiedHsrSpec(
        slug="namma-shuttle-hsr",
        title="Namma Shuttle",
        short_description=(
            "Learn badminton, play friendly matches, and develop doubles-playing techniques "
            "(1–2 hours)."
        ),
        detailed_description=(
            "Book court time or guided badminton drills at Namma Shuttle to sharpen footwork, "
            "doubles strategy, and match play."
        ),
        locality="HSR Layout",
        location_name="Namma Shuttle Badminton Court, HSR / South-East Bengaluru",
        latitude="12.914200",
        longitude="77.646500",
        primary_category="wellness",
        secondary_categories=("adventure", "social-experiences"),
        interest_tags=("badminton", "doubles", "court-sports", "fitness", "hsr-layout"),
        search_aliases=("Namma Shuttle Badminton",),
        themes=("Fitness & Wellness", "Adventure & Sports"),
        attraction_type="Indoor Badminton Arena",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=30000,
        cost_max_minor=80000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "PARTNER", "SOLO"),
        transport_options=("AUTO_CAB", "BUS", "BIKE"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated HSR-area badminton venue verified for CRAYZME.",
        safety_information="Non-marking badminton court shoes are typically required.",
        how_to_reach="HSR Layout / South-East Bengaluru.",
        public_transport_guidance="Auto/cab from HSR Layout.",
        what_to_carry=("Non-marking court shoes", "Racket (or rent on site)", "Water"),
        provider_name="Namma Shuttle",
        source_title="Namma Shuttle LBB Listing",
    ),
    VerifiedHsrSpec(
        slug="breakout-escape-rooms-koramangala",
        title="Breakout Escape Rooms — Koramangala",
        short_description=(
            "Timed 1-hour detective mystery and code-breaking escape room challenges in "
            "Koramangala."
        ),
        detailed_description=(
            "Step into an immersive themed mystery room in Koramangala, decipher codes, and "
            "escape within 60 minutes with friends or family."
        ),
        locality="Koramangala",
        location_name="Breakout Escape Rooms, Koramangala, Bengaluru",
        latitude="12.934800",
        longitude="77.624800",
        primary_category="social-experiences",
        secondary_categories=("adventure",),
        interest_tags=("escape-room", "detective", "puzzles", "group-game", "koramangala"),
        search_aliases=("Breakout Koramangala", "Escape Room Koramangala"),
        themes=("Adventure & Sports", "Social & Intellectual Gaming"),
        attraction_type="Interactive Escape Room",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=70000,
        cost_max_minor=130000,
        duration_min=60,
        duration_max=75,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "FAMILY", "PARTNER"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Koramangala escape room verified; contact 97423 86781.",
        safety_information="Arrive 15 minutes prior for briefing.",
        how_to_reach="Koramangala, ~15 min from HSR Layout.",
        public_transport_guidance="BMTC buses to Koramangala Sony World / Water Tank.",
        booking_instructions="Call 97423 86781 to reserve a room and team slot.",
        provider_name="Breakout Escape Rooms — Koramangala",
        source_title="Breakout Koramangala Listing (Contact: 97423 86781)",
    ),
    VerifiedHsrSpec(
        slug="now-boarding-board-game-cafe-hsr",
        title="Now Boarding Café (Board Game Café) - Terminal 2",
        short_description=(
            "HSR Sector 7 board-game café for strategic tabletop games, cooperative challenges, "
            "and gaming meetups (indicative ₹100/hr + GST)."
        ),
        detailed_description=(
            "Challenge friends or join tabletop gaming communities at Now Boarding Café - "
            "Terminal 2 in HSR Sector 7, featuring curated strategy and cooperative board games."
        ),
        locality="HSR Layout",
        location_name="Now Boarding Café - Terminal 2, HSR Layout Sector 7, Bengaluru",
        latitude="12.909800",
        longitude="77.636200",
        primary_category="social-experiences",
        secondary_categories=("food",),
        interest_tags=("board-games", "tabletop", "strategy-games", "social-cafe", "hsr-layout"),
        search_aliases=("Now Boarding Cafe HSR", "Board Game Cafe HSR"),
        themes=("Social & Intellectual Gaming",),
        attraction_type="Board Game Café",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=10000,
        cost_max_minor=50000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "PARTNER", "SOLO", "FAMILY"),
        transport_options=("AUTO_CAB", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated HSR Sector 7 board-game café verified; 89042 83855.",
        safety_information="Confirm hourly gaming cover charge and table reservation on weekends.",
        how_to_reach="HSR Layout Sector 7, Bengaluru.",
        public_transport_guidance="BMTC buses to HSR Sector 7 + short walk.",
        booking_instructions="Call 89042 83855 to reserve a table or check meetup nights.",
        provider_name="Now Boarding Café - Terminal 2",
        source_title="Now Boarding Café Listing (Contact: 89042 83855)",
    ),
    VerifiedHsrSpec(
        slug="live-the-game-hsr-sector-7",
        title="Live The Game",
        short_description=(
            "HSR Sector 7 social gaming hub for guided board games, social deduction, table "
            "tennis, and group challenges (2–3 hours)."
        ),
        detailed_description=(
            "Spend 2–3 hours at Live The Game in HSR Sector 7 playing guided strategy games, "
            "social deduction titles, table tennis, and team challenges."
        ),
        locality="HSR Layout",
        location_name="Live The Game, HSR Layout Sector 7, Bengaluru",
        latitude="12.909200",
        longitude="77.637800",
        primary_category="social-experiences",
        secondary_categories=("adventure",),
        interest_tags=("board-games", "social-deduction", "table-tennis", "group-games", "hsr"),
        search_aliases=("Live The Game HSR",),
        themes=("Social & Intellectual Gaming",),
        attraction_type="Social Gaming Lounge",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=30000,
        cost_max_minor=80000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "PARTNER", "SOLO", "FAMILY"),
        transport_options=("AUTO_CAB", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated HSR Sector 7 social gaming lounge verified; 81301 64342.",
        safety_information="Book group slots in advance on weekends.",
        how_to_reach="HSR Layout Sector 7.",
        public_transport_guidance="BMTC buses to HSR Sector 7.",
        booking_instructions="Call 81301 64342 to reserve a group gaming session.",
        provider_name="Live The Game",
        source_title="Live The Game Listing (Contact: 81301 64342)",
    ),
    VerifiedHsrSpec(
        slug="buddiezz-cafe-koramangala-6th-block",
        title="Buddiezz Cafe - Board Games Cafe",
        short_description=(
            "Koramangala 6th Block board-game café for social gaming, meeting new people, and "
            "community workshops."
        ),
        detailed_description=(
            "Join group strategy games, community meetups, and social tabletop nights at "
            "Buddiezz Cafe in Koramangala 6th Block."
        ),
        locality="Koramangala",
        location_name="Buddiezz Cafe, Koramangala 6th Block, Bengaluru",
        latitude="12.938500",
        longitude="77.626200",
        primary_category="social-experiences",
        secondary_categories=("food", "creative-experiences"),
        interest_tags=("board-games", "community-meetups", "strategy-games", "koramangala"),
        search_aliases=("Buddiezz Cafe", "Koramangala Board Games"),
        themes=("Social & Intellectual Gaming",),
        attraction_type="Board Game & Meetup Café",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=20000,
        cost_max_minor=60000,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "SOLO", "PARTNER"),
        transport_options=("BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Koramangala board-game café verified; 97110 18397.",
        safety_information="Check community meetup timings before dropping in solo.",
        how_to_reach="Koramangala 6th Block, Bengaluru.",
        public_transport_guidance="BMTC buses to Koramangala 6th Block / BDA Complex.",
        booking_instructions="Call 97110 18397 for table or meetup bookings.",
        provider_name="Buddiezz Cafe - Board Games Cafe",
        source_title="Buddiezz Cafe Listing (Contact: 97110 18397)",
    ),
    VerifiedHsrSpec(
        slug="the-binge-club-private-theatre",
        title="The Binge Club",
        short_description=(
            "Organise a private cinema screening with friends or family on a large screen "
            "(2–3 hours)."
        ),
        detailed_description=(
            "Book a private mini-theatre at The Binge Club to watch your chosen film or match "
            "with friends or family."
        ),
        locality="Koramangala",
        location_name="The Binge Club, Koramangala / HSR Corridor, Bengaluru",
        latitude="12.932500",
        longitude="77.628500",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=("private-theatre", "cinema", "movie-night", "friends-outing"),
        search_aliases=("Binge Club Private Theatre", "Private Movie Screening Bangalore"),
        themes=("Music & Performing Arts", "Social & Intellectual Gaming"),
        attraction_type="Private Cinema Screening Room",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=100000,
        cost_max_minor=300000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "FAMILY", "PARTNER"),
        transport_options=("AUTO_CAB", "BUS", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated private cinema experience verified for CRAYZME.",
        safety_information="Advance slot reservation required; bring your own streaming login if needed.",
        how_to_reach="Koramangala / HSR corridor.",
        public_transport_guidance="Auto/cab from HSR Layout or Koramangala.",
        provider_name="The Binge Club",
        source_title="The Binge Club LBB Listing",
    ),
    VerifiedHsrSpec(
        slug="bloom-creative-zone-hsr",
        title="Bloom Creative Zone",
        short_description=(
            "HSR event space for stand-up comedy, open-mic performances, dance workshops, and "
            "creative community events."
        ),
        detailed_description=(
            "Catch live stand-up comedy, open mics, dance workshops, and community gatherings at "
            "Bloom Creative Zone in HSR Layout (1–3 hours, event-based)."
        ),
        locality="HSR Layout",
        location_name="Bloom Creative Zone, HSR Layout, Bengaluru",
        latitude="12.912200",
        longitude="77.638800",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences", "creative-experiences"),
        interest_tags=("stand-up-comedy", "open-mic", "dance-workshop", "community-events", "hsr"),
        search_aliases=("Bloom Creative HSR", "Open Mic HSR"),
        themes=("Music & Performing Arts",),
        attraction_type="Performing Arts & Community Space",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=20000,
        cost_max_minor=80000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("AUTO_CAB", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated HSR performing arts space verified; event-based.",
        safety_information="Check current event schedule and tickets before travelling.",
        how_to_reach="HSR Layout, Bengaluru.",
        public_transport_guidance="BMTC buses to HSR BDA Complex.",
        booking_instructions="Check upcoming comedy/open-mic listings and book tickets online.",
        provider_name="Bloom Creative Zone",
        source_title="Bloom Creative Zone Event Listings",
    ),
    VerifiedHsrSpec(
        slug="the-laugh-junction-hsr",
        title="The Laugh Junction",
        short_description=(
            "HSR stand-up comedy venue showcasing local comedians and regional-language comedy "
            "nights."
        ),
        detailed_description=(
            "Spend 1–2 hours watching live stand-up comedy sets and regional-language shows at "
            "The Laugh Junction in HSR Layout (event-based)."
        ),
        locality="HSR Layout",
        location_name="The Laugh Junction, HSR Layout, Bengaluru",
        latitude="12.911500",
        longitude="77.641500",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=("stand-up-comedy", "comedy-club", "live-shows", "hsr-layout"),
        search_aliases=("Laugh Junction HSR", "Stand Up Comedy HSR"),
        themes=("Music & Performing Arts",),
        attraction_type="Stand-Up Comedy Venue",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=29900,
        cost_max_minor=79900,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("AUTO_CAB", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated HSR comedy club verified; check show schedule.",
        safety_information="Event-based; verify show language and age rating before booking.",
        how_to_reach="HSR Layout, Bengaluru.",
        public_transport_guidance="Auto/cab or BMTC bus to HSR Layout.",
        booking_instructions="Check upcoming showtimes on BookMyShow / local listings.",
        provider_name="The Laugh Junction",
        source_title="The Laugh Junction HSR Event Listings",
    ),
    VerifiedHsrSpec(
        slug="silaa-the-garden-cafe-hsr",
        title="Silaa The Garden Cafe",
        short_description=(
            "Community music jamming, Hindi & Telugu musical sessions, and social gatherings "
            "in HSR Layout."
        ),
        detailed_description=(
            "Join live acoustic and community music jamming sessions (including Hindi & Telugu "
            "sing-alongs) at Silaa The Garden Cafe (1–3 hours, event-based)."
        ),
        locality="HSR Layout",
        location_name="Silaa The Garden Cafe, HSR Layout, Bengaluru",
        latitude="12.913800",
        longitude="77.639500",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences", "food"),
        interest_tags=("music-jamming", "sing-along", "live-music", "community", "hsr-layout"),
        search_aliases=("Silaa Garden Cafe", "Hindi Jamming HSR"),
        themes=("Music & Performing Arts",),
        attraction_type="Community Music Jamming Café",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=30000,
        cost_max_minor=80000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("AUTO_CAB", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated HSR music jamming venue verified; check event dates.",
        safety_information="Event-based programme; confirm session dates before visiting.",
        how_to_reach="HSR Layout, Bengaluru.",
        public_transport_guidance="Auto/cab from HSR BDA Complex.",
        booking_instructions="Check upcoming jamming sessions on BookMyShow and book a pass.",
        provider_name="Silaa The Garden Cafe",
        source_title="Silaa The Garden Cafe Event Listings",
    ),
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in HSR_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    website=spec.provider_website,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified HSR Layout experience provider.",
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
        exp.verification_scope = "Curated HSR Layout (~10–15 km) verified expansion"
        exp.publication_decision_reason = "Verified HSR-area experience expansion."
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
    return {"created": created, "updated": updated, "total_specs": len(HSR_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("HSR Layout seed result:", res)
    engine.dispose()
