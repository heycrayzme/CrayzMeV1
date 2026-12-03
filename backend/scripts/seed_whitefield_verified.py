"""Idempotent seeder for verified Whitefield & East Bengaluru experiences (~15 km radius)."""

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
class VerifiedWhitefieldSpec:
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


WHITEFIELD_SPECS: tuple[VerifiedWhitefieldSpec, ...] = (
    VerifiedWhitefieldSpec(
        slug="kadugodi-tree-park",
        title="Kadugodi Tree Park",
        short_description=(
            "Urban forest park in Kadugodi for nature walks, tree identification, outdoor "
            "mindfulness, and forest photography."
        ),
        detailed_description=(
            "Escape into shaded eucalyptus and native tree trails at Kadugodi Tree Park near "
            "Whitefield for peaceful walks, tree spotting, and nature photography."
        ),
        locality="Kadugodi",
        location_name="Kadugodi Tree Park, Kadugodi, Whitefield, Bengaluru",
        latitude="12.999500",
        longitude="77.759800",
        primary_category="nature",
        secondary_categories=("photography", "wellness", "local-exploration"),
        interest_tags=("tree-park", "forest-walk", "mindfulness", "photography", "kadugodi"),
        search_aliases=("Kadugodi Forest", "Whitefield Tree Park"),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Urban Tree Park",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Kadugodi Tree Park DIY outing verified for CRAYZME.",
        safety_information="Stay on marked park trails; visit during daylight park hours.",
        how_to_reach="Near Kadugodi / Hope Farm Junction, Whitefield.",
        public_transport_guidance="Kadugodi Tree Park Metro (Purple Line) is right outside.",
        diy_instructions="Walk the shaded forest paths and practice tree identification.",
        best_time_to_visit="6:30 AM – 9:30 AM or 4:00 PM – 6:00 PM",
        what_to_carry=("Water bottle", "Comfortable walking shoes"),
        source_title="Kadugodi Tree Park Visitor Guide",
    ),
    VerifiedWhitefieldSpec(
        slug="nallurahalli-lake-viewpoint",
        title="Nallurahalli Lake Viewpoint",
        short_description=(
            "Morning jogging, sunset photography, and casual birdwatching at Nallurahalli Lake."
        ),
        detailed_description=(
            "Take a quick 30–60 minute lakeside walk or jog at Nallurahalli Lake Viewpoint in "
            "Whitefield with sunset views and casual birding."
        ),
        locality="Nallurahalli",
        location_name="Nallurahalli Lake Viewpoint, Nallurahalli, Whitefield, Bengaluru",
        latitude="12.971800",
        longitude="77.734500",
        primary_category="nature",
        secondary_categories=("photography", "wellness", "wildlife"),
        interest_tags=("lake", "jogging", "sunset-photography", "birdwatching", "nallurahalli"),
        search_aliases=("Nallurahalli Lake", "Nallurahalli Kere"),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Urban Lake Viewpoint",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Nallurahalli Lake DIY outing verified for CRAYZME.",
        safety_information="Use public lakeside paths during daylight/early evening.",
        how_to_reach="Nallurahalli, off Whitefield Main Road.",
        public_transport_guidance="Nallurahalli Metro (Purple Line) + short walk.",
        diy_instructions="Jog or walk the lakeside stretch at sunrise or sunset.",
        best_time_to_visit="6:00 AM – 8:30 AM or 5:15 PM – 6:30 PM",
        source_title="Nallurahalli Lake Public Access Info",
    ),
    VerifiedWhitefieldSpec(
        slug="seetharampalya-lake",
        title="Seetharampalya Lake",
        short_description=(
            "Hoodi lakeside greenery for bird photography and peaceful morning walks."
        ),
        detailed_description=(
            "Explore greenery along Seetharampalya Lake in Hoodi, photograph waterbirds, and "
            "enjoy a quiet 45–90 minute morning walk."
        ),
        locality="Hoodi",
        location_name="Seetharampalya Lake, Hoodi, Bengaluru",
        latitude="12.987500",
        longitude="77.716500",
        primary_category="nature",
        secondary_categories=("wildlife", "photography", "wellness"),
        interest_tags=("lake", "birdwatching", "morning-walk", "hoodi"),
        search_aliases=("Seetharampalya Kere", "Hoodi Lake"),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Urban Lake Trail",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Hoodi lakeside walk verified for CRAYZME.",
        safety_information="Stick to the perimeter walkway.",
        how_to_reach="Seetharampalya / Hoodi, off ITPL Main Road.",
        public_transport_guidance="Seetharampalya Metro (Purple Line) + short walk.",
        diy_instructions="Walk the perimeter path early morning with binoculars or camera.",
        best_time_to_visit="6:00 AM – 8:30 AM",
        source_title="Seetharampalya Lake Public Info",
    ),
    VerifiedWhitefieldSpec(
        slug="kundalahalli-lake",
        title="Kundalahalli Lake",
        short_description=(
            "Brookefield urban lake for nature photography, walking, and birdwatching."
        ),
        detailed_description=(
            "Visit Kundalahalli Lake in Brookefield for urban nature photography, lakeside "
            "walking, and birdwatching (check current walkway conditions)."
        ),
        locality="Brookefield",
        location_name="Kundalahalli Lake, Brookefield, Bengaluru",
        latitude="12.968200",
        longitude="77.718500",
        primary_category="nature",
        secondary_categories=("photography", "wildlife", "wellness"),
        interest_tags=("lake", "birdwatching", "photography", "walking", "brookefield"),
        search_aliases=("Kundalahalli Kere", "Brookefield Lake"),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Urban Lake",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Brookefield lake verified; check walkway conditions.",
        safety_information="Check current walkway conditions and avoid unfenced edges.",
        how_to_reach="Kundalahalli Gate / Brookefield, East Bengaluru.",
        public_transport_guidance="BMTC buses to Kundalahalli Gate + short walk.",
        diy_instructions="Walk the accessible lakeside stretch during morning hours.",
        best_time_to_visit="6:30 AM – 9:00 AM",
        source_title="Kundalahalli Lake Public Info",
    ),
    VerifiedWhitefieldSpec(
        slug="kannamangala-lake-park",
        title="Kannamangala Lake Park",
        short_description=(
            "Lakeside nature exploration, sunrise photography, and morning fitness walks in "
            "Kannamangala."
        ),
        detailed_description=(
            "Spend 1–2 hours exploring Kannamangala Lake Park near Whitefield for sunrise "
            "photography, bird spotting, and morning fitness walks."
        ),
        locality="Kannamangala",
        location_name="Kannamangala Lake Park, Kannamangala, Whitefield, Bengaluru",
        latitude="13.025200",
        longitude="77.756800",
        primary_category="nature",
        secondary_categories=("photography", "wellness", "wildlife"),
        interest_tags=("lake-park", "sunrise-photography", "fitness-walk", "kannamangala"),
        search_aliases=("Kannamangala Lake", "Kosini Enclave Lake"),
        themes=("Nature & Biodiversity", "Fitness & Wellness", "Photography"),
        attraction_type="Lakeside Park",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB", "BUS"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Kannamangala Lake Park verified for CRAYZME.",
        safety_information="Use designated park paths in daylight hours.",
        how_to_reach="Kannamangala, off Whitefield–Hoskote Road.",
        public_transport_guidance="Auto/cab from Kadugodi Metro (~15 min).",
        diy_instructions="Visit around sunrise for lakeside reflection photos and walks.",
        best_time_to_visit="6:00 AM – 8:30 AM",
        source_title="Kannamangala Lake Park Info",
    ),
    VerifiedWhitefieldSpec(
        slug="sadaramangala-lake",
        title="Sadaramangala Lake",
        short_description=(
            "Waterbird identification, nature photography, and sunrise walks along the KR Puram "
            "– Whitefield corridor."
        ),
        detailed_description=(
            "Explore Sadaramangala Lake along the KR Puram – Whitefield corridor for waterbird "
            "spotting, nature photography, and tranquil sunrise walks."
        ),
        locality="Whitefield",
        location_name="Sadaramangala Lake, KR Puram – Whitefield Corridor, Bengaluru",
        latitude="13.005800",
        longitude="77.737200",
        primary_category="nature",
        secondary_categories=("wildlife", "photography"),
        interest_tags=("waterbirds", "lake", "sunrise-walk", "photography", "whitefield"),
        search_aliases=("Sadaramangala Kere", "KR Puram Whitefield Lake"),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Urban Lake & Birding Spot",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Sadaramangala Lake DIY outing verified for CRAYZME.",
        safety_information="Stay on public bund paths.",
        how_to_reach="Sadaramangala, off Hoodi–Kadugodi Road.",
        public_transport_guidance="Pattandur Agrahara / Kadugodi Metro + short auto.",
        diy_instructions="Walk the perimeter early morning with binoculars.",
        best_time_to_visit="6:00 AM – 8:30 AM",
        source_title="Sadaramangala Lake Public Info",
    ),
    VerifiedWhitefieldSpec(
        slug="sunset-point-sheelavanthakere-lake",
        title="Sunset Point, Sheelavanthakere Lake",
        short_description=(
            "Golden-hour photography, sunset reflections, and relaxed walking in Ramagondanahalli."
        ),
        detailed_description=(
            "Catch golden-hour reflections and unwind with a relaxed 30–60 minute lakeside walk "
            "at Sunset Point, Sheelavanthakere Lake in Ramagondanahalli."
        ),
        locality="Ramagondanahalli",
        location_name="Sunset Point, Sheelavanthakere Lake, Ramagondanahalli, Whitefield, Bengaluru",
        latitude="12.959800",
        longitude="77.741800",
        primary_category="photography",
        secondary_categories=("nature", "wellness"),
        interest_tags=("sunset", "golden-hour", "lake", "walking", "ramagondanahalli"),
        search_aliases=("Sheelavanthakere Lake", "Whitefield Sunset Point"),
        themes=("Photography", "Nature & Biodiversity"),
        attraction_type="Lakeside Sunset Viewpoint",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Ramagondanahalli sunset point verified for CRAYZME.",
        safety_information="Use well-lit lakeside paths before dark.",
        how_to_reach="Ramagondanahalli, off Varthur Main Road.",
        public_transport_guidance="BMTC buses along Varthur Road + short walk.",
        diy_instructions="Arrive 30 minutes before sunset for golden-hour photography.",
        best_time_to_visit="5:15 PM – 6:30 PM",
        source_title="Sheelavanthakere Lake Sunset Point Info",
    ),
    VerifiedWhitefieldSpec(
        slug="fired-up-studio-whitefield",
        title="Fired Up",
        short_description=(
            "Unusual Hagadur creative studio offering fused-glass art, mosaic making, pottery "
            "painting, and craft workshops."
        ),
        detailed_description=(
            "Learn fused-glass art, mosaic making, pottery painting, and bespoke craft skills at "
            "Fired Up Studio on Biere Street, Hagadur, Whitefield."
        ),
        locality="Hagadur",
        location_name="Fired Up Studio, Biere Street, Hagadur, Whitefield, Bengaluru",
        latitude="12.963200",
        longitude="77.746800",
        primary_category="creative-experiences",
        secondary_categories=("culture", "wellness"),
        interest_tags=("fused-glass", "glass-art", "mosaic", "pottery-painting", "craft"),
        search_aliases=("Fired Up Studio", "Fused Glass Art Whitefield", "Biere Street Studio"),
        themes=("Creative Arts & Crafts",),
        attraction_type="Fused-Glass & Craft Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=100000,
        cost_max_minor=300000,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("AUTO_CAB", "CAR", "BUS"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Hagadur fused-glass studio verified; contact 72042 68464.",
        safety_information="Follow studio guidance when handling cut glass pieces.",
        how_to_reach="Biere Street, Hagadur, Whitefield.",
        public_transport_guidance="Auto/cab from Whitefield Main Road / Hope Farm.",
        booking_instructions="Contact 72042 68464 to book a fused-glass or mosaic workshop slot.",
        provider_name="Fired Up",
        source_title="Fired Up Studio Listing (Contact: 72042 68464)",
    ),
    VerifiedWhitefieldSpec(
        slug="mud-effects-pottery-studio-whitefield",
        title="Mud Effects Pottery Studio",
        short_description=(
            "Rooftop pottery studio on Whitefield Main Road for wheel pottery, clay modelling, "
            "and hand-building."
        ),
        detailed_description=(
            "Learn wheel pottery, clay modelling, and hand-building in a breezy rooftop studio "
            "setting at Mud Effects Pottery Studio on Whitefield Main Road."
        ),
        locality="Whitefield",
        location_name="Mud Effects Pottery Studio, Whitefield Main Road, Bengaluru",
        latitude="12.976500",
        longitude="77.749200",
        primary_category="creative-experiences",
        secondary_categories=("wellness",),
        interest_tags=("pottery", "wheel-pottery", "clay-modelling", "hand-building", "whitefield"),
        search_aliases=("Mud Effects", "Rooftop Pottery Whitefield"),
        themes=("Creative Arts & Crafts",),
        attraction_type="Rooftop Pottery Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=90000,
        cost_max_minor=250000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Whitefield rooftop pottery verified; contact 72598 08800.",
        safety_information="Pre-book sessions; wear clothes comfortable for clay work.",
        how_to_reach="Whitefield Main Road, Bengaluru.",
        public_transport_guidance="Hope Farm Channasandra / Whitefield Metro + short auto.",
        booking_instructions="Book via mudeffects.com or call 72598 08800.",
        provider_name="Mud Effects Pottery Studio",
        provider_website="https://mudeffects.com",
        source_title="Mud Effects Official Website (Contact: 72598 08800)",
        source_url="https://mudeffects.com",
    ),
    VerifiedWhitefieldSpec(
        slug="paint-cafe-studio-ecc-road",
        title="PAINT CAFE STUDIO",
        short_description=(
            "ECC Road creative studio for resin art, candle making, texture painting, and "
            "mixed-media art."
        ),
        detailed_description=(
            "Try resin art, candle making, texture painting, and mixed-media decoration in "
            "guided sessions at PAINT CAFE STUDIO on ECC Road, Whitefield."
        ),
        locality="Whitefield",
        location_name="PAINT CAFE STUDIO, ECC Road, Whitefield, Bengaluru",
        latitude="12.977200",
        longitude="77.741200",
        primary_category="creative-experiences",
        secondary_categories=("social-experiences", "wellness"),
        interest_tags=("resin-art", "candle-making", "texture-painting", "mixed-media", "ecc-road"),
        search_aliases=("Paint Cafe", "Resin Art Whitefield", "Candle Making Whitefield"),
        themes=("Creative Arts & Crafts",),
        attraction_type="Art & Craft Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=250000,
        duration_min=90,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated ECC Road art studio verified; contact 76769 76701.",
        safety_information="Ventilation and gloves provided for resin sessions.",
        how_to_reach="ECC Road, Whitefield.",
        public_transport_guidance="Pattandur Agrahara Metro (Purple Line) + 5 min auto.",
        booking_instructions="Call 76769 76701 to reserve a resin art or candle-making session.",
        provider_name="PAINT CAFE STUDIO",
        source_title="PAINT CAFE STUDIO Listing (Contact: 76769 76701)",
    ),
    VerifiedWhitefieldSpec(
        slug="rootedin-pattandur-agrahara",
        title="Rootedin",
        short_description=(
            "Pattandur Agrahara studio for beginner pottery workshops and structured ceramic-making "
            "courses."
        ),
        detailed_description=(
            "Join beginner-friendly pottery workshops or structured ceramic-making courses at "
            "Rootedin in Pattandur Agrahara, Whitefield."
        ),
        locality="Pattandur Agrahara",
        location_name="Rootedin, Pattandur Agrahara, Whitefield, Bengaluru",
        latitude="12.982500",
        longitude="77.738500",
        primary_category="creative-experiences",
        secondary_categories=("wellness",),
        interest_tags=("pottery", "ceramics", "beginner-pottery", "pattandur-agrahara"),
        search_aliases=("Rootedin Pottery", "Pattandur Pottery"),
        themes=("Creative Arts & Crafts",),
        attraction_type="Pottery & Ceramics Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=250000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Pattandur Agrahara pottery verified; contact 94321 78449.",
        safety_information="Pre-booking required for studio batches.",
        how_to_reach="Pattandur Agrahara, near ITPL, Whitefield.",
        public_transport_guidance="Pattandur Agrahara Metro (Purple Line) + short walk.",
        booking_instructions="Call 94321 78449 to confirm workshop dates and fees.",
        provider_name="Rootedin",
        source_title="Rootedin Listing (Contact: 94321 78449)",
    ),
    VerifiedWhitefieldSpec(
        slug="winique-pottery-prestige-ozone",
        title="Winique Pottery",
        short_description=(
            "Wheel throwing, hand-building, ceramics, and children's pottery programmes near "
            "Prestige Ozone, Whitefield."
        ),
        detailed_description=(
            "Learn wheel throwing, hand-building, and ceramic finishing or enrol kids in clay "
            "programmes at Winique Pottery near Prestige Ozone."
        ),
        locality="Whitefield",
        location_name="Winique Pottery, Prestige Ozone, Whitefield, Bengaluru",
        latitude="12.959200",
        longitude="77.744500",
        primary_category="creative-experiences",
        secondary_categories=("wellness",),
        interest_tags=("pottery", "wheel-throwing", "hand-building", "kids-pottery", "whitefield"),
        search_aliases=("Winique Pottery Studio", "Prestige Ozone Pottery"),
        themes=("Creative Arts & Crafts",),
        attraction_type="Pottery Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=220000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("AUTO_CAB", "CAR", "BUS"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Prestige Ozone pottery verified; contact 89714 12078.",
        safety_information="Confirm session timings in advance.",
        how_to_reach="Prestige Ozone area, Hagadur / Whitefield Main Road.",
        public_transport_guidance="Auto/cab from Whitefield Main Road.",
        booking_instructions="Call 89714 12078 to reserve a wheel or hand-building slot.",
        provider_name="Winique Pottery",
        source_title="Winique Pottery Listing (Contact: 89714 12078)",
    ),
    VerifiedWhitefieldSpec(
        slug="craft-so-sublime-thubarahalli",
        title="Craft So Sublime",
        short_description=(
            "Structured ceramic craftsmanship and pottery courses in Thubarahalli."
        ),
        detailed_description=(
            "Develop ceramic craftsmanship through structured pottery courses and guided studio "
            "practice at Craft So Sublime in Thubarahalli."
        ),
        locality="Thubarahalli",
        location_name="Craft So Sublime, Thubarahalli, Whitefield, Bengaluru",
        latitude="12.954500",
        longitude="77.721200",
        primary_category="creative-experiences",
        secondary_categories=("culture",),
        interest_tags=("pottery", "ceramics", "craftsmanship", "thubarahalli"),
        search_aliases=("Craft So Sublime Pottery", "Thubarahalli Pottery"),
        themes=("Creative Arts & Crafts",),
        attraction_type="Ceramics Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=90000,
        cost_max_minor=250000,
        duration_min=90,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Thubarahalli ceramics studio verified; contact 94491 12402.",
        safety_information="Course-based studio; confirm open batch availability.",
        how_to_reach="Thubarahalli, off Varthur Main Road.",
        public_transport_guidance="BMTC buses to Thubarahalli / Kundalahalli + short walk.",
        booking_instructions="Call 94491 12402 to inquire about upcoming ceramic courses.",
        provider_name="Craft So Sublime",
        source_title="Craft So Sublime Listing (Contact: 94491 12402)",
    ),
    VerifiedWhitefieldSpec(
        slug="namma-ashram-nallurahalli",
        title="Namma Ashram",
        short_description=(
            "Nallurahalli Road community hub for pottery, painting, journaling, music, reading "
            "circles, yoga, and meditation."
        ),
        detailed_description=(
            "Connect at Namma Ashram on Nallurahalli Road for community-led pottery, painting, "
            "journaling, acoustic music circles, reading clubs, yoga, and meditation."
        ),
        locality="Nallurahalli",
        location_name="Namma Ashram, Nallurahalli Road, Whitefield, Bengaluru",
        latitude="12.968800",
        longitude="77.736200",
        primary_category="creative-experiences",
        secondary_categories=("wellness", "social-experiences", "music-entertainment"),
        interest_tags=(
            "pottery",
            "painting",
            "journaling",
            "yoga",
            "meditation",
            "reading-circle",
            "community",
        ),
        search_aliases=("Namma Ashram Whitefield", "Nallurahalli Community Workshops"),
        themes=("Creative Arts & Crafts", "Fitness & Wellness"),
        attraction_type="Community Creative & Wellness Hub",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=30000,
        cost_max_minor=150000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Whitefield community space verified; contact 72042 29002.",
        safety_information="Workshop schedules vary; register ahead for specific circles.",
        how_to_reach="Nallurahalli Road, Whitefield.",
        public_transport_guidance="Nallurahalli Metro (Purple Line) + short auto.",
        booking_instructions="View upcoming workshops at nammaashram.com or call 72042 29002.",
        provider_name="Namma Ashram",
        provider_website="https://nammaashram.com",
        source_title="Namma Ashram Workshops & Events (Contact: 72042 29002)",
        source_url="https://nammaashram.com/workshops-and-events-whitefield-bangalore",
    ),
    VerifiedWhitefieldSpec(
        slug="equilibrium-climbing-station-hoodi",
        title="Equilibrium Climbing Station",
        short_description=(
            "Indoor rock climbing, bouldering, and beginner climbing technique sessions in Hoodi "
            "(indicative ₹800 onwards)."
        ),
        detailed_description=(
            "Try indoor bouldering and top-rope rock climbing at Equilibrium Climbing Station in "
            "Hoodi, suitable for first-timers and regular climbers."
        ),
        locality="Hoodi",
        location_name="Equilibrium Climbing Station, Hoodi, Whitefield, Bengaluru",
        latitude="12.991200",
        longitude="77.717800",
        primary_category="adventure",
        secondary_categories=("wellness", "social-experiences"),
        interest_tags=("rock-climbing", "bouldering", "indoor-climbing", "fitness", "hoodi"),
        search_aliases=("Equilibrium Climbing", "Hoodi Bouldering", "Indoor Climbing Whitefield"),
        themes=("Sports & Adventure", "Fitness & Wellness"),
        attraction_type="Indoor Climbing & Bouldering Gym",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=150000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Hoodi indoor climbing gym verified (indicative ₹800+).",
        safety_information="Complete safety orientation; rental climbing shoes available.",
        how_to_reach="Hoodi, off ITPL Main Road.",
        public_transport_guidance="Hoodi / Seetharampalya Metro (Purple Line).",
        booking_instructions="Check day-pass and gear rental pricing at the gym or website.",
        what_to_carry=("Athletic clothes", "Water bottle", "Socks"),
        provider_name="Equilibrium Climbing Station",
        source_title="Equilibrium Climbing Station Hoodi Info",
    ),
    VerifiedWhitefieldSpec(
        slug="torq03-marathahalli",
        title="Torq03",
        short_description=(
            "Go-karting, bowling, laser tag, and arcade challenges in Marathahalli (1–3 hours)."
        ),
        detailed_description=(
            "Spend 1–3 hours at Torq03 in Marathahalli racing go-karts, bowling, playing laser "
            "tag, and competing across arcade zones."
        ),
        locality="Marathahalli",
        location_name="Torq03, Marathahalli, Bengaluru",
        latitude="12.958200",
        longitude="77.701800",
        primary_category="adventure",
        secondary_categories=("social-experiences",),
        interest_tags=("go-karting", "bowling", "laser-tag", "arcade", "marathahalli"),
        search_aliases=("Torq03 Marathahalli", "Torq 03 Go Karting", "Marathahalli Bowling"),
        themes=("Sports & Adventure",),
        attraction_type="Motorsport & Entertainment Zone",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=180000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "FAMILY", "PARTNER", "SOLO"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Marathahalli entertainment & karting verified; 90084 90303.",
        safety_information="Closed-toe shoes and helmets required for go-karting.",
        how_to_reach="Outer Ring Road, Marathahalli.",
        public_transport_guidance="BMTC Outer Ring Road buses to Marathahalli.",
        booking_instructions="Call 90084 90303 to check slot wait times and combo packages.",
        what_to_carry=("Closed-toe shoes",),
        provider_name="Torq03",
        source_title="Torq03 Listing (Contact: 90084 90303)",
    ),
    VerifiedWhitefieldSpec(
        slug="breakout-escape-rooms-whitefield",
        title="Breakout Escape Rooms",
        short_description=(
            "Themed 1-hour escape room puzzles and mystery investigations in Whitefield for "
            "friends or family."
        ),
        detailed_description=(
            "Work together to solve clues, crack codes, and escape themed mystery rooms in "
            "roughly 60 minutes at Breakout Escape Rooms in Whitefield."
        ),
        locality="Whitefield",
        location_name="Breakout Escape Rooms, Whitefield, Bengaluru",
        latitude="12.971500",
        longitude="77.747500",
        primary_category="social-experiences",
        secondary_categories=("adventure",),
        interest_tags=("escape-room", "puzzles", "mystery", "group-game", "whitefield"),
        search_aliases=("Breakout Whitefield", "Escape Room Whitefield"),
        themes=("Sports & Adventure",),
        attraction_type="Interactive Escape Room",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=60000,
        cost_max_minor=120000,
        duration_min=60,
        duration_max=75,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "FAMILY", "PARTNER"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Whitefield escape room verified for CRAYZME.",
        safety_information="Non-strenuous indoor puzzle game; follow game-master briefing.",
        how_to_reach="Whitefield Main Road / ITPL corridor.",
        public_transport_guidance="Hope Farm / Whitefield Metro + short auto.",
        booking_instructions="Reserve a room theme and team slot in advance.",
        provider_name="Breakout Escape Rooms",
        source_title="Breakout Escape Rooms Whitefield Guide",
    ),
    VerifiedWhitefieldSpec(
        slug="play-arena-kasavanahalli",
        title="PLaY Arena",
        short_description=(
            "Multi-sport adventure park in Kasavanahalli with go-karting, paintball, archery, "
            "wall climbing, bowling, and pickleball."
        ),
        detailed_description=(
            "Spend 2–4 hours at PLaY Arena in Kasavanahalli (extended Whitefield radius) across "
            "go-karting, paintball, archery, wall climbing, bowling, and pickleball."
        ),
        locality="Kasavanahalli",
        location_name="PLaY Arena, Kasavanahalli, Sarjapur Road, Bengaluru",
        latitude="12.909200",
        longitude="77.677800",
        primary_category="adventure",
        secondary_categories=("social-experiences", "wellness"),
        interest_tags=(
            "go-karting",
            "paintball",
            "archery",
            "wall-climbing",
            "bowling",
            "pickleball",
        ),
        search_aliases=("Play Arena Sarjapur", "Play Arena Go Karting", "Archery Bangalore"),
        themes=("Sports & Adventure",),
        attraction_type="Multi-Activity Adventure Park",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=250000,
        duration_min=120,
        duration_max=240,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "FAMILY", "PARTNER", "SOLO"),
        transport_options=("CAR", "AUTO_CAB", "BUS"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Kasavanahalli multi-sport park verified; contact 99000 99911.",
        safety_information="Use provided protective gear for paintball, climbing, and karting.",
        how_to_reach="Kasavanahalli, off Sarjapur Road.",
        public_transport_guidance="Auto/cab via Varthur – Sarjapur Road.",
        booking_instructions="Call 99000 99911 to confirm activity slots and recharge cards.",
        what_to_carry=("Sports shoes", "Comfortable activewear"),
        provider_name="PLaY Arena",
        source_title="PLaY Arena Listing (Contact: 99000 99911)",
    ),
    VerifiedWhitefieldSpec(
        slug="parsec-whitefield-param-science-experience-centre",
        title="ParSEC Whitefield - Param Science Experience Centre",
        short_description=(
            "Interactive science experience centre at JP Tech Park, Whitefield where visitors "
            "touch, experiment, and build."
        ),
        detailed_description=(
            "Experiment hands-on with physics, optics, and engineering exhibits at ParSEC "
            "Whitefield (Param Science Experience Centre) in JP Tech Park."
        ),
        locality="Whitefield",
        location_name="ParSEC Whitefield, JP Tech Park, Whitefield, Bengaluru",
        latitude="12.978800",
        longitude="77.728500",
        primary_category="science-learning",
        secondary_categories=("local-exploration", "creative-experiences"),
        interest_tags=("science", "physics", "interactive-exhibits", "stem", "whitefield"),
        search_aliases=("ParSEC Whitefield", "Param Science Centre", "Param Science Experience"),
        themes=("Science & Technology",),
        attraction_type="Interactive Science Experience Centre",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=25000,
        cost_max_minor=60000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Whitefield science centre verified; contact 91872 00798.",
        safety_information="Confirm entry fee and open hours before visiting.",
        how_to_reach="JP Tech Park, Whitefield.",
        public_transport_guidance="Hoodi / Garudacharpalya Metro (Purple Line) + short auto.",
        booking_instructions="Call 91872 00798 to confirm entry tickets and timed slots.",
        provider_name="Param Science Experience Centre",
        source_title="ParSEC Whitefield Listing (Contact: 91872 00798)",
    ),
    VerifiedWhitefieldSpec(
        slug="hal-heritage-centre-and-aerospace-museum",
        title="HAL Heritage Centre and Aerospace Museum",
        short_description=(
            "Explore real aircraft, helicopters, jet engines, and Indian aviation history on Old "
            "Airport Road (2–3 hours)."
        ),
        detailed_description=(
            "Walk among vintage aircraft, helicopters, jet engines, and flight simulators at the "
            "HAL Heritage Centre and Aerospace Museum on Old Airport Road."
        ),
        locality="Old Airport Road",
        location_name="HAL Heritage Centre and Aerospace Museum, Old Airport Road, Bengaluru",
        latitude="12.954800",
        longitude="77.680500",
        primary_category="science-learning",
        secondary_categories=("heritage", "photography"),
        interest_tags=("aviation", "aircraft", "aerospace", "museum", "old-airport-road"),
        search_aliases=("HAL Aerospace Museum", "HAL Museum Bangalore", "Aviation Museum"),
        themes=("Science & Technology", "Heritage & Culture"),
        attraction_type="Aerospace & Aviation Museum",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=5000,
        cost_max_minor=15000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Old Airport Road aerospace museum verified for CRAYZME.",
        safety_information="Outdoor aircraft display lawn has minimal shade; carry sun protection.",
        how_to_reach="HAL Old Airport Road, near Marathahalli Bridge.",
        public_transport_guidance="BMTC buses along Old Airport Road to HAL Museum stop.",
        diy_instructions="Buy tickets at the gate and tour both indoor galleries and outdoor aircraft park.",
        best_time_to_visit="9:00 AM – 4:30 PM",
        what_to_carry=("Water bottle", "Sun hat"),
        provider_name="HAL Heritage Centre and Aerospace Museum",
        source_title="HAL Heritage Centre Visitor Information",
    ),
    VerifiedWhitefieldSpec(
        slug="jagriti-theatre-whitefield",
        title="Jagriti Theatre",
        short_description=(
            "Intimate Whitefield performing arts venue for live theatre, storytelling, and "
            "performing arts workshops."
        ),
        detailed_description=(
            "Experience live English and regional theatre, storytelling nights, and performing "
            "arts workshops at Jagriti Theatre in Whitefield."
        ),
        locality="Whitefield",
        location_name="Jagriti Theatre, Ramagondanahalli, Whitefield, Bengaluru",
        latitude="12.961800",
        longitude="77.743800",
        primary_category="music-entertainment",
        secondary_categories=("culture", "social-experiences"),
        interest_tags=("theatre", "live-performance", "storytelling", "arts", "whitefield"),
        search_aliases=("Jagriti Theatre Whitefield", "Live Theatre Whitefield"),
        themes=("Music & Performing Arts",),
        attraction_type="Live Theatre & Performing Arts Venue",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=30000,
        cost_max_minor=100000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Whitefield live theatre verified; programme dependent.",
        safety_information="Arrive 15 minutes before curtain; late entry may be restricted.",
        how_to_reach="Ramagondanahalli, Varthur Road, Whitefield.",
        public_transport_guidance="Auto/cab from Whitefield Main Road / Varthur Road.",
        booking_instructions="Check current plays and book tickets on jagrititheatre.com.",
        provider_name="Jagriti Theatre",
        provider_website="https://jagrititheatre.com",
        source_title="Jagriti Theatre Official Website",
        source_url="https://jagrititheatre.com",
    ),
    VerifiedWhitefieldSpec(
        slug="windmills-whitefield-live-jazz",
        title="Windmills",
        short_description=(
            "Live jazz, instrumental music, and visiting musician performances in Whitefield "
            "(programme dependent)."
        ),
        detailed_description=(
            "Enjoy intimate live jazz, blues, and instrumental performances by visiting artists "
            "at Windmills in Whitefield (2–3 hours, check performance calendar)."
        ),
        locality="Whitefield",
        location_name="Windmills, Whitefield, Bengaluru",
        latitude="12.982200",
        longitude="77.729500",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences", "culture"),
        interest_tags=("live-jazz", "instrumental-music", "concerts", "whitefield"),
        search_aliases=("Windmills Craftworks", "Windmills Jazz Whitefield"),
        themes=("Music & Performing Arts",),
        attraction_type="Live Music & Jazz Venue",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=100000,
        cost_max_minor=250000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("PARTNER", "FRIENDS", "SOLO"),
        transport_options=("METRO", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Whitefield live jazz venue verified; programme dependent.",
        safety_information="Check performance schedule and cover charges in advance.",
        how_to_reach="Near ITPL / Hoodi, Whitefield.",
        public_transport_guidance="Pattandur Agrahara / Hoodi Metro + short auto.",
        booking_instructions="Check the live music calendar and reserve seats before visiting.",
        best_time_to_visit="Evening performance sets (8:00 PM onwards)",
        provider_name="Windmills",
        source_title="Windmills Whitefield Performance Listings",
    ),
    VerifiedWhitefieldSpec(
        slug="old-whitefield-heritage-walk",
        title="Old Whitefield heritage walk",
        short_description=(
            "Discover Whitefield's Anglo-Indian history, old neighbourhoods, and settlement "
            "stories."
        ),
        detailed_description=(
            "Explore Old Whitefield's 19th-century Anglo-Indian settlement roots, historic "
            "bungalow lanes, and community landmarks on a guided or self-paced heritage walk."
        ),
        locality="Whitefield",
        location_name="Old Whitefield Inner Circle & Memorial Church Area, Bengaluru",
        latitude="12.969800",
        longitude="77.749900",
        primary_category="heritage",
        secondary_categories=("local-exploration", "culture"),
        interest_tags=("heritage-walk", "anglo-indian-history", "old-whitefield", "walking-tour"),
        search_aliases=("Whitefield Heritage Trail", "Anglo-Indian Whitefield Walk"),
        themes=("Heritage & Culture",),
        attraction_type="Neighbourhood Heritage Walk",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Old Whitefield heritage walk verified for CRAYZME.",
        safety_information="Walk in morning hours along quiet residential lanes.",
        how_to_reach="Whitefield Inner Circle, off Whitefield Main Road.",
        public_transport_guidance="Whitefield (Kadugodi) / Hope Farm Metro + short auto.",
        diy_instructions="Walk the Inner Circle lanes around Memorial Church and historic cottages.",
        best_time_to_visit="7:00 AM – 10:00 AM",
        what_to_carry=("Water bottle", "Walking shoes", "Sun cap"),
        source_title="Bengaluru Jatre / Whitefield Heritage Trail Information",
        source_url="https://bengalurujatre.in/events?location=Whitefield",
    ),
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in WHITEFIELD_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    website=spec.provider_website,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified Whitefield-area experience provider.",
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
        exp.verification_scope = "Curated Whitefield (~15 km) verified expansion"
        exp.publication_decision_reason = "Verified Whitefield-area experience expansion."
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
    return {"created": created, "updated": updated, "total_specs": len(WHITEFIELD_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("Whitefield seed result:", res)
    engine.dispose()
