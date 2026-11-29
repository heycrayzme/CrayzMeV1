"""Idempotent 25-record Bengaluru pilot catalogue seeder with strict verification integrity."""

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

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
class PilotExperienceSpec:
    slug: str
    title: str
    short_description: str
    detailed_description: str
    locality: str
    location_name: str
    city: str
    latitude: str
    longitude: str
    primary_category: str
    secondary_categories: tuple[str, ...]
    interest_tags: tuple[str, ...]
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
    verified_and_published: bool
    verification_notes: str
    safety_information: str
    how_to_reach: str
    public_transport_guidance: str
    diy_instructions: str | None = None
    booking_instructions: str | None = None
    best_time_to_visit: str | None = None
    what_to_carry: tuple[str, ...] = ()
    age_suitability_confirmed: bool = True
    accessibility_confirmed: bool = False
    accessibility_information: str | None = None
    provider_name: str | None = None
    provider_website: str | None = None
    source_title: str | None = None
    source_url: str | None = None
    source_type: SourceType = SourceType.OFFICIAL_SITE
    schedule_summary: str | None = None
    operating_days: tuple[str, ...] = ()


PILOT_BENGALURU_SPECS: tuple[PilotExperienceSpec, ...] = (
    # --- 12 VERIFIED & PUBLISHED PILOT RECORDS ---
    PilotExperienceSpec(
        slug="lalbagh-botanical-garden",
        title="Lalbagh Botanical Garden",
        short_description=(
            "240-acre historic botanical garden with century-old trees, Glass House, and "
            "lakefront trails."
        ),
        detailed_description=(
            "Explore Bengaluru's iconic 18th-century botanical garden featuring the 1889 Glass "
            "House, Kempegowda Watch Tower on Peninsular Gneiss rock, and quiet morning walking "
            "paths."
        ),
        locality="Lalbagh",
        location_name="Lalbagh Main Gate, Mavalli, Bengaluru",
        city="Bengaluru",
        latitude="12.950700",
        longitude="77.584800",
        primary_category="nature",
        secondary_categories=("photography", "wellness", "heritage"),
        interest_tags=("botanical", "trees", "morning-walk", "lake"),
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=3000,
        cost_max_minor=5000,
        duration_min=90,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verified_and_published=True,
        verification_notes="Verified via Karnataka Horticulture Department public visitor notices.",
        safety_information=(
            "Stay on paved paths near the lake; morning hours (6 AM–9 AM) are coolest."
        ),
        how_to_reach="Enter via Lalbagh Main Gate (West) or Double Road Gate.",
        public_transport_guidance=(
            "Lalbagh Metro Station (Green Line) is ~350 m from the West Gate."
        ),
        diy_instructions=(
            "Start at the West Gate, walk toward the Glass House, climb the Lalbagh Rock "
            "watchtower, and loop back along the lake."
        ),
        best_time_to_visit="6:00 AM - 9:30 AM or 4:30 PM - 6:30 PM",
        what_to_carry=("Water bottle", "Sun hat", "Comfortable walking shoes"),
        accessibility_confirmed=True,
        accessibility_information=(
            "Main paved pathways around the Glass House are flat and wheelchair-accessible; rock "
            "watchtower has steps."
        ),
        source_title="Department of Horticulture, Karnataka — Lalbagh Visitor Info",
        source_url="https://horticulturedir.karnataka.gov.in/",
        operating_days=("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"),
    ),
    PilotExperienceSpec(
        slug="cubbon-park",
        title="Cubbon Park",
        short_description=(
            "300-acre central green lung with bamboo groves, heritage civic buildings, and shaded"
            " loops."
        ),
        detailed_description=(
            "Walk or cycle under towering rain trees and bamboo avenues in the heart of "
            "Bengaluru, passing Attara Kacheri, the State Central Library, and Bandstand."
        ),
        locality="Cubbon Park",
        location_name="Kasturba Road Entrance, Bengaluru",
        city="Bengaluru",
        latitude="12.976400",
        longitude="77.592900",
        primary_category="nature",
        secondary_categories=("wellness", "local-exploration", "photography"),
        interest_tags=("park", "canopy", "morning-walk", "cycling"),
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS", "SMALL_GROUPS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verified_and_published=True,
        verification_notes=(
            "Verified public park access; Sundays and 2nd/4th Saturdays are vehicle-free."
        ),
        safety_information=(
            "Use pedestrian-only internal paths on weekdays when through-traffic is open."
        ),
        how_to_reach="Access from Kasturba Road, MG Road, or Vidhana Soudha side.",
        public_transport_guidance=(
            "Cubbon Park Metro Station (Purple Line) opens directly into the park."
        ),
        diy_instructions=(
            "Enter from Cubbon Park Metro, loop past the State Central Library, bamboo grove, and"
            " Queen Victoria statue."
        ),
        best_time_to_visit="6:00 AM - 9:00 AM (Vehicle-free on Sundays)",
        what_to_carry=("Water bottle", "Walking shoes"),
        accessibility_confirmed=True,
        accessibility_information="Level paved walkways throughout the central loop.",
        source_title="Department of Horticulture — Sri Chamarajendra Park (Cubbon Park)",
        source_url="https://horticulturedir.karnataka.gov.in/",
        operating_days=("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"),
    ),
    PilotExperienceSpec(
        slug="sankey-tank",
        title="Sankey Tank Lakeside Walk",
        short_description=(
            "Calm 19th-century reservoir walk in Sadashivanagar with sunset reflections and "
            "birdlife."
        ),
        detailed_description=(
            "Enjoy an unhurried lakeside loop around Sankey Tank, built in 1882, popular for "
            "sunset light, cormorants, and neighbourhood evening walks."
        ),
        locality="Sadashivanagar",
        location_name="Sankey Tank Park, Sadashivanagar, Bengaluru",
        city="Bengaluru",
        latitude="13.009400",
        longitude="77.573600",
        primary_category="nature",
        secondary_categories=("wellness", "photography"),
        interest_tags=("lake", "sunset", "walking", "birding"),
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("BUS", "AUTO_CAB", "WALK", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verified_and_published=True,
        verification_notes="Verified public BBMP lakeside park hours (6 AM–10 AM, 4 PM–7:30 PM).",
        safety_information="Keep behind lakeside railings; park closes after dusk.",
        how_to_reach="Enter from Sankey Road or Malleswaram 18th Cross gate.",
        public_transport_guidance="BMTC buses to Malleswaram 18th Cross / Sankey Tank stop.",
        diy_instructions=(
            "Walk the paved perimeter bund clockwise for sunset views toward Sadashivanagar."
        ),
        best_time_to_visit="6:00 AM - 8:30 AM or 5:00 PM - 6:45 PM",
        what_to_carry=("Water bottle",),
        accessibility_confirmed=True,
        accessibility_information="Flat paved bund walkway suitable for strollers and wheelchairs.",
        source_title="BBMP Lakes Public Access Guidelines",
        source_url="https://bbmp.gov.in/",
        operating_days=("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"),
    ),
    PilotExperienceSpec(
        slug="jakkur-lake",
        title="Jakkur Lake Birding Loop",
        short_description=(
            "4.2 km restored wetland loop in North Bengaluru with pelicans, stilts, and wetlands."
        ),
        detailed_description=(
            "Walk the community-stewarded perimeter of Jakkur Lake, one of Bengaluru's best urban"
            " birding habitats featuring constructed wetlands and open morning skies."
        ),
        locality="Jakkur",
        location_name="Jakkur Lake Bund Entrance, North Bengaluru",
        city="Bengaluru",
        latitude="13.081900",
        longitude="77.611400",
        primary_category="wildlife",
        secondary_categories=("nature", "photography"),
        interest_tags=("birdwatching", "wetland", "lake", "sunrise"),
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=75,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("AUTO_CAB", "CAR", "BIKE", "BUS"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verified_and_published=True,
        verification_notes=(
            "Verified open morning/evening public access via Jalaposhan lake stewardship."
        ),
        safety_information=(
            "Carry water and sun protection; full loop is ~4.2 km with limited shade."
        ),
        how_to_reach="Approach from Jakkur Plantation Road or Sampigehalli side.",
        public_transport_guidance=(
            "BMTC buses along Bellary Road to Jakkur Cross + short auto ride."
        ),
        diy_instructions=(
            "Start near the constructed wetland inlet at sunrise for waterfowl sightings and "
            "complete the 4.2 km bund."
        ),
        best_time_to_visit="6:00 AM - 8:30 AM",
        what_to_carry=("Binoculars", "Water bottle", "Cap"),
        source_title="Jalaposhan — Jakkur Lake Community Stewardship",
        source_url="https://jalaposhan.org/",
        operating_days=("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"),
    ),
    PilotExperienceSpec(
        slug="visvesvaraya-industrial-and-technological-museum",
        title="Visvesvaraya Industrial & Technological Museum",
        short_description=(
            "Hands-on science museum on Kasturba Road with Wright Flyer replica, space, and "
            "electro-tech halls."
        ),
        detailed_description=(
            "Spend a curious afternoon exploring interactive physics, space, biotechnology, and "
            "vintage engine galleries at India's beloved NCSM science museum."
        ),
        locality="Cubbon Park",
        location_name="Kasturba Road, near Cubbon Park, Bengaluru",
        city="Bengaluru",
        latitude="12.975200",
        longitude="77.596300",
        primary_category="science-learning",
        secondary_categories=("culture", "creative-experiences"),
        interest_tags=("science", "museum", "interactive", "indoor"),
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=9500,
        cost_max_minor=15000,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS", "SMALL_GROUPS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verified_and_published=True,
        verification_notes=(
            "Verified official VITM / NCSM visitor hours (9:30 AM–6:00 PM) and ticket pricing."
        ),
        safety_information=(
            "Follow gallery staff instructions at interactive demonstrations; closed on Ganesh "
            "Chaturthi and Deepavali."
        ),
        how_to_reach="Located directly on Kasturba Road opposite Cubbon Park.",
        public_transport_guidance="Cubbon Park Metro Station is a 5-minute walk.",
        diy_instructions=(
            "Purchase general entry at the counter; start at the Engine Hall and work upward "
            "through Space and Fun Science."
        ),
        best_time_to_visit="10:00 AM - 1:00 PM on weekdays",
        what_to_carry=("Water bottle",),
        accessibility_confirmed=True,
        accessibility_information="Ramps and lifts available across primary exhibition floors.",
        source_title="Visvesvaraya Industrial & Technological Museum Official Site",
        source_url="https://www.vismuseum.gov.in/",
        operating_days=("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"),
    ),
    PilotExperienceSpec(
        slug="jawaharlal-nehru-planetarium",
        title="Jawaharlal Nehru Planetarium Sky Theatre",
        short_description="360-degree dome sky shows and outdoor science park in High Grounds.",
        detailed_description=(
            "Experience immersive astronomy dome shows in English and Kannada alongside "
            "interactive outdoor physics exhibits at Bengaluru's premier planetarium."
        ),
        locality="Central Bengaluru",
        location_name="Sri T. Chowdaiah Road, High Grounds, Bengaluru",
        city="Bengaluru",
        latitude="12.984800",
        longitude="77.589600",
        primary_category="science-learning",
        secondary_categories=("culture", "family"),
        interest_tags=("astronomy", "planetarium", "space", "indoor"),
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=10000,
        cost_max_minor=10000,
        duration_min=90,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verified_and_published=True,
        verification_notes=(
            "Verified via Bangalore Association for Science Education (BASE) official schedule; "
            "closed Mondays and 2nd Tuesdays."
        ),
        safety_information="Arrive 20 minutes before showtime; no late entry once dome darkens.",
        how_to_reach="Located near Indira Gandhi Musical Fountain Park on Chowdaiah Road.",
        public_transport_guidance="Vidhana Soudha or Cubbon Park Metro + short auto ride.",
        booking_instructions=(
            "Check English/Kannada show timings on taralaya.org and book online or at the "
            "counter."
        ),
        best_time_to_visit="Afternoon English show (check taralaya.org)",
        accessibility_confirmed=True,
        accessibility_information="Wheelchair seating available in the Sky Theatre dome.",
        provider_name="Bangalore Association for Science Education (JNP)",
        provider_website="https://taralaya.org/",
        source_title="Jawaharlal Nehru Planetarium Bengaluru Official Schedule",
        source_url="https://taralaya.org/",
        schedule_summary="Daily shows except Mondays and 2nd Tuesdays.",
        operating_days=("TUE", "WED", "THU", "FRI", "SAT", "SUN"),
    ),
    PilotExperienceSpec(
        slug="tipu-sultans-summer-palace",
        title="Tipu Sultan's Summer Palace",
        short_description=(
            "18th-century teakwood Indo-Islamic palace preserved by ASI in old Bengaluru."
        ),
        detailed_description=(
            "Step inside Daria Daulat's sister palace in Chamarajpet, featuring carved teak "
            "pillars, floral frescoes, and an ASI museum on Mysore's history."
        ),
        locality="Basavanagudi",
        location_name="Albert Victor Road, Chamrajpet, Bengaluru",
        city="Bengaluru",
        latitude="12.959300",
        longitude="77.573600",
        primary_category="heritage",
        secondary_categories=("culture", "photography"),
        interest_tags=("history", "architecture", "asi-monument", "teakwood"),
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=2000,
        cost_max_minor=2500,
        duration_min=60,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verified_and_published=True,
        verification_notes=(
            "Verified ASI monument timings (8:30 AM–5:30 PM) and Indian citizen QR/counter entry "
            "fee."
        ),
        safety_information=(
            "Avoid touching historic plaster frescoes; modest photography rules apply (no tripods"
            " without permit)."
        ),
        how_to_reach="Located near KR Market on Albert Victor Road.",
        public_transport_guidance="KR Market Metro Station (Green Line) is ~450 m away.",
        diy_instructions=(
            "Buy the ASI ticket at the gate, read the ground-floor exhibition plaques, and admire"
            " the upper-balcony woodwork."
        ),
        best_time_to_visit="9:00 AM - 11:30 AM",
        accessibility_confirmed=True,
        accessibility_information=(
            "Ground floor lawn and museum hall are step-free; upper balcony has stairs."
        ),
        source_title="Archaeological Survey of India — Tipu Sultan's Palace",
        source_url="https://asi.payumoney.com/",
        operating_days=("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"),
    ),
    PilotExperienceSpec(
        slug="bengaluru-palace",
        title="Bengaluru Palace Heritage Tour",
        short_description=(
            "1887 Tudor-style royal palace with audio-guided interiors and courtyard gardens."
        ),
        detailed_description=(
            "Tour the historic Wadiyar residence modelled on Windsor Castle, complete with "
            "stained glass, wood carvings, and royal photography archives."
        ),
        locality="Sadashivanagar",
        location_name="Palace Road, Vasanth Nagar, Bengaluru",
        city="Bengaluru",
        latitude="12.998800",
        longitude="77.592100",
        primary_category="heritage",
        secondary_categories=("culture", "photography"),
        interest_tags=("palace", "architecture", "history", "audio-tour"),
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=24000,
        cost_max_minor=28000,
        duration_min=90,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("AUTO_CAB", "CAR", "BUS"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verified_and_published=True,
        verification_notes=(
            "Verified public palace tour hours (10:00 AM–5:30 PM) and standard audio-guide entry."
        ),
        safety_information="Separate camera fee applies inside if carrying DSLR cameras.",
        how_to_reach="Enter via Palace Road main gate.",
        public_transport_guidance="Cantonment Railway Station / Mount Carmel bus stop nearby.",
        booking_instructions="Tickets are issued directly at the Palace counter upon arrival.",
        best_time_to_visit="10:30 AM - 1:00 PM",
        provider_name="Bengaluru Palace Heritage Trust",
        provider_website="https://bengalurupalace.com/",
        source_title="Bengaluru Palace Official Visitor Information",
        source_url="https://bengalurupalace.com/",
        operating_days=("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"),
    ),
    PilotExperienceSpec(
        slug="basavanagudi-heritage-walk",
        title="Basavanagudi Old-Bengaluru DIY Walk",
        short_description=(
            "Self-guided neighbourhood walk through Bugle Rock, Bull Temple, and Gandhi Bazaar."
        ),
        detailed_description=(
            "Discover 16th-century Kempegowda landmarks, ancient granite formations at Bugle Rock"
            " Park, and classic South Bengaluru tiffin culture."
        ),
        locality="Basavanagudi",
        location_name="Bugle Rock Park & Bull Temple Road, Basavanagudi",
        city="Bengaluru",
        latitude="12.941900",
        longitude="77.568100",
        primary_category="heritage",
        secondary_categories=("local-exploration", "food", "culture"),
        interest_tags=("old-bengaluru", "temple", "neighbourhood-walk", "coffee"),
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=15000,
        duration_min=90,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verified_and_published=True,
        verification_notes="Verified public streets, Bugle Rock Park, and Bull Temple access.",
        safety_information=(
            "Remove footwear before entering temple premises; watch traffic when crossing DVG "
            "Road."
        ),
        how_to_reach="Start at Bugle Rock Park main entrance.",
        public_transport_guidance="National College Metro Station (Green Line) is ~900 m away.",
        diy_instructions=(
            "Walk Bugle Rock Park -> Dodda Basavana Gudi -> Gandhi Bazaar flower stalls -> "
            "Vidyarthi Bhavan / local coffee."
        ),
        best_time_to_visit="7:00 AM - 10:00 AM",
        what_to_carry=("Water bottle", "Small cash for snacks"),
        source_title="Editorial Field Verification — Basavanagudi Public Heritage Route",
        source_type=SourceType.FIELD_VERIFICATION,
        operating_days=("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"),
    ),
    PilotExperienceSpec(
        slug="kr-market-flower-photography-walk",
        title="KR Market Morning Flower Walk",
        short_description=(
            "Vibrant dawn market photography walk through marigolds, jasmine, and brassware."
        ),
        detailed_description=(
            "Witness Bengaluru's largest wholesale flower market at peak dawn colour, capturing "
            "light beams, garland weavers, and century-old market energy."
        ),
        locality="Central Bengaluru",
        location_name="Krishna Rajendra Market, Bengaluru",
        city="Bengaluru",
        latitude="12.963400",
        longitude="77.577200",
        primary_category="photography",
        secondary_categories=("local-exploration", "culture"),
        interest_tags=("street-photography", "flowers", "dawn", "market"),
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=75,
        duration_max=120,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "FRIENDS", "PARTNER"),
        transport_options=("METRO", "AUTO_CAB", "BUS"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.MODERATE,
        verified_and_published=True,
        verification_notes=(
            "Verified public market access; 5:30 AM–8:00 AM is optimal before peak congestion."
        ),
        safety_information=(
            "Crowded wet floors and porters carrying loads; wear closed shoes and ask politely "
            "before close-up portraits."
        ),
        how_to_reach="Enter from the main KR Market Metro plaza.",
        public_transport_guidance="KR Market Metro Station (Green Line) exits right at the market.",
        diy_instructions=(
            "Arrive by 6:00 AM, explore the lower flower courtyard first, then climb to the upper"
            " balcony for wide-angle shots."
        ),
        best_time_to_visit="5:45 AM - 8:00 AM",
        what_to_carry=("Closed-toe shoes", "Camera/phone strap"),
        source_title="Editorial Field Verification — KR Market Morning Access",
        source_type=SourceType.FIELD_VERIFICATION,
        operating_days=("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"),
    ),
    PilotExperienceSpec(
        slug="malleswaram-heritage-and-coffee-walk",
        title="Malleswaram Heritage & Filter Coffee Walk",
        short_description=(
            "Tree-lined avenues, 8th Cross flower bazaar, heritage temples, and iconic filter "
            "kaapi."
        ),
        detailed_description=(
            "Stroll through one of Bengaluru's oldest planned neighbourhoods, blending heritage "
            "temples, vintage bookshops, and legendary breakfast counters."
        ),
        locality="Malleswaram",
        location_name="8th Cross & Sampige Road, Malleswaram, Bengaluru",
        city="Bengaluru",
        latitude="13.003100",
        longitude="77.564300",
        primary_category="food",
        secondary_categories=("local-exploration", "heritage", "culture"),
        interest_tags=("filter-coffee", "breakfast", "neighbourhood", "walk"),
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=10000,
        cost_max_minor=30000,
        duration_min=90,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB", "WALK"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verified_and_published=True,
        verification_notes=(
            "Verified public streets & neighbourhood walk route; food spend is an estimate."
        ),
        safety_information="Busy morning market lanes around 8th Cross; stay on footpaths.",
        how_to_reach="Start at Malleswaram 8th Cross or Mantri Square Sampige Road Metro.",
        public_transport_guidance=(
            "Mantri Square Sampige Road Metro (Green Line) is ~700 m from 8th Cross."
        ),
        diy_instructions=(
            "Begin with filter coffee on Sampige Road, walk 8th Cross market, and finish at Kadu "
            "Malleshwara Temple."
        ),
        best_time_to_visit="7:30 AM - 10:30 AM",
        what_to_carry=("Water bottle", "Small cash / UPI"),
        source_title="Editorial Field Verification — Malleswaram 8th Cross",
        source_type=SourceType.FIELD_VERIFICATION,
        operating_days=("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"),
    ),
    PilotExperienceSpec(
        slug="indiranagar-street-art-and-cafe-walk",
        title="Indiranagar Street Art & Indie Walk",
        short_description=(
            "Self-paced creative walk spotting murals, indie bookstores, and quiet side-lanes in "
            "100ft Road."
        ),
        detailed_description=(
            "Explore Indiranagar's quieter residential lanes off 12th Main and 100ft Road to spot"
            " community murals, design studios, and independent bookstores."
        ),
        locality="Indiranagar",
        location_name="12th Main & 100ft Road, Indiranagar, Bengaluru",
        city="Bengaluru",
        latitude="12.971800",
        longitude="77.641200",
        primary_category="creative-experiences",
        secondary_categories=("local-exploration", "photography"),
        interest_tags=("street-art", "bookstores", "design", "urban-walk"),
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("METRO", "AUTO_CAB", "WALK", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verified_and_published=True,
        verification_notes="Verified public footpaths and pedestrian-friendly 12th Main lanes.",
        safety_information="Use pedestrian crossings on 100ft Road.",
        how_to_reach="Walk north from Indiranagar Metro Station along CMH Road to 12th Main.",
        public_transport_guidance="Indiranagar Metro Station (Purple Line) is ~400 m away.",
        diy_instructions=(
            "Walk 12th Main to 6th Cross, loop past Champaca/indie stores and residential avenue "
            "trees."
        ),
        best_time_to_visit="4:00 PM - 6:30 PM",
        accessibility_confirmed=True,
        accessibility_information="Paved footpaths along 12th Main.",
        source_title="Editorial Field Verification — Indiranagar 12th Main",
        source_type=SourceType.FIELD_VERIFICATION,
        operating_days=("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"),
    ),
    # --- 13 DRAFT / REVIEW_REQUIRED RECORDS (EXCLUDED FROM PUBLIC DISCOVERY) ---
    PilotExperienceSpec(
        slug="hesaraghatta-grasslands",
        title="Hesaraghatta Grasslands & Lake",
        short_description=(
            "Open grasslands and lake bed on Bengaluru's northwest edge; pending seasonal access "
            "check."
        ),
        detailed_description=(
            "Grassland habitat known for raptors and cycling. Seasonal water levels and vehicle "
            "restriction notices require field verification."
        ),
        locality="Hesaraghatta",
        location_name="Hesaraghatta Lake Bed, Northwest Bengaluru",
        city="Bengaluru",
        latitude="13.140800",
        longitude="77.484700",
        primary_category="wildlife",
        secondary_categories=("nature", "photography"),
        interest_tags=("grasslands", "raptors", "cycling"),
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("SOLO", "FRIENDS", "PARTNER"),
        transport_options=("CAR", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verified_and_published=False,
        verification_notes=(
            "BLOCKER: Confirm current grassland conservation barrier rules and monsoon "
            "accessibility."
        ),
        safety_information="Remote area; carry water and avoid solo dusk visits.",
        how_to_reach="Drive via Hesaraghatta Main Road.",
        public_transport_guidance="Limited BMTC feeder frequency.",
    ),
    PilotExperienceSpec(
        slug="savandurga",
        title="Savandurga Hill Trek",
        short_description=(
            "Massive granite monolith trek; awaiting Forest Dept Eco-Tourism slot & safety "
            "verification."
        ),
        detailed_description=(
            "Challenging monolith climb in Ramanagara district. Requires verified Karnataka "
            "Forest Dept slot booking rules and trail safety audit."
        ),
        locality="Savandurga",
        location_name="Savandurga State Forest, Magadi",
        city="Bengaluru",
        latitude="12.919600",
        longitude="77.292500",
        primary_category="adventure",
        secondary_categories=("nature",),
        interest_tags=("trekking", "monolith", "sunrise"),
        experience_type=ExperienceType.BOTH,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.UNKNOWN,
        cost_min_minor=None,
        cost_max_minor=None,
        duration_min=210,
        duration_max=300,
        difficulty=ExperienceDifficulty.CHALLENGING,
        suitable_companions=("FRIENDS", "SOLO"),
        transport_options=("CAR", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.HIGH,
        verified_and_published=False,
        verification_notes=(
            "BLOCKER: HIGH risk trek awaiting MyEcoTrip / Karnataka Forest Dept permit & fee "
            "confirmation."
        ),
        safety_information="Steep exposed granite slopes; slippery in rain.",
        how_to_reach="Via Magadi Road.",
        public_transport_guidance="No direct Metro; KSRTC to Magadi.",
    ),
    PilotExperienceSpec(
        slug="makalidurga-fort-trek",
        title="Makalidurga Fort Trek",
        short_description=(
            "Hill fort trek north of Doddaballapur; awaiting Forest Dept permit verification."
        ),
        detailed_description=(
            "Scenic hill fort trail overlooking Gundlagere Lake. Pending official Forest Dept "
            "trail permit confirmation."
        ),
        locality="Doddaballapur",
        location_name="Makalidurga Trailhead, Doddaballapur",
        city="Bengaluru",
        latitude="13.431700",
        longitude="77.502800",
        primary_category="adventure",
        secondary_categories=("heritage", "nature"),
        interest_tags=("trekking", "fort"),
        experience_type=ExperienceType.BOTH,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.UNKNOWN,
        cost_min_minor=None,
        cost_max_minor=None,
        duration_min=180,
        duration_max=240,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "SOLO"),
        transport_options=("CAR", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.HIGH,
        verified_and_published=False,
        verification_notes=(
            "BLOCKER: Confirm official trekking slot & railway crossing safety notice."
        ),
        safety_information="Do not walk along active railway tracks.",
        how_to_reach="Via Doddaballapur Road.",
        public_transport_guidance="Limited suburban rail/bus.",
    ),
    PilotExperienceSpec(
        slug="shivagange-hill",
        title="Shivagange Hill Climb",
        short_description=(
            "Sacred rocky peak near Tumakuru Road; pending steep-step safety & crowd audit."
        ),
        detailed_description=(
            "Pilgrimage and rock-cut climb with narrow ledges. Pending safety railing & "
            "monkey-zone advisory verification."
        ),
        locality="Dobbaspet",
        location_name="Shivagange Hill, Nelamangala Taluk",
        city="Bengaluru",
        latitude="13.168200",
        longitude="77.224400",
        primary_category="adventure",
        secondary_categories=("heritage",),
        interest_tags=("hill-climb", "temple"),
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=180,
        duration_max=240,
        difficulty=ExperienceDifficulty.CHALLENGING,
        suitable_companions=("FRIENDS",),
        transport_options=("CAR", "BUS"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.HIGH,
        verified_and_published=False,
        verification_notes="BLOCKER: HIGH risk steep ascent awaiting field safety verification.",
        safety_information="Steep rock-cut steps; avoid carrying loose food bags.",
        how_to_reach="NH 48 via Dobbaspet.",
        public_transport_guidance="KSRTC bus to Dobbaspet + local auto.",
    ),
    PilotExperienceSpec(
        slug="antaragange-caves",
        title="Antaragange Cave Exploration",
        short_description=(
            "Volcanic boulder caves near Kolar; pending local guide & night-access restriction "
            "checks."
        ),
        detailed_description=(
            "Boulder cave trail requiring certified local guides and helmet gear. Pending "
            "verification of official operating rules."
        ),
        locality="Kolar",
        location_name="Antaragange Hill, Kolar",
        city="Bengaluru",
        latitude="13.140200",
        longitude="78.100800",
        primary_category="adventure",
        secondary_categories=("nature",),
        interest_tags=("caving", "boulders"),
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.UNKNOWN,
        cost_min_minor=None,
        cost_max_minor=None,
        duration_min=180,
        duration_max=240,
        difficulty=ExperienceDifficulty.CHALLENGING,
        suitable_companions=("FRIENDS",),
        transport_options=("CAR",),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.HIGH,
        verified_and_published=False,
        verification_notes=(
            "BLOCKER: Requires verified local guide provider & cave safety protocol."
        ),
        safety_information=(
            "Tight rock squeezes; never enter caves without a verified guide and headlamp."
        ),
        how_to_reach="NH 75 toward Kolar.",
        public_transport_guidance="KSRTC bus to Kolar.",
    ),
    PilotExperienceSpec(
        slug="ramanagara-ramadevara-betta",
        title="Ramadevara Betta Vulture Sanctuary",
        short_description=(
            "Granite hill sanctuary in Ramanagara; pending Forest Dept entry & timing "
            "verification."
        ),
        detailed_description=(
            "Vulture conservation sanctuary and historic hilltop steps. Pending current Forest "
            "Dept entry fee & slot verification."
        ),
        locality="Ramanagara",
        location_name="Ramadevara Betta, Ramanagara",
        city="Bengaluru",
        latitude="12.748500",
        longitude="77.302500",
        primary_category="wildlife",
        secondary_categories=("adventure", "nature"),
        interest_tags=("sanctuary", "hill", "wildlife"),
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.UNKNOWN,
        cost_min_minor=None,
        cost_max_minor=None,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "FAMILY"),
        transport_options=("CAR", "BIKE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verified_and_published=False,
        verification_notes="BLOCKER: Verify current sanctuary gate hours and entry fee.",
        safety_information="Steep stone steps; carry water.",
        how_to_reach="Mysuru Expressway to Ramanagara.",
        public_transport_guidance="Train/KSRTC to Ramanagara.",
    ),
    PilotExperienceSpec(
        slug="bhoga-nandeeshwara-temple",
        title="Bhoga Nandeeshwara Temple",
        short_description=(
            "9th-century Chola/Hoysala temple complex at Nandi foothills; pending ASI hours "
            "check."
        ),
        detailed_description=(
            "Remarkable stone architecture and kalyani step-tank at the base of Nandi Hills. "
            "Pending current ASI photography & darshan timings."
        ),
        locality="Nandi",
        location_name="Nandi Village, Chikkaballapur",
        city="Bengaluru",
        latitude="13.394100",
        longitude="77.694200",
        primary_category="heritage",
        secondary_categories=("culture", "photography"),
        interest_tags=("temple", "architecture", "stepwell"),
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=90,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("CAR", "BIKE"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verified_and_published=False,
        verification_notes="BLOCKER: Verify current ASI complex hours and weekend parking.",
        safety_information="Modest temple attire recommended.",
        how_to_reach="NH 44 toward Nandi Cross.",
        public_transport_guidance="KSRTC bus to Nandi Cross.",
    ),
    PilotExperienceSpec(
        slug="devanahalli-fort",
        title="Devanahalli Fort",
        short_description=(
            "16th-century mud-and-stone fort near Kempegowda Airport; pending rampart safety "
            "check."
        ),
        detailed_description=(
            "Historic fort with bastion views and Tipu Sultan's birthplace monument nearby. "
            "Pending rampart condition verification."
        ),
        locality="Devanahalli",
        location_name="Devanahalli Fort, North Bengaluru",
        city="Bengaluru",
        latitude="13.247800",
        longitude="77.710600",
        primary_category="heritage",
        secondary_categories=("local-exploration",),
        interest_tags=("fort", "history"),
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FAMILY", "FRIENDS"),
        transport_options=("CAR", "BIKE", "BUS"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verified_and_published=False,
        verification_notes="BLOCKER: Verify unguarded rampart edges and local access.",
        safety_information="Watch footing along unrailed fort walls.",
        how_to_reach="NH 44 to Devanahalli.",
        public_transport_guidance="BMTC KIA / Devanahalli buses.",
    ),
    PilotExperienceSpec(
        slug="ulsoor-lake-sunrise-walk",
        title="Ulsoor Lake Sunrise Promenade",
        short_description=(
            "Central Bengaluru lakefront walk; pending promenade maintenance verification."
        ),
        detailed_description=(
            "Early-morning lakeside walk near Halasuru. Pending verification of open gate "
            "sections."
        ),
        locality="Ulsoor",
        location_name="Kensington Road, Ulsoor, Bengaluru",
        city="Bengaluru",
        latitude="12.981700",
        longitude="77.619700",
        primary_category="photography",
        secondary_categories=("nature",),
        interest_tags=("lake", "sunrise", "walk"),
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=75,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER"),
        transport_options=("METRO", "WALK", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verified_and_published=False,
        verification_notes="BLOCKER: Confirm open lakeside walkway hours after maintenance.",
        safety_information="Stay on paved promenade.",
        how_to_reach="Halasuru Metro Station nearby.",
        public_transport_guidance="Halasuru Metro (Purple Line).",
    ),
    PilotExperienceSpec(
        slug="science-gallery-bengaluru",
        title="Science Gallery Bengaluru Exhibition",
        short_description=(
            "Interdisciplinary science-art exhibition space on Bellary Road; pending active "
            "season dates."
        ),
        detailed_description=(
            "Public gallery blending science, art, and research. Requires verification of current"
            " active exhibition season dates."
        ),
        locality="Hebbal",
        location_name="Bellary Road, Sanjaynagar, Bengaluru",
        city="Bengaluru",
        latitude="13.025800",
        longitude="77.584400",
        primary_category="science-learning",
        secondary_categories=("creative-experiences", "culture"),
        interest_tags=("exhibition", "science-art"),
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=90,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verified_and_published=False,
        verification_notes=(
            "BLOCKER: Confirm active exhibition season dates & weekend registration."
        ),
        safety_information="Indoor gallery rules apply.",
        how_to_reach="Bellary Road near Mekhri Circle.",
        public_transport_guidance="BMTC buses via Mekhri Circle.",
    ),
    PilotExperienceSpec(
        slug="indiranagar-pottery-workshop",
        title="Indiranagar Wheel Pottery Studio Session",
        short_description=(
            "Beginner clay wheel-throwing workshop; pending studio partner eligibility & pricing "
            "check."
        ),
        detailed_description=(
            "Hosted 2-hour tactile pottery session for beginners. Pending formal studio partner "
            "verification."
        ),
        locality="Indiranagar",
        location_name="Indiranagar 100ft Road Studio, Bengaluru",
        city="Bengaluru",
        latitude="12.974200",
        longitude="77.640800",
        primary_category="creative-experiences",
        secondary_categories=("social-experiences",),
        interest_tags=("pottery", "clay", "workshop"),
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=120000,
        cost_max_minor=180000,
        duration_min=120,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("METRO", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verified_and_published=False,
        verification_notes=(
            "BLOCKER: Hosted commercial studio partner onboarding & eligibility pending."
        ),
        safety_information="Wear clothes you don't mind getting clay on.",
        how_to_reach="Near Indiranagar Metro.",
        public_transport_guidance="Indiranagar Metro (Purple Line).",
    ),
    PilotExperienceSpec(
        slug="koramangala-botanical-watercolour",
        title="Koramangala Botanical Watercolour Session",
        short_description=(
            "Relaxed Sunday watercolour painting meetup; pending host schedule & venue "
            "confirmation."
        ),
        detailed_description=(
            "Guided botanical sketching and watercolour session. Pending confirmed recurring "
            "venue and host verification."
        ),
        locality="Koramangala",
        location_name="Koramangala 4th Block, Bengaluru",
        city="Bengaluru",
        latitude="12.934500",
        longitude="77.626500",
        primary_category="creative-experiences",
        secondary_categories=("wellness", "social-experiences"),
        interest_tags=("painting", "watercolour", "art"),
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.ONE_TIME,
        cost_type=CostType.UNKNOWN,
        cost_min_minor=None,
        cost_max_minor=None,
        duration_min=120,
        duration_max=150,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FRIENDS", "PARTNER"),
        transport_options=("BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verified_and_published=False,
        verification_notes="BLOCKER: Pending confirmed event date, provider verification, and fee.",
        safety_information="Materials provided indoors.",
        how_to_reach="Koramangala 4th Block.",
        public_transport_guidance="BMTC Koramangala BDA Complex.",
    ),
    PilotExperienceSpec(
        slug="bengaluru-heritage-storytellers-walk",
        title="Bengaluru Heritage Storytellers Guided Walk",
        short_description=(
            "Curated weekend storytelling walk; pending operator eligibility & cancellation "
            "policy."
        ),
        detailed_description=(
            "Hosted 2-hour storytelling walk through old Bengaluru. Pending operator onboarding "
            "and verified schedule."
        ),
        locality="MG Road",
        location_name="MG Road Metro Plaza, Bengaluru",
        city="Bengaluru",
        latitude="12.975600",
        longitude="77.606600",
        primary_category="heritage",
        secondary_categories=("culture", "social-experiences"),
        interest_tags=("storytelling", "guided-walk"),
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=60000,
        cost_max_minor=85000,
        duration_min=120,
        duration_max=135,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS", "FAMILY"),
        transport_options=("METRO", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verified_and_published=False,
        verification_notes=(
            "BLOCKER: Hosted operator eligibility & cancellation policy verification pending."
        ),
        safety_information="Carry water and comfortable footwear.",
        how_to_reach="Meet outside MG Road Metro.",
        public_transport_guidance="MG Road Metro (Purple Line).",
    ),
)


def seed_pilot_bengaluru_catalogue(db: Session) -> dict[str, int]:
    """Idempotently upsert the 25 curated Bengaluru pilot experiences with verification gates."""
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in PILOT_BENGALURU_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    website=spec.provider_website,
                    eligibility_status=(
                        ProviderEligibilityStatus.ELIGIBLE.value
                        if spec.verified_and_published
                        else ProviderEligibilityStatus.PENDING.value
                    ),
                    verification_notes="Pilot public institution / verified organizer.",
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
        exp.city = spec.city
        exp.locality = spec.locality
        exp.location_name = spec.location_name
        exp.latitude = Decimal(spec.latitude)
        exp.longitude = Decimal(spec.longitude)
        exp.interest_tags = list(spec.interest_tags)
        exp.experience_type = spec.experience_type.value
        exp.offering_type = spec.offering_type.value
        exp.schedule_summary = spec.schedule_summary
        exp.operating_days = list(spec.operating_days)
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
        exp.age_suitability_confirmed = spec.age_suitability_confirmed
        exp.accessibility_confirmed = spec.accessibility_confirmed
        exp.accessibility_information = spec.accessibility_information
        exp.risk_level = spec.risk_level.value
        exp.verification_notes = spec.verification_notes

        if spec.verified_and_published:
            exp.verification_status = VerificationStatus.VERIFIED.value
            exp.publication_status = PublicationStatus.PUBLISHED.value
            exp.last_verified_at = now
            exp.evidence_confidence = "HIGH"
            exp.verification_scope = "Pilot official/field verification"
            exp.publication_decision_reason = "Pilot verified Bengaluru catalogue launch."
        else:
            exp.verification_status = VerificationStatus.NEEDS_REVIEW.value
            exp.publication_status = (
                PublicationStatus.REVIEW_REQUIRED.value
                if "BLOCKER:" in spec.verification_notes
                else PublicationStatus.DRAFT.value
            )
            exp.last_verified_at = None

        db.flush()

        # Sync categories
        cat_slugs = [spec.primary_category, *spec.secondary_categories]
        for idx, c_slug in enumerate(cat_slugs):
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

        # Ensure source record for verified entries
        if spec.verified_and_published and spec.source_title and not exp.sources:
            db.add(
                ExperienceSource(
                    experience_id=exp.id,
                    source_type=spec.source_type.value,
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

        # Ensure placeholder SVG media if none exists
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
    return {
        "pilot_created": created,
        "pilot_updated": updated,
        "pilot_total": len(PILOT_BENGALURU_SPECS),
    }
