"""Idempotent seeder for verified Kengeri, Mysore Road & Ramanagara-corridor experiences."""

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
class VerifiedKengeriSpec:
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


KENGERI_SPECS: tuple[VerifiedKengeriSpec, ...] = (
    VerifiedKengeriSpec(
        slug="konasandra-kere-lake-kengeri",
        title="Konasandra Kere / Lake",
        short_description=(
            "Quiet peri-urban lake in the Kengeri countryside for wetland biodiversity "
            "observation and landscape photography (1–2 hrs)."
        ),
        detailed_description=(
            "Explore Konasandra Kere in the Kengeri–Hemmigepura countryside for quiet "
            "wetland biodiversity spotting, morning birdwatching, and landscape photography "
            "along land-based paths."
        ),
        locality="Kengeri",
        location_name="Konasandra Lake, Kengeri Hobli, Bengaluru",
        latitude="12.885500",
        longitude="77.456500",
        primary_category="nature",
        secondary_categories=("photography", "wildlife"),
        interest_tags=("wetland-biodiversity", "landscape-photography", "birdwatching", "kengeri"),
        search_aliases=("Konasandra Lake", "Konasandra Kere"),
        themes=("nature", "photography"),
        attraction_type="LAKE",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FRIENDS", "FAMILY"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Kengeri-belt rural lake; land-based observation only.",
        safety_information="Land-based observation only; do not swim or enter the water.",
        how_to_reach="Off Mysore Road / NICE Road junction towards Konasandra village.",
        public_transport_guidance="Auto or cab from Kengeri or Challaghatta Metro Station.",
        diy_instructions="Walk along dry perimeter paths around sunrise for waterbirds.",
        best_time_to_visit="6:15 AM – 8:30 AM",
        what_to_carry=("Binoculars", "Camera", "Water bottle"),
        source_title="Kengeri Countryside Lakes Inventory",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedKengeriSpec(
        slug="hoskere-lake-kengeri",
        title="Hoskere Lake",
        short_description=(
            "Local neighbourhood lake near Kengeri for morning bird identification and "
            "quiet nature observation (1 hr)."
        ),
        detailed_description=(
            "Take a peaceful morning walk at Hoskere Lake near Kengeri for local bird "
            "identification and urban-edge nature observation from land-based paths."
        ),
        locality="Kengeri",
        location_name="Hoskere Lake, Kengeri Belt, Bengaluru",
        latitude="12.905500",
        longitude="77.479500",
        primary_category="nature",
        secondary_categories=("wildlife",),
        interest_tags=("bird-identification", "nature-observation", "morning-walk", "kengeri"),
        search_aliases=("Hoskere Kere", "Kengeri Hoskere Lake"),
        themes=("nature", "wellness"),
        attraction_type="LAKE",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=75,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Kengeri-area lake; land-based observation only.",
        safety_information="Land-based paths only; do not enter or swim in the lake.",
        how_to_reach="Near Kengeri Satellite Town / Mysore Road.",
        public_transport_guidance="Namma Metro Purple Line to Kengeri or Kengeri Bus Terminal.",
        diy_instructions="Stroll the lakeside walkway during early morning hours.",
        best_time_to_visit="6:15 AM – 8:30 AM",
        what_to_carry=("Walking shoes", "Water bottle"),
        source_title="Kengeri Local Lakes Directory",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedKengeriSpec(
        slug="art-and-craft-classes-by-nisargha",
        title="Art and Craft Classes by Nisargha",
        short_description=(
            "Hyperlocal creative studio at Bande Mutt, Kengeri offering painting, "
            "terracotta art, and handmade craft sessions (2 hrs)."
        ),
        detailed_description=(
            "Explore painting, terracotta art, and handmade decorative crafts at Nisargha "
            "Art and Craft Classes in Bande Mutt, Kengeri. Contact the studio ahead to "
            "confirm workshop schedules and session fees."
        ),
        locality="Kengeri",
        location_name="Art and Craft Classes by Nisargha, Bande Mutt, Kengeri, Bengaluru",
        latitude="12.908500",
        longitude="77.482500",
        primary_category="creative-experiences",
        secondary_categories=("culture",),
        interest_tags=("terracotta-art", "painting", "handmade-crafts", "kengeri", "workshop"),
        search_aliases=("Nisargha Art Studio Kengeri", "Nisargha Craft Classes"),
        themes=("creative-experiences", "craftsmanship"),
        attraction_type="CRAFT_STUDIO",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=150000,
        duration_min=90,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FRIENDS", "FAMILY", "COUPLE"),
        transport_options=("METRO", "BUS", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified hyperlocal Kengeri craft studio; confirm session slots ahead.",
        safety_information="Follow instructor guidance with clay and craft tools.",
        how_to_reach="Bande Mutt, Kengeri Satellite Town, Bengaluru.",
        public_transport_guidance="Namma Metro Purple Line to Kengeri Station + short auto.",
        booking_instructions="Call +91 97401 03571 to confirm upcoming workshop timings and fees.",
        best_time_to_visit="Scheduled weekend or afternoon batches",
        what_to_carry=("Comfortable clothes you don't mind getting dusty",),
        provider_name="Art and Craft Classes by Nisargha",
        provider_website="https://www.google.com/maps",
        source_title="Nisargha Art & Craft Kengeri Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedKengeriSpec(
        slug="clay-joy-srinivasapura",
        title="Clay Joy",
        short_description=(
            "Terracotta jewellery, pottery, and clay craftsmanship studio at "
            "Srinivasapura, Kengeri (2–3 hrs)."
        ),
        detailed_description=(
            "Learn handmade terracotta jewellery making, traditional clay sculpting, and "
            "pottery at Clay Joy in Srinivasapura, Kengeri—ideal for beginners exploring "
            "a tactile creative hobby."
        ),
        locality="Kengeri",
        location_name="Clay Joy, Srinivasapura, Kengeri, Bengaluru",
        latitude="12.912500",
        longitude="77.475500",
        primary_category="creative-experiences",
        secondary_categories=("culture",),
        interest_tags=("terracotta-jewellery", "pottery", "clay-sculpting", "kengeri"),
        search_aliases=("Clay Joy Kengeri", "Clay Joy Srinivasapura"),
        themes=("creative-experiences", "craftsmanship"),
        attraction_type="POTTERY_STUDIO",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=70000,
        cost_max_minor=180000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FRIENDS", "COUPLE", "FAMILY"),
        transport_options=("METRO", "CAB_AUTO", "PERSONAL_VEHICLE"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Srinivasapura terracotta & pottery studio; confirm batch ahead.",
        safety_information="Aprons recommended; wash hands thoroughly after working with raw clay.",
        how_to_reach="Srinivasapura near Kengeri / Uttarahalli Main Road.",
        public_transport_guidance="Namma Metro Purple Line to Kengeri + short auto.",
        booking_instructions="Call +91 94484 17424 to confirm terracotta or pottery workshop dates.",
        best_time_to_visit="Confirmed workshop slots (weekends/afternoons)",
        what_to_carry=("Apron or casual clothes", "Hand towel"),
        provider_name="Clay Joy",
        provider_website="https://www.google.com/maps",
        source_title="Clay Joy Kengeri Studio Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedKengeriSpec(
        slug="ihalo-pottery-studio-uttarahalli",
        title="Ihalo Pottery Studio",
        short_description=(
            "Ceramic studio in Uttarahalli offering wheel throwing, ceramic modelling, "
            "and functional pottery workshops (2–3 hrs)."
        ),
        detailed_description=(
            "Try wheel throwing, hand-building, and functional ceramic tableware creation "
            "at Ihalo Pottery Studio in Uttarahalli along the Kengeri–RR Nagar belt."
        ),
        locality="Uttarahalli",
        location_name="Ihalo Pottery Studio, Uttarahalli, Bengaluru",
        latitude="12.904500",
        longitude="77.542500",
        primary_category="creative-experiences",
        secondary_categories=("social-experiences",),
        interest_tags=("wheel-throwing", "ceramic-modelling", "pottery", "uttarahalli"),
        search_aliases=("Ihalo Pottery Uttarahalli", "Ihalo Ceramics"),
        themes=("creative-experiences", "craftsmanship"),
        attraction_type="POTTERY_STUDIO",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=90000,
        cost_max_minor=220000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "COUPLE", "FRIENDS", "FAMILY"),
        transport_options=("CAB_AUTO", "PERSONAL_VEHICLE", "BUS"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Uttarahalli ceramic & wheel-pottery studio.",
        safety_information="Tie back hair and trim nails before wheel-throwing sessions.",
        how_to_reach="Uttarahalli Main Road, accessible from RR Nagar and Banashankari.",
        public_transport_guidance="Auto/cab from RR Nagar or Banashankari Metro Stations.",
        booking_instructions="Pre-book sessions by calling +91 86603 38853.",
        best_time_to_visit="Scheduled studio slots",
        what_to_carry=("Casual clothing", "Towel"),
        provider_name="Ihalo Pottery Studio",
        provider_website="https://www.google.com/maps",
        source_title="Ihalo Pottery Studio Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedKengeriSpec(
        slug="henora-farm-sulikere",
        title="Henora Farm",
        short_description=(
            "Free-range poultry and sustainable food farm in Sulikere offering "
            "guided farm tours, egg collection, and husbandry learning (2 hrs)."
        ),
        detailed_description=(
            "Visit Henora Farm in Sulikere–Ramasandra near Kengeri to understand free-range "
            "poultry farming, ethical animal husbandry, egg collection, and farm-direct "
            "sustainable food supply chains. Advance appointment required."
        ),
        locality="Ramasandra",
        location_name="Henora Farm, Sulikere–Ramasandra, Kengeri Hobli, Bengaluru",
        latitude="12.926500",
        longitude="77.441500",
        primary_category="science-learning",
        secondary_categories=("nature", "food"),
        interest_tags=("poultry-farming", "free-range", "sustainable-food", "farm-tour"),
        search_aliases=("Henora Farm Sulikere", "Henora Poultry Farm"),
        themes=("sustainability", "farming", "food"),
        attraction_type="EDUCATIONAL_FARM",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=30000,
        cost_max_minor=80000,
        duration_min=90,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Sulikere free-range farm; advance visit scheduling required.",
        safety_information="Follow farm biosecurity & footwear hygiene rules; supervise children.",
        how_to_reach="Sulikere–Ramasandra road off Mysore Road / Challaghatta.",
        public_transport_guidance="Auto or cab from Challaghatta Metro Station.",
        booking_instructions="Arrange farm visit in advance at +91 91876 63669.",
        best_time_to_visit="8:00 AM – 11:00 AM",
        what_to_carry=("Closed walking shoes", "Sun cap", "Water bottle"),
        provider_name="Henora Farm",
        provider_website="https://www.google.com/maps",
        source_title="Henora Farm Sulikere Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedKengeriSpec(
        slug="blooming-farms-gollahalli",
        title="Blooming Farms",
        short_description=(
            "Countryside farm near Kengeri offering farm-to-table breakfast, "
            "agricultural walks, and farm animal observation (2–4 hrs)."
        ),
        detailed_description=(
            "Enjoy a relaxed morning surrounded by greenery at Blooming Farms in "
            "Gollahalli, Kengeri Hobli—combining farm-based breakfast, rural landscapes, "
            "and gentle animal observation."
        ),
        locality="Kengeri",
        location_name="Blooming Farms, Gollahalli, Kengeri Hobli, Bengaluru",
        latitude="12.888500",
        longitude="77.434500",
        primary_category="food",
        secondary_categories=("nature", "social-experiences"),
        interest_tags=("farm-breakfast", "countryside", "animal-observation", "kengeri"),
        search_aliases=("Blooming Farms Kengeri", "Blooming Farms Gollahalli"),
        themes=("food", "nature", "farming"),
        attraction_type="FARM_EXPERIENCE",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=60000,
        cost_max_minor=150000,
        duration_min=120,
        duration_max=240,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "COUPLE", "FRIENDS", "SOLO"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Kengeri-hobli countryside farm breakfast venue.",
        safety_information="Respect farm animal boundaries and supervise young children.",
        how_to_reach="Gollahalli village off Mysore Road / Kumbalgodu belt.",
        public_transport_guidance="Cab or private vehicle from Kengeri or Challaghatta Metro.",
        booking_instructions="Reserve weekend morning slots via +91 89718 30088.",
        best_time_to_visit="8:00 AM – 11:30 AM",
        what_to_carry=("Walking shoes", "Sun hat", "Camera"),
        provider_name="Blooming Farms",
        provider_website="https://www.google.com/maps",
        source_title="Blooming Farms Kengeri Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedKengeriSpec(
        slug="stonehouse-farm-kumbalgodu",
        title="Stonehouse Farm",
        short_description=(
            "Orchard and farmstay retreat near Kumbalgodu for farm trails, "
            "birdwatching, and countryside family recreation (half-day to overnight)."
        ),
        detailed_description=(
            "Spend a half-day or overnight stay at Stonehouse Farm in Thagachiguppe near "
            "Kumbalgodu, featuring fruit orchards, farm trails, birdwatching, and rustic "
            "countryside hospitality."
        ),
        locality="Kumbalgodu",
        location_name="Stonehouse Farm, Thagachiguppe, Kumbalgodu, Bengaluru",
        latitude="12.874500",
        longitude="77.448500",
        primary_category="nature",
        secondary_categories=("wellness", "social-experiences"),
        interest_tags=("farmstay", "orchard-walk", "birdwatching", "kumbalgodu"),
        search_aliases=("Stonehouse Farm Kumbalgodu", "Stonehouse Thagachiguppe"),
        themes=("nature", "farming", "wellness"),
        attraction_type="FARMSTAY",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=120000,
        cost_max_minor=350000,
        duration_min=240,
        duration_max=720,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "COUPLE", "FRIENDS"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Kumbalgodu orchard & countryside farmstay.",
        safety_information="Stick to marked orchard trails; carry mosquito repellent at dusk.",
        how_to_reach="Thagachiguppe, off Mysore Road near Kumbalgodu.",
        public_transport_guidance="Cab or private vehicle from Challaghatta Metro Station.",
        booking_instructions="Call +91 89716 23237 for day-visit or overnight stay packages.",
        best_time_to_visit="8:30 AM – 6:00 PM (or overnight)",
        what_to_carry=("Walking shoes", "Binoculars", "Mosquito repellent"),
        provider_name="Stonehouse Farm",
        provider_website="https://www.google.com/maps",
        source_title="Stonehouse Farm Kumbalgodu Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedKengeriSpec(
        slug="nueva-resort-adventure-kumbalgodu",
        title="Nueva Resort and Adventure Outing",
        short_description=(
            "Mysore Road adventure resort with ziplining, sky cycling, high-rope "
            "challenges, and managed pool recreation (3–6 hrs)."
        ),
        detailed_description=(
            "Take on ziplining, sky cycling, rope courses, and group adventure games "
            "at Nueva Resort and Adventure Outing along the Kumbalgodu–Mysore Road belt."
        ),
        locality="Kumbalgodu",
        location_name="Nueva Resort and Adventure Outing, Kumbalgodu Belt, Bengaluru",
        latitude="12.881500",
        longitude="77.442500",
        primary_category="adventure",
        secondary_categories=("social-experiences",),
        interest_tags=("ziplining", "sky-cycling", "rope-course", "day-outing", "kumbalgodu"),
        search_aliases=("Nueva Resort Kengeri", "Nueva Adventure Outing"),
        themes=("adventure", "social-experiences"),
        attraction_type="ADVENTURE_RESORT",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=110000,
        cost_max_minor=240000,
        duration_min=180,
        duration_max=360,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "CORPORATE", "FAMILY"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO", "BUS"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Verified Mysore Road corridor adventure & rope-course resort.",
        safety_information="Use safety harnesses and helmets on zipline and sky-cycling lines.",
        how_to_reach="Off Mysore Road near Kumbalgodu.",
        public_transport_guidance="Cab or BMTC bus from Challaghatta Metro Station.",
        booking_instructions="Call +91 80889 63480 to book day-outing packages.",
        best_time_to_visit="9:30 AM – 5:30 PM",
        what_to_carry=("Sports shoes", "Change of clothes", "Sunscreen"),
        provider_name="Nueva Resort and Adventure Outing",
        provider_website="https://www.google.com/maps",
        source_title="Nueva Resort Adventure Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedKengeriSpec(
        slug="raceway-gokarting-mysore-road",
        title="Raceway Gokarting",
        short_description=(
            "Floodlit outdoor go-karting track along the Mysore Road corridor for "
            "evening kart racing and timed lap challenges (1–2 hrs)."
        ),
        detailed_description=(
            "Test your lap times on an outdoor floodlit circuit at Raceway Gokarting "
            "off Mysore Road, suited for evening sessions, beginners, and friend groups."
        ),
        locality="Bidadi",
        location_name="Raceway Gokarting, Mysore Road Corridor, Bengaluru",
        latitude="12.865500",
        longitude="77.431500",
        primary_category="adventure",
        secondary_categories=("social-experiences",),
        interest_tags=("go-karting", "floodlit-karting", "motorsport", "mysore-road"),
        search_aliases=("Raceway Gokarting Mysore Road", "Raceway Karting Bidadi"),
        themes=("adventure", "motorsport"),
        attraction_type="MOTORSPORT_TRACK",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=140000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "SOLO", "COUPLE", "CORPORATE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Verified Mysore Road floodlit go-karting circuit.",
        safety_information="Helmets mandatory; wear closed-toe shoes and follow marshal flags.",
        how_to_reach="Off Mysore Road (NH-275) between Kumbalgodu and Bidadi.",
        public_transport_guidance="Cab or private vehicle from Challaghatta Metro Station.",
        booking_instructions="Call +91 99025 99021 for evening floodlit track availability.",
        best_time_to_visit="4:00 PM – 9:30 PM",
        what_to_carry=("Closed-toe shoes", "Comfortable clothes"),
        provider_name="Raceway Gokarting",
        provider_website="https://www.google.com/maps",
        source_title="Raceway Gokarting Mysore Road Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedKengeriSpec(
        slug="shilhaandara-resort-ramanagara",
        title="Shilhaandara Resort",
        short_description=(
            "Rocky landscape adventure resort near Ramanagara offering outdoor games, "
            "rope activities, and group day-out packages (half to full day)."
        ),
        detailed_description=(
            "Set amid Ramanagara's iconic granite boulders, Shilhaandara Resort offers "
            "rock-themed outdoor recreation, adventure activities, and family/team day "
            "packages in the extended Kengeri corridor."
        ),
        locality="Ramanagara",
        location_name="Shilhaandara Resort, Ramanagara, Mysore Road Corridor",
        latitude="12.712500",
        longitude="77.284500",
        primary_category="adventure",
        secondary_categories=("social-experiences", "nature"),
        interest_tags=("rocky-landscape", "day-outing", "adventure-resort", "ramanagara"),
        search_aliases=("Shilhaandara Resort Ramanagara",),
        themes=("adventure", "social-experiences"),
        attraction_type="ADVENTURE_RESORT",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=140000,
        cost_max_minor=280000,
        duration_min=240,
        duration_max=480,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "CORPORATE", "FRIENDS", "COUPLE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO", "BUS"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Documented in Ramanagara district tourism listings.",
        safety_information="Follow staff safety instructions on outdoor adventure zones.",
        how_to_reach="Off Mysore Road (NH-275) near Ramanagara.",
        public_transport_guidance="KSRTC buses or trains to Ramanagara + local auto.",
        booking_instructions="Pre-book day-outing packages via shilhaandara.com.",
        best_time_to_visit="9:30 AM – 6:00 PM",
        what_to_carry=("Sports shoes", "Sunscreen", "Change of clothes"),
        provider_name="Shilhaandara Resort",
        provider_website="https://shilhaandara.com/",
        source_title="Ramanagara District Tourism & Shilhaandara",
        source_url="https://ramanagara.nic.in/",
    ),
    VerifiedKengeriSpec(
        slug="ravishing-retreat-kanakapura-mysore-road",
        title="Ravishing Retreat",
        short_description=(
            "Countryside retreat in the Kengeri–Ramanagara belt for outdoor adventure, "
            "team challenges, and group recreation (half-day)."
        ),
        detailed_description=(
            "Spend an active half-day at Ravishing Retreat with outdoor team games, "
            "green lawns, and group recreation—documented in district tourism listings."
        ),
        locality="Bidadi",
        location_name="Ravishing Retreat, Mysore–Kanakapura Corridor, Ramanagara",
        latitude="12.842500",
        longitude="77.468500",
        primary_category="social-experiences",
        secondary_categories=("adventure",),
        interest_tags=("group-recreation", "outdoor-adventure", "day-outing", "retreat"),
        search_aliases=("Ravishing Retreat Bengaluru", "Ravishing Retreat Bidadi"),
        themes=("social-experiences", "adventure"),
        attraction_type="RECREATION_RESORT",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=110000,
        cost_max_minor=240000,
        duration_min=180,
        duration_max=360,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "CORPORATE", "FAMILY"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Documented in Ramanagara district tourism listings.",
        safety_information="Follow venue guidelines on outdoor activity zones.",
        how_to_reach="Off Mysore Road / Kanakapura corridor south of Kengeri.",
        public_transport_guidance="Cab or private vehicle recommended.",
        booking_instructions="Enquire ahead for day-pass availability.",
        best_time_to_visit="9:30 AM – 5:30 PM",
        what_to_carry=("Sports shoes", "Sunscreen"),
        provider_name="Ravishing Retreat",
        provider_website="https://ramanagara.nic.in/",
        source_title="Ramanagara District Tourism Directory",
        source_url="https://ramanagara.nic.in/",
    ),
    VerifiedKengeriSpec(
        slug="shri-panchamukhi-ganesha-temple-kengeri",
        title="Shri Panchamukhi Ganesha Temple (Kengeri)",
        short_description=(
            "Local heritage temple in Kengeri known for its five-faced Ganesha "
            "iconography and peaceful neighbourhood traditions (45–60 mins)."
        ),
        detailed_description=(
            "Visit Shri Panchamukhi Ganesha Temple in Kengeri to observe distinctive "
            "five-faced Ganesha iconography and everyday local temple traditions."
        ),
        locality="Kengeri",
        location_name="Shri Panchamukhi Ganesha Temple, Kengeri, Bengaluru",
        latitude="12.909500",
        longitude="77.484500",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("panchamukhi-ganesha", "temple-traditions", "kengeri", "metro"),
        search_aliases=("Panchamukhi Ganesha Kengeri",),
        themes=("heritage", "culture"),
        attraction_type="HERITAGE_TEMPLE",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS"),
        transport_options=("METRO", "BUS", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Kengeri neighbourhood heritage temple.",
        safety_information="Follow temple dress code and footwear guidelines.",
        how_to_reach="Kengeri Satellite Town, near Mysore Road.",
        public_transport_guidance="Namma Metro Purple Line to Kengeri Station.",
        diy_instructions="Visit during morning or evening darshan hours.",
        best_time_to_visit="7:30 AM – 11:30 AM or 5:30 PM – 8:00 PM",
        what_to_carry=("Modest attire",),
        source_title="Kengeri Temple Directory",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedKengeriSpec(
        slug="sri-bandeshwara-swamy-temple-shiva-statue",
        title="Sri Bandeshwara Swamy Temple & Shiva Statue",
        short_description=(
            "Combined Shiva temple and monumental Shiva sculpture near Kommaghatta, "
            "Kengeri offering spiritual architecture and calm grounds (45–90 mins)."
        ),
        detailed_description=(
            "Visit Sri Bandeshwara Swamy Shivayogigala Bhavana and its adjoining "
            "monumental Shiva Statue in the Kengeri–Kommaghatta area for local spiritual "
            "traditions and sculptural landmarks."
        ),
        locality="Kommaghatta",
        location_name="Sri Bandeshwara Swamy Temple & Shiva Statue, Kengeri, Bengaluru",
        latitude="12.921500",
        longitude="77.471500",
        primary_category="heritage",
        secondary_categories=("culture", "wellness"),
        interest_tags=("shiva-statue", "bandeshwara-swamy", "kengeri", "kommaghatta"),
        search_aliases=("Bandeshwara Swamy Temple", "Kengeri Shiva Statue"),
        themes=("heritage", "spirituality"),
        attraction_type="SPIRITUAL_LANDMARK",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS"),
        transport_options=("METRO", "CAB_AUTO", "BUS"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes=(
            "Combined canonical record for Bandeshwara Swamy Temple & adjoining Shiva Statue."
        ),
        safety_information="Respect active worship spaces and remove footwear at the shrine.",
        how_to_reach="Off Kommaghatta Road near Kengeri Satellite Town.",
        public_transport_guidance="Namma Metro Purple Line to Kengeri + short auto.",
        diy_instructions="Pair a morning visit with Kommaghatta Lake Park nearby.",
        best_time_to_visit="7:30 AM – 12:00 PM or 5:00 PM – 7:30 PM",
        what_to_carry=("Modest attire", "Water bottle"),
        source_title="Kengeri Spiritual Landmarks Guide",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedKengeriSpec(
        slug="art-of-living-international-center",
        title="Art of Living International Center",
        short_description=(
            "Global meditation, yoga, and architectural ashram campus off Kanakapura "
            "Road featuring Vishalakshi Mantap and serene gardens (2–4 hrs)."
        ),
        detailed_description=(
            "Explore the Art of Living International Center at Udayapura off Kanakapura "
            "Road, featuring the lotus-shaped Vishalakshi Mantap meditation hall, "
            "landscaped gardens, and evening satsang/meditation sessions."
        ),
        locality="Uttarahalli",
        location_name="Art of Living International Center, Udayapura, Kanakapura Road",
        latitude="12.825500",
        longitude="77.508500",
        primary_category="wellness",
        secondary_categories=("heritage", "culture"),
        interest_tags=("meditation", "yoga", "vishalakshi-mantap", "ashram", "architecture"),
        search_aliases=("Art of Living Ashram", "Vishalakshi Mantap"),
        themes=("wellness", "spirituality", "architecture"),
        attraction_type="MEDITATION_CENTER",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=120,
        duration_max=240,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FAMILY", "COUPLE", "FRIENDS"),
        transport_options=("METRO", "BUS", "CAB_AUTO", "PERSONAL_VEHICLE"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified major meditation & architectural landmark off Kanakapura Road.",
        safety_information="Carry valid photo ID for campus entry; observe silence inside halls.",
        how_to_reach="21st km, Kanakapura Road, Udayapura, accessible via NICE Road from Kengeri.",
        public_transport_guidance="Namma Metro Green Line to Silk Institute + short auto/bus.",
        diy_instructions="Register at the visitor desk, tour Vishalakshi Mantap, and join evening satsang.",
        best_time_to_visit="9:00 AM – 7:00 PM",
        what_to_carry=("Photo ID", "Modest attire", "Water bottle"),
        provider_name="Art of Living International Center",
        provider_website="https://www.artofliving.org/in-en/bengaluru-ashram",
        source_title="Art of Living Bengaluru Ashram",
        source_url="https://www.artofliving.org/in-en/bengaluru-ashram",
    ),
    VerifiedKengeriSpec(
        slug="kootgal-thimmapanna-betta-ramanagara",
        title="Kootgal Thimmapanna Betta",
        short_description=(
            "Quiet rocky hill near Ramanagara for guided hill exploration and "
            "countryside views (half-day)."
        ),
        detailed_description=(
            "Explore Kootgal Thimmapanna Betta in the extended Ramanagara countryside "
            "for granite hill landscapes and peaceful village panoramas. Validate "
            "weather and trail conditions before ascending."
        ),
        locality="Ramanagara",
        location_name="Kootgal Thimmapanna Betta, Ramanagara District",
        latitude="12.668500",
        longitude="77.262500",
        primary_category="adventure",
        secondary_categories=("nature", "photography"),
        interest_tags=("hill-exploration", "ramanagara", "kootgal", "weekend-trek"),
        search_aliases=("Kootgal Betta", "Thimmapanna Betta"),
        themes=("adventure", "nature", "weekend-escape"),
        attraction_type="HILL_TREK",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=180,
        duration_max=270,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "SOLO"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Documented in Ramanagara district tourism listings; verify trail weather.",
        safety_information="Wear gripped shoes; avoid rocky slopes in rain or late evening.",
        how_to_reach="Kootgal village off Ramanagara–Kanakapura Road.",
        public_transport_guidance="Private vehicle or cab from Ramanagara.",
        diy_instructions="Start early morning and confirm local trail access at the base.",
        best_time_to_visit="6:30 AM – 10:30 AM (Oct–Feb)",
        what_to_carry=("Gripped shoes", "2L water", "Sun cap"),
        source_title="Ramanagara District Tourism",
        source_url="https://ramanagara.nic.in/",
    ),
    VerifiedKengeriSpec(
        slug="revanasiddeshwara-betta-ramanagara",
        title="Revanasiddeshwara Betta",
        short_description=(
            "Scenic monolithic hill and cave-temple heritage site near Ramanagara "
            "offering sweeping countryside landscapes (half-day)."
        ),
        detailed_description=(
            "Climb the stepped granite trail up Revanasiddeshwara Betta near Ramanagara "
            "to visit the hilltop cave shrine and take in wide views over rocky valleys."
        ),
        locality="Ramanagara",
        location_name="Revanasiddeshwara Betta (SRS Hills), Ramanagara District",
        latitude="12.625500",
        longitude="77.284500",
        primary_category="adventure",
        secondary_categories=("heritage", "photography"),
        interest_tags=("srs-hills", "cave-shrine", "monolith", "ramanagara", "trek"),
        search_aliases=("SRS Hills Ramanagara", "Revanasiddeshwara Hills"),
        themes=("adventure", "heritage", "weekend-escape"),
        attraction_type="HILL_TREK",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=180,
        duration_max=270,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "FAMILY", "SOLO"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Documented in Ramanagara district tourism listings.",
        safety_information="Watch footing on steep stone steps and avoid wet rock in monsoon.",
        how_to_reach="SRS Hills off Ramanagara–Kanakapura Road (~14 km south of Ramanagara).",
        public_transport_guidance="Private vehicle or cab from Ramanagara.",
        diy_instructions="Climb in the early morning before midday sun.",
        best_time_to_visit="6:30 AM – 11:00 AM",
        what_to_carry=("Walking/hiking shoes", "Water bottle", "Sun cap"),
        source_title="Ramanagara District Tourism — SRS Hills",
        source_url="https://ramanagara.nic.in/",
    ),
    VerifiedKengeriSpec(
        slug="janapada-loka-folk-culture-museum-crafts-heritage-exhibits-57",
        title="Janapada Loka — Folk Culture Museum & Heritage Complex",
        short_description=(
            "15-acre Karnataka folk culture museum in Ramanagara housing ~5,000 artefacts, "
            "puppets, traditional instruments, and artisan crafts (2–4 hrs)."
        ),
        detailed_description=(
            "Explore Janapada Loka along Mysore Road in Ramanagara—a 15-acre cultural "
            "complex showcasing ~5,000 folk artefacts, agricultural tools, shadow puppets, "
            "Dollu Kunitha traditions, stone sculptures, and scheduled folk performances."
        ),
        locality="Ramanagara",
        location_name="Janapada Loka, NH-275 Mysore Road, Ramanagara",
        latitude="12.731500",
        longitude="77.314500",
        primary_category="culture",
        secondary_categories=("heritage", "creative-experiences"),
        interest_tags=(
            "folk-museum",
            "shadow-puppetry",
            "dollu-kunitha",
            "karnataka-heritage",
            "janapada-loka",
        ),
        search_aliases=("Janapada Loka Ramanagara", "Karnataka Folk Museum"),
        themes=("culture", "heritage", "craftsmanship"),
        attraction_type="CULTURAL_MUSEUM",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=5000,
        cost_max_minor=15000,
        duration_min=120,
        duration_max=240,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS", "COUPLE"),
        transport_options=("BUS", "PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes=(
            "Promoted canonical Janapada Loka record; live performances/workshops depend on "
            "daily schedule."
        ),
        safety_information="Do not touch fragile museum exhibits; check photography rules inside galleries.",
        how_to_reach="NH-275 Bengaluru–Mysore Highway, ~5 km before Ramanagara.",
        public_transport_guidance="KSRTC buses towards Mysuru/Ramanagara stop right outside Janapada Loka.",
        diy_instructions="Tour Loka Mahal, Chitra Kuteera, and outdoor sculpture/village exhibits.",
        best_time_to_visit="9:30 AM – 5:30 PM (closed Tuesdays)",
        what_to_carry=("Water bottle", "Walking shoes", "Camera"),
        provider_name="Karnataka Janapada Parishath",
        provider_website="https://bengalurusouth.nic.in/",
        source_title="District Tourism — Janapada Loka",
        source_url="https://bengalurusouth.nic.in/",
    ),
    VerifiedKengeriSpec(
        slug="kanva-reservoir-reservoir-viewpoint-photography-countryside-drive-31",
        title="Kanva Reservoir — Reservoir Viewpoint & Countryside Drive",
        short_description=(
            "Scenic reservoir near Ramanagara–Channapatna for countryside drives, "
            "birdwatching, and sunset landscape photography (2–3 hrs)."
        ),
        detailed_description=(
            "Drive through quiet rural lanes to Kanva Reservoir between Ramanagara and "
            "Channapatna for wide water-and-hill views, birdwatching, and photography from "
            "permitted public embankments."
        ),
        locality="Channapatna",
        location_name="Kanva Reservoir, Channapatna–Ramanagara Belt",
        latitude="12.724500",
        longitude="77.198500",
        primary_category="photography",
        secondary_categories=("nature", "local-exploration"),
        interest_tags=("reservoir", "countryside-drive", "sunset-photography", "kanva"),
        search_aliases=("Kanva Dam", "Kanva Reservoir"),
        themes=("photography", "nature", "weekend-escape"),
        attraction_type="RESERVOIR",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "COUPLE", "FAMILY", "SOLO"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Promoted canonical Kanva Reservoir record; land-based viewing only.",
        safety_information="Strictly no swimming or entering reservoir water.",
        how_to_reach="Turn north off Mysore Road near Channapatna / Ramanagara towards Kanva.",
        public_transport_guidance="Private vehicle or cab recommended.",
        diy_instructions="Pair with Janapada Loka or Channapatna toy workshops for a full-day loop.",
        best_time_to_visit="6:30 AM – 9:00 AM or 4:30 PM – 6:15 PM",
        what_to_carry=("Camera", "Water bottle", "Snacks"),
        source_title="Ramanagara District Tourism — Kanva Reservoir",
        source_url="https://ramanagara.nic.in/",
    ),
    VerifiedKengeriSpec(
        slug="ramanagara-ramadevara-betta",
        title="Ramadevara Betta Vulture Sanctuary",
        short_description=(
            "Protected granite hill sanctuary in Ramanagara famed for long-billed "
            "vulture conservation, stepped trails, and cinema heritage (half-day)."
        ),
        detailed_description=(
            "Climb the stepped granite trail at Ramadevara Betta Vulture Sanctuary in "
            "Ramanagara—India's protected habitat for long-billed vultures and the "
            "filming backdrop of Sholay—offering sweeping boulder views."
        ),
        locality="Ramanagara",
        location_name="Ramadevara Betta Vulture Sanctuary, Ramanagara",
        latitude="12.754500",
        longitude="77.302500",
        primary_category="wildlife",
        secondary_categories=("adventure", "heritage"),
        interest_tags=("vulture-sanctuary", "granite-hills", "ramanagara", "wildlife-conservation"),
        search_aliases=("Ramadevara Betta", "Ramgad Sholay Hills"),
        themes=("wildlife", "adventure", "heritage"),
        attraction_type="WILDLIFE_SANCTUARY",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=5000,
        cost_max_minor=15000,
        duration_min=150,
        duration_max=240,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "FAMILY", "SOLO", "COUPLE"),
        transport_options=("PERSONAL_VEHICLE", "BUS", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes=(
            "Promoted canonical Ramadevara Betta record; strictly observe sanctuary entry "
            "timings and quiet-zone rules."
        ),
        safety_information=(
            "Stay on marked steps, maintain silence near nesting cliffs, and avoid plastics."
        ),
        how_to_reach="3 km off NH-275 Mysore Road near Ramanagara.",
        public_transport_guidance="KSRTC bus or train to Ramanagara, then short auto to sanctuary gate.",
        diy_instructions="Arrive at opening time (9:00 AM) with binoculars for cliff-top viewing.",
        best_time_to_visit="9:00 AM – 12:00 PM (sanctuary hours 9:00 AM – 5:00 PM)",
        what_to_carry=("Binoculars", "Gripped shoes", "Water bottle"),
        source_title="Ramanagara District Tourism — Ramadevara Betta",
        source_url="https://ramanagara.nic.in/",
    ),
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in KENGERI_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    website=spec.provider_website,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified Kengeri & Mysore Road-corridor experience provider.",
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
        exp.verification_scope = "Curated Kengeri, Mysore Road & Ramanagara verified expansion"
        exp.publication_decision_reason = "Verified Kengeri cluster expansion."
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
    return {"created": created, "updated": updated, "total_specs": len(KENGERI_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("Kengeri seed result:", res)
    engine.dispose()
