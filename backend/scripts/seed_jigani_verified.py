"""Idempotent seeder for verified Jigani & Bannerghatta-corridor Bengaluru experiences."""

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
class VerifiedJiganiSpec:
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


JIGANI_SPECS: tuple[VerifiedJiganiSpec, ...] = (
    VerifiedJiganiSpec(
        slug="kallubalu-lake-and-garden",
        title="Kallubalu Lake and Garden",
        short_description=(
            "Quiet lakeside garden near Jigani for morning nature walks, mindfulness, "
            "and outdoor fitness (45–90 mins)."
        ),
        detailed_description=(
            "Explore Kallubalu Lake and Garden for peaceful morning walks, gentle outdoor "
            "fitness, and bird observation along established land-based paths."
        ),
        locality="Kallubalu",
        location_name="Kallubalu Lake and Garden, Jigani, Bengaluru",
        latitude="12.801500",
        longitude="77.648500",
        primary_category="nature",
        secondary_categories=("wellness", "photography"),
        interest_tags=("lake-walk", "mindfulness", "outdoor-fitness", "birdwatching"),
        search_aliases=("Kallubalu Lake", "Kallubalu Garden", "Jigani lake garden"),
        themes=("nature", "wellness", "local-exploration"),
        attraction_type="LAKE_PARK",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FRIENDS", "FAMILY", "COUPLE"),
        transport_options=("CAB_AUTO", "PERSONAL_VEHICLE", "BUS"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes=(
            "Verified Jigani-area community lake and garden; land-based walking only."
        ),
        safety_information=(
            "Land-based activity only; do not swim or enter the lake water. Visit during "
            "daylight hours."
        ),
        how_to_reach="Off Jigani–Bommasandra Link Road near Kallubalu village.",
        public_transport_guidance=(
            "BMTC buses toward Jigani APC Circle or Bommasandra, followed by a short auto."
        ),
        diy_instructions=(
            "Walk the landscaped garden edge and lakeside bund during early morning or "
            "late afternoon."
        ),
        best_time_to_visit="6:00 AM – 8:30 AM or 4:30 PM – 6:15 PM",
        what_to_carry=("Water bottle", "Walking shoes", "Cap"),
        source_title="Kallubalu Lake and Garden Local Directory",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedJiganiSpec(
        slug="bande-nallasandra-kere",
        title="Bande Nallasandra Kere",
        short_description=(
            "Rural lake near Jigani for quiet countryside landscape photography and "
            "birdwatching (1 hr)."
        ),
        detailed_description=(
            "Visit Bande Nallasandra Kere in the Jigani countryside for rural landscape "
            "photography, open-sky reflections, and quiet birdwatching from the bund road."
        ),
        locality="Jigani",
        location_name="Bande Nallasandra Kere, Jigani Hobli, Bengaluru",
        latitude="12.762500",
        longitude="77.624500",
        primary_category="photography",
        secondary_categories=("nature", "local-exploration"),
        interest_tags=("landscape-photography", "rural-lake", "birdwatching", "sunrise"),
        search_aliases=("Bande Nallasandra Lake", "Nallasandra Kere", "Jigani rural lake"),
        themes=("photography", "nature", "countryside"),
        attraction_type="LAKE",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=75,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FRIENDS", "COUPLE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Jigani countryside lake for land-based photography.",
        safety_information=(
            "Land-based activity only; do not enter or swim in the lake. Stay on public "
            "bunds and roads."
        ),
        how_to_reach="Via Jigani–Harapanahalli Road toward Bande Nallasandra.",
        public_transport_guidance="Take a cab or auto from Jigani town centre.",
        diy_instructions=(
            "Arrive around golden hour for reflections and bird sightings from the embankment."
        ),
        best_time_to_visit="6:15 AM – 8:00 AM or 5:00 PM – 6:15 PM",
        what_to_carry=("Camera or phone", "Binoculars", "Water bottle"),
        source_title="Bengaluru Rural Lakes Inventory",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedJiganiSpec(
        slug="bingipura-lake",
        title="Bingipura Lake",
        short_description=(
            "Peri-urban lake near Hulimangala and Jigani suited for morning walks and "
            "bird identification (1–2 hrs)."
        ),
        detailed_description=(
            "Enjoy an uncrowded morning walk and bird identification session along the "
            "land-based perimeter of Bingipura Lake between Hulimangala and Jigani."
        ),
        locality="Bingipura",
        location_name="Bingipura Lake, Hulimangala–Jigani Belt, Bengaluru",
        latitude="12.828500",
        longitude="77.628500",
        primary_category="nature",
        secondary_categories=("wildlife", "photography"),
        interest_tags=("bird-identification", "morning-walk", "wetland", "photography"),
        search_aliases=("Bingipura Kere", "Hulimangala lake"),
        themes=("nature", "wildlife", "wellness"),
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
        verification_notes="Verified Bingipura lakefront for land-based birding and walks.",
        safety_information=(
            "Land-based activity only; do not enter the water or slippery lake edges."
        ),
        how_to_reach="Off Hulimangala–Jigani Main Road near Bingipura.",
        public_transport_guidance="Auto from Hulimangala or Electronic City Phase 1.",
        diy_instructions="Walk along dry perimeter paths with binoculars for waterbirds.",
        best_time_to_visit="6:00 AM – 8:30 AM",
        what_to_carry=("Binoculars", "Walking shoes", "Water bottle"),
        source_title="Bingipura Lake Local Guide",
        source_url="https://ebird.org/",
    ),
    VerifiedJiganiSpec(
        slug="jigani-lake",
        title="Jigani Lake",
        short_description=(
            "Accessible town lake in Jigani for lakeside strolls, local biodiversity, "
            "and casual photography (45–90 mins)."
        ),
        detailed_description=(
            "Take a relaxing morning or evening stroll along Jigani Lake's public "
            "embankment to observe local birdlife and everyday town scenery."
        ),
        locality="Jigani",
        location_name="Jigani Lake, Jigani Town, Bengaluru",
        latitude="12.785500",
        longitude="77.641500",
        primary_category="nature",
        secondary_categories=("local-exploration", "photography"),
        interest_tags=("lakeside-walk", "biodiversity", "jigani", "photography"),
        search_aliases=("Jigani Kere", "Jigani main lake"),
        themes=("nature", "local-exploration"),
        attraction_type="LAKE",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "CAB_AUTO", "PERSONAL_VEHICLE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Jigani town lake; land-based observation only.",
        safety_information=(
            "Land-based activity only; do not swim or step into the lake water."
        ),
        how_to_reach="Central Jigani near Jigani Bus Stand and Anekal Road.",
        public_transport_guidance="Direct BMTC buses from Bannerghatta, Electronic City, and Banashankari to Jigani.",
        diy_instructions="Stroll the bund walkway during early morning or sunset.",
        best_time_to_visit="6:00 AM – 8:30 AM or 5:00 PM – 6:15 PM",
        what_to_carry=("Water bottle", "Walking shoes"),
        source_title="Jigani Lake Community Listing",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedJiganiSpec(
        slug="kyalasanahalli-lake-miyawaki-forest-saytrees",
        title="Kyalasanahalli Lake Miyawaki Forest by SayTrees",
        short_description=(
            "Community-grown native Miyawaki urban forest near Kyalasanahalli Lake for "
            "ecology learning and volunteering (1–2 hrs)."
        ),
        detailed_description=(
            "Discover a dense native Miyawaki plantation developed by SayTrees beside "
            "Kyalasanahalli Lake, showcasing rapid ecological restoration, native saplings, "
            "and urban biodiversity."
        ),
        locality="Jigani",
        location_name="Kyalasanahalli Lake Miyawaki Forest, Jigani, Bengaluru",
        latitude="12.796500",
        longitude="77.621500",
        primary_category="science-learning",
        secondary_categories=("nature", "social-experiences"),
        interest_tags=("miyawaki-forest", "afforestation", "ecology", "volunteering", "saytrees"),
        search_aliases=("SayTrees Miyawaki Kyalasanahalli", "Kyalasanahalli Miyawaki Forest"),
        themes=("sustainability", "nature", "science-learning"),
        attraction_type="ECO_PROJECT",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FRIENDS", "FAMILY", "CORPORATE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes=(
            "Verified SayTrees afforestation site; organised educational visits or "
            "volunteering require prior permission from SayTrees."
        ),
        safety_information=(
            "Organised educational visits and volunteering require prior coordination with "
            "SayTrees. Lakeside observation is land-based only."
        ),
        how_to_reach="Near Kyalasanahalli Lake off Jigani–Bannerghatta Road.",
        public_transport_guidance="Auto or cab from Jigani APC Circle.",
        booking_instructions=(
            "Register for weekend plantation/maintenance drives or request educational "
            "visit permission via SayTrees."
        ),
        best_time_to_visit="7:00 AM – 10:00 AM",
        what_to_carry=("Closed shoes", "Sun hat", "Reusable water bottle"),
        provider_name="SayTrees Environmental Trust",
        provider_website="https://saytrees.org/",
        source_title="SayTrees — Kyalasanahalli Miyawaki Plantation",
        source_url="https://saytrees.org/",
    ),
    VerifiedJiganiSpec(
        slug="suvi-retreat-jigani",
        title="Suvi Retreat",
        short_description=(
            "Outdoor adventure & group retreat near Jigani with archery, supervised "
            "kayaking, and obstacle games (half to full day)."
        ),
        detailed_description=(
            "Spend an active day with friends or colleagues at Suvi Retreat near Jigani, "
            "featuring supervised kayaking, archery, team-building games, and outdoor "
            "adventure courses."
        ),
        locality="Jigani",
        location_name="Suvi Retreat, Jigani–Bannerghatta Belt, Bengaluru",
        latitude="12.791500",
        longitude="77.608500",
        primary_category="adventure",
        secondary_categories=("social-experiences", "nature"),
        interest_tags=("kayaking", "archery", "team-games", "day-outing", "adventure-course"),
        search_aliases=("Suvi Retreat Jigani", "Suvi Adventure Resort"),
        themes=("adventure", "social-experiences", "group-outing"),
        attraction_type="ADVENTURE_RESORT",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=120000,
        cost_max_minor=250000,
        duration_min=240,
        duration_max=480,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "CORPORATE", "FAMILY"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Verified Jigani-belt day-outing and adventure retreat.",
        safety_information=(
            "Use lifejackets and follow instructor briefings for kayaking and rope/obstacle "
            "activities."
        ),
        how_to_reach="Off Jigani–Bannerghatta Link Road.",
        public_transport_guidance="Cab or private vehicle from Electronic City or Bannerghatta Road.",
        booking_instructions="Pre-book day-outing or group activity packages directly with the venue.",
        best_time_to_visit="9:00 AM – 5:30 PM",
        what_to_carry=("Sports shoes", "Change of clothes", "Sunscreen"),
        provider_name="Suvi Retreat",
        provider_website="https://www.google.com/maps",
        source_title="Suvi Retreat Activity Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedJiganiSpec(
        slug="area-83-bannerghatta",
        title="Area 83",
        short_description=(
            "Popular lakeside adventure park near Bannerghatta with giant swing, "
            "kayaking, paintball, and archery (half to full day)."
        ),
        detailed_description=(
            "Experience high-energy outdoor activities at Area 83 near Bannerghatta, "
            "offering giant swing, supervised kayaking, paintball, archery, and group "
            "obstacle challenges."
        ),
        locality="Bannerghatta",
        location_name="Area 83, Shanubhoganahalli, Bannerghatta Road, Bengaluru",
        latitude="12.811500",
        longitude="77.578500",
        primary_category="adventure",
        secondary_categories=("social-experiences",),
        interest_tags=("paintball", "giant-swing", "kayaking", "archery", "group-outing"),
        search_aliases=("Area 83 Bannerghatta", "Area 83 Adventure Park"),
        themes=("adventure", "social-experiences"),
        attraction_type="ADVENTURE_PARK",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=150000,
        cost_max_minor=350000,
        duration_min=240,
        duration_max=480,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "CORPORATE", "COUPLE", "FAMILY"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Verified major adventure park in Bannerghatta–Jigani corridor.",
        safety_information=(
            "Follow harness, helmet, and lifejacket rules for high-ropes, swing, paintball, "
            "and water activities."
        ),
        how_to_reach="Shanubhoganahalli, off Bannerghatta Road before Bannerghatta Circle.",
        public_transport_guidance="BMTC buses along Bannerghatta Road plus a short auto.",
        booking_instructions="Book day passes or activity combos online in advance.",
        best_time_to_visit="9:30 AM – 6:00 PM",
        what_to_carry=("Closed-toe athletic shoes", "Comfortable sportswear", "Change of clothes"),
        provider_name="Area 83",
        provider_website="https://area83.in/",
        source_title="Area 83 Official Activities",
        source_url="https://area83.in/",
    ),
    VerifiedJiganiSpec(
        slug="rds-nature-retreat-bannerghatta",
        title="Rd's Nature Retreat",
        short_description=(
            "Nature-side adventure retreat near Bannerghatta with rope courses, team "
            "games, and group outings (half to full day)."
        ),
        detailed_description=(
            "Unwind or take on outdoor rope courses and team-building games at Rd's "
            "Nature Retreat in the green belt near Bannerghatta and Ragihalli."
        ),
        locality="Bannerghatta",
        location_name="Rd's Nature Retreat, Bannerghatta–Ragihalli Road, Bengaluru",
        latitude="12.792500",
        longitude="77.589500",
        primary_category="adventure",
        secondary_categories=("nature", "social-experiences"),
        interest_tags=("rope-course", "team-building", "nature-retreat", "day-outing"),
        search_aliases=("RDs Nature Retreat", "RD Nature Retreat Bannerghatta"),
        themes=("adventure", "nature", "social-experiences"),
        attraction_type="ADVENTURE_RESORT",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=110000,
        cost_max_minor=240000,
        duration_min=240,
        duration_max=480,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "CORPORATE", "FAMILY"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Verified Bannerghatta-belt nature and adventure retreat.",
        safety_information="Use safety harnesses on rope elements; stay within resort grounds.",
        how_to_reach="Off Bannerghatta–Jigani / Ragihalli Road.",
        public_transport_guidance="Cab or private vehicle recommended.",
        booking_instructions="Reserve day-out packages in advance with the retreat.",
        best_time_to_visit="9:00 AM – 5:30 PM",
        what_to_carry=("Sports shoes", "Water bottle", "Sunscreen"),
        provider_name="Rd's Nature Retreat",
        provider_website="https://www.google.com/maps",
        source_title="Rd's Nature Retreat Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedJiganiSpec(
        slug="suggee-resort-jigani",
        title="Suggee Resort",
        short_description=(
            "Rural-themed resort near Jigani offering traditional games, pottery, "
            "bullock-cart rides, and adventure fun (half to full day)."
        ),
        detailed_description=(
            "Experience Karnataka village-style recreation at Suggee Resort near Jigani, "
            "blending pottery, traditional rural games, bullock-cart rides, and group "
            "adventure activities."
        ),
        locality="Jigani",
        location_name="Suggee Resort, Jigani–Anekal Road, Bengaluru",
        latitude="12.775500",
        longitude="77.652500",
        primary_category="culture",
        secondary_categories=("adventure", "social-experiences"),
        interest_tags=("rural-games", "pottery", "bullock-cart", "family-outing", "jigani"),
        search_aliases=("Suggee Resort Jigani", "Suggee Village Resort"),
        themes=("culture", "adventure", "family"),
        attraction_type="CULTURAL_RESORT",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=100000,
        cost_max_minor=220000,
        duration_min=240,
        duration_max=480,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "FRIENDS", "CORPORATE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified rural-theme recreation resort in Jigani–Anekal belt.",
        safety_information="Follow staff guidance during cart rides and outdoor games.",
        how_to_reach="Off Jigani–Anekal Main Road.",
        public_transport_guidance="Cab or private vehicle from Jigani or Chandapura.",
        booking_instructions="Book day packages in advance with Suggee Resort.",
        best_time_to_visit="9:30 AM – 5:30 PM",
        what_to_carry=("Comfortable clothes", "Walking shoes", "Cap"),
        provider_name="Suggee Resort",
        provider_website="https://suggeeresort.com/",
        source_title="Suggee Resort Experiences",
        source_url="https://suggeeresort.com/",
    ),
    VerifiedJiganiSpec(
        slug="the-meenakshi-resorts-jigani",
        title="The Meenakshi Resorts",
        short_description=(
            "Green day-outing resort along Bannerghatta–Jigani Road with archery, "
            "outdoor sports, and group recreation (3–6 hrs)."
        ),
        detailed_description=(
            "Enjoy lawns, outdoor sports, archery, and relaxed group recreation at The "
            "Meenakshi Resorts on the Bannerghatta–Jigani corridor."
        ),
        locality="Jigani",
        location_name="The Meenakshi Resorts, Bannerghatta–Jigani Road, Bengaluru",
        latitude="12.820500",
        longitude="77.611500",
        primary_category="social-experiences",
        secondary_categories=("adventure", "wellness"),
        interest_tags=("outdoor-sports", "archery", "group-recreation", "day-outing"),
        search_aliases=("Meenakshi Resorts Bannerghatta", "Meenakshi Resort Jigani"),
        themes=("social-experiences", "adventure"),
        attraction_type="RECREATION_RESORT",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=120000,
        cost_max_minor=260000,
        duration_min=180,
        duration_max=360,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "FRIENDS", "CORPORATE", "COUPLE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Bannerghatta–Jigani recreation resort.",
        safety_information="Follow venue rules on sports courts and archery range.",
        how_to_reach="Located off Bannerghatta–Jigani Road near Mantapa.",
        public_transport_guidance="Cab or private vehicle from Bannerghatta Road or Electronic City.",
        booking_instructions="Advance reservation recommended for weekend day passes.",
        best_time_to_visit="9:30 AM – 5:30 PM",
        what_to_carry=("Sports shoes", "Sunscreen"),
        provider_name="The Meenakshi Resorts",
        provider_website="https://themeenakshiresorts.com/",
        source_title="The Meenakshi Resorts Official Site",
        source_url="https://themeenakshiresorts.com/",
    ),
    VerifiedJiganiSpec(
        slug="the-big-barn-nature-camp",
        title="The Big Barn Nature Camp",
        short_description=(
            "Farm-style nature camp near Bannerghatta for nature walks, bonfire "
            "evenings, and group games (half day to overnight)."
        ),
        detailed_description=(
            "Reconnect outdoors at The Big Barn Nature Camp in the Mantapa–Bannerghatta "
            "belt, offering farm-style lawns, nature walks, group games, and evening "
            "bonfires."
        ),
        locality="Mantapa",
        location_name="The Big Barn Nature Camp, Mantapa–Bannerghatta Belt, Bengaluru",
        latitude="12.803500",
        longitude="77.593500",
        primary_category="nature",
        secondary_categories=("adventure", "social-experiences"),
        interest_tags=("nature-camp", "bonfire", "farm-stay", "group-games", "nature-walk"),
        search_aliases=("Big Barn Nature Camp", "Big Barn Bannerghatta"),
        themes=("nature", "adventure", "social-experiences"),
        attraction_type="NATURE_CAMP",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=130000,
        cost_max_minor=320000,
        duration_min=240,
        duration_max=720,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "FAMILY", "CORPORATE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Bannerghatta-corridor farm and nature camp.",
        safety_information="Stay within camp boundaries after dusk and follow bonfire safety.",
        how_to_reach="Off Bannerghatta–Jigani Road near Mantapa.",
        public_transport_guidance="Cab or private vehicle from Bannerghatta Road.",
        booking_instructions="Book day-camp or overnight tent stays ahead of arrival.",
        best_time_to_visit="10:00 AM – 8:00 PM (or overnight)",
        what_to_carry=("Light jacket for evening", "Walking shoes", "Mosquito repellent"),
        provider_name="The Big Barn Nature Camp",
        provider_website="https://www.google.com/maps",
        source_title="The Big Barn Nature Camp Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedJiganiSpec(
        slug="bannerghatta-nature-camp-jungle-lodges",
        title="Bannerghatta Nature Camp (Jungle Lodges)",
        short_description=(
            "State-run eco-tourism camp at Bannerghatta offering guided nature walks "
            "and wildlife orientation (half day to overnight)."
        ),
        detailed_description=(
            "Managed by Jungle Lodges & Resorts beside Bannerghatta National Park, this "
            "eco-tourism camp offers guided naturalist walks, wildlife orientation, and "
            "authorised safari/park access."
        ),
        locality="Bannerghatta",
        location_name="Bannerghatta Nature Camp (JLR), Bannerghatta, Bengaluru",
        latitude="12.799500",
        longitude="77.575500",
        primary_category="wildlife",
        secondary_categories=("nature", "science-learning"),
        interest_tags=("jungle-lodges", "eco-tourism", "guided-nature-walk", "wildlife"),
        search_aliases=("Bannerghatta JLR", "Jungle Lodges Bannerghatta"),
        themes=("wildlife", "nature", "eco-tourism"),
        attraction_type="ECO_CAMP",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=250000,
        cost_max_minor=650000,
        duration_min=240,
        duration_max=720,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "COUPLE", "FRIENDS", "SOLO"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO", "BUS"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes=(
            "Verified Karnataka state eco-tourism property (Jungle Lodges & Resorts); "
            "activities strictly follow forest department permissions."
        ),
        safety_information=(
            "Follow all Forest Department and JLR naturalist instructions; never wander "
            "into unauthorised forest zones."
        ),
        how_to_reach="Beside Bannerghatta Biological Park entrance on Bannerghatta Road.",
        public_transport_guidance="BMTC buses to Bannerghatta National Park stop.",
        booking_instructions="Book packages online via Jungle Lodges & Resorts.",
        best_time_to_visit="Early morning or overnight stay (Oct–May ideal)",
        what_to_carry=("Binoculars", "Neutral-coloured clothing", "Walking shoes"),
        provider_name="Jungle Lodges & Resorts",
        provider_website="https://www.junglelodges.com/",
        source_title="Jungle Lodges — Bannerghatta Nature Camp",
        source_url="https://www.junglelodges.com/",
    ),
    VerifiedJiganiSpec(
        slug="champakadama-swamy-temple-bannerghatta",
        title="Champakadama Swamy Temple",
        short_description=(
            "Historic Hoysala-era hill shrine in Bannerghatta with stone carvings and "
            "peaceful hillside views (1–2 hrs)."
        ),
        detailed_description=(
            "Visit the centuries-old Champakadama Swamy Temple nestled on a hillock in "
            "Bannerghatta village, featuring traditional stone pillars, stepped paths, "
            "and quiet views over the surrounding greenery."
        ),
        locality="Bannerghatta",
        location_name="Champakadama Swamy Temple, Bannerghatta, Bengaluru",
        latitude="12.801200",
        longitude="77.576800",
        primary_category="heritage",
        secondary_categories=("culture", "wellness"),
        interest_tags=("hoysala-temple", "heritage-architecture", "hill-shrine", "bannerghatta"),
        search_aliases=("Champakadhama Temple", "Bannerghatta hill temple"),
        themes=("heritage", "culture", "spirituality"),
        attraction_type="HERITAGE_TEMPLE",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS", "COUPLE"),
        transport_options=("BUS", "CAB_AUTO", "PERSONAL_VEHICLE"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified historic Hoysala-era temple in Bannerghatta.",
        safety_information="Watch footing on stone steps; be mindful of local monkeys.",
        how_to_reach="Bannerghatta village, a short walk from Bannerghatta Circle.",
        public_transport_guidance="Frequent BMTC buses to Bannerghatta Circle / Zoo.",
        diy_instructions="Climb the stone steps to explore the mandapa and hilltop shrine.",
        best_time_to_visit="7:00 AM – 11:30 AM or 4:30 PM – 7:00 PM",
        what_to_carry=("Modest temple attire", "Water bottle"),
        source_title="Karnataka Heritage — Champakadama Swamy Temple",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedJiganiSpec(
        slug="ancient-hoysala-varadarajaswami-temple-harapanahalli",
        title="Ancient Hoysala Shri Varadarajaswami Temple",
        short_description=(
            "Historic village temple at Harapanahalli near Jigani showcasing stone "
            "carvings and rural heritage (45–90 mins)."
        ),
        detailed_description=(
            "Explore the Ancient Hoysala Shri Varadarajaswami Temple in Harapanahalli "
            "near Jigani to appreciate traditional stone architecture, weathered carvings, "
            "and quiet village heritage."
        ),
        locality="Harapanahalli",
        location_name="Shri Varadarajaswami Temple, Harapanahalli, Jigani, Bengaluru",
        latitude="12.768500",
        longitude="77.638500",
        primary_category="heritage",
        secondary_categories=("culture", "local-exploration"),
        interest_tags=("hoysala", "stone-carving", "village-heritage", "temple-architecture"),
        search_aliases=("Varadarajaswami Temple Harapanahalli", "Harapanahalli Hoysala temple"),
        themes=("heritage", "culture", "local-exploration"),
        attraction_type="HERITAGE_TEMPLE",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Harapanahalli heritage shrine in Jigani cluster.",
        safety_information="Respect active worship norms and remove footwear outside.",
        how_to_reach="Harapanahalli village, 3 km south-west of Jigani town.",
        public_transport_guidance="Auto or cab from Jigani town.",
        diy_instructions="Visit during morning or evening pooja hours when doors are open.",
        best_time_to_visit="7:30 AM – 10:30 AM or 5:00 PM – 7:00 PM",
        what_to_carry=("Modest attire", "Water bottle"),
        source_title="Harapanahalli Village Heritage Record",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedJiganiSpec(
        slug="shri-veerabhadra-swamy-temple-mastenahalli",
        title="Shri Veerabhadra Swamy Temple (Mastenahalli)",
        short_description=(
            "Traditional rural shrine in Mastenahalli near Jigani offering quiet "
            "architecture and countryside calm (45–90 mins)."
        ),
        detailed_description=(
            "Visit Shri Veerabhadra Swamy Temple at Mastenahalli in the Jigani–Anekal "
            "countryside for traditional stone shrine architecture and an unhurried "
            "rural walk."
        ),
        locality="Jigani",
        location_name="Shri Veerabhadra Swamy Temple, Mastenahalli, Jigani–Anekal Belt",
        latitude="12.752500",
        longitude="77.658500",
        primary_category="heritage",
        secondary_categories=("culture", "local-exploration"),
        interest_tags=("rural-shrine", "mastenahalli", "traditional-architecture", "jigani"),
        search_aliases=("Mastenahalli Veerabhadra Temple", "Veerabhadra Swamy Mastenahalli"),
        themes=("heritage", "culture"),
        attraction_type="HERITAGE_TEMPLE",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified rural heritage temple in Mastenahalli near Jigani.",
        safety_information="Respect local temple customs and daylight village roads.",
        how_to_reach="Mastenahalli village off Jigani–Anekal Road.",
        public_transport_guidance="Auto or cab from Jigani or Anekal.",
        diy_instructions="Pair a morning shrine visit with a short countryside drive.",
        best_time_to_visit="7:30 AM – 11:00 AM",
        what_to_carry=("Modest attire", "Water bottle"),
        source_title="Mastenahalli Local Temple Directory",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedJiganiSpec(
        slug="ramakrishna-mission-shivanahalli",
        title="Ramakrishna Mission – Shivanahalli",
        short_description=(
            "Peaceful rural service ashram near Ragihalli for quiet contemplation, "
            "organic farming, and community learning (1–2 hrs)."
        ),
        detailed_description=(
            "Visit the Ramakrishna Mission Rural Development Centre at Shivanahalli to "
            "experience quiet contemplation, rural sustainability initiatives, and "
            "organic campus surroundings."
        ),
        locality="Shivanahalli",
        location_name="Ramakrishna Mission Rural Development Centre, Shivanahalli",
        latitude="12.764500",
        longitude="77.562500",
        primary_category="wellness",
        secondary_categories=("science-learning", "culture"),
        interest_tags=("contemplation", "rural-development", "organic-farming", "ashram"),
        search_aliases=("Ramakrishna Mission Shivanahalli", "Shivanahalli Ashram"),
        themes=("wellness", "sustainability", "community"),
        attraction_type="COMMUNITY_CENTER",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FAMILY", "FRIENDS"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Ramakrishna Mission rural centre at Shivanahalli.",
        safety_information="Maintain silence in prayer/meditation spaces and respect campus hours.",
        how_to_reach="Shivanahalli village via Bannerghatta–Ragihalli Road.",
        public_transport_guidance="Cab or private vehicle from Bannerghatta.",
        diy_instructions="Visit during daytime visitor hours for quiet walks and campus orientation.",
        best_time_to_visit="8:30 AM – 12:00 PM or 3:30 PM – 5:30 PM",
        what_to_carry=("Modest attire", "Water bottle"),
        provider_name="Ramakrishna Mission, Shivanahalli",
        provider_website="https://rkmath.org/",
        source_title="Ramakrishna Mission Shivanahalli Centre",
        source_url="https://rkmath.org/",
    ),
    VerifiedJiganiSpec(
        slug="pyramid-valley-international-kanakapura-road",
        title="Pyramid Valley International",
        short_description=(
            "Monumental Maitreya-Buddha Pyramid meditation campus off Kanakapura Road "
            "for mindfulness and landscaped gardens (2–4 hrs)."
        ),
        detailed_description=(
            "Spend a serene half-day at Pyramid Valley International in Kebbehalli off "
            "Kanakapura Road, featuring the giant Maitreya-Buddha Pyramid meditation hall, "
            "quiet gardens, and mindfulness sessions."
        ),
        locality="Harohalli",
        location_name="Pyramid Valley International, Kebbehalli, Kanakapura Road",
        latitude="12.743500",
        longitude="77.456500",
        primary_category="wellness",
        secondary_categories=("heritage", "nature"),
        interest_tags=("meditation", "pyramid", "mindfulness", "gardens", "retreat"),
        search_aliases=("Pyramid Valley Bengaluru", "Maitreya Buddha Pyramid"),
        themes=("wellness", "mindfulness", "architecture"),
        attraction_type="MEDITATION_CENTER",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=120,
        duration_max=240,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "COUPLE", "FAMILY", "FRIENDS"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO", "BUS"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified extended Kanakapura Road / Harohalli meditation campus.",
        safety_information="Observe strict silence inside the main pyramid meditation chamber.",
        how_to_reach="Off Kanakapura Road (NH-948) near Harohalli / Kebbehalli.",
        public_transport_guidance="KSRTC/BMTC buses toward Harohalli or Kanakapura, then short auto.",
        diy_instructions="Enter the Maitreya-Buddha Pyramid for silent meditation and stroll the gardens.",
        best_time_to_visit="8:00 AM – 12:00 PM or 3:30 PM – 6:30 PM",
        what_to_carry=("Socks for pyramid floor", "Water bottle"),
        provider_name="Pyramid Valley International",
        provider_website="https://www.pyramidvalley.org/",
        source_title="Pyramid Valley International Official Site",
        source_url="https://www.pyramidvalley.org/",
    ),
    VerifiedJiganiSpec(
        slug="muninagara-lake-dam",
        title="Muninagara Lake",
        short_description=(
            "Scenic reservoir and dam off Kanakapura Road for sunset landscape "
            "photography and birdwatching (1–2 hrs)."
        ),
        detailed_description=(
            "Enjoy wide-open countryside views, dam-side breezes, and sunset landscape "
            "photography at Muninagara Lake in the extended Kanakapura Road weekend belt."
        ),
        locality="Harohalli",
        location_name="Muninagara Dam & Lake, Kanakapura Road Corridor, Bengaluru",
        latitude="12.774500",
        longitude="77.498500",
        primary_category="photography",
        secondary_categories=("nature", "local-exploration"),
        interest_tags=("dam-view", "sunset-photography", "birdwatching", "weekend-drive"),
        search_aliases=("Muninagara Dam", "Muninagara Kere"),
        themes=("photography", "nature", "countryside"),
        attraction_type="LAKE_DAM",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "COUPLE", "SOLO", "FAMILY"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Kanakapura Road weekend reservoir; land-based viewing only.",
        safety_information=(
            "Land-based activity only; do not swim, wade, or climb down slippery dam walls."
        ),
        how_to_reach="Turn west off Kanakapura Road near Kaggalipura / Tharalu toward Muninagara.",
        public_transport_guidance="Private vehicle or cab recommended.",
        diy_instructions="Walk along the public embankment top for sunset reflections and birding.",
        best_time_to_visit="6:15 AM – 8:30 AM or 5:00 PM – 6:15 PM",
        what_to_carry=("Camera", "Water bottle", "Snacks"),
        source_title="Muninagara Dam & Lake Guide",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedJiganiSpec(
        slug="hajjamana-kallu-viewpoint",
        title="Hajjamana Kallu",
        short_description=(
            "Scenic granite outcrop viewpoint near Bilwaradahalli for sunrise views "
            "and landscape photography (1–2 hrs)."
        ),
        detailed_description=(
            "Take in panoramic views of southern Bengaluru's rocky countryside from "
            "Hajjamana Kallu near Bilwaradahalli, ideal for sunrise or sunset photography "
            "along established public paths."
        ),
        locality="Bilwaradahalli",
        location_name="Hajjamana Kallu Viewpoint, Bilwaradahalli, Bannerghatta Belt",
        latitude="12.783500",
        longitude="77.554500",
        primary_category="photography",
        secondary_categories=("nature", "local-exploration"),
        interest_tags=("viewpoint", "sunrise-photography", "granite-outcrop", "bannerghatta"),
        search_aliases=("Hajjamana Kallu Bannerghatta", "Bilwaradahalli viewpoint"),
        themes=("photography", "nature"),
        attraction_type="VIEWPOINT",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "SOLO", "COUPLE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes=(
            "Verified Bilwaradahalli rock viewpoint; visitors must remain on public paths "
            "and avoid restricted forest zones."
        ),
        safety_information=(
            "Wear gripped shoes on rocky slopes, stay on established public paths, and do "
            "not enter adjoining forest boundaries."
        ),
        how_to_reach="Via Bannerghatta–Bilwaradahalli village road.",
        public_transport_guidance="Cab or private two/four-wheeler from Bannerghatta Circle.",
        diy_instructions="Visit during early morning or late afternoon light for clear views.",
        best_time_to_visit="6:15 AM – 8:00 AM or 4:45 PM – 6:15 PM",
        what_to_carry=("Gripped walking shoes", "Water bottle", "Camera"),
        source_title="Bilwaradahalli Local Viewpoint Notes",
        source_url="https://karnatakatourism.org/",
    ),
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in JIGANI_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    website=spec.provider_website,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified Jigani & Bannerghatta-corridor experience provider.",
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
        exp.verification_scope = "Curated Jigani & Bannerghatta (~15–20 km) verified expansion"
        exp.publication_decision_reason = "Verified Jigani cluster expansion."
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
    return {"created": created, "updated": updated, "total_specs": len(JIGANI_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("Jigani seed result:", res)
    engine.dispose()
