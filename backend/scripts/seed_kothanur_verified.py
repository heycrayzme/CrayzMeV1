"""Idempotent seeder for verified Kothanur & North Bengaluru (560077) experiences."""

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
class VerifiedKothanurSpec:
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


KOTHANUR_SPECS: tuple[VerifiedKothanurSpec, ...] = (
    VerifiedKothanurSpec(
        slug="nagareshwara-nagenahalli-lake",
        title="Nagareshwara Nagenahalli Lake",
        short_description=(
            "Sunrise photography, bird observation, lakeside walking, and quiet nature breaks "
            "near Devin Paradise Enclave."
        ),
        detailed_description=(
            "Take a peaceful 45–60 minute morning walk at Nagareshwara Nagenahalli Lake for "
            "sunrise photography, birdwatching, and a quiet hyperlocal nature break."
        ),
        locality="Nagenahalli",
        location_name="Nagareshwara Nagenahalli Lake, Devin Paradise Enclave, Bengaluru",
        latitude="13.073200",
        longitude="77.624500",
        primary_category="nature",
        secondary_categories=("photography", "wildlife", "wellness"),
        interest_tags=("lake", "sunrise-photography", "birdwatching", "walking", "nagenahalli"),
        search_aliases=("Nagenahalli Lake", "Devin Paradise Lake"),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Neighbourhood Lake",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("AUTO_CAB", "BIKE", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Nagenahalli Lake DIY outing verified for CRAYZME.",
        safety_information="Use public perimeter paths during daylight.",
        how_to_reach="Devin Paradise Enclave, Kothanur / Nagenahalli.",
        public_transport_guidance="Auto/cab from Kothanur or Kogilu Cross.",
        diy_instructions="Walk the lakeside bund around sunrise.",
        best_time_to_visit="6:00 AM – 8:30 AM",
        source_title="Nagareshwara Nagenahalli Lake Public Info",
    ),
    VerifiedKothanurSpec(
        slug="hennuru-lake-bio-diversity-park",
        title="Hennuru Lake Bio-diversity Park",
        short_description=(
            "Discover native trees, medicinal plants, butterflies, and urban biodiversity near "
            "HBR Layout."
        ),
        detailed_description=(
            "Explore native tree groves, medicinal plants, butterflies, and urban biodiversity "
            "at Hennuru Lake Bio-diversity Park near HBR Layout (confirm access during any "
            "redevelopment work)."
        ),
        locality="HBR Layout",
        location_name="Hennuru Lake Bio-diversity Park, HBR Layout, Bengaluru",
        latitude="13.035500",
        longitude="77.638200",
        primary_category="nature",
        secondary_categories=("wildlife", "photography", "wellness"),
        interest_tags=("biodiversity", "native-trees", "medicinal-plants", "butterflies", "hbr-layout"),
        search_aliases=("Hennur Biodiversity Park", "Hennuru Lake Park"),
        themes=("Nature & Biodiversity",),
        attraction_type="Urban Biodiversity Park",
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
        verification_notes="User-curated HBR Layout biodiversity park verified; check redevelopment access.",
        safety_information="Confirm public gate access if maintenance or redevelopment is ongoing.",
        how_to_reach="HBR Layout / Hennur Cross, off Outer Ring Road.",
        public_transport_guidance="BMTC buses to Hennur Cross / HBR Layout.",
        best_time_to_visit="6:30 AM – 9:30 AM",
        source_title="Hennuru Lake Bio-diversity Park Info",
    ),
    VerifiedKothanurSpec(
        slug="kothanur-park",
        title="Kothanur Park",
        short_description=(
            "Morning fitness, outdoor exercise, family walks, and short mindfulness sessions on "
            "Hill Station Cross Road, Kothanur."
        ),
        detailed_description=(
            "Enjoy a refreshing 30–60 minute morning fitness walk, outdoor exercise, or family "
            "stroll at Kothanur Park."
        ),
        locality="Kothanur",
        location_name="Kothanur Park, Hill Station Cross Road, Kothanur, Bengaluru",
        latitude="13.059800",
        longitude="77.643500",
        primary_category="wellness",
        secondary_categories=("nature", "local-exploration"),
        interest_tags=("fitness-walk", "mindfulness", "family-park", "kothanur"),
        search_aliases=("Hill Station Cross Road Park", "Kothanur Neighbourhood Park"),
        themes=("Fitness & Endurance", "Wellness & Mindfulness"),
        attraction_type="Neighbourhood Fitness Park",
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
        verification_notes="User-curated Kothanur park verified for CRAYZME.",
        safety_information="Visit during standard morning/evening park hours.",
        how_to_reach="Hill Station Cross Road, Kothanur (PIN 560077).",
        public_transport_guidance="BMTC buses to Kothanur + short walk.",
        best_time_to_visit="6:00 AM – 9:00 AM or 4:30 PM – 6:30 PM",
        source_title="Kothanur Park Local Directory",
    ),
    VerifiedKothanurSpec(
        slug="krantiveera-sangolli-rayanna-park-chelkere",
        title="Krantiveera Sangolli Rayanna Park (Chelkere)",
        short_description=(
            "Explore neighbourhood greenery and the adjoining Chelkere wetland environment in "
            "Hennur Gardens."
        ),
        detailed_description=(
            "Take a 45–60 minute DIY walk at Krantiveera Sangolli Rayanna Park in Chelkere, "
            "enjoying shaded greenery and views of the adjoining wetland."
        ),
        locality="Chelkere",
        location_name="Krantiveera Sangolli Rayanna Park, Chelkere, Hennur Gardens, Bengaluru",
        latitude="13.030800",
        longitude="77.646800",
        primary_category="nature",
        secondary_categories=("wellness", "local-exploration"),
        interest_tags=("park", "wetland", "walking", "greenery", "chelkere"),
        search_aliases=("Chelkere Park", "Sangolli Rayanna Park Chelkere"),
        themes=("Nature & Biodiversity", "Wellness & Mindfulness"),
        attraction_type="Neighbourhood Park & Wetland Edge",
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
        verification_notes="User-curated Chelkere park verified for CRAYZME.",
        safety_information="Use designated park paths during open hours.",
        how_to_reach="Chelkere / Hennur Gardens, off Outer Ring Road.",
        public_transport_guidance="BMTC buses to Kalyan Nagar / Chelkere.",
        best_time_to_visit="6:30 AM – 9:00 AM or 4:30 PM – 6:30 PM",
        source_title="Chelkere Park Public Info",
    ),
    VerifiedKothanurSpec(
        slug="langur-climbing-academy-kothanur",
        title="Langur Climbing Academy",
        short_description=(
            "Kothanur climbing facility for beginner rock climbing, bouldering, rope climbing, "
            "speed climbing, and climbing fitness."
        ),
        detailed_description=(
            "Train in beginner rock climbing, bouldering, top-rope climbing, speed climbing, and "
            "climbing fitness at Langur Climbing Academy in Esther Harmony Estates, Kothanur."
        ),
        locality="Kothanur",
        location_name="Langur Climbing Academy, Esther Harmony Estates, Kothanur, Bengaluru",
        latitude="13.058500",
        longitude="77.646200",
        primary_category="adventure",
        secondary_categories=("wellness", "social-experiences"),
        interest_tags=(
            "rock-climbing",
            "bouldering",
            "rope-climbing",
            "speed-climbing",
            "kothanur",
        ),
        search_aliases=("Langur Climbing", "Kothanur Climbing Gym", "Bouldering Kothanur"),
        themes=("Adventure & Sports", "Fitness & Endurance"),
        attraction_type="Climbing & Bouldering Academy",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=150000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("AUTO_CAB", "CAR", "BIKE", "BUS"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Kothanur climbing academy verified; contact 98862 22258.",
        safety_information="Follow instructor belay checks and safety orientation.",
        how_to_reach="Esther Harmony Estates, Kothanur (560077).",
        public_transport_guidance="Auto/cab from Hennur Cross or Kothanur.",
        booking_instructions="Call 98862 22258 to confirm session slots, gear rental, and pricing.",
        what_to_carry=("Athletic clothes", "Water bottle"),
        provider_name="Langur Climbing Academy",
        source_title="Langur Climbing Academy Listing (Contact: 98862 22258)",
    ),
    VerifiedKothanurSpec(
        slug="hennur-countryside-cycling-trail",
        title="Hennur countryside cycling trail",
        short_description=(
            "Guided 25 km cycling experience through rural landscapes, farms, and bamboo groves "
            "around Hennur (3 hours, listed ₹2,700 + taxes)."
        ),
        detailed_description=(
            "Ride a guided 25 km countryside cycling trail past rural landscapes, farms, and "
            "bamboo groves in North Bengaluru's Hennur corridor."
        ),
        locality="Hennur",
        location_name="Hennur Countryside Cycling Trail Start, Hennur–Bagalur Road, Bengaluru",
        latitude="13.062000",
        longitude="77.649000",
        primary_category="adventure",
        secondary_categories=("nature", "wellness"),
        interest_tags=("cycling", "guided-ride", "countryside", "bamboo-groves", "hennur"),
        search_aliases=("Hennur Cycling Trail", "Pedal in Tandem Hennur"),
        themes=("Adventure & Sports", "Fitness & Endurance"),
        attraction_type="Guided Countryside Cycling Tour",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=270000,
        cost_max_minor=320000,
        duration_min=180,
        duration_max=210,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated guided 25 km cycling trail verified (₹2,700 + taxes).",
        safety_information="Helmet required; suitable for riders comfortable with 25 km distance.",
        how_to_reach="Hennur–Bagalur corridor, North Bengaluru.",
        public_transport_guidance="Cab/auto to start point; confirm bike inclusion.",
        booking_instructions="Book via iamalive.app/experiences/hennur-cycling-trail.",
        best_time_to_visit="Early morning (6:00 AM start)",
        what_to_carry=("Water bottle", "Sunscreen", "Sports shoes"),
        provider_name="Pedal In Tandem / IamAlive",
        provider_website="https://www.iamalive.app/experiences/hennur-cycling-trail",
        source_title="IamAlive — Hennur Countryside Cycling Trail",
        source_url="https://www.iamalive.app/experiences/hennur-cycling-trail",
    ),
    VerifiedKothanurSpec(
        slug="agon-sports-kothanur",
        title="Agon Sports",
        short_description=(
            "Swimming lessons and multisport skill development (badminton, table tennis, "
            "snooker) around Kothanur / Hennur."
        ),
        detailed_description=(
            "Build swimming, badminton, or table tennis skills through recreational sessions or "
            "coaching programmes at Agon Sports."
        ),
        locality="Kothanur",
        location_name="Agon Sports, Kothanur / Hennur Road, Bengaluru",
        latitude="13.061500",
        longitude="77.648500",
        primary_category="wellness",
        secondary_categories=("adventure", "social-experiences"),
        interest_tags=("swimming", "badminton", "table-tennis", "sports-coaching", "kothanur"),
        search_aliases=("Agon Sports Kothanur", "Swimming Lessons Kothanur"),
        themes=("Fitness & Endurance", "Adventure & Sports"),
        attraction_type="Multisport & Swimming Facility",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=30000,
        cost_max_minor=150000,
        duration_min=60,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FAMILY", "FRIENDS"),
        transport_options=("AUTO_CAB", "CAR", "BUS"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated multisport & swimming facility verified; 90351 23123.",
        safety_information="Confirm pool attire, coaching slots, and pay-and-play availability.",
        how_to_reach="Kothanur / Hennur corridor.",
        public_transport_guidance="Auto/cab from Hennur Cross or Kothanur.",
        booking_instructions="Check agonsports.in or call 90351 23123 for slot options.",
        what_to_carry=("Swimwear / sports attire", "Non-marking court shoes"),
        provider_name="Agon Sports",
        provider_website="https://agonsports.in",
        source_title="Agon Sports Official Website (Contact: 90351 23123)",
        source_url="https://agonsports.in",
    ),
    VerifiedKothanurSpec(
        slug="hennur-bamboo-ultra-trail-running",
        title="Hennur Bamboo Ultra trail-running experience",
        short_description=(
            "Endurance trail-running experience and organised ultra-running events in the "
            "Hennur countryside."
        ),
        detailed_description=(
            "Train for endurance trail running or participate in an organised trail-running "
            "event through the Hennur bamboo groves and countryside (event schedule dependent)."
        ),
        locality="Hennur",
        location_name="Hennur Bamboo Ultra Route, Hennur–Bagalur Corridor, Bengaluru",
        latitude="13.064500",
        longitude="77.651200",
        primary_category="adventure",
        secondary_categories=("wellness", "nature"),
        interest_tags=("trail-running", "ultra-running", "endurance", "marathon", "hennur"),
        search_aliases=("Hennur Bamboo Ultra", "Bamboo Ultra Trail Run"),
        themes=("Fitness & Endurance", "Adventure & Sports"),
        attraction_type="Organised Trail-Running Event",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=100000,
        cost_max_minor=350000,
        duration_min=120,
        duration_max=360,
        difficulty=ExperienceDifficulty.CHALLENGING,
        suitable_companions=("SOLO", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated event-based trail run verified; confirm event calendar.",
        safety_information="Event-based endurance run; confirm race dates, hydration, and permits.",
        how_to_reach="Hennur–Bagalur Road trailhead.",
        public_transport_guidance="Cab/car to race start zone.",
        booking_instructions="Confirm upcoming edition dates and register with the race organiser.",
        best_time_to_visit="Scheduled race mornings",
        what_to_carry=("Trail running shoes", "Hydration vest"),
        source_title="Hennur Bamboo Ultra Event Records",
    ),
    VerifiedKothanurSpec(
        slug="just-about-art-llp-kothanur",
        title="Just About Art LLP",
        short_description=(
            "Anjanappa Layout, Kothanur studio for woodworking, wood carving, canvas & "
            "watercolour painting, string art, crochet, and pottery."
        ),
        detailed_description=(
            "Explore hands-on woodworking, wood carving, canvas painting, watercolour, string "
            "art, knitting, crochet, and pottery workshops at Just About Art LLP in Kothanur."
        ),
        locality="Kothanur",
        location_name="Just About Art LLP, Anjanappa Layout, Kothanur, Bengaluru",
        latitude="13.058200",
        longitude="77.644800",
        primary_category="creative-experiences",
        secondary_categories=("culture", "wellness"),
        interest_tags=(
            "woodworking",
            "wood-carving",
            "painting",
            "watercolour",
            "crochet",
            "pottery",
            "string-art",
        ),
        search_aliases=("Just About Art Kothanur", "Woodworking Kothanur", "Wood Carving"),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Multi-Craft & Woodworking Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=250000,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("AUTO_CAB", "BUS", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Kothanur woodworking & art studio verified; 91871 15927.",
        safety_information="Follow tool safety guidance during woodworking and carving sessions.",
        how_to_reach="Anjanappa Layout, Kothanur (560077).",
        public_transport_guidance="Auto/cab from Hennur Cross or Kothanur Main Road.",
        booking_instructions="Call 91871 15927 to book a woodworking or craft workshop.",
        provider_name="Just About Art LLP",
        source_title="Just About Art LLP Listing (Contact: 91871 15927)",
    ),
    VerifiedKothanurSpec(
        slug="mining-minds-hennur-bagalur",
        title="Mining Minds",
        short_description=(
            "Hennur–Bagalur Road children's creative learning, activity workshops, music, and "
            "art-based skill development."
        ),
        detailed_description=(
            "Hosted children's creative learning studio on Hennur–Bagalur Main Road offering "
            "music, art, and hands-on activity workshops."
        ),
        locality="Kothanur",
        location_name="Mining Minds, Hennur–Bagalur Main Road, Bengaluru",
        latitude="13.063800",
        longitude="77.647800",
        primary_category="creative-experiences",
        secondary_categories=("music-entertainment", "social-experiences"),
        interest_tags=("kids-workshops", "art", "music", "creative-learning", "kothanur"),
        search_aliases=("Mining Minds Hennur", "Kids Art Workshop Kothanur"),
        themes=("Family & Children's Activities", "Creative Arts & Craftsmanship"),
        attraction_type="Children's Creative Learning Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=150000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY",),
        transport_options=("CAR", "AUTO_CAB", "BUS"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated children's workshop verified; contact 81233 54409.",
        safety_information="Designed for children; confirm age group and batch timings.",
        how_to_reach="Hennur–Bagalur Main Road, Kothanur.",
        public_transport_guidance="Auto/cab along Hennur–Bagalur Main Road.",
        booking_instructions="Call 81233 54409 to confirm upcoming children's workshops.",
        provider_name="Mining Minds",
        source_title="Mining Minds Listing (Contact: 81233 54409)",
    ),
    VerifiedKothanurSpec(
        slug="aura-kalari-chikkagubbi",
        title="Aura Kalari",
        short_description=(
            "Unconventional rustic retreat in Chikkagubbi for Kalaripayattu, yoga, meditation, "
            "art, storytelling, and treehouse stays."
        ),
        detailed_description=(
            "Arrange bespoke experiences at Aura Kalari in Maple Meadows, Chikkagubbi — from "
            "Kalaripayattu martial arts, yoga, and meditation to art, book-reading circles, and "
            "mud-house / treehouse retreats."
        ),
        locality="Chikkagubbi",
        location_name="Aura Kalari, Maple Meadows, Chikkagubbi, Bengaluru",
        latitude="13.079200",
        longitude="77.661800",
        primary_category="wellness",
        secondary_categories=("culture", "adventure", "creative-experiences"),
        interest_tags=(
            "kalaripayattu",
            "yoga",
            "meditation",
            "storytelling",
            "treehouse",
            "chikkagubbi",
        ),
        search_aliases=("Aura Kalari Chikkagubbi", "Kalaripayattu Bangalore"),
        themes=("Wellness & Mindfulness", "Unconventional Stays"),
        attraction_type="Rustic Martial Arts & Wellness Retreat",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=100000,
        cost_max_minor=500000,
        duration_min=120,
        duration_max=360,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("CAR", "AUTO_CAB", "BIKE"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Chikkagubbi retreat verified; arrange activities with host.",
        safety_information="Activities and stays must be pre-arranged directly with the host.",
        how_to_reach="Maple Meadows, Chikkagubbi, off Hennur–Bagalur Road.",
        public_transport_guidance="Auto/cab from Kothanur / Hennur–Bagalur Road.",
        booking_instructions="Contact the Aura Kalari host in advance to arrange workshops or stays.",
        provider_name="Aura Kalari",
        source_title="Aura Kalari Chikkagubbi Listing",
    ),
    VerifiedKothanurSpec(
        slug="play-and-party-kothanur",
        title="Play and Party",
        short_description=(
            "Indoor adventure play, children's craft sessions, and supervised recreational "
            "activities in Kothanur / Hennur."
        ),
        detailed_description=(
            "Enjoy indoor adventure play zones, kids' craft sessions, and supervised group "
            "activities at Play and Party in Kothanur."
        ),
        locality="Kothanur",
        location_name="Play and Party, Hennur / Kothanur, Bengaluru",
        latitude="13.055800",
        longitude="77.646200",
        primary_category="social-experiences",
        secondary_categories=("adventure", "creative-experiences"),
        interest_tags=("indoor-play", "kids-crafts", "family-fun", "kothanur"),
        search_aliases=("Play and Party Kothanur", "Play and Party Hennur"),
        themes=("Family & Children's Activities",),
        attraction_type="Indoor Kids Adventure & Craft Zone",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=40000,
        cost_max_minor=120000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY",),
        transport_options=("CAR", "AUTO_CAB", "BUS"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Kothanur kids play & craft hub verified; 79758 23623.",
        safety_information="Supervised indoor play; socks required in soft-play areas.",
        how_to_reach="Hennur / Kothanur Main Road.",
        public_transport_guidance="Auto/cab from Hennur Cross.",
        booking_instructions="Visit playandparty.in/hennur/ or call 79758 23623.",
        what_to_carry=("Socks for kids",),
        provider_name="Play and Party",
        provider_website="https://playandparty.in/hennur/",
        source_title="Play and Party Official Website (Contact: 79758 23623)",
        source_url="https://playandparty.in/hennur/",
    ),
    VerifiedKothanurSpec(
        slug="venugopala-swamy-temple-kothanur",
        title="Venugopala Swamy Temple",
        short_description=(
            "Explore local Krishna worship traditions, devotional rituals, and neighbourhood "
            "temple culture in Kothanur."
        ),
        detailed_description=(
            "Spend 20–40 minutes at Venugopala Swamy Temple in Kothanur experiencing local "
            "Krishna devotional traditions and community temple architecture."
        ),
        locality="Kothanur",
        location_name="Venugopala Swamy Temple, Kothanur, Bengaluru",
        latitude="13.060200",
        longitude="77.644200",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("temple", "krishna-temple", "local-culture", "kothanur"),
        search_aliases=("Venugopala Swamy Kothanur",),
        themes=("Spirituality & Culture",),
        attraction_type="Neighbourhood Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=20,
        duration_max=40,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("WALK", "AUTO_CAB", "BUS"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Kothanur neighbourhood temple verified for CRAYZME.",
        safety_information="Follow standard temple footwear and dress etiquette.",
        how_to_reach="Kothanur Village, North Bengaluru (560077).",
        public_transport_guidance="BMTC buses to Kothanur.",
        best_time_to_visit="7:00 AM – 11:00 AM or 6:00 PM – 8:30 PM",
        source_title="Kothanur Temple Directory",
    ),
    VerifiedKothanurSpec(
        slug="sri-kalabhairaveshwara-temple-kothanuru",
        title="Sri Kalabhairaveshwara Temple Kothanuru",
        short_description=(
            "Explore spiritual traditions connected with Kalabhairava worship on Kothanur Main "
            "Road."
        ),
        detailed_description=(
            "Visit Sri Kalabhairaveshwara Temple on Kothanur Main Road for a 30–45 minute quiet "
            "cultural and devotional outing."
        ),
        locality="Kothanur",
        location_name="Sri Kalabhairaveshwara Temple, Kothanur Main Road, Bengaluru",
        latitude="13.061000",
        longitude="77.645500",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("temple", "kalabhairava", "spiritual", "kothanur"),
        search_aliases=("Kalabhairaveshwara Temple Kothanur",),
        themes=("Spirituality & Culture",),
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
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Kothanur Main Road temple verified for CRAYZME.",
        safety_information="Observe temple etiquette.",
        how_to_reach="Kothanur Main Road (560077).",
        public_transport_guidance="BMTC buses to Kothanur.",
        best_time_to_visit="7:00 AM – 11:00 AM or 5:30 PM – 8:00 PM",
        source_title="Kothanur Temple Directory",
    ),
    VerifiedKothanurSpec(
        slug="shri-byrathi-ayyappaswamy-temple",
        title="Shri Byrathi Ayyappaswamy Temple",
        short_description=(
            "Experience Ayyappa devotional traditions and temple rituals along Doddagubbi Main "
            "Road in Byrathi."
        ),
        detailed_description=(
            "Visit Shri Byrathi Ayyappaswamy Temple on Doddagubbi Main Road for traditional "
            "Ayyappa rituals and calm neighbourhood temple ambience."
        ),
        locality="Byrathi",
        location_name="Shri Byrathi Ayyappaswamy Temple, Doddagubbi Main Road, Byrathi, Bengaluru",
        latitude="13.063500",
        longitude="77.660200",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("temple", "ayyappa-temple", "rituals", "byrathi"),
        search_aliases=("Byrathi Ayyappa Temple",),
        themes=("Spirituality & Culture",),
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
        transport_options=("AUTO_CAB", "BUS", "CAR"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Byrathi temple verified for CRAYZME.",
        safety_information="Follow temple dress and footwear norms.",
        how_to_reach="Doddagubbi Main Road, Byrathi.",
        public_transport_guidance="Auto/cab from Kothanur or Byrathi Cross.",
        best_time_to_visit="6:30 AM – 10:30 AM or 6:00 PM – 8:30 PM",
        source_title="Byrathi Temple Directory",
    ),
    VerifiedKothanurSpec(
        slug="sri-devi-temple-kothanur",
        title="Sri Devi Temple",
        short_description=(
            "Peaceful 30–45 minute spiritual outing in Indradhanush Layout featuring multiple "
            "shrines and local traditions."
        ),
        detailed_description=(
            "Visit Sri Devi Temple in Indradhanush Layout, Kothanur for a peaceful spiritual "
            "outing across multiple shrines."
        ),
        locality="Kothanur",
        location_name="Sri Devi Temple, Indradhanush Layout, Kothanur, Bengaluru",
        latitude="13.056500",
        longitude="77.642200",
        primary_category="heritage",
        secondary_categories=("culture", "wellness"),
        interest_tags=("temple", "devi-temple", "spiritual", "indradhanush-layout", "kothanur"),
        search_aliases=("Sri Devi Temple Indradhanush Layout",),
        themes=("Spirituality & Culture",),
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
        transport_options=("WALK", "AUTO_CAB", "BUS"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Indradhanush Layout temple verified for CRAYZME.",
        safety_information="Remove footwear outside the sanctum.",
        how_to_reach="Indradhanush Layout, Kothanur (560077).",
        public_transport_guidance="Auto/cab or walk from Kothanur Main Road.",
        best_time_to_visit="7:00 AM – 11:00 AM or 5:30 PM – 8:00 PM",
        source_title="Indradhanush Layout Temple Info",
    ),
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in KOTHANUR_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    website=spec.provider_website,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified Kothanur-area experience provider.",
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
        exp.verification_scope = "Curated Kothanur (~15 km) verified expansion"
        exp.publication_decision_reason = "Verified Kothanur-area experience expansion."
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
    return {"created": created, "updated": updated, "total_specs": len(KOTHANUR_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("Kothanur seed result:", res)
    engine.dispose()
