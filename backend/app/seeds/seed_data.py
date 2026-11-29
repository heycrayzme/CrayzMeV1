"""Idempotent seed definitions for categories and unverified Bengaluru candidate places."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.catalogue import Category, Experience, ExperienceCategory
from app.models.enums import ExperienceType, PublicationStatus, VerificationStatus
from app.models.gamification import Achievement


@dataclass(frozen=True, slots=True)
class CategorySeed:
    slug: str
    name: str
    description: str
    icon_name: str
    display_order: int


@dataclass(frozen=True, slots=True)
class CandidateExperienceSeed:
    slug: str
    title: str
    short_description: str
    detailed_description: str
    city: str
    state: str
    location_name: str
    experience_type: ExperienceType
    publication_status: PublicationStatus
    category_slugs: tuple[str, ...]


CATEGORY_SEEDS: tuple[CategorySeed, ...] = (
    CategorySeed(
        slug="nature",
        name="Nature",
        description="Botanical gardens, lakes, hillocks, and restorative green pockets.",
        icon_name="trees",
        display_order=1,
    ),
    CategorySeed(
        slug="adventure",
        name="Adventure",
        description="Trail climbs, boulders, sunrise treks, and active outdoor challenges.",
        icon_name="mountain",
        display_order=2,
    ),
    CategorySeed(
        slug="heritage",
        name="Heritage",
        description="Historic temples, forts, and architectural landmarks across Karnataka.",
        icon_name="landmark",
        display_order=3,
    ),
    CategorySeed(
        slug="culture",
        name="Culture",
        description="Museums, performances, community spaces, and living traditions.",
        icon_name="theater",
        display_order=4,
    ),
    CategorySeed(
        slug="photography",
        name="Photography",
        description="Scenic overlooks, dawn vistas, and visually distinctive urban corners.",
        icon_name="camera",
        display_order=5,
    ),
    CategorySeed(
        slug="food",
        name="Food",
        description="Neighbourhood breakfast trails, filter coffee rituals, and local markets.",
        icon_name="utensils",
        display_order=6,
    ),
    CategorySeed(
        slug="wellness",
        name="Wellness",
        description="Quiet morning walks, mindful movement, and low-rush outdoor resets.",
        icon_name="heart-pulse",
        display_order=7,
    ),
    CategorySeed(
        slug="creative-experiences",
        name="Creative Experiences",
        description="Sketchwalks, studio workshops, pottery, and hands-on making.",
        icon_name="palette",
        display_order=8,
    ),
    CategorySeed(
        slug="local-exploration",
        name="Local Exploration",
        description="Curated neighbourhood walks and lesser-known everyday discoveries.",
        icon_name="compass",
        display_order=9,
    ),
    CategorySeed(
        slug="wildlife",
        name="Wildlife",
        description="Birdwatching walks, butterfly parks, and conservation reserves.",
        icon_name="binoculars",
        display_order=10,
    ),
    CategorySeed(
        slug="music-entertainment",
        name="Music & Entertainment",
        description="Acoustic evenings, indie gigs, theatre, and live cultural performances.",
        icon_name="music",
        display_order=11,
    ),
    CategorySeed(
        slug="social-experiences",
        name="Social Experiences",
        description="Board game nights, book clubs, and welcoming community meetups.",
        icon_name="users",
        display_order=12,
    ),
    CategorySeed(
        slug="science-learning",
        name="Science & Learning",
        description="Planetariums, museums, astronomy nights, and curious workshops.",
        icon_name="atom",
        display_order=13,
    ),
)


CANDIDATE_EXPERIENCE_SEEDS: tuple[CandidateExperienceSeed, ...] = (
    CandidateExperienceSeed(
        slug="lalbagh-botanical-garden",
        title="Lalbagh Botanical Garden",
        short_description=(
            "Candidate Bengaluru botanical landmark awaiting verified hours and entry details."
        ),
        detailed_description=(
            "Candidate destination in Bengaluru. Operational details such as opening hours, "
            "entry fees, guided options, and accessibility notes are pending verification."
        ),
        city="Bengaluru",
        state="Karnataka",
        location_name="Lalbagh, Mavalli, Bengaluru",
        experience_type=ExperienceType.DIY,
        publication_status=PublicationStatus.REVIEW_REQUIRED,
        category_slugs=("nature", "photography", "wellness"),
    ),
    CandidateExperienceSeed(
        slug="cubbon-park",
        title="Cubbon Park",
        short_description=(
            "Candidate central Bengaluru green corridor awaiting verified trail and access details."
        ),
        detailed_description=(
            "Candidate destination in central Bengaluru. Walking routes, traffic-free hours, "
            "and facility details are pending field verification."
        ),
        city="Bengaluru",
        state="Karnataka",
        location_name="Kasturba Road, Bengaluru",
        experience_type=ExperienceType.DIY,
        publication_status=PublicationStatus.REVIEW_REQUIRED,
        category_slugs=("nature", "wellness", "local-exploration"),
    ),
    CandidateExperienceSeed(
        slug="savandurga",
        title="Savandurga",
        short_description=(
            "Candidate monolith hill destination near Bengaluru awaiting safety and permit checks."
        ),
        detailed_description=(
            "Candidate hill destination in Ramanagara district. Current trail permissions, "
            "guide rules, and safety advisories are pending verification."
        ),
        city="Ramanagara",
        state="Karnataka",
        location_name="Savandurga Hill, Magadi Taluk",
        experience_type=ExperienceType.BOTH,
        publication_status=PublicationStatus.DRAFT,
        category_slugs=("adventure", "nature"),
    ),
    CandidateExperienceSeed(
        slug="nandi-hills",
        title="Nandi Hills",
        short_description=(
            "Candidate hill fortress overlook near Bengaluru awaiting entry and traffic checks."
        ),
        detailed_description=(
            "Candidate sunrise and heritage hill destination in Chikkaballapur district. "
            "Entry timings, vehicle limits, and heritage site conditions await verification."
        ),
        city="Chikkaballapur",
        state="Karnataka",
        location_name="Nandi Hills, Chikkaballapur",
        experience_type=ExperienceType.DIY,
        publication_status=PublicationStatus.DRAFT,
        category_slugs=("nature", "heritage", "photography"),
    ),
    CandidateExperienceSeed(
        slug="antaragange",
        title="Antaragange",
        short_description=(
            "Candidate volcanic boulder hill and cave area in Kolar awaiting verification."
        ),
        detailed_description=(
            "Candidate hill and cave exploration area near Kolar. Safety guidance, "
            "access permissions, and local guide requirements are pending verification."
        ),
        city="Kolar",
        state="Karnataka",
        location_name="Antaragange Hills, Kolar",
        experience_type=ExperienceType.BOTH,
        publication_status=PublicationStatus.DRAFT,
        category_slugs=("adventure", "heritage"),
    ),
    CandidateExperienceSeed(
        slug="shivagange",
        title="Shivagange",
        short_description=(
            "Candidate rocky hill shrine destination near Bengaluru awaiting trail verification."
        ),
        detailed_description=(
            "Candidate hill climb and shrine destination in Bengaluru Rural. Current trail "
            "conditions, safety rails, and crowd advisories await verification."
        ),
        city="Bengaluru Rural",
        state="Karnataka",
        location_name="Shivagange, Nelamangala Taluk",
        experience_type=ExperienceType.DIY,
        publication_status=PublicationStatus.DRAFT,
        category_slugs=("adventure", "heritage"),
    ),
    CandidateExperienceSeed(
        slug="bhoga-nandeeshwara-temple",
        title="Bhoga Nandeeshwara Temple",
        short_description=(
            "Candidate historic stone temple complex at Nandi village awaiting verification."
        ),
        detailed_description=(
            "Candidate heritage temple complex at the base of Nandi Hills. Visiting hours, "
            "photography rules, and conservation guidelines await verification."
        ),
        city="Chikkaballapur",
        state="Karnataka",
        location_name="Nandi Village, Chikkaballapur",
        experience_type=ExperienceType.DIY,
        publication_status=PublicationStatus.REVIEW_REQUIRED,
        category_slugs=("heritage", "culture", "photography"),
    ),
    CandidateExperienceSeed(
        slug="hesaraghatta",
        title="Hesaraghatta",
        short_description=(
            "Candidate lakebed and grassland landscape north-west of Bengaluru awaiting review."
        ),
        detailed_description=(
            "Candidate open landscape and birding corridor near Hesaraghatta. Current access "
            "permissions, ecological restrictions, and seasonality notes await verification."
        ),
        city="Bengaluru",
        state="Karnataka",
        location_name="Hesaraghatta, North Bengaluru",
        experience_type=ExperienceType.DIY,
        publication_status=PublicationStatus.DRAFT,
        category_slugs=("nature", "photography"),
    ),
    CandidateExperienceSeed(
        slug="ramanagara",
        title="Ramanagara",
        short_description=(
            "Candidate granite hill region south-west of Bengaluru awaiting access verification."
        ),
        detailed_description=(
            "Candidate rocky outcrop region in Ramanagara. Trail access, climbing permits, "
            "and seasonal safety details are pending verification."
        ),
        city="Ramanagara",
        state="Karnataka",
        location_name="Ramanagara Hills, Ramanagara",
        experience_type=ExperienceType.BOTH,
        publication_status=PublicationStatus.DRAFT,
        category_slugs=("adventure", "nature"),
    ),
    CandidateExperienceSeed(
        slug="jakkur-lake",
        title="Jakkur Lake",
        short_description=(
            "Candidate urban lake and walking loop in North Bengaluru awaiting verification."
        ),
        detailed_description=(
            "Candidate urban wetland and walking trail at Jakkur Lake. Gate hours, trail "
            "maintenance status, and birdwatching guidelines await verification."
        ),
        city="Bengaluru",
        state="Karnataka",
        location_name="Jakkur, North Bengaluru",
        experience_type=ExperienceType.DIY,
        publication_status=PublicationStatus.REVIEW_REQUIRED,
        category_slugs=("nature", "wellness", "local-exploration"),
    ),
    CandidateExperienceSeed(
        slug="devarayanadurga",
        title="Devarayanadurga",
        short_description=(
            "Candidate forested hill and fort settlement in Tumakuru awaiting verification."
        ),
        detailed_description=(
            "Candidate hill station and heritage site near Tumakuru. Road access, temple "
            "timings, and forest advisories await verification."
        ),
        city="Tumakuru",
        state="Karnataka",
        location_name="Devarayanadurga, Tumakuru",
        experience_type=ExperienceType.DIY,
        publication_status=PublicationStatus.DRAFT,
        category_slugs=("nature", "heritage"),
    ),
    CandidateExperienceSeed(
        slug="makalidurga",
        title="Makalidurga",
        short_description=(
            "Candidate fort hill trek near Doddaballapur awaiting forest permit verification."
        ),
        detailed_description=(
            "Candidate hill fort trail near Doddaballapur. Booking requirements, forest "
            "entry rules, and safety conditions are pending verification."
        ),
        city="Bengaluru Rural",
        state="Karnataka",
        location_name="Makalidurga, Doddaballapur Taluk",
        experience_type=ExperienceType.BOTH,
        publication_status=PublicationStatus.DRAFT,
        category_slugs=("adventure", "heritage"),
    ),
    CandidateExperienceSeed(
        slug="bannerghatta",
        title="Bannerghatta",
        short_description=(
            "Candidate southern Bengaluru nature and conservation zone awaiting verification."
        ),
        detailed_description=(
            "Candidate nature destination on the southern edge of Bengaluru. Official entry "
            "slots, safari policies, and accessibility details await verification."
        ),
        city="Bengaluru",
        state="Karnataka",
        location_name="Bannerghatta, South Bengaluru",
        experience_type=ExperienceType.HOSTED,
        publication_status=PublicationStatus.DRAFT,
        category_slugs=("nature", "local-exploration"),
    ),
    CandidateExperienceSeed(
        slug="kanva-reservoir",
        title="Kanva Reservoir",
        short_description=(
            "Candidate lakeside landscape near Channapatna awaiting safety and access checks."
        ),
        detailed_description=(
            "Candidate reservoir viewpoint near Ramanagara. Shoreline access rules, water "
            "safety notices, and road conditions are pending verification."
        ),
        city="Ramanagara",
        state="Karnataka",
        location_name="Kanva Reservoir, Channapatna Taluk",
        experience_type=ExperienceType.DIY,
        publication_status=PublicationStatus.DRAFT,
        category_slugs=("nature", "photography"),
    ),
    CandidateExperienceSeed(
        slug="visvesvaraya-industrial-and-technological-museum",
        title="Visvesvaraya Industrial and Technological Museum",
        short_description=(
            "Candidate science and technology museum on Kasturba Road awaiting verification."
        ),
        detailed_description=(
            "Candidate interactive science museum in central Bengaluru. Official ticket "
            "rates, gallery schedules, and accessibility info await verification."
        ),
        city="Bengaluru",
        state="Karnataka",
        location_name="Kasturba Road, Bengaluru",
        experience_type=ExperienceType.DIY,
        publication_status=PublicationStatus.REVIEW_REQUIRED,
        category_slugs=("culture", "creative-experiences", "local-exploration"),
    ),
)


def seed_initial_catalogue(db: Session) -> dict[str, int]:
    """Idempotently seed core categories and unverified Bengaluru candidate records."""
    categories_created = 0
    categories_by_slug: dict[str, Category] = {}

    for cat_seed in CATEGORY_SEEDS:
        existing = db.scalar(select(Category).where(Category.slug == cat_seed.slug))
        if existing is None:
            category = Category(
                slug=cat_seed.slug,
                name=cat_seed.name,
                description=cat_seed.description,
                icon_name=cat_seed.icon_name,
                display_order=cat_seed.display_order,
                is_active=True,
            )
            db.add(category)
            db.flush()
            categories_by_slug[cat_seed.slug] = category
            categories_created += 1
        else:
            existing.name = cat_seed.name
            existing.description = cat_seed.description
            existing.icon_name = cat_seed.icon_name
            existing.display_order = cat_seed.display_order
            categories_by_slug[cat_seed.slug] = existing

    experiences_created = 0
    links_created = 0

    for exp_seed in CANDIDATE_EXPERIENCE_SEEDS:
        existing_exp = db.scalar(select(Experience).where(Experience.slug == exp_seed.slug))
        if existing_exp is None:
            experience = Experience(
                slug=exp_seed.slug,
                title=exp_seed.title,
                short_description=exp_seed.short_description,
                detailed_description=exp_seed.detailed_description,
                city=exp_seed.city,
                state=exp_seed.state,
                country="India",
                location_name=exp_seed.location_name,
                experience_type=exp_seed.experience_type.value,
                currency="INR",
                verification_status=VerificationStatus.PENDING.value,
                last_verified_at=None,
                publication_status=exp_seed.publication_status.value,
            )
            db.add(experience)
            db.flush()
            experiences_created += 1
        else:
            experience = existing_exp

        for idx, category_slug in enumerate(exp_seed.category_slugs):
            category = categories_by_slug[category_slug]
            link_exists = db.scalar(
                select(ExperienceCategory).where(
                    ExperienceCategory.experience_id == experience.id,
                    ExperienceCategory.category_id == category.id,
                )
            )
            if link_exists is None:
                db.add(
                    ExperienceCategory(
                        experience_id=experience.id,
                        category_id=category.id,
                        is_primary=(idx == 0),
                    )
                )
                links_created += 1

    achievement = db.scalar(select(Achievement).where(Achievement.code == "CRAYZ_JOURNEY_BEGINS"))
    achievements_created = 0
    if achievement is None:
        db.add(
            Achievement(
                code="CRAYZ_JOURNEY_BEGINS",
                title="CRAYZ Journey Begins",
                description=(
                    "You have discovered your exploration personality and taken your first "
                    "step beyond routine."
                ),
                xp_reward=0,
                criteria_summary="Complete CRAYZME onboarding for the first time.",
                is_active=True,
            )
        )
        achievements_created = 1

    db.commit()
    return {
        "categories_created": categories_created,
        "categories_total": len(CATEGORY_SEEDS),
        "candidates_created": experiences_created,
        "candidates_total": len(CANDIDATE_EXPERIENCE_SEEDS),
        "category_links_created": links_created,
        "achievements_created": achievements_created,
    }
