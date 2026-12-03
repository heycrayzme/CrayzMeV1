"""Idempotent seeder for verified Hoskote & Eastern Karnataka weekend experiences."""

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
class VerifiedHoskoteSpec:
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


HOSKOTE_SPECS: tuple[VerifiedHoskoteSpec, ...] = (
    VerifiedHoskoteSpec(
        slug="hoskote-lake",
        title="Hoskote Lake",
        short_description=(
            "808-acre wetland with over 266 recorded bird species for sunrise birdwatching, "
            "migratory bird photography, and nature journaling."
        ),
        detailed_description=(
            "Explore Hoskote Lake, an 808-acre wetland in eastern Bengaluru known for over 266 "
            "recorded bird species, migratory waterbirds (Oct–Jan), butterflies, and nature "
            "journaling."
        ),
        locality="Hoskote",
        location_name="Hoskote Lake, Hoskote, Bengaluru Rural",
        latitude="13.073800",
        longitude="77.781500",
        primary_category="wildlife",
        secondary_categories=("nature", "photography"),
        interest_tags=(
            "birdwatching",
            "migratory-birds",
            "wildlife-photography",
            "wetland",
            "hoskote",
        ),
        search_aliases=("Hoskote Kere", "Hoskote Birdwatching Lake"),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Wetland & Birdwatching Lake",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "BIKE", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Hoskote Lake birdwatching wetland verified for CRAYZME.",
        safety_information="Stay on dry bund paths; avoid muddy shoreline edges.",
        how_to_reach="Off NH-75 / Old Madras Road near Hoskote Town.",
        public_transport_guidance="BMTC / KSRTC buses to Hoskote + short auto.",
        diy_instructions="Arrive around sunrise with binoculars and camera along the lake bund.",
        best_time_to_visit="October–January (6:00 AM – 9:00 AM)",
        what_to_carry=("Binoculars", "Camera", "Water bottle", "Sun cap"),
        source_title="Hoskote Lake Birdwatching & Biodiversity Guide",
    ),
    VerifiedHoskoteSpec(
        slug="tavarekere-lake-bamboo-lake-forest",
        title="Tavarekere Lake — Bamboo Lake Forest",
        short_description=(
            "Lesser-known roadside nature destination in Thavarekere surrounded by bamboo and "
            "greenery."
        ),
        detailed_description=(
            "Take a quiet 30–60 minute countryside break at Tavarekere Lake (Bamboo Lake Forest) "
            "for nature photography and short walks where permitted."
        ),
        locality="Thavarekere",
        location_name="Tavarekere Lake Bamboo Forest, Thavarekere, Hoskote",
        latitude="13.058500",
        longitude="77.812500",
        primary_category="nature",
        secondary_categories=("photography", "wellness"),
        interest_tags=("bamboo", "lake", "countryside", "nature-photography", "thavarekere"),
        search_aliases=("Bamboo Lake Forest", "Tavarekere Lake Hoskote"),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Bamboo Lakeside Spot",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("CAR", "BIKE", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Thavarekere bamboo lakeside spot verified for CRAYZME.",
        safety_information="Visit in daylight; respect local access boundaries.",
        how_to_reach="Thavarekere, off Hoskote–Malur / NH-75 corridor.",
        public_transport_guidance="Car/bike or local auto from Hoskote.",
        diy_instructions="Stop for a calm roadside walk and bamboo grove photography.",
        best_time_to_visit="6:30 AM – 9:30 AM or 4:30 PM – 6:00 PM",
        source_title="Tavarekere Bamboo Lake Countryside Info",
    ),
    VerifiedHoskoteSpec(
        slug="asx-motodrome-hoskote",
        title="ASX MotoDrome",
        short_description=(
            "Dedicated Hoskote off-road dirt circuit offering supervised self-driving, technical "
            "obstacle driving, and thrill rides."
        ),
        detailed_description=(
            "Experience supervised off-road self-driving, technical obstacle courses, and "
            "passenger dirt-track thrill rides at ASX MotoDrome in Hoskote."
        ),
        locality="Hoskote",
        location_name="ASX MotoDrome, Hoskote, Bengaluru Rural",
        latitude="13.068500",
        longitude="77.804500",
        primary_category="adventure",
        secondary_categories=("social-experiences",),
        interest_tags=("off-road", "motorsport", "dirt-track", "4x4", "hoskote"),
        search_aliases=("ASX Motodrome Hoskote", "Off Road Driving Bangalore"),
        themes=("Adventure & Motorsport",),
        attraction_type="Off-Road Motorsport Dirt Circuit",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=150000,
        cost_max_minor=500000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("CAR", "BIKE", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.HIGH,
        verification_notes="User-curated Hoskote off-road circuit verified; +91 76248 81965.",
        safety_information="Confirm driving licence requirements, vehicle availability, and helmets.",
        how_to_reach="Off NH-75 / Hoskote Industrial corridor.",
        public_transport_guidance="Car/bike or cab via Old Madras Road / Hoskote.",
        booking_instructions="Call +91 76248 81965 to confirm packages, vehicles, and slots.",
        what_to_carry=("Valid driving licence", "Closed-toe shoes"),
        provider_name="ASX MotoDrome",
        source_title="ASX MotoDrome Listing (Contact: +91 76248 81965)",
    ),
    VerifiedHoskoteSpec(
        slug="veera-equestrian-dandupalya",
        title="Veera Equestrian",
        short_description=(
            "Countryside equestrian ranch in Dandupalya offering supervised beginner horse riding "
            "and equestrian skills."
        ),
        detailed_description=(
            "Try an introduction to horse riding, supervised beginner sessions, and a countryside "
            "ranch experience at Veera Equestrian in Dandupalya near Hoskote."
        ),
        locality="Dandupalya",
        location_name="Veera Equestrian, Dandupalya, Hoskote, Bengaluru Rural",
        latitude="13.081500",
        longitude="77.792800",
        primary_category="adventure",
        secondary_categories=("nature", "wellness"),
        interest_tags=("horse-riding", "equestrian", "ranch", "countryside", "dandupalya"),
        search_aliases=("Veera Equestrian Hoskote", "Horse Riding Hoskote"),
        themes=("Horse Riding & Equestrian Skills",),
        attraction_type="Countryside Equestrian Facility",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=200000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "BIKE", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Dandupalya horse-riding ranch verified for CRAYZME.",
        safety_information="Helmets and instructor supervision required for all riding sessions.",
        how_to_reach="Dandupalya, near Hoskote.",
        public_transport_guidance="Car/cab via Old Madras Road / Hoskote.",
        booking_instructions="Confirm session timings, rider attire, and fees with Veera Equestrian.",
        what_to_carry=("Long trousers", "Closed shoes"),
        provider_name="Veera Equestrian",
        source_title="Veera Equestrian Countryside Facility Info",
    ),
    VerifiedHoskoteSpec(
        slug="stallions-valley-horse-riding-academy",
        title="Stallion's Valley School of Lifestyle(Horse Riding Academy)",
        short_description=(
            "Kannamangala equestrian academy offering beginner horse-riding lessons and "
            "structured riding skill training."
        ),
        detailed_description=(
            "Learn beginner horse-riding fundamentals and build equestrian skills through "
            "structured training sessions at Stallion's Valley School of Lifestyle in Kannamangala."
        ),
        locality="Kannamangala",
        location_name="Stallion's Valley Horse Riding Academy, Kannamangala, Bengaluru",
        latitude="13.030500",
        longitude="77.759500",
        primary_category="adventure",
        secondary_categories=("wellness",),
        interest_tags=("horse-riding", "equestrian-training", "lessons", "kannamangala"),
        search_aliases=("Stallions Valley", "Kannamangala Horse Riding"),
        themes=("Horse Riding & Equestrian Skills",),
        attraction_type="Horse Riding Academy",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=200000,
        duration_min=60,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Kannamangala equestrian academy verified; 63660 64422.",
        safety_information="Wear riding-appropriate trousers and closed shoes; helmets provided.",
        how_to_reach="Kannamangala, Whitefield–Hoskote corridor.",
        public_transport_guidance="Auto/cab from Kadugodi Metro or Hoskote.",
        booking_instructions="Call 63660 64422 to book a trial or structured riding session.",
        what_to_carry=("Long pants", "Closed-toe shoes"),
        provider_name="Stallion's Valley School of Lifestyle",
        source_title="Stallion's Valley Listing (Contact: 63660 64422)",
    ),
    VerifiedHoskoteSpec(
        slug="shree-avimuktheshwara-swami-temple-hoskote",
        title="Shree Avimuktheshwara swami Temple",
        short_description=(
            "Historic stone temple in Hoskote Kote area featuring carved pillars, heritage "
            "sculptures, and a prominent flagstaff."
        ),
        detailed_description=(
            "Explore traditional stone architecture, intricately carved pillars, heritage "
            "sculptures, and the tall temple flagstaff at Shree Avimuktheshwara Swami Temple in "
            "Hoskote Kote."
        ),
        locality="Hoskote",
        location_name="Shree Avimuktheshwara Swami Temple, Kote Area, Hoskote",
        latitude="13.070200",
        longitude="77.798200",
        primary_category="heritage",
        secondary_categories=("culture", "local-exploration"),
        interest_tags=("temple", "stone-architecture", "heritage", "hoskote"),
        search_aliases=("Avimuktheshwara Temple Hoskote", "Hoskote Kote Temple"),
        themes=("Heritage & Architecture", "Spirituality"),
        attraction_type="Historic Stone Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "CAR", "WALK"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Hoskote Kote heritage temple verified for CRAYZME.",
        safety_information="Visit early and confirm temple opening hours.",
        how_to_reach="Kote Area, Old Hoskote Town.",
        public_transport_guidance="BMTC/KSRTC buses to Hoskote Bus Stand + short walk.",
        diy_instructions="Pair with Kote Anjaneya Temple for a compact Hoskote old-town walk.",
        best_time_to_visit="7:00 AM – 11:00 AM",
        source_title="Hoskote Heritage Temple Directory",
    ),
    VerifiedHoskoteSpec(
        slug="kote-anjaneyaswamy-temple-hoskote",
        title="Kote Anjaneya Temple",
        short_description=(
            "Traditional Hanuman shrine in Hoskote old town ideal for a short heritage walk."
        ),
        detailed_description=(
            "Visit the traditional Kote Anjaneya Temple in Hoskote old town as part of a "
            "20–30 minute local heritage walk."
        ),
        locality="Hoskote",
        location_name="Kote Anjaneya Temple, Old Town, Hoskote",
        latitude="13.069500",
        longitude="77.797500",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("temple", "hanuman-temple", "heritage-walk", "hoskote"),
        search_aliases=("Kote Anjaneya Hoskote",),
        themes=("Heritage & Architecture", "Spirituality"),
        attraction_type="Historic Neighbourhood Shrine",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=20,
        duration_max=30,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Hoskote old town shrine verified for CRAYZME.",
        safety_information="Observe temple footwear and modesty etiquette.",
        how_to_reach="Old Town, Hoskote.",
        public_transport_guidance="Walkable from Hoskote Bus Stand.",
        diy_instructions="Combine with Shree Avimuktheshwara Swami Temple nearby.",
        best_time_to_visit="7:00 AM – 11:00 AM or 5:30 PM – 8:00 PM",
        source_title="Hoskote Old Town Heritage Info",
    ),
    VerifiedHoskoteSpec(
        slug="kalkunte-sri-ranganatha-swamy-temple",
        title="Kalkunte Sri Ranganatha Swamy Temple",
        short_description=(
            "Traditional Vaishnava temple and peaceful agrahara village atmosphere in Kalkunte "
            "Agrahara."
        ),
        detailed_description=(
            "Explore the traditional Kalkunte Sri Ranganatha Swamy Temple and soak in the quiet "
            "heritage village atmosphere of Kalkunte Agrahara."
        ),
        locality="Kalkunte Agrahara",
        location_name="Kalkunte Sri Ranganatha Swamy Temple, Kalkunte Agrahara",
        latitude="13.012500",
        longitude="77.826500",
        primary_category="heritage",
        secondary_categories=("culture", "local-exploration"),
        interest_tags=("temple", "vaishnava", "agrahara", "village-heritage", "kalkunte"),
        search_aliases=("Kalkunte Ranganatha Temple", "Kalkunte Agrahara Temple"),
        themes=("Heritage & Architecture", "Spirituality"),
        attraction_type="Historic Village Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "BIKE", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Kalkunte Agrahara temple verified for CRAYZME.",
        safety_information="Respect quiet village lanes and temple timings.",
        how_to_reach="Kalkunte Agrahara, off Hoskote–Malur Road.",
        public_transport_guidance="Car/bike or auto from Hoskote (~20 min).",
        diy_instructions="Stroll the agrahara street and visit the temple during morning darshan.",
        best_time_to_visit="7:30 AM – 11:00 AM",
        source_title="Kalkunte Agrahara Heritage Info",
    ),
    VerifiedHoskoteSpec(
        slug="chikka-tirupathi-temple",
        title="Chikka Tirupathi",
        short_description=(
            "Sri Prasanna Venkataramana Swamy Temple near Malur featuring Dravidian "
            "architecture, darshan, and temple rituals."
        ),
        detailed_description=(
            "Take a 1–2 hour spiritual outing to Chikka Tirupathi (Sri Prasanna Venkataramana "
            "Swamy Temple) towards Malur for Dravidian temple architecture and darshan."
        ),
        locality="Chikka Tirupathi",
        location_name="Sri Prasanna Venkataramana Swamy Temple, Chikka Tirupathi, Malur",
        latitude="12.904500",
        longitude="77.882500",
        primary_category="heritage",
        secondary_categories=("culture", "wellness"),
        interest_tags=("temple", "dravidian-architecture", "darshan", "malur", "chikka-tirupathi"),
        search_aliases=("Chikka Tirupati", "Sri Prasanna Venkataramana Swamy Temple"),
        themes=("Heritage & Architecture", "Spirituality"),
        attraction_type="Dravidian Pilgrimage Temple",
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
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Chikka Tirupathi outing verified for CRAYZME.",
        safety_information="Weekends and festival days can be crowded; arrive early.",
        how_to_reach="Chikka Tirupathi, along the Sarjapur–Malur / Hoskote–Malur corridor.",
        public_transport_guidance="KSRTC/BMTC buses toward Malur / Chikka Tirupathi.",
        diy_instructions="Visit early morning for peaceful darshan and architecture viewing.",
        best_time_to_visit="7:00 AM – 11:30 AM",
        source_title="Chikka Tirupathi Temple Visitor Info",
    ),
    VerifiedHoskoteSpec(
        slug="saptamatha-temple-hoskote",
        title="Saptamatha Temple",
        short_description=(
            "Local Hoskote shrine dedicated to the traditions of the seven divine mother "
            "goddesses."
        ),
        detailed_description=(
            "Discover the traditions and local spirituality associated with the seven divine "
            "mother goddesses at Saptamatha Temple in Hoskote."
        ),
        locality="Hoskote",
        location_name="Saptamatha Temple, Hoskote, Bengaluru Rural",
        latitude="13.071500",
        longitude="77.796000",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("temple", "saptamatha", "local-spirituality", "hoskote"),
        search_aliases=("Sapta Matha Temple Hoskote",),
        themes=("Spirituality",),
        attraction_type="Local Shrine",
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
        verification_notes="User-curated Hoskote Saptamatha shrine verified for CRAYZME.",
        safety_information="Follow local temple etiquette.",
        how_to_reach="Hoskote Town.",
        public_transport_guidance="Short auto from Hoskote Bus Stand.",
        best_time_to_visit="7:30 AM – 11:00 AM or 5:30 PM – 8:00 PM",
        source_title="Hoskote Local Spirituality Guide",
    ),
    VerifiedHoskoteSpec(
        slug="hoskote-food-street",
        title="Hoskote Food Street",
        short_description=(
            "Evening outing in Hoskote for regional street food, traditional snacks, and local "
            "delicacies."
        ),
        detailed_description=(
            "Explore regional street food, traditional Karnataka snacks, and local evening "
            "delicacies along Hoskote Food Street."
        ),
        locality="Hoskote",
        location_name="Hoskote Food Street, Hoskote, Bengaluru Rural",
        latitude="13.070800",
        longitude="77.798800",
        primary_category="food",
        secondary_categories=("local-exploration", "social-experiences"),
        interest_tags=("street-food", "snacks", "evening-food", "culinary", "hoskote"),
        search_aliases=("Hoskote Street Food", "Hoskote Evening Food"),
        themes=("Food & Culinary Culture",),
        attraction_type="Evening Street Food Stretch",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=15000,
        cost_max_minor=50000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "BIKE", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Hoskote evening food outing verified for CRAYZME.",
        safety_information="Choose busy, freshly prepared stalls; carry cash/UPI.",
        how_to_reach="Central Hoskote Town.",
        public_transport_guidance="Buses to Hoskote + short walk.",
        best_time_to_visit="6:00 PM – 9:30 PM",
        source_title="Hoskote Culinary & Street Food Guide",
    ),
    VerifiedHoskoteSpec(
        slug="hoskote-countryside-photography-trail",
        title="Hoskote countryside photography trail",
        short_description=(
            "DIY 2–3 hour trail along public rural roads around Hoskote for landscape "
            "photography, village architecture, and cycling."
        ),
        detailed_description=(
            "Follow low-traffic public countryside roads around Hoskote for rural landscape "
            "photography, seasonal crop observation, village architecture, and scenic cycling."
        ),
        locality="Hoskote",
        location_name="Hoskote Countryside Public Roads, Bengaluru Rural",
        latitude="13.085000",
        longitude="77.810000",
        primary_category="photography",
        secondary_categories=("nature", "local-exploration", "wellness"),
        interest_tags=(
            "countryside",
            "rural-photography",
            "cycling",
            "village-architecture",
            "hoskote",
        ),
        search_aliases=("Hoskote Cycling Trail", "Hoskote Rural Photography"),
        themes=("Rural & Agricultural Exploration", "Photography", "Walking & Cycling"),
        attraction_type="Countryside Photography & Cycling Route",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("BIKE", "CAR"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated public-road countryside trail verified for CRAYZME.",
        safety_information="Stay on public roads; farm entry requires landowner permission.",
        how_to_reach="Rural roads east/north of Hoskote Lake.",
        public_transport_guidance="Best explored by bicycle or car/two-wheeler.",
        diy_instructions="Start at sunrise for soft light across farmlands and village lanes.",
        best_time_to_visit="6:00 AM – 9:00 AM",
        what_to_carry=("Camera", "Water", "Sun protection"),
        source_title="Hoskote Countryside Exploration Guide",
    ),
    VerifiedHoskoteSpec(
        slug="avati-betta",
        title="Avati Betta",
        short_description=(
            "Lesser-known hill-temple outing near Devanahalli with a stepped ascent, scenic "
            "views, and landscape photography."
        ),
        detailed_description=(
            "Climb the stone-stepped trail up Avati Betta (Thimmarayaswamy Betta) for wide "
            "countryside views, a peaceful hilltop shrine, and morning landscape photography."
        ),
        locality="Avati",
        location_name="Avati Betta (Thimmarayaswamy Betta), Devanahalli Taluk",
        latitude="13.285200",
        longitude="77.721500",
        primary_category="adventure",
        secondary_categories=("nature", "heritage", "photography"),
        interest_tags=("hill-trek", "temple-hill", "viewpoint", "photography", "avati-betta"),
        search_aliases=("Thimmarayaswamy Betta", "Avati Hills"),
        themes=("Nature & Biodiversity", "Heritage & Architecture"),
        attraction_type="Hilltop Temple Trek",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("CAR", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated extended weekend hill-temple outing verified for CRAYZME.",
        safety_information="Wear grippy shoes for stone steps; start early to avoid midday heat.",
        how_to_reach="Off NH-44 (Bellary Road) north of Devanahalli.",
        public_transport_guidance="Car/bike recommended via Devanahalli.",
        diy_instructions="Ascend the stepped path early morning and enjoy panoramic views.",
        best_time_to_visit="6:00 AM – 9:00 AM",
        what_to_carry=("Water bottle", "Sports shoes", "Camera"),
        source_title="Karnataka Tourism / Avati Betta Guide",
    ),
    VerifiedHoskoteSpec(
        slug="someshwara-temple-kolar",
        title="Someshwara Temple",
        short_description=(
            "Vijayanagara-era temple in Kolar showcasing intricate stone craftsmanship and "
            "traditional architecture."
        ),
        detailed_description=(
            "Explore Vijayanagara-era stone craftsmanship, ornate kalyana mantapa pillars, and "
            "traditional temple architecture at Someshwara Temple in Kolar."
        ),
        locality="Kolar",
        location_name="Someshwara Temple, Kolar, Karnataka",
        latitude="13.136200",
        longitude="78.129200",
        primary_category="heritage",
        secondary_categories=("culture", "photography"),
        interest_tags=("temple", "vijayanagara-architecture", "stone-carving", "kolar"),
        search_aliases=("Someshwara Temple Kolar", "Kolar Someshwara"),
        themes=("Heritage & Architecture", "Spirituality"),
        attraction_type="Vijayanagara-Era Heritage Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "BUS", "BIKE"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Kolar Vijayanagara temple verified for CRAYZME.",
        safety_information="Observe heritage monument & temple etiquette.",
        how_to_reach="Kolar Town, ~45 km east of Hoskote along NH-75.",
        public_transport_guidance="KSRTC buses from Bengaluru / Hoskote to Kolar.",
        diy_instructions="Pair with nearby Kolaramma Temple for a Kolar heritage half-day.",
        best_time_to_visit="7:00 AM – 12:00 PM or 4:00 PM – 7:00 PM",
        source_title="Karnataka Tourism — Someshwara Temple Kolar",
    ),
    VerifiedHoskoteSpec(
        slug="kolaramma-temple-kolar",
        title="Kolaramma Temple",
        short_description=(
            "Ganga and Chola-era heritage temple in Kolar featuring historical stone "
            "inscriptions."
        ),
        detailed_description=(
            "Discover Ganga and Chola-era architectural heritage and ancient Tamil/Kannada "
            "inscriptions at the historic Kolaramma Temple in Kolar."
        ),
        locality="Kolar",
        location_name="Kolaramma Temple, Kolar, Karnataka",
        latitude="13.137800",
        longitude="78.128000",
        primary_category="heritage",
        secondary_categories=("culture", "photography"),
        interest_tags=("temple", "ganga-dynasty", "chola-architecture", "inscriptions", "kolar"),
        search_aliases=("Kolaramma Temple Kolar",),
        themes=("Heritage & Architecture", "Spirituality"),
        attraction_type="Ganga & Chola-Era Heritage Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "BUS", "BIKE"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Kolar Ganga/Chola heritage temple verified for CRAYZME.",
        safety_information="Protected heritage monument; avoid touching ancient inscriptions.",
        how_to_reach="Near Someshwara Temple, Kolar Town.",
        public_transport_guidance="KSRTC buses to Kolar + short walk/auto.",
        diy_instructions="Walk around the outer prakara to view the historical inscriptions.",
        best_time_to_visit="8:00 AM – 12:00 PM or 4:00 PM – 6:30 PM",
        source_title="ASI / Karnataka Heritage — Kolaramma Temple",
    ),
)

_PROMOTE_SLUGS: tuple[str, ...] = (
    "antaragange",
    "devanahalli-fort",
    "bhoga-nandeeshwara-temple",
    "hoskote-biryani-experience-8",
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in HOSKOTE_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified Hoskote-area experience provider.",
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
        exp.verification_scope = "Curated Hoskote & Eastern Karnataka verified expansion"
        exp.publication_decision_reason = "Verified Hoskote-area experience expansion."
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
            existing.publication_decision_reason = "Verified Hoskote extended weekend expansion."
            updated += 1

    db.commit()
    return {"created": created, "updated": updated, "total_specs": len(HOSKOTE_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("Hoskote seed result:", res)
    engine.dispose()
