"""Idempotent seeder for verified Vijayanagar, Chandra Layout & West Bengaluru experiences."""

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
class VerifiedVijayanagarSpec:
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
    source_title: str | None = None


VIJAYANAGAR_SPECS: tuple[VerifiedVijayanagarSpec, ...] = (
    VerifiedVijayanagarSpec(
        slug="zen-park-nagarbhavi",
        title="Zen Park – Nagarbhavi",
        short_description=(
            "Japanese-inspired garden in Nagarbhavi for sculpture photography, quiet walks, "
            "and mindfulness (45–90 minutes)."
        ),
        detailed_description=(
            "Explore landscaped Japanese-inspired stone paths, bamboo accents, and sculptures "
            "at Zen Park in Nagarbhavi."
        ),
        locality="Nagarbhavi",
        location_name="Zen Park, Nagarbhavi, Bengaluru",
        latitude="12.961200",
        longitude="77.513500",
        primary_category="nature",
        secondary_categories=("photography", "wellness"),
        interest_tags=("japanese-garden", "sculpture-photography", "mindfulness", "nagarbhavi"),
        search_aliases=("Nagarbhavi Zen Park",),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Japanese-Inspired Garden",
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
        verification_notes="User-curated Nagarbhavi Zen Park verified for CRAYZME.",
        safety_information="Visit during standard BBMP morning/evening park hours.",
        how_to_reach="Nagarbhavi, West Bengaluru.",
        public_transport_guidance="BMTC buses to Nagarbhavi Circle.",
        best_time_to_visit="6:30 AM – 9:30 AM or 4:30 PM – 6:30 PM",
        source_title="BBMP Park Inventory",
    ),
    VerifiedVijayanagarSpec(
        slug="subhash-chandra-bose-park-vijayanagar",
        title="Subhash Chandra Bose Park – MC Layout",
        short_description=(
            "MC Layout, Vijayanagar park for morning walks, outdoor fitness, and nature "
            "journaling (30–60 minutes)."
        ),
        detailed_description=(
            "Enjoy shaded morning walks, outdoor fitness, and quiet journaling at Subhash "
            "Chandra Bose Park in MC Layout, Vijayanagar."
        ),
        locality="Vijayanagar",
        location_name="Subhash Chandra Bose Park, MC Layout, Vijayanagar, Bengaluru",
        latitude="12.971800",
        longitude="77.535200",
        primary_category="wellness",
        secondary_categories=("nature", "local-exploration"),
        interest_tags=("morning-walk", "fitness", "journaling", "vijayanagar"),
        search_aliases=("MC Layout Park",),
        themes=("Fitness & Wellness",),
        attraction_type="Neighbourhood Park",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated MC Layout park verified for CRAYZME.",
        safety_information="Open during morning and evening park hours.",
        how_to_reach="MC Layout, Vijayanagar.",
        public_transport_guidance="Vijayanagar Metro (Purple Line) + 5 min walk.",
        source_title="BBMP Park Inventory",
    ),
    VerifiedVijayanagarSpec(
        slug="kanakagiri-park-vijayanagar",
        title="Kanakagiri Park",
        short_description=(
            "Vijayanagar educational park featuring displays celebrating Indian national "
            "heroes (45–60 minutes)."
        ),
        detailed_description=(
            "Walk through Kanakagiri Park in Vijayanagar to explore educational sculptures and "
            "displays on Indian national heroes."
        ),
        locality="Vijayanagar",
        location_name="Kanakagiri Park, Vijayanagar, Bengaluru",
        latitude="12.968500",
        longitude="77.532500",
        primary_category="culture",
        secondary_categories=("nature", "local-exploration"),
        interest_tags=("educational-park", "history", "walking", "vijayanagar"),
        search_aliases=("Kanakagiri Park Vijayanagar",),
        themes=("Nature & Biodiversity", "Heritage & Spirituality"),
        attraction_type="Educational Theme Park",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "PARTNER"),
        transport_options=("METRO", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Vijayanagar educational park verified for CRAYZME.",
        safety_information="Visit during daylight park hours.",
        how_to_reach="Vijayanagar, West Bengaluru.",
        public_transport_guidance="Vijayanagar / Attiguppe Metro + short walk.",
        source_title="BBMP Park Inventory",
    ),
    VerifiedVijayanagarSpec(
        slug="bda-park-chandra-layout",
        title="BDA Park – Chandra Layout",
        short_description=(
            "Chandra Layout neighbourhood park for walking, family recreation, and nature "
            "observation (30–60 minutes)."
        ),
        detailed_description=(
            "Spend 30–60 minutes walking or unwinding with family at BDA Park in Chandra "
            "Layout."
        ),
        locality="Chandra Layout",
        location_name="BDA Park, Chandra Layout, Bengaluru",
        latitude="12.958500",
        longitude="77.528500",
        primary_category="nature",
        secondary_categories=("wellness",),
        interest_tags=("walking", "family-park", "chandra-layout"),
        search_aliases=("Chandra Layout BDA Park",),
        themes=("Nature & Biodiversity", "Fitness & Wellness"),
        attraction_type="Neighbourhood Park",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "PARTNER"),
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Chandra Layout park verified for CRAYZME.",
        safety_information="Visit during open park hours.",
        how_to_reach="Chandra Layout, West Bengaluru.",
        public_transport_guidance="Attiguppe / Vijayanagar Metro + short auto.",
        source_title="BBMP Park Inventory",
    ),
    VerifiedVijayanagarSpec(
        slug="nagarabhavi-kere",
        title="Nagarabhavi Kere - ನಾಗರಬಾವಿ ಕೆರೆ",
        short_description=(
            "Nagarbhavi lake loop for lakeside walks, bird observation, and landscape "
            "photography (45–60 minutes)."
        ),
        detailed_description=(
            "Enjoy a 45–60 minute walk along Nagarabhavi Kere for birdwatching and lakeside "
            "landscape photography."
        ),
        locality="Nagarbhavi",
        location_name="Nagarabhavi Kere, Nagarbhavi, Bengaluru",
        latitude="12.956200",
        longitude="77.507800",
        primary_category="nature",
        secondary_categories=("wildlife", "photography"),
        interest_tags=("lake", "birdwatching", "photography", "nagarbhavi"),
        search_aliases=("Nagarbhavi Lake",),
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
        verification_notes="User-curated Nagarbhavi lake verified for CRAYZME.",
        safety_information="Land-based lakeside paths only; do not enter lake water.",
        how_to_reach="Nagarbhavi, West Bengaluru.",
        public_transport_guidance="BMTC buses to Nagarbhavi.",
        source_title="BBMP / Lake Inventory",
    ),
    VerifiedVijayanagarSpec(
        slug="kommaghatta-lake-park-kengeri",
        title="Kommaghatta Lake Park",
        short_description=(
            "Kengeri-corridor lake park for sunset photography and wetland exploration "
            "(1–2 hours)."
        ),
        detailed_description=(
            "Explore Kommaghatta Lake Park near Kengeri for golden-hour wetland photography "
            "and unhurried lakeside walks."
        ),
        locality="Kommaghatta",
        location_name="Kommaghatta Lake Park, Kengeri, Bengaluru",
        latitude="12.922500",
        longitude="77.479200",
        primary_category="nature",
        secondary_categories=("photography", "wildlife"),
        interest_tags=("wetland", "sunset-photography", "lake-park", "kommaghatta", "kengeri"),
        search_aliases=("Kommaghatta Lake",),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Urban Wetland Lake Park",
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
        verification_notes="User-curated Kommaghatta Lake Park verified for CRAYZME.",
        safety_information="Land-based walking paths only; do not enter lake water.",
        how_to_reach="Kommaghatta, off Kengeri / Mysore Road.",
        public_transport_guidance="Kengeri Metro (Purple Line) + 10 min auto.",
        source_title="BBMP Park Inventory",
    ),
    VerifiedVijayanagarSpec(
        slug="ullala-kere-park",
        title="Ullala Kere Park",
        short_description=(
            "Ullala lakeside park for recreation and morning nature walks (45–90 minutes)."
        ),
        detailed_description=(
            "Enjoy a peaceful 45–90 minute walk along Ullala Kere Park in West Bengaluru."
        ),
        locality="Ullala",
        location_name="Ullala Kere Park, Ullala, Bengaluru",
        latitude="12.948200",
        longitude="77.488500",
        primary_category="nature",
        secondary_categories=("wellness",),
        interest_tags=("lake-park", "nature-walk", "ullala"),
        search_aliases=("Ullala Lake Park",),
        themes=("Nature & Biodiversity",),
        attraction_type="Lakeside Park",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Ullala Kere Park verified for CRAYZME.",
        safety_information="Land-based paths only.",
        how_to_reach="Ullala Main Road, West Bengaluru.",
        public_transport_guidance="Auto/cab from Jnanabharathi / Kengeri.",
        source_title="BBMP Park Inventory",
    ),
    VerifiedVijayanagarSpec(
        slug="nagarbhavi-teachers-layout-park",
        title="Nagarbhavi Teachers Layout Park",
        short_description=(
            "Flower photography, jogging, and family activities in Nagarbhavi Teachers "
            "Layout (30–60 minutes)."
        ),
        detailed_description=(
            "Spend 30–60 minutes jogging, photographing seasonal blooms, and relaxing at "
            "Nagarbhavi Teachers Layout Park."
        ),
        locality="Nagarbhavi",
        location_name="Teachers Layout Park, Nagarbhavi, Bengaluru",
        latitude="12.961500",
        longitude="77.515200",
        primary_category="nature",
        secondary_categories=("photography", "wellness"),
        interest_tags=("flower-photography", "jogging", "family-park", "nagarbhavi"),
        search_aliases=("Teachers Layout Park Nagarbhavi",),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Neighbourhood Park",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "PARTNER"),
        transport_options=("WALK", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Teachers Layout Park verified for CRAYZME.",
        safety_information="Open during morning/evening park hours.",
        how_to_reach="Teachers Layout, Nagarbhavi.",
        public_transport_guidance="BMTC buses to Nagarbhavi.",
        source_title="BBMP Park Inventory",
    ),
    VerifiedVijayanagarSpec(
        slug="suvarna-badavane-park-nagarbhavi",
        title="Suvarna Badavane Park",
        short_description=(
            "Peaceful walks and outdoor mindfulness in Suvarna Badavane, Nagarbhavi (30–45 "
            "minutes)."
        ),
        detailed_description=(
            "Take a quiet 30–45 minute mindfulness walk at Suvarna Badavane Park."
        ),
        locality="Nagarbhavi",
        location_name="Suvarna Badavane Park, Nagarbhavi, Bengaluru",
        latitude="12.963200",
        longitude="77.504500",
        primary_category="wellness",
        secondary_categories=("nature",),
        interest_tags=("mindfulness", "walking", "park", "nagarbhavi"),
        search_aliases=("Suvarna Badavane Park Nagarbhavi",),
        themes=("Fitness & Wellness",),
        attraction_type="Neighbourhood Park",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=45,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("WALK", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Suvarna Badavane Park verified for CRAYZME.",
        safety_information="Visit during daylight park hours.",
        how_to_reach="Suvarna Badavane, Nagarbhavi.",
        public_transport_guidance="Auto/cab from Nagarbhavi Circle.",
        source_title="BBMP Park Inventory",
    ),
    VerifiedVijayanagarSpec(
        slug="nadaprabhu-kempegowda-park-vijayanagar",
        title="Nadaprabhu Kempegowda Park",
        short_description=(
            "Outdoor recreation and neighbourhood exploration in West Bengaluru (30–60 "
            "minutes)."
        ),
        detailed_description=(
            "Enjoy a brisk 30–60 minute outdoor walk and neighbourhood recreation at "
            "Nadaprabhu Kempegowda Park."
        ),
        locality="Vijayanagar",
        location_name="Nadaprabhu Kempegowda Park, West Bengaluru",
        latitude="12.967200",
        longitude="77.530500",
        primary_category="wellness",
        secondary_categories=("nature", "local-exploration"),
        interest_tags=("walking", "recreation", "park", "vijayanagar"),
        search_aliases=("Kempegowda Park Vijayanagar",),
        themes=("Fitness & Wellness",),
        attraction_type="Neighbourhood Park",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("WALK", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated West Bengaluru park verified for CRAYZME.",
        safety_information="Open during standard park hours.",
        how_to_reach="Vijayanagar / RPC Layout area.",
        public_transport_guidance="Vijayanagar Metro + short walk.",
        source_title="BBMP Park Inventory",
    ),
    VerifiedVijayanagarSpec(
        slug="coffee-and-clay-studios-nagarbhavi",
        title="Coffee & Clay Studios",
        short_description=(
            "Nagarbhavi 3rd Block studio for ceramic craftsmanship, pottery classes, and "
            "handmade ceramic exploration."
        ),
        detailed_description=(
            "Discover pottery classes, wheel-throwing, and handmade ceramics at Coffee & Clay "
            "Studios in Nagarbhavi 3rd Block."
        ),
        locality="Nagarbhavi",
        location_name="Coffee & Clay Studios, Nagarbhavi 3rd Block, Bengaluru",
        latitude="12.957800",
        longitude="77.510500",
        primary_category="creative-experiences",
        secondary_categories=("food", "wellness"),
        interest_tags=("pottery", "ceramics", "clay", "nagarbhavi"),
        search_aliases=("Coffee and Clay Nagarbhavi",),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Ceramics & Pottery Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=220000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Nagarbhavi 3rd Block pottery studio verified; confirm slots.",
        safety_information="Confirm introductory workshop availability before visiting.",
        how_to_reach="Nagarbhavi 3rd Block, Bengaluru.",
        public_transport_guidance="BMTC buses to Nagarbhavi BDA Complex.",
        provider_name="Coffee & Clay Studios",
        source_title="Coffee & Clay Studios Nagarbhavi Listing",
    ),
    VerifiedVijayanagarSpec(
        slug="ira-pottery-bharath-nagar",
        title="Ira Pottery",
        short_description=(
            "Bharath Nagar studio for hand-building, clay modelling, and pottery-wheel "
            "techniques."
        ),
        detailed_description=(
            "Try beginner hand-building, clay modelling, and pottery-wheel techniques at Ira "
            "Pottery in Bharath Nagar."
        ),
        locality="Bharath Nagar",
        location_name="Ira Pottery, Bharath Nagar, West Bengaluru",
        latitude="12.981500",
        longitude="77.498500",
        primary_category="creative-experiences",
        secondary_categories=("wellness",),
        interest_tags=("pottery", "hand-building", "clay-modelling", "bharath-nagar"),
        search_aliases=("Ira Pottery Bharath Nagar",),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Pottery Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=70000,
        cost_max_minor=200000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("AUTO_CAB", "BUS", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Bharath Nagar pottery studio verified; 94803 30243.",
        safety_information="Pre-book sessions by phone.",
        how_to_reach="Bharath Nagar, Magadi Main Road / Nagarbhavi.",
        public_transport_guidance="Auto/cab from Nagarbhavi or Magadi Road.",
        booking_instructions="Call 94803 30243 to book a beginner pottery slot.",
        provider_name="Ira Pottery",
        source_title="Ira Pottery Listing (Contact: 94803 30243)",
    ),
    VerifiedVijayanagarSpec(
        slug="ns-kumbar-art-classes-vijayanagar",
        title="N S KUMBAR ART Classes Vijaynagar",
        short_description=(
            "Vinayaka Layout, Vijayanagar studio for sketching, watercolour, mandala art, "
            "canvas painting, paper craft, and resin art."
        ),
        detailed_description=(
            "Explore sketching, cartooning, watercolour, mandala art, canvas painting, paper "
            "craft, and resin art at N S KUMBAR ART Classes in Vijayanagar."
        ),
        locality="Vijayanagar",
        location_name="N S KUMBAR ART Classes, Vinayaka Layout, Vijayanagar, Bengaluru",
        latitude="12.966500",
        longitude="77.529500",
        primary_category="creative-experiences",
        secondary_categories=("culture",),
        interest_tags=(
            "sketching",
            "watercolour",
            "mandala",
            "canvas-painting",
            "resin-art",
            "vijayanagar",
        ),
        search_aliases=("NS Kumbar Art Vijayanagar",),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Multi-Medium Art Academy",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=200000,
        duration_min=60,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Vijayanagar art academy verified; contact 96639 23303.",
        safety_information="Confirm short workshop availability at the Vijayanagar branch.",
        how_to_reach="Vinayaka Layout, Vijayanagar.",
        public_transport_guidance="Vijayanagar / Attiguppe Metro + short auto.",
        booking_instructions="Call 96639 23303 to check short-format workshops.",
        provider_name="N S KUMBAR ART Classes",
        source_title="NS Kumbar Art Listing (Contact: 96639 23303)",
    ),
    VerifiedVijayanagarSpec(
        slug="chithra-art-gallery-vijayanagar",
        title="Chithra art gallery",
        short_description=(
            "Marenahalli Main Road studio for drawing, painting, and creative visual "
            "expression — ideal for beginners and children."
        ),
        detailed_description=(
            "Learn drawing, painting, and foundational visual arts at Chithra Art Gallery on "
            "Marenahalli Main Road, Vijayanagar."
        ),
        locality="Vijayanagar",
        location_name="Chithra Art Gallery, Marenahalli Main Road, Vijayanagar, Bengaluru",
        latitude="12.971200",
        longitude="77.539500",
        primary_category="creative-experiences",
        secondary_categories=("culture",),
        interest_tags=("drawing", "painting", "beginners-art", "kids-art", "vijayanagar"),
        search_aliases=("Chithra Art Vijayanagar",),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Art Studio & Gallery",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=40000,
        cost_max_minor=150000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO"),
        transport_options=("METRO", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Vijayanagar art studio verified; contact 99004 12335.",
        safety_information="Particularly suited for beginners and children.",
        how_to_reach="Marenahalli Main Road, Vijayanagar.",
        public_transport_guidance="Vijayanagar Metro + short walk.",
        booking_instructions="Call 99004 12335 for class and workshop timings.",
        provider_name="Chithra art gallery",
        source_title="Chithra Art Gallery Listing (Contact: 99004 12335)",
    ),
    VerifiedVijayanagarSpec(
        slug="bgs-skating-sports-academy-vijayanagar",
        title="BGS Skating & Sports Academy",
        short_description=(
            "MRCR Layout, Vijayanagar academy for beginner roller skating, balance training, "
            "speed development, and competitive techniques."
        ),
        detailed_description=(
            "Learn roller skating balance, speed, and technique with structured coaching at "
            "BGS Skating & Sports Academy in MRCR Layout, Vijayanagar."
        ),
        locality="Vijayanagar",
        location_name="BGS Skating & Sports Academy, MRCR Layout, Vijayanagar, Bengaluru",
        latitude="12.972500",
        longitude="77.537800",
        primary_category="adventure",
        secondary_categories=("wellness",),
        interest_tags=("roller-skating", "skating", "speed-skating", "vijayanagar"),
        search_aliases=("BGS Skating Vijayanagar",),
        themes=("Sports & Skill Development",),
        attraction_type="Roller-Skating Academy",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=30000,
        cost_max_minor=120000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS"),
        transport_options=("METRO", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Vijayanagar skating academy verified; 90350 35566.",
        safety_information="Helmet, knee pads, and wrist guards required.",
        how_to_reach="MRCR Layout, Vijayanagar.",
        public_transport_guidance="Vijayanagar Metro + 5 min walk.",
        booking_instructions="Call 90350 35566 to confirm batch timings and gear.",
        what_to_carry=("Skates & protective gear (confirm rental)",),
        provider_name="BGS Skating & Sports Academy",
        source_title="BGS Skating Listing (Contact: 90350 35566)",
    ),
    VerifiedVijayanagarSpec(
        slug="krantiveera-sangolli-rayanna-skating-gkw-layout",
        title="Krantiveera Sangolli Rayanna Skating",
        short_description=(
            "Covered GKW Layout skating rink for supervised practice and beginner roller-skating "
            "skill development (1–2 hours)."
        ),
        detailed_description=(
            "Practise beginner roller skating on a covered rink at Krantiveera Sangolli "
            "Rayanna Skating in GKW Layout, Vijayanagar."
        ),
        locality="Vijayanagar",
        location_name="Krantiveera Sangolli Rayanna Skating Rink, GKW Layout, Vijayanagar, Bengaluru",
        latitude="12.969500",
        longitude="77.527500",
        primary_category="adventure",
        secondary_categories=("wellness",),
        interest_tags=("roller-skating", "skating-rink", "gkw-layout", "vijayanagar"),
        search_aliases=("Sangolli Rayanna Skating", "GKW Layout Skating"),
        themes=("Sports & Skill Development",),
        attraction_type="Covered Roller-Skating Rink",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=20000,
        cost_max_minor=80000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated GKW Layout covered skating rink verified for CRAYZME.",
        safety_information="Confirm age eligibility and protective equipment requirements.",
        how_to_reach="GKW Layout, Vijayanagar.",
        public_transport_guidance="Vijayanagar Metro + short auto.",
        what_to_carry=("Skates", "Helmet & pads"),
        provider_name="Krantiveera Sangolli Rayanna Skating",
        source_title="Krantiveera Sangolli Rayanna Skating Info",
    ),
    VerifiedVijayanagarSpec(
        slug="aryan-skaters-vijayanagar",
        title="ARYAN SKATERS VIJAYANAGAR",
        short_description=(
            "Structured roller-skating coaching programmes in Vijayanagar."
        ),
        detailed_description=(
            "Learn roller skating through structured coaching sessions at ARYAN SKATERS "
            "VIJAYANAGAR."
        ),
        locality="Vijayanagar",
        location_name="ARYAN SKATERS, Vijayanagar, Bengaluru",
        latitude="12.970800",
        longitude="77.533500",
        primary_category="adventure",
        secondary_categories=("wellness",),
        interest_tags=("roller-skating", "skating-coaching", "vijayanagar"),
        search_aliases=("Aryan Skaters Vijayanagar",),
        themes=("Sports & Skill Development",),
        attraction_type="Roller-Skating Coaching Academy",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=30000,
        cost_max_minor=100000,
        duration_min=60,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Vijayanagar skating club verified; contact 76762 36262.",
        safety_information="Confirm adult/beginner session eligibility and protective gear.",
        how_to_reach="Vijayanagar, West Bengaluru.",
        public_transport_guidance="Vijayanagar Metro.",
        booking_instructions="Call 76762 36262 to confirm batch timings.",
        provider_name="ARYAN SKATERS VIJAYANAGAR",
        source_title="Aryan Skaters Listing (Contact: 76762 36262)",
    ),
    VerifiedVijayanagarSpec(
        slug="best-club-roller-skating-rr-nagar",
        title="Best Club Roller Skating",
        short_description=(
            "Rajarajeshwari Nagar club for recreational roller skating and advanced coaching."
        ),
        detailed_description=(
            "Practise recreational roller skating or join advanced coaching at Best Club "
            "Roller Skating in Rajarajeshwari Nagar."
        ),
        locality="Rajarajeshwari Nagar",
        location_name="Best Club Roller Skating, Rajarajeshwari Nagar, Bengaluru",
        latitude="12.917500",
        longitude="77.518200",
        primary_category="adventure",
        secondary_categories=("wellness",),
        interest_tags=("roller-skating", "advanced-skating", "rr-nagar"),
        search_aliases=("Best Club Skating RR Nagar",),
        themes=("Sports & Skill Development",),
        attraction_type="Roller-Skating Club",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=30000,
        cost_max_minor=120000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated RR Nagar skating club verified; contact 95905 29133.",
        safety_information="Safety helmet and pads required.",
        how_to_reach="Rajarajeshwari Nagar, Bengaluru.",
        public_transport_guidance="RR Nagar Metro + 10 min auto.",
        booking_instructions="Call 95905 29133 for session schedules.",
        provider_name="Best Club Roller Skating",
        source_title="Best Club Roller Skating Listing (Contact: 95905 29133)",
    ),
    VerifiedVijayanagarSpec(
        slug="bbmp-ground-vijayanagar-5th-main",
        title="BBMP Ground",
        short_description=(
            "Vijayanagar 5th Main public ground for recreational cricket, running, group "
            "fitness, and skating (1–2 hours)."
        ),
        detailed_description=(
            "Join morning runners, recreational cricket groups, or skating practice at BBMP "
            "Ground on Vijayanagar 5th Main."
        ),
        locality="Vijayanagar",
        location_name="BBMP Ground, 5th Main, Vijayanagar, Bengaluru",
        latitude="12.970200",
        longitude="77.534200",
        primary_category="wellness",
        secondary_categories=("adventure", "social-experiences"),
        interest_tags=("cricket", "running", "group-fitness", "skating", "vijayanagar"),
        search_aliases=("Vijayanagar BBMP Ground",),
        themes=("Sports & Skill Development", "Fitness & Wellness"),
        attraction_type="Public Sports Ground",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "SOLO", "FAMILY"),
        transport_options=("METRO", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Vijayanagar 5th Main sports ground verified for CRAYZME.",
        safety_information="Morning/evening public hours.",
        how_to_reach="5th Main, Vijayanagar.",
        public_transport_guidance="Vijayanagar Metro + short walk.",
        source_title="BBMP Sports Ground Inventory",
    ),
    VerifiedVijayanagarSpec(
        slug="maruthi-mandir-kothi-bande-vijayanagar",
        title="Maruthi Mandir – Kothi Bande",
        short_description=(
            "Historic Vijayanagar temple built on Monkey Rock (Kothi Bande), showcasing "
            "neighbourhood heritage (30–60 minutes)."
        ),
        detailed_description=(
            "Discover the local history of Monkey Rock (Kothi Bande) and its transformation "
            "into Vijayanagar's prominent Maruthi Mandir."
        ),
        locality="Vijayanagar",
        location_name="Maruthi Mandir, Kothi Bande, Vijayanagar, Bengaluru",
        latitude="12.963500",
        longitude="77.535500",
        primary_category="heritage",
        secondary_categories=("culture", "local-exploration"),
        interest_tags=("temple", "kothi-bande", "neighbourhood-history", "vijayanagar"),
        search_aliases=("Kothi Bande Maruthi Mandir", "Maruti Mandir Vijayanagar"),
        themes=("Heritage & Spirituality",),
        attraction_type="Historic Neighbourhood Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Vijayanagar heritage temple verified for CRAYZME.",
        safety_information="Observe temple dress and footwear norms.",
        how_to_reach="Maruthi Mandir Circle, Vijayanagar.",
        public_transport_guidance="Vijayanagar / Attiguppe Metro + short walk.",
        best_time_to_visit="7:00 AM – 11:30 AM or 5:30 PM – 8:30 PM",
        source_title="Vijayanagar Heritage & TOI Records",
    ),
    VerifiedVijayanagarSpec(
        slug="lakshmi-narasimhaswamy-temple-vijayanagar",
        title="Lakshmi Narasimhaswamy Temple",
        short_description=(
            "17th-century-renovated Vijayanagar temple showcasing traditional architecture "
            "and community legends (30–60 minutes)."
        ),
        detailed_description=(
            "Visit Lakshmi Narasimhaswamy Temple in West Bengaluru to explore traditional "
            "stone temple architecture and local legends."
        ),
        locality="Vijayanagar",
        location_name="Lakshmi Narasimhaswamy Temple, Vijayanagar, Bengaluru",
        latitude="12.967800",
        longitude="77.533200",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("temple", "17th-century", "architecture", "vijayanagar"),
        search_aliases=("Lakshmi Narasimha Temple Vijayanagar",),
        themes=("Heritage & Spirituality",),
        attraction_type="Historic Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("METRO", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated West Bengaluru historic temple verified for CRAYZME.",
        safety_information="Follow temple etiquette.",
        how_to_reach="Vijayanagar, West Bengaluru.",
        public_transport_guidance="Vijayanagar Metro.",
        source_title="Vijayanagar Local Heritage Guide",
    ),
    VerifiedVijayanagarSpec(
        slug="gali-anjaneya-swamy-temple-mysore-road",
        title="Gali Anjaneya Swamy Temple",
        short_description=(
            "Historic Mysore Road Hanuman temple — one of western Bengaluru's landmark "
            "spiritual sites (30–60 minutes)."
        ),
        detailed_description=(
            "Visit the centuries-old Gali Anjaneya Swamy Temple on Mysore Road to experience "
            "traditional Hanuman worship and western Bengaluru heritage."
        ),
        locality="Nayandahalli",
        location_name="Gali Anjaneya Swamy Temple, Mysore Road, Bengaluru",
        latitude="12.950200",
        longitude="77.541500",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("temple", "hanuman-temple", "mysore-road", "nayandahalli"),
        search_aliases=("Gali Anjaneya Temple Mysore Road",),
        themes=("Heritage & Spirituality",),
        attraction_type="Historic Landmark Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Mysore Road landmark temple verified for CRAYZME.",
        safety_information="Saturdays and Hanuman Jayanti are crowded.",
        how_to_reach="Mysore Road, near Byatarayanapura / Deepanjali Nagar.",
        public_transport_guidance="Deepanjali Nagar Metro (Purple Line) + 5 min walk.",
        source_title="Gali Anjaneya Swamy Temple Info",
    ),
    VerifiedVijayanagarSpec(
        slug="sri-rajarajeshwari-temple-rr-nagar",
        title="Sri Rajarajeshwari Temple",
        short_description=(
            "Rajarajeshwari Nagar temple featuring South Indian architecture and traditional "
            "sculptures (45–90 minutes)."
        ),
        detailed_description=(
            "Explore ornate South Indian temple architecture and sculptures at Sri "
            "Rajarajeshwari Temple in RR Nagar."
        ),
        locality="Rajarajeshwari Nagar",
        location_name="Sri Rajarajeshwari Temple, Rajarajeshwari Nagar, Bengaluru",
        latitude="12.921200",
        longitude="77.521800",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("temple", "south-indian-architecture", "sculptures", "rr-nagar"),
        search_aliases=("Rajarajeshwari Temple RR Nagar",),
        themes=("Heritage & Spirituality",),
        attraction_type="Dravidian Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated RR Nagar temple verified for CRAYZME.",
        safety_information="Observe temple footwear and dress etiquette.",
        how_to_reach="Rajarajeshwari Nagar, off Mysore Road.",
        public_transport_guidance="Rajarajeshwari Nagar Metro + short auto.",
        source_title="Sri Rajarajeshwari Temple Visitor Info",
    ),
    VerifiedVijayanagarSpec(
        slug="kalagrama-mallathahalli",
        title="Kalagrama",
        short_description=(
            "Mallathahalli cultural complex for folk arts, theatre, traditional craftsmanship, "
            "and cultural events."
        ),
        detailed_description=(
            "Attend folk arts festivals, Kannada theatre, and traditional craft showcases at "
            "Kalagrama in Mallathahalli (event-based)."
        ),
        locality="Nagarbhavi",
        location_name="Kalagrama, Mallathahalli, Nagarbhavi, Bengaluru",
        latitude="12.952200",
        longitude="77.501500",
        primary_category="culture",
        secondary_categories=("music-entertainment", "creative-experiences"),
        interest_tags=("folk-arts", "theatre", "traditional-craft", "kalagrama", "nagarbhavi"),
        search_aliases=("Kalagrama Mallathahalli", "Kalagrama Nagarbhavi"),
        themes=("Performing Arts & Literature",),
        attraction_type="Folk Arts & Cultural Complex",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=30000,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated folk arts & theatre campus verified; confirm programme.",
        safety_information="Event-based; confirm current cultural schedules before visiting.",
        how_to_reach="Mallathahalli, near Jnanabharathi / Nagarbhavi.",
        public_transport_guidance="Jnanabharathi Metro + short auto.",
        source_title="Kalagrama Cultural Listings",
    ),
    VerifiedVijayanagarSpec(
        slug="vidya-bharathi-library-vijayanagar",
        title="Vidya Bharathi Library",
        short_description=(
            "Historic 1962 Vijayanagar library for literary discovery, quiet reading, and "
            "exploring unfamiliar subjects."
        ),
        detailed_description=(
            "Step into Vijayanagar's historic Vidya Bharathi Library (dating back to 1962) "
            "for quiet reading and Kannada/English literary discovery."
        ),
        locality="Vijayanagar",
        location_name="Vidya Bharathi Library, Vijayanagar, Bengaluru",
        latitude="12.971000",
        longitude="77.534800",
        primary_category="culture",
        secondary_categories=("local-exploration", "science-learning"),
        interest_tags=("library", "literature", "reading", "kannada-books", "vijayanagar"),
        search_aliases=("Vidya Bharathi Library 1962",),
        themes=("Performing Arts & Literature",),
        attraction_type="Historic Community Library",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER"),
        transport_options=("METRO", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated 1962 Vijayanagar library verified for CRAYZME.",
        safety_information="Confirm visitor reading-room hours and membership rules.",
        how_to_reach="Vijayanagar, West Bengaluru.",
        public_transport_guidance="Vijayanagar Metro + short walk.",
        source_title="Vijayanagar Neighbourhood History",
    ),
    VerifiedVijayanagarSpec(
        slug="karnataka-haridasa-research-centre-vijayanagar",
        title="Karnataka Haridasa Scientific Research Centre – Vijayanagar",
        short_description=(
            "Vijayanagar cultural-research institution exploring the intersection of science, "
            "spirituality, and theatre."
        ),
        detailed_description=(
            "Attend lectures, performances, and programmes exploring science, Haridasa "
            "philosophy, and theatre at Karnataka Haridasa Scientific Research Centre."
        ),
        locality="Vijayanagar",
        location_name="Karnataka Haridasa Scientific Research Centre, Vijayanagar, Bengaluru",
        latitude="12.969800",
        longitude="77.536500",
        primary_category="culture",
        secondary_categories=("science-learning", "music-entertainment"),
        interest_tags=("haridasa", "science-spirituality", "theatre", "research", "vijayanagar"),
        search_aliases=("Haridasa Research Centre Vijayanagar",),
        themes=("Performing Arts & Literature",),
        attraction_type="Cultural & Scientific Research Centre",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=20000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("METRO", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Vijayanagar research centre verified; programme-based.",
        safety_information="Confirm public programme schedule before visiting.",
        how_to_reach="Vijayanagar, Bengaluru.",
        public_transport_guidance="Vijayanagar Metro.",
        source_title="Haridasa Research Centre Info",
    ),
    VerifiedVijayanagarSpec(
        slug="rashtrakavi-kuvempu-rangamandira-rr-nagar",
        title="Rashtrakavi Kuvempu Rangamandira",
        short_description=(
            "West Bengaluru theatre venue for Kannada drama, storytelling, and cultural "
            "performances."
        ),
        detailed_description=(
            "Watch Kannada theatre productions, storytelling nights, and regional cultural "
            "programmes at Rashtrakavi Kuvempu Rangamandira (event-based)."
        ),
        locality="Rajarajeshwari Nagar",
        location_name="Rashtrakavi Kuvempu Rangamandira, Rajarajeshwari Nagar, Bengaluru",
        latitude="12.923500",
        longitude="77.519800",
        primary_category="music-entertainment",
        secondary_categories=("culture",),
        interest_tags=("kannada-theatre", "storytelling", "cultural-shows", "rr-nagar"),
        search_aliases=("Kuvempu Rangamandira",),
        themes=("Performing Arts & Literature",),
        attraction_type="Regional Theatre Auditorium",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=15000,
        cost_max_minor=50000,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Kannada theatre venue verified; check event schedule.",
        safety_information="Event-based; verify show timings before travelling.",
        how_to_reach="Rajarajeshwari Nagar, West Bengaluru.",
        public_transport_guidance="RR Nagar Metro + short auto.",
        source_title="Kuvempu Rangamandira Listings",
    ),
    VerifiedVijayanagarSpec(
        slug="karnataka-chitrakala-parishath",
        title="Karnataka Chitrakala Parishath",
        short_description=(
            "Iconic Bengaluru art complex for art exhibitions, sculpture, traditional "
            "Mysore/folk painting, and craft fairs."
        ),
        detailed_description=(
            "Explore permanent folk-art, leather-puppet, and Mysore painting galleries plus "
            "rotating exhibitions at Karnataka Chitrakala Parishath."
        ),
        locality="High Grounds",
        location_name="Karnataka Chitrakala Parishath, Kumara Krupa Road, Bengaluru",
        latitude="12.989200",
        longitude="77.581800",
        primary_category="culture",
        secondary_categories=("creative-experiences", "heritage"),
        interest_tags=("art-exhibitions", "sculpture", "folk-arts", "mysore-painting"),
        search_aliases=("Chitrakala Parishath", "CKP Bangalore"),
        themes=("Performing Arts & Literature", "Creative Arts & Craftsmanship"),
        attraction_type="Visual Arts Complex & Museum",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=10000,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Bengaluru visual arts complex verified for CRAYZME.",
        safety_information="Check exhibition hall hours (typically 10 AM – 6 PM).",
        how_to_reach="Kumara Krupa Road, near Shivananda Circle.",
        public_transport_guidance="Mantri Square / Vidhana Soudha Metro + 10 min auto.",
        source_title="Karnataka Chitrakala Parishath Info",
    ),
    VerifiedVijayanagarSpec(
        slug="dodda-alada-mara-big-banyan-tree",
        title="Dodda Alada Mara – Big Banyan Tree",
        short_description=(
            "Centuries-old 3-acre banyan tree off Mysore Road for aerial-root exploration, "
            "botanical wonder, and nature photography (1–2 hours)."
        ),
        detailed_description=(
            "Walk beneath the sprawling canopy and aerial prop roots of Dodda Alada Mara "
            "(Big Banyan Tree) in Ramohalli off Mysore Road."
        ),
        locality="Kengeri",
        location_name="Dodda Alada Mara (Big Banyan Tree), Ramohalli, Kengeri, Bengaluru",
        latitude="12.909200",
        longitude="77.395200",
        primary_category="nature",
        secondary_categories=("heritage", "photography"),
        interest_tags=("banyan-tree", "botanical", "aerial-roots", "photography", "mysore-road"),
        search_aliases=("Big Banyan Tree Bangalore", "Ramohalli Banyan Tree"),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Heritage Botanical Landmark",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "PARTNER", "FRIENDS", "SOLO"),
        transport_options=("CAR", "BIKE", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Mysore Road botanical landmark verified for CRAYZME.",
        safety_information="Keep food secured from resident monkeys.",
        how_to_reach="Ramohalli, off Mysore Road past Kengeri.",
        public_transport_guidance="Kengeri Metro + BMTC feeder bus / auto.",
        best_time_to_visit="7:00 AM – 10:30 AM or 4:00 PM – 6:00 PM",
        source_title="Dodda Alada Mara Visitor Info",
    ),
    VerifiedVijayanagarSpec(
        slug="manchanabele-reservoir",
        title="Manchanabele Reservoir",
        short_description=(
            "Scenic reservoir near Savandurga for countryside photography and landscape views "
            "from permitted locations (2–4 hours)."
        ),
        detailed_description=(
            "Take a scenic drive past Dodda Alada Mara to Manchanabele Reservoir for "
            "countryside and reservoir photography from permitted shore viewpoints."
        ),
        locality="Manchanabele",
        location_name="Manchanabele Reservoir, Magadi Road Corridor",
        latitude="12.874500",
        longitude="77.334200",
        primary_category="nature",
        secondary_categories=("photography", "local-exploration"),
        interest_tags=("reservoir", "countryside-photography", "scenic-drive", "manchanabele"),
        search_aliases=("Manchanabele Dam",),
        themes=("Adventure & Weekend Outings", "Photography"),
        attraction_type="Countryside Reservoir Viewpoint",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=120,
        duration_max=240,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "PARTNER", "SOLO", "FAMILY"),
        transport_options=("CAR", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated weekend scenic reservoir verified; land-based only.",
        safety_information=(
            "Do not enter the reservoir water or assume water sports are permitted; observe "
            "from permitted viewpoints only."
        ),
        how_to_reach="Off Mysore Road / Magadi Road via Big Banyan Tree.",
        public_transport_guidance="Best accessed by car or two-wheeler.",
        best_time_to_visit="6:30 AM – 9:30 AM or 4:30 PM – 6:00 PM",
        source_title="Manchanabele Reservoir Visitor Info",
    ),
)

_PROMOTE_SLUGS: tuple[str, ...] = (
    "channapatna-toys-toy-making-craft-visit-artisan-workshop-shop-exploration-43",
    "savandurga",
    "wonderla-bengaluru-13",
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in VIJAYANAGAR_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified Vijayanagar/West Bengaluru experience provider.",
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
        exp.verification_scope = "Curated Vijayanagar & Chandra Layout verified expansion"
        exp.publication_decision_reason = "Verified Vijayanagar/West Bengaluru expansion."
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
                    evidence_references=[],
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
            existing.publication_decision_reason = "Verified Mysore Road weekend expansion."
            updated += 1

    db.commit()
    return {"created": created, "updated": updated, "total_specs": len(VIJAYANAGAR_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("Vijayanagar seed result:", res)
    engine.dispose()
