"""Idempotent seeder for verified Bellandur & Marathahalli experiences (~10–15 km radius)."""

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
class VerifiedBellandurSpec:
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


BELLANDUR_SPECS: tuple[VerifiedBellandurSpec, ...] = (
    VerifiedBellandurSpec(
        slug="saul-kere-lake-bellandur",
        title="Saul Kere lake – Bellandur",
        short_description=(
            "Hidden urban wetland in Bellandur for birdwatching, wetland exploration, and "
            "nature photography (1–2 hours)."
        ),
        detailed_description=(
            "Explore Saul Kere lake behind Bellandur's IT corridor for morning birdwatching, "
            "wetland ecology observation, and nature photography from land-based paths."
        ),
        locality="Bellandur",
        location_name="Saul Kere Lake, Bellandur, Bengaluru",
        latitude="12.920800",
        longitude="77.674200",
        primary_category="nature",
        secondary_categories=("wildlife", "photography", "wellness"),
        interest_tags=("birdwatching", "wetland", "lake", "nature-photography", "bellandur"),
        search_aliases=("Saul Kere", "Saul Kere Bellandur"),
        themes=("Nature & Biodiversity", "Photography"),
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
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Bellandur wetland lake verified for CRAYZME.",
        safety_information=(
            "Land-based activity only; do not swim or enter urban lake water. Check current "
            "perimeter access conditions."
        ),
        how_to_reach="Off Sarjapur–Outer Ring Road / Devarabisanahalli, Bellandur.",
        public_transport_guidance="BMTC buses to Bellandur / Ecospace + short auto.",
        diy_instructions="Walk the perimeter bund early morning for bird photography.",
        best_time_to_visit="6:00 AM – 9:00 AM",
        what_to_carry=("Binoculars", "Camera", "Water bottle"),
        source_title="Saul Kere Bellandur Public Info",
    ),
    VerifiedBellandurSpec(
        slug="iblur-lake-park-green-glen-layout",
        title="Iblur Lake Park – Green Glen Layout",
        short_description=(
            "Bellandur lakeside park in Green Glen Layout for jogging, fitness walks, and "
            "outdoor mindfulness (30–60 minutes)."
        ),
        detailed_description=(
            "Enjoy a quick 30–60 minute morning jog, fitness walk, or outdoor mindfulness "
            "session along Iblur Lake Park in Green Glen Layout."
        ),
        locality="Bellandur",
        location_name="Iblur Lake Park, Green Glen Layout, Bellandur, Bengaluru",
        latitude="12.920200",
        longitude="77.664500",
        primary_category="wellness",
        secondary_categories=("nature", "local-exploration"),
        interest_tags=("jogging", "fitness-walk", "mindfulness", "lake-park", "bellandur"),
        search_aliases=("Iblur Lake", "Green Glen Layout Park"),
        themes=("Fitness & Sports", "Nature & Biodiversity"),
        attraction_type="Neighbourhood Lakeside Park",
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
        verification_notes="User-curated Green Glen Layout lakeside park verified for CRAYZME.",
        safety_information="Land-based walking track only; do not enter lake water.",
        how_to_reach="Green Glen Layout, Iblur Junction, Bellandur.",
        public_transport_guidance="BMTC Outer Ring Road buses to Iblur.",
        best_time_to_visit="6:00 AM – 9:00 AM or 4:30 PM – 6:30 PM",
        source_title="Iblur Lake Park Visitor Info",
    ),
    VerifiedBellandurSpec(
        slug="doddanekundi-lake",
        title="Doddanekundi Lake",
        short_description=(
            "Marathahalli-corridor lake for migratory bird observation, sunrise photography, "
            "and jogging (1–2 hours)."
        ),
        detailed_description=(
            "Spot migratory waterbirds, shoot sunrise reflections, and jog the lakeside track "
            "at Doddanekundi Lake."
        ),
        locality="Doddanekundi",
        location_name="Doddanekundi Lake, Doddanekundi, Bengaluru",
        latitude="12.976800",
        longitude="77.694800",
        primary_category="nature",
        secondary_categories=("wildlife", "photography", "wellness"),
        interest_tags=("migratory-birds", "sunrise-photography", "jogging", "doddanekundi"),
        search_aliases=("Doddanekundi Kere",),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Urban Lake & Birding Spot",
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
        verification_notes="User-curated Doddanekundi Lake outing verified for CRAYZME.",
        safety_information="Land-based activity only; do not enter lake water.",
        how_to_reach="Doddanekundi, off Outer Ring Road near Marathahalli.",
        public_transport_guidance="BMTC Outer Ring Road buses to Doddanekundi.",
        best_time_to_visit="6:00 AM – 8:30 AM",
        source_title="Doddanekundi Lake Public Info",
    ),
    VerifiedBellandurSpec(
        slug="chinnappanahalli-lake-kundalahalli",
        title="Chinnappanahalli Lake – Kundalahalli",
        short_description=(
            "Kundalahalli / Marathahalli lakeside park for nature walks, sunset photography, "
            "and family outings (45–90 minutes)."
        ),
        detailed_description=(
            "Take an evening nature walk or family stroll around Chinnappanahalli Lake near "
            "Kundalahalli for sunset views and bird spotting."
        ),
        locality="Kundalahalli",
        location_name="Chinnappanahalli Lake Park, Kundalahalli, Bengaluru",
        latitude="12.963200",
        longitude="77.710800",
        primary_category="nature",
        secondary_categories=("photography", "wellness"),
        interest_tags=("nature-walk", "sunset-photography", "family-outing", "kundalahalli"),
        search_aliases=("Chinnappanahalli Lake", "Chinnappanahalli Park"),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Urban Lake Park",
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
        verification_notes="User-curated Chinnappanahalli Lake Park verified for CRAYZME.",
        safety_information="Land-based activity only; check park gate hours.",
        how_to_reach="Chinnappanahalli, off ITPL / Kundalahalli Main Road.",
        public_transport_guidance="BMTC buses to Chinnappanahalli / Kundalahalli.",
        best_time_to_visit="6:30 AM – 9:00 AM or 4:30 PM – 6:30 PM",
        source_title="Chinnappanahalli Lake Park Info",
    ),
    VerifiedBellandurSpec(
        slug="panathur-lake-island",
        title="Panathur Lake Island",
        short_description=(
            "Landscape photography and lakeside exploration at Panathur Lake Island where "
            "permitted (45–60 minutes)."
        ),
        detailed_description=(
            "Explore Panathur Lake Island's scenic shoreline for landscape photography and quiet "
            "outdoor breaks where public access is permitted."
        ),
        locality="Panathur",
        location_name="Panathur Lake Island, Panathur, Bengaluru",
        latitude="12.936500",
        longitude="77.702500",
        primary_category="photography",
        secondary_categories=("nature", "local-exploration"),
        interest_tags=("landscape-photography", "lake", "panathur"),
        search_aliases=("Panathur Lake",),
        themes=("Photography", "Nature & Biodiversity"),
        attraction_type="Lakeside Viewpoint",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("AUTO_CAB", "BIKE", "CAR"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Panathur lakeside spot verified; check access.",
        safety_information="Land-based photography only; do not enter lake water.",
        how_to_reach="Panathur Main Road, off Outer Ring Road / Kadubeesanahalli.",
        public_transport_guidance="Auto/cab from Kadubeesanahalli or Marathahalli.",
        best_time_to_visit="6:00 AM – 8:30 AM or 5:00 PM – 6:15 PM",
        source_title="Panathur Lake Island Local Guide",
    ),
    VerifiedBellandurSpec(
        slug="photo-point-bellandur",
        title="Photo Point",
        short_description=(
            "Golden-hour photography, outdoor fitness, and walking spot in the Bellandur / "
            "Panathur corridor (30–60 minutes)."
        ),
        detailed_description=(
            "Visit Photo Point for golden-hour photography, brisk outdoor walks, and casual "
            "sunset views."
        ),
        locality="Bellandur",
        location_name="Photo Point, Bellandur / Panathur Corridor, Bengaluru",
        latitude="12.931200",
        longitude="77.691500",
        primary_category="photography",
        secondary_categories=("wellness", "nature"),
        interest_tags=("golden-hour", "photography", "walking", "bellandur"),
        search_aliases=("Bellandur Photo Point",),
        themes=("Photography",),
        attraction_type="Outdoor Photography Spot",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("AUTO_CAB", "BIKE", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Bellandur golden-hour spot verified for CRAYZME.",
        safety_information="Visit during daylight/golden hour on public paths.",
        how_to_reach="Bellandur / Panathur area.",
        public_transport_guidance="Auto/cab from Bellandur.",
        best_time_to_visit="5:15 PM – 6:30 PM",
        source_title="FF21 / Local Destination Guide",
    ),
    VerifiedBellandurSpec(
        slug="red-riders-gokarting-kodathi",
        title="Red Riders Gokarting- Gokarting in Bangalore.",
        short_description=(
            "Kodathi / Sarjapur Road adventure park with outdoor go-kart racing, archery, "
            "paintball, ziplining, climbing, and giant swing (2–3 hours)."
        ),
        detailed_description=(
            "Spend 2–3 hours at Red Riders Gokarting in Kodathi (off Sarjapur Road) racing "
            "outdoor go-karts and trying archery, paintball, ziplining, climbing, and the "
            "giant swing."
        ),
        locality="Kodathi",
        location_name="Red Riders Gokarting, Kodathi, Sarjapur Road, Bengaluru",
        latitude="12.893500",
        longitude="77.711200",
        primary_category="adventure",
        secondary_categories=("social-experiences",),
        interest_tags=(
            "go-karting",
            "archery",
            "paintball",
            "ziplining",
            "giant-swing",
            "kodathi",
        ),
        search_aliases=("Red Riders Go Karting", "Red Riders Kodathi"),
        themes=("Adventure & Motorsport",),
        attraction_type="Outdoor Karting & Adventure Park",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=200000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "FAMILY", "PARTNER", "SOLO"),
        transport_options=("CAR", "AUTO_CAB", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Sarjapur Road karting & adventure park verified; 91417 17717.",
        safety_information="Closed-toe shoes required; confirm individual activity availability.",
        how_to_reach="Kodathi, off Sarjapur Road.",
        public_transport_guidance="Cab/car via Sarjapur Road (~25 min from Bellandur).",
        booking_instructions="Call 91417 17717 to confirm track slots and activity packages.",
        what_to_carry=("Closed-toe shoes",),
        provider_name="Red Riders Gokarting",
        source_title="Red Riders Gokarting Listing (Contact: 91417 17717)",
    ),
    VerifiedBellandurSpec(
        slug="aruani-grid-go-karting-dommasandra",
        title="Aruani Grid - Go-Karting in Bengaluru",
        short_description=(
            "Professional-grade motorsport karting circuit in Dommasandra for recreational "
            "karting, racing techniques, and track training (1–3 hours)."
        ),
        detailed_description=(
            "Experience a technical, pro-style karting circuit at Aruani Grid in Dommasandra "
            "with recreational karting, racing-line coaching, and organised track sessions."
        ),
        locality="Dommasandra",
        location_name="Aruani Grid, Dommasandra, Sarjapur Road, Bengaluru",
        latitude="12.878500",
        longitude="77.744800",
        primary_category="adventure",
        secondary_categories=("social-experiences",),
        interest_tags=("go-karting", "motorsport", "racing-techniques", "track", "dommasandra"),
        search_aliases=("Aruani Grid", "Aruani Go Karting"),
        themes=("Adventure & Motorsport",),
        attraction_type="Professional Motorsport Karting Circuit",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=70000,
        cost_max_minor=250000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("CAR", "BIKE", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Dommasandra pro-karting track verified; 98441 43210.",
        safety_information="Full-face helmet and closed-toe shoes mandatory on track.",
        how_to_reach="Dommasandra, off Sarjapur Road (extended Bellandur radius).",
        public_transport_guidance="Car/bike or cab via Sarjapur Road.",
        booking_instructions="Call 98441 43210 to book track sessions or coaching.",
        what_to_carry=("Closed-toe shoes",),
        provider_name="Aruani Grid",
        source_title="Aruani Grid Listing (Contact: 98441 43210)",
    ),
    VerifiedBellandurSpec(
        slug="loco-bear-jakkasandra-koramangala",
        title="Loco Bear - The Ultimate Entertainment Hub",
        short_description=(
            "Jakkasandra / Koramangala indoor hub for karting, trampolines, bowling, laser "
            "tag, VR gaming, cricket simulation, and archery (2–4 hours)."
        ),
        detailed_description=(
            "Spend 2–4 hours at Loco Bear in Jakkasandra enjoying indoor go-karting, "
            "trampoline zones, bowling, laser tag, VR gaming, cricket sims, and archery."
        ),
        locality="Jakkasandra",
        location_name="Loco Bear, Jakkasandra, Koramangala, Bengaluru",
        latitude="12.922800",
        longitude="77.631800",
        primary_category="adventure",
        secondary_categories=("social-experiences",),
        interest_tags=(
            "indoor-karting",
            "trampoline",
            "bowling",
            "laser-tag",
            "vr-gaming",
            "archery",
        ),
        search_aliases=("Loco Bear Koramangala", "Loco Bear Jakkasandra"),
        themes=("Adventure & Motorsport", "Social Gaming & Entertainment"),
        attraction_type="Indoor Entertainment & Karting Hub",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=60000,
        cost_max_minor=250000,
        duration_min=120,
        duration_max=240,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "FAMILY", "PARTNER", "SOLO"),
        transport_options=("BUS", "AUTO_CAB", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Koramangala indoor entertainment hub verified; 96635 55661.",
        safety_information="Grip socks required for trampolines; closed shoes for karting.",
        how_to_reach="Jakkasandra, near Silk Board / Koramangala 1st Block.",
        public_transport_guidance="BMTC Outer Ring Road / Koramangala buses.",
        booking_instructions="Call 96635 55661 to check combo passes and weekend slots.",
        what_to_carry=("Closed-toe shoes", "Socks"),
        provider_name="Loco Bear",
        source_title="Loco Bear Listing (Contact: 96635 55661)",
    ),
    VerifiedBellandurSpec(
        slug="indian-school-of-sports-squash",
        title="Indian School of Sports",
        short_description=(
            "Introductory squash coaching sessions and racket-skill development (listed ₹650 "
            "intro session via SWYNG)."
        ),
        detailed_description=(
            "Learn squash fundamentals, footwork, and rally skills through guided introductory "
            "coaching at Indian School of Sports."
        ),
        locality="Bellandur",
        location_name="Indian School of Sports, Bellandur / Sarjapur Corridor, Bengaluru",
        latitude="12.924500",
        longitude="77.676500",
        primary_category="wellness",
        secondary_categories=("adventure",),
        interest_tags=("squash", "racket-sports", "coaching", "fitness", "bellandur"),
        search_aliases=("Squash Coaching Bellandur", "SWYNG Squash"),
        themes=("Fitness & Sports",),
        attraction_type="Squash & Racket Coaching",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=65000,
        cost_max_minor=120000,
        duration_min=60,
        duration_max=90,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("AUTO_CAB", "BUS", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated introductory squash session verified (₹650 via SWYNG).",
        safety_information="Non-marking court shoes mandatory on squash courts.",
        how_to_reach="Bellandur / Sarjapur Road corridor.",
        public_transport_guidance="Auto/cab from Bellandur Outer Ring Road.",
        booking_instructions="Book an introductory squash session through SWYNG.",
        what_to_carry=("Non-marking court shoes", "Sportswear", "Water bottle"),
        provider_name="Indian School of Sports",
        source_title="LBB / SWYNG Squash Session Listing",
    ),
    VerifiedBellandurSpec(
        slug="the-martin-farm-sarjapur",
        title="The Martin Farm",
        short_description=(
            "Family-oriented farm near Sarjapur Road for animal interaction, animal care "
            "learning, and farm ecology (1–3 hours)."
        ),
        detailed_description=(
            "Step outside the urban routine at The Martin Farm for hands-on farm animal "
            "interaction, animal-care learning, and outdoor ecology activities."
        ),
        locality="Sarjapur Road",
        location_name="The Martin Farm, Choodasandra / Sarjapur Road, Bengaluru",
        latitude="12.891200",
        longitude="77.670800",
        primary_category="nature",
        secondary_categories=("wildlife", "local-exploration"),
        interest_tags=("farm-animals", "petting-farm", "ecology", "family-outing", "sarjapur"),
        search_aliases=("Martin Farm Bangalore", "Martin Farm Sarjapur"),
        themes=("Farming & Animal Interaction",),
        attraction_type="Interactive Family Farm",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=30000,
        cost_max_minor=80000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "PARTNER", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Sarjapur family farm verified; confirm visitor slots.",
        safety_information="Follow staff guidance around farm animals; wash hands after.",
        how_to_reach="Choodasandra, off Sarjapur Road / Hosa Road.",
        public_transport_guidance="Cab/car via Sarjapur Road.",
        booking_instructions="Confirm visitor hours and booking requirements before travelling.",
        provider_name="The Martin Farm",
        source_title="The Martin Farm Visitor Info",
    ),
    VerifiedBellandurSpec(
        slug="mother-sanctuary-sarjapur",
        title="Mother Sanctuary",
        short_description=(
            "Family-friendly Sarjapur nature sanctuary for clay stomping, pottery, tree "
            "climbing, and farm animal interaction (2–4 hours)."
        ),
        detailed_description=(
            "Spend 2–4 hours reconnecting with earth and nature at Mother Sanctuary through "
            "clay stomping, pottery, tree climbing, and farm animal care."
        ),
        locality="Sarjapur Road",
        location_name="Mother Sanctuary, Sarjapur Road Corridor, Bengaluru",
        latitude="12.885500",
        longitude="77.724500",
        primary_category="nature",
        secondary_categories=("creative-experiences", "adventure"),
        interest_tags=("clay-stomping", "pottery", "tree-climbing", "farm-animals", "family"),
        search_aliases=("Mother Sanctuary Sarjapur",),
        themes=("Farming & Animal Interaction", "Nature & Biodiversity"),
        attraction_type="Nature & Experiential Learning Sanctuary",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=200000,
        duration_min=120,
        duration_max=240,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "FRIENDS"),
        transport_options=("CAR", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Sarjapur experiential sanctuary verified for CRAYZME.",
        safety_information="Wear clothes you don't mind getting muddy; pre-book session.",
        how_to_reach="Off Sarjapur Road.",
        public_transport_guidance="Car/cab via Sarjapur Road.",
        what_to_carry=("Change of clothes", "Water bottle", "Outdoor shoes"),
        provider_name="Mother Sanctuary",
        source_title="Mother Sanctuary Experiential Listing",
    ),
    VerifiedBellandurSpec(
        slug="helens-place-marathahalli-bachata",
        title="Helen's Place",
        short_description=(
            "After-work Bachata dance and social dancing nights in the Marathahalli / "
            "Bellandur corridor."
        ),
        detailed_description=(
            "Unwind after office hours with beginner-friendly Bachata dance and social dancing "
            "sessions at Helen's Place (event-based)."
        ),
        locality="Marathahalli",
        location_name="Helen's Place, Marathahalli / Bellandur Corridor, Bengaluru",
        latitude="12.952500",
        longitude="77.701200",
        primary_category="social-experiences",
        secondary_categories=("music-entertainment", "wellness"),
        interest_tags=("bachata", "social-dancing", "after-work", "dance", "marathahalli"),
        search_aliases=("Helens Place Bachata", "Social Dancing Marathahalli"),
        themes=("Music, Dance & Social Discovery",),
        attraction_type="Social Dance Night Venue",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=30000,
        cost_max_minor=80000,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("AUTO_CAB", "BUS", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated after-work social dance listing verified; event-based.",
        safety_information="Check current Bengaluru2Go / event schedule before visiting.",
        how_to_reach="Marathahalli / Bellandur corridor.",
        public_transport_guidance="BMTC Outer Ring Road buses / cab.",
        provider_name="Helen's Place",
        source_title="Bengaluru2Go Marathahalli Event Calendar",
    ),
    VerifiedBellandurSpec(
        slug="publik-marathahalli-open-air-music",
        title="Publik",
        short_description=(
            "Open-air live music performances for after-work social discovery in the "
            "Marathahalli / Bellandur area."
        ),
        detailed_description=(
            "Catch open-air live music performances and evening social sets at Publik "
            "(event-based)."
        ),
        locality="Marathahalli",
        location_name="Publik, Marathahalli / Bellandur Corridor, Bengaluru",
        latitude="12.954200",
        longitude="77.700500",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=("live-music", "open-air", "after-work", "marathahalli"),
        search_aliases=("Publik Live Music",),
        themes=("Music, Dance & Social Discovery",),
        attraction_type="Open-Air Live Music Venue",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=30000,
        cost_max_minor=120000,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "PARTNER", "SOLO"),
        transport_options=("AUTO_CAB", "BUS", "CAR"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated open-air live music venue verified; check event calendar.",
        safety_information="Event-based; verify live band dates in advance.",
        how_to_reach="Marathahalli / Bellandur corridor.",
        public_transport_guidance="BMTC Outer Ring Road buses / cab.",
        provider_name="Publik",
        source_title="Bengaluru2Go Marathahalli Event Calendar",
    ),
    VerifiedBellandurSpec(
        slug="chin-lung-brewery-board-games",
        title="Chin Lung Brewery",
        short_description=(
            "Organised board-game meetups for after-work social gaming in the Marathahalli / "
            "Bellandur area."
        ),
        detailed_description=(
            "Join organised board-game meetup nights at Chin Lung Brewery to meet fellow "
            "players and try social strategy games (event-based)."
        ),
        locality="Marathahalli",
        location_name="Chin Lung Brewery, Marathahalli / Bellandur Corridor, Bengaluru",
        latitude="12.955800",
        longitude="77.701800",
        primary_category="social-experiences",
        secondary_categories=("food",),
        interest_tags=("board-games", "meetups", "after-work", "social-gaming", "marathahalli"),
        search_aliases=("Chin Lung Board Games",),
        themes=("Social Gaming & Entertainment",),
        attraction_type="Board-Game Meetup Venue",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=30000,
        cost_max_minor=100000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FRIENDS", "PARTNER"),
        transport_options=("AUTO_CAB", "BUS", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated board-game meetup venue verified; check event dates.",
        safety_information="Event-based meetup; confirm schedule before attending.",
        how_to_reach="Marathahalli / Bellandur corridor.",
        public_transport_guidance="BMTC Outer Ring Road buses / cab.",
        provider_name="Chin Lung Brewery",
        source_title="Bengaluru2Go Marathahalli Event Calendar",
    ),
    VerifiedBellandurSpec(
        slug="chifa-marathahalli-soul-rnb",
        title="Chifa",
        short_description=(
            "Live soul and R&B music nights in the Marathahalli / Bellandur corridor "
            "(event-based)."
        ),
        detailed_description=(
            "Spend an evening listening to live soul and R&B sets at Chifa (event-based)."
        ),
        locality="Marathahalli",
        location_name="Chifa, Marathahalli / Bellandur Corridor, Bengaluru",
        latitude="12.953200",
        longitude="77.699800",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=("soul-music", "rnb", "live-music", "after-work", "marathahalli"),
        search_aliases=("Chifa Live Music",),
        themes=("Music, Dance & Social Discovery",),
        attraction_type="Live Soul & R&B Music Venue",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=30000,
        cost_max_minor=120000,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("PARTNER", "FRIENDS", "SOLO"),
        transport_options=("AUTO_CAB", "BUS", "CAR"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated live soul/R&B music venue verified; check schedule.",
        safety_information="Event-based; confirm performance schedule in advance.",
        how_to_reach="Marathahalli / Bellandur corridor.",
        public_transport_guidance="BMTC Outer Ring Road buses / cab.",
        provider_name="Chifa",
        source_title="Bengaluru2Go Marathahalli Event Calendar",
    ),
    VerifiedBellandurSpec(
        slug="sri-venkateshwara-swamy-temple-bellandur",
        title="Sri Venkateshwara Swamy Temple",
        short_description=(
            "Traditional Bellandur temple offering classic architecture, devotional rituals, "
            "and neighbourhood spiritual heritage (30–60 minutes)."
        ),
        detailed_description=(
            "Visit Sri Venkateshwara Swamy Temple in Bellandur for a calm 30–60 minute "
            "spiritual and architectural stop."
        ),
        locality="Bellandur",
        location_name="Sri Venkateshwara Swamy Temple, Bellandur, Bengaluru",
        latitude="12.927800",
        longitude="77.675200",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("temple", "venkateshwara", "architecture", "spiritual", "bellandur"),
        search_aliases=("Bellandur Venkateshwara Temple",),
        themes=("Spirituality & Culture",),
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
        transport_options=("BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Bellandur temple verified for CRAYZME.",
        safety_information="Observe temple dress and footwear etiquette.",
        how_to_reach="Bellandur Village / Bellandur Main Road.",
        public_transport_guidance="BMTC buses to Bellandur Gate + short walk.",
        best_time_to_visit="7:00 AM – 11:30 AM or 5:30 PM – 8:30 PM",
        source_title="FF21 / Bellandur Temple Visitor Info",
    ),
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in BELLANDUR_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified Bellandur/Marathahalli experience provider.",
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
        exp.verification_scope = "Curated Bellandur & Marathahalli (~10–15 km) verified expansion"
        exp.publication_decision_reason = "Verified Bellandur/Marathahalli experience expansion."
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

    db.commit()
    return {"created": created, "updated": updated, "total_specs": len(BELLANDUR_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("Bellandur & Marathahalli seed result:", res)
    engine.dispose()
