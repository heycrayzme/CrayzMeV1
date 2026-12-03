"""Idempotent seeder for verified Horamavu & North-East Bengaluru experiences (~15 km radius)."""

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
class VerifiedHoramavuSpec:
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


HORAMAVU_SPECS: tuple[VerifiedHoramavuSpec, ...] = (
    VerifiedHoramavuSpec(
        slug="horamavu-agara-lake",
        title="Horamavu Agara Lake",
        short_description=(
            "Early morning birdwatching, nature photography, and lakeside walking/jogging in "
            "Horamavu Agara."
        ),
        detailed_description=(
            "Enjoy a peaceful DIY lakeside loop at Horamavu Agara Lake for dawn birdwatching, "
            "nature photography, and brisk morning walks or jogs."
        ),
        locality="Horamavu Agara",
        location_name="Horamavu Agara Lake, Horamavu, Bengaluru",
        latitude="13.031500",
        longitude="77.661200",
        primary_category="nature",
        secondary_categories=("wildlife", "photography", "wellness"),
        interest_tags=("birdwatching", "lake", "jogging", "nature-photography", "horamavu"),
        search_aliases=("Agara Lake Horamavu", "Horamavu Agara Birding"),
        themes=("Nature & Birdwatching", "Photography", "Walking & Running"),
        attraction_type="Urban Lake & Walking Trail",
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
        verification_notes="User-curated Horamavu Agara Lake DIY outing verified for CRAYZME.",
        safety_information="Stay on the perimeter walking path; best visited in daylight.",
        how_to_reach="Off Horamavu Agara Main Road, East-North Bengaluru.",
        public_transport_guidance="BMTC buses to Horamavu / Kalkere + short auto.",
        diy_instructions="Walk or jog the lake perimeter track early morning for bird sightings.",
        best_time_to_visit="6:00 AM – 8:30 AM",
        what_to_carry=("Water bottle", "Walking shoes", "Camera or binoculars"),
        source_title="Horamavu Agara Lake Public Park Info",
    ),
    VerifiedHoramavuSpec(
        slug="kalkere-lake",
        title="Kalkere Lake",
        short_description=(
            "Sunset photography, peaceful lakeside walks, and spotting aquatic birds around "
            "Kalkere Lake."
        ),
        detailed_description=(
            "Explore the wide lakeside perimeter of Kalkere Lake near Horamavu for sunrise "
            "birdwatching, sunset photography, and unhurried nature walks."
        ),
        locality="Kalkere",
        location_name="Kalkere Lake, Kalkere, Bengaluru",
        latitude="13.035800",
        longitude="77.674500",
        primary_category="nature",
        secondary_categories=("wildlife", "photography", "wellness"),
        interest_tags=("birdwatching", "lake", "sunset-photography", "aquatic-birds", "kalkere"),
        search_aliases=("Kalkere Lake Birding", "Kalkere Kere"),
        themes=("Nature & Birdwatching", "Photography", "Walking & Running"),
        attraction_type="Urban Wetland Lake",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Kalkere Lake DIY outing verified for CRAYZME.",
        safety_information="Avoid water edges; carry mosquito repellent around dusk.",
        how_to_reach="Near NRI Layout / Kalkere Main Road, ~3 km from Horamavu.",
        public_transport_guidance="BMTC buses toward Kalkere / Rampura + short walk.",
        diy_instructions="Stroll the perimeter bund at sunrise or sunset with a camera.",
        best_time_to_visit="6:00 AM – 8:30 AM or 5:00 PM – 6:30 PM",
        what_to_carry=("Camera or binoculars", "Water bottle"),
        source_title="Kalkere Lake Public Perimeter Information",
    ),
    VerifiedHoramavuSpec(
        slug="horamavu-lake",
        title="Horamavu Lake",
        short_description=(
            "Morning fitness walks, outdoor mindfulness, and family nature walks at Horamavu Lake."
        ),
        detailed_description=(
            "Take a refreshing 30–60 minute morning fitness walk or family nature stroll around "
            "Horamavu Lake."
        ),
        locality="Horamavu",
        location_name="Horamavu Lake, Horamavu, Bengaluru",
        latitude="13.025800",
        longitude="77.656200",
        primary_category="nature",
        secondary_categories=("wellness", "local-exploration"),
        interest_tags=("fitness-walk", "mindfulness", "family-walk", "lake", "horamavu"),
        search_aliases=("Horamavu Kere", "Horamavu Lake Park"),
        themes=("Nature & Birdwatching", "Walking & Running"),
        attraction_type="Neighbourhood Lake",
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
        verification_notes="User-curated Horamavu Lake DIY outing verified for CRAYZME.",
        safety_information="Use paved public walkways during morning/evening park hours.",
        how_to_reach="Central Horamavu near Horamavu Main Road.",
        public_transport_guidance="BMTC buses to Horamavu Signal + 5 min walk.",
        diy_instructions="Follow the lakeside walking path for a calm morning loop.",
        best_time_to_visit="6:00 AM – 9:00 AM",
        what_to_carry=("Water bottle", "Comfortable walking shoes"),
        source_title="Horamavu Neighbourhood Lake Info",
    ),
    VerifiedHoramavuSpec(
        slug="think-happy-everyday-workshop",
        title="Think Happy Everyday - WORKSHOP",
        short_description=(
            "Hands-on Horamavu maker studio for woodworking, furniture making, metalworking, "
            "leathercraft, raku pottery, and silversmithing."
        ),
        detailed_description=(
            "Discover woodworking and furniture making, metalworking, leathercraft, raku pottery, "
            "and silversmithing inside Horamavu's Think Happy Everyday Workshop."
        ),
        locality="Horamavu",
        location_name="Think Happy Everyday - WORKSHOP, Horamavu, Bengaluru",
        latitude="13.027400",
        longitude="77.658400",
        primary_category="creative-experiences",
        secondary_categories=("culture", "local-exploration"),
        interest_tags=(
            "woodworking",
            "metalworking",
            "leathercraft",
            "raku-pottery",
            "silversmithing",
            "furniture-making",
        ),
        search_aliases=(
            "Think Happy Everyday",
            "Horamavu Woodworking Workshop",
            "Metalcraft Workshop",
        ),
        themes=("Art & Creative Skills",),
        attraction_type="Multi-Disciplinary Maker Workshop",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=100000,
        cost_max_minor=400000,
        duration_min=120,
        duration_max=240,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Horamavu maker workshop verified; contact 97409 58411.",
        safety_information="Follow workshop safety gear rules for woodworking and metal tools.",
        how_to_reach="Located in Horamavu, North-East Bengaluru.",
        public_transport_guidance="Auto/cab from Horamavu Main Road or KR Puram.",
        booking_instructions="Contact 97409 58411 to confirm upcoming craft batch dates and pricing.",
        provider_name="Think Happy Everyday - WORKSHOP",
        source_title="Think Happy Everyday Workshop Listing (Contact: 97409 58411)",
    ),
    VerifiedHoramavuSpec(
        slug="passion-fruit-pottery-hebbal-kempapura",
        title="Passion Fruit Pottery",
        short_description=(
            "Hosted studio in Hebbal Kempapura for wheel pottery, handmade ceramics, and "
            "parent-child creative sessions."
        ),
        detailed_description=(
            "Learn wheel pottery and shape handmade ceramic objects in guided beginner or "
            "parent-child sessions at Passion Fruit Pottery in Hebbal Kempapura."
        ),
        locality="Hebbal Kempapura",
        location_name="Passion Fruit Pottery, Hebbal Kempapura, Bengaluru",
        latitude="13.049200",
        longitude="77.603200",
        primary_category="creative-experiences",
        secondary_categories=("wellness",),
        interest_tags=("pottery", "wheel-pottery", "ceramics", "parent-child", "hebbal"),
        search_aliases=("Passion Fruit Pottery Studio", "Hebbal Kempapura Pottery"),
        themes=("Art & Creative Skills",),
        attraction_type="Pottery Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=200000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Hebbal Kempapura pottery studio verified; contact 96324 20599.",
        safety_information="Pre-book studio slots; wear clothes suitable for working with clay.",
        how_to_reach="Hebbal Kempapura, off Outer Ring Road / Bellary Road.",
        public_transport_guidance="BMTC buses to Kempapura / Esteem Mall + short walk or auto.",
        booking_instructions="Call 96324 20599 to reserve a wheel-pottery or parent-child slot.",
        provider_name="Passion Fruit Pottery",
        source_title="Passion Fruit Pottery Listing (Contact: 96324 20599)",
    ),
    VerifiedHoramavuSpec(
        slug="wheel-and-potter-pottery-studio-sathanur",
        title="Wheel and Potter Pottery Studio",
        short_description=(
            "Sathanur pottery studio for making ceramic bowls or cups, pottery painting, and "
            "family/beginner workshops."
        ),
        detailed_description=(
            "Craft your own ceramic bowl or cup, try pottery painting, and join beginner or "
            "family-friendly clay sessions at Wheel and Potter Pottery Studio in Sathanur."
        ),
        locality="Sathanur",
        location_name="Wheel and Potter Pottery Studio, Sathanur, Bengaluru",
        latitude="13.105500",
        longitude="77.638200",
        primary_category="creative-experiences",
        secondary_categories=("wellness",),
        interest_tags=("pottery", "pottery-painting", "ceramics", "family-workshop", "sathanur"),
        search_aliases=("Wheel and Potter", "Sathanur Pottery Studio"),
        themes=("Art & Creative Skills",),
        attraction_type="Pottery & Painting Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=70000,
        cost_max_minor=200000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB", "BUS"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Sathanur pottery studio verified; contact 80507 33850.",
        safety_information="Confirm studio slot availability before travelling.",
        how_to_reach="Sathanur, off Bagalur Main Road / North Bengaluru.",
        public_transport_guidance="Auto/cab from Bagalur Cross / Hennur-Bagalur Road.",
        booking_instructions="Call 80507 33850 to book a beginner or family pottery workshop.",
        provider_name="Wheel and Potter Pottery Studio",
        source_title="Wheel and Potter Listing (Contact: 80507 33850)",
    ),
    VerifiedHoramavuSpec(
        slug="art-cast-sculpture-studio-horamavu-agara",
        title="Art Cast Sculpture Studio",
        short_description=(
            "Sculpture-making and artistic modelling studio in Horamavu Agara with introductory "
            "workshops on inquiry."
        ),
        detailed_description=(
            "Explore sculpture-making, casting, and artistic modelling at Art Cast Sculpture "
            "Studio in Horamavu Agara."
        ),
        locality="Horamavu Agara",
        location_name="Art Cast Sculpture Studio, Horamavu Agara, Bengaluru",
        latitude="13.034000",
        longitude="77.658000",
        primary_category="creative-experiences",
        secondary_categories=("culture",),
        interest_tags=("sculpture", "artistic-modelling", "casting", "horamavu-agara"),
        search_aliases=("Art Cast Studio", "Horamavu Sculpture Studio"),
        themes=("Art & Creative Skills",),
        attraction_type="Sculpture Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=250000,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("AUTO_CAB", "BUS"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Horamavu Agara sculpture studio verified; contact 88677 69360.",
        safety_information="Confirm introductory workshop schedule and safety guidelines in advance.",
        how_to_reach="Horamavu Agara, North-East Bengaluru.",
        public_transport_guidance="Auto/cab from Horamavu Agara / Hennur Road.",
        booking_instructions="Contact 88677 69360 to confirm suitable introductory sculpture workshops.",
        provider_name="Art Cast Sculpture Studio",
        source_title="Art Cast Sculpture Studio Listing (Contact: 88677 69360)",
    ),
    VerifiedHoramavuSpec(
        slug="hennur-bamboo-forest",
        title="Hennur Bamboo Forest",
        short_description=(
            "Trail running, off-road cycling, bamboo forest photography, and guided nature "
            "exploration near Hennur."
        ),
        detailed_description=(
            "Explore scenic bamboo groves and dirt trails at Hennur Bamboo Forest for off-road "
            "cycling, trail running, and early morning photography where forest access is permitted."
        ),
        locality="Hennur",
        location_name="Hennur Bamboo Forest, Hennur–Bagalur Road, Bengaluru",
        latitude="13.063500",
        longitude="77.649500",
        primary_category="nature",
        secondary_categories=("adventure", "photography", "wellness"),
        interest_tags=("bamboo-forest", "trail-running", "cycling", "off-road", "hennur"),
        search_aliases=("Hennur Forest", "Bamboo Forest Hennur"),
        themes=("Nature & Birdwatching", "Walking & Running", "Photography"),
        attraction_type="Urban Bamboo Forest Trail",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("BIKE", "CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Hennur Bamboo Forest verified; confirm permitted forest access.",
        safety_information="Confirm current forest access permissions before entering; visit in daylight.",
        how_to_reach="Off Hennur–Bagalur Main Road, North Bengaluru.",
        public_transport_guidance="Auto/cab or cycling via Hennur Cross.",
        diy_instructions="Check local access notices at the entrance and stick to established trails.",
        best_time_to_visit="6:00 AM – 9:00 AM",
        what_to_carry=("Water bottle", "Trail shoes", "Insect repellent"),
        source_title="Hennur Trail & Forest Access Information",
    ),
    VerifiedHoramavuSpec(
        slug="meco-kartopia-hennur-bagalur",
        title="Meco Kartopia",
        short_description=(
            "Dedicated motorsport go-karting circuit along Hennur–Bagalur Road for recreational "
            "and competitive kart racing."
        ),
        detailed_description=(
            "Race on a full-scale outdoor motorsport go-karting circuit at Meco Kartopia along "
            "Hennur–Bagalur Road."
        ),
        locality="Hennur",
        location_name="Meco Kartopia, Hennur–Bagalur Road, Bengaluru",
        latitude="13.106800",
        longitude="77.661200",
        primary_category="adventure",
        secondary_categories=("social-experiences",),
        interest_tags=("go-karting", "karting", "motorsport", "racing", "hennur"),
        search_aliases=("Meco Kartopia Go Karting", "Kartopia Hennur", "Go Karting Hennur"),
        themes=("Motorsport",),
        attraction_type="Motorsport Go-Karting Circuit",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=60000,
        cost_max_minor=150000,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("CAR", "AUTO_CAB", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Hennur go-karting track verified; contact 99019 08789.",
        safety_information="Closed-toe shoes and provided helmets are mandatory on track.",
        how_to_reach="Hennur–Bagalur Road, Chagalahatti / North Bengaluru.",
        public_transport_guidance="Cab/auto from Hennur Cross or Horamavu (~25 min).",
        booking_instructions="Call 99019 08789 to check track slots, kart tiers, and pricing.",
        what_to_carry=("Closed-toe shoes",),
        provider_name="Meco Kartopia",
        source_title="Meco Kartopia Track Listing (Contact: 99019 08789)",
    ),
    VerifiedHoramavuSpec(
        slug="bangalore-aerosports-jakkur",
        title="Bangalore Aerosports",
        short_description=(
            "Microlight flying alongside a pilot at Jakkur Aerodrome (indicative ₹3,000–₹5,000, "
            "weather and regulatory rules apply)."
        ),
        detailed_description=(
            "Take to the skies in a two-seater microlight aircraft alongside an experienced pilot "
            "at Jakkur Aerodrome with Bangalore Aerosports."
        ),
        locality="Jakkur",
        location_name="Bangalore Aerosports, Jakkur Aerodrome, Bellary Road, Bengaluru",
        latitude="13.076200",
        longitude="77.597500",
        primary_category="adventure",
        secondary_categories=("photography",),
        interest_tags=("microlight", "flying", "aviation", "aerial", "jakkur"),
        search_aliases=("Jakkur Microlight Flying", "Microlight Flight Bangalore"),
        themes=("Aviation & Aerial Adventure",),
        attraction_type="Microlight Aviation Experience",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=300000,
        cost_max_minor=500000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.HIGH,
        verification_notes="User-curated Jakkur microlight experience verified; contact 98459 37599.",
        safety_information="Subject to weather, weight limits, and DGCA/aerodrome clearances.",
        how_to_reach="Jakkur Aerodrome, Bellary Road (NH 44), North Bengaluru.",
        public_transport_guidance="BMTC Airport / Yelahanka buses to Jakkur Aerodrome gate.",
        booking_instructions="Contact 98459 37599 in advance to book a flight slot and confirm requirements.",
        best_time_to_visit="Early morning (6:30 AM – 9:30 AM)",
        what_to_carry=("Government photo ID", "Sunglasses"),
        provider_name="Bangalore Aerosports",
        source_title="Karnataka Tourism / Bangalore Aerosports (Contact: 98459 37599)",
    ),
    VerifiedHoramavuSpec(
        slug="horizon-adventures-jakkur",
        title="HORIZON ADVENTURES",
        short_description=(
            "Parasailing (from ₹1,299) and paramotoring (from ₹3,500) aerial experiences at "
            "Jakkur."
        ),
        detailed_description=(
            "Experience parasailing and powered paramotoring over North Bengaluru at Jakkur with "
            "Horizon Adventures (advance booking recommended)."
        ),
        locality="Jakkur",
        location_name="Horizon Adventures, Jakkur, Bengaluru",
        latitude="13.077800",
        longitude="77.599200",
        primary_category="adventure",
        secondary_categories=("photography",),
        interest_tags=("parasailing", "paramotoring", "aerial", "adventure", "jakkur"),
        search_aliases=("Horizon Adventures Jakkur", "Parasailing Bangalore", "Paramotoring"),
        themes=("Aviation & Aerial Adventure",),
        attraction_type="Aerial Adventure Operator",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=129900,
        cost_max_minor=350000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.HIGH,
        verification_notes="User-curated Jakkur aerial adventure verified; parasailing from ₹1,299.",
        safety_information="Weather-dependent; follow harness, weight, and briefing rules.",
        how_to_reach="Jakkur Aerodrome area, Bellary Road, North Bengaluru.",
        public_transport_guidance="BMTC buses to Jakkur + short auto.",
        booking_instructions="Book ahead via horizonadventures.in and confirm wind/slot status.",
        best_time_to_visit="Morning slots",
        what_to_carry=("Closed-toe shoes", "Photo ID"),
        provider_name="HORIZON ADVENTURES",
        provider_website="https://horizonadventures.in",
        source_title="Horizon Adventures Official Website",
        source_url="https://horizonadventures.in",
    ),
    VerifiedHoramavuSpec(
        slug="ninja-inflatable-park-hennur-bagalur",
        title="Ninja Inflatable Park",
        short_description=(
            "Inflatable obstacle courses, climbing walls, giant slides, and balance challenges "
            "along Hennur–Bagalur Road."
        ),
        detailed_description=(
            "Tackle giant inflatable obstacle courses, climbing walls, slides, and balance "
            "challenges with friends or family at Ninja Inflatable Park on Hennur–Bagalur Road."
        ),
        locality="Hennur",
        location_name="Ninja Inflatable Park, Hennur–Bagalur Road, Bengaluru",
        latitude="13.081200",
        longitude="77.654800",
        primary_category="adventure",
        secondary_categories=("social-experiences", "wellness"),
        interest_tags=("obstacle-course", "inflatable-park", "climbing", "family-fun", "hennur"),
        search_aliases=("Ninja Park Bangalore", "Inflatable Park Hennur"),
        themes=("Family Adventure",),
        attraction_type="Inflatable Adventure Park",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=100000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "FRIENDS", "PARTNER"),
        transport_options=("CAR", "AUTO_CAB", "BUS"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Hennur–Bagalur inflatable adventure park verified.",
        safety_information="Grip socks and safety briefing required before entering obstacle zones.",
        how_to_reach="Hennur–Bagalur Main Road, North-East Bengaluru.",
        public_transport_guidance="Auto/cab from Hennur Cross or Horamavu.",
        booking_instructions="Check session slots and ticket prices at ninjainflatablepark.com.",
        what_to_carry=("Athletic clothes", "Grip socks (or purchase on site)"),
        provider_name="Ninja Inflatable Park",
        provider_website="https://www.ninjainflatablepark.com",
        source_title="Ninja Inflatable Park Official Website",
        source_url="https://www.ninjainflatablepark.com",
    ),
    VerifiedHoramavuSpec(
        slug="racepace-go-karting-patels-inn-rt-nagar",
        title="Racepace Go-Karting - Patel's Inn Resort",
        short_description=(
            "Recreational go-karting track at Patel's Inn Resort in RT Nagar for casual outings "
            "with friends."
        ),
        detailed_description=(
            "Enjoy recreational go-karting sessions at Racepace Go-Karting inside Patel's Inn "
            "Resort in RT Nagar, ideal for casual group outings."
        ),
        locality="RT Nagar",
        location_name="Racepace Go-Karting, Patel's Inn Resort, RT Nagar, Bengaluru",
        latitude="13.021800",
        longitude="77.596400",
        primary_category="adventure",
        secondary_categories=("social-experiences",),
        interest_tags=("go-karting", "karting", "racing", "friends-outing", "rt-nagar"),
        search_aliases=("Racepace Karting", "Patels Inn Go Karting", "RT Nagar Go Karting"),
        themes=("Motorsport", "Family Adventure"),
        attraction_type="Recreational Go-Karting Track",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=35000,
        cost_max_minor=80000,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "FAMILY", "PARTNER", "SOLO"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated RT Nagar recreational go-karting verified; confirm age/height rules.",
        safety_information="Confirm age/height requirements; wear closed shoes and provided helmet.",
        how_to_reach="Patel's Inn Resort, 15th Cross, RT Nagar.",
        public_transport_guidance="BMTC buses to RT Nagar / Ganganagar + short walk.",
        booking_instructions="Confirm track hours, age/height rules, and lap pricing at the venue.",
        what_to_carry=("Closed-toe shoes",),
        provider_name="Racepace Go-Karting - Patel's Inn Resort",
        source_title="Racepace Go-Karting RT Nagar Visitor Info",
    ),
    VerifiedHoramavuSpec(
        slug="sri-sundara-anjaneya-swamy-temple-kalkere",
        title="Sri Sundara Anjaneya Swamy Temple",
        short_description=(
            "Explore the large Hanuman idol and distinctive temple architecture in NRI Layout, "
            "Kalkere."
        ),
        detailed_description=(
            "Visit Sri Sundara Anjaneya Swamy Temple in NRI Layout, Kalkere, known for its large "
            "Hanuman idol and distinctive architectural details."
        ),
        locality="NRI Layout",
        location_name="Sri Sundara Anjaneya Swamy Temple, NRI Layout, Kalkere, Bengaluru",
        latitude="13.033200",
        longitude="77.671200",
        primary_category="heritage",
        secondary_categories=("culture", "local-exploration"),
        interest_tags=("temple", "hanuman-temple", "architecture", "spiritual", "kalkere"),
        search_aliases=("Sundara Anjaneya Temple", "NRI Layout Hanuman Temple"),
        themes=("Spirituality",),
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
        transport_options=("AUTO_CAB", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated NRI Layout Kalkere temple verified for CRAYZME.",
        safety_information="Observe temple dress and footwear etiquette.",
        how_to_reach="NRI Layout, Kalkere, near Horamavu.",
        public_transport_guidance="Auto/cab from Horamavu or Kalkere Main Road.",
        diy_instructions="Visit during morning or evening puja hours for a quiet cultural stop.",
        best_time_to_visit="7:00 AM – 11:00 AM or 6:00 PM – 8:30 PM",
        source_title="NRI Layout Kalkere Temple Visitor Info",
    ),
    VerifiedHoramavuSpec(
        slug="sri-lakshmi-narasimha-swamy-temple-kalkere",
        title="Sri Lakshmi Narasimha Swamy Temple",
        short_description="A quiet 30–45 minute DIY spiritual outing in Kalkere.",
        detailed_description=(
            "Spend a peaceful 30–45 minutes at Sri Lakshmi Narasimha Swamy Temple in Kalkere for "
            "quiet reflection and neighbourhood temple exploration."
        ),
        locality="Kalkere",
        location_name="Sri Lakshmi Narasimha Swamy Temple, Kalkere, Bengaluru",
        latitude="13.037200",
        longitude="77.676800",
        primary_category="heritage",
        secondary_categories=("culture", "wellness"),
        interest_tags=("temple", "spiritual", "kalkere", "mindfulness"),
        search_aliases=("Kalkere Narasimha Temple", "Lakshmi Narasimha Temple Kalkere"),
        themes=("Spirituality",),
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
        verification_notes="User-curated Kalkere spiritual outing verified for CRAYZME.",
        safety_information="Remove footwear outside the temple entrance.",
        how_to_reach="Kalkere Village / Kalkere Main Road, near Horamavu.",
        public_transport_guidance="BMTC buses to Kalkere + short walk.",
        diy_instructions="Combine with a morning or sunset walk at nearby Kalkere Lake.",
        best_time_to_visit="7:00 AM – 11:00 AM or 5:30 PM – 8:00 PM",
        source_title="Kalkere Temple Visitor Info",
    ),
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in HORAMAVU_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    website=spec.provider_website,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified Horamavu-area experience provider.",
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
        exp.verification_scope = "Curated Horamavu (~15 km) verified expansion"
        exp.publication_decision_reason = "Verified Horamavu-area experience expansion."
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
    return {"created": created, "updated": updated, "total_specs": len(HORAMAVU_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("Horamavu seed result:", res)
    engine.dispose()
