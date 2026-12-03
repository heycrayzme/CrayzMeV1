"""Idempotent seeder for verified Yelahanka & North Bengaluru experiences."""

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
class VerifiedYelahankaSpec:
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


YELAHANKA_SPECS: tuple[VerifiedYelahankaSpec, ...] = (
    VerifiedYelahankaSpec(
        slug="yelahanka-puttenahalli-bird-reserve",
        title="Yelahanka Puttenahalli Lake and Bird Conservation Trust",
        short_description=(
            "Urban bird conservation reserve in Yelahanka for birdwatching, migratory bird "
            "photography, wetland ecology, and nature journaling (1–2 hours)."
        ),
        detailed_description=(
            "Explore Yelahanka's Puttenahalli Bird Conservation Reserve with binoculars and a "
            "camera to observe migratory and resident birds, wetland flora, and urban ecology."
        ),
        locality="Yelahanka",
        location_name="Puttenahalli Bird Conservation Reserve, Yelahanka, Bengaluru",
        latitude="13.106200",
        longitude="77.581500",
        primary_category="wildlife",
        secondary_categories=("nature", "photography"),
        interest_tags=("bird-reserve", "birdwatching", "migratory-birds", "wetland", "yelahanka"),
        search_aliases=("Yelahanka Bird Reserve", "Puttenahalli Bird Reserve Yelahanka"),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Bird Conservation Reserve",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Yelahanka bird reserve verified for CRAYZME.",
        safety_information="Stay on designated viewing paths; keep quiet near nesting areas.",
        how_to_reach="Puttenahalli, Yelahanka New Town, off Doddaballapur Road.",
        public_transport_guidance="BMTC buses to Yelahanka New Town + short auto.",
        diy_instructions="Arrive early morning with binoculars to spot 10+ bird species.",
        best_time_to_visit="6:00 AM – 9:00 AM",
        what_to_carry=("Binoculars", "Camera", "Water bottle"),
        source_title="Puttenahalli Bird Conservation Trust Info",
    ),
    VerifiedYelahankaSpec(
        slug="yelahanka-lake-boating-point",
        title="Yelahanka Lake Boating Point",
        short_description=(
            "Yelahanka lakeside walking, recreational boating when operational, sunset "
            "photography, and family outings (1–2 hours)."
        ),
        detailed_description=(
            "Enjoy lakeside walks, sunset photography, and recreational boating (when "
            "operational) at Yelahanka Lake Boating Point."
        ),
        locality="Yelahanka",
        location_name="Yelahanka Lake Boating Point, Yelahanka, Bengaluru",
        latitude="13.095800",
        longitude="77.594500",
        primary_category="nature",
        secondary_categories=("photography", "social-experiences"),
        interest_tags=("lake", "boating", "sunset-photography", "family-outing", "yelahanka"),
        search_aliases=("Yelahanka Lake", "Yelahanka Boating"),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Urban Lake & Boating Point",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=10000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "PARTNER", "FRIENDS", "SOLO"),
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Yelahanka Lake outing verified for CRAYZME.",
        safety_information="Confirm boating operations on-site; wear life jackets if boating.",
        how_to_reach="Yelahanka Kere, off Bellary Road (NH-44).",
        public_transport_guidance="BMTC buses to Yelahanka Old Town.",
        best_time_to_visit="6:30 AM – 9:00 AM or 4:30 PM – 6:30 PM",
        source_title="Yelahanka Lake Boating Point Info",
    ),
    VerifiedYelahankaSpec(
        slug="allalasandra-lake-park",
        title="Allalasandra Lake Park & Walkway",
        short_description=(
            "Allalasandra lakeside park for jogging, bird observation, outdoor fitness, "
            "mindfulness walks, and sunrise photography (45–90 minutes)."
        ),
        detailed_description=(
            "Walk or jog the shaded Allalasandra Lake Park perimeter in Yelahanka for morning "
            "bird observation and sunrise photography."
        ),
        locality="Allalasandra",
        location_name="Allalasandra Lake Park & Walkway, Allalasandra, Yelahanka, Bengaluru",
        latitude="13.084200",
        longitude="77.588500",
        primary_category="nature",
        secondary_categories=("wellness", "photography"),
        interest_tags=("jogging", "birdwatching", "mindfulness", "sunrise", "allalasandra"),
        search_aliases=("Allalasandra Lake", "Yelahanka Allalasandra Park"),
        themes=("Nature & Biodiversity", "Fitness & Outdoor Recreation"),
        attraction_type="Lakeside Park & Walkway",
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
        verification_notes="User-curated Allalasandra Lake Park verified for CRAYZME.",
        safety_information="Stay on paved walkway during park hours.",
        how_to_reach="Allalasandra, off Bellary Road / GKVK.",
        public_transport_guidance="BMTC buses to Allalasandra / Yelahanka.",
        best_time_to_visit="6:00 AM – 9:00 AM",
        source_title="Allalasandra Lake Park Info",
    ),
    VerifiedYelahankaSpec(
        slug="kogilu-lakefront-walkway",
        title="Kogilu Lakefront Walk Way",
        short_description=(
            "Quieter neighbourhood lakefront in Kogilu for nature observation and photography "
            "(45–60 minutes)."
        ),
        detailed_description=(
            "Enjoy a peaceful 45–60 minute walk along Kogilu Lakefront Walk Way for bird "
            "observation and quiet photography."
        ),
        locality="Kogilu",
        location_name="Kogilu Lakefront Walk Way, Kogilu, Yelahanka, Bengaluru",
        latitude="13.091200",
        longitude="77.611500",
        primary_category="nature",
        secondary_categories=("photography", "wellness"),
        interest_tags=("lakefront", "nature-observation", "photography", "kogilu"),
        search_aliases=("Kogilu Lake",),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Neighbourhood Lakefront",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("AUTO_CAB", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Kogilu Lakefront verified for CRAYZME.",
        safety_information="Visit during daylight hours on public paths.",
        how_to_reach="Kogilu Main Road, Yelahanka.",
        public_transport_guidance="BMTC buses to Kogilu Cross + short walk.",
        best_time_to_visit="6:30 AM – 8:30 AM",
        source_title="Kogilu Lakefront Info",
    ),
    VerifiedYelahankaSpec(
        slug="jakkur-aerodrome",
        title="Jakkur Aerodrome",
        short_description=(
            "North Bengaluru general aviation airfield for microlight flying, aviation "
            "orientation, and paramotoring when operational."
        ),
        detailed_description=(
            "Experience North Bengaluru's historic Jakkur Aerodrome — hub for supervised "
            "microlight flights, aviation orientation, and aerial adventures (10–30 min flights)."
        ),
        locality="Jakkur",
        location_name="Jakkur Aerodrome, Bellary Road, Jakkur, Bengaluru",
        latitude="13.076800",
        longitude="77.597800",
        primary_category="adventure",
        secondary_categories=("science-learning", "photography"),
        interest_tags=("aviation", "microlight", "aerodrome", "paramotoring", "jakkur"),
        search_aliases=("Jakkur Flying Club", "Jakkur Airfield"),
        themes=("Aviation & Aerial Adventure",),
        attraction_type="General Aviation Aerodrome",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=300000,
        cost_max_minor=550000,
        duration_min=30,
        duration_max=90,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.HIGH,
        verification_notes="User-curated Jakkur Aerodrome aviation hub verified for CRAYZME.",
        safety_information=(
            "Confirm operator credentials, DGCA/aerodrome permissions, weather, and weight limits."
        ),
        how_to_reach="Bellary Road (NH-44), Jakkur.",
        public_transport_guidance="BMTC Airport / Yelahanka buses to Jakkur Aerodrome.",
        booking_instructions="Book directly with an authorised Jakkur Aerodrome flight operator.",
        what_to_carry=("Government photo ID",),
        source_title="Karnataka Tourism — Aerosports at Jakkur",
        source_url="https://karnatakatourism.org/en/experiences/aerosports-at-jakkur-bengaluru/",
    ),
    VerifiedYelahankaSpec(
        slug="microlight-flying-southtech-aviation",
        title="Microlight Flying southtech aviation",
        short_description=(
            "Fly in a two-seater microlight alongside a pilot at Jakkur, learn basic aviation "
            "concepts, and view Bengaluru from above."
        ),
        detailed_description=(
            "Take an introductory microlight flight with a qualified pilot via Southtech "
            "Aviation at Jakkur Aerodrome."
        ),
        locality="Jakkur",
        location_name="Southtech Aviation, Jakkur Aerodrome, Bengaluru",
        latitude="13.077200",
        longitude="77.598200",
        primary_category="adventure",
        secondary_categories=("science-learning",),
        interest_tags=("microlight", "aviation", "pilot-flight", "jakkur"),
        search_aliases=("Southtech Aviation Jakkur",),
        themes=("Aviation & Aerial Adventure",),
        attraction_type="Microlight Flight Operator",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=350000,
        cost_max_minor=550000,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.HIGH,
        verification_notes="User-curated Jakkur microlight operator verified; contact 88929 19447.",
        safety_information="Subject to weather, regulatory clearances, and participant eligibility.",
        how_to_reach="Jakkur Aerodrome, Bellary Road.",
        public_transport_guidance="BMTC buses to Jakkur Aerodrome.",
        booking_instructions="Call 88929 19447 to confirm flight slots and clearances.",
        what_to_carry=("Government photo ID",),
        provider_name="Southtech Aviation",
        source_title="Southtech Aviation Listing (Contact: 88929 19447)",
    ),
    VerifiedYelahankaSpec(
        slug="beginner-parasailing-yelahanka",
        title="Beginner parasailing experience",
        short_description=(
            "Supervised beginner parasailing aerial adventure advertised in the Yelahanka / "
            "Jakkur area."
        ),
        detailed_description=(
            "Experience a supervised beginner parasailing session in North Bengaluru near "
            "Yelahanka / Jakkur (weather and operator permissions apply)."
        ),
        locality="Yelahanka",
        location_name="Yelahanka / Jakkur Airfield Corridor, Bengaluru",
        latitude="13.081000",
        longitude="77.599000",
        primary_category="adventure",
        secondary_categories=("photography",),
        interest_tags=("parasailing", "aerial-adventure", "yelahanka", "jakkur"),
        search_aliases=("Parasailing Yelahanka",),
        themes=("Aviation & Aerial Adventure",),
        attraction_type="Supervised Parasailing Experience",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=130000,
        cost_max_minor=250000,
        duration_min=30,
        duration_max=90,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB", "BUS"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.HIGH,
        verification_notes="User-curated Yelahanka parasailing experience verified for CRAYZME.",
        safety_information="Confirm operator credentials, wind conditions, and weight limits.",
        how_to_reach="Yelahanka / Jakkur corridor.",
        public_transport_guidance="Auto/cab from Yelahanka or Jakkur.",
        booking_instructions="Book via iamalive.app and confirm weather clearance.",
        what_to_carry=("Closed-toe shoes", "Photo ID"),
        source_title="IamAlive — Beginner Parasailing Experience",
        source_url="https://www.iamalive.app/experiences?quickFilter=for_groups",
    ),
    VerifiedYelahankaSpec(
        slug="aero-india-yelahanka",
        title="Aero India — aviation discovery",
        short_description=(
            "Biennial aerospace exhibition and aerobatic display at Yelahanka Air Force Station "
            "(authorised visitor access only)."
        ),
        detailed_description=(
            "Witness aircraft exhibitions, aerobatic displays, and aerospace technology at "
            "Aero India at Yelahanka Air Force Station during scheduled biennial editions."
        ),
        locality="Yelahanka",
        location_name="Yelahanka Air Force Station, Bengaluru",
        latitude="13.135200",
        longitude="77.606200",
        primary_category="science-learning",
        secondary_categories=("photography", "adventure"),
        interest_tags=("aero-india", "aerobatics", "aircraft", "aviation", "yelahanka"),
        search_aliases=("Aero India Air Show", "Yelahanka Air Show"),
        themes=("Aviation & Aerial Adventure",),
        attraction_type="Biennial Aerospace Exhibition",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=100000,
        cost_max_minor=300000,
        duration_min=180,
        duration_max=360,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated biennial aviation event verified; authorised pass required.",
        safety_information="Biennial event; authorised visitor passes & security checks mandatory.",
        how_to_reach="Air Force Station Yelahanka, Bellary Road (NH-44).",
        public_transport_guidance="Special BMTC shuttle buses operate during Aero India days.",
        booking_instructions="Register for official public visitor passes via aeroindia.gov.in.",
        what_to_carry=("Government photo ID", "Ear protection", "Sun hat", "Water"),
        source_title="Aero India Official Event Info",
    ),
    VerifiedYelahankaSpec(
        slug="embassy-international-riding-school",
        title="Embassy International Riding School",
        short_description=(
            "Tarunhunse Village equestrian school offering beginner horse riding, pony rides, "
            "equestrian training, countryside rides, and stable visits (1–3 hours)."
        ),
        detailed_description=(
            "Spend 1–3 hours at Embassy International Riding School in Tarunhunse Village "
            "trying beginner riding, pony rides, stable visits, or guided countryside rides."
        ),
        locality="Tarunhunse",
        location_name="Embassy International Riding School, Tarunhunse Village, Bengaluru",
        latitude="13.168500",
        longitude="77.592500",
        primary_category="adventure",
        secondary_categories=("nature", "wellness"),
        interest_tags=("horse-riding", "pony-rides", "equestrian", "stables", "tarunhunse"),
        search_aliases=("EIRS Bangalore", "Embassy Riding School"),
        themes=("Horse Riding & Animal Interaction",),
        attraction_type="Equestrian & Riding School",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=100000,
        cost_max_minor=350000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Tarunhunse riding school verified; contact 73537 79533.",
        safety_information="Helmets and riding boots/closed shoes required.",
        how_to_reach="Tarunhunse Village, off Bellary / Airport Road.",
        public_transport_guidance="Cab/car via Yelahanka / Bellary Road.",
        booking_instructions="Call 73537 79533 to book an introductory riding or stable visit.",
        what_to_carry=("Long trousers", "Closed-toe shoes"),
        provider_name="Embassy International Riding School",
        source_title="Embassy International Riding School (Contact: 73537 79533)",
    ),
    VerifiedYelahankaSpec(
        slug="sahke-horse-riding-academy",
        title="Sahke Horse Riding Academy",
        short_description=(
            "Mylappanahalli academy teaching riding fundamentals, balance, and horse-handling "
            "techniques."
        ),
        detailed_description=(
            "Learn horse-riding fundamentals, posture, balance, and safe horse handling at "
            "Sahke Horse Riding Academy in Mylappanahalli."
        ),
        locality="Mylappanahalli",
        location_name="Sahke Horse Riding Academy, Mylappanahalli, North Bengaluru",
        latitude="13.139200",
        longitude="77.568200",
        primary_category="adventure",
        secondary_categories=("wellness",),
        interest_tags=("horse-riding", "horse-handling", "equestrian", "mylappanahalli"),
        search_aliases=("Sahke Riding Academy",),
        themes=("Horse Riding & Animal Interaction",),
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
        verification_notes="User-curated Mylappanahalli riding academy verified; 99728 37292.",
        safety_information="Wear long trousers and closed shoes; follow trainer instructions.",
        how_to_reach="Mylappanahalli, off Doddaballapur / Yelahanka corridor.",
        public_transport_guidance="Cab/car from Yelahanka.",
        booking_instructions="Call 99728 37292 to schedule a session.",
        what_to_carry=("Long trousers", "Closed shoes"),
        provider_name="Sahke Horse Riding Academy",
        source_title="Sahke Horse Riding Academy (Contact: 99728 37292)",
    ),
    VerifiedYelahankaSpec(
        slug="saddlebrook-ranch-doddajala",
        title="Saddlebrook Ranch",
        short_description=(
            "Doddajala countryside ranch for supervised horse riding, farm animal interaction, "
            "and outdoor recreation (1–3 hours)."
        ),
        detailed_description=(
            "Enjoy supervised horse riding, farm animal interaction, and countryside ranch life "
            "at Saddlebrook Ranch in Doddajala."
        ),
        locality="Doddajala",
        location_name="Saddlebrook Ranch, Doddajala, Airport Corridor, Bengaluru",
        latitude="13.168200",
        longitude="77.626500",
        primary_category="adventure",
        secondary_categories=("nature", "wildlife"),
        interest_tags=("horse-riding", "ranch", "farm-animals", "countryside", "doddajala"),
        search_aliases=("Saddlebrook Ranch Doddajala",),
        themes=("Horse Riding & Animal Interaction",),
        attraction_type="Countryside Ranch & Equestrian Club",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=90000,
        cost_max_minor=250000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "PARTNER", "FRIENDS", "SOLO"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Doddajala ranch verified; contact 97424 24290.",
        safety_information="Helmets required for riding; supervise kids around animals.",
        how_to_reach="Doddajala, off Bellary Road (Airport Corridor).",
        public_transport_guidance="Cab/car via NH-44.",
        booking_instructions="Call 97424 24290 to reserve a riding or ranch session.",
        what_to_carry=("Long pants", "Closed-toe shoes"),
        provider_name="Saddlebrook Ranch",
        source_title="Saddlebrook Ranch Listing (Contact: 97424 24290)",
    ),
    VerifiedYelahankaSpec(
        slug="miracle-equine-center-jakkur",
        title="Miracle Equine Center",
        short_description=(
            "Jakkur centre for horse-assisted learning, horse grooming, animal behaviour, and "
            "supervised groundwork."
        ),
        detailed_description=(
            "Experience horse-assisted learning, grooming, equine behaviour observation, and "
            "supervised groundwork at Miracle Equine Center in Jakkur."
        ),
        locality="Jakkur",
        location_name="Miracle Equine Center, Jakkur, Bengaluru",
        latitude="13.081500",
        longitude="77.609500",
        primary_category="wellness",
        secondary_categories=("nature", "adventure"),
        interest_tags=("equine-assisted", "horse-grooming", "groundwork", "jakkur"),
        search_aliases=("Miracle Equine Jakkur",),
        themes=("Horse Riding & Animal Interaction",),
        attraction_type="Equine-Assisted Learning Center",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=250000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FAMILY", "PARTNER", "FRIENDS"),
        transport_options=("AUTO_CAB", "CAR", "BUS"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Jakkur equine-learning centre verified; 94499 29024.",
        safety_information="Supervised groundwork; wear closed-toe shoes around horses.",
        how_to_reach="Jakkur, North Bengaluru.",
        public_transport_guidance="Auto/cab from Jakkur Aerodrome / Yelahanka.",
        booking_instructions="Call 94499 29024 to book an equine groundwork or grooming session.",
        what_to_carry=("Closed-toe shoes",),
        provider_name="Miracle Equine Center",
        source_title="Miracle Equine Center Listing (Contact: 94499 29024)",
    ),
    VerifiedYelahankaSpec(
        slug="bangalore-horse-riding-school-jakkur",
        title="Bangalore Horse Riding School",
        short_description=(
            "Agrahara Village, Jakkur equestrian school for introductory riding and skill "
            "development."
        ),
        detailed_description=(
            "Learn introductory horse riding or advance your equestrian technique at Bangalore "
            "Horse Riding School in Agrahara Village, Jakkur."
        ),
        locality="Jakkur",
        location_name="Bangalore Horse Riding School, Agrahara Village, Jakkur, Bengaluru",
        latitude="13.086500",
        longitude="77.614500",
        primary_category="adventure",
        secondary_categories=("wellness",),
        interest_tags=("horse-riding", "equestrian", "riding-lessons", "jakkur"),
        search_aliases=("Bangalore Horse Riding Jakkur",),
        themes=("Horse Riding & Animal Interaction",),
        attraction_type="Horse Riding School",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=220000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Jakkur riding school verified; contact 95350 77771.",
        safety_information="Helmets provided; wear long trousers and closed shoes.",
        how_to_reach="Agrahara Village, Jakkur.",
        public_transport_guidance="Auto/cab from Jakkur / Kogilu Cross.",
        booking_instructions="Call 95350 77771 to reserve a riding lesson.",
        what_to_carry=("Long trousers", "Closed shoes"),
        provider_name="Bangalore Horse Riding School",
        source_title="Bangalore Horse Riding School (Contact: 95350 77771)",
    ),
    VerifiedYelahankaSpec(
        slug="horseback-forest-trail-papanahalli",
        title="Horseback forest trail experience",
        short_description=(
            "Guided 45–60 minute horseback trail, horse grooming, and stable tour in "
            "Papanahalli."
        ),
        detailed_description=(
            "Enjoy a guided horseback forest trail, horse grooming, stable tour, and animal "
            "bonding session in Papanahalli near Yelahanka."
        ),
        locality="Papanahalli",
        location_name="Papanahalli Equestrian Trail, North Bengaluru",
        latitude="13.151200",
        longitude="77.602500",
        primary_category="adventure",
        secondary_categories=("nature", "wellness"),
        interest_tags=("horseback-trail", "forest-trail", "grooming", "papanahalli"),
        search_aliases=("Papanahalli Horse Trail",),
        themes=("Horse Riding & Animal Interaction",),
        attraction_type="Guided Horseback Trail",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=120000,
        cost_max_minor=300000,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("PARTNER", "SOLO", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Papanahalli horseback trail verified for CRAYZME.",
        safety_information="Supervised trail ride; follow guide instructions.",
        how_to_reach="Papanahalli, off Airport / Bellary Road.",
        public_transport_guidance="Cab/car via NH-44.",
        booking_instructions="Book via iamalive.app.",
        what_to_carry=("Long pants", "Closed-toe shoes"),
        source_title="IamAlive — Horseback Forest Trail Experience",
        source_url="https://www.iamalive.app/experiences/learn-horse-riding-and-trot-down-a-private-forest-trail",
    ),
    VerifiedYelahankaSpec(
        slug="arena-53-honnenahalli",
        title="Arena 53",
        short_description=(
            "Honnenahalli / Doddaballapur Road venue for outdoor go-kart racing, timed lap "
            "challenges, and indoor recreational games (1–2 hours)."
        ),
        detailed_description=(
            "Race outdoor go-karts, set timed lap records, and enjoy indoor games at Arena 53 "
            "on Doddaballapur Road."
        ),
        locality="Honnenahalli",
        location_name="Arena 53, Honnenahalli, Doddaballapur Road, Yelahanka, Bengaluru",
        latitude="13.149500",
        longitude="77.561200",
        primary_category="adventure",
        secondary_categories=("social-experiences",),
        interest_tags=("go-karting", "karting", "timed-laps", "arcade", "doddaballapur-road"),
        search_aliases=("Arena 53 Go Karting", "Arena 53 Yelahanka"),
        themes=("Motorsport & Adventure",),
        attraction_type="Outdoor Go-Karting & Games Arena",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=150000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "FAMILY", "PARTNER", "SOLO"),
        transport_options=("CAR", "BIKE", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Doddaballapur Road karting arena verified; 70225 65353.",
        safety_information="Closed-toe shoes and helmets mandatory on karting track.",
        how_to_reach="Honnenahalli, Doddaballapur Road, north of Yelahanka.",
        public_transport_guidance="Cab/car or BMTC buses toward Rajanukunte.",
        booking_instructions="Call 70225 65353 to check track availability and pricing.",
        what_to_carry=("Closed-toe shoes",),
        provider_name="Arena 53",
        source_title="Arena 53 Listing (Contact: 70225 65353)",
    ),
    VerifiedYelahankaSpec(
        slug="clayful-spirit-srinivaspur",
        title="Clayful spirit",
        short_description=(
            "Srinivaspur pottery studio for wheel pottery, hand-building, and clay modelling."
        ),
        detailed_description=(
            "Explore wheel pottery, hand-building, and clay modelling in a calm North Bengaluru "
            "studio at Clayful Spirit in Srinivaspur."
        ),
        locality="Srinivaspur",
        location_name="Clayful Spirit, Srinivaspur, Yelahanka, Bengaluru",
        latitude="13.095500",
        longitude="77.619500",
        primary_category="creative-experiences",
        secondary_categories=("wellness",),
        interest_tags=("pottery", "wheel-pottery", "hand-building", "clay", "srinivaspur"),
        search_aliases=("Clayful Spirit Pottery",),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Pottery Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=220000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Srinivaspur pottery studio verified; contact 63669 66841.",
        safety_information="Pre-booking required.",
        how_to_reach="Srinivaspur, near Yelahanka / Kogilu.",
        public_transport_guidance="Auto/cab from Kogilu Cross or Yelahanka.",
        booking_instructions="Call 63669 66841 to book a pottery session.",
        provider_name="Clayful spirit",
        source_title="Clayful Spirit Listing (Contact: 63669 66841)",
    ),
    VerifiedYelahankaSpec(
        slug="studio-ataash-jakkur",
        title="Studio Ataash",
        short_description=(
            "Jakkur ceramic studio for ceramic craftsmanship, slab pottery, and pinch pots."
        ),
        detailed_description=(
            "Learn slab pottery, pinch-pot hand-building, and ceramic craftsmanship at Studio "
            "Ataash in Jakkur."
        ),
        locality="Jakkur",
        location_name="Studio Ataash, Jakkur, Bengaluru",
        latitude="13.079500",
        longitude="77.606500",
        primary_category="creative-experiences",
        secondary_categories=("wellness",),
        interest_tags=("pottery", "slab-pottery", "pinch-pots", "ceramics", "jakkur"),
        search_aliases=("Studio Ataash Jakkur",),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Ceramics Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=220000,
        duration_min=60,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("AUTO_CAB", "CAR", "BUS"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Jakkur ceramic studio verified; contact 96111 98085.",
        safety_information="Book studio slots in advance.",
        how_to_reach="Jakkur, North Bengaluru.",
        public_transport_guidance="Auto/cab from Jakkur Cross.",
        booking_instructions="Call 96111 98085 to reserve a ceramic workshop.",
        provider_name="Studio Ataash",
        source_title="Studio Ataash Listing (Contact: 96111 98085)",
    ),
    VerifiedYelahankaSpec(
        slug="monkey-business-studio-yelahanka",
        title="Monkey Business Studio",
        short_description=(
            "Yelahanka New Town creative studio offering ceramic art and studio sessions."
        ),
        detailed_description=(
            "Explore ceramic art and creative hands-on studio sessions at Monkey Business "
            "Studio in Yelahanka New Town."
        ),
        locality="Yelahanka New Town",
        location_name="Monkey Business Studio, Yelahanka New Town, Bengaluru",
        latitude="13.100200",
        longitude="77.584500",
        primary_category="creative-experiences",
        secondary_categories=("culture",),
        interest_tags=("ceramics", "creative-studio", "pottery", "yelahanka-new-town"),
        search_aliases=("Monkey Business Yelahanka",),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Ceramic & Creative Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=60000,
        cost_max_minor=200000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Yelahanka New Town studio verified; enquire for slots.",
        safety_information="Enquire in advance for current workshop schedules.",
        how_to_reach="Yelahanka New Town, Bengaluru.",
        public_transport_guidance="BMTC buses to Yelahanka New Town.",
        provider_name="Monkey Business Studio",
        source_title="Monkey Business Studio Yelahanka Info",
    ),
    VerifiedYelahankaSpec(
        slug="sm-pottery-yelahanka-old-town",
        title="Sm pottery wholesale and retail shop",
        short_description=(
            "Discover traditional terracotta craftsmanship in Yelahanka Old Town."
        ),
        detailed_description=(
            "Explore traditional Karnataka terracotta craftsmanship, earthen cookware, and "
            "handcrafted clay wares in Yelahanka Old Town."
        ),
        locality="Yelahanka",
        location_name="Sm Pottery, Yelahanka Old Town, Bengaluru",
        latitude="13.101500",
        longitude="77.596800",
        primary_category="culture",
        secondary_categories=("creative-experiences", "local-exploration"),
        interest_tags=("terracotta", "traditional-pottery", "craft", "yelahanka"),
        search_aliases=("SM Pottery Yelahanka", "Terracotta Yelahanka"),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Traditional Terracotta Craft Workshop/Shop",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=50000,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Yelahanka Old Town terracotta discovery verified; 99723 75041.",
        safety_information="Call 99723 75041 to confirm workshop/demonstration availability.",
        how_to_reach="Yelahanka Old Town, Bengaluru.",
        public_transport_guidance="BMTC buses to Yelahanka Old Town.",
        provider_name="Sm pottery wholesale and retail shop",
        source_title="Sm Pottery Listing (Contact: 99723 75041)",
    ),
    VerifiedYelahankaSpec(
        slug="perfume-making-experience-jakkur",
        title="Perfume-making experience – Jakkur",
        short_description=(
            "Hosted beginner-friendly perfume blending workshop in Jakkur covering fragrance "
            "composition and scent notes."
        ),
        detailed_description=(
            "Learn fragrance composition, understand top/middle/base scent notes, and blend "
            "your own personalised perfume in a hosted workshop in Jakkur."
        ),
        locality="Jakkur",
        location_name="Perfume-Making Workshop, Jakkur, Bengaluru",
        latitude="13.078800",
        longitude="77.604200",
        primary_category="creative-experiences",
        secondary_categories=("social-experiences",),
        interest_tags=("perfume-making", "fragrance", "blending", "diy-scent", "jakkur"),
        search_aliases=("Jakkur Perfume Workshop", "Perfume Blending Bangalore"),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Fragrance Blending Workshop",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=120000,
        cost_max_minor=250000,
        duration_min=90,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("AUTO_CAB", "CAR", "BUS"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Jakkur perfume-making workshop verified for CRAYZME.",
        safety_information="Inform host of any fragrance sensitivities.",
        how_to_reach="Jakkur, North Bengaluru.",
        public_transport_guidance="Auto/cab from Jakkur Cross.",
        booking_instructions="Book upcoming dates via iamalive.app.",
        source_title="IamAlive — Perfume Blending Experience",
        source_url="https://www.iamalive.app/experiences?quickFilter=for_groups",
    ),
    VerifiedYelahankaSpec(
        slug="hithkari-nursery-yelahanka",
        title="Hithkari Nursery",
        short_description=(
            "10-acre guided farm tour near Yelahanka covering exotic fruit cultivation, "
            "vermicomposting, mushroom farming, hydroponics, sericulture, and farm animals "
            "(2–4 hours)."
        ),
        detailed_description=(
            "Take a 2–4 hour guided 10-acre agricultural learning tour at Hithkari Nursery — "
            "exploring hydroponics, mushroom cultivation, vermicomposting, sericulture "
            "(silkworms), exotic fruit trees, and farm animal care."
        ),
        locality="Yelahanka",
        location_name="Hithkari Nursery, North Bengaluru",
        latitude="13.128500",
        longitude="77.564200",
        primary_category="nature",
        secondary_categories=("science-learning", "local-exploration"),
        interest_tags=(
            "hydroponics",
            "mushroom-farming",
            "sericulture",
            "vermicomposting",
            "guided-farm-tour",
        ),
        search_aliases=("Hithkari Guided Farm Tour", "Hydroponics Tour Yelahanka"),
        themes=("Farming & Sustainable Living",),
        attraction_type="10-Acre Educational & Sustainable Farm",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=150000,
        duration_min=120,
        duration_max=240,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "PARTNER", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated sustainable farm tour verified for CRAYZME.",
        safety_information="Wear sun protection and outdoor shoes for walking the 10-acre farm.",
        how_to_reach="North Bengaluru (Yelahanka / Doddaballapur corridor).",
        public_transport_guidance="Cab/car from Yelahanka.",
        booking_instructions="Book the guided farm tour at hithkarinursery.com/guided-farm-tour-of-hithkari/.",
        what_to_carry=("Sun hat", "Water bottle", "Outdoor shoes"),
        provider_name="Hithkari Nursery",
        provider_website="https://hithkarinursery.com",
        source_title="Hithkari Nursery Guided Farm Tour",
        source_url="https://hithkarinursery.com/guided-farm-tour-of-hithkari/",
    ),
    VerifiedYelahankaSpec(
        slug="vtb-group-grapes-honnenahalli",
        title="VTB Group Grapes",
        short_description=(
            "Honnenahalli vineyard for grape cultivation, seasonal harvesting, and farm "
            "photography (permission required)."
        ),
        detailed_description=(
            "Explore grape cultivation and seasonal harvest photography at VTB Group Grapes in "
            "Honnenahalli (private farm — confirm visitor permission and harvest season)."
        ),
        locality="Honnenahalli",
        location_name="VTB Group Grapes, Honnenahalli, Doddaballapur Road",
        latitude="13.151800",
        longitude="77.562800",
        primary_category="nature",
        secondary_categories=("photography", "food"),
        interest_tags=("vineyard", "grapes", "harvest", "farm-photography", "honnenahalli"),
        search_aliases=("VTB Grapes Honnenahalli",),
        themes=("Farming & Sustainable Living", "Vineyard & Culinary Exploration"),
        attraction_type="Private Grape Farm",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=30000,
        cost_max_minor=100000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "PARTNER", "FRIENDS"),
        transport_options=("CAR", "BIKE", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Honnenahalli grape farm verified; contact 93439 34369.",
        safety_information="Private farm; confirm visitor permission and harvest season first.",
        how_to_reach="Honnenahalli, Doddaballapur Road.",
        public_transport_guidance="Car/cab from Yelahanka.",
        booking_instructions="Call 93439 34369 before visiting to confirm access.",
        provider_name="VTB Group Grapes",
        source_title="VTB Group Grapes Listing (Contact: 93439 34369)",
    ),
    VerifiedYelahankaSpec(
        slug="rico-wine-park-singanayakanahalli",
        title="Rico Wine Park & Vineyards",
        short_description=(
            "Singanayakanahalli vineyard exploration, winemaking education, grape stomping, "
            "and guided tasting for eligible adults (2–4 hours)."
        ),
        detailed_description=(
            "Tour the vineyards at Rico Wine Park in Singanayakanahalli, learn winemaking, "
            "join seasonal grape stomping, and enjoy guided tastings (eligible adults)."
        ),
        locality="Singanayakanahalli",
        location_name="Rico Wine Park & Vineyards, Singanayakanahalli, Yelahanka, Bengaluru",
        latitude="13.133800",
        longitude="77.571200",
        primary_category="food",
        secondary_categories=("nature", "social-experiences"),
        interest_tags=("vineyard", "wine-tasting", "grape-stomping", "singanayakanahalli"),
        search_aliases=("Rico Wine Park", "Singanayakanahalli Winery"),
        themes=("Vineyard & Culinary Exploration",),
        attraction_type="Vineyard & Wine Park",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=100000,
        cost_max_minor=250000,
        duration_min=120,
        duration_max=240,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("PARTNER", "FRIENDS", "SOLO"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Singanayakanahalli vineyard verified; 96069 67208.",
        safety_information="Alcohol tasting restricted to eligible adults; arrange designated driver.",
        how_to_reach="Singanayakanahalli, off Doddaballapur Road.",
        public_transport_guidance="Cab/car from Yelahanka (~15 min).",
        booking_instructions="Call 96069 67208 to book a vineyard tour and tasting.",
        provider_name="Rico Wine Park & Vineyards",
        source_title="Rico Wine Park Listing (Contact: 96069 67208)",
    ),
    VerifiedYelahankaSpec(
        slug="kinvah-nandi-valley-winery",
        title="Kinvah — Nandi Valley Winery",
        short_description=(
            "Nagadasanahalli winery tour covering fermentation, grape processing, winery "
            "operations, and wine appreciation for eligible adults (2–4 hours)."
        ),
        detailed_description=(
            "Explore fermentation tanks, grape processing, and guided wine appreciation at "
            "Kinvah (Nandi Valley Winery) in Nagadasanahalli."
        ),
        locality="Nagadasanahalli",
        location_name="Kinvah (Nandi Valley Winery), Nagadasanahalli, Yelahanka, Bengaluru",
        latitude="13.144800",
        longitude="77.568800",
        primary_category="food",
        secondary_categories=("science-learning", "social-experiences"),
        interest_tags=("winery-tour", "fermentation", "wine-tasting", "nagadasanahalli"),
        search_aliases=("Kinvah Winery", "Nandi Valley Winery"),
        themes=("Vineyard & Culinary Exploration",),
        attraction_type="Winery & Tasting Room",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=100000,
        cost_max_minor=250000,
        duration_min=120,
        duration_max=240,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("PARTNER", "FRIENDS", "SOLO"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Nagadasanahalli winery verified; contact 93799 07300.",
        safety_information="Wine tasting for eligible adults only; use cab/designated driver.",
        how_to_reach="Nagadasanahalli, Doddaballapur Road.",
        public_transport_guidance="Cab/car from Yelahanka.",
        booking_instructions="Call 93799 07300 or book via bangalorewinetrails.com.",
        provider_name="Kinvah — Nandi Valley Winery",
        provider_website="https://www.bangalorewinetrails.com/wine-tours-nandi-valley-winery",
        source_title="BangaloreWineTrails — Nandi Valley Winery (Contact: 93799 07300)",
        source_url="https://www.bangalorewinetrails.com/wine-tours-nandi-valley-winery",
    ),
    VerifiedYelahankaSpec(
        slug="rangoli-gardens-jakkur",
        title="Rangoli Gardens",
        short_description=(
            "Model Karnataka heritage village in Jakkur–Rachenahalli recreating rural life, "
            "traditional crafts, pottery, and regional cuisine (₹200–₹250 adult entry)."
        ),
        detailed_description=(
            "Spend 2–3 hours at Rangoli Gardens in Jakkur–Rachenahalli exploring recreated "
            "traditional Karnataka rural occupations, village architecture, pottery, and "
            "regional cuisine."
        ),
        locality="Rachenahalli",
        location_name="Rangoli Gardens, Jakkur–Rachenahalli, Bengaluru",
        latitude="13.065200",
        longitude="77.612500",
        primary_category="culture",
        secondary_categories=("heritage", "creative-experiences", "food"),
        interest_tags=("heritage-village", "rural-life", "pottery", "folk-culture", "jakkur"),
        search_aliases=("Rangoli Gardens Jakkur", "Karnataka Heritage Village"),
        themes=("Heritage & Performing Arts",),
        attraction_type="Model Heritage Village",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=20000,
        cost_max_minor=25000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "PARTNER", "FRIENDS", "SOLO"),
        transport_options=("AUTO_CAB", "CAR", "BUS"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Jakkur–Rachenahalli heritage village verified (₹200/₹250).",
        safety_information="Activities inside may carry extra charges; wear walking shoes.",
        how_to_reach="Jakkur–Rachenahalli Road, North Bengaluru.",
        public_transport_guidance="Auto/cab from Jakkur Cross or Manyata Tech Park.",
        booking_instructions="Tickets available at gate or rangoligardens.in/visit/.",
        provider_name="Rangoli Gardens",
        provider_website="https://rangoligardens.in",
        source_title="Rangoli Gardens Official Website",
        source_url="https://rangoligardens.in/visit/",
    ),
)

_PROMOTE_SLUGS: tuple[str, ...] = (
    "hesaraghatta-grasslands",
    "nrityagram-dance-campus-cultural-tour-performance-or-workshop-if-scheduled-40",
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in YELAHANKA_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    website=spec.provider_website,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified Yelahanka-area experience provider.",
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
        exp.verification_scope = "Curated Yelahanka (~15 km) verified expansion"
        exp.publication_decision_reason = "Verified Yelahanka-area experience expansion."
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
            existing.publication_decision_reason = "Verified Yelahanka extended weekend expansion."
            updated += 1

    db.commit()
    return {"created": created, "updated": updated, "total_specs": len(YELAHANKA_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("Yelahanka seed result:", res)
    engine.dispose()
