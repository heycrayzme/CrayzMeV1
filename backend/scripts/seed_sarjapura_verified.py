"""Idempotent seeder for verified Sarjapura & East-South Bengaluru countryside experiences."""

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
class VerifiedSarjapuraSpec:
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


SARJAPURA_SPECS: tuple[VerifiedSarjapuraSpec, ...] = (
    VerifiedSarjapuraSpec(
        slug="sarjapur-doddakere-lake",
        title="Sarjapur Doddakere Lake",
        short_description=(
            "Sarjapura town lake for birdwatching and rural landscape photography "
            "(1–2 hours)."
        ),
        detailed_description=(
            "Explore Sarjapur Doddakere Lake for morning birdwatching, wetland bird "
            "identification, and rural landscape photography from land-based paths."
        ),
        locality="Sarjapura",
        location_name="Sarjapur Doddakere Lake, Sarjapura Town, Bengaluru",
        latitude="12.860800",
        longitude="77.785200",
        primary_category="nature",
        secondary_categories=("wildlife", "photography"),
        interest_tags=("birdwatching", "rural-photography", "lake", "sarjapura"),
        search_aliases=("Doddakere Lake Sarjapura",),
        themes=("Nature & Biodiversity",),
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
        verification_notes="User-curated Sarjapura lake verified for CRAYZME.",
        safety_information="Land-based paths only; swimming is not permitted.",
        how_to_reach="Sarjapura Town, off Sarjapur–Bagalur Road.",
        public_transport_guidance="BMTC buses to Sarjapura.",
        source_title="Sarjapura Lake Directory",
    ),
    VerifiedSarjapuraSpec(
        slug="sarjapura-chikkakere-lake",
        title="Sarjapura Chikkakere Lake",
        short_description=(
            "Seasonal wetland observation and conservation awareness near Sarjapura town "
            "(45–90 minutes)."
        ),
        detailed_description=(
            "Visit Sarjapura Chikkakere Lake for seasonal wetland bird observation and "
            "conservation walks."
        ),
        locality="Sarjapura",
        location_name="Sarjapura Chikkakere Lake, Sarjapura, Bengaluru",
        latitude="12.857200",
        longitude="77.781500",
        primary_category="nature",
        secondary_categories=("wildlife", "photography"),
        interest_tags=("wetland", "conservation", "birdwatching", "sarjapura"),
        search_aliases=("Chikkakere Lake Sarjapura",),
        themes=("Nature & Biodiversity",),
        attraction_type="Seasonal Wetland Lake",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("CAR", "BIKE", "BUS"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Sarjapura Chikkakere Lake verified for CRAYZME.",
        safety_information="Land-based paths only; swimming is not permitted.",
        how_to_reach="Sarjapura Town.",
        public_transport_guidance="BMTC buses to Sarjapura.",
        source_title="Sarjapura Lake Directory",
    ),
    VerifiedSarjapuraSpec(
        slug="dommasandra-lake-sarjapura",
        title="Dommasandra Lake",
        short_description=(
            "Dommasandra lake restoration discovery and nature journaling (1–2 hours)."
        ),
        detailed_description=(
            "Walk along Dommasandra Lake to observe local lake restoration efforts, "
            "birdlife, and practise nature journaling."
        ),
        locality="Dommasandra",
        location_name="Dommasandra Lake, Dommasandra, Sarjapura Road, Bengaluru",
        latitude="12.880500",
        longitude="77.746500",
        primary_category="nature",
        secondary_categories=("wildlife", "wellness"),
        interest_tags=("lake-restoration", "nature-journaling", "birdwatching", "dommasandra"),
        search_aliases=("Dommasandra Kere",),
        themes=("Nature & Biodiversity",),
        attraction_type="Restored Urban-Rural Lake",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Dommasandra Lake verified for CRAYZME.",
        safety_information="Land-based paths only; swimming is not permitted.",
        how_to_reach="Dommasandra Circle, Sarjapur Main Road.",
        public_transport_guidance="BMTC buses to Dommasandra.",
        source_title="Dommasandra Lake Restoration Info",
    ),
    VerifiedSarjapuraSpec(
        slug="bidaraguppe-lake-sarjapura",
        title="Bidaraguppe Lake",
        short_description=(
            "Rural birdwatching and sunset photography at Bidaraguppe Lake (1–2 hours)."
        ),
        detailed_description=(
            "Take an evening walk at Bidaraguppe Lake near Sarjapura–Attibele for rural "
            "birdwatching and sunset landscape photography."
        ),
        locality="Bidaraguppe",
        location_name="Bidaraguppe Lake, Sarjapura–Attibele Road, Bengaluru",
        latitude="12.826500",
        longitude="77.772500",
        primary_category="nature",
        secondary_categories=("photography", "wildlife"),
        interest_tags=("birdwatching", "sunset-photography", "rural-lake", "bidaraguppe"),
        search_aliases=("Bidaraguppe Kere",),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Rural Lake",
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
        verification_notes="User-curated Bidaraguppe Lake verified for CRAYZME.",
        safety_information="Land-based paths only; swimming is not permitted.",
        how_to_reach="Bidaraguppe, off Sarjapur–Attibele Road.",
        public_transport_guidance="Car/bike or auto from Sarjapura.",
        source_title="Sarjapura Lake Directory",
    ),
    VerifiedSarjapuraSpec(
        slug="gunjur-lake-sarjapura",
        title="Gunjur Lake",
        short_description=(
            "Seasonal nature observation and photography at Gunjur Lake (~1 hour)."
        ),
        detailed_description=(
            "Enjoy a quiet 1-hour walk for seasonal bird and nature observation at Gunjur "
            "Lake between Varthur and Sarjapura."
        ),
        locality="Gunjur",
        location_name="Gunjur Lake, Gunjur, Varthur–Sarjapur Road, Bengaluru",
        latitude="12.918200",
        longitude="77.734800",
        primary_category="nature",
        secondary_categories=("photography", "wildlife"),
        interest_tags=("nature-observation", "photography", "lake", "gunjur"),
        search_aliases=("Gunjur Kere",),
        themes=("Nature & Biodiversity",),
        attraction_type="Urban-Edge Lake",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Gunjur Lake verified for CRAYZME.",
        safety_information="Land-based paths only; swimming is not permitted.",
        how_to_reach="Gunjur, Varthur–Sarjapur Road.",
        public_transport_guidance="BMTC buses to Gunjur.",
        source_title="Gunjur Lake Info",
    ),
    VerifiedSarjapuraSpec(
        slug="sarjapura-curries-b-hosahalli",
        title="Sarjapura Curries, Community Kitchen Garden, B Hosahalli",
        short_description=(
            "B. Hosahalli community initiative reviving forgotten vegetables, heirloom "
            "greens, seed exchange, natural farming, and rural culinary knowledge."
        ),
        detailed_description=(
            "Join a scheduled community programme with Sarjapura Curries in B. Hosahalli "
            "to discover forgotten Indian vegetables, heirloom edible greens, seed "
            "conservation, and kitchen gardening."
        ),
        locality="B Hosahalli",
        location_name="Sarjapura Curries Community Kitchen Garden, B. Hosahalli, Bikkanahalli Road",
        latitude="12.843500",
        longitude="77.801500",
        primary_category="nature",
        secondary_categories=("food", "culture", "science-learning"),
        interest_tags=(
            "heirloom-vegetables",
            "seed-conservation",
            "kitchen-garden",
            "natural-farming",
            "culinary-heritage",
        ),
        search_aliases=("Sarjapura Curries", "Forgotten Vegetables Sarjapura"),
        themes=("Farming, Sustainability & Animal Interaction", "Community & Volunteering"),
        attraction_type="Community Kitchen Garden & Seed Archive",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=0,
        cost_max_minor=100000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "BIKE", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated BSF-documented community farm verified; 98802 82402.",
        safety_information="Prearranged community programmes/workshops only.",
        how_to_reach="B. Hosahalli, Bikkanahalli Road, off Sarjapur.",
        public_transport_guidance="Cab/car from Sarjapura Town.",
        booking_instructions="Call 98802 82402 to join a scheduled community workshop.",
        provider_name="Sarjapura Curries",
        source_title="Bengaluru Sustainability Forum Report (Contact: 98802 82402)",
    ),
    VerifiedSarjapuraSpec(
        slug="the-good-vibe-farms-sarjapura",
        title="The Good Vibe Farms",
        short_description=(
            "Sustainable learning centre near Sarjapura for scheduled urban farming, "
            "sustainable cooking, and botanical art workshops."
        ),
        detailed_description=(
            "Attend scheduled workshops in urban gardening, sustainable cooking, botanical "
            "art, and environmental learning at The Good Vibe Farms."
        ),
        locality="Sarjapura",
        location_name="The Good Vibe Farms, Sarjapura Corridor, Bengaluru",
        latitude="12.866500",
        longitude="77.772500",
        primary_category="nature",
        secondary_categories=("creative-experiences", "food", "science-learning"),
        interest_tags=(
            "urban-farming",
            "sustainable-cooking",
            "botanical-art",
            "environmental-learning",
            "sarjapura",
        ),
        search_aliases=("Good Vibe Farms Sarjapura",),
        themes=("Farming, Sustainability & Animal Interaction",),
        attraction_type="Sustainable Learning Centre",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=100000,
        cost_max_minor=250000,
        duration_min=120,
        duration_max=240,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated sustainable learning centre verified; workshops only.",
        safety_information="Does not accept casual recreational walk-ins; scheduled workshops only.",
        how_to_reach="Sarjapura corridor.",
        public_transport_guidance="Car/cab via Sarjapura Road.",
        booking_instructions="Check @thegoodvibefarms for upcoming scheduled workshops.",
        provider_name="The Good Vibe Farms",
        provider_website="https://www.instagram.com/thegoodvibefarms/",
        source_title="Instagram — The Good Vibe Farms",
        source_url="https://www.instagram.com/thegoodvibefarms/",
    ),
    VerifiedSarjapuraSpec(
        slug="hamsah-organic-farm-sarjapura",
        title="Hamsah Organic Farm",
        short_description=(
            "Seasonal agricultural discovery, organic farming, and mango cultivation near "
            "Sarjapura (2–4 hours, advance confirmation required)."
        ),
        detailed_description=(
            "Explore organic mango orchards and seasonal agricultural practices at Hamsah "
            "Organic Farm (2–4 hours, advance booking required)."
        ),
        locality="Sarjapura",
        location_name="Hamsah Organic Farm, Sarjapura Countryside, Bengaluru",
        latitude="12.848500",
        longitude="77.792500",
        primary_category="nature",
        secondary_categories=("food", "local-exploration"),
        interest_tags=("organic-farming", "mango-cultivation", "seasonal-harvest", "sarjapura"),
        search_aliases=("Hamsah Farm Sarjapura",),
        themes=("Farming, Sustainability & Animal Interaction",),
        attraction_type="Organic Orchard & Farm",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=200000,
        duration_min=120,
        duration_max=240,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "PARTNER", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated organic mango farm verified; advance confirmation required.",
        safety_information="Seasonal harvesting and visitor access require advance confirmation.",
        how_to_reach="Sarjapura countryside.",
        public_transport_guidance="Car/cab recommended.",
        provider_name="Hamsah Organic Farm",
        source_title="Colive / Bengaluru Organic Farm Listings",
    ),
    VerifiedSarjapuraSpec(
        slug="aruani-horsepower-dommasandra",
        title="Aruani Horsepower",
        short_description=(
            "Dommasandra equestrian centre offering beginner horse riding and equestrian "
            "skills."
        ),
        detailed_description=(
            "Learn beginner horse riding and foundational equestrian skills at Aruani "
            "Horsepower in Dommasandra."
        ),
        locality="Dommasandra",
        location_name="Aruani Horsepower, Dommasandra, Sarjapura Road, Bengaluru",
        latitude="12.879200",
        longitude="77.745200",
        primary_category="adventure",
        secondary_categories=("wellness",),
        interest_tags=("horse-riding", "equestrian", "beginner-riding", "dommasandra"),
        search_aliases=("Aruani Horsepower Dommasandra",),
        themes=("Horse Riding & Equestrian",),
        attraction_type="Equestrian Riding Centre",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=220000,
        duration_min=60,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB", "BUS"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Dommasandra equestrian centre verified; 98440 19944.",
        safety_information="Confirm helmet, weight, and age requirements.",
        how_to_reach="Dommasandra, Sarjapur Road.",
        public_transport_guidance="Auto/cab from Dommasandra.",
        booking_instructions="Call 98440 19944 to book an introductory riding session.",
        what_to_carry=("Long trousers", "Closed-toe shoes"),
        provider_name="Aruani Horsepower",
        source_title="Aruani Horsepower Listing (Contact: 98440 19944)",
    ),
    VerifiedSarjapuraSpec(
        slug="royal-equestrian-academy-chikkabellandur",
        title="Royal Equestrian Academy",
        short_description=(
            "Chikkabellandur riding academy for foundation horse riding and structured "
            "equestrian training."
        ),
        detailed_description=(
            "Build foundation riding posture and structured equestrian skills at Royal "
            "Equestrian Academy in Chikkabellandur."
        ),
        locality="Chikkabellandur",
        location_name="Royal Equestrian Academy, Chikkabellandur, Sarjapur Road, Bengaluru",
        latitude="12.905200",
        longitude="77.704500",
        primary_category="adventure",
        secondary_categories=("wellness",),
        interest_tags=("horse-riding", "equestrian-training", "chikkabellandur"),
        search_aliases=("Royal Equestrian Chikkabellandur",),
        themes=("Horse Riding & Equestrian",),
        attraction_type="Equestrian Training Academy",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=250000,
        duration_min=60,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Chikkabellandur riding academy verified; 95359 68971.",
        safety_information="Helmets and riding-appropriate attire required.",
        how_to_reach="Chikkabellandur, off Sarjapur Road / Carmelaram.",
        public_transport_guidance="Auto/cab from Carmelaram / Bellandur.",
        booking_instructions="Call 95359 68971 to schedule a foundation riding session.",
        what_to_carry=("Long trousers", "Closed-toe shoes"),
        provider_name="Royal Equestrian Academy",
        source_title="Royal Equestrian Academy Listing (Contact: 95359 68971)",
    ),
    VerifiedSarjapuraSpec(
        slug="nakshath-equestrian-s-medihalli",
        title="Nakshath Global Sports and Equestrian Solutions",
        short_description=(
            "S. Medihalli equestrian club offering guided ~45-minute introductory horse "
            "riding sessions."
        ),
        detailed_description=(
            "Try a supervised introductory horse-riding session (~45 minutes) at Nakshath "
            "Global Sports and Equestrian Solutions in S. Medihalli."
        ),
        locality="S. Medihalli",
        location_name="Nakshath Equestrian Club, S. Medihalli, Sarjapura, Bengaluru",
        latitude="12.874500",
        longitude="77.788500",
        primary_category="adventure",
        secondary_categories=("wellness",),
        interest_tags=("horse-riding", "introductory-riding", "s-medihalli", "sarjapura"),
        search_aliases=("Nakshath Equestrian Club",),
        themes=("Horse Riding & Equestrian",),
        attraction_type="Equestrian Club",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=70000,
        cost_max_minor=180000,
        duration_min=45,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated S. Medihalli equestrian club verified; 84608 46946.",
        safety_information="Helmets and instructor supervision required.",
        how_to_reach="S. Medihalli, Sarjapura.",
        public_transport_guidance="Cab/car from Sarjapura.",
        booking_instructions="Call 84608 46946 to book an introductory riding slot.",
        what_to_carry=("Long trousers", "Closed-toe shoes"),
        provider_name="Nakshath Global Sports and Equestrian Solutions",
        source_title="Nakshath Equestrian Listing (Contact: 84608 46946)",
    ),
    VerifiedSarjapuraSpec(
        slug="stellar-horse-club-gonighattapura",
        title="Stellar horse club",
        short_description=(
            "Gonighattapura equestrian club for recreational riding and riding lessons."
        ),
        detailed_description=(
            "Enjoy recreational horse riding and structured riding lessons at Stellar Horse "
            "Club in Gonighattapura near Sarjapura."
        ),
        locality="Gonighattapura",
        location_name="Stellar Horse Club, Gonighattapura, Sarjapura, Bengaluru",
        latitude="12.846500",
        longitude="77.768500",
        primary_category="adventure",
        secondary_categories=("wellness",),
        interest_tags=("horse-riding", "riding-lessons", "gonighattapura", "sarjapura"),
        search_aliases=("Stellar Horse Club Gonighattapura",),
        themes=("Horse Riding & Equestrian",),
        attraction_type="Equestrian Club",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=70000,
        cost_max_minor=200000,
        duration_min=60,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Gonighattapura riding club verified; enquire with club.",
        safety_information="Confirm slot availability, safety helmets, and weight/age limits.",
        how_to_reach="Gonighattapura, off Sarjapura Road.",
        public_transport_guidance="Car/cab from Dommasandra or Sarjapura.",
        what_to_carry=("Long trousers", "Closed-toe shoes"),
        provider_name="Stellar horse club",
        source_title="Stellar Horse Club Sarjapura Info",
    ),
    VerifiedSarjapuraSpec(
        slug="renz-poterie-studio-sulikunte",
        title="Renz Poterie Studio",
        short_description=(
            "Sulikunte / Sarjapur Road pottery studio offering wheel throwing, "
            "hand-building, and private creative sessions (1–3 hours)."
        ),
        detailed_description=(
            "Learn wheel throwing, ceramic hand-building, and sculptural pottery in a "
            "dedicated studio at Renz Poterie Studio in Sulikunte."
        ),
        locality="Sulikunte",
        location_name="Renz Poterie Studio, Sulikunte, Near Sarjapur Road, Bengaluru",
        latitude="12.893500",
        longitude="77.728500",
        primary_category="creative-experiences",
        secondary_categories=("wellness", "social-experiences"),
        interest_tags=("pottery", "wheel-throwing", "hand-building", "ceramics", "sulikunte"),
        search_aliases=("Renz Poterie Sarjapur",),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Dedicated Pottery Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=90000,
        cost_max_minor=250000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Sulikunte pottery studio verified; contact 99808 74871.",
        safety_information="Pre-book workshop or private creative session.",
        how_to_reach="Sulikunte, off Sarjapur–Dommasandra Road.",
        public_transport_guidance="Auto/cab from Dommasandra / Kodathi.",
        booking_instructions="Call 99808 74871 to book a pottery session.",
        provider_name="Renz Poterie Studio",
        source_title="Renz Poterie Studio Listing (Contact: 99808 74871)",
    ),
    VerifiedSarjapuraSpec(
        slug="sri-kodanda-rama-swamy-temple-sarjapura",
        title="Sri Kodanda Rama Swamy Temple (Sarjapura)",
        short_description=(
            "Traditional Rama worship and neighbourhood temple heritage in Sarjapura town."
        ),
        detailed_description=(
            "Visit Sri Kodanda Rama Swamy Temple in Sarjapura to experience traditional "
            "Vaishnava temple culture."
        ),
        locality="Sarjapura",
        location_name="Sri Kodanda Rama Swamy Temple, Sarjapura Town, Bengaluru",
        latitude="12.858500",
        longitude="77.786200",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("temple", "rama-temple", "heritage", "sarjapura"),
        search_aliases=("Kodanda Rama Temple Sarjapura",),
        themes=("Heritage & Spirituality",),
        attraction_type="Neighbourhood Heritage Temple",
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
        verification_notes="User-curated Sarjapura temple verified for CRAYZME.",
        safety_information="Follow temple etiquette.",
        how_to_reach="Sarjapura Town.",
        public_transport_guidance="BMTC buses to Sarjapura.",
        source_title="Sarjapura Heritage Directory",
    ),
    VerifiedSarjapuraSpec(
        slug="sri-someshwara-swami-sannidi-sarjapura",
        title="Sri Someshwara Swami Sannidi",
        short_description="Shiva worship and traditional rituals in the Sarjapura area.",
        detailed_description=(
            "Visit Sri Someshwara Swami Sannidi in Sarjapura for calm Shiva worship and "
            "traditional temple architecture."
        ),
        locality="Sarjapura",
        location_name="Sri Someshwara Swami Sannidi, Sarjapura, Bengaluru",
        latitude="12.859200",
        longitude="77.784800",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("temple", "shiva-temple", "rituals", "sarjapura"),
        search_aliases=("Someshwara Sannidi Sarjapura",),
        themes=("Heritage & Spirituality",),
        attraction_type="Neighbourhood Temple",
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
        verification_notes="User-curated Sarjapura temple verified for CRAYZME.",
        safety_information="Follow temple etiquette.",
        how_to_reach="Sarjapura Town.",
        public_transport_guidance="BMTC buses to Sarjapura.",
        source_title="Sarjapura Heritage Directory",
    ),
    VerifiedSarjapuraSpec(
        slug="shree-jagannath-temple-sarjapur",
        title="Shree Jagannath Temple Sarjapur",
        short_description=(
            "Jagannath devotional traditions and Odisha cultural heritage along Sarjapur Road."
        ),
        detailed_description=(
            "Experience Jagannath devotional traditions, Kalinga-inspired architecture, and "
            "Odisha cultural heritage at Shree Jagannath Temple on Sarjapur Road."
        ),
        locality="Sarjapura",
        location_name="Shree Jagannath Temple, Sarjapur Road, Bengaluru",
        latitude="12.912200",
        longitude="77.673200",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("jagannath-temple", "odisha-culture", "architecture", "sarjapura"),
        search_aliases=("Jagannath Temple Sarjapur Road",),
        themes=("Heritage & Spirituality",),
        attraction_type="Cultural & Devotional Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Sarjapur Road Jagannath temple verified for CRAYZME.",
        safety_information="Observe temple dress and footwear etiquette.",
        how_to_reach="Agara–Sarjapur Road, Bengaluru.",
        public_transport_guidance="BMTC buses along Sarjapur Road.",
        source_title="Shree Jagannath Temple Sarjapur Info",
    ),
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in SARJAPURA_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    website=spec.provider_website,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified Sarjapura-area experience provider.",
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
        exp.verification_scope = "Curated Sarjapura (~15–20 km) verified expansion"
        exp.publication_decision_reason = "Verified Sarjapura cluster expansion."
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
    return {"created": created, "updated": updated, "total_specs": len(SARJAPURA_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("Sarjapura seed result:", res)
    engine.dispose()
