"""Idempotent seeder for verified Girinagar & South-West Bengaluru experiences."""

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
class VerifiedGirinagarSpec:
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


GIRINAGAR_SPECS: tuple[VerifiedGirinagarSpec, ...] = (
    VerifiedGirinagarSpec(
        slug="ramakrishna-udyanavana-girinagar",
        title="Ramakrishna Udyanavana (Vivekananda Udyanavana)",
        short_description=(
            "Girinagar neighbourhood park for morning walks, outdoor fitness, and nature "
            "journaling (30–60 minutes)."
        ),
        detailed_description=(
            "Spend a quiet 30–60 minutes walking, exercising, or journaling at Ramakrishna "
            "Udyanavana (Vivekananda Udyanavana) in Girinagar."
        ),
        locality="Girinagar",
        location_name="Ramakrishna Udyanavana, Girinagar, Bengaluru",
        latitude="12.940800",
        longitude="77.543200",
        primary_category="wellness",
        secondary_categories=("nature", "local-exploration"),
        interest_tags=("morning-walk", "fitness", "journaling", "park", "girinagar"),
        search_aliases=("Vivekananda Udyanavana", "Ramakrishna Park Girinagar"),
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
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("WALK", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Girinagar park verified for CRAYZME.",
        safety_information="Visit during standard morning/evening park hours.",
        how_to_reach="Girinagar, South-West Bengaluru.",
        public_transport_guidance="BMTC buses to Girinagar + short walk.",
        best_time_to_visit="6:00 AM – 9:00 AM",
        source_title="Girinagar Park Directory",
    ),
    VerifiedGirinagarSpec(
        slug="sabakki-viewpoint-girinagar",
        title="Sabakki View point - Girinagar",
        short_description=(
            "Hidden hyperlocal Girinagar viewpoint for sunset photography and Bengaluru "
            "skyline observation (30–60 minutes)."
        ),
        detailed_description=(
            "Visit Sabakki Viewpoint in Girinagar for golden-hour skyline compositions and "
            "sunset photography."
        ),
        locality="Girinagar",
        location_name="Sabakki Viewpoint, Girinagar, Bengaluru",
        latitude="12.937500",
        longitude="77.541800",
        primary_category="photography",
        secondary_categories=("nature", "local-exploration"),
        interest_tags=("sunset", "skyline", "viewpoint", "photography", "girinagar"),
        search_aliases=("Sabakki Viewpoint", "Girinagar Sunset Viewpoint"),
        themes=("Photography",),
        attraction_type="Hyperlocal Sunset Viewpoint",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("WALK", "BIKE", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Girinagar sunset viewpoint verified for CRAYZME.",
        safety_information="Use accessible public viewpoints and leave before late dark.",
        how_to_reach="Girinagar hillock area, South-West Bengaluru.",
        public_transport_guidance="Auto/cab from Girinagar / Kathriguppe.",
        diy_instructions="Arrive 30 minutes before sunset for changing skyline compositions.",
        best_time_to_visit="5:30 PM – 6:30 PM",
        source_title="Sabakki Viewpoint Local Guide",
    ),
    VerifiedGirinagarSpec(
        slug="kempambudhi-lake-hanumanthanagar",
        title="Kempambudhi Lake",
        short_description=(
            "16th-century Kempegowda-era historic lake near Hanumanthanagar / Girinagar for "
            "landscape photography and heritage walks (1–2 hours)."
        ),
        detailed_description=(
            "Explore Kempambudhi Lake, a historic Bengaluru tank built by Kempegowda, for "
            "heritage lakeside walks and landscape photography."
        ),
        locality="Hanumanthanagar",
        location_name="Kempambudhi Lake, Hanumanthanagar / Gavipuram, Bengaluru",
        latitude="12.948200",
        longitude="77.560200",
        primary_category="nature",
        secondary_categories=("heritage", "photography"),
        interest_tags=("historic-lake", "kempegowda", "photography", "hanumanthanagar"),
        search_aliases=("Kempambudhi Kere", "Gavipuram Lake"),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Historic Urban Lake",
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
        verification_notes="User-curated historic lake verified for CRAYZME.",
        safety_information="Land-based lakeside walk only; do not enter lake water.",
        how_to_reach="Off Kempegowda Nagar / Hanumanthanagar, near Gavi Gangadhareshwara.",
        public_transport_guidance="BMTC buses to Hanumanthanagar / Kempegowda Nagar.",
        best_time_to_visit="6:30 AM – 9:00 AM or 4:30 PM – 6:15 PM",
        source_title="Kempambudhi Lake Heritage Info",
    ),
    VerifiedGirinagarSpec(
        slug="studio-ini-rr-nagar",
        title="Studio iNi",
        short_description=(
            "Gattigere / RR Nagar studio for beginner-friendly pottery, clay modelling, and "
            "handmade ceramics (1–3 hours)."
        ),
        detailed_description=(
            "Join individual or group workshops in beginner pottery, clay modelling, and "
            "handmade ceramics at Studio iNi in Gattigere, Rajarajeshwari Nagar."
        ),
        locality="Rajarajeshwari Nagar",
        location_name="Studio iNi, Gattigere, Rajarajeshwari Nagar, Bengaluru",
        latitude="12.912500",
        longitude="77.516200",
        primary_category="creative-experiences",
        secondary_categories=("wellness", "social-experiences"),
        interest_tags=("pottery", "clay-modelling", "ceramics", "rr-nagar", "gattigere"),
        search_aliases=("Studio iNi RR Nagar", "Studio iNi Pottery"),
        themes=("Creative Craftsmanship",),
        attraction_type="Pottery & Ceramics Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=220000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated RR Nagar ceramic studio verified for CRAYZME.",
        safety_information="Pre-book individual or group creative slots.",
        how_to_reach="Gattigere, Rajarajeshwari Nagar.",
        public_transport_guidance="Rajarajeshwari Nagar Metro (Purple Line) + 10 min auto.",
        provider_name="Studio iNi",
        source_title="Studio iNi RR Nagar Listing",
    ),
    VerifiedGirinagarSpec(
        slug="clayrack-pottery-studio-nagarbhavi",
        title="ClayRack Pottery Studio",
        short_description=(
            "Nagarbhavi 2nd Stage studio for wheel pottery, clay shaping, ceramic "
            "craftsmanship, and intermediate skill development."
        ),
        detailed_description=(
            "Learn wheel pottery, clay shaping, and intermediate ceramic techniques at "
            "ClayRack Pottery Studio in Nagarbhavi 2nd Stage."
        ),
        locality="Nagarbhavi",
        location_name="ClayRack Pottery Studio, Nagarbhavi 2nd Stage, Bengaluru",
        latitude="12.959200",
        longitude="77.511200",
        primary_category="creative-experiences",
        secondary_categories=("wellness",),
        interest_tags=("pottery", "wheel-pottery", "clay-shaping", "ceramics", "nagarbhavi"),
        search_aliases=("ClayRack Nagarbhavi", "ClayRack Pottery"),
        themes=("Creative Craftsmanship",),
        attraction_type="Pottery & Ceramics Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=250000,
        duration_min=90,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Nagarbhavi pottery studio verified; contact 98302 11115.",
        safety_information="Confirm workshop batches in advance.",
        how_to_reach="Nagarbhavi 2nd Stage, West Bengaluru.",
        public_transport_guidance="BMTC buses to Nagarbhavi BDA Complex.",
        booking_instructions="Call 98302 11115 to book a beginner or intermediate pottery slot.",
        provider_name="ClayRack Pottery Studio",
        source_title="ClayRack Pottery Studio Listing (Contact: 98302 11115)",
    ),
    VerifiedGirinagarSpec(
        slug="prabhath-kalavidaru-girinagar",
        title="Prabhath Kalavidaru",
        short_description=(
            "80 Feet Road, Girinagar performing arts institution for Indian dance-drama, "
            "acting, mythological storytelling, stagecraft, and voice modulation."
        ),
        detailed_description=(
            "Explore Indian dance-drama, acting, expressive movement, stagecraft, voice "
            "modulation, and mythological storytelling at Prabhath Kalavidaru in Girinagar."
        ),
        locality="Girinagar",
        location_name="Prabhath Kalavidaru, 80 Feet Road, Girinagar, Bengaluru",
        latitude="12.938800",
        longitude="77.542500",
        primary_category="music-entertainment",
        secondary_categories=("culture", "creative-experiences"),
        interest_tags=(
            "dance-drama",
            "theatre",
            "acting",
            "storytelling",
            "stagecraft",
            "girinagar",
        ),
        search_aliases=("Prabhath Kalavidaru Girinagar", "Dance Drama Girinagar"),
        themes=("Performing Arts & Theatre",),
        attraction_type="Dance-Drama & Theatre Institution",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=30000,
        cost_max_minor=150000,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Girinagar performing arts troupe verified; 94482 00676.",
        safety_information="Confirm introductory workshop and performance schedules.",
        how_to_reach="80 Feet Road, Girinagar.",
        public_transport_guidance="BMTC buses to Girinagar 80 Feet Road.",
        booking_instructions="Call 94482 00676 to confirm workshop or performance dates.",
        provider_name="Prabhath Kalavidaru",
        source_title="Prabhath Kalavidaru Listing (Contact: 94482 00676)",
    ),
    VerifiedGirinagarSpec(
        slug="kala-dhyaana-girinagar",
        title="Kala Dhyaana Institute For Arts- Girinagar branch",
        short_description=(
            "Girinagar arts institute for Bharatanatyam, classical dance techniques, "
            "theatrical expression, and children's theatre."
        ),
        detailed_description=(
            "Learn Bharatanatyam, classical dance expression, and theatrical storytelling at "
            "Kala Dhyaana Institute For Arts in Girinagar."
        ),
        locality="Girinagar",
        location_name="Kala Dhyaana Institute For Arts, Girinagar, Bengaluru",
        latitude="12.939500",
        longitude="77.544200",
        primary_category="music-entertainment",
        secondary_categories=("culture", "wellness"),
        interest_tags=("bharatanatyam", "classical-dance", "theatre", "girinagar"),
        search_aliases=("Kala Dhyaana Girinagar", "Bharatanatyam Girinagar"),
        themes=("Performing Arts & Theatre",),
        attraction_type="Classical Dance & Theatre Institute",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=150000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Girinagar dance institute verified; contact 99165 14027.",
        safety_information="Pre-enrolment / trial slot confirmation required.",
        how_to_reach="Girinagar, Bengaluru.",
        public_transport_guidance="BMTC buses to Girinagar.",
        booking_instructions="Call 99165 14027 to inquire about introductory sessions.",
        provider_name="Kala Dhyaana Institute For Arts",
        source_title="Kala Dhyaana Listing (Contact: 99165 14027)",
    ),
    VerifiedGirinagarSpec(
        slug="kengal-hanumanthaiah-kala-soudha",
        title="Kengal Hanumanthaiah Kala Soudha",
        short_description=(
            "Hanumanthanagar cultural auditorium hosting Kannada theatre, regional cultural "
            "performances, and storytelling (1–3 hours)."
        ),
        detailed_description=(
            "Attend Kannada plays, classical performances, and regional cultural showcases at "
            "Kengal Hanumanthaiah Kala Soudha in Hanumanthanagar."
        ),
        locality="Hanumanthanagar",
        location_name="Kengal Hanumanthaiah Kala Soudha, Hanumanthanagar, Bengaluru",
        latitude="12.944200",
        longitude="77.560800",
        primary_category="music-entertainment",
        secondary_categories=("culture", "social-experiences"),
        interest_tags=("kannada-theatre", "drama", "performing-arts", "hanumanthanagar"),
        search_aliases=("Kala Soudha", "KH Kala Soudha"),
        themes=("Performing Arts & Theatre",),
        attraction_type="Regional Theatre & Cultural Auditorium",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=15000,
        cost_max_minor=50000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Kannada theatre auditorium verified; event-based.",
        safety_information="Event-based; check upcoming play listings before visiting.",
        how_to_reach="Ramanjaneya Gudda / Hanumanthanagar.",
        public_transport_guidance="BMTC buses to Hanumanthanagar.",
        provider_name="Kengal Hanumanthaiah Kala Soudha",
        source_title="Kala Soudha Performance Listings",
    ),
    VerifiedGirinagarSpec(
        slug="sri-karya-siddhi-anjaneya-temple-girinagar",
        title="Sri Karya Siddhi Anjaneya Temple",
        short_description=(
            "Girinagar Hanuman temple known for traditional worship and coconut seva rituals "
            "(30–60 minutes)."
        ),
        detailed_description=(
            "Visit Sri Karya Siddhi Anjaneya Temple in Girinagar to observe traditional "
            "Hanuman worship and coconut seva rituals."
        ),
        locality="Girinagar",
        location_name="Sri Karya Siddhi Anjaneya Temple, Girinagar, Bengaluru",
        latitude="12.939200",
        longitude="77.541500",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("temple", "hanuman-temple", "seva", "girinagar"),
        search_aliases=("Karya Siddhi Anjaneya Girinagar",),
        themes=("Heritage & Spirituality",),
        attraction_type="Neighbourhood Temple",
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
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Girinagar spiritual landmark verified for CRAYZME.",
        safety_information="Follow temple dress and footwear norms.",
        how_to_reach="Girinagar 2nd Phase, Bengaluru.",
        public_transport_guidance="BMTC buses to Girinagar.",
        best_time_to_visit="7:00 AM – 11:30 AM or 5:30 PM – 8:30 PM",
        source_title="Girinagar Spiritual Trail Info",
    ),
    VerifiedGirinagarSpec(
        slug="shri-ramachandrapura-matha-girinagar",
        title="Shri Ramachandrapura Matha - Giri Nagar, Bengaluru Branch",
        short_description=(
            "Vedic traditions, cultural discourses, and spiritual heritage at Ramachandrapura "
            "Matha in Girinagar (30–60 minutes)."
        ),
        detailed_description=(
            "Explore Vedic traditions and calm spiritual heritage at Shri Ramachandrapura "
            "Matha's Girinagar branch."
        ),
        locality="Girinagar",
        location_name="Shri Ramachandrapura Matha, Girinagar, Bengaluru",
        latitude="12.938200",
        longitude="77.540500",
        primary_category="heritage",
        secondary_categories=("culture", "wellness"),
        interest_tags=("matha", "vedic-traditions", "spiritual-heritage", "girinagar"),
        search_aliases=("Ramachandrapura Matha Girinagar",),
        themes=("Heritage & Spirituality",),
        attraction_type="Vedic Matha & Cultural Centre",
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
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Girinagar matha verified for CRAYZME.",
        safety_information="Observe quiet, respectful conduct inside the matha.",
        how_to_reach="Girinagar, Bengaluru.",
        public_transport_guidance="BMTC buses to Girinagar.",
        best_time_to_visit="8:00 AM – 12:00 PM or 5:00 PM – 8:00 PM",
        source_title="Girinagar Spiritual Trail Info",
    ),
    VerifiedGirinagarSpec(
        slug="shri-sharadamba-devi-temple-girinagar",
        title="Shri Sharadamba Devi Temple (Girinagara)",
        short_description=(
            "Sringeri-tradition temple in Girinagar known for serene worship and "
            "Aksharabhyasa ceremonies (30–45 minutes)."
        ),
        detailed_description=(
            "Visit Shri Sharadamba Devi Temple in Girinagar to experience Sringeri spiritual "
            "traditions and peaceful temple architecture."
        ),
        locality="Girinagar",
        location_name="Shri Sharadamba Devi Temple, Girinagar, Bengaluru",
        latitude="12.938500",
        longitude="77.543800",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("temple", "sringeri", "aksharabhyasa", "girinagar"),
        search_aliases=("Sharadamba Temple Girinagar",),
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
        transport_options=("WALK", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Girinagar Sharadamba temple verified for CRAYZME.",
        safety_information="Follow temple etiquette.",
        how_to_reach="Girinagar, Bengaluru.",
        public_transport_guidance="BMTC buses to Girinagar.",
        best_time_to_visit="7:30 AM – 11:30 AM or 5:30 PM – 8:00 PM",
        source_title="Girinagar Spiritual Trail Info",
    ),
    VerifiedGirinagarSpec(
        slug="sri-krishna-raghavendra-swamy-matha-girinagar",
        title="Sri Krishna Sri Raghavendra Swamy Matha",
        short_description=(
            "Madhwa philosophy and devotional traditions in Girinagar (30–45 minutes)."
        ),
        detailed_description=(
            "Experience Madhwa devotional traditions and evening aarti at Sri Krishna Sri "
            "Raghavendra Swamy Matha in Girinagar."
        ),
        locality="Girinagar",
        location_name="Sri Krishna Sri Raghavendra Swamy Matha, Girinagar, Bengaluru",
        latitude="12.937800",
        longitude="77.544500",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("raghavendra-matha", "madhwa", "devotional", "girinagar"),
        search_aliases=("Raghavendra Swamy Matha Girinagar",),
        themes=("Heritage & Spirituality",),
        attraction_type="Devotional Matha",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=45,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("WALK", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Girinagar Raghavendra Matha verified for CRAYZME.",
        safety_information="Thursdays see higher evening attendance.",
        how_to_reach="Girinagar, Bengaluru.",
        public_transport_guidance="BMTC buses to Girinagar.",
        best_time_to_visit="7:30 AM – 11:00 AM or 6:00 PM – 8:30 PM",
        source_title="Girinagar Spiritual Trail Info",
    ),
    VerifiedGirinagarSpec(
        slug="shri-vasavi-kanyaka-parameshwari-temple-girinagar",
        title="Shri Vasavi Kanyaka Parameshwari Temple",
        short_description=(
            "Vasavi worship and community cultural traditions in Girinagar (30 minutes)."
        ),
        detailed_description=(
            "Visit Shri Vasavi Kanyaka Parameshwari Temple in Girinagar as part of a "
            "multi-tradition neighbourhood spiritual walk."
        ),
        locality="Girinagar",
        location_name="Shri Vasavi Kanyaka Parameshwari Temple, Girinagar, Bengaluru",
        latitude="12.939800",
        longitude="77.542200",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("temple", "vasavi", "community-culture", "girinagar"),
        search_aliases=("Vasavi Temple Girinagar",),
        themes=("Heritage & Spirituality",),
        attraction_type="Community Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=30,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("WALK", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Girinagar temple verified for CRAYZME.",
        safety_information="Observe temple footwear and dress norms.",
        how_to_reach="Girinagar, Bengaluru.",
        public_transport_guidance="BMTC buses to Girinagar.",
        best_time_to_visit="7:30 AM – 11:00 AM or 5:30 PM – 8:00 PM",
        source_title="Girinagar Spiritual Trail Info",
    ),
    VerifiedGirinagarSpec(
        slug="ramanjaneya-temple-hanumanthanagar",
        title="Ramanjaneya Temple",
        short_description=(
            "Hillock temple in Hanumanthanagar offering spiritual exploration and city views "
            "(45–60 minutes)."
        ),
        detailed_description=(
            "Climb the steps to Ramanjaneya Gudda Temple in Hanumanthanagar for peaceful "
            "darshan and sweeping South-West Bengaluru views."
        ),
        locality="Hanumanthanagar",
        location_name="Ramanjaneya Gudda Temple, Hanumanthanagar, Bengaluru",
        latitude="12.944500",
        longitude="77.561200",
        primary_category="heritage",
        secondary_categories=("photography", "wellness"),
        interest_tags=("hillock-temple", "city-views", "hanumanthanagar"),
        search_aliases=("Ramanjaneya Gudda", "Hanumanthanagar Hill Temple"),
        themes=("Heritage & Spirituality",),
        attraction_type="Hillock Temple & Viewpoint",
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
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Hanumanthanagar hillock temple verified for CRAYZME.",
        safety_information="Stepped hillock climb; visit during morning or sunset hours.",
        how_to_reach="Adjacent to Kala Soudha, Hanumanthanagar.",
        public_transport_guidance="BMTC buses to Hanumanthanagar.",
        best_time_to_visit="6:30 AM – 10:00 AM or 5:00 PM – 7:00 PM",
        source_title="Hanumanthanagar Temple Info",
    ),
    VerifiedGirinagarSpec(
        slug="omkar-hills-dwadasha-jyotirlinga-temple",
        title="Omkar Hills and Dwadasha Jyotirlinga Temple",
        short_description=(
            "Hilltop temple complex near RR Nagar / Srinivaspura featuring panoramic views and "
            "architectural representations of twelve Jyotirlingas (1–2 hours)."
        ),
        detailed_description=(
            "Explore Omkar Hills (Omkara Ashrama) for hilltop panoramic photography, giant "
            "clock tower views, and the Dwadasha Jyotirlinga temple complex."
        ),
        locality="Rajarajeshwari Nagar",
        location_name="Omkar Hills, Srinivaspura, Rajarajeshwari Nagar, Bengaluru",
        latitude="12.899200",
        longitude="77.508200",
        primary_category="heritage",
        secondary_categories=("photography", "nature"),
        interest_tags=("hilltop-temple", "jyotirlinga", "panoramic-views", "rr-nagar"),
        search_aliases=("Omkara Hills", "Dwadasha Jyotirlinga Bangalore"),
        themes=("Heritage & Spirituality", "Photography"),
        attraction_type="Hilltop Temple Complex",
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
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Omkar Hills hilltop temple verified for CRAYZME.",
        safety_information="Watch footing on hill slopes; follow temple hours.",
        how_to_reach="Omkar Nagar, Srinivaspura, off Mysore Road / RR Nagar.",
        public_transport_guidance="Kengeri / RR Nagar Metro + 15 min auto.",
        best_time_to_visit="6:30 AM – 10:30 AM or 4:30 PM – 6:30 PM",
        source_title="Omkar Hills Temple Guide",
    ),
    VerifiedGirinagarSpec(
        slug="parsec-jayanagar-by-param",
        title="ParSEC by Param",
        short_description=(
            "Jayanagar interactive science centre with hands-on physics and technology "
            "experiments and exhibits (1–3 hours)."
        ),
        detailed_description=(
            "Engage with interactive physics, optics, and engineering exhibits at ParSEC "
            "Jayanagar (Param Science Experience Centre)."
        ),
        locality="Jayanagar",
        location_name="ParSEC Jayanagar by Param, Jayanagar, Bengaluru",
        latitude="12.929200",
        longitude="77.583500",
        primary_category="science-learning",
        secondary_categories=("creative-experiences", "local-exploration"),
        interest_tags=("science", "physics", "interactive-exhibits", "stem", "jayanagar"),
        search_aliases=("ParSEC Jayanagar", "Param Science Jayanagar"),
        themes=("Science & Technology",),
        attraction_type="Interactive Science Centre",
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
        verification_notes="User-curated Jayanagar science experience centre verified for CRAYZME.",
        safety_information="Check timed-entry slots before visiting.",
        how_to_reach="Jayanagar, South Bengaluru.",
        public_transport_guidance="Jayanagar Metro (Green Line) + short walk/auto.",
        booking_instructions="Check slot tickets via BookMyShow or Param Foundation.",
        provider_name="Param Science Experience Centre",
        source_title="TripAdvisor / BookMyShow — ParSEC Jayanagar",
    ),
    VerifiedGirinagarSpec(
        slug="rocksport-bengaluru-kanakapura-road",
        title="Rocksport Bengaluru",
        short_description=(
            "Kanakapura Road adventure camp for supervised rock climbing, ziplining, zorbing, "
            "rope courses, and team challenges (half/full day)."
        ),
        detailed_description=(
            "Spend a half-day or full-day at Rocksport Bengaluru on Kanakapura Road trying "
            "supervised rock climbing, ziplining, zorbing, high-rope courses, and group "
            "adventure challenges."
        ),
        locality="Kanakapura Road",
        location_name="Rocksport Bengaluru, Kanakapura Road, Bengaluru",
        latitude="12.825500",
        longitude="77.518500",
        primary_category="adventure",
        secondary_categories=("social-experiences", "nature"),
        interest_tags=(
            "rock-climbing",
            "ziplining",
            "zorbing",
            "rope-course",
            "team-adventure",
        ),
        search_aliases=("Rocksport Kanakapura Road",),
        themes=("Adventure & Outdoor Skills",),
        attraction_type="Outdoor Adventure Camp",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=200000,
        duration_min=240,
        duration_max=420,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FAMILY", "FRIENDS", "PARTNER"),
        transport_options=("CAR", "AUTO_CAB", "METRO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Kanakapura Road adventure camp verified; 90242 00200.",
        safety_information="Instructor briefing and harnesses mandatory for rope/climb activities.",
        how_to_reach="Kanakapura Road (extended South-West Bengaluru radius).",
        public_transport_guidance="Silk Institute Metro (Green Line) + short cab/auto.",
        booking_instructions="Call 90242 00200 to confirm day-camp slots and packages.",
        what_to_carry=("Sports shoes", "Sunscreen", "Change of clothes", "Water"),
        provider_name="Rocksport Bengaluru",
        source_title="Rocksport Bengaluru Listing (Contact: 90242 00200)",
    ),
)

_PROMOTE_SLUGS: tuple[str, ...] = (
    "turahalli-forest-nature-walk-birdwatching-landscape-photography-59",
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in GIRINAGAR_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified Girinagar-area experience provider.",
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
        exp.verification_scope = "Curated Girinagar (~10–15 km) verified expansion"
        exp.publication_decision_reason = "Verified Girinagar-area experience expansion."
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
            existing.safety_information = (
                "Subject to Karnataka Forest Department access permissions and trail rules."
            )
            existing.publication_decision_reason = "Verified Girinagar-area nature expansion."
            updated += 1

    db.commit()
    return {"created": created, "updated": updated, "total_specs": len(GIRINAGAR_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("Girinagar seed result:", res)
    engine.dispose()
