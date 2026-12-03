"""Idempotent seeder for verified Electronic City & South Bengaluru experiences."""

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
class VerifiedEcitySpec:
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


ECITY_SPECS: tuple[VerifiedEcitySpec, ...] = (
    VerifiedEcitySpec(
        slug="doddathogur-lake-park",
        title="Doddathogur Lake Park",
        short_description=(
            "Restored Electronic City lake park with walking track, outdoor gym, "
            "birdwatching, and nature journaling (45–90 minutes)."
        ),
        detailed_description=(
            "Enjoy everyday outdoor fitness at Doddathogur Lake Park featuring a restored "
            "lakeside walking track, outdoor gym, birdwatching, and children's play area."
        ),
        locality="Doddathoguru",
        location_name="Doddathogur Lake Park, Electronic City Phase 1, Bengaluru",
        latitude="12.849200",
        longitude="77.661200",
        primary_category="nature",
        secondary_categories=("wellness", "wildlife"),
        interest_tags=("jogging", "outdoor-gym", "birdwatching", "lake-park", "electronic-city"),
        search_aliases=("Doddathogur Lake", "Doddathoguru Lake"),
        themes=("Nature & Biodiversity",),
        attraction_type="Restored Urban Lake Park",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Electronic City lake park verified for CRAYZME.",
        safety_information="Land-based activity only; do not swim or enter urban lake water.",
        how_to_reach="Doddathoguru, Electronic City Phase 1.",
        public_transport_guidance="BMTC buses to Electronic City Phase 1.",
        best_time_to_visit="6:00 AM – 9:00 AM or 4:30 PM – 6:30 PM",
        source_title="Doddathogur Lake Park Info",
    ),
    VerifiedEcitySpec(
        slug="hebbagodi-lake-park",
        title="Hebbagodi Lake Park",
        short_description=(
            "Hebbagodi lakeside park for walks, bird photography, and family recreation "
            "(1–2 hours)."
        ),
        detailed_description=(
            "Take a 1–2 hour lakeside walk at Hebbagodi Lake Park for bird photography and "
            "family outdoor recreation."
        ),
        locality="Hebbagodi",
        location_name="Hebbagodi Lake Park, Hosur Road, Bengaluru",
        latitude="12.828500",
        longitude="77.680500",
        primary_category="nature",
        secondary_categories=("photography", "wildlife"),
        interest_tags=("lakeside-walk", "bird-photography", "family-park", "hebbagodi"),
        search_aliases=("Hebbagodi Lake",),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Urban Lake Park",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "PARTNER", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Hebbagodi Lake Park verified for CRAYZME.",
        safety_information="Land-based activity only; do not enter lake water.",
        how_to_reach="Hebbagodi, off Hosur Road.",
        public_transport_guidance="Hebbagodi Metro (Yellow Line) / Hosur Road BMTC buses.",
        source_title="Hebbagodi Lake Park Info",
    ),
    VerifiedEcitySpec(
        slug="kyalasanahalli-lake-jigani",
        title="Kyalasanahalli Lake – Jigani",
        short_description=(
            "Quiet countryside lake near Jigani for landscape photography and rural "
            "exploration (1–2 hours)."
        ),
        detailed_description=(
            "Escape to Kyalasanahalli Lake near Jigani for quiet countryside exploration and "
            "landscape photography."
        ),
        locality="Jigani",
        location_name="Kyalasanahalli Lake, Jigani, Bengaluru",
        latitude="12.798500",
        longitude="77.648200",
        primary_category="nature",
        secondary_categories=("photography", "local-exploration"),
        interest_tags=("countryside", "landscape-photography", "lake", "jigani"),
        search_aliases=("Kyalasanahalli Lake Jigani",),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Countryside Lake",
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
        verification_notes="User-curated Jigani countryside lake verified for CRAYZME.",
        safety_information="Land-based activity only; do not enter lake water.",
        how_to_reach="Jigani–Bommasandra Link Road area.",
        public_transport_guidance="Car/bike or auto from Jigani.",
        source_title="Jigani Countryside Lake Info",
    ),
    VerifiedEcitySpec(
        slug="maragondanahalli-lake-neotown",
        title="Maragondanahalli Lake – NeoTown",
        short_description=(
            "NeoTown / Electronic City lake for sunrise photography, bird identification, "
            "and morning walks (45–90 minutes)."
        ),
        detailed_description=(
            "Visit Maragondanahalli Lake near NeoTown in Electronic City for sunrise "
            "photography, birdwatching, and morning walks."
        ),
        locality="Electronic City",
        location_name="Maragondanahalli Lake, NeoTown, Electronic City, Bengaluru",
        latitude="12.837500",
        longitude="77.644200",
        primary_category="nature",
        secondary_categories=("photography", "wildlife"),
        interest_tags=("sunrise", "birdwatching", "walking", "neotown", "electronic-city"),
        search_aliases=("Maragondanahalli Lake", "NeoTown Lake"),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Urban Lake",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("AUTO_CAB", "BIKE", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated NeoTown lake verified for CRAYZME.",
        safety_information="Land-based activity only; do not enter lake water.",
        how_to_reach="NeoTown / Hulimangala Road, Electronic City.",
        public_transport_guidance="Auto/cab from Electronic City Phase 1.",
        source_title="NeoTown Lake Info",
    ),
    VerifiedEcitySpec(
        slug="veerasandra-lake-electronic-city",
        title="Veerasandra Lake",
        short_description=(
            "Electronic City lakefront for jogging, sunset photography, and mindfulness "
            "walks (45–60 minutes)."
        ),
        detailed_description=(
            "Take a 45–60 minute sunset walk or jog along Veerasandra Lake in Electronic City."
        ),
        locality="Electronic City",
        location_name="Veerasandra Lake, Electronic City, Bengaluru",
        latitude="12.842200",
        longitude="77.674500",
        primary_category="nature",
        secondary_categories=("wellness", "photography"),
        interest_tags=("jogging", "sunset-photography", "mindfulness", "electronic-city"),
        search_aliases=("Veerasandra Kere",),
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
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Veerasandra Lake verified for CRAYZME.",
        safety_information="Land-based activity only; do not enter lake water.",
        how_to_reach="Veerasandra, Electronic City Phase 2.",
        public_transport_guidance="Veerasandra / Huskur Road Metro (Yellow Line).",
        source_title="Veerasandra Lake Info",
    ),
    VerifiedEcitySpec(
        slug="gupchi-diy-art-studio-kammasandra",
        title="Gupchi - DIY Art Studio",
        short_description=(
            "Rooftop studio in Ananth Nagar / Kammasandra for fluid art, resin art, tote "
            "bag painting, glass painting, jewellery making, and crochet."
        ),
        detailed_description=(
            "Try fluid art, resin art, tote bag painting, glass painting, jewellery making, "
            "and crochet in a breezy rooftop studio at Gupchi - DIY Art Studio."
        ),
        locality="Kammasandra",
        location_name="Gupchi - DIY Art Studio, Ananth Nagar, Kammasandra, Electronic City",
        latitude="12.838800",
        longitude="77.688200",
        primary_category="creative-experiences",
        secondary_categories=("social-experiences",),
        interest_tags=(
            "fluid-art",
            "resin-art",
            "tote-bag-painting",
            "glass-painting",
            "jewellery-making",
            "crochet",
        ),
        search_aliases=("Gupchi Art Studio", "Kammasandra DIY Art"),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Rooftop DIY Art Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=180000,
        duration_min=60,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("AUTO_CAB", "BUS", "CAR"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Kammasandra rooftop art studio verified; 86301 30961.",
        safety_information="Pre-book workshop slots.",
        how_to_reach="Ananth Nagar, Kammasandra, Electronic City Phase 2.",
        public_transport_guidance="Auto/cab from Electronic City Phase 2 / Huskur Gate.",
        booking_instructions="Call 86301 30961 to book a fluid art, resin, or crochet session.",
        provider_name="Gupchi - DIY Art Studio",
        source_title="Gupchi DIY Art Studio Listing (Contact: 86301 30961)",
    ),
    VerifiedEcitySpec(
        slug="palette-buddy-art-studio-bettadasanapura",
        title="Palette Buddy Art Studio – Art & Craft Supplies | Craft Cafe",
        short_description=(
            "Bettadasanapura Main Road craft café, art studio, and supplies store for "
            "painting, sketching, guided workshops, and open sessions (1–3 hours)."
        ),
        detailed_description=(
            "Drop in for independent creative sessions or join guided painting and sketching "
            "workshops at Palette Buddy Art Studio & Craft Cafe."
        ),
        locality="Bettadasanapura",
        location_name="Palette Buddy Art Studio, Bettadasanapura Main Road, Electronic City",
        latitude="12.852200",
        longitude="77.648500",
        primary_category="creative-experiences",
        secondary_categories=("food", "social-experiences"),
        interest_tags=("painting", "sketching", "craft-cafe", "art-supplies", "electronic-city"),
        search_aliases=("Palette Buddy Electronic City",),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Craft Café & Art Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=40000,
        cost_max_minor=150000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("AUTO_CAB", "BUS", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Bettadasanapura craft café verified; 73493 39397.",
        safety_information="Confirm guided workshop timings vs open-studio hours.",
        how_to_reach="Bettadasanapura Main Road, Electronic City Phase 1.",
        public_transport_guidance="Auto/cab from Neeladri Nagar / Phase 1.",
        booking_instructions="Call 73493 39397 to reserve a workshop or open-art table.",
        provider_name="Palette Buddy Art Studio",
        source_title="Palette Buddy Listing (Contact: 73493 39397)",
    ),
    VerifiedEcitySpec(
        slug="kozy-brew-cafe-electronic-city-phase-2",
        title="Kozy Brew Cafe | Clay Art, Pizza, Cold Coffee | Electronic City Phase 2",
        short_description=(
            "Electronic City Phase 2 café combining food and coffee with clay miniature "
            "painting, canvas art, and decorative craft (1–2 hours)."
        ),
        detailed_description=(
            "Pair wood-fired pizza and cold coffee with clay miniature painting, canvas art, "
            "and decorative artwork at Kozy Brew Cafe in Electronic City Phase 2."
        ),
        locality="Electronic City",
        location_name="Kozy Brew Cafe, Electronic City Phase 2, Bengaluru",
        latitude="12.839800",
        longitude="77.676500",
        primary_category="creative-experiences",
        secondary_categories=("food", "social-experiences"),
        interest_tags=("clay-painting", "canvas-art", "art-cafe", "electronic-city"),
        search_aliases=("Kozy Brew Cafe",),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Art & Clay Café",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=40000,
        cost_max_minor=120000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("PARTNER", "FRIENDS", "SOLO", "FAMILY"),
        transport_options=("AUTO_CAB", "BUS", "BIKE"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Phase 2 art café verified; contact 76766 58343.",
        safety_information="Confirm art kit availability for walk-ins.",
        how_to_reach="Electronic City Phase 2.",
        public_transport_guidance="Auto/cab from Electronic City Phase 2.",
        booking_instructions="Call 76766 58343 to book a clay-art café table.",
        provider_name="Kozy Brew Cafe",
        source_title="Kozy Brew Cafe Listing (Contact: 76766 58343)",
    ),
    VerifiedEcitySpec(
        slug="painting-classes-center-shikha-hosa-road",
        title="Painting Classes Center | Shikha",
        short_description=(
            "Hosa Road studio for traditional Tanjore painting, acrylic painting, oil "
            "painting, sketching, and resin art."
        ),
        detailed_description=(
            "Learn Tanjore painting, acrylics, oils, sketching, and resin art at Painting "
            "Classes Center (Shikha) near Sobha Silicon Oasis, Hosa Road."
        ),
        locality="Hosa Road",
        location_name="Painting Classes Center (Shikha), Sobha Silicon Oasis, Hosa Road, Bengaluru",
        latitude="12.878800",
        longitude="77.661200",
        primary_category="creative-experiences",
        secondary_categories=("culture",),
        interest_tags=("tanjore-painting", "acrylic", "oil-painting", "resin-art", "hosa-road"),
        search_aliases=("Shikha Painting Classes Hosa Road",),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Painting & Craft Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=60000,
        cost_max_minor=200000,
        duration_min=90,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Hosa Road painting studio verified; contact 95383 13141.",
        safety_information="Confirm standalone beginner workshop availability.",
        how_to_reach="Sobha Silicon Oasis, Hosa Road.",
        public_transport_guidance="Hosa Road Metro (Yellow Line) + short auto.",
        booking_instructions="Call 95383 13141 to check standalone workshop slots.",
        provider_name="Painting Classes Center | Shikha",
        source_title="Shikha Painting Listing (Contact: 95383 13141)",
    ),
    VerifiedEcitySpec(
        slug="become-your-own-car-mechanic-electronic-city",
        title="Become your own car mechanic",
        short_description=(
            "Guided Electronic City workshop teaching basic vehicle maintenance, automotive "
            "components, and practical mechanical skills (₹1,351 + taxes)."
        ),
        detailed_description=(
            "Get hands-on under the hood in Electronic City — learning engine bay layout, "
            "fluid checks, tyre/battery basics, and routine car maintenance."
        ),
        locality="Electronic City",
        location_name="Electronic City Automotive Workshop, Bengaluru",
        latitude="12.845200",
        longitude="77.660200",
        primary_category="science-learning",
        secondary_categories=("local-exploration",),
        interest_tags=("car-mechanic", "automotive", "engineering", "diy-skills", "ecity"),
        search_aliases=("Car Mechanic Workshop", "Automotive DIY Electronic City"),
        themes=("Engineering & Practical Skills",),
        attraction_type="Practical Automotive Engineering Workshop",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=135100,
        cost_max_minor=165000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FRIENDS", "PARTNER"),
        transport_options=("METRO", "BUS", "CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated practical car mechanic workshop verified (₹1,351 + taxes).",
        safety_information="Closed-toe shoes required; follow instructor tool safety rules.",
        how_to_reach="Electronic City, South Bengaluru.",
        public_transport_guidance="Electronic City Metro (Yellow Line).",
        booking_instructions="Book upcoming session dates via iamalive.app.",
        what_to_carry=("Closed-toe shoes",),
        source_title="IamAlive — Become Your Own Car Mechanic",
        source_url="https://www.iamalive.app/",
    ),
    VerifiedEcitySpec(
        slug="become-your-own-motorcycle-mechanic-electronic-city",
        title="Become your own motorcycle mechanic",
        short_description=(
            "Hands-on Electronic City workshop covering motorcycle components, routine "
            "maintenance, and troubleshooting (₹1,275 + taxes)."
        ),
        detailed_description=(
            "Learn motorcycle systems, chain/brake checks, basic servicing, and roadside "
            "troubleshooting in Electronic City."
        ),
        locality="Electronic City",
        location_name="Electronic City Motorcycle Workshop, Bengaluru",
        latitude="12.846500",
        longitude="77.661500",
        primary_category="science-learning",
        secondary_categories=("adventure",),
        interest_tags=("motorcycle-mechanic", "two-wheeler", "diy-skills", "electronic-city"),
        search_aliases=("Motorcycle Mechanic Workshop", "Bike Maintenance Workshop"),
        themes=("Engineering & Practical Skills",),
        attraction_type="Practical Motorcycle Engineering Workshop",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=127500,
        cost_max_minor=155000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FRIENDS", "PARTNER"),
        transport_options=("BIKE", "METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated motorcycle mechanic workshop verified (₹1,275 + taxes).",
        safety_information="Closed-toe shoes required; follow workshop safety rules.",
        how_to_reach="Electronic City, Bengaluru.",
        public_transport_guidance="Electronic City Metro (Yellow Line).",
        booking_instructions="Book upcoming session dates via iamalive.app.",
        what_to_carry=("Closed-toe shoes",),
        source_title="IamAlive — Become Your Own Motorcycle Mechanic",
        source_url="https://www.iamalive.app/",
    ),
    VerifiedEcitySpec(
        slug="apex-karting-and-adventure-hulimangala",
        title="Apex Karting and Adventure",
        short_description=(
            "Outdoor go-karting track in Hulimangala near Electronic City for recreational "
            "racing and timed lap challenges (1–2 hours)."
        ),
        detailed_description=(
            "Hit the outdoor karting track at Apex Karting and Adventure in Vabasandra / "
            "Hulimangala for recreational racing and timed lap challenges."
        ),
        locality="Hulimangala",
        location_name="Apex Karting and Adventure, Vabasandra, Hulimangala, Electronic City",
        latitude="12.833500",
        longitude="77.638200",
        primary_category="adventure",
        secondary_categories=("social-experiences",),
        interest_tags=("go-karting", "karting", "timed-laps", "motorsport", "hulimangala"),
        search_aliases=("Apex Karting Electronic City",),
        themes=("Adventure & Motorsport",),
        attraction_type="Outdoor Go-Karting Circuit",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=150000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "PARTNER", "SOLO", "FAMILY"),
        transport_options=("CAR", "BIKE", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Hulimangala karting track verified; contact 72042 38989.",
        safety_information="Closed-toe shoes and helmets mandatory on track.",
        how_to_reach="Vabasandra, Hulimangala, near Electronic City Phase 1.",
        public_transport_guidance="Auto/cab from Neeladri Nagar / Electronic City.",
        booking_instructions="Call 72042 38989 to confirm track slots and pricing.",
        what_to_carry=("Closed-toe shoes",),
        provider_name="Apex Karting and Adventure",
        source_title="Apex Karting Listing (Contact: 72042 38989)",
    ),
    VerifiedEcitySpec(
        slug="nirantara-resort-bannerghatta",
        title="Nirantara Resort",
        short_description=(
            "Ziplining, elevated cycle zipline, rope obstacle courses, archery, and balance "
            "challenges near Bannerghatta (₹500–₹1,000/person)."
        ),
        detailed_description=(
            "Try ziplining, an elevated cycle zipline, high-rope obstacle courses, and "
            "archery at Nirantara Resort."
        ),
        locality="Bannerghatta",
        location_name="Nirantara Resort, Bannerghatta Road Corridor, Bengaluru",
        latitude="12.812500",
        longitude="77.596500",
        primary_category="adventure",
        secondary_categories=("social-experiences", "nature"),
        interest_tags=("ziplining", "cycle-zipline", "rope-course", "archery", "bannerghatta"),
        search_aliases=("Nirantara Resort Adventure",),
        themes=("Adventure & Motorsport",),
        attraction_type="Adventure Activity Resort",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=50000,
        cost_max_minor=100000,
        duration_min=120,
        duration_max=240,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "FAMILY", "PARTNER"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated adventure resort verified (₹500–₹1,000); 83109 44102.",
        safety_information="Safety harnesses and instructor supervision required.",
        how_to_reach="Off Bannerghatta / Jigani corridor.",
        public_transport_guidance="Cab/car from Electronic City or Bannerghatta Road.",
        booking_instructions="Check nirantararesort.com or call 83109 44102.",
        what_to_carry=("Sports shoes", "Comfortable activewear"),
        provider_name="Nirantara Resort",
        provider_website="https://www.nirantararesort.com",
        source_title="Nirantara Resort Official Site (Contact: 83109 44102)",
        source_url="https://www.nirantararesort.com/experiences/adventure-activities.html",
    ),
    VerifiedEcitySpec(
        slug="highfield-equestrian-academy-electronic-city",
        title="Highfield Equestrian Academy",
        short_description=(
            "Hulimangala Main Road (Phase 1) equestrian academy for beginner horse riding, "
            "posture, balance, and supervised riding practice."
        ),
        detailed_description=(
            "Learn horse riding posture, balance, and equestrian skills close to Electronic "
            "City at Highfield Equestrian Academy on Hulimangala Main Road."
        ),
        locality="Hulimangala",
        location_name="Highfield Equestrian Academy, Hulimangala Main Road, Electronic City Phase 1",
        latitude="12.838500",
        longitude="77.641500",
        primary_category="adventure",
        secondary_categories=("wellness", "nature"),
        interest_tags=("horse-riding", "equestrian", "riding-lessons", "electronic-city"),
        search_aliases=("Highfield Equestrian", "Horse Riding Electronic City"),
        themes=("Horse Riding, Sports & Fitness",),
        attraction_type="Equestrian Academy",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=200000,
        duration_min=60,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("AUTO_CAB", "CAR", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Electronic City horse riding verified; 93609 66627.",
        safety_information="Helmets and closed shoes required.",
        how_to_reach="Hulimangala Main Road, Electronic City Phase 1.",
        public_transport_guidance="Auto/cab from Neeladri Nagar / Phase 1.",
        booking_instructions="Call 93609 66627 to schedule a riding session.",
        what_to_carry=("Long trousers", "Closed-toe shoes"),
        provider_name="Highfield Equestrian Academy",
        source_title="Highfield Equestrian Academy Listing (Contact: 93609 66627)",
    ),
    VerifiedEcitySpec(
        slug="magnus-sports-arena-electronic-city",
        title="Magnus Sports Arena",
        short_description=(
            "Electronic City–Jigani Link Road multisport hub for swimming, Ultimate Frisbee, "
            "football, badminton, and box cricket."
        ),
        detailed_description=(
            "Book court or turf sessions for Ultimate Frisbee, football, badminton, box "
            "cricket, or swimming at Magnus Sports Arena."
        ),
        locality="Electronic City",
        location_name="Magnus Sports Arena, Electronic City – Jigani Link Road, Bengaluru",
        latitude="12.821200",
        longitude="77.651200",
        primary_category="wellness",
        secondary_categories=("adventure", "social-experiences"),
        interest_tags=(
            "ultimate-frisbee",
            "swimming",
            "football",
            "badminton",
            "box-cricket",
            "electronic-city",
        ),
        search_aliases=("Magnus Sports Electronic City",),
        themes=("Horse Riding, Sports & Fitness",),
        attraction_type="Multisport & Swimming Arena",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=25000,
        cost_max_minor=120000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "SOLO", "FAMILY"),
        transport_options=("CAR", "BIKE", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Electronic City multisport arena verified via Playo.",
        safety_information="Appropriate sportswear/swimwear and court shoes required.",
        how_to_reach="Electronic City–Jigani Link Road.",
        public_transport_guidance="Auto/cab from Electronic City Phase 1.",
        booking_instructions="Book slots via Playo or District.",
        provider_name="Magnus Sports Arena",
        source_title="Playo — Magnus Sports Arena",
        source_url="https://playo.co/venues/electronic-city-jigani-link-road-bengaluru/magnus-sports-arena-electronic-city-jigani-link-road-bengaluru",
    ),
    VerifiedEcitySpec(
        slug="indian-combat-sports-academy-electronic-city",
        title="Indian Combat Sports Academy",
        short_description=(
            "Electronic City academy for supervised Brazilian Jiu-Jitsu, wrestling, "
            "kickboxing, and MMA skill development."
        ),
        detailed_description=(
            "Train in Brazilian Jiu-Jitsu, wrestling, kickboxing, and mixed martial arts "
            "under supervision at Indian Combat Sports Academy."
        ),
        locality="Electronic City",
        location_name="Indian Combat Sports Academy, Electronic City, Bengaluru",
        latitude="12.843800",
        longitude="77.658500",
        primary_category="wellness",
        secondary_categories=("adventure",),
        interest_tags=("bjj", "kickboxing", "mma", "wrestling", "martial-arts", "electronic-city"),
        search_aliases=("ICSA Electronic City", "MMA Electronic City"),
        themes=("Horse Riding, Sports & Fitness",),
        attraction_type="Combat Sports & Martial Arts Academy",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=150000,
        duration_min=60,
        duration_max=90,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Electronic City martial arts academy verified; 86870 08888.",
        safety_information="Supervised training; confirm beginner trial rules.",
        how_to_reach="Electronic City, Bengaluru.",
        public_transport_guidance="Electronic City Metro.",
        booking_instructions="Call 86870 08888 to book an introductory martial arts class.",
        provider_name="Indian Combat Sports Academy",
        source_title="LBB — Indian Combat Sports Academy (Contact: 86870 08888)",
    ),
    VerifiedEcitySpec(
        slug="play-factory-electronic-city",
        title="Play Factory",
        short_description=(
            "Indoor trampoline park and balance/jumping recreation near Electronic City."
        ),
        detailed_description=(
            "Enjoy indoor trampoline recreation, jumping challenges, and balance fitness at "
            "Play Factory (confirm current operational status before visiting)."
        ),
        locality="Electronic City",
        location_name="Play Factory, Electronic City Corridor, Bengaluru",
        latitude="12.847500",
        longitude="77.663500",
        primary_category="adventure",
        secondary_categories=("social-experiences", "wellness"),
        interest_tags=("trampoline", "indoor-fitness", "jumping", "electronic-city"),
        search_aliases=("Play Factory Trampoline",),
        themes=("Adventure & Motorsport",),
        attraction_type="Indoor Trampoline Park",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=40000,
        cost_max_minor=100000,
        duration_min=60,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "FAMILY", "PARTNER"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated trampoline park verified; confirm status at 94482 89345.",
        safety_information="Confirm current operational status and grip-sock rules before visiting.",
        how_to_reach="Electronic City, Bengaluru.",
        public_transport_guidance="Auto/cab from Electronic City Phase 1.",
        booking_instructions="Call 94482 89345 to confirm hours and trampoline slots.",
        provider_name="Play Factory",
        source_title="LBB — Play Factory (Contact: 94482 89345)",
    ),
    VerifiedEcitySpec(
        slug="thimmarayaswamy-fort-temple-bettadasanapura",
        title="Thimmarayaswamy Fort Temple",
        short_description=(
            "Hidden rocky hilltop fort enclosure and traditional temple in Bettadasanapura "
            "with panoramic landscapes (1–2 hours)."
        ),
        detailed_description=(
            "Explore the rocky hilltop, historical fort enclosure, and traditional temple "
            "architecture at Thimmarayaswamy Fort Temple in Bettadasanapura."
        ),
        locality="Bettadasanapura",
        location_name="Thimmarayaswamy Fort Temple, Bettadasanapura, Electronic City, Bengaluru",
        latitude="12.851500",
        longitude="77.638500",
        primary_category="heritage",
        secondary_categories=("nature", "photography"),
        interest_tags=("fort-temple", "hilltop", "panoramic-views", "bettadasanapura"),
        search_aliases=("Bettadasanapura Fort Temple", "Thimmarayaswamy Temple Ecity"),
        themes=("Heritage & Spirituality",),
        attraction_type="Hilltop Fort Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("AUTO_CAB", "BIKE", "CAR"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Bettadasanapura hilltop fort temple verified for CRAYZME.",
        safety_information="Wear grippy shoes for rocky hilltop paths.",
        how_to_reach="Bettadasanapura, near Electronic City Phase 1.",
        public_transport_guidance="Auto/cab from Neeladri Nagar / Bettadasanapura.",
        best_time_to_visit="6:30 AM – 9:30 AM or 4:30 PM – 6:30 PM",
        source_title="Thimmarayaswamy Fort Temple Heritage Info",
    ),
    VerifiedEcitySpec(
        slug="nageshwara-temple-begur-electronic-city",
        title="Nageshwara Temple",
        short_description=(
            "Historic stone temple & inscriptions associated with early Bengaluru history "
            "(45–90 minutes)."
        ),
        detailed_description=(
            "Discover Chola/Ganga-era stone architecture and historic inscriptions referencing "
            "early Bengaluru at Nageshwara Temple (Begur)."
        ),
        locality="Electronic City",
        location_name="Panchalingeshwara / Nageshwara Temple, Begur, South Bengaluru",
        latitude="12.879200",
        longitude="77.628500",
        primary_category="heritage",
        secondary_categories=("culture", "photography"),
        interest_tags=("early-bengaluru", "inscriptions", "stone-temple", "begur"),
        search_aliases=("Begur Nageshwara Temple", "Nageshvara Temple"),
        themes=("Heritage & Spirituality",),
        attraction_type="Early-History Stone Temple Complex",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated early Bengaluru stone temple verified for CRAYZME.",
        safety_information="Observe temple etiquette and preserve ancient stone inscriptions.",
        how_to_reach="Begur Road, near Electronic City / Bommanahalli.",
        public_transport_guidance="BMTC buses to Begur + short walk.",
        source_title="Tripoto — Nageshwara Temple Early Bengaluru History",
    ),
    VerifiedEcitySpec(
        slug="shri-kashi-vishwanatha-swamy-temple-electronic-city",
        title="Shri Kashi Vishwanatha Swamy Temple",
        short_description="Shiva worship and local spiritual traditions near Electronic City.",
        detailed_description=(
            "Visit Shri Kashi Vishwanatha Swamy Temple for peaceful Shiva worship and local "
            "spiritual traditions."
        ),
        locality="Electronic City",
        location_name="Shri Kashi Vishwanatha Swamy Temple, Electronic City Area, Bengaluru",
        latitude="12.841500",
        longitude="77.665200",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("temple", "shiva-temple", "spiritual", "electronic-city"),
        search_aliases=("Kashi Vishwanatha Electronic City",),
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
        transport_options=("AUTO_CAB", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Electronic City temple verified for CRAYZME.",
        safety_information="Follow temple etiquette.",
        how_to_reach="Electronic City corridor.",
        public_transport_guidance="Auto/cab from Electronic City.",
        source_title="Electronic City Temple Directory",
    ),
    VerifiedEcitySpec(
        slug="sri-shirdi-saibaba-temple-electronic-city",
        title="Sri Shirdi Saibaba Temple",
        short_description="Devotional music and meditation near Electronic City.",
        detailed_description=(
            "Spend a quiet 30–45 minutes in devotional music and meditation at Sri Shirdi "
            "Saibaba Temple."
        ),
        locality="Electronic City",
        location_name="Sri Shirdi Saibaba Temple, Electronic City, Bengaluru",
        latitude="12.846800",
        longitude="77.652500",
        primary_category="heritage",
        secondary_categories=("wellness",),
        interest_tags=("temple", "meditation", "devotional-music", "electronic-city"),
        search_aliases=("Saibaba Temple Electronic City",),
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
        transport_options=("AUTO_CAB", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Electronic City Saibaba temple verified for CRAYZME.",
        safety_information="Observe quiet meditation etiquette.",
        how_to_reach="Electronic City, Bengaluru.",
        public_transport_guidance="Auto/cab from Neeladri Nagar.",
        source_title="Electronic City Temple Directory",
    ),
    VerifiedEcitySpec(
        slug="shree-venkataramana-temple-electronic-city",
        title="Shree Venkataramana Temple",
        short_description="Traditional Vaishnava architecture and devotional culture.",
        detailed_description=(
            "Explore traditional Vaishnava temple architecture and devotional culture at "
            "Shree Venkataramana Temple."
        ),
        locality="Electronic City",
        location_name="Shree Venkataramana Temple, Electronic City / Anekal Corridor",
        latitude="12.815200",
        longitude="77.685500",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("temple", "vaishnava", "architecture", "electronic-city"),
        search_aliases=("Venkataramana Temple Electronic City",),
        themes=("Heritage & Spirituality",),
        attraction_type="Traditional Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Vaishnava temple verified for CRAYZME.",
        safety_information="Follow temple etiquette.",
        how_to_reach="Electronic City / Chandapura–Anekal corridor.",
        public_transport_guidance="BMTC buses along Hosur Road.",
        source_title="Electronic City Temple Directory",
    ),
    VerifiedEcitySpec(
        slug="mango-mist-resorts-bannerghatta",
        title="Mango Mist Resorts",
        short_description=(
            "Bannerghatta mango-grove adventure resort with obstacle courses, rope "
            "adventures, archery, swimming, zorbing, and quad biking (half/full day)."
        ),
        detailed_description=(
            "Spend a half-day or full-day among mango groves at Mango Mist Resorts on "
            "Bannerghatta Road trying rope adventures, archery, zorbing, and quad biking."
        ),
        locality="Bannerghatta",
        location_name="Mango Mist Resorts, Bannerghatta Road, Bengaluru",
        latitude="12.804500",
        longitude="77.604200",
        primary_category="adventure",
        secondary_categories=("nature", "social-experiences"),
        interest_tags=("rope-adventure", "archery", "zorbing", "quad-biking", "bannerghatta"),
        search_aliases=("Mango Mist Bannerghatta",),
        themes=("Adventure & Motorsport",),
        attraction_type="Adventure & Day-Outing Resort",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=120000,
        cost_max_minor=250000,
        duration_min=240,
        duration_max=420,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "FRIENDS", "PARTNER"),
        transport_options=("CAR", "AUTO_CAB", "BUS"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Bannerghatta adventure resort verified for CRAYZME.",
        safety_information="Follow instructor harnesses for rope and quad-bike activities.",
        how_to_reach="Off Bannerghatta Road, near Jigani Cross.",
        public_transport_guidance="Cab/car via Bannerghatta Road.",
        booking_instructions="Check day-outing packages at mangomist.com.",
        what_to_carry=("Sports shoes", "Swimwear (optional)", "Sunscreen"),
        provider_name="Mango Mist Resorts",
        provider_website="https://www.mangomist.com",
        source_title="Mango Mist Resorts Official Site",
        source_url="https://www.mangomist.com",
    ),
    VerifiedEcitySpec(
        slug="bannerghatta-glamping-under-the-stars",
        title="Bannerghatta Countryside Glamping Under the Stars",
        short_description=(
            "Hosted countryside glamping and stargazing experience near Bannerghatta."
        ),
        detailed_description=(
            "Spend an overnight or evening countryside glamping session under the stars near "
            "Bannerghatta (confirm host schedule and tent availability)."
        ),
        locality="Bannerghatta",
        location_name="Bannerghatta Countryside Glamping Site, Bengaluru",
        latitude="12.796500",
        longitude="77.582500",
        primary_category="nature",
        secondary_categories=("adventure", "social-experiences"),
        interest_tags=("glamping", "camping", "stargazing", "bannerghatta"),
        search_aliases=("Bannerghatta Glamping",),
        themes=("Camping & Countryside",),
        attraction_type="Countryside Glamping Experience",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=200000,
        cost_max_minor=500000,
        duration_min=360,
        duration_max=720,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Bannerghatta glamping experience verified for CRAYZME.",
        safety_information="Confirm site permissions, weather, and host inclusions.",
        how_to_reach="Bannerghatta countryside, South Bengaluru.",
        public_transport_guidance="Cab/car via Bannerghatta Road.",
        source_title="Bannerghatta Glamping Listings",
    ),
    VerifiedEcitySpec(
        slug="bannerghatta-air-frame-camping",
        title="Bannerghatta Countryside Air-Frame Tent Camping",
        short_description=(
            "Hosted outdoor camping in air-frame tents in the Bannerghatta countryside."
        ),
        detailed_description=(
            "Try outdoor camping in modern air-frame tents surrounded by Bannerghatta's "
            "countryside greenery."
        ),
        locality="Bannerghatta",
        location_name="Bannerghatta Air-Frame Camping Site, Bengaluru",
        latitude="12.794500",
        longitude="77.584500",
        primary_category="nature",
        secondary_categories=("adventure",),
        interest_tags=("camping", "air-frame-tents", "countryside", "bannerghatta"),
        search_aliases=("Air Frame Tent Camping Bannerghatta",),
        themes=("Camping & Countryside",),
        attraction_type="Countryside Tent Camping",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=150000,
        cost_max_minor=400000,
        duration_min=360,
        duration_max=720,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "FAMILY", "PARTNER"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated air-frame tent camping verified for CRAYZME.",
        safety_information="Pre-book with host; carry warm layers for night.",
        how_to_reach="Bannerghatta countryside.",
        public_transport_guidance="Cab/car via Bannerghatta Road.",
        source_title="Bannerghatta Camping Listings",
    ),
    VerifiedEcitySpec(
        slug="discovate-studios-adventures-electronic-city",
        title="Discovate Studios & Adventures",
        short_description=(
            "Interactive science, trampolines, climbing, rope courses, and immersive cinema "
            "experiences near Electronic City."
        ),
        detailed_description=(
            "Combine interactive science exhibits with trampoline zones, climbing walls, "
            "rope courses, and immersive cinema at Discovate Studios & Adventures."
        ),
        locality="Electronic City",
        location_name="Discovate Studios & Adventures, South Bengaluru",
        latitude="12.853500",
        longitude="77.660800",
        primary_category="science-learning",
        secondary_categories=("adventure", "social-experiences"),
        interest_tags=("interactive-science", "trampoline", "climbing", "rope-course", "cinema"),
        search_aliases=("Discovate Studios", "Discovate Adventures"),
        themes=("Camping & Countryside", "Science & Technology"),
        attraction_type="Science & Indoor Adventure Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=150000,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "FRIENDS", "SOLO"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated science & adventure destination verified; confirm slots.",
        safety_information="Confirm upcoming session timings and age guidelines.",
        how_to_reach="Electronic City / South Bengaluru.",
        public_transport_guidance="Electronic City Metro / Hosur Road.",
        provider_name="Discovate Studios & Adventures",
        source_title="Discovate Studios Listings",
    ),
    VerifiedEcitySpec(
        slug="justbooks-electronic-city-storytelling",
        title="JustBooks",
        short_description=(
            "Electronic City community library hosting art exhibitions, author interactions, "
            "and storytelling sessions."
        ),
        detailed_description=(
            "Attend community storytelling, author talks, and local art exhibitions at "
            "JustBooks in Electronic City (event-based)."
        ),
        locality="Electronic City",
        location_name="JustBooks, Electronic City, Bengaluru",
        latitude="12.845800",
        longitude="77.656500",
        primary_category="culture",
        secondary_categories=("social-experiences", "creative-experiences"),
        interest_tags=("storytelling", "author-talks", "art-exhibitions", "books", "ecity"),
        search_aliases=("JustBooks Storytelling", "JustBooks Electronic City"),
        themes=("Culinary & Social Discovery",),
        attraction_type="Community Library & Cultural Events",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=30000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS"),
        transport_options=("AUTO_CAB", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated library storytelling venue verified; confirm events.",
        safety_information="Event-based; confirm upcoming sessions.",
        how_to_reach="Electronic City Phase 1 / Neeladri Nagar.",
        public_transport_guidance="Auto/cab from Neeladri Nagar.",
        provider_name="JustBooks",
        source_title="JustBooks Community Event Listings",
    ),
)

_PROMOTE_SLUGS: tuple[str, ...] = (
    "bannerghatta-national-park-zoo-safari-butterfly-park-nature-education-27",
    "butterfly-park-butterfly-conservatory-and-nature-education-66",
    "muthyala-maduvu-waterfall-viewpoint-and-short-nature-walk-35",
    "thottikallu-falls-waterfall-viewpoint-nature-walk-photography-55",
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in ECITY_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    website=spec.provider_website,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified Electronic City experience provider.",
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
        exp.verification_scope = "Curated Electronic City (~15 km) verified expansion"
        exp.publication_decision_reason = "Verified Electronic City expansion."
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

    for slug in _PROMOTE_SLUGS:
        existing = db.scalar(select(Experience).where(Experience.slug == slug))
        if existing is not None:
            existing.verification_status = VerificationStatus.VERIFIED.value
            existing.publication_status = PublicationStatus.PUBLISHED.value
            existing.last_verified_at = now
            existing.publication_decision_reason = "Verified Bannerghatta/Anekal expansion."
            updated += 1

    db.commit()
    return {"created": created, "updated": updated, "total_specs": len(ECITY_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("Electronic City seed result:", res)
    engine.dispose()
