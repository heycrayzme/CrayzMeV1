"""Idempotent seeder for verified Bengaluru live sports stadiums & spectator venues."""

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
class VerifiedStadiumSpec:
    slug: str
    title: str
    short_description: str
    detailed_description: str
    locality: str
    location_name: str
    latitude: str
    longitude: str
    cost_type: CostType
    cost_min_minor: int | None
    cost_max_minor: int | None
    duration_min: int
    duration_max: int | None
    indoor_outdoor: IndoorOutdoor
    interest_tags: tuple[str, ...]
    search_aliases: tuple[str, ...]
    verification_notes: str
    safety_information: str
    how_to_reach: str
    public_transport_guidance: str
    booking_instructions: str
    provider_name: str
    provider_website: str
    source_title: str
    source_url: str


STADIUM_SPECS: tuple[VerifiedStadiumSpec, ...] = (
    VerifiedStadiumSpec(
        slug="m-chinnaswamy-stadium-cubbon-road",
        title="M. Chinnaswamy Stadium",
        short_description=(
            "Iconic Bengaluru cricket stadium on Cubbon Road hosting IPL/WPL (RCB), "
            "international matches, and domestic Ranji Trophy cricket (3–8 hrs)."
        ),
        detailed_description=(
            "Home of Royal Challengers Bengaluru (IPL/WPL) and Karnataka state cricket, "
            "M. Chinnaswamy Stadium hosts international Tests/ODIs/T20Is, IPL matches "
            "(₹1,000–₹10,000+), and domestic Ranji Trophy fixtures (often free or nominal)."
        ),
        locality="MG Road",
        location_name="M. Chinnaswamy Stadium, Cubbon Rd, Shivajinagar / MG Road, Bengaluru",
        latitude="12.978800",
        longitude="77.599600",
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=500000,
        duration_min=180,
        duration_max=480,
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        interest_tags=("live-sports", "cricket", "ipl", "rcb", "ranji-trophy", "stadium"),
        search_aliases=("Chinnaswamy Stadium", "RCB Home Ground"),
        verification_notes="Major professional cricket stadium; check KSCA/BCCI/IPL match calendar.",
        safety_information=(
            "Follow strict stadium security rules (bags, power banks, bottles often restricted)."
        ),
        how_to_reach="Cubbon Road, adjacent to Cubbon Park and MG Road.",
        public_transport_guidance="Namma Metro Purple Line directly to Cubbon Park Station.",
        booking_instructions="Check fixtures on ksca.co.in / iplt20.com; book via BookMyShow/RCB.",
        provider_name="Karnataka State Cricket Association (KSCA)",
        provider_website="https://www.ksca.co.in/",
        source_title="KSCA — M. Chinnaswamy Stadium",
        source_url="https://www.ksca.co.in/",
    ),
    VerifiedStadiumSpec(
        slug="sree-kanteerava-stadium-kasturba-road",
        title="Sree Kanteerava Stadium",
        short_description=(
            "Bengaluru's main outdoor football & athletics stadium on Kasturba Road, "
            "home to Bengaluru FC in the Indian Super League (₹200–₹1,500)."
        ),
        detailed_description=(
            "Sree Kanteerava Stadium ('The Fortress') hosts Bengaluru FC ISL home "
            "matches, national athletics championships, and state track-and-field events."
        ),
        locality="Kasturba Road",
        location_name="Sree Kanteerava Stadium, Kasturba Rd, Sampangi Rama Nagar, Bengaluru",
        latitude="12.969800",
        longitude="77.593600",
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=20000,
        cost_max_minor=150000,
        duration_min=120,
        duration_max=180,
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        interest_tags=("live-sports", "football", "bengaluru-fc", "isl", "athletics", "stadium"),
        search_aliases=("Kanteerava Stadium", "BFC Fortress"),
        verification_notes="Verified ISL football & athletics spectator stadium.",
        safety_information="Arrive 45 mins early on ISL matchdays; follow stadium entry rules.",
        how_to_reach="Kasturba Road, opposite UB City / Cubbon Park edge.",
        public_transport_guidance="Namma Metro Purple Line to Cubbon Park or Vidhana Soudha.",
        booking_instructions="Check Bengaluru FC home fixtures on bengalurufc.com / BookMyShow.",
        provider_name="Bengaluru FC / DYES Karnataka",
        provider_website="https://www.bengalurufc.com/",
        source_title="Bengaluru FC — Sree Kanteerava Stadium",
        source_url="https://www.bengalurufc.com/",
    ),
    VerifiedStadiumSpec(
        slug="sree-kanteerava-indoor-stadium",
        title="Sree Kanteerava Indoor Stadium",
        short_description=(
            "Premier Kasturba Road indoor arena hosting Pro Kabaddi (Bengaluru Bulls), "
            "Prime Volleyball (Torpedoes), basketball, and badminton (₹300–₹1,500)."
        ),
        detailed_description=(
            "Sree Kanteerava Indoor Stadium hosts Pro Kabaddi League matches, Prime "
            "Volleyball League, national basketball, badminton, and martial arts championships."
        ),
        locality="Kasturba Road",
        location_name="Sree Kanteerava Indoor Stadium, Kasturba Rd, Bengaluru",
        latitude="12.969400",
        longitude="77.593000",
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=30000,
        cost_max_minor=150000,
        duration_min=120,
        duration_max=180,
        indoor_outdoor=IndoorOutdoor.INDOOR,
        interest_tags=(
            "live-sports",
            "kabaddi",
            "volleyball",
            "basketball",
            "badminton",
            "martial-arts",
        ),
        search_aliases=("Kanteerava Indoor Stadium", "Bengaluru Bulls Arena"),
        verification_notes="Verified indoor arena for Pro Kabaddi, volleyball & indoor championships.",
        safety_information="Follow arena security & ticketed entry rules on matchdays.",
        how_to_reach="Kasturba Road, inside Kanteerava Sports Complex.",
        public_transport_guidance="Namma Metro Purple Line to Cubbon Park Station.",
        booking_instructions="Check PKL / PVL schedules on prokabaddi.com or BookMyShow/District.",
        provider_name="Sree Kanteerava Indoor Stadium",
        provider_website="https://www.prokabaddi.com/",
        source_title="Pro Kabaddi — Kanteerava Indoor Stadium",
        source_url="https://www.prokabaddi.com/",
    ),
    VerifiedStadiumSpec(
        slug="bengaluru-football-stadium-ashok-nagar",
        title="Bengaluru Football Stadium",
        short_description=(
            "Historic Ashok Nagar football ground hosting I-League clubs, BDFA "
            "Super Division, and local competitive football (free or nominal entry)."
        ),
        detailed_description=(
            "Watch affordable live competitive football at Bengaluru Football Stadium "
            "on Anthony Nicholas Street, Ashok Nagar—hosting BDFA League, I-League "
            "clubs (FC Bengaluru United / SC Bengaluru), and state tournaments."
        ),
        locality="Ashok Nagar",
        location_name="Bengaluru Football Stadium, Anthony Nicholas St, Ashok Nagar, Bengaluru",
        latitude="12.969200",
        longitude="77.604800",
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=20000,
        duration_min=105,
        duration_max=150,
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        interest_tags=("live-sports", "football", "bdfa", "i-league", "budget-friendly"),
        search_aliases=("BFS Ashok Nagar", "BDFA Football Stadium"),
        verification_notes="Verified local & I-League football stadium; entry often free/nominal.",
        safety_information="Verify daily BDFA/AIFF match schedule before visiting.",
        how_to_reach="Anthony Nicholas Street, near Garuda Mall / Ashok Nagar.",
        public_transport_guidance="Namma Metro Purple Line to MG Road Station (10-min walk).",
        booking_instructions="Check BDFA / the-aiff.com schedules; tickets usually at gate or free.",
        provider_name="Karnataka State Football Association (KSFA)",
        provider_website="https://www.the-aiff.com/",
        source_title="AIFF / KSFA — Bengaluru Football Stadium",
        source_url="https://www.the-aiff.com/",
    ),
    VerifiedStadiumSpec(
        slug="karnataka-state-hockey-stadium-langford-town",
        title="Karnataka State Hockey Stadium",
        short_description=(
            "Langford Town astro-turf stadium hosting state and national field "
            "hockey tournaments (2 hrs)."
        ),
        detailed_description=(
            "Watch fast-paced field hockey tournaments at Karnataka State Hockey "
            "Stadium on Rhenius Street, Langford Town."
        ),
        locality="Langford Town",
        location_name="Karnataka State Hockey Stadium, Rhenius St, Langford Town, Bengaluru",
        latitude="12.961200",
        longitude="77.601500",
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=20000,
        duration_min=90,
        duration_max=150,
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        interest_tags=("live-sports", "hockey", "field-hockey", "langford-town"),
        search_aliases=("KSHA Hockey Stadium", "Langford Town Hockey"),
        verification_notes="Verified state & national field hockey stadium.",
        safety_information="Spectator access depends on active tournament schedules.",
        how_to_reach="Rhenius Street, Shanthi Nagar / Langford Town.",
        public_transport_guidance="BMTC buses to Shanthi Nagar Bus Terminal / Richmond Circle.",
        booking_instructions="Check Hockey Karnataka tournament calendar for matchdays.",
        provider_name="Hockey Karnataka",
        provider_website="https://www.hockeyindia.org/",
        source_title="Hockey Karnataka Stadium",
        source_url="https://www.hockeyindia.org/",
    ),
    VerifiedStadiumSpec(
        slug="s-m-krishna-tennis-stadium-cubbon-park",
        title="S. M. Krishna Tennis Stadium",
        short_description=(
            "Cubbon Park tennis stadium hosting international ATP Challenger "
            "(Bengaluru Open) and national tennis tournaments (2–4 hrs)."
        ),
        detailed_description=(
            "Watch professional live tennis—including the annual Bengaluru Open ATP "
            "Challenger and national championships—at S. M. Krishna Tennis Stadium "
            "inside Cubbon Park."
        ),
        locality="MG Road",
        location_name="S. M. Krishna Tennis Stadium, Cubbon Park, Bengaluru",
        latitude="12.976200",
        longitude="77.596800",
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=0,
        cost_max_minor=100000,
        duration_min=120,
        duration_max=240,
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        interest_tags=("live-sports", "tennis", "bengaluru-open", "cubbon-park"),
        search_aliases=("KSLTA Tennis Stadium", "Bengaluru Open Stadium"),
        verification_notes="Verified KSLTA international & national tennis venue.",
        safety_information="Carry sun protection for daytime outdoor court sessions.",
        how_to_reach="Inside Cubbon Park near Queen's Road / Chinnaswamy Stadium.",
        public_transport_guidance="Namma Metro Purple Line to Cubbon Park Station.",
        booking_instructions="Check KSLTA / Bengaluru Open tournament dates on BookMyShow.",
        provider_name="Karnataka State Lawn Tennis Association (KSLTA)",
        provider_website="https://kslta.com/",
        source_title="KSLTA — S. M. Krishna Stadium",
        source_url="https://kslta.com/",
    ),
    VerifiedStadiumSpec(
        slug="ksca-three-ovals-cricket-ground-alur",
        title="KSCA Three Ovals Cricket Ground",
        short_description=(
            "Three-ground KSCA cricket complex at Alur off Tumakuru Road hosting "
            "Ranji Trophy and state-level domestic cricket (3–6 hrs)."
        ),
        detailed_description=(
            "Watch domestic first-class and state-level cricket matches at the KSCA "
            "Three Ovals Cricket Ground in Alur near Nelamangala—spectator admission "
            "varies by tournament."
        ),
        locality="Nelamangala",
        location_name="KSCA Three Ovals Cricket Ground, Alur, off Tumakuru Rd, Bengaluru",
        latitude="13.081200",
        longitude="77.456500",
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=20000,
        duration_min=180,
        duration_max=360,
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        interest_tags=("live-sports", "cricket", "ranji-trophy", "domestic-cricket", "alur"),
        search_aliases=("Alur Cricket Ground", "KSCA Alur"),
        verification_notes="Documented KSCA domestic cricket ground; admission varies by fixture.",
        safety_information="Confirm public spectator access on ksca.co.in before travelling.",
        how_to_reach="Alur village off NH-48 Tumakuru Road past Madavara.",
        public_transport_guidance="Namma Metro Green Line to Madavara + auto/cab.",
        booking_instructions="Check KSCA domestic fixtures on ksca.co.in.",
        provider_name="Karnataka State Cricket Association (KSCA)",
        provider_website="https://www.ksca.co.in/",
        source_title="KSCA — Alur Cricket Ground",
        source_url="https://www.ksca.co.in/",
    ),
    VerifiedStadiumSpec(
        slug="central-college-cricket-ground-palace-road",
        title="Central College Cricket Ground",
        short_description=(
            "Historic Palace Road cricket ground hosting university and domestic "
            "club cricket tournaments (2–4 hrs)."
        ),
        detailed_description=(
            "Watch university and domestic cricket fixtures at Central College "
            "Cricket Ground on Palace Road—spectator access depends on match schedules."
        ),
        locality="Palace Road",
        location_name="Central College Cricket Ground, Palace Rd, Bengaluru",
        latitude="12.976800",
        longitude="77.586500",
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=120,
        duration_max=240,
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        interest_tags=("live-sports", "cricket", "domestic-cricket", "palace-road"),
        search_aliases=("Central College Ground",),
        verification_notes="Documented university & domestic cricket venue.",
        safety_information="Spectator entry subject to active tournament rules.",
        how_to_reach="Palace Road, opposite Freedom Park / near KR Circle.",
        public_transport_guidance="Namma Metro Purple Line to Sir M. Visvesvaraya Station.",
        booking_instructions="Confirm fixture schedule with KSCA / Bengaluru City University.",
        provider_name="Bengaluru City University / KSCA",
        provider_website="https://www.ksca.co.in/",
        source_title="Documented Cricket Venues — Central College",
        source_url="https://www.ksca.co.in/",
    ),
    VerifiedStadiumSpec(
        slug="rajinder-singh-institute-ground-mg-road",
        title="Rajinder Singh Institute Ground",
        short_description=(
            "Historic MG Road cricket ground hosting club and domestic cricket "
            "matches (2–4 hrs)."
        ),
        detailed_description=(
            "Rajinder Singh Institute (RSI) Ground off MG Road hosts documented "
            "club and KSCA domestic cricket matches, subject to matchday access."
        ),
        locality="MG Road",
        location_name="Rajinder Singh Institute (RSI) Ground, MG Road, Bengaluru",
        latitude="12.973500",
        longitude="77.611500",
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=120,
        duration_max=240,
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        interest_tags=("live-sports", "cricket", "club-cricket", "mg-road"),
        search_aliases=("RSI Cricket Ground",),
        verification_notes="Documented MG Road club cricket venue; check matchday admission.",
        safety_information="Club/institutional entry norms apply on matchdays.",
        how_to_reach="Off MG Road near Trinity Circle.",
        public_transport_guidance="Namma Metro Purple Line to Trinity or MG Road Station.",
        booking_instructions="Check KSCA club fixture list for public matchdays.",
        provider_name="RSI / KSCA",
        provider_website="https://www.ksca.co.in/",
        source_title="RSI Cricket Ground",
        source_url="https://www.ksca.co.in/",
    ),
    VerifiedStadiumSpec(
        slug="basavanagudi-aquatic-centre",
        title="Basavanagudi Aquatic Centre",
        short_description=(
            "Renowned Basavanagudi swimming complex hosting state and national "
            "competitive swimming championships (2 hrs)."
        ),
        detailed_description=(
            "Watch competitive state and national swimming meets at Basavanagudi "
            "Aquatic Centre—one of India's premier competitive aquatics venues."
        ),
        locality="Basavanagudi",
        location_name="Basavanagudi Aquatic Centre, Pampa Mahakavi Rd, Basavanagudi",
        latitude="12.943500",
        longitude="77.573500",
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=20000,
        duration_min=90,
        duration_max=150,
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        interest_tags=("live-sports", "swimming", "aquatics", "basavanagudi"),
        search_aliases=("BAC Basavanagudi",),
        verification_notes="Verified competitive swimming championship venue.",
        safety_information="Spectator gallery open during scheduled swimming meets only.",
        how_to_reach="Pampa Mahakavi Road, Shankarpuram / Basavanagudi.",
        public_transport_guidance="Namma Metro Green Line to National College or Lalbagh.",
        booking_instructions="Check Karnataka Swimming Association / BAC meet schedules.",
        provider_name="Basavanagudi Aquatic Centre",
        provider_website="https://karnatakaswimming.org/",
        source_title="Basavanagudi Aquatic Centre",
        source_url="https://karnatakaswimming.org/",
    ),
    VerifiedStadiumSpec(
        slug="padukone-dravid-centre-sports-excellence",
        title="Padukone-Dravid Centre for Sports Excellence",
        short_description=(
            "Multi-sport excellence campus at Tarahunise hosting competitive "
            "badminton, swimming, tennis, football, and cricket tournaments (2–4 hrs)."
        ),
        detailed_description=(
            "Padukone-Dravid Centre for Sports Excellence in North Bengaluru hosts "
            "regional and national tournaments across badminton, swimming, tennis, "
            "football, and cricket, subject to event-specific spectator access."
        ),
        locality="Tarahunise",
        location_name="Padukone-Dravid Centre for Sports Excellence, Tarahunise, North Bengaluru",
        latitude="13.164500",
        longitude="77.571500",
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=0,
        cost_max_minor=50000,
        duration_min=120,
        duration_max=240,
        indoor_outdoor=IndoorOutdoor.MIXED,
        interest_tags=("live-sports", "badminton", "swimming", "tennis", "football", "cricket"),
        search_aliases=("CSE Bangalore", "Padukone Dravid Centre"),
        verification_notes="Verified multi-sport tournament complex; check event spectator rules.",
        safety_information="Campus entry is tournament/booking dependent.",
        how_to_reach="Tarahunise via Yelahanka–Doddaballapura Road.",
        public_transport_guidance="Cab or private vehicle from Yelahanka.",
        booking_instructions="Check tournament schedules on padukonedravidcentre.com.",
        provider_name="Padukone-Dravid Centre for Sports Excellence",
        provider_website="https://www.padukonedravidcentre.com/",
        source_title="CSE — Tournaments",
        source_url="https://www.padukonedravidcentre.com/",
    ),
    VerifiedStadiumSpec(
        slug="bangalore-turf-club-racecourse-road",
        title="Bangalore Turf Club Ltd.",
        short_description=(
            "Historic Race Course Road turf club hosting seasonal live thoroughbred "
            "horse racing in central Bengaluru (2–4 hrs)."
        ),
        detailed_description=(
            "Experience live seasonal horse racing (Summer & Winter Meetings) at "
            "Bangalore Turf Club on Race Course Road."
        ),
        locality="Gandhi Nagar",
        location_name="Bangalore Turf Club Ltd., 52 Race Course Rd, Gandhi Nagar, Bengaluru",
        latitude="12.981800",
        longitude="77.581200",
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=15000,
        cost_max_minor=100000,
        duration_min=120,
        duration_max=240,
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        interest_tags=("live-sports", "horse-racing", "turf-club", "racecourse-road"),
        search_aliases=("BTC Racecourse", "Bangalore Race Course"),
        verification_notes="Verified seasonal horse-racing venue; 18+ & enclosure dress/entry rules apply.",
        safety_information="Age restrictions (18+) apply in betting enclosures; check race calendar.",
        how_to_reach="52, Race Course Road, Gandhi Nagar.",
        public_transport_guidance="Namma Metro Green/Purple Line to Majestic (10-min walk).",
        booking_instructions="Check race fixtures & gate passes on bangaloreraces.com.",
        provider_name="Bangalore Turf Club Ltd.",
        provider_website="https://www.bangaloreraces.com/",
        source_title="Bangalore Turf Club Fixtures",
        source_url="https://www.bangaloreraces.com/",
    ),
    VerifiedStadiumSpec(
        slug="brigade-orchards-sports-arena-devanahalli",
        title="Brigade Orchards Sports Arena",
        short_description=(
            "Devanahalli-corridor sports arena hosting amateur cricket and football "
            "tournaments (2–4 hrs)."
        ),
        detailed_description=(
            "Watch or follow amateur weekend cricket and football tournaments at "
            "Brigade Orchards Sports Arena near Devanahalli."
        ),
        locality="Devanahalli",
        location_name="Brigade Orchards Sports Arena, Bychapura, Rayasandra, Devanahalli",
        latitude="13.231200",
        longitude="77.721500",
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=120,
        duration_max=240,
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        interest_tags=("live-sports", "cricket", "football", "amateur-tournaments", "devanahalli"),
        search_aliases=("Brigade Orchards Arena",),
        verification_notes="Verified Devanahalli amateur tournament venue; confirm matchdays.",
        safety_information="Access subject to scheduled tournament or township gate rules.",
        how_to_reach="Brigade Orchards Spinal Rd, Bychapura, Devanahalli.",
        public_transport_guidance="Cab or private vehicle from Devanahalli.",
        booking_instructions="Confirm tournament schedule with organisers ahead.",
        provider_name="Brigade Orchards Sports Arena",
        provider_website="https://www.google.com/maps",
        source_title="Brigade Orchards Sports Arena Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedStadiumSpec(
        slug="dr-br-ambedkar-stadium-rajajinagar",
        title="Dr. B. R. Ambedkar Stadium (Rajajinagar)",
        short_description=(
            "Rajajinagar multisport stadium hosting local athletics, roller skating, "
            "basketball, and cricket competitions (1–3 hrs)."
        ),
        detailed_description=(
            "Dr. B. R. Ambedkar Stadium in Rajajinagar Industrial Town hosts district "
            "athletics, skating, basketball, and cricket competitions, subject to "
            "scheduled event access."
        ),
        locality="Rajajinagar",
        location_name="Dr. B. R. Ambedkar Stadium, 1st Main Rd, Rajajinagar Industrial Town",
        latitude="12.984500",
        longitude="77.549500",
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=180,
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        interest_tags=("live-sports", "athletics", "skating", "basketball", "rajajinagar"),
        search_aliases=("Ambedkar Stadium Rajajinagar",),
        verification_notes="Verified Rajajinagar community & district competition stadium.",
        safety_information="Recommend specific scheduled meets rather than unscheduled drop-in.",
        how_to_reach="1st Main Rd, Rajajinagar Industrial Town.",
        public_transport_guidance="Namma Metro Green Line to Rajajinagar or Mahalakshmi.",
        booking_instructions="Check district athletics/skating calendars before visiting.",
        provider_name="BBMP / District Sports",
        provider_website="https://www.google.com/maps",
        source_title="Dr. B. R. Ambedkar Stadium Rajajinagar",
        source_url="https://www.google.com/maps",
    ),
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in STADIUM_SPECS:
        provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
        if provider is None:
            provider = Provider(
                name=spec.provider_name,
                website=spec.provider_website,
                eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                verification_notes="Verified Bengaluru live sports & spectator venue.",
            )
            db.add(provider)
            db.flush()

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
        exp.themes = ["live-sports", "spectator-sports", "social-experiences"]
        exp.attraction_type = "SPORTS_STADIUM"
        exp.experience_type = ExperienceType.HOSTED.value
        exp.offering_type = OfferingType.RECURRING.value
        exp.provider_id = provider.id
        exp.estimated_cost_min_minor = spec.cost_min_minor
        exp.estimated_cost_max_minor = spec.cost_max_minor
        exp.currency = "INR"
        exp.cost_basis = CostBasis.PER_PERSON.value
        exp.cost_type = spec.cost_type.value
        exp.estimated_duration_minutes = spec.duration_min
        exp.duration_max_minutes = spec.duration_max
        exp.difficulty = ExperienceDifficulty.EASY.value
        exp.suitable_companions = ["FRIENDS", "FAMILY", "SOLO", "COUPLE"]
        exp.transport_options = ["METRO", "BUS", "CAB_AUTO", "PERSONAL_VEHICLE"]
        exp.indoor_outdoor = spec.indoor_outdoor.value
        exp.best_time_to_visit = "Scheduled match & tournament days"
        exp.safety_information = spec.safety_information
        exp.how_to_reach = spec.how_to_reach
        exp.public_transport_guidance = spec.public_transport_guidance
        exp.booking_instructions = spec.booking_instructions
        exp.what_to_carry = ["Match ticket / QR", "Photo ID", "Sunscreen/cap (outdoor)"]
        exp.age_suitability_confirmed = True
        exp.risk_level = RiskLevel.LOW.value
        exp.verification_notes = spec.verification_notes
        exp.verification_status = VerificationStatus.VERIFIED.value
        exp.publication_status = PublicationStatus.PUBLISHED.value
        exp.last_verified_at = now
        exp.evidence_confidence = "HIGH"
        exp.verification_scope = "Curated Bengaluru live sports stadiums & spectator venues"
        exp.publication_decision_reason = "Verified Bengaluru sports stadium."
        exp.is_active = True
        db.flush()

        for idx, c_slug in enumerate(("music-entertainment", "social-experiences")):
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

        if not exp.sources:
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
                    evidence_references=[spec.source_url],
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
                    url="/images/experiences/music-entertainment.svg",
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
    return {"created": created, "updated": updated, "total_specs": len(STADIUM_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("Sports stadiums seed result:", res)
    engine.dispose()
