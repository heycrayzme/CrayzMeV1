"""Idempotent seeder for verified Chandapura, Anekal & Hosur/Thally experiences."""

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
class VerifiedAnekalSpec:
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


ANEKAL_SPECS: tuple[VerifiedAnekalSpec, ...] = (
    VerifiedAnekalSpec(
        slug="dodda-kere-anekal",
        title="Dodda kere – Anekal",
        short_description=(
            "Anekal lake for birdwatching, wetland ecology, and sunset photography (1–2 hours)."
        ),
        detailed_description=(
            "Explore Dodda Kere in Anekal for morning birdwatching, wetland observation, and "
            "sunset photography from land-based paths."
        ),
        locality="Anekal",
        location_name="Dodda Kere, Anekal, Bengaluru Urban",
        latitude="12.712800",
        longitude="77.697500",
        primary_category="nature",
        secondary_categories=("wildlife", "photography"),
        interest_tags=("birdwatching", "wetland", "sunset-photography", "anekal"),
        search_aliases=("Dodda Kere Anekal", "Anekal Lake"),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Rural Wetland Lake",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "BIKE", "BUS"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Anekal lake verified for CRAYZME.",
        safety_information="Land-based only; swimming, fishing, and boating are not permitted.",
        how_to_reach="Anekal Town, South Bengaluru.",
        public_transport_guidance="BMTC / KSRTC buses to Anekal.",
        source_title="Anekal Taluk Lake Directory",
    ),
    VerifiedAnekalSpec(
        slug="muthanallur-lake",
        title="Muthanallur Lake",
        short_description=(
            "Birdwatching, rural landscapes, and nature journaling at Muthanallur Lake "
            "(1–2 hours)."
        ),
        detailed_description=(
            "Visit Muthanallur Lake near Chandapura–Sarjapur for bird identification, rural "
            "landscape photography, and quiet nature journaling."
        ),
        locality="Muthanallur",
        location_name="Muthanallur Lake, Chandapura–Sarjapur Corridor, Bengaluru",
        latitude="12.838200",
        longitude="77.728500",
        primary_category="wildlife",
        secondary_categories=("nature", "photography"),
        interest_tags=("birdwatching", "rural-landscapes", "nature-journaling", "muthanallur"),
        search_aliases=("Muthanallur Kere",),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Birdwatching Wetland Lake",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "BIKE", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Muthanallur birdwatching lake verified for CRAYZME.",
        safety_information="Land-based only; swimming, fishing, and boating are not permitted.",
        how_to_reach="Muthanallur, between Chandapura and Dommasandra.",
        public_transport_guidance="Auto/cab from Chandapura or Dommasandra.",
        best_time_to_visit="6:00 AM – 9:00 AM",
        source_title="Anekal Taluk Birding Info",
    ),
    VerifiedAnekalSpec(
        slug="hennagara-lake",
        title="Hennagara Lake",
        short_description=(
            "Birdwatching and wetland photography at Hennagara Lake near Bommasandra "
            "(1–2 hours)."
        ),
        detailed_description=(
            "Explore Hennagara Lake for early-morning birdwatching and peaceful wetland "
            "photography."
        ),
        locality="Hennagara",
        location_name="Hennagara Lake, Jigani–Bommasandra Corridor, Bengaluru",
        latitude="12.785200",
        longitude="77.674500",
        primary_category="wildlife",
        secondary_categories=("nature", "photography"),
        interest_tags=("birdwatching", "wetland-photography", "hennagara"),
        search_aliases=("Hennagara Kere",),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Birdwatching Wetland Lake",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "BIKE", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Hennagara birdwatching lake verified for CRAYZME.",
        safety_information="Land-based only; swimming, fishing, and boating are not permitted.",
        how_to_reach="Hennagara, off Hosur Road / Bommasandra–Jigani Link.",
        public_transport_guidance="Auto/cab from Bommasandra.",
        best_time_to_visit="6:00 AM – 9:00 AM",
        source_title="Anekal Taluk Birding Info",
    ),
    VerifiedAnekalSpec(
        slug="kommasandra-lake-anekal",
        title="Kommasandra Lake ಕೊಮ್ಮಸಂದ್ರ ಕೆರೆ",
        short_description=(
            "Peaceful nature walks and village landscapes at Kommasandra Lake (45–90 minutes)."
        ),
        detailed_description=(
            "Take a calm 45–90 minute walk at Kommasandra Lake enjoying rural village "
            "landscapes and lakeside birdlife."
        ),
        locality="Kommasandra",
        location_name="Kommasandra Lake, Anekal Taluk, Bengaluru",
        latitude="12.826500",
        longitude="77.742500",
        primary_category="nature",
        secondary_categories=("photography", "wellness"),
        interest_tags=("nature-walk", "village-landscapes", "kommasandra"),
        search_aliases=("Kommasandra Kere",),
        themes=("Nature & Biodiversity",),
        attraction_type="Village Lakeside Trail",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("CAR", "BIKE", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Kommasandra Lake verified for CRAYZME.",
        safety_information="Land-based only; swimming, fishing, and boating are not permitted.",
        how_to_reach="Kommasandra, off Dommasandra–Chandapura Road.",
        public_transport_guidance="Car/bike or auto from Chandapura.",
        source_title="Anekal Taluk Lake Directory",
    ),
    VerifiedAnekalSpec(
        slug="singena-agrahara-lake",
        title="Singena Agrahara lake/Kere",
        short_description=(
            "Wetland observation and rural photography at Singena Agrahara Lake (1–2 hours)."
        ),
        detailed_description=(
            "Explore Singena Agrahara Kere near Huskur / Chandapura for wetland bird "
            "observation and rural photography."
        ),
        locality="Chandapura",
        location_name="Singena Agrahara Lake, Huskur–Chandapura, Bengaluru",
        latitude="12.815800",
        longitude="77.694500",
        primary_category="nature",
        secondary_categories=("wildlife", "photography"),
        interest_tags=("wetland", "rural-photography", "lake", "chandapura"),
        search_aliases=("Singena Agrahara Kere",),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Rural Wetland Lake",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("CAR", "BIKE", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Singena Agrahara lake verified for CRAYZME.",
        safety_information="Land-based only; swimming, fishing, and boating are not permitted.",
        how_to_reach="Singena Agrahara, off Huskur / Chandapura Road.",
        public_transport_guidance="Auto/cab from Bommasandra / Chandapura.",
        source_title="Anekal Taluk Lake Directory",
    ),
    VerifiedAnekalSpec(
        slug="yash-farm-stays-chandapura",
        title="Yash Farm Stays",
        short_description=(
            "Narayanaghatta organic farmstay offering guided organic farm tours, earth "
            "architecture (mud/straw/stone), feeding indigenous cows, yoga, and volunteering."
        ),
        detailed_description=(
            "Experience sustainable countryside living at Yash Farm Stays on Chandapura–"
            "Dommasandra Road — including organic farm tours, earth architecture, cow & "
            "chicken care, yoga, and seasonal volunteering."
        ),
        locality="Chandapura",
        location_name="Yash Farm Stays, Narayanaghatta, Chandapura–Dommasandra Road",
        latitude="12.818500",
        longitude="77.728200",
        primary_category="nature",
        secondary_categories=("wellness", "culture"),
        interest_tags=(
            "organic-farm",
            "earth-architecture",
            "sustainable-living",
            "yoga",
            "indigenous-cows",
            "chandapura",
        ),
        search_aliases=("Yash Farm Stay Narayanaghatta",),
        themes=("Farming, Organic Agriculture & Sustainable Living",),
        attraction_type="Organic Farmstay & Sustainable Living Centre",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=100000,
        cost_max_minor=450000,
        duration_min=180,
        duration_max=480,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "PARTNER", "SOLO", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated organic farmstay verified; contact 76767 73750.",
        safety_information="Pre-booking required for farm tours, day visits, or stays.",
        how_to_reach="Narayanaghatta, Chandapura–Dommasandra Road.",
        public_transport_guidance="Cab/car from Chandapura or Dommasandra.",
        booking_instructions="Check yashfarmstay.in or call 76767 73750.",
        provider_name="Yash Farm Stays",
        provider_website="https://yashfarmstay.in",
        source_title="Yash Farm Stays Official Site (Contact: 76767 73750)",
        source_url="https://yashfarmstay.in",
    ),
    VerifiedAnekalSpec(
        slug="farmers-nest-chikkanahalli",
        title="Farmers Nest",
        short_description=(
            "Chikkanahalli organic farm for crop identification, guided farm visits, seasonal "
            "harvesting, farmer interaction, and Saturday farmers' market (2–3 hours)."
        ),
        detailed_description=(
            "Spend 2–3 hours at Farmers Nest near Madappanahalli Cross learning organic "
            "farming, harvesting seasonal vegetables, and visiting their Saturday farmers' "
            "market."
        ),
        locality="Anekal",
        location_name="Farmers Nest, Chikkanahalli, Madappanahalli Cross, Anekal",
        latitude="12.762500",
        longitude="77.671200",
        primary_category="nature",
        secondary_categories=("food", "science-learning"),
        interest_tags=(
            "organic-farming",
            "harvesting",
            "farmers-market",
            "crop-identification",
            "anekal",
        ),
        search_aliases=("Farmers Nest Anekal", "Farmers Nest Chikkanahalli"),
        themes=("Farming, Organic Agriculture & Sustainable Living",),
        attraction_type="Educational Organic Farm & Saturday Market",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=150000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "PARTNER", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated organic farm & Saturday market verified; 99866 21299.",
        safety_information="Wear sun protection and closed farm-friendly shoes.",
        how_to_reach="Chikkanahalli, Madappanahalli Cross, Anekal.",
        public_transport_guidance="Car/cab via Jigani or Chandapura.",
        booking_instructions="Call 99866 21299 to book a guided farm visit.",
        provider_name="Farmers Nest",
        source_title="Farmers Nest Listing (Contact: 99866 21299)",
    ),
    VerifiedAnekalSpec(
        slug="gandhadagudi-nature-retreat-indlavadi",
        title="GandhadaGudi Nature Retreat - ECO Farmstay",
        short_description=(
            "Bagganadoddi / Indlavadi eco-farmstay for traditional rural living, nature "
            "walks, birdwatching, and sustainable architecture."
        ),
        detailed_description=(
            "Experience traditional rural living, guided nature walks, birdwatching, and "
            "sustainable architecture at GandhadaGudi Nature Retreat."
        ),
        locality="Anekal",
        location_name="GandhadaGudi Nature Retreat, Bagganadoddi, Indlavadi, Anekal",
        latitude="12.712500",
        longitude="77.638500",
        primary_category="nature",
        secondary_categories=("wellness", "wildlife"),
        interest_tags=("eco-farmstay", "rural-living", "birdwatching", "sustainable-architecture"),
        search_aliases=("Gandhadagudi Eco Farmstay", "Indlavadi Farmstay"),
        themes=("Farming, Organic Agriculture & Sustainable Living",),
        attraction_type="Eco Farmstay & Rural Retreat",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=150000,
        cost_max_minor=500000,
        duration_min=240,
        duration_max=720,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "PARTNER", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Indlavadi eco-farmstay verified; contact 95916 82403.",
        safety_information="Half-day or overnight subject to package; pre-book with host.",
        how_to_reach="Bagganadoddi, Indlavadi, Anekal.",
        public_transport_guidance="Car/cab via Jigani / Bannerghatta–Anekal Road.",
        booking_instructions="Call 95916 82403 for day-outing or overnight packages.",
        provider_name="GandhadaGudi Nature Retreat",
        source_title="GandhadaGudi Eco Farmstay Listing (Contact: 95916 82403)",
    ),
    VerifiedAnekalSpec(
        slug="chiguru-farms-anekal-kanakapura",
        title="Chiguru Farms",
        short_description=(
            "Countryside farm for seasonal mango picking, fruit cultivation, farm "
            "education, animal interaction, and traditional rural games (half/full day)."
        ),
        detailed_description=(
            "Spend a half-day or full-day with children and family at Chiguru Farms — "
            "learning fruit cultivation, interacting with farm animals, and playing "
            "traditional rural games."
        ),
        locality="Anekal",
        location_name="Chiguru Farms, South Bengaluru Countryside",
        latitude="12.698500",
        longitude="77.561200",
        primary_category="nature",
        secondary_categories=("culture", "food"),
        interest_tags=("mango-picking", "farm-education", "rural-games", "family-farm"),
        search_aliases=("Chiguru Farms Bangalore",),
        themes=("Farming, Organic Agriculture & Sustainable Living",),
        attraction_type="Educational Family Farm",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=100000,
        cost_max_minor=250000,
        duration_min=240,
        duration_max=420,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "FRIENDS", "PARTNER"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated family farm verified for CRAYZME.",
        safety_information="Pre-book day outings; mango picking is seasonal.",
        how_to_reach="Off Kanakapura / Anekal countryside road.",
        public_transport_guidance="Car/cab recommended.",
        provider_name="Chiguru Farms",
        source_title="WhatsHot / Team-BHP — Chiguru Farms",
    ),
    VerifiedAnekalSpec(
        slug="kart-2-cafe-the-fun-factory-jigani",
        title="Kart 2 Cafe - The Fun Factory",
        short_description=(
            "Mantapa, Jigani Hobli track for recreational go-karting, junior karting, "
            "timed laps, snooker, and indoor games (1–2 hours)."
        ),
        detailed_description=(
            "Enjoy recreational go-karting, junior karting, timed lap challenges, snooker, "
            "and indoor games at Kart 2 Cafe in Mantapa, Jigani Hobli."
        ),
        locality="Jigani",
        location_name="Kart 2 Cafe - The Fun Factory, Mantapa, Jigani Hobli, Bengaluru",
        latitude="12.796500",
        longitude="77.608500",
        primary_category="adventure",
        secondary_categories=("social-experiences", "food"),
        interest_tags=("go-karting", "junior-karting", "snooker", "indoor-games", "jigani"),
        search_aliases=("Kart 2 Cafe Jigani", "Fun Factory Karting"),
        themes=("Adventure, Camping & Motorsport",),
        attraction_type="Go-Karting & Games Café",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=40000,
        cost_max_minor=120000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "FAMILY", "PARTNER", "SOLO"),
        transport_options=("CAR", "BIKE", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Jigani karting & café verified; contact 97394 92255.",
        safety_information="Closed-toe shoes and helmets mandatory for karting.",
        how_to_reach="Mantapa, Jigani Hobli, off Bannerghatta–Anekal Road.",
        public_transport_guidance="Cab/car via Bannerghatta or Jigani.",
        booking_instructions="Call 97394 92255 to check track slots.",
        what_to_carry=("Closed-toe shoes",),
        provider_name="Kart 2 Cafe - The Fun Factory",
        source_title="Kart 2 Cafe Listing (Contact: 97394 92255)",
    ),
    VerifiedAnekalSpec(
        slug="genx-sports-academy-chandapura",
        title="GenX Sports Academy",
        short_description=(
            "Doddahagade, Chandapura equestrian academy for beginner horse riding, coaching, "
            "posture, and balance training."
        ),
        detailed_description=(
            "Learn beginner horse riding, riding posture, and equestrian balance at GenX "
            "Sports Academy in Doddahagade, Chandapura."
        ),
        locality="Chandapura",
        location_name="GenX Sports Academy, Doddahagade, Chandapura, Bengaluru",
        latitude="12.789200",
        longitude="77.701500",
        primary_category="adventure",
        secondary_categories=("wellness",),
        interest_tags=("horse-riding", "equestrian", "coaching", "chandapura"),
        search_aliases=("GenX Horse Riding Chandapura",),
        themes=("Adventure, Camping & Motorsport",),
        attraction_type="Equestrian Coaching Academy",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=70000,
        cost_max_minor=200000,
        duration_min=60,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FAMILY", "PARTNER", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Chandapura horse riding verified; contact 99805 38733.",
        safety_information="Confirm introductory sessions and participant eligibility.",
        how_to_reach="Doddahagade, Chandapura–Anekal Road.",
        public_transport_guidance="Auto/cab from Chandapura.",
        booking_instructions="Call 99805 38733 to schedule an introductory session.",
        what_to_carry=("Long trousers", "Closed-toe shoes"),
        provider_name="GenX Sports Academy",
        source_title="GenX Sports Academy Listing (Contact: 99805 38733)",
    ),
    VerifiedAnekalSpec(
        slug="camp-hrid-woods-anekal",
        title="Camp HRID Woods",
        short_description=(
            "Belaginakuppe (Anekal–Harohalli Road) outdoor camp for camping skills, rope "
            "courses, archery, stargazing, birdwatching, and team challenges."
        ),
        detailed_description=(
            "Spend a half-day or overnight at Camp HRID Woods on Anekal–Harohalli Road "
            "practising camping skills, rope obstacle courses, archery, birdwatching, and "
            "stargazing."
        ),
        locality="Anekal",
        location_name="Camp HRID Woods, Belaginakuppe, Anekal–Harohalli Road",
        latitude="12.692500",
        longitude="77.628500",
        primary_category="adventure",
        secondary_categories=("nature", "social-experiences"),
        interest_tags=(
            "camping",
            "rope-course",
            "archery",
            "stargazing",
            "birdwatching",
            "anekal",
        ),
        search_aliases=("Camp HRID Woods Anekal",),
        themes=("Adventure, Camping & Motorsport",),
        attraction_type="Outdoor Learning & Camping Ground",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=120000,
        cost_max_minor=350000,
        duration_min=240,
        duration_max=720,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "FAMILY", "PARTNER"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated outdoor learning camp verified; contact 96322 06048.",
        safety_information="Pre-book programme; follow camp safety rules for ropes and archery.",
        how_to_reach="Belaginakuppe, Anekal–Harohalli Road.",
        public_transport_guidance="Car/cab via Anekal or Harohalli.",
        booking_instructions="Call 96322 06048 for half-day or overnight camp programmes.",
        what_to_carry=("Sports shoes", "Torch", "Warm layers (for overnight)"),
        provider_name="Camp HRID Woods",
        source_title="Camp HRID Woods Listing (Contact: 96322 06048)",
    ),
    VerifiedAnekalSpec(
        slug="sri-thimmaraya-swami-gudi-anekal",
        title="Sri Thimmaraya Swami Gudi - Anekal",
        short_description="Vijayanagara-period heritage and traditional architecture in Anekal.",
        detailed_description=(
            "Explore Vijayanagara-period stone architecture and heritage traditions at Sri "
            "Thimmaraya Swami Gudi in Anekal."
        ),
        locality="Anekal",
        location_name="Sri Thimmaraya Swami Gudi, Anekal, Bengaluru Urban",
        latitude="12.710500",
        longitude="77.695800",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("vijayanagara", "temple", "heritage", "anekal"),
        search_aliases=("Thimmaraya Swami Temple Anekal",),
        themes=("Hidden Historical Temples & Heritage",),
        attraction_type="Vijayanagara-Period Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("BUS", "CAR", "WALK"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Anekal heritage temple verified for CRAYZME.",
        safety_information="Observe temple dress and footwear etiquette.",
        how_to_reach="Anekal Old Town.",
        public_transport_guidance="BMTC/KSRTC buses to Anekal.",
        source_title="Anekal Taluk Heritage Records",
    ),
    VerifiedAnekalSpec(
        slug="kambada-ganapathi-temple-anekal",
        title="Kambada Ganapathi Temple",
        short_description="Historic Anekal temple famed for its monolithic Ganesha sculpture.",
        detailed_description=(
            "Visit Kambada Ganapathi Temple in Anekal to see its monolithic pillar-carved "
            "Ganesha sculpture."
        ),
        locality="Anekal",
        location_name="Kambada Ganapathi Temple, Anekal, Bengaluru Urban",
        latitude="12.711200",
        longitude="77.694800",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("monolithic-sculpture", "ganesha", "temple", "anekal"),
        search_aliases=("Kambada Ganapathi Anekal",),
        themes=("Hidden Historical Temples & Heritage",),
        attraction_type="Monolithic Heritage Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=45,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("BUS", "CAR", "WALK"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Anekal monolithic temple verified for CRAYZME.",
        safety_information="Observe temple etiquette.",
        how_to_reach="Anekal Town.",
        public_transport_guidance="BMTC/KSRTC buses to Anekal.",
        source_title="Anekal Taluk Heritage Records",
    ),
    VerifiedAnekalSpec(
        slug="chennakeshava-temple-anekal",
        title="Chennakeshava Temple",
        short_description="Historical stone craftsmanship and heritage temple in Anekal.",
        detailed_description=(
            "Explore historical stone craftsmanship and carved pillars at Chennakeshava "
            "Temple in Anekal."
        ),
        locality="Anekal",
        location_name="Chennakeshava Temple, Anekal, Bengaluru Urban",
        latitude="12.711800",
        longitude="77.696200",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("stone-craftsmanship", "temple", "heritage", "anekal"),
        search_aliases=("Anekal Chennakeshava Temple",),
        themes=("Hidden Historical Temples & Heritage",),
        attraction_type="Historic Stone Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("BUS", "CAR", "WALK"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Anekal stone temple verified for CRAYZME.",
        safety_information="Observe temple etiquette.",
        how_to_reach="Anekal Town.",
        public_transport_guidance="BMTC/KSRTC buses to Anekal.",
        source_title="Anekal Taluk Heritage Records",
    ),
    VerifiedAnekalSpec(
        slug="chennakeshava-temple-haragadde",
        title="Chennakeshava Temple — Haragadde (Hoysala Heritage)",
        short_description=(
            "Hoysala-era heritage temple in Haragadde with documented 12th-century "
            "inscriptions."
        ),
        detailed_description=(
            "Discover forgotten Hoysala architecture and documented 12th-century stone "
            "inscriptions at Chennakeshava Temple in Haragadde."
        ),
        locality="Haragadde",
        location_name="Chennakeshava Temple, Haragadde, Anekal Taluk",
        latitude="12.752500",
        longitude="77.641200",
        primary_category="heritage",
        secondary_categories=("culture", "photography"),
        interest_tags=("hoysala", "inscriptions", "12th-century", "haragadde"),
        search_aliases=("Haragadde Chennakeshava", "Hoysala Temple Haragadde"),
        themes=("Hidden Historical Temples & Heritage",),
        attraction_type="Hoysala-Era Heritage Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "BIKE", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated 12th-century Hoysala heritage site verified for CRAYZME.",
        safety_information="Preserve ancient carvings and inscriptions.",
        how_to_reach="Haragadde Village, Jigani–Anekal corridor.",
        public_transport_guidance="Car/bike or auto from Jigani.",
        source_title="Anekal Taluk Epigraphy & Heritage Records",
    ),
    VerifiedAnekalSpec(
        slug="varadarajaswamy-temple-ruins-anekal",
        title="Varadarajaswamy Temple ruins",
        short_description="Medieval temple ruins and epigraphy in the Anekal–Jigani belt.",
        detailed_description=(
            "Explore medieval stone ruins and historical epigraphy at the Varadarajaswamy "
            "Temple ruins."
        ),
        locality="Anekal",
        location_name="Varadarajaswamy Temple Ruins, Anekal Taluk",
        latitude="12.742500",
        longitude="77.655200",
        primary_category="heritage",
        secondary_categories=("photography",),
        interest_tags=("ruins", "epigraphy", "medieval-history", "anekal"),
        search_aliases=("Varadarajaswamy Ruins Anekal",),
        themes=("Hidden Historical Temples & Heritage",),
        attraction_type="Medieval Heritage Ruins",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("CAR", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated medieval heritage ruins verified for CRAYZME.",
        safety_information="Visit in daylight; watch uneven stone surfaces.",
        how_to_reach="Anekal Taluk countryside.",
        public_transport_guidance="Car/bike recommended.",
        source_title="Anekal Taluk Heritage Records",
    ),
    VerifiedAnekalSpec(
        slug="ancient-shiva-temple-anekal",
        title="Ancient Shiva Temple",
        short_description="Historical stone Shiva temple architecture in Anekal Taluk.",
        detailed_description=(
            "Visit the historical Ancient Shiva Temple in Anekal Taluk to appreciate "
            "regional stone temple architecture."
        ),
        locality="Anekal",
        location_name="Ancient Shiva Temple, Anekal Taluk",
        latitude="12.718500",
        longitude="77.691200",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("shiva-temple", "stone-architecture", "anekal"),
        search_aliases=("Anekal Ancient Shiva Temple",),
        themes=("Hidden Historical Temples & Heritage",),
        attraction_type="Historic Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=45,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("CAR", "BIKE", "BUS"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Anekal historic temple verified for CRAYZME.",
        safety_information="Follow temple etiquette.",
        how_to_reach="Anekal Taluk.",
        public_transport_guidance="Auto/bus from Anekal.",
        source_title="Anekal Taluk Heritage Records",
    ),
    VerifiedAnekalSpec(
        slug="veerabhadra-temple-anekal",
        title="Veerabhadra Temple",
        short_description="Traditional village religious heritage in Anekal Taluk.",
        detailed_description=(
            "Explore local village religious heritage at Veerabhadra Temple in Anekal."
        ),
        locality="Anekal",
        location_name="Veerabhadra Temple, Anekal Taluk",
        latitude="12.713500",
        longitude="77.698200",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("village-heritage", "temple", "anekal"),
        search_aliases=("Veerabhadra Temple Anekal",),
        themes=("Hidden Historical Temples & Heritage",),
        attraction_type="Village Heritage Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=45,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("CAR", "BIKE", "BUS"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Anekal village temple verified for CRAYZME.",
        safety_information="Follow temple etiquette.",
        how_to_reach="Anekal Taluk.",
        public_transport_guidance="Auto/bus from Anekal.",
        source_title="Anekal Taluk Heritage Records",
    ),
    VerifiedAnekalSpec(
        slug="shri-prasanna-venkateshwara-temple-anekal",
        title="Shri Prasanna Venkateshwara Temple",
        short_description="Spiritual exploration and lakeside surroundings in Anekal.",
        detailed_description=(
            "Enjoy calm spiritual exploration and lakeside surroundings at Shri Prasanna "
            "Venkateshwara Temple."
        ),
        locality="Anekal",
        location_name="Shri Prasanna Venkateshwara Temple, Anekal Taluk",
        latitude="12.714500",
        longitude="77.697800",
        primary_category="heritage",
        secondary_categories=("nature",),
        interest_tags=("lakeside-temple", "spiritual", "anekal"),
        search_aliases=("Prasanna Venkateshwara Anekal",),
        themes=("Hidden Historical Temples & Heritage",),
        attraction_type="Lakeside Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("CAR", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Anekal lakeside temple verified for CRAYZME.",
        safety_information="Follow temple etiquette.",
        how_to_reach="Anekal Town.",
        public_transport_guidance="BMTC/KSRTC buses to Anekal.",
        source_title="Anekal Taluk Heritage Records",
    ),
    VerifiedAnekalSpec(
        slug="sri-chowdeshwari-temple-anekal",
        title="Sri Chowdeshwari Temple Anekal",
        short_description="Local goddess traditions and Dasara celebrations in Anekal.",
        detailed_description=(
            "Discover local goddess worship traditions and vibrant Dasara folk culture at "
            "Sri Chowdeshwari Temple in Anekal."
        ),
        locality="Anekal",
        location_name="Sri Chowdeshwari Temple, Anekal, Bengaluru Urban",
        latitude="12.710200",
        longitude="77.696500",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("chowdeshwari", "dasara", "folk-traditions", "anekal"),
        search_aliases=("Chowdeshwari Temple Anekal",),
        themes=("Hidden Historical Temples & Heritage",),
        attraction_type="Community Heritage Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=45,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("BUS", "WALK", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Anekal temple verified for CRAYZME.",
        safety_information="Follow temple etiquette.",
        how_to_reach="Anekal Town.",
        public_transport_guidance="BMTC/KSRTC buses to Anekal.",
        source_title="Anekal Taluk Heritage Records",
    ),
    VerifiedAnekalSpec(
        slug="sri-valli-devasena-subramanya-temple-anekal",
        title="Sri Valli Devasena Sametha Subramanya Swamy Temple",
        short_description="Traditional Murugan worship in the Anekal–Chandapura belt.",
        detailed_description=(
            "Visit Sri Valli Devasena Sametha Subramanya Swamy Temple for traditional "
            "Murugan worship and architectural exploration."
        ),
        locality="Anekal",
        location_name="Sri Valli Devasena Sametha Subramanya Swamy Temple, Anekal Taluk",
        latitude="12.716500",
        longitude="77.693500",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("murugan-temple", "subramanya", "spiritual", "anekal"),
        search_aliases=("Subramanya Swamy Temple Anekal",),
        themes=("Hidden Historical Temples & Heritage",),
        attraction_type="Traditional Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=45,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("BUS", "CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Anekal Murugan temple verified for CRAYZME.",
        safety_information="Follow temple etiquette.",
        how_to_reach="Anekal Taluk.",
        public_transport_guidance="BMTC/KSRTC buses to Anekal.",
        source_title="Anekal Taluk Heritage Records",
    ),
    VerifiedAnekalSpec(
        slug="lakshmikunte-veera-anjaneya-temple",
        title="Lakshmikunte Veera Anjaneya Temple",
        short_description=(
            "Gopuram architecture and devotional traditions at Lakshmikunte Veera Anjaneya "
            "Temple."
        ),
        detailed_description=(
            "Explore ornate gopuram architecture and local devotional traditions at "
            "Lakshmikunte Veera Anjaneya Temple."
        ),
        locality="Anekal",
        location_name="Lakshmikunte Veera Anjaneya Temple, Anekal Taluk",
        latitude="12.725500",
        longitude="77.702500",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("gopuram", "hanuman-temple", "architecture", "anekal"),
        search_aliases=("Lakshmikunte Anjaneya Temple",),
        themes=("Hidden Historical Temples & Heritage",),
        attraction_type="Gopuram Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=45,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("CAR", "BIKE", "BUS"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Anekal gopuram temple verified for CRAYZME.",
        safety_information="Follow temple etiquette.",
        how_to_reach="Anekal Taluk.",
        public_transport_guidance="Auto/bus from Anekal.",
        source_title="Anekal Taluk Heritage Records",
    ),
    VerifiedAnekalSpec(
        slug="devarabetta-hill-temple",
        title="Devarabetta Hill Temple",
        short_description=(
            "Stepped hill walk, granite formations, hilltop temple, and panoramic "
            "photography towards Thally (2–3 hours)."
        ),
        detailed_description=(
            "Ascend the stepped trail up Devarabetta Hill Temple ('Little England' border "
            "region) for granite formations and panoramic countryside views."
        ),
        locality="Thally",
        location_name="Devarabetta Hill Temple, Thally / Anekal Border",
        latitude="12.596500",
        longitude="77.674500",
        primary_category="adventure",
        secondary_categories=("heritage", "photography", "nature"),
        interest_tags=("hill-temple", "granite", "panoramic-views", "stepped-walk", "thally"),
        search_aliases=("Devarabetta", "Deverabetta Hill"),
        themes=("Extended Hill & Countryside Experiences",),
        attraction_type="Hilltop Temple & Granite Outcrop",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "PARTNER", "SOLO", "FAMILY"),
        transport_options=("CAR", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Devarabetta hill temple verified; use authorised paths.",
        safety_information="Confirm access and use only authorised stepped paths.",
        how_to_reach="Via Anekal – Thally Road.",
        public_transport_guidance="Car or motorcycle recommended.",
        best_time_to_visit="6:30 AM – 10:00 AM",
        what_to_carry=("Water bottle", "Grippy walking shoes"),
        source_title="Devarabetta Travelogue Info",
    ),
    VerifiedAnekalSpec(
        slug="thally-countryside-exploration",
        title="Thally countryside exploration",
        short_description=(
            "Half-day scenic drive from Anekal across rural landscapes, agricultural "
            "photography, and village food discovery in Thally."
        ),
        detailed_description=(
            "Take a half-day countryside drive to Thally ('Little England') across the "
            "Karnataka–Tamil Nadu border for rural landscapes and village food."
        ),
        locality="Thally",
        location_name="Thally Countryside Corridor, Krishnagiri District",
        latitude="12.583500",
        longitude="77.661200",
        primary_category="local-exploration",
        secondary_categories=("nature", "photography", "food"),
        interest_tags=("scenic-drive", "rural-landscapes", "village-food", "thally"),
        search_aliases=("Thally Little England", "Thally Drive"),
        themes=("Extended Hill & Countryside Experiences",),
        attraction_type="Countryside Scenic Corridor",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=180,
        duration_max=300,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("PARTNER", "FRIENDS", "FAMILY", "SOLO"),
        transport_options=("CAR", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated interstate countryside drive verified for CRAYZME.",
        safety_information="Respect private farmland; stick to public countryside roads.",
        how_to_reach="Via Anekal – Denkanikottai / Thally Road.",
        public_transport_guidance="Car or motorcycle recommended.",
        source_title="Thally Countryside Discovery Guide",
    ),
    VerifiedAnekalSpec(
        slug="chandira-choodeswarar-temple-hosur",
        title="Chandira Choodeswarar Temple",
        short_description=(
            "Hilltop temple in Hosur featuring ancient architecture, spiritual heritage, and "
            "cityscape photography (1–2 hours)."
        ),
        detailed_description=(
            "Visit the hilltop Sri Chandira Choodeswarar Temple in Hosur for Chola-era "
            "heritage, spiritual calm, and wide views."
        ),
        locality="Hosur",
        location_name="Chandira Choodeswarar Temple, Hosur, Tamil Nadu",
        latitude="12.735200",
        longitude="77.835800",
        primary_category="heritage",
        secondary_categories=("photography", "culture"),
        interest_tags=("hilltop-temple", "cityscape", "spiritual-heritage", "hosur"),
        search_aliases=("Chandrachoodeshwara Temple Hosur",),
        themes=("Extended Hill & Countryside Experiences",),
        attraction_type="Hilltop Heritage Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "PARTNER", "FRIENDS"),
        transport_options=("CAR", "BIKE", "BUS"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Hosur hilltop temple verified for CRAYZME.",
        safety_information="Follow temple etiquette and footwear rules.",
        how_to_reach="Off NH-44 in Hosur (~20 min past Attibele).",
        public_transport_guidance="Buses to Hosur + short auto.",
        source_title="Hosur Chandira Choodeswarar Temple Info",
    ),
    VerifiedAnekalSpec(
        slug="kelavarapalli-reservoir-hosur",
        title="Kelavarapalli Reservoir",
        short_description=(
            "Reservoir landscapes, photography, and countryside exploration from authorised "
            "public areas near Hosur (1–2 hours)."
        ),
        detailed_description=(
            "Visit Kelavarapalli Reservoir near Hosur for scenic reservoir views and "
            "countryside photography from authorised public areas."
        ),
        locality="Hosur",
        location_name="Kelavarapalli Reservoir, Hosur, Tamil Nadu",
        latitude="12.783200",
        longitude="77.868500",
        primary_category="nature",
        secondary_categories=("photography", "local-exploration"),
        interest_tags=("reservoir", "countryside-photography", "scenic-views", "hosur"),
        search_aliases=("Kelavarapalli Dam Hosur",),
        themes=("Extended Hill & Countryside Experiences",),
        attraction_type="Countryside Reservoir Viewpoint",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "PARTNER", "FAMILY", "SOLO"),
        transport_options=("CAR", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Hosur reservoir verified; authorised public areas only.",
        safety_information="Stay in authorised public areas; do not enter reservoir water.",
        how_to_reach="Off Hosur – Bagalur Road.",
        public_transport_guidance="Car or motorcycle recommended.",
        source_title="Hosur Travel Guide — Kelavarapalli Reservoir",
    ),
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in ANEKAL_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    website=spec.provider_website,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified Chandapura/Anekal experience provider.",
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
        exp.state = "Karnataka" if spec.locality not in {"Hosur", "Thally"} else "Tamil Nadu"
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
        exp.verification_scope = "Curated Chandapura & Anekal verified expansion"
        exp.publication_decision_reason = "Verified Chandapura/Anekal cluster expansion."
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
    return {"created": created, "updated": updated, "total_specs": len(ANEKAL_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("Chandapura & Anekal seed result:", res)
    engine.dispose()
