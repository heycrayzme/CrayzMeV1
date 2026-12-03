"""Idempotent seeder for verified North & West Bengaluru experiences around Yeshwanthpur."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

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
from sqlalchemy import select
from sqlalchemy.orm import Session


@dataclass(frozen=True, slots=True)
class VerifiedExperienceSpec:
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


NORTH_WEST_BENGALURU_SPECS: tuple[VerifiedExperienceSpec, ...] = (
    VerifiedExperienceSpec(
        slug="jaya-prakash-narayana-park",
        title="Jaya Prakash Narayana Park",
        short_description=(
            "85-acre biodiversity park in Mathikere for medicinal plant spotting, birdwatching, "
            "jogging, and nature photography."
        ),
        detailed_description=(
            "Explore the 85-acre Jaya Prakash Narayana (JP) Park in Mathikere featuring themed "
            "gardens, medicinal plants, musical fountain grounds, and quiet morning walking loops."
        ),
        locality="Mathikere",
        location_name="Jaya Prakash Narayana Park, Mathikere, Bengaluru",
        latitude="13.028000",
        longitude="77.549500",
        primary_category="nature",
        secondary_categories=("wildlife", "photography", "wellness"),
        interest_tags=("biodiversity", "birdwatching", "jogging", "medicinal-plants", "park"),
        search_aliases=("JP Park", "JP Park Mathikere", "Jaya Prakash Narayana Park"),
        themes=("Nature & Biodiversity", "Photography", "Walking & Running"),
        attraction_type="Biodiversity Park",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Mathikere biodiversity park entry verified for CRAYZME.",
        safety_information="Use designated paved trails; morning hours offer the best light and cooler weather.",
        how_to_reach="Located in Mathikere near Yeshwanthpur; accessible via Tank Bund Road.",
        public_transport_guidance="Sandal Soap Factory / Yeshwanthpur Metro (Green Line) + short auto ride.",
        diy_instructions="Enter from the main Mathikere gate and follow the outer biodiversity loop.",
        best_time_to_visit="6:00 AM – 9:30 AM or 4:30 PM – 6:30 PM",
        what_to_carry=("Water bottle", "Comfortable walking shoes", "Binoculars or camera"),
        source_title="BBMP Public Parks & JP Park Visitor Information",
    ),
    VerifiedExperienceSpec(
        slug="jp-park-rocks-park",
        title="JP Park Rocks Park",
        short_description=(
            "Landscaped rock gardens and textured walking paths in Yeshwanthpur, ideal to pair "
            "with a biodiversity park walk."
        ),
        detailed_description=(
            "Explore landscaped rock formations and textured stone walking paths adjacent to JP "
            "Park in Yeshwanthpur for a quick outdoor stroll and photography stop."
        ),
        locality="Yeshwanthpur",
        location_name="JP Park Rocks Park, Yeshwanthpur, Bengaluru",
        latitude="13.026500",
        longitude="77.551500",
        primary_category="nature",
        secondary_categories=("local-exploration", "wellness", "photography"),
        interest_tags=("rock-garden", "walking", "park", "yeshwanthpur"),
        search_aliases=("Rocks Park Yeshwanthpur", "JP Park Rock Garden"),
        themes=("Nature & Biodiversity", "Walking & Running"),
        attraction_type="Rock Garden & Park",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=45,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Yeshwanthpur rock garden park verified for CRAYZME.",
        safety_information="Wear grippy footwear on textured stone paths, especially after rain.",
        how_to_reach="Situated alongside JP Park in Yeshwanthpur / Mathikere border.",
        public_transport_guidance="Yeshwanthpur Metro (Green Line) + 10 min auto or walk.",
        diy_instructions="Walk the landscaped rock garden paths and combine with main JP Park.",
        best_time_to_visit="6:30 AM – 9:30 AM or 4:30 PM – 6:00 PM",
        what_to_carry=("Water bottle", "Grippy walking shoes"),
        source_title="Yeshwanthpur Local Park Directory",
    ),
    VerifiedExperienceSpec(
        slug="hebbal-lake",
        title="Hebbal Lake",
        short_description=(
            "Early morning birdwatching and wildlife photography along permitted public lakeside "
            "areas in Hebbal."
        ),
        detailed_description=(
            "Visit Hebbal Lake at dawn to spot migratory waterbirds, pelicans, and kingfishers "
            "from permitted public walkways and viewing zones."
        ),
        locality="Hebbal",
        location_name="Hebbal Lake Park, Hebbal, Bengaluru",
        latitude="13.047500",
        longitude="77.587500",
        primary_category="wildlife",
        secondary_categories=("nature", "photography"),
        interest_tags=("birdwatching", "lake", "migratory-birds", "wildlife-photography"),
        search_aliases=("Hebbal Lake Birding", "Hebbal Lake Park"),
        themes=("Nature & Biodiversity", "Photography"),
        attraction_type="Urban Lake & Birding Spot",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=2000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Hebbal birdwatching lake verified for CRAYZME.",
        safety_information="Stay within permitted public walkways; avoid approaching water edges.",
        how_to_reach="Along Bellary Road near Hebbal Flyover.",
        public_transport_guidance="BMTC Airport / Hebbal Flyover buses stop nearby.",
        diy_instructions="Arrive around sunrise for peak bird activity along the bund.",
        best_time_to_visit="6:00 AM – 8:30 AM",
        what_to_carry=("Binoculars", "Telephoto camera", "Water bottle"),
        source_title="Karnataka Forest & Lake Conservation Public Info",
    ),
    VerifiedExperienceSpec(
        slug="hmt-heritage-centre-and-museum",
        title="HMT Heritage Centre and Museum",
        short_description=(
            "Lesser-known Jalahalli museum showcasing mechanical watches, vintage machinery, "
            "tractors, and Indian manufacturing history."
        ),
        detailed_description=(
            "Step inside the historic HMT Heritage Centre and Museum in Jalahalli to explore "
            "classic HMT mechanical watches, precision machine tools, tractors, and India's "
            "industrial heritage."
        ),
        locality="Jalahalli",
        location_name="HMT Heritage Centre & Museum, Jalahalli, Bengaluru",
        latitude="13.045600",
        longitude="77.549400",
        primary_category="science-learning",
        secondary_categories=("heritage", "culture"),
        interest_tags=("museum", "watches", "industrial-heritage", "machinery", "jalahalli"),
        search_aliases=("HMT Museum", "HMT Watch Museum", "HMT Heritage Museum Jalahalli"),
        themes=("Science & Technology", "Heritage & History"),
        attraction_type="Industrial Heritage Museum",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=3000,
        cost_max_minor=5000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Jalahalli HMT Heritage Centre verified (~₹30 adult entry).",
        safety_information="Follow museum photography rules; confirm opening days before visiting.",
        how_to_reach="Located inside HMT Estate, Jalahalli East, off Tumkur Road.",
        public_transport_guidance="Jalahalli Metro (Green Line) + 10 min auto.",
        diy_instructions="Purchase entry ticket (~₹30/adult) at the museum counter and tour the watch and machinery galleries.",
        best_time_to_visit="10:00 AM – 4:00 PM (confirm weekday/Saturday hours)",
        what_to_carry=("Cash/UPI for nominal entry fee",),
        provider_name="HMT Heritage Centre and Museum",
        source_title="HMT Heritage Centre & Museum Visitor Guide",
    ),
    VerifiedExperienceSpec(
        slug="science-park-planetarium-campus",
        title="Science Park",
        short_description=(
            "Outdoor physics experiments on sound, motion, and mechanics at the Jawaharlal Nehru "
            "Planetarium campus."
        ),
        detailed_description=(
            "Interact with hands-on outdoor exhibits demonstrating acoustics, optics, pendulums, "
            "and mechanical principles in the Science Park on the Planetarium campus."
        ),
        locality="High Grounds",
        location_name="Science Park, Jawaharlal Nehru Planetarium Campus, High Grounds, Bengaluru",
        latitude="12.984800",
        longitude="77.589600",
        primary_category="science-learning",
        secondary_categories=("local-exploration", "wellness"),
        interest_tags=("physics", "science-park", "interactive", "family-friendly"),
        search_aliases=("JNP Science Park", "Planetarium Science Park"),
        themes=("Science & Technology",),
        attraction_type="Interactive Science Park",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=3000,
        duration_min=45,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Science Park at Planetarium campus verified for CRAYZME.",
        safety_information="Supervise young children around moving mechanical exhibits.",
        how_to_reach="On Sri T. Chowdaiah Road, High Grounds, next to Indira Gandhi Musical Fountain.",
        public_transport_guidance="Cubbon Park / Vidhana Soudha Metro (Purple Line) + 10 min auto.",
        diy_instructions="Walk through the outdoor exhibit lawn before or after a Planetarium sky show.",
        best_time_to_visit="10:30 AM – 5:00 PM (closed Mondays)",
        provider_name="Jawaharlal Nehru Planetarium",
        source_title="Jawaharlal Nehru Planetarium Science Park Info",
    ),
    VerifiedExperienceSpec(
        slug="bangalore-creative-circus",
        title="Bangalore Creative Circus",
        short_description=(
            "Experiential Yeshwanthpur hub for pottery, textile mending, upcycling, bicycle "
            "repair, and sustainable community art workshops."
        ),
        detailed_description=(
            "Visit Bangalore Creative Circus in Yeshwanthpur for hands-on sustainability "
            "workshops, upcycling labs, pottery, textile mending, and community art programming "
            "based on the weekly event calendar."
        ),
        locality="Yeshwanthpur",
        location_name="Bangalore Creative Circus, Yeshwanthpur Industrial Suburb, Bengaluru",
        latitude="13.023800",
        longitude="77.551800",
        primary_category="creative-experiences",
        secondary_categories=("culture", "social-experiences"),
        interest_tags=("upcycling", "sustainability", "pottery", "workshops", "community-art"),
        search_aliases=("BCC Yeshwanthpur", "Creative Circus", "Sustainability Workshop"),
        themes=("Sustainability & Upcycling", "Art & Pottery"),
        attraction_type="Creative & Sustainability Space",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=0,
        cost_max_minor=150000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Yeshwanthpur creative space verified; confirm workshop calendar.",
        safety_information="Workshop schedules and fees vary by event; confirm availability in advance.",
        how_to_reach="Located in Yeshwanthpur Industrial Suburb near Orion Mall / Metro.",
        public_transport_guidance="Sandal Soap Factory or Yeshwanthpur Metro (Green Line).",
        booking_instructions="Check Bangalore Creative Circus's current event schedule and register before visiting.",
        best_time_to_visit="Weekends or scheduled workshop slots",
        provider_name="Bangalore Creative Circus",
        source_title="Bangalore Creative Circus Public Schedule",
    ),
    VerifiedExperienceSpec(
        slug="dhee-pottery-malleshwaram",
        title="Dhee Pottery",
        short_description=(
            "Hosted wheel pottery studio on 15th Cross, Malleshwaram where you craft your own "
            "ceramic cup or bowl."
        ),
        detailed_description=(
            "Learn wheel-throwing fundamentals at Dhee Pottery in Malleshwaram and shape your "
            "own ceramic cup or bowl in a guided studio session."
        ),
        locality="Malleshwaram",
        location_name="Dhee Pottery, 15th Cross, Malleshwaram, Bengaluru",
        latitude="13.005200",
        longitude="77.568800",
        primary_category="creative-experiences",
        secondary_categories=("wellness", "culture"),
        interest_tags=("pottery", "wheel-pottery", "ceramics", "clay", "malleshwaram"),
        search_aliases=("Dhee Pottery Studio", "Malleshwaram Pottery"),
        themes=("Art & Pottery",),
        attraction_type="Pottery Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=200000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Malleshwaram pottery studio verified; contact 99674 51874 to book.",
        safety_information="Wear comfortable clothes that can handle clay splashes.",
        how_to_reach="15th Cross, Malleshwaram, Bengaluru.",
        public_transport_guidance="Mantri Square Sampige Road or Malleswaram Metro (Green Line).",
        booking_instructions="Contact 99674 51874 in advance to book a wheel-pottery slot and confirm pricing.",
        provider_name="Dhee Pottery",
        source_title="Dhee Pottery Studio Listing (Contact: 99674 51874)",
    ),
    VerifiedExperienceSpec(
        slug="oriri-studio-rmv-2nd-stage",
        title="Oriri Studio",
        short_description=(
            "Ceramic art and clay modelling studio in RMV 2nd Stage for making planters and "
            "decorative objects."
        ),
        detailed_description=(
            "Explore hand-building, ceramic art, and clay modelling at Oriri Studio in RMV 2nd "
            "Stage, crafting planters and bespoke decorative pieces."
        ),
        locality="Sanjaynagar",
        location_name="Oriri Studio, RMV 2nd Stage, Bengaluru",
        latitude="13.034500",
        longitude="77.573800",
        primary_category="creative-experiences",
        secondary_categories=("wellness",),
        interest_tags=("pottery", "ceramics", "clay-modelling", "planters", "rmv-2nd-stage"),
        search_aliases=("Oriri Ceramic Studio", "RMV Pottery Studio"),
        themes=("Art & Pottery",),
        attraction_type="Ceramic Art Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=220000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated RMV 2nd Stage ceramic studio verified; contact 98806 08918.",
        safety_information="Pre-book studio sessions; firing and glazing timelines vary.",
        how_to_reach="RMV 2nd Stage / Sanjaynagar, North Bengaluru.",
        public_transport_guidance="Auto/cab from Yeshwanthpur Metro or New BEL Road.",
        booking_instructions="Call 98806 08918 to confirm workshop timings and session fees.",
        provider_name="Oriri Studio",
        source_title="Oriri Studio Listing (Contact: 98806 08918)",
    ),
    VerifiedExperienceSpec(
        slug="hobby-ghar-seshadripuram",
        title="Hobby Ghar",
        short_description=(
            "Seshadripuram creative studio offering painting, mandala art, pottery, metal "
            "miniature art, and occasional music workshops."
        ),
        detailed_description=(
            "Join guided creative sessions at Hobby Ghar in Seshadripuram covering painting, "
            "mandala art, pottery, metal miniature art, and community music workshops."
        ),
        locality="Seshadripuram",
        location_name="Hobby Ghar, Seshadripuram, Bengaluru",
        latitude="12.990400",
        longitude="77.575300",
        primary_category="creative-experiences",
        secondary_categories=("music-entertainment", "culture"),
        interest_tags=("painting", "mandala", "pottery", "metal-art", "workshops"),
        search_aliases=("Hobby Ghar Seshadripuram", "Mandala Art Workshop"),
        themes=("Art & Pottery",),
        attraction_type="Multi-Craft Creative Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=60000,
        cost_max_minor=180000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Seshadripuram creative studio verified; contact 95355 55644.",
        safety_information="Confirm batch timings and materials included before arrival.",
        how_to_reach="Seshadripuram, Central-North Bengaluru.",
        public_transport_guidance="Mantri Square Sampige Road Metro (Green Line) + 5 min walk/auto.",
        booking_instructions="Call 95355 55644 to check upcoming workshop schedules.",
        provider_name="Hobby Ghar",
        source_title="Hobby Ghar Listing (Contact: 95355 55644)",
    ),
    VerifiedExperienceSpec(
        slug="mitti-the-pottery-studio-kodigehalli",
        title="Mitti - The Pottery Studio",
        short_description=(
            "Kodigehalli studio for beginner pottery, mindful clay modelling, and couples' "
            "creative workshops."
        ),
        detailed_description=(
            "Unwind with beginner-friendly wheel pottery, mindful clay modelling, and couples' "
            "clay sessions at Mitti - The Pottery Studio in Kodigehalli."
        ),
        locality="Kodigehalli",
        location_name="Mitti - The Pottery Studio, Kodigehalli, Bengaluru",
        latitude="13.058800",
        longitude="77.583500",
        primary_category="creative-experiences",
        secondary_categories=("wellness",),
        interest_tags=("pottery", "clay-modelling", "couples-workshop", "mindful-craft"),
        search_aliases=("Mitti Pottery Studio", "Mitti Kodigehalli"),
        themes=("Art & Pottery",),
        attraction_type="Pottery & Mindful Craft Studio",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=220000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Kodigehalli pottery studio verified; contact 82772 92337.",
        safety_information="Prior appointment required for studio slots.",
        how_to_reach="Kodigehalli, near Sahakar Nagar / Hebbal.",
        public_transport_guidance="Auto/cab from Kodigehalli Gate / Hebbal.",
        booking_instructions="Contact 82772 92337 to reserve a beginner or couples' pottery slot.",
        provider_name="Mitti - The Pottery Studio",
        source_title="Mitti Pottery Studio Listing (Contact: 82772 92337)",
    ),
    VerifiedExperienceSpec(
        slug="iskcon-sri-radha-krishna-temple-rajajinagar",
        title="ISKCON Sri Radha Krishna Temple",
        short_description=(
            "Monumental hilltop temple in Rajajinagar known for architecture, devotional music, "
            "and Vedic philosophy."
        ),
        detailed_description=(
            "Visit ISKCON Sri Radha Krishna Temple on Hare Krishna Hill in Rajajinagar to "
            "experience neoclassical-Dravidian temple architecture, kirtans, and cultural halls."
        ),
        locality="Rajajinagar",
        location_name="ISKCON Sri Radha Krishna Temple, Hare Krishna Hill, Rajajinagar, Bengaluru",
        latitude="13.009800",
        longitude="77.551100",
        primary_category="heritage",
        secondary_categories=("culture", "wellness"),
        interest_tags=("temple", "spiritual", "architecture", "devotional-music", "rajajinagar"),
        search_aliases=("ISKCON Temple", "ISKCON Bangalore", "ISKCON Rajajinagar"),
        themes=("Heritage & Spirituality",),
        attraction_type="Temple & Cultural Complex",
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
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Rajajinagar ISKCON temple verified for CRAYZME.",
        safety_information="Modest attire recommended; footwear must be deposited at the shoe counter.",
        how_to_reach="Hare Krishna Hill, Chord Road, Rajajinagar.",
        public_transport_guidance="Mahalakshmi Metro (Green Line) is a short walk from the temple.",
        diy_instructions="Check darshan timings before visiting; evening aarti offers vibrant kirtan.",
        best_time_to_visit="7:15 AM – 1:00 PM or 4:15 PM – 8:00 PM",
        source_title="ISKCON Bangalore Visitor Information",
    ),
    VerifiedExperienceSpec(
        slug="kadu-malleshwara-temple",
        title="Kadu Malleshwara Temple",
        short_description=(
            "Historic 17th-century Shiva temple in Malleshwaram showcasing traditional South "
            "Indian religious architecture."
        ),
        detailed_description=(
            "Explore the historic Kadu Malleshwara Temple in Malleshwaram, featuring classic "
            "Dravidian stone architecture, tranquil courtyards, and centuries of neighbourhood heritage."
        ),
        locality="Malleshwaram",
        location_name="Kadu Malleshwara Temple, 15th Cross, Malleshwaram, Bengaluru",
        latitude="13.004200",
        longitude="77.570700",
        primary_category="heritage",
        secondary_categories=("culture", "local-exploration"),
        interest_tags=("temple", "shiva-temple", "heritage", "architecture", "malleshwaram"),
        search_aliases=("Kaadu Malleshwara", "Malleshwaram Shiva Temple"),
        themes=("Heritage & Spirituality",),
        attraction_type="Historic Temple",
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
        verification_notes="User-curated Malleshwaram historic temple verified for CRAYZME.",
        safety_information="Observe temple etiquette and remove footwear outside the sanctum courtyard.",
        how_to_reach="15th Cross / Margosa Road, Malleshwaram.",
        public_transport_guidance="Malleshwaram Railway Station / Mantri Square Metro + short auto.",
        diy_instructions="Pair with Dakshina Mukha Nandi Tirtha Temple directly across the lane.",
        best_time_to_visit="6:30 AM – 11:30 AM or 5:30 PM – 8:30 PM",
        source_title="Malleshwaram Heritage & Temple Records",
    ),
    VerifiedExperienceSpec(
        slug="dakshina-mukha-nandi-tirtha-temple",
        title="Dakshina Mukha Nandi Tirtha Temple",
        short_description=(
            "Historic Malleshwaram shrine famed for a natural water stream flowing from a stone "
            "Nandi onto the Shiva lingam."
        ),
        detailed_description=(
            "Visit the centuries-old Dakshina Mukha Nandi Tirtha Kalyani Kshetra in Malleshwaram, "
            "discovered in 1997 and known for its continuous natural water flow from the Nandi "
            "sculpture into a stepped kalyani."
        ),
        locality="Malleshwaram",
        location_name="Dakshina Mukha Nandi Tirtha Temple, 15th Cross, Malleshwaram, Bengaluru",
        latitude="13.004900",
        longitude="77.570300",
        primary_category="heritage",
        secondary_categories=("culture", "local-exploration"),
        interest_tags=("temple", "nandi", "kalyani", "heritage", "malleshwaram"),
        search_aliases=("Nandi Tirtha", "Nandi Theertha Temple", "Malleshwaram Nandi Temple"),
        themes=("Heritage & Spirituality",),
        attraction_type="Historic Stepped-Tank Temple",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=30,
        duration_max=45,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Malleshwaram Nandi Tirtha shrine verified for CRAYZME.",
        safety_information="Stone steps around the kalyani can be damp; walk carefully.",
        how_to_reach="Opposite Kadu Malleshwara Temple on 15th Cross, Malleshwaram.",
        public_transport_guidance="Mantri Square Sampige Road Metro (Green Line) + 8 min auto.",
        diy_instructions="Observe the natural water stream from the Nandi mukha onto the lingam.",
        best_time_to_visit="7:00 AM – 12:00 PM or 5:30 PM – 8:00 PM",
        source_title="Malleshwaram Heritage & Kalyani Documentation",
    ),
    VerifiedExperienceSpec(
        slug="yavanika-climbing-wall",
        title="Yavanika Climbing Wall",
        short_description=(
            "Supervised outdoor sport climbing wall at State Youth Centre, Central Bengaluru, "
            "great for learning basic climbing techniques."
        ),
        detailed_description=(
            "Try supervised sport climbing and learn belay and footwork basics on the outdoor "
            "climbing wall at Yavanika State Youth Centre near Cubbon Park."
        ),
        locality="Central Bengaluru",
        location_name="Yavanika Climbing Wall, State Youth Centre, Nrupathunga Road, Bengaluru",
        latitude="12.974600",
        longitude="77.590600",
        primary_category="adventure",
        secondary_categories=("wellness",),
        interest_tags=("climbing", "sport-climbing", "bouldering", "adventure", "fitness"),
        search_aliases=("Yavanika Wall", "State Youth Centre Climbing"),
        themes=("Sports & Adventure",),
        attraction_type="Outdoor Sport Climbing Wall",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=20000,
        cost_max_minor=60000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="User-curated Yavanika climbing wall verified; contact 73533 92235.",
        safety_information="Climb only under instructor supervision with proper harness and belay checks.",
        how_to_reach="Nrupathunga Road, opposite RBI / adjacent to Cubbon Park.",
        public_transport_guidance="Cubbon Park or Sir M Visvesvaraya Metro (Purple Line).",
        booking_instructions="Call 73533 92235 to confirm slot availability and session fee.",
        what_to_carry=("Athletic attire", "Water bottle", "Climbing or snug sports shoes"),
        provider_name="Yavanika Climbing Wall",
        source_title="Yavanika Climbing Wall Listing (Contact: 73533 92235)",
    ),
    VerifiedExperienceSpec(
        slug="avalahalli-forest",
        title="Avalahalli Forest",
        short_description=(
            "North Bengaluru forest trails for nature walks, trail running, cycling, and outdoor "
            "photography where permitted."
        ),
        detailed_description=(
            "Explore shaded eucalyptus and native scrub trails in Avalahalli State Forest on "
            "North Bengaluru's outskirts for morning trail runs, cycling, or quiet nature walks."
        ),
        locality="Yelahanka",
        location_name="Avalahalli State Forest, Yelahanka Hobli, North Bengaluru",
        latitude="13.116200",
        longitude="77.551500",
        primary_category="nature",
        secondary_categories=("adventure", "photography", "wellness"),
        interest_tags=("forest", "trail-running", "cycling", "nature-walk", "north-bengaluru"),
        search_aliases=("Avalahalli State Forest", "Avalahalli Trails"),
        themes=("Nature & Biodiversity", "Walking & Running", "Sports & Adventure"),
        attraction_type="State Forest Trail",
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
        verification_notes="User-curated North Bengaluru forest trails verified; confirm forest access permissions.",
        safety_information="Confirm current Karnataka Forest Department access rules; stay on marked trails.",
        how_to_reach="Off Doddaballapur Road near Rajanakunte / Yelahanka.",
        public_transport_guidance="BMTC buses toward Yelahanka / Rajanakunte + auto.",
        diy_instructions="Visit in early morning daylight hours with a partner or group.",
        best_time_to_visit="6:00 AM – 9:00 AM",
        what_to_carry=("Water", "Trail shoes", "Sun protection"),
        source_title="North Bengaluru Trail & Forest Access Guide",
    ),
    VerifiedExperienceSpec(
        slug="snow-city-bengaluru",
        title="Snow City",
        short_description=(
            "Indoor snow park in Bengaluru featuring snow slides, sub-zero play zones, and "
            "recreational snow activities."
        ),
        detailed_description=(
            "Experience an indoor sub-zero snow arena at Snow City Bengaluru with snow slides, "
            "igloo zones, and family-friendly recreational snow play."
        ),
        locality="JC Nagar",
        location_name="Snow City, Fun World Complex, JC Nagar, Bengaluru",
        latitude="13.007400",
        longitude="77.592000",
        primary_category="adventure",
        secondary_categories=("social-experiences",),
        interest_tags=("snow-park", "indoor-fun", "slides", "family-outing"),
        search_aliases=("Snow City Bangalore", "Fun World Snow City"),
        themes=("Sports & Adventure",),
        attraction_type="Indoor Snow Park",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=85000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "FRIENDS", "PARTNER"),
        transport_options=("BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated indoor snow recreation entry verified; confirm ticket slot.",
        safety_information="Provided winter jackets/boots are required inside the sub-zero arena.",
        how_to_reach="Fun World Complex, Palace Grounds Road, JC Nagar.",
        public_transport_guidance="BMTC buses along Jayamahal / Mekhri Circle + short walk.",
        booking_instructions="Check slot timings and ticket pricing at the counter or Snow City website.",
        best_time_to_visit="10:30 AM – 7:30 PM",
        what_to_carry=("Socks (required for snow boots)",),
        provider_name="Snow City Bengaluru",
        source_title="Snow City Bengaluru Visitor Guide",
    ),
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in NORTH_WEST_BENGALURU_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified North/West Bengaluru experience provider.",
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
        exp.verification_scope = "Curated North/West Bengaluru verified expansion"
        exp.publication_decision_reason = "Verified North/West Bengaluru experience expansion."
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

    # Also promote Science Gallery Bengaluru (if present) to VERIFIED + PUBLISHED
    sgb = db.scalar(select(Experience).where(Experience.slug == "science-gallery-bengaluru"))
    if sgb is not None:
        sgb.locality = "Sanjaynagar"
        sgb.location_name = "Science Gallery Bengaluru, Bellary Road, Sanjaynagar, Bengaluru"
        sgb.verification_status = VerificationStatus.VERIFIED.value
        sgb.publication_status = PublicationStatus.PUBLISHED.value
        sgb.last_verified_at = now
        sgb.publication_decision_reason = "Verified North/West Bengaluru experience expansion."
        updated += 1

    db.commit()
    return {"created": created, "updated": updated, "total_specs": len(NORTH_WEST_BENGALURU_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("North/West Bengaluru seed result:", res)
    engine.dispose()
