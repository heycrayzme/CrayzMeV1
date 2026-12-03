"""Idempotent seeder for verified Koramangala & Indiranagar experiences (~5–10 km)."""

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
class VerifiedKoraIndiraSpec:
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


KORA_INDIRA_SPECS: tuple[VerifiedKoraIndiraSpec, ...] = (
    VerifiedKoraIndiraSpec(
        slug="splashit-koramangala",
        title="Splashit",
        short_description=(
            "Unconventional Koramangala art studio for UV neon splatter painting (₹1,200), "
            "acrylic pour (₹900), teddy bear painting (₹999), rug tufting (₹2,300), slime "
            "(₹800), and mosaic art (₹1,200)."
        ),
        detailed_description=(
            "Experiment with UV neon splatter painting, acrylic pour art, teddy bear painting, "
            "rug tufting, slime making, and mosaic art in 45–90 minute sessions at Splashit in "
            "Koramangala."
        ),
        locality="Koramangala",
        location_name="Splashit, Koramangala, Bengaluru",
        latitude="12.934500",
        longitude="77.624200",
        primary_category="creative-experiences",
        secondary_categories=("social-experiences",),
        interest_tags=(
            "neon-splatter",
            "rug-tufting",
            "acrylic-pour",
            "mosaic-art",
            "teddy-bear-painting",
            "slime",
        ),
        search_aliases=("Splashit Bangalore", "Neon Paint Koramangala", "Tufting Koramangala"),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="UV Neon & Unconventional Art Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=80000,
        cost_max_minor=230000,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Koramangala UV art & tufting studio verified; 86453 28145.",
        safety_information="Protective ponchos/suits provided for splatter painting.",
        how_to_reach="Koramangala, Bengaluru.",
        public_transport_guidance="BMTC buses to Koramangala + short walk.",
        booking_instructions="Book via splashit.co.in/bangalore or call 86453 28145.",
        provider_name="Splashit",
        provider_website="https://www.splashit.co.in/bangalore",
        source_title="Splashit Official Website (Contact: 86453 28145)",
        source_url="https://www.splashit.co.in/bangalore",
    ),
    VerifiedKoraIndiraSpec(
        slug="go-rug-yourself-koramangala",
        title="Go Rug Yourself",
        short_description=(
            "Design and tuft your own personalised rug using tufting guns in Koramangala "
            "(listed from ₹2,499)."
        ),
        detailed_description=(
            "Learn rug tufting fundamentals and craft a custom-designed rug from scratch at "
            "Go Rug Yourself in Koramangala."
        ),
        locality="Koramangala",
        location_name="Go Rug Yourself, Koramangala, Bengaluru",
        latitude="12.935500",
        longitude="77.621500",
        primary_category="creative-experiences",
        secondary_categories=("social-experiences",),
        interest_tags=("rug-tufting", "tufting", "textile-craft", "koramangala"),
        search_aliases=("Go Rug Yourself Tufting", "Tufting Workshop Koramangala"),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Rug Tufting Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=249900,
        cost_max_minor=450000,
        duration_min=120,
        duration_max=240,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Koramangala rug-tufting studio verified (from ₹2,499).",
        safety_information="Instructor briefing provided before operating tufting guns.",
        how_to_reach="Koramangala, Bengaluru.",
        public_transport_guidance="Auto/cab from Koramangala BDA Complex.",
        provider_name="Go Rug Yourself",
        source_title="Bengaluru2Go — Go Rug Yourself",
    ),
    VerifiedKoraIndiraSpec(
        slug="bistro-claytopia-koramangala",
        title="Bistro Claytopia",
        short_description=(
            "Koramangala 3rd Block café & craft studio for ceramic painting, pottery wheel "
            "(from ₹799), and knitting (from ₹499)."
        ),
        detailed_description=(
            "Spend a relaxed afternoon in Koramangala 3rd Block painting ceramic pieces, "
            "learning pottery-wheel techniques, or knitting at Bistro Claytopia."
        ),
        locality="Koramangala",
        location_name="Bistro Claytopia, Koramangala 3rd Block, Bengaluru",
        latitude="12.928800",
        longitude="77.628500",
        primary_category="creative-experiences",
        secondary_categories=("food", "social-experiences"),
        interest_tags=("ceramic-painting", "pottery", "knitting", "art-cafe", "koramangala"),
        search_aliases=("Claytopia Koramangala",),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Pottery, Painting & Knitting Café",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=49900,
        cost_max_minor=150000,
        duration_min=60,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Koramangala 3rd Block art café verified; 95387 06203.",
        safety_information="Glazed ceramics require kiln firing pickup later.",
        how_to_reach="Koramangala 3rd Block, Bengaluru.",
        public_transport_guidance="BMTC buses to Koramangala BDA / 3rd Block.",
        booking_instructions="Check bistroclaytopia.com or call 95387 06203.",
        provider_name="Bistro Claytopia",
        provider_website="https://www.bistroclaytopia.com",
        source_title="Bistro Claytopia Official Website (Contact: 95387 06203)",
        source_url="https://www.bistroclaytopia.com",
    ),
    VerifiedKoraIndiraSpec(
        slug="mudkart-living-koramangala",
        title="Mudkart Living - Filler Slab",
        short_description=(
            "Koramangala 6th Block studio for traditional terracotta craftsmanship, pottery "
            "workshops, and sustainable clay-based products."
        ),
        detailed_description=(
            "Discover traditional terracotta craftsmanship, pottery workshops, and sustainable "
            "clay architecture at Mudkart Living - Filler Slab in Koramangala 6th Block."
        ),
        locality="Koramangala",
        location_name="Mudkart Living - Filler Slab, Koramangala 6th Block, Bengaluru",
        latitude="12.938200",
        longitude="77.625800",
        primary_category="creative-experiences",
        secondary_categories=("culture", "local-exploration"),
        interest_tags=("terracotta", "pottery", "sustainable-clay", "koramangala"),
        search_aliases=("Mudkart Living", "Filler Slab Koramangala"),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Terracotta & Sustainable Clay Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=60000,
        cost_max_minor=200000,
        duration_min=90,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Koramangala 6th Block terracotta studio verified; 90352 90917.",
        safety_information="Confirm workshop dates before visiting.",
        how_to_reach="Koramangala 6th Block, Bengaluru.",
        public_transport_guidance="BMTC buses to Koramangala 6th Block.",
        booking_instructions="Call 90352 90917 to confirm upcoming terracotta sessions.",
        provider_name="Mudkart Living - Filler Slab",
        source_title="Mudkart Living Listing (Contact: 90352 90917)",
    ),
    VerifiedKoraIndiraSpec(
        slug="brik-oven-workshops-koramangala",
        title="Brik Oven — Craft & Culinary Workshops",
        short_description=(
            "Scheduled Koramangala workshops including Japanese Ikebana flower arrangement "
            "(₹999), Sumi-e painting (₹999), moss gardens (₹999), scented candles (₹999), "
            "mushroom lamps (₹899), and Tiramisu making."
        ),
        detailed_description=(
            "Join recurring weekend craft and culinary workshops hosted at Brik Oven "
            "Koramangala — spanning Japanese Ikebana, Sumi-e ink painting, moss gardens, "
            "scented candle making, decorative mushroom lamps, and Tiramisu making."
        ),
        locality="Koramangala",
        location_name="Brik Oven, Koramangala 4th Block, Bengaluru",
        latitude="12.934800",
        longitude="77.626800",
        primary_category="creative-experiences",
        secondary_categories=("food", "social-experiences"),
        interest_tags=(
            "ikebana",
            "sumi-e",
            "moss-garden",
            "candle-making",
            "mushroom-lamp",
            "tiramisu-making",
        ),
        search_aliases=("Brik Oven Workshops", "Ikebana Koramangala", "Sumi-e Koramangala"),
        themes=("Creative Arts & Craftsmanship", "Culinary & Coffee Exploration"),
        attraction_type="Scheduled Café Craft & Culinary Workshops",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=89900,
        cost_max_minor=150000,
        duration_min=90,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated recurring workshop calendar at Brik Oven verified.",
        safety_information="Event-based workshops; confirm current calendar & tickets.",
        how_to_reach="Koramangala 4th Block, Bengaluru.",
        public_transport_guidance="BMTC buses to Koramangala Sony World / 4th Block.",
        booking_instructions="Check bengaluru2go.in/area/koramangala/workshop for dates.",
        provider_name="Brik Oven",
        source_title="Bengaluru2Go Koramangala Workshop Calendar",
        source_url="https://bengaluru2go.in/area/koramangala/workshop",
    ),
    VerifiedKoraIndiraSpec(
        slug="cafe-de-verde-workshops-koramangala",
        title="Cafe De Verde — Painting & Creative Workshops",
        short_description=(
            "Scheduled Koramangala workshops including Japanese Kintsugi-inspired art (₹799), "
            "terrarium making (₹999), perfume creation (₹899), Pichwai painting (₹599), "
            "miniature clay sculpting (₹799), and shell mirrors (₹899)."
        ),
        detailed_description=(
            "Attend recurring creative workshops hosted at Cafe De Verde in Koramangala — "
            "including Kintsugi-inspired ceramic repair, terrarium making, perfume blending, "
            "Pichwai painting, miniature clay sculpting, and decorative shell mirrors."
        ),
        locality="Koramangala",
        location_name="Cafe De Verde, Koramangala, Bengaluru",
        latitude="12.936500",
        longitude="77.624500",
        primary_category="creative-experiences",
        secondary_categories=("social-experiences", "culture"),
        interest_tags=(
            "kintsugi",
            "terrarium",
            "perfume-creation",
            "pichwai-painting",
            "miniature-clay",
            "shell-mirror",
        ),
        search_aliases=("Cafe De Verde Workshops", "Kintsugi Koramangala", "Terrarium Koramangala"),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Scheduled Café Craft Workshops",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=59900,
        cost_max_minor=120000,
        duration_min=90,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated recurring workshop calendar at Cafe De Verde verified.",
        safety_information="Event-based workshops; verify current dates and tickets.",
        how_to_reach="Koramangala, Bengaluru.",
        public_transport_guidance="Auto/cab from Koramangala 4th/5th Block.",
        booking_instructions="Check bengaluru2go.in/area/koramangala/workshop for dates.",
        provider_name="Cafe De Verde",
        source_title="Bengaluru2Go Koramangala Workshop Calendar",
        source_url="https://bengaluru2go.in/area/koramangala/workshop",
    ),
    VerifiedKoraIndiraSpec(
        slug="koramangala-social-workshops",
        title="Koramangala SOCIAL — Group Art & Social Workshops",
        short_description=(
            "Scheduled Koramangala group art experiences including resin mirror decoration "
            "(₹1,499+) and blindfold art experiences (₹2,799+)."
        ),
        detailed_description=(
            "Join social group art sessions at Koramangala SOCIAL featuring resin mirror "
            "decoration and blindfold painting experiences."
        ),
        locality="Koramangala",
        location_name="Koramangala SOCIAL, 7th Block, Koramangala, Bengaluru",
        latitude="12.935800",
        longitude="77.613800",
        primary_category="creative-experiences",
        secondary_categories=("social-experiences",),
        interest_tags=("resin-mirror", "blindfold-art", "group-art", "koramangala"),
        search_aliases=("Koramangala Social Art", "Blindfold Art Koramangala"),
        themes=("Creative Arts & Craftsmanship", "Social & Community Discovery"),
        attraction_type="Scheduled Social Art Workshops",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=149900,
        cost_max_minor=299900,
        duration_min=90,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "PARTNER", "SOLO"),
        transport_options=("BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Koramangala SOCIAL workshop formats verified.",
        safety_information="Event-based sessions; confirm dates & tickets.",
        how_to_reach="Koramangala 7th Block (80 Feet Road).",
        public_transport_guidance="BMTC buses to Koramangala Water Tank / Forum.",
        booking_instructions="Check bengaluru2go.in/area/koramangala/workshop for dates.",
        provider_name="Koramangala SOCIAL",
        source_title="Bengaluru2Go Koramangala Workshop Calendar",
        source_url="https://bengaluru2go.in/area/koramangala/workshop",
    ),
    VerifiedKoraIndiraSpec(
        slug="escape-room-koramangala-mystery-junkies",
        title="ESCAPE ROOM Koramangala (Previously Mystery junkies)",
        short_description=(
            "Koramangala 5th Block escape room with puzzle challenges, logical reasoning, "
            "teamwork, and themed mystery adventures."
        ),
        detailed_description=(
            "Test teamwork and logical reasoning across themed 60-minute escape room missions "
            "at ESCAPE ROOM Koramangala (5th Block)."
        ),
        locality="Koramangala",
        location_name="ESCAPE ROOM Koramangala, 5th Block, Koramangala, Bengaluru",
        latitude="12.934200",
        longitude="77.619200",
        primary_category="social-experiences",
        secondary_categories=("adventure",),
        interest_tags=("escape-room", "mystery", "puzzles", "teamwork", "koramangala"),
        search_aliases=("Mystery Junkies Koramangala",),
        themes=("Social & Intellectual Gaming",),
        attraction_type="Themed Escape Room",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=60000,
        cost_max_minor=120000,
        duration_min=60,
        duration_max=75,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "FAMILY", "PARTNER"),
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Koramangala 5th Block escape room verified; 76763 72273.",
        safety_information="Arrive 15 minutes early for game briefing.",
        how_to_reach="Koramangala 5th Block, Bengaluru.",
        public_transport_guidance="BMTC buses to Koramangala 5th Block / Jyoti Nivas.",
        booking_instructions="Call 76763 72273 to reserve a mystery room.",
        provider_name="ESCAPE ROOM Koramangala",
        source_title="ESCAPE ROOM Koramangala Listing (Contact: 76763 72273)",
    ),
    VerifiedKoraIndiraSpec(
        slug="our-theatre-collective-koramangala",
        title="Our Theatre Collective | Our Theatre Studio",
        short_description=(
            "Koramangala 4th Block theatre studio for acting, theatre production, expressive "
            "movement, storytelling, and stage performance workshops."
        ),
        detailed_description=(
            "Learn acting, expressive movement, storytelling, and stage performance through "
            "structured workshops at Our Theatre Collective in Koramangala 4th Block."
        ),
        locality="Koramangala",
        location_name="Our Theatre Studio, Koramangala 4th Block, Bengaluru",
        latitude="12.933200",
        longitude="77.628800",
        primary_category="music-entertainment",
        secondary_categories=("culture", "creative-experiences"),
        interest_tags=("acting", "theatre-production", "storytelling", "stagecraft", "koramangala"),
        search_aliases=("Our Theatre Studio Koramangala",),
        themes=("Music & Performing Arts",),
        attraction_type="Acting & Theatre Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=250000,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Koramangala theatre studio verified; contact 98865 08191.",
        safety_information="Confirm batch schedules and workshop levels in advance.",
        how_to_reach="Koramangala 4th Block, Bengaluru.",
        public_transport_guidance="BMTC buses to Koramangala BDA / 4th Block.",
        booking_instructions="Call 98865 08191 to join an acting or theatre workshop.",
        provider_name="Our Theatre Collective",
        source_title="Our Theatre Collective Listing (Contact: 98865 08191)",
    ),
    VerifiedKoraIndiraSpec(
        slug="indian-heritage-academy-koramangala",
        title="Indian Heritage Academy",
        short_description=(
            "Koramangala 6th Block cultural centre for Bharatanatyam, Kathak, Kuchipudi, "
            "Odissi, traditional music, and documentary screenings."
        ),
        detailed_description=(
            "Experience classical Indian dance (Bharatanatyam, Kathak, Kuchipudi, Odissi), "
            "traditional music, documentary screenings, and cultural discussions at Indian "
            "Heritage Academy in Koramangala 6th Block."
        ),
        locality="Koramangala",
        location_name="Indian Heritage Academy, Koramangala 6th Block, Bengaluru",
        latitude="12.938800",
        longitude="77.623800",
        primary_category="culture",
        secondary_categories=("music-entertainment", "heritage"),
        interest_tags=("bharatanatyam", "kathak", "odissi", "classical-music", "koramangala"),
        search_aliases=("Indian Heritage Academy Koramangala",),
        themes=("Music & Performing Arts",),
        attraction_type="Classical Dance & Cultural Academy",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=20000,
        cost_max_minor=150000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Koramangala cultural academy verified; 93412 59392.",
        safety_information="Programme dependent; check current event or class calendar.",
        how_to_reach="Koramangala 6th Block, Bengaluru.",
        public_transport_guidance="BMTC buses to Koramangala 6th Block.",
        booking_instructions="Call 93412 59392 for upcoming events and classes.",
        provider_name="Indian Heritage Academy",
        source_title="Indian Heritage Academy Listing (Contact: 93412 59392)",
    ),
    VerifiedKoraIndiraSpec(
        slug="dialogues-cafe-koramangala",
        title="Dialogues Cafe",
        short_description=(
            "Koramangala social hub for creative community gatherings, collaborative art, "
            "conversations, and self-expression workshops."
        ),
        detailed_description=(
            "Join creative community meetups, collaborative art tables, book/poetry circles, "
            "and self-expression workshops at Dialogues Cafe in Koramangala."
        ),
        locality="Koramangala",
        location_name="Dialogues Cafe, Koramangala 4th Block, Bengaluru",
        latitude="12.933800",
        longitude="77.626500",
        primary_category="social-experiences",
        secondary_categories=("creative-experiences", "food"),
        interest_tags=("community-gatherings", "collaborative-art", "conversations", "koramangala"),
        search_aliases=("Dialogues Koramangala",),
        themes=("Social & Community Discovery",),
        attraction_type="Community & Creative Space Café",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=25000,
        cost_max_minor=80000,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FRIENDS", "PARTNER"),
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Koramangala social gathering café verified; event-based.",
        safety_information="Check upcoming community event schedules.",
        how_to_reach="Koramangala 4th Block, Bengaluru.",
        public_transport_guidance="BMTC buses to Koramangala 4th Block.",
        provider_name="Dialogues Cafe",
        source_title="LBB / Bengaluru2Go — Dialogues Cafe",
    ),
    VerifiedKoraIndiraSpec(
        slug="mudcast-pottery-studio-domlur",
        title="Mudcast Pottery Studio",
        short_description=(
            "Domlur / Indiranagar studio for wheel pottery, clay hand-building, and decorative "
            "ceramics (₹1,850 for 2-hr beginner workshop; ₹7,000 for 3-session course)."
        ),
        detailed_description=(
            "Learn wheel pottery, clay hand-building, and decorative ceramic techniques at "
            "Mudcast Pottery Studio in Domlur (Indiranagar)."
        ),
        locality="Domlur",
        location_name="Mudcast Pottery Studio, Domlur, Indiranagar, Bengaluru",
        latitude="12.961200",
        longitude="77.638800",
        primary_category="creative-experiences",
        secondary_categories=("wellness",),
        interest_tags=("pottery", "wheel-pottery", "hand-building", "ceramics", "domlur"),
        search_aliases=("Mudcast Pottery", "Mudcast Domlur"),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Pottery & Ceramics Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=185000,
        cost_max_minor=700000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Domlur pottery studio verified; contact 90197 58674.",
        safety_information="Pre-booking required for 2-hour workshops or courses.",
        how_to_reach="Domlur, near Indiranagar.",
        public_transport_guidance="Indiranagar Metro (Purple Line) + 10 min auto.",
        booking_instructions="Book via mudcastpottery.com or call 90197 58674.",
        provider_name="Mudcast Pottery Studio",
        provider_website="https://mudcastpottery.com",
        source_title="Mudcast Pottery Official Website (Contact: 90197 58674)",
        source_url="https://mudcastpottery.com",
    ),
    VerifiedKoraIndiraSpec(
        slug="mayas-pottery-jeevan-bima-nagar",
        title="Maya's Pottery",
        short_description=(
            "Jeevan Bima Nagar studio for beginner pottery, ceramic tableware, couples' "
            "pottery sessions, and children's workshops."
        ),
        detailed_description=(
            "Try beginner pottery, craft ceramic tableware, or book couples' and kids' clay "
            "workshops at Maya's Pottery in Jeevan Bima Nagar."
        ),
        locality="Jeevan Bima Nagar",
        location_name="Maya's Pottery, Jeevan Bima Nagar, Indiranagar, Bengaluru",
        latitude="12.967500",
        longitude="77.652500",
        primary_category="creative-experiences",
        secondary_categories=("wellness", "social-experiences"),
        interest_tags=("pottery", "tableware", "couples-pottery", "kids-workshops", "jb-nagar"),
        search_aliases=("Mayas Pottery Indiranagar",),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Pottery Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=220000,
        duration_min=60,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated JB Nagar pottery studio verified; contact 73384 10009.",
        safety_information="Prior appointment required.",
        how_to_reach="Jeevan Bima Nagar, off Indiranagar 80 Feet Road.",
        public_transport_guidance="Swami Vivekananda Road / Indiranagar Metro + short auto.",
        booking_instructions="Call 73384 10009 to schedule a session.",
        provider_name="Maya's Pottery",
        source_title="Maya's Pottery Listing (Contact: 73384 10009)",
    ),
    VerifiedKoraIndiraSpec(
        slug="studio-ayra-indiranagar",
        title="Studio Ayra",
        short_description=(
            "Indiranagar ceramic studio for hand-building, wheel pottery, and independent "
            "ceramic craftsmanship."
        ),
        detailed_description=(
            "Practise hand-building and wheel pottery in an independent ceramic studio at "
            "Studio Ayra in Indiranagar."
        ),
        locality="Indiranagar",
        location_name="Studio Ayra, Indiranagar, Bengaluru",
        latitude="12.976200",
        longitude="77.641500",
        primary_category="creative-experiences",
        secondary_categories=("wellness",),
        interest_tags=("pottery", "hand-building", "ceramics", "indiranagar"),
        search_aliases=("Studio Ayra Indiranagar",),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Independent Ceramic Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=90000,
        cost_max_minor=250000,
        duration_min=90,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Indiranagar ceramic studio verified; contact 96276 81289.",
        safety_information="Confirm workshop or studio slot in advance.",
        how_to_reach="Indiranagar, Bengaluru.",
        public_transport_guidance="Indiranagar Metro (Purple Line).",
        booking_instructions="Call 96276 81289 to book a ceramic session.",
        provider_name="Studio Ayra",
        source_title="Studio Ayra Listing (Contact: 96276 81289)",
    ),
    VerifiedKoraIndiraSpec(
        slug="kumhaaran-stories-domlur",
        title="Kumhaaran Stories",
        short_description=(
            "Small-group pottery workshops, clay modelling, and functional ceramic artwork near "
            "Domlur Flyover."
        ),
        detailed_description=(
            "Join intimate small-group pottery workshops, clay modelling, and functional "
            "ceramic making at Kumhaaran Stories near Domlur Flyover."
        ),
        locality="Domlur",
        location_name="Kumhaaran Stories, Near Domlur Flyover, Bengaluru",
        latitude="12.961800",
        longitude="77.636500",
        primary_category="creative-experiences",
        secondary_categories=("social-experiences",),
        interest_tags=("pottery", "small-group", "clay-modelling", "ceramics", "domlur"),
        search_aliases=("Kumhaaran Stories Domlur",),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Small-Group Pottery Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=90000,
        cost_max_minor=250000,
        duration_min=90,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Domlur pottery studio verified; contact 98717 51541.",
        safety_information="Small-group batches; pre-registration required.",
        how_to_reach="Near Domlur Flyover, Inner Ring Road.",
        public_transport_guidance="Indiranagar Metro + 10 min auto.",
        booking_instructions="Call 98717 51541 to reserve a small-group workshop.",
        provider_name="Kumhaaran Stories",
        source_title="Kumhaaran Stories Listing (Contact: 98717 51541)",
    ),
    VerifiedKoraIndiraSpec(
        slug="a-ware-studio-indiranagar",
        title="A Ware Studio & Community space",
        short_description=(
            "Indiranagar community studio for beginner-to-advanced pottery courses and "
            "sustainable ceramics."
        ),
        detailed_description=(
            "Take beginner-to-advanced pottery courses and practise sustainable ceramics in "
            "a welcoming community studio at A Ware Studio & Community space."
        ),
        locality="Indiranagar",
        location_name="A Ware Studio & Community Space, Indiranagar, Bengaluru",
        latitude="12.974200",
        longitude="77.643500",
        primary_category="creative-experiences",
        secondary_categories=("social-experiences", "wellness"),
        interest_tags=("pottery-courses", "sustainable-ceramics", "community", "indiranagar"),
        search_aliases=("A Ware Studio Indiranagar",),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Community Ceramics Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=90000,
        cost_max_minor=300000,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Indiranagar community studio verified; 97429 75815.",
        safety_information="Confirm open studio or course schedules.",
        how_to_reach="Indiranagar, Bengaluru.",
        public_transport_guidance="Indiranagar Metro (Purple Line).",
        booking_instructions="Call 97429 75815 for course and workshop schedules.",
        provider_name="A Ware Studio & Community space",
        source_title="A Ware Studio Listing (Contact: 97429 75815)",
    ),
    VerifiedKoraIndiraSpec(
        slug="goak-ceramics-indiranagar",
        title="GOAK Ceramics",
        short_description=(
            "Indiranagar studio exploring ceramic glazing, wheel throwing, clay sculpting, "
            "and the science behind ceramics."
        ),
        detailed_description=(
            "Dive into ceramic glazing chemistry, wheel throwing, and clay sculpting at GOAK "
            "Ceramics in Indiranagar."
        ),
        locality="Indiranagar",
        location_name="GOAK Ceramics, Indiranagar, Bengaluru",
        latitude="12.972800",
        longitude="77.640200",
        primary_category="creative-experiences",
        secondary_categories=("science-learning",),
        interest_tags=("ceramics", "glazing", "wheel-throwing", "sculpting", "indiranagar"),
        search_aliases=("GOAK Ceramics Indiranagar",),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Ceramics & Glazing Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=100000,
        cost_max_minor=300000,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Indiranagar ceramics studio verified; 77384 30854.",
        safety_information="Follow glazing material safety rules.",
        how_to_reach="Indiranagar, Bengaluru.",
        public_transport_guidance="Indiranagar Metro (Purple Line).",
        booking_instructions="Call 77384 30854 to book a workshop.",
        provider_name="GOAK Ceramics",
        source_title="GOAK Ceramics Listing (Contact: 77384 30854)",
    ),
    VerifiedKoraIndiraSpec(
        slug="flux-12th-main-indiranagar",
        title="FLUX",
        short_description=(
            "12th Main, Indiranagar multidisciplinary space for contemporary dance, aerial "
            "yoga, expressive movement, creative writing, photography, filmmaking, and theatre."
        ),
        detailed_description=(
            "Explore contemporary dance, aerial yoga, acrobatics, creative writing, "
            "photography, digital filmmaking, and theatre at FLUX on 12th Main, Indiranagar."
        ),
        locality="Indiranagar",
        location_name="FLUX, 12th Main, HAL 2nd Stage, Indiranagar, Bengaluru",
        latitude="12.971500",
        longitude="77.638200",
        primary_category="music-entertainment",
        secondary_categories=("wellness", "creative-experiences"),
        interest_tags=(
            "contemporary-dance",
            "aerial-yoga",
            "filmmaking",
            "creative-writing",
            "theatre",
            "acrobatics",
        ),
        search_aliases=("FLUX Indiranagar", "12th Main Indiranagar Dance"),
        themes=("Music & Performing Arts", "Dance, Fitness & Wellness"),
        attraction_type="Multidisciplinary Arts & Movement Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=200000,
        duration_min=60,
        duration_max=150,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated 12th Main Indiranagar arts hub verified; 96065 55607.",
        safety_information="Confirm introductory sessions, attire, and age requirements.",
        how_to_reach="12th Main, HAL 2nd Stage, Indiranagar.",
        public_transport_guidance="Indiranagar Metro (Purple Line) + 8 min walk.",
        booking_instructions="Call 96065 55607 to confirm drop-in or workshop slots.",
        provider_name="FLUX",
        source_title="FLUX Indiranagar Listing (Contact: 96065 55607)",
    ),
    VerifiedKoraIndiraSpec(
        slug="yours-truly-theatre-indiranagar",
        title="Yours Truly Theatre",
        short_description=(
            "Indiranagar theatre group offering improvisational acting, spontaneous "
            "storytelling, interactive theatre, comedy, and playback theatre workshops."
        ),
        detailed_description=(
            "Join improv acting, playback theatre, interactive storytelling, and comedy "
            "workshops with Yours Truly Theatre in Indiranagar."
        ),
        locality="Indiranagar",
        location_name="Yours Truly Theatre, Indiranagar, Bengaluru",
        latitude="12.975200",
        longitude="77.640800",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences", "culture"),
        interest_tags=("improv", "playback-theatre", "acting", "storytelling", "indiranagar"),
        search_aliases=("Yours Truly Improv", "Playback Theatre Bangalore"),
        themes=("Music & Performing Arts",),
        attraction_type="Improv & Interactive Theatre Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=40000,
        cost_max_minor=150000,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Indiranagar improv theatre verified; 81233 53093.",
        safety_information="Check workshop/show dates in advance.",
        how_to_reach="Indiranagar, Bengaluru.",
        public_transport_guidance="Indiranagar Metro (Purple Line).",
        booking_instructions="Call 81233 53093 for upcoming improv and playback theatre sessions.",
        provider_name="Yours Truly Theatre",
        source_title="Yours Truly Theatre Listing (Contact: 81233 53093)",
    ),
    VerifiedKoraIndiraSpec(
        slug="lahe-lahe-santhe-indiranagar",
        title="Lahe Lahe Santhe",
        short_description=(
            "Indiranagar community arts space for poetry reading, music jamming, pottery, "
            "DIY crafts, and board games (1–3 hours)."
        ),
        detailed_description=(
            "Spend 1–3 hours at Lahe Lahe in Indiranagar joining open poetry nights, acoustic "
            "music jamming, pottery, DIY craft tables, and board-game meetups."
        ),
        locality="Indiranagar",
        location_name="Lahe Lahe, HAL 2nd Stage, Indiranagar, Bengaluru",
        latitude="12.968800",
        longitude="77.641200",
        primary_category="social-experiences",
        secondary_categories=("music-entertainment", "creative-experiences", "culture"),
        interest_tags=(
            "poetry",
            "music-jamming",
            "pottery",
            "board-games",
            "community",
            "indiranagar",
        ),
        search_aliases=("Lahe Lahe Indiranagar", "Lahe Lahe Music Jamming"),
        themes=("Social & Community Discovery", "Music & Performing Arts"),
        attraction_type="Community Arts & Expression Space",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=20000,
        cost_max_minor=80000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Indiranagar community space verified; 98862 94444.",
        safety_information="Event-based schedule; check daily calendar.",
        how_to_reach="80 Feet Road / HAL 2nd Stage, Indiranagar.",
        public_transport_guidance="Indiranagar Metro + 8 min walk/auto.",
        booking_instructions="Call 98862 94444 or check Lahe Lahe's weekly event calendar.",
        provider_name="Lahe Lahe Santhe",
        source_title="LBB / Lahe Lahe Listing (Contact: 98862 94444)",
    ),
    VerifiedKoraIndiraSpec(
        slug="roll-play-indiranagar",
        title="Roll.Play",
        short_description=(
            "Indiranagar tabletop gaming café for modern board games, strategy challenges, "
            "and cooperative group games (2–3 hours)."
        ),
        detailed_description=(
            "Spend 2–3 hours at Roll.Play in Indiranagar discovering modern tabletop board "
            "games, strategy titles, and cooperative challenges."
        ),
        locality="Indiranagar",
        location_name="Roll.Play, Indiranagar, Bengaluru",
        latitude="12.973500",
        longitude="77.642200",
        primary_category="social-experiences",
        secondary_categories=("food",),
        interest_tags=("board-games", "tabletop", "strategy-games", "indiranagar"),
        search_aliases=("Roll Play Indiranagar", "Board Games Indiranagar"),
        themes=("Social & Intellectual Gaming",),
        attraction_type="Tabletop & Board Game Café",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=20000,
        cost_max_minor=60000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "PARTNER", "SOLO", "FAMILY"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Indiranagar tabletop café verified; contact 95913 89320.",
        safety_information="Reserve tables on weekend evenings.",
        how_to_reach="Indiranagar, Bengaluru.",
        public_transport_guidance="Indiranagar Metro (Purple Line).",
        booking_instructions="Call 95913 89320 to book a gaming table.",
        provider_name="Roll.Play",
        source_title="Roll.Play Listing (Contact: 95913 89320)",
    ),
    VerifiedKoraIndiraSpec(
        slug="the-amazing-escape-indiranagar",
        title="The Amazing Escape - Escape Room Adventure",
        short_description=(
            "60-minute themed escape room missions in Indiranagar with clues and timed "
            "puzzles."
        ),
        detailed_description=(
            "Complete themed 60-minute escape room missions by solving clues and puzzles "
            "together at The Amazing Escape in Indiranagar."
        ),
        locality="Indiranagar",
        location_name="The Amazing Escape, Indiranagar, Bengaluru",
        latitude="12.971200",
        longitude="77.641800",
        primary_category="social-experiences",
        secondary_categories=("adventure",),
        interest_tags=("escape-room", "puzzles", "team-game", "indiranagar"),
        search_aliases=("Amazing Escape Indiranagar",),
        themes=("Social & Intellectual Gaming",),
        attraction_type="Escape Room Adventure",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=70000,
        cost_max_minor=130000,
        duration_min=60,
        duration_max=75,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "FAMILY", "PARTNER"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Indiranagar escape room verified; contact 88844 40258.",
        safety_information="Arrive 15 minutes early for briefing.",
        how_to_reach="Indiranagar, Bengaluru.",
        public_transport_guidance="Indiranagar Metro (Purple Line).",
        booking_instructions="Call 88844 40258 to reserve a mission slot.",
        provider_name="The Amazing Escape",
        source_title="The Amazing Escape Listing (Contact: 88844 40258)",
    ),
    VerifiedKoraIndiraSpec(
        slug="mystery-rooms-indiranagar",
        title="Mystery Rooms - Indira Nagar, Bangalore (OFFICIAL Escape Rooms)",
        short_description=(
            "Indiranagar escape rooms featuring mystery adventures, team coordination, and "
            "analytical puzzles."
        ),
        detailed_description=(
            "Step into high-pressure detective and mystery scenarios with friends or colleagues "
            "at Mystery Rooms in Indiranagar."
        ),
        locality="Indiranagar",
        location_name="Mystery Rooms, Indiranagar, Bengaluru",
        latitude="12.972200",
        longitude="77.640800",
        primary_category="social-experiences",
        secondary_categories=("adventure",),
        interest_tags=("escape-room", "mystery", "analytical-puzzles", "indiranagar"),
        search_aliases=("Mystery Rooms Indiranagar",),
        themes=("Social & Intellectual Gaming",),
        attraction_type="Official Escape Room Venue",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=70000,
        cost_max_minor=130000,
        duration_min=60,
        duration_max=75,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "FAMILY", "PARTNER"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Indiranagar Mystery Rooms verified; contact 95991 89424.",
        safety_information="Arrive 15 minutes before your booked slot.",
        how_to_reach="Indiranagar 100 Feet Road / 12th Main area.",
        public_transport_guidance="Indiranagar Metro (Purple Line).",
        booking_instructions="Call 95991 89424 to reserve a room.",
        provider_name="Mystery Rooms",
        source_title="Mystery Rooms Indiranagar Listing (Contact: 95991 89424)",
    ),
    VerifiedKoraIndiraSpec(
        slug="bbmp-park-koramangala",
        title="BBMP Park – Koramangala",
        short_description=(
            "Neighbourhood park in Koramangala for fitness walks, tree observation, and "
            "mindfulness (30–60 minutes)."
        ),
        detailed_description=(
            "Take a 30–60 minute shaded morning walk, observe mature avenue trees, and unwind "
            "at BBMP Park in Koramangala."
        ),
        locality="Koramangala",
        location_name="BBMP Park, Koramangala, Bengaluru",
        latitude="12.933500",
        longitude="77.622800",
        primary_category="wellness",
        secondary_categories=("nature", "local-exploration"),
        interest_tags=("fitness-walk", "mindfulness", "trees", "park", "koramangala"),
        search_aliases=("Koramangala BBMP Park",),
        themes=("Nature & Outdoor Activities",),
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
        transport_options=("WALK", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Koramangala neighbourhood park verified for CRAYZME.",
        safety_information="Visit during standard morning/evening park hours.",
        how_to_reach="Koramangala 3rd/4th Block, Bengaluru.",
        public_transport_guidance="BMTC buses to Koramangala.",
        best_time_to_visit="6:00 AM – 9:00 AM",
        source_title="Koramangala BBMP Park Directory",
    ),
)

_PROMOTE_SLUGS: tuple[str, ...] = ("ulsoor-lake-sunrise-walk",)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in KORA_INDIRA_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    website=spec.provider_website,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified Koramangala/Indiranagar experience provider.",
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
        exp.verification_scope = "Curated Koramangala & Indiranagar verified expansion"
        exp.publication_decision_reason = "Verified Koramangala/Indiranagar expansion."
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
            existing.publication_decision_reason = "Verified Ulsoor/Indiranagar expansion."
            updated += 1

    db.commit()
    return {"created": created, "updated": updated, "total_specs": len(KORA_INDIRA_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("Koramangala & Indiranagar seed result:", res)
    engine.dispose()
