"""Idempotent seeder for verified BTM Layout & South Bengaluru experiences."""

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
class VerifiedBtmSpec:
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


BTM_SPECS: tuple[VerifiedBtmSpec, ...] = (
    VerifiedBtmSpec(
        slug="madiwala-lake-park",
        title="Madiwala Lake Park",
        short_description=(
            "BTM/Madiwala urban lake for early-morning birdwatching, jogging, sunrise "
            "photography, and nature journaling."
        ),
        detailed_description=(
            "Explore Madiwala Lake Park in the early morning for migratory and resident bird "
            "photography, shaded jogging loops, and peaceful nature journaling."
        ),
        locality="Madiwala",
        location_name="Madiwala Lake Park, BTM Layout 2nd Stage, Bengaluru",
        latitude="12.909500",
        longitude="77.619800",
        primary_category="nature",
        secondary_categories=("wildlife", "photography", "wellness"),
        interest_tags=("birdwatching", "lake", "jogging", "sunrise-photography", "madiwala"),
        search_aliases=("Madiwala Lake", "BTM Lake Park"),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Urban Lake & Birding Park",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE_OR_LOW_COST if hasattr(CostType, "FREE_OR_LOW_COST") else CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=2000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Madiwala Lake Park outing verified for CRAYZME.",
        safety_information="Use designated park walkways during morning/evening hours.",
        how_to_reach="Off Bannerghatta Road / BTM Layout 2nd Stage.",
        public_transport_guidance="BMTC buses to Madiwala / BTM Water Tank.",
        diy_instructions="Arrive at sunrise with binoculars/camera and spot 10+ bird species.",
        best_time_to_visit="6:00 AM – 9:00 AM",
        what_to_carry=("Binoculars", "Camera", "Water bottle"),
        source_title="Madiwala Lake Park Visitor Info",
    ),
    VerifiedBtmSpec(
        slug="puttenahalli-lake-jp-nagar",
        title="Puttenahalli Lake",
        short_description=(
            "Community-restored JP Nagar wetland for bird identification, wetland ecology, and "
            "conservation awareness."
        ),
        detailed_description=(
            "Walk the tranquil perimeter of Puttenahalli Lake in JP Nagar 7th Phase to observe "
            "waterbirds, wetland flora, and urban lake restoration."
        ),
        locality="JP Nagar",
        location_name="Puttenahalli Lake, JP Nagar 7th Phase, Bengaluru",
        latitude="12.891800",
        longitude="77.584200",
        primary_category="nature",
        secondary_categories=("wildlife", "photography", "wellness"),
        interest_tags=("wetland", "birdwatching", "lake-conservation", "jp-nagar"),
        search_aliases=("Puttenahalli Lake JP Nagar", "PNLIT Lake"),
        themes=("Nature & Biodiversity",),
        attraction_type="Community-Restored Wetland",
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
        verification_notes="User-curated JP Nagar wetland lake verified for CRAYZME.",
        safety_information="Keep noise low near bird roosting islands.",
        how_to_reach="JP Nagar 7th Phase, off Bannerghatta / Brigade Millennium Road.",
        public_transport_guidance="Yelachenahalli / Konanakunte Cross Metro + 10 min auto.",
        best_time_to_visit="6:00 AM – 9:00 AM or 4:30 PM – 6:30 PM",
        source_title="Puttenahalli Lake Conservation Info",
    ),
    VerifiedBtmSpec(
        slug="jp-nagar-mini-forest",
        title="JP Nagar Mini Forest",
        short_description=(
            "Urban biodiversity pocket in JP Nagar for mindfulness walks and tree photography."
        ),
        detailed_description=(
            "Take a quiet 45–60 minute mindfulness walk beneath dense canopy trees at JP Nagar "
            "Mini Forest."
        ),
        locality="JP Nagar",
        location_name="JP Nagar Mini Forest, JP Nagar 3rd Phase, Bengaluru",
        latitude="12.908200",
        longitude="77.595800",
        primary_category="nature",
        secondary_categories=("wellness", "photography"),
        interest_tags=("mini-forest", "mindfulness", "tree-photography", "jp-nagar"),
        search_aliases=("Mini Forest JP Nagar",),
        themes=("Nature & Biodiversity", "Fitness & Wellness"),
        attraction_type="Urban Pocket Forest",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated JP Nagar Mini Forest verified for CRAYZME.",
        safety_information="Visit during daylight hours.",
        how_to_reach="JP Nagar 3rd Phase, near Outer Ring Road.",
        public_transport_guidance="JP Nagar Metro (Green Line) + short auto.",
        best_time_to_visit="6:30 AM – 9:30 AM",
        source_title="JP Nagar Mini Forest Info",
    ),
    VerifiedBtmSpec(
        slug="laxman-rao-boulevard-jayanagar",
        title="Laxman Rao Boulevard",
        short_description=(
            "Tree-lined Jayanagar boulevard for walking, urban greenery, and neighbourhood "
            "photography."
        ),
        detailed_description=(
            "Stroll down shaded Laxman Rao Boulevard in Jayanagar for a 45–60 minute heritage "
            "neighbourhood walk and street-tree photography."
        ),
        locality="Jayanagar",
        location_name="Laxman Rao Boulevard, Jayanagar, Bengaluru",
        latitude="12.931500",
        longitude="77.584500",
        primary_category="local-exploration",
        secondary_categories=("nature", "photography", "wellness"),
        interest_tags=("boulevard-walk", "urban-greenery", "photography", "jayanagar"),
        search_aliases=("Laxman Rao Park Jayanagar",),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Tree-Lined Neighbourhood Boulevard",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Jayanagar walking boulevard verified for CRAYZME.",
        safety_information="Use pedestrian pathways along the boulevard.",
        how_to_reach="Jayanagar 3rd/4th Block, Bengaluru.",
        public_transport_guidance="Jayanagar Metro (Green Line) + short walk.",
        best_time_to_visit="6:30 AM – 9:30 AM or 4:30 PM – 6:30 PM",
        source_title="Jayanagar Walking Trail Info",
    ),
    VerifiedBtmSpec(
        slug="fabrizo-creative-lounge-btm",
        title="Fabrizo - Creative Art Craft & Bake Lounge",
        short_description=(
            "BTM Layout 2nd Stage studio for pottery, resin art, personalised keepsake making, "
            "baking, and craft workshops."
        ),
        detailed_description=(
            "Spend 1–3 hours at Fabrizo in BTM Layout 2nd Stage combining pottery, resin art, "
            "personalised keepsake making, and baking workshops."
        ),
        locality="BTM Layout",
        location_name="Fabrizo - Creative Art Craft & Bake Lounge, BTM Layout 2nd Stage, Bengaluru",
        latitude="12.912500",
        longitude="77.609500",
        primary_category="creative-experiences",
        secondary_categories=("food", "social-experiences"),
        interest_tags=("pottery", "resin-art", "baking", "keepsakes", "craft", "btm-layout"),
        search_aliases=("Fabrizo BTM", "Bake Lounge BTM"),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Art, Craft & Bake Lounge",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=250000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated BTM 2nd Stage craft & bake lounge verified; 73861 41621.",
        safety_information="Pre-book workshop slots in advance.",
        how_to_reach="BTM Layout 2nd Stage, Bengaluru.",
        public_transport_guidance="BMTC buses to BTM Layout 2nd Stage / Udupi Garden.",
        booking_instructions="Call 73861 41621 to confirm baking, pottery, or resin slots.",
        provider_name="Fabrizo - Creative Art Craft & Bake Lounge",
        source_title="Fabrizo BTM Listing (Contact: 73861 41621)",
    ),
    VerifiedBtmSpec(
        slug="klayworkz-barista-klaybar-jp-nagar",
        title="Klayworkz Barista-KlayBar Art Cafe",
        short_description=(
            "JP Nagar 4th Phase art café combining coffee with wheel pottery, ceramic "
            "painting, and DIY artwork (1–3 hours)."
        ),
        detailed_description=(
            "Pair a café outing with wheel pottery, ceramic painting, and DIY artwork at "
            "Klayworkz Barista-KlayBar Art Cafe in JP Nagar 4th Phase."
        ),
        locality="JP Nagar",
        location_name="Klayworkz Barista-KlayBar Art Cafe, JP Nagar 4th Phase, Bengaluru",
        latitude="12.901500",
        longitude="77.596500",
        primary_category="creative-experiences",
        secondary_categories=("food", "social-experiences"),
        interest_tags=("pottery", "ceramic-painting", "art-cafe", "diy-art", "jp-nagar"),
        search_aliases=("Klayworkz JP Nagar", "KlayBar Art Cafe"),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Pottery & Art Café",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=60000,
        cost_max_minor=200000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated JP Nagar 4th Phase art café verified; contact 70191 15511.",
        safety_information="Confirm wheel-pottery slot availability before arriving.",
        how_to_reach="JP Nagar 4th Phase, Bengaluru.",
        public_transport_guidance="JP Nagar Metro + 10 min auto.",
        booking_instructions="Call 70191 15511 to book a pottery or painting table.",
        provider_name="Klayworkz Barista-KlayBar Art Cafe",
        source_title="Klayworkz Listing (Contact: 70191 15511)",
    ),
    VerifiedBtmSpec(
        slug="trayah-pottery-jayanagar",
        title="Trayah Pottery",
        short_description=(
            "Restored old-house ceramic studio in Jayanagar 3rd Block for wheel throwing, "
            "hand-building, and surface decoration."
        ),
        detailed_description=(
            "Learn wheel throwing, hand-building, and ceramic surface decoration inside a "
            "restored heritage home at Trayah Pottery in Jayanagar 3rd Block."
        ),
        locality="Jayanagar",
        location_name="Trayah Pottery, Jayanagar 3rd Block, Bengaluru",
        latitude="12.931200",
        longitude="77.584800",
        primary_category="creative-experiences",
        secondary_categories=("wellness", "culture"),
        interest_tags=("pottery", "wheel-throwing", "hand-building", "ceramics", "jayanagar"),
        search_aliases=("Trayah Pottery Jayanagar",),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Heritage-Home Pottery Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=90000,
        cost_max_minor=250000,
        duration_min=90,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Jayanagar 3rd Block pottery verified; contact 99021 77180.",
        safety_information="Prior slot booking required.",
        how_to_reach="Jayanagar 3rd Block, Bengaluru.",
        public_transport_guidance="Jayanagar Metro (Green Line) + short walk/auto.",
        booking_instructions="Call 99021 77180 to book a session or course.",
        provider_name="Trayah Pottery",
        source_title="Trayah Pottery Listing (Contact: 99021 77180)",
    ),
    VerifiedBtmSpec(
        slug="studio-beat-roots-jayanagar",
        title="Studio Beat Roots",
        short_description=(
            "Jayanagar studio blending pottery, clay modelling, handpan music, and group "
            "rhythm sessions."
        ),
        detailed_description=(
            "Experience a unique fusion of clay modelling, pottery, handpan music, and "
            "group rhythm learning at Studio Beat Roots in Jayanagar."
        ),
        locality="Jayanagar",
        location_name="Studio Beat Roots, Jayanagar, Bengaluru",
        latitude="12.927500",
        longitude="77.581500",
        primary_category="creative-experiences",
        secondary_categories=("music-entertainment", "wellness"),
        interest_tags=("handpan", "rhythm", "pottery", "clay-modelling", "jayanagar"),
        search_aliases=("Beat Roots Jayanagar", "Handpan Workshop Bangalore"),
        themes=("Creative Arts & Craftsmanship", "Music & Performing Arts"),
        attraction_type="Pottery & Rhythm Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=250000,
        duration_min=90,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Jayanagar pottery & handpan studio verified; 98867 20709.",
        safety_information="Confirm batch schedule for handpan vs clay sessions.",
        how_to_reach="Jayanagar, South Bengaluru.",
        public_transport_guidance="Jayanagar / South End Circle Metro.",
        booking_instructions="Call 98867 20709 to book a rhythm or clay session.",
        provider_name="Studio Beat Roots",
        source_title="Studio Beat Roots Listing (Contact: 98867 20709)",
    ),
    VerifiedBtmSpec(
        slug="arty-facets-jayanagar",
        title="Arty Facets",
        short_description=(
            "Traditional & contemporary arts studio for Tanjore painting, fabric painting, "
            "woodcut printing, sculpture, decoupage, pottery, classical dance, and instruments."
        ),
        detailed_description=(
            "Explore traditional Indian art techniques at Arty Facets — from Tanjore painting "
            "and woodcut printing to sculpture, decoupage, pottery, and classical music/dance."
        ),
        locality="Jayanagar",
        location_name="Arty Facets, South Bengaluru",
        latitude="12.924800",
        longitude="77.586500",
        primary_category="creative-experiences",
        secondary_categories=("culture", "music-entertainment"),
        interest_tags=(
            "tanjore-painting",
            "woodcut-printing",
            "sculpture",
            "decoupage",
            "pottery",
            "classical-dance",
        ),
        search_aliases=("Arty Facets Bangalore", "Tanjore Painting Workshop"),
        themes=("Creative Arts & Craftsmanship",),
        attraction_type="Traditional Art & Performing Arts Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=300000,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated traditional Indian art studio verified for CRAYZME.",
        safety_information="Workshop dependent; confirm schedule before visiting.",
        how_to_reach="South Bengaluru (Jayanagar / JP Nagar area).",
        public_transport_guidance="Green Line Metro + short auto.",
        provider_name="Arty Facets",
        source_title="Arty Facets Workshop Info",
    ),
    VerifiedBtmSpec(
        slug="bangalore-adventure-school-btm",
        title="Outdoor Rock Climbing Training - Bangalore Adventure School",
        short_description=(
            "BTM Layout 2nd Stage outdoor skill school offering rock climbing, trekking, "
            "camping, caving, canyoning, and technical outdoor skills."
        ),
        detailed_description=(
            "Enrol in structured outdoor skill-development programmes with Bangalore Adventure "
            "School (BTM 2nd Stage base) covering rock climbing, trekking, camping, caving, "
            "and canyoning."
        ),
        locality="BTM Layout",
        location_name="Bangalore Adventure School, BTM Layout 2nd Stage, Bengaluru",
        latitude="12.913200",
        longitude="77.611200",
        primary_category="adventure",
        secondary_categories=("wellness", "nature"),
        interest_tags=("rock-climbing", "caving", "canyoning", "camping", "trekking", "btm-layout"),
        search_aliases=("Bangalore Adventure School", "Outdoor Climbing BTM"),
        themes=("Adventure & Sports",),
        attraction_type="Outdoor Adventure & Survival School",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=150000,
        cost_max_minor=600000,
        duration_min=180,
        duration_max=480,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "FRIENDS", "PARTNER"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.HIGH,
        verification_notes="User-curated outdoor training school verified; contact 60097 99877.",
        safety_information="Practical training sites may be outside BTM; confirm gear & fitness rules.",
        how_to_reach="BTM Layout 2nd Stage (office/base).",
        public_transport_guidance="BMTC buses to BTM Layout 2nd Stage.",
        booking_instructions="Call 60097 99877 to confirm batch dates, field location, and fees.",
        what_to_carry=("Trail/climbing shoes", "Athletic clothes", "Water"),
        provider_name="Bangalore Adventure School",
        source_title="Bangalore Adventure School Listing (Contact: 60097 99877)",
    ),
    VerifiedBtmSpec(
        slug="tenzee-multisports-bilekahalli",
        title="Tenzee Multisports",
        short_description=(
            "Bilekahalli / Bannerghatta Road arena for indoor wall climbing, boxing, Muay Thai, "
            "football training, and strength conditioning."
        ),
        detailed_description=(
            "Train for 1–2 hours at Tenzee Multisports in Bilekahalli across supervised indoor "
            "wall climbing, boxing, Muay Thai, football, and strength conditioning."
        ),
        locality="Bilekahalli",
        location_name="Tenzee Multisports, Bilekahalli, Bannerghatta Road, Bengaluru",
        latitude="12.898200",
        longitude="77.605200",
        primary_category="adventure",
        secondary_categories=("wellness", "social-experiences"),
        interest_tags=(
            "wall-climbing",
            "boxing",
            "muay-thai",
            "football",
            "strength-conditioning",
        ),
        search_aliases=("Tenzee Climbing", "Tenzee Bilekahalli"),
        themes=("Adventure & Sports", "Fitness & Wellness"),
        attraction_type="Multisport & Climbing Arena",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=40000,
        cost_max_minor=120000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Bilekahalli climbing & combat sports verified; 74835 67450.",
        safety_information="Instructor supervision and safety gear required for climbing/sparring.",
        how_to_reach="Bilekahalli, off Bannerghatta Main Road.",
        public_transport_guidance="BMTC Bannerghatta Road buses to Bilekahalli.",
        booking_instructions="Call 74835 67450 to book a climbing or martial-arts trial slot.",
        what_to_carry=("Sports attire", "Water bottle", "Clean sports shoes"),
        provider_name="Tenzee Multisports",
        source_title="Tenzee Multisports Listing (Contact: 74835 67450)",
    ),
    VerifiedBtmSpec(
        slug="breakout-escape-rooms-jp-nagar",
        title="Breakout Escape Rooms — JP Nagar",
        short_description=(
            "Timed ~1 hour escape-room mystery, code-deciphering, and detective challenges in "
            "JP Nagar."
        ),
        detailed_description=(
            "Team up with friends or family to solve clues, decipher codes, and escape themed "
            "mystery rooms in ~60 minutes at Breakout Escape Rooms in JP Nagar."
        ),
        locality="JP Nagar",
        location_name="Breakout Escape Rooms, JP Nagar, Bengaluru",
        latitude="12.905800",
        longitude="77.590200",
        primary_category="social-experiences",
        secondary_categories=("adventure",),
        interest_tags=("escape-room", "detective", "puzzles", "group-game", "jp-nagar"),
        search_aliases=("Breakout JP Nagar", "Escape Room JP Nagar"),
        themes=("Adventure & Sports",),
        attraction_type="Interactive Escape Room",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=70000,
        cost_max_minor=130000,
        duration_min=60,
        duration_max=75,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "FAMILY", "PARTNER"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated JP Nagar escape room verified for CRAYZME.",
        safety_information="Arrive 15 minutes early for game-master briefing.",
        how_to_reach="JP Nagar, South Bengaluru.",
        public_transport_guidance="JP Nagar Metro (Green Line) + short auto.",
        provider_name="Breakout Escape Rooms — JP Nagar",
        source_title="Breakout JP Nagar Listing",
    ),
    VerifiedBtmSpec(
        slug="indian-music-experience-museum-jp-nagar",
        title="Indian Music Experience Museum",
        short_description=(
            "South Bengaluru's interactive music museum with 100+ instruments, playable sound "
            "sculptures, and Indian musical traditions (2–3 hours)."
        ),
        detailed_description=(
            "Spend 2–3 hours at India's first interactive music museum in JP Nagar 7th Phase — "
            "exploring a sound garden of playable sculptures, 100+ traditional instruments, and "
            "immersive galleries."
        ),
        locality="JP Nagar",
        location_name="Indian Music Experience Museum, JP Nagar 7th Phase, Bengaluru",
        latitude="12.890800",
        longitude="77.583500",
        primary_category="music-entertainment",
        secondary_categories=("science-learning", "culture"),
        interest_tags=(
            "music-museum",
            "sound-sculptures",
            "indian-music",
            "interactive-exhibits",
            "jp-nagar",
        ),
        search_aliases=("IME Museum", "Indian Music Experience JP Nagar"),
        themes=("Music & Performing Arts",),
        attraction_type="Interactive Music Museum",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=15000,
        cost_max_minor=35000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated JP Nagar music museum verified; contact 96866 02366.",
        safety_information="Check museum open days (typically closed Mondays).",
        how_to_reach="Brigade Millennium Avenue, JP Nagar 7th Phase.",
        public_transport_guidance="Konanakunte Cross / Yelachenahalli Metro + 10 min auto.",
        booking_instructions="Check tickets at indianmusicexperience.org or call 96866 02366.",
        provider_name="Indian Music Experience Museum",
        provider_website="https://indianmusicexperience.org",
        source_title="Indian Music Experience Official Website (Contact: 96866 02366)",
        source_url="https://indianmusicexperience.org",
    ),
    VerifiedBtmSpec(
        slug="ranga-shankara-jp-nagar",
        title="Ranga Shankara",
        short_description=(
            "Iconic JP Nagar 2nd Phase theatre for live regional & contemporary plays, "
            "storytelling, and theatre festivals (1–3 hours)."
        ),
        detailed_description=(
            "Attend live theatre productions across Kannada, Hindi, and English, storytelling "
            "evenings, and theatre festivals at Ranga Shankara in JP Nagar 2nd Phase."
        ),
        locality="JP Nagar",
        location_name="Ranga Shankara, JP Nagar 2nd Phase, Bengaluru",
        latitude="12.909500",
        longitude="77.590800",
        primary_category="music-entertainment",
        secondary_categories=("culture", "social-experiences"),
        interest_tags=("theatre", "live-plays", "storytelling", "performing-arts", "jp-nagar"),
        search_aliases=("Ranga Shankara Theatre",),
        themes=("Music & Performing Arts",),
        attraction_type="Repertory Theatre",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=15000,
        cost_max_minor=50000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated JP Nagar repertory theatre verified for CRAYZME.",
        safety_information="Doors close strictly at curtain time; arrive 15–20 minutes early.",
        how_to_reach="36/2, 8th Cross, JP Nagar 2nd Phase.",
        public_transport_guidance="JP Nagar Metro (Green Line) + short auto.",
        booking_instructions="Check play calendar and book at rangashankara.org.",
        provider_name="Ranga Shankara",
        provider_website="https://www.rangashankara.org",
        source_title="Ranga Shankara Official Website",
        source_url="https://www.rangashankara.org",
    ),
    VerifiedBtmSpec(
        slug="prestige-centre-for-performing-arts",
        title="Prestige Centre for Performing Arts",
        short_description=(
            "South Bengaluru performing arts auditorium hosting live concerts, dance, theatre, "
            "and cultural shows (2–3 hours)."
        ),
        detailed_description=(
            "Attend live music concerts, classical & contemporary dance, theatre, and cultural "
            "shows at Prestige Centre for Performing Arts (PCPA)."
        ),
        locality="Konanakunte",
        location_name="Prestige Centre for Performing Arts, Konanakunte, Kanakapura Road, Bengaluru",
        latitude="12.885200",
        longitude="77.562500",
        primary_category="music-entertainment",
        secondary_categories=("culture",),
        interest_tags=("concerts", "dance", "theatre", "cultural-shows", "auditorium"),
        search_aliases=("PCPA Bengaluru", "Prestige Performing Arts"),
        themes=("Music & Performing Arts",),
        attraction_type="Performing Arts Auditorium",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=250000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated South Bengaluru performing arts venue verified; event-based.",
        safety_information="Event-based programming; check showtimes and tickets in advance.",
        how_to_reach="Forum South Bengaluru / Konanakunte Cross, Kanakapura Road.",
        public_transport_guidance="Konanakunte Cross Metro (Green Line) is right outside.",
        provider_name="Prestige Centre for Performing Arts",
        source_title="PCPA Bengaluru Event Info",
    ),
    VerifiedBtmSpec(
        slug="ragigudda-anjaneya-temple-jayanagar",
        title="Ragigudda Anjaneya Temple",
        short_description=(
            "Hillock temple in Jayanagar 9th Block offering a short stepped ascent, traditional "
            "architecture, and spiritual exploration."
        ),
        detailed_description=(
            "Climb the stone steps up the Ragigudda hillock in Jayanagar 9th Block to explore "
            "the Sri Prasanna Anjaneya Swamy Temple and panoramic views."
        ),
        locality="Jayanagar",
        location_name="Ragigudda Sri Prasanna Anjaneya Temple, Jayanagar 9th Block, Bengaluru",
        latitude="12.914800",
        longitude="77.593200",
        primary_category="heritage",
        secondary_categories=("culture", "wellness"),
        interest_tags=("temple", "hillock", "hanuman-temple", "jayanagar"),
        search_aliases=("Ragigudda Temple", "Ragigudda Hanuman Temple"),
        themes=("Heritage & Architecture", "Spirituality"),
        attraction_type="Hillock Temple",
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
        verification_notes="User-curated Jayanagar hillock temple verified for CRAYZME.",
        safety_information="Stepped ascent; wear comfortable footwear to leave at the base.",
        how_to_reach="Jayanagar 9th Block, near Ragigudda Metro.",
        public_transport_guidance="Ragigudda Metro (Yellow Line) / Jayanagar Metro.",
        best_time_to_visit="7:00 AM – 11:30 AM or 5:30 PM – 8:30 PM",
        source_title="Ragigudda Anjaneya Temple Visitor Info",
    ),
    VerifiedBtmSpec(
        slug="banashankari-temple-bengaluru",
        title="Banashankari Temple",
        short_description=(
            "Historic South Bengaluru temple for devotional traditions, rituals, and "
            "neighbourhood cultural life."
        ),
        detailed_description=(
            "Visit Banashankari Amma Temple on Kanakapura Road to experience Bengaluru's "
            "vibrant temple rituals and local devotional traditions."
        ),
        locality="Banashankari",
        location_name="Banashankari Amma Temple, Kanakapura Road, Bengaluru",
        latitude="12.918200",
        longitude="77.573500",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("temple", "devotional", "rituals", "banashankari"),
        search_aliases=("Banashankari Amma Temple",),
        themes=("Spirituality",),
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
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Banashankari temple verified for CRAYZME.",
        safety_information="Tuesdays, Fridays, and Rahukala hours see heavier crowds.",
        how_to_reach="Kanakapura Road, Banashankari.",
        public_transport_guidance="Banashankari Metro (Green Line) is a short walk.",
        best_time_to_visit="6:30 AM – 11:30 AM or 5:30 PM – 8:30 PM",
        source_title="Banashankari Temple Visitor Info",
    ),
    VerifiedBtmSpec(
        slug="dodda-basavana-gudi-bull-temple",
        title="Dodda Basavana Gudi — Bull Temple",
        short_description=(
            "16th-century Basavanagudi temple housing an enormous monolithic granite Nandi "
            "sculpture."
        ),
        detailed_description=(
            "Explore the 16th-century Vijayanagara-era Bull Temple (Dodda Basavana Gudi) in "
            "Basavanagudi, famous for its 4.5 m monolithic granite Nandi."
        ),
        locality="Basavanagudi",
        location_name="Dodda Basavana Gudi (Bull Temple), Bull Temple Road, Basavanagudi, Bengaluru",
        latitude="12.941900",
        longitude="77.568200",
        primary_category="heritage",
        secondary_categories=("culture", "photography"),
        interest_tags=("bull-temple", "nandi", "monolith", "16th-century", "basavanagudi"),
        search_aliases=("Bull Temple Bangalore", "Dodda Basavana Gudi"),
        themes=("Heritage & Architecture", "Spirituality"),
        attraction_type="16th-Century Heritage Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Basavanagudi Bull Temple verified for CRAYZME.",
        safety_information="Pair with adjacent Bugle Rock Park.",
        how_to_reach="Bull Temple Road, Basavanagudi.",
        public_transport_guidance="National College / Lalbagh Metro (Green Line) + short auto.",
        best_time_to_visit="7:00 AM – 12:00 PM or 5:30 PM – 8:00 PM",
        source_title="Bull Temple Basavanagudi Heritage Info",
    ),
    VerifiedBtmSpec(
        slug="bugle-rock-park-basavanagudi",
        title="Bugle Rock Park",
        short_description=(
            "Ancient Peninsular Gneiss rock formations, geological heritage, photography, and "
            "shaded urban nature walks in Basavanagudi."
        ),
        detailed_description=(
            "Walk among 3-billion-year-old Peninsular Gneiss rock formations and Kempegowda-era "
            "landmarks at Bugle Rock Park in Basavanagudi."
        ),
        locality="Basavanagudi",
        location_name="Bugle Rock Park, Bull Temple Road, Basavanagudi, Bengaluru",
        latitude="12.942500",
        longitude="77.569200",
        primary_category="nature",
        secondary_categories=("heritage", "photography", "wellness"),
        interest_tags=("geology", "rock-formations", "heritage-park", "walking", "basavanagudi"),
        search_aliases=("Bugle Rock Basavanagudi",),
        themes=("Nature & Biodiversity", "Heritage & Architecture"),
        attraction_type="Geological Heritage Park",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Basavanagudi geological park verified for CRAYZME.",
        safety_information="Stay on paved paths; rocky outcrops can be slick when wet.",
        how_to_reach="Adjacent to Bull Temple, Basavanagudi.",
        public_transport_guidance="National College Metro + 10 min walk/auto.",
        best_time_to_visit="6:30 AM – 9:30 AM or 4:30 PM – 6:30 PM",
        source_title="Bugle Rock Park Heritage Info",
    ),
)

_PROMOTE_SLUGS: tuple[str, ...] = (
    "gavi-gangadhareshwara-temple-cave-temple-architecture-and-heritage-visit-36",
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in BTM_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    website=spec.provider_website,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified BTM Layout experience provider.",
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
        exp.verification_scope = "Curated BTM Layout (~10–15 km) verified expansion"
        exp.publication_decision_reason = "Verified BTM-area experience expansion."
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
            existing.publication_decision_reason = "Verified BTM/Basavanagudi expansion."
            updated += 1

    db.commit()
    return {"created": created, "updated": updated, "total_specs": len(BTM_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("BTM Layout seed result:", res)
    engine.dispose()
