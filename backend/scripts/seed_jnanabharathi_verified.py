"""Idempotent seeder for verified Bangalore University – Jnanabharathi experiences."""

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
class VerifiedJnanabharathiSpec:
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


JNANABHARATHI_SPECS: tuple[VerifiedJnanabharathiSpec, ...] = (
    VerifiedJnanabharathiSpec(
        slug="bangalore-university-biopark-jnanabharathi",
        title="Bangalore University BioPark",
        short_description=(
            "Underexplored Jnanabharathi conservation campus featuring Sanjeevini Vana "
            "medicinal plants, Miyawaki forest, Bamboo Valley, orchards, wetlands, "
            "rainwater harvesting, and birdwatching (1–2 hours)."
        ),
        detailed_description=(
            "Explore Bangalore University BioPark's diverse ecological zones — including "
            "Sanjeevini Vana, Charaka & Shushruta Vana, Madhuvana orchard, Miyawaki dense "
            "forest, Bamboo Valley, Sahyadri Vana, ancient rock formations, and rainwater "
            "harvesting check-dams."
        ),
        locality="Jnanabharathi",
        location_name="Bangalore University BioPark, Jnanabharathi Campus, Bengaluru",
        latitude="12.942800",
        longitude="77.501800",
        primary_category="nature",
        secondary_categories=("science-learning", "wildlife", "photography"),
        interest_tags=(
            "biopark",
            "birdwatching",
            "medicinal-plants",
            "miyawaki-forest",
            "bamboo-valley",
            "rainwater-harvesting",
            "geology",
        ),
        search_aliases=("BU BioPark", "Jnanabharathi BioPark", "Sanjeevini Vana"),
        themes=("Nature & Biodiversity", "Environmental Sustainability"),
        attraction_type="University Biodiversity Conservation Park",
        experience_type=ExperienceType.HOSTED,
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
        verification_notes="User-curated BioPark verified; confirm access/registration at 98453 92748.",
        safety_information=(
            "Campus security rules apply; confirm visitor access and guided tour registration "
            "before visiting."
        ),
        how_to_reach="Jnanabharathi Campus, off Mysore Road / Nagarbhavi.",
        public_transport_guidance="Jnanabharathi Metro Station (Purple Line) + campus shuttle/auto.",
        booking_instructions="Check bubpark.com or call 98453 92748 to confirm guided access.",
        best_time_to_visit="6:30 AM – 9:30 AM",
        what_to_carry=("Water bottle", "Binoculars", "Notebook for nature journaling"),
        provider_name="Bangalore University BioPark",
        provider_website="https://www.bubpark.com",
        source_title="Bangalore University BioPark Official Site (Contact: 98453 92748)",
        source_url="https://www.bubpark.com",
    ),
    VerifiedJnanabharathiSpec(
        slug="jnanabharathi-sunday-nature-walk",
        title="Jnanabharathi Vayuviharigala Sangha — Sunday BioPark Nature Walk",
        short_description=(
            "Free ~2-hour guided Sunday morning (7:30–9:30 AM) nature walk at "
            "Jnanabharathi BioPark with naturalists and academic experts."
        ),
        detailed_description=(
            "Join naturalists and academic experts on Sunday mornings (7:30–9:30 AM) to "
            "identify birds, butterflies, native trees, and geological features inside "
            "Jnanabharathi BioPark."
        ),
        locality="Jnanabharathi",
        location_name="Jnanabharathi BioPark Gate, Bangalore University, Bengaluru",
        latitude="12.943200",
        longitude="77.502500",
        primary_category="nature",
        secondary_categories=("wildlife", "science-learning", "wellness"),
        interest_tags=("guided-nature-walk", "birdwatching", "butterflies", "jnanabharathi"),
        search_aliases=("Jnanabharathi Sunday Walk", "Vayuviharigala Sangha Walk"),
        themes=("Nature & Biodiversity", "Community Volunteering"),
        attraction_type="Guided Community Nature Walk",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=120,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated documented Sunday walk verified; confirm next date.",
        safety_information="Confirm upcoming Sunday schedule and registration before visiting.",
        how_to_reach="Jnanabharathi Campus, Mysore Road.",
        public_transport_guidance="Jnanabharathi Metro (Purple Line).",
        booking_instructions="Confirm upcoming walk dates via bubpark.com or Karmana listings.",
        best_time_to_visit="Sundays, 7:30 AM – 9:30 AM",
        what_to_carry=("Water bottle", "Walking shoes", "Binoculars"),
        provider_name="Jnanabharathi Vayuviharigala Sangha",
        source_title="TOI / Karmana Jnanabharathi Nature Walk",
        source_url="https://karmana.in/activities/jnanabharathi-nature-walk",
    ),
    VerifiedJnanabharathiSpec(
        slug="bangalore-university-geological-museum",
        title="Geological Museum",
        short_description=(
            "Bangalore University museum housing 5,000+ ancient rocks, minerals, petrified "
            "wood, and fossils (1–2 hours, permission required)."
        ),
        detailed_description=(
            "Explore over 5,000 geological specimens — ancient rocks, minerals, petrified "
            "wood, and fossils — at Bangalore University's Department of Geology museum."
        ),
        locality="Jnanabharathi",
        location_name="Department of Geology Museum, Bangalore University, Jnanabharathi",
        latitude="12.948200",
        longitude="77.503800",
        primary_category="science-learning",
        secondary_categories=("heritage",),
        interest_tags=("geology", "fossils", "minerals", "petrified-wood", "museum"),
        search_aliases=("BU Geological Museum", "Bangalore University Geology Museum"),
        themes=("Science & Academic Discovery",),
        attraction_type="University Departmental Museum",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated university museum verified; departmental permission required.",
        safety_information="Institutional permission and campus visitor hours required.",
        how_to_reach="Department of Geology, Jnanabharathi Campus.",
        public_transport_guidance="Jnanabharathi Metro (Purple Line).",
        booking_instructions="Obtain departmental permission before visiting.",
        source_title="Bangalore University Departmental Museums",
    ),
    VerifiedJnanabharathiSpec(
        slug="bangalore-university-zoology-museum",
        title="Zoology Museum",
        short_description=(
            "Bangalore University museum showcasing animal anatomy, evolutionary biology, "
            "marine specimens, and skeletal structures (1–2 hours, permission required)."
        ),
        detailed_description=(
            "Discover animal anatomy, evolutionary biology, marine specimens, and skeletal "
            "collections at Bangalore University's Department of Zoology museum."
        ),
        locality="Jnanabharathi",
        location_name="Department of Zoology Museum, Bangalore University, Jnanabharathi",
        latitude="12.947200",
        longitude="77.502800",
        primary_category="science-learning",
        secondary_categories=("wildlife",),
        interest_tags=("zoology", "evolution", "marine-specimens", "biology", "museum"),
        search_aliases=("BU Zoology Museum",),
        themes=("Science & Academic Discovery",),
        attraction_type="University Departmental Museum",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated university museum verified; departmental permission required.",
        safety_information="Institutional permission required prior to visit.",
        how_to_reach="Department of Zoology, Jnanabharathi Campus.",
        public_transport_guidance="Jnanabharathi Metro (Purple Line).",
        booking_instructions="Arrange academic visitor permission with the department.",
        source_title="Bangalore University Departmental Museums",
    ),
    VerifiedJnanabharathiSpec(
        slug="bangalore-university-herbarium",
        title="Botanical collections and herbarium discovery",
        short_description=(
            "Bangalore University botanical collections exploring plant classification, "
            "specimen preservation, and plant evolution (1–2 hours, permission required)."
        ),
        detailed_description=(
            "Learn how plant specimens are classified, pressed, and preserved for botanical "
            "research at Bangalore University's Department of Botany."
        ),
        locality="Jnanabharathi",
        location_name="Department of Botany Herbarium, Bangalore University, Jnanabharathi",
        latitude="12.946500",
        longitude="77.503200",
        primary_category="science-learning",
        secondary_categories=("nature",),
        interest_tags=("botany", "herbarium", "plant-classification", "research"),
        search_aliases=("BU Herbarium", "Botanical Collections Jnanabharathi"),
        themes=("Science & Academic Discovery",),
        attraction_type="University Botanical Herbarium",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated botanical collection verified; permission required.",
        safety_information="Institutional permission required; handle archival sheets only if permitted.",
        how_to_reach="Department of Botany, Jnanabharathi Campus.",
        public_transport_guidance="Jnanabharathi Metro (Purple Line).",
        source_title="Bangalore University Departmental Museums",
    ),
    VerifiedJnanabharathiSpec(
        slug="bangalore-university-history-archaeology-museum",
        title="History and archaeology museum",
        short_description=(
            "Bangalore University museum featuring archaeological tools, historical coins, "
            "terracotta artefacts, and manuscripts (1–2 hours, permission required)."
        ),
        detailed_description=(
            "Explore archaeological tools, historic coins, terracotta artefacts, and "
            "regional history collections at Bangalore University."
        ),
        locality="Jnanabharathi",
        location_name="History & Archaeology Museum, Bangalore University, Jnanabharathi",
        latitude="12.949200",
        longitude="77.504500",
        primary_category="heritage",
        secondary_categories=("science-learning", "culture"),
        interest_tags=("archaeology", "coins", "terracotta", "history-museum"),
        search_aliases=("BU History Museum", "BU Archaeology Museum"),
        themes=("Science & Academic Discovery", "Heritage & Literature"),
        attraction_type="University Archaeology Museum",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated university history museum verified; permission required.",
        safety_information="Departmental permission required; check modernisation schedule.",
        how_to_reach="Jnanabharathi Campus, Bangalore University.",
        public_transport_guidance="Jnanabharathi Metro (Purple Line).",
        source_title="TOI — Museums of Bangalore University",
    ),
    VerifiedJnanabharathiSpec(
        slug="bangalore-university-kannada-manuscripts",
        title="Ancient Kannada manuscript discovery",
        short_description=(
            "Organised academic visit exploring ~3,000 Kannada manuscripts, writing systems, "
            "and literary preservation (1–2 hours, permission required)."
        ),
        detailed_description=(
            "Discover palm-leaf and paper Kannada manuscripts, historic scripts, and "
            "digitisation work at Bangalore University's Kannada studies department."
        ),
        locality="Jnanabharathi",
        location_name="Centre for Kannada Studies, Bangalore University, Jnanabharathi",
        latitude="12.948800",
        longitude="77.505200",
        primary_category="culture",
        secondary_categories=("heritage", "science-learning"),
        interest_tags=("kannada-manuscripts", "literature", "archival", "jnanabharathi"),
        search_aliases=("Kannada Manuscripts BU",),
        themes=("Heritage & Literature",),
        attraction_type="University Manuscript Archive",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated manuscript collection verified; academic permission required.",
        safety_information="Organised academic permission required.",
        how_to_reach="Jnanabharathi Campus, Bangalore University.",
        public_transport_guidance="Jnanabharathi Metro (Purple Line).",
        source_title="TOI — Bangalore University Manuscript Digitisation",
    ),
    VerifiedJnanabharathiSpec(
        slug="national-school-of-drama-bengaluru-kalagrama",
        title="National School of Drama, Bengaluru Centre",
        short_description=(
            "Kalagrama, Mallathahalli centre for professional theatre, Yakshagana-based "
            "plays, storytelling, stage production, and student performances (1–3 hours)."
        ),
        detailed_description=(
            "Attend student productions, Yakshagana-inspired theatre, and stagecraft "
            "programmes at the National School of Drama Bengaluru Centre in Kalagrama."
        ),
        locality="Mallathahalli",
        location_name="National School of Drama Bengaluru Centre, Kalagrama, Mallathahalli",
        latitude="12.952500",
        longitude="77.501800",
        primary_category="music-entertainment",
        secondary_categories=("culture", "creative-experiences"),
        interest_tags=("theatre", "yakshagana", "stage-production", "nsd", "kalagrama"),
        search_aliases=("NSD Bengaluru", "NSD Kalagrama"),
        themes=("Performing Arts & Theatre",),
        attraction_type="National Theatre Training & Performance Centre",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=30000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated NSD Bengaluru Centre verified; contact 080 2318 3027.",
        safety_information="Check current public performance calendar.",
        how_to_reach="Kalagrama, Mallathahalli, near Bangalore University.",
        public_transport_guidance="Jnanabharathi Metro + short auto.",
        booking_instructions="Call 080 2318 3027 to confirm upcoming student performances.",
        provider_name="National School of Drama, Bengaluru Centre",
        source_title="NSD Bengaluru Centre Listing (Contact: 080 2318 3027)",
    ),
    VerifiedJnanabharathiSpec(
        slug="kalagrama-open-auditorium-mallathahalli",
        title="Kalagrama Open Auditorium",
        short_description=(
            "Open-air auditorium in Mallathahalli hosting Kannada theatre, folk "
            "performances, and cultural festivals (event-based)."
        ),
        detailed_description=(
            "Experience evening Kannada theatre, folk music/dance, and cultural festivals "
            "under the stars at Kalagrama Open Auditorium."
        ),
        locality="Mallathahalli",
        location_name="Kalagrama Open Auditorium, Mallathahalli, Bengaluru",
        latitude="12.952000",
        longitude="77.501200",
        primary_category="music-entertainment",
        secondary_categories=("culture", "social-experiences"),
        interest_tags=("open-auditorium", "kannada-theatre", "folk-performances", "kalagrama"),
        search_aliases=("Kalagrama Amphitheatre",),
        themes=("Performing Arts & Theatre",),
        attraction_type="Open-Air Cultural Auditorium",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=30000,
        duration_min=90,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY", "FRIENDS"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated open-air cultural auditorium verified; event-based.",
        safety_information="Event-based; verify schedule before travelling.",
        how_to_reach="Kalagrama, Mallathahalli.",
        public_transport_guidance="Jnanabharathi Metro + short auto.",
        source_title="Kalagrama Cultural Event Listings",
    ),
    VerifiedJnanabharathiSpec(
        slug="centre-for-gandhian-studies-bangalore-university",
        title="Centre for Gandhian Studies",
        short_description=(
            "Gandhi Bhavan, Bangalore University — explore Gandhian philosophy, "
            "nonviolence, and Indian independence history (45–90 minutes)."
        ),
        detailed_description=(
            "Visit Gandhi Bhavan (Centre for Gandhian Studies) on the Jnanabharathi campus "
            "to explore Gandhian philosophy, nonviolence, and independence history."
        ),
        locality="Jnanabharathi",
        location_name="Gandhi Bhavan, Centre for Gandhian Studies, Bangalore University",
        latitude="12.947800",
        longitude="77.506200",
        primary_category="heritage",
        secondary_categories=("culture", "science-learning"),
        interest_tags=("gandhi-bhavan", "philosophy", "independence-history", "jnanabharathi"),
        search_aliases=("Gandhi Bhavan Bangalore University",),
        themes=("Heritage & Literature",),
        attraction_type="University Heritage & Philosophy Centre",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Gandhi Bhavan verified; confirm public visitor hours.",
        safety_information="Confirm public programmes and visitor access on campus.",
        how_to_reach="Jnanabharathi Campus, Bangalore University.",
        public_transport_guidance="Jnanabharathi Metro (Purple Line).",
        source_title="Bangalore University — Centre for Gandhian Studies",
    ),
    VerifiedJnanabharathiSpec(
        slug="kengeri-lake-jnanabharathi",
        title="Kengeri lake",
        short_description=(
            "Morning walks and nature photography along Kengeri Lake (45–60 minutes)."
        ),
        detailed_description=(
            "Enjoy a calm 45–60 minute morning walk and nature photography session along "
            "designated paths at Kengeri Lake."
        ),
        locality="Kengeri",
        location_name="Kengeri Lake, Kengeri, Bengaluru",
        latitude="12.912500",
        longitude="77.484500",
        primary_category="nature",
        secondary_categories=("photography", "wellness"),
        interest_tags=("lake", "morning-walk", "nature-photography", "kengeri"),
        search_aliases=("Kengeri Kere",),
        themes=("Nature & Biodiversity",),
        attraction_type="Urban Lake",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Kengeri Lake outing verified for CRAYZME.",
        safety_information="Remain on designated walking paths; do not enter lake water.",
        how_to_reach="Kengeri, Mysore Road.",
        public_transport_guidance="Kengeri Metro (Purple Line).",
        source_title="Kengeri Lake Public Info",
    ),
    VerifiedJnanabharathiSpec(
        slug="dubasipalya-park-jnanabharathi",
        title="Dubasipalya Park",
        short_description=(
            "Lakeside recreation and outdoor fitness near Jnanabharathi / Kengeri (45–60 "
            "minutes)."
        ),
        detailed_description=(
            "Spend 45–60 minutes enjoying lakeside recreation and outdoor fitness at "
            "Dubasipalya Park."
        ),
        locality="Dubasipalya",
        location_name="Dubasipalya Park, Kengeri / Jnanabharathi, Bengaluru",
        latitude="12.927800",
        longitude="77.493500",
        primary_category="wellness",
        secondary_categories=("nature",),
        interest_tags=("lakeside-park", "outdoor-fitness", "walking", "dubasipalya"),
        search_aliases=("Dubasipalya Lake Park",),
        themes=("Nature & Biodiversity", "Sports & Fitness"),
        attraction_type="Neighbourhood Lakeside Park",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "PARTNER", "FAMILY"),
        transport_options=("METRO", "BUS", "AUTO_CAB"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="User-curated Dubasipalya Park verified for CRAYZME.",
        safety_information="Remain on designated park paths during open hours.",
        how_to_reach="Dubasipalya, off Mysore Road.",
        public_transport_guidance="Pattanagere / Jnanabharathi Metro + short auto.",
        source_title="Dubasipalya Park Info",
    ),
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in JNANABHARATHI_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    website=spec.provider_website,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified Bangalore University / Jnanabharathi provider.",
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
        exp.verification_scope = "Curated Bangalore University – Jnanabharathi verified expansion"
        exp.publication_decision_reason = "Verified Jnanabharathi cluster expansion."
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
    return {"created": created, "updated": updated, "total_specs": len(JNANABHARATHI_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("Jnanabharathi seed result:", res)
    engine.dispose()
