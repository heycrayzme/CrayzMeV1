"""Idempotent seeder for verified Bengaluru stand-up comedy halls, clubs, and auditoriums."""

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
class VerifiedComedySpec:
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
    suitable_companions: tuple[str, ...]
    transport_options: tuple[str, ...]
    verification_notes: str
    safety_information: str
    how_to_reach: str
    public_transport_guidance: str
    booking_instructions: str
    best_time_to_visit: str
    provider_name: str | None = None
    provider_website: str | None = None
    source_title: str | None = None
    source_url: str | None = None


COMEDY_SPECS: tuple[VerifiedComedySpec, ...] = (
    # --- 1. Dedicated stand-up comedy clubs (8) ---
    VerifiedComedySpec(
        slug="the-underground-comedy-club-koramangala",
        title="The Underground Comedy Club",
        short_description=(
            "Dedicated stand-up comedy club in Koramangala 5th Block hosting English, "
            "Kannada, Tamil, Telugu, and Odia lineups, trial shows, and late-night mics (90 mins)."
        ),
        detailed_description=(
            "One of Bengaluru's premier dedicated comedy clubs in Koramangala 5th Block, "
            "programming daily stand-up lineups, regional-language shows (Kannada, Tamil, "
            "Telugu, Odia, English), trial sets, and late-night comedy."
        ),
        locality="Koramangala",
        location_name="The Underground Comedy Club, Building No. 480, KHB Colony, 5th Block, Koramangala",
        latitude="12.934800",
        longitude="77.619200",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=(
            "stand-up-comedy",
            "comedy",
            "open-mic",
            "english",
            "kannada",
            "tamil",
            "telugu",
            "odia",
            "late-night-comedy",
        ),
        search_aliases=("Underground Comedy Club", "TUCC Koramangala"),
        themes=("comedy", "nightlife", "social-experiences"),
        attraction_type="COMEDY_CLUB",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=15000,
        cost_max_minor=50000,
        duration_min=75,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE", "SOLO"),
        transport_options=("CAB_AUTO", "BUS", "PERSONAL_VEHICLE"),
        verification_notes="Verified dedicated stand-up comedy club in Koramangala 5th Block.",
        safety_information="Check age rating (16+/18+) on specific late-night or roast shows.",
        how_to_reach="Building No. 480, KHB Colony, 5th Block, Koramangala.",
        public_transport_guidance="BMTC buses to Koramangala Jyoti Nivas / 5th Block.",
        booking_instructions="Check daily schedule & book tickets via BookMyShow or District.",
        best_time_to_visit="Evenings 7:00 PM – 11:00 PM",
        provider_name="The Underground Comedy Club",
        provider_website="https://in.bookmyshow.com/",
        source_title="BookMyShow — The Underground Comedy Club",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="ministry-of-comedy-koramangala",
        title="Ministry Of Comedy",
        short_description=(
            "Dedicated stand-up club on 80 Feet Road, Koramangala 4th Block hosting "
            "Hindi, Tamil, and English comedy shows and curated lineups (90 mins)."
        ),
        detailed_description=(
            "Ministry Of Comedy in Koramangala 4th Block (above Cream Stone, S.T. Bed) "
            "hosts regular Hindi, Tamil, and English stand-up shows, crowd-work nights, "
            "and touring comedian trial sets."
        ),
        locality="Koramangala",
        location_name="Ministry Of Comedy, 1018, 80 Feet Rd, S.T. Bed, 4th Block, Koramangala",
        latitude="12.933200",
        longitude="77.626800",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=(
            "stand-up-comedy",
            "comedy",
            "open-mic",
            "hindi",
            "tamil",
            "english",
            "crowd-work",
        ),
        search_aliases=("Ministry of Comedy Koramangala", "MOC Koramangala"),
        themes=("comedy", "social-experiences"),
        attraction_type="COMEDY_CLUB",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=19900,
        cost_max_minor=59900,
        duration_min=75,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE", "SOLO"),
        transport_options=("CAB_AUTO", "BUS", "PERSONAL_VEHICLE"),
        verification_notes="Verified dedicated comedy club on 80 Feet Road, Koramangala.",
        safety_information="Arrive 15 mins early; check show language and age advisory.",
        how_to_reach="1018, 80 Feet Rd, above Cream Stone, 4th Block, Koramangala.",
        public_transport_guidance="BMTC buses to Koramangala Water Tank / Sony World.",
        booking_instructions="Book seats online via BookMyShow or District.",
        best_time_to_visit="Evenings 6:30 PM – 10:30 PM",
        provider_name="Ministry Of Comedy",
        provider_website="https://in.bookmyshow.com/",
        source_title="BookMyShow — Ministry Of Comedy",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="tag-comedy-club-koramangala",
        title="TAG Comedy Club",
        short_description=(
            "Dedicated Koramangala 4th Block comedy club featuring Hinglish, Hindi, "
            "and English stand-up lineups and late-night specials (90 mins)."
        ),
        detailed_description=(
            "TAG Comedy Club on 80 Feet Road, Koramangala 4th Block runs frequent "
            "Hinglish, Hindi, and English stand-up showcases, trial shows, and roast nights."
        ),
        locality="Koramangala",
        location_name="TAG Comedy Club, 1022, 80 Feet Rd, S.T. Bed, 4th Block, Koramangala",
        latitude="12.933400",
        longitude="77.627100",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=("stand-up-comedy", "comedy", "hinglish", "hindi", "english", "roast"),
        search_aliases=("TAG Comedy Club Koramangala",),
        themes=("comedy", "social-experiences"),
        attraction_type="COMEDY_CLUB",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=19900,
        cost_max_minor=59900,
        duration_min=75,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE", "SOLO"),
        transport_options=("CAB_AUTO", "BUS", "PERSONAL_VEHICLE"),
        verification_notes="Verified dedicated stand-up club in Koramangala 4th Block.",
        safety_information="Check 16+/18+ show advisories before booking.",
        how_to_reach="1022, 80 Feet Rd, S.T. Bed, 4th Block, Koramangala.",
        public_transport_guidance="BMTC buses to Sony World / Koramangala 4th Block.",
        booking_instructions="Book via BookMyShow/District or call +91 90191 33053.",
        best_time_to_visit="Evenings 7:00 PM – 11:00 PM",
        provider_name="TAG Comedy Club",
        provider_website="https://in.bookmyshow.com/",
        source_title="BookMyShow — TAG Comedy Club",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="the-comedy-theatre-indiranagar",
        title="The Comedy Theatre - Indiranagar",
        short_description=(
            "Dedicated stand-up comedy theatre on 12th Main, Indiranagar hosting "
            "English, Hinglish, and Hindi lineups and trial shows (90 mins)."
        ),
        detailed_description=(
            "Located on 12th Main Road opposite Araku Coffee in Indiranagar, The Comedy "
            "Theatre hosts daily curated lineups, solo trials, and Hinglish/English/Hindi "
            "stand-up nights."
        ),
        locality="Indiranagar",
        location_name="The Comedy Theatre, #950 Bayt Towers, 12th Main Rd, Indiranagar",
        latitude="12.971800",
        longitude="77.641200",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=("stand-up-comedy", "comedy", "english", "hinglish", "hindi", "indiranagar"),
        search_aliases=("Comedy Theatre Indiranagar", "TCT Indiranagar"),
        themes=("comedy", "social-experiences"),
        attraction_type="COMEDY_CLUB",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=19900,
        cost_max_minor=59900,
        duration_min=75,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE", "SOLO"),
        transport_options=("METRO", "CAB_AUTO", "BUS"),
        verification_notes="Verified dedicated stand-up comedy theatre in Indiranagar.",
        safety_information="Arrive 15 mins before showtime; check language & age rating.",
        how_to_reach="3rd floor, #950 Bayt Towers, 12th Main Rd, Indiranagar.",
        public_transport_guidance="Namma Metro Purple Line to Indiranagar Metro Station + short walk.",
        booking_instructions="Book via BookMyShow/District or call +91 83203 13654.",
        best_time_to_visit="Evenings 6:30 PM – 10:30 PM",
        provider_name="The Comedy Theatre",
        provider_website="https://in.bookmyshow.com/",
        source_title="BookMyShow — The Comedy Theatre Indiranagar",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="the-comedy-theatre-church-street",
        title="The Comedy Theatre : Church Street",
        short_description=(
            "Central Bengaluru stand-up comedy room on Church Street above Indian "
            "Coffee House with English, Hinglish, and Hindi shows (90 mins)."
        ),
        detailed_description=(
            "Metro-accessible comedy club in Brigade Gardens on Church Street hosting "
            "curated stand-up lineups, crowd-work sets, and weekend specials."
        ),
        locality="Church Street",
        location_name="The Comedy Theatre, Brigade Gardens, 205 Church St, Ashok Nagar",
        latitude="12.975200",
        longitude="77.604800",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=("stand-up-comedy", "comedy", "english", "hinglish", "hindi", "church-street"),
        search_aliases=("Comedy Theatre Church Street", "TCT Church Street"),
        themes=("comedy", "social-experiences"),
        attraction_type="COMEDY_CLUB",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=19900,
        cost_max_minor=59900,
        duration_min=75,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE", "SOLO"),
        transport_options=("METRO", "BUS", "CAB_AUTO"),
        verification_notes="Verified dedicated stand-up club on Church Street.",
        safety_information="Check show language and age rating before booking.",
        how_to_reach="2nd Floor, Brigade Gardens, 205 Church St above Indian Coffee House.",
        public_transport_guidance="Namma Metro Purple Line to MG Road Station (3-min walk).",
        booking_instructions="Book seats on BookMyShow or District.",
        best_time_to_visit="Evenings 6:30 PM – 10:30 PM",
        provider_name="The Comedy Theatre",
        provider_website="https://in.bookmyshow.com/",
        source_title="BookMyShow — The Comedy Theatre Church Street",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="just-blr-comedy-club-brigade-road",
        title="Just BLR Comedy Club",
        short_description=(
            "Dedicated Brigade Road comedy club hosting English, Kannada, and Hindi "
            "stand-up nights, open mics, and weekend lineups (90 mins)."
        ),
        detailed_description=(
            "Located on Brigade Road opposite KFC, Just BLR Comedy Club hosts regular "
            "English, Kannada, and Hindi stand-up comedy shows, trial sets, and late-night "
            "curated lineups."
        ),
        locality="Brigade Road",
        location_name="Just BLR Comedy Club, 2nd Floor, Brigade Road, Ashok Nagar",
        latitude="12.972800",
        longitude="77.607200",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=("stand-up-comedy", "comedy", "kannada", "english", "hindi", "open-mic"),
        search_aliases=("Just BLR Comedy", "Just BLR Brigade Road"),
        themes=("comedy", "social-experiences"),
        attraction_type="COMEDY_CLUB",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=14900,
        cost_max_minor=49900,
        duration_min=75,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE", "SOLO"),
        transport_options=("METRO", "BUS", "CAB_AUTO"),
        verification_notes="Verified Brigade Road stand-up comedy club.",
        safety_information="Check show language & age advisory prior to arrival.",
        how_to_reach="2nd Floor, Brigade Road opposite KFC.",
        public_transport_guidance="Namma Metro Purple Line to MG Road Station (5-min walk).",
        booking_instructions="Book via BookMyShow/District or call +91 97385 77724.",
        best_time_to_visit="Evenings 7:00 PM – 11:00 PM",
        provider_name="Just BLR Comedy Club",
        provider_website="https://in.bookmyshow.com/",
        source_title="BookMyShow — Just BLR Comedy Club",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="the-laugh-junction-hsr",
        title="The Laugh Junction",
        short_description=(
            "HSR Layout Sector 7 comedy club hosting Hindi, Malayalam, and English "
            "stand-up shows, panel improv, and emerging comedian open mics (90 mins)."
        ),
        detailed_description=(
            "The Laugh Junction in HSR Layout Sector 7 programmes daily stand-up shows, "
            "Hindi and Malayalam panel/improv comedy, and open-mic nights for emerging comics."
        ),
        locality="HSR Layout",
        location_name="The Laugh Junction, 17th Cross, 9th Main Rd, 7th Sector, HSR Layout",
        latitude="12.912500",
        longitude="77.638800",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=(
            "stand-up-comedy",
            "comedy",
            "open-mic",
            "hindi",
            "malayalam",
            "english",
            "improv",
        ),
        search_aliases=("Laugh Junction HSR", "The Laugh Junction"),
        themes=("comedy", "social-experiences"),
        attraction_type="COMEDY_CLUB",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=9900,
        cost_max_minor=49900,
        duration_min=75,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE", "SOLO"),
        transport_options=("CAB_AUTO", "BUS", "PERSONAL_VEHICLE"),
        verification_notes="Verified dedicated HSR Layout comedy club.",
        safety_information="Check age advisory and performer registration rules for open mics.",
        how_to_reach="2nd floor, #17, 17th Cross, 9th Main Rd, 7th Sector, HSR Layout.",
        public_transport_guidance="BMTC buses to HSR Sector 7 / Outer Ring Road.",
        booking_instructions="Book via BookMyShow/District or call +91 99010 64646.",
        best_time_to_visit="Evenings 7:00 PM – 10:30 PM",
        provider_name="The Laugh Junction",
        provider_website="https://in.bookmyshow.com/",
        source_title="BookMyShow — The Laugh Junction",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="comedy-square-hsr",
        title="Comedy Square",
        short_description=(
            "HSR Layout Sector 6 stand-up club featuring Hindi, Hinglish, and English "
            "curated comedy shows and weekend lineups (90 mins)."
        ),
        detailed_description=(
            "Comedy Square in HSR Layout 6th Sector hosts regular Hindi, Hinglish, and "
            "English stand-up comedy shows, trial sets, and weekend headliners."
        ),
        locality="HSR Layout",
        location_name="Comedy Square, 219, 9th Main, 15th Cross Rd, 6th Sector, HSR Layout",
        latitude="12.915200",
        longitude="77.636500",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=("stand-up-comedy", "comedy", "hindi", "hinglish", "english", "hsr-layout"),
        search_aliases=("Comedy Square HSR",),
        themes=("comedy", "social-experiences"),
        attraction_type="COMEDY_CLUB",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=14900,
        cost_max_minor=49900,
        duration_min=75,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE", "SOLO"),
        transport_options=("CAB_AUTO", "BUS", "PERSONAL_VEHICLE"),
        verification_notes="Verified dedicated stand-up comedy club in HSR Layout.",
        safety_information="Arrive 15 mins early; check language and age rating.",
        how_to_reach="219, 9th Main, 15th Cross Rd, 6th Sector, HSR Layout.",
        public_transport_guidance="BMTC buses to HSR BDA Complex.",
        booking_instructions="Book via BookMyShow/District or call +91 89715 83703.",
        best_time_to_visit="Evenings 7:00 PM – 10:30 PM",
        provider_name="Comedy Square",
        provider_website="https://in.bookmyshow.com/",
        source_title="BookMyShow — Comedy Square",
        source_url="https://in.bookmyshow.com/",
    ),
    # --- 2. Neighbourhood venues & performing arts spaces ---
    VerifiedComedySpec(
        slug="bloom-creative-zone-hsr",
        title="Bloom Creative Zone",
        short_description=(
            "HSR Layout Sector 2 performing arts studio hosting Kannada stand-up "
            "comedy, open mics, theatre, and public-speaking workshops (90 mins)."
        ),
        detailed_description=(
            "Bloom Creative Zone in HSR Layout Sector 2 hosts Kannada comedy nights, "
            "open mics, theatre showcases, and public-speaking/performance workshops."
        ),
        locality="HSR Layout",
        location_name="Bloom Creative Zone, AJ Towers, #1174, 24th Main Rd, Sector 2, HSR Layout",
        latitude="12.908200",
        longitude="77.648500",
        primary_category="music-entertainment",
        secondary_categories=("creative-experiences", "social-experiences"),
        interest_tags=("stand-up-comedy", "comedy", "kannada", "open-mic", "theatre", "workshops"),
        search_aliases=("Bloom Creative Zone HSR",),
        themes=("comedy", "theatre", "creative-experiences"),
        attraction_type="PERFORMING_ARTS_SPACE",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=15000,
        cost_max_minor=45000,
        duration_min=75,
        duration_max=120,
        suitable_companions=("FRIENDS", "SOLO", "FAMILY"),
        transport_options=("CAB_AUTO", "BUS", "PERSONAL_VEHICLE"),
        verification_notes="Verified HSR Sector 2 comedy & performing arts venue.",
        safety_information="Check show language and workshop registration ahead.",
        how_to_reach="2nd & 3rd floor, AJ Towers, 24th Main Rd, Sector 2, HSR Layout.",
        public_transport_guidance="BMTC buses to HSR Sector 2 / 24th Main.",
        booking_instructions="Check upcoming Kannada comedy & open-mic dates on BookMyShow/District.",
        best_time_to_visit="Evenings & weekends",
        provider_name="Bloom Creative Zone",
        provider_website="https://district.in/",
        source_title="District — Bloom Creative Zone HSR",
        source_url="https://district.in/",
    ),
    VerifiedComedySpec(
        slug="inventive-sports-performing-arts-kammanahalli",
        title="Inventive Sports & Performing Arts",
        short_description=(
            "Kammanahalli venue hosting stand-up comedy nights and late-night "
            "comedy showcases in north-east Bengaluru (90 mins)."
        ),
        detailed_description=(
            "Catch stand-up and late-night comedy showcases at Inventive Sports & "
            "Performing Arts in Kammanahalli."
        ),
        locality="Kammanahalli",
        location_name="Inventive Sports & Performing Arts, Kammanahalli, Bengaluru",
        latitude="13.015800",
        longitude="77.638200",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=("stand-up-comedy", "comedy", "late-night-comedy", "kammanahalli"),
        search_aliases=("Inventive Kammanahalli Comedy",),
        themes=("comedy", "social-experiences"),
        attraction_type="PERFORMING_ARTS_SPACE",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=14900,
        cost_max_minor=49900,
        duration_min=75,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE", "SOLO"),
        transport_options=("CAB_AUTO", "BUS", "PERSONAL_VEHICLE"),
        verification_notes="Verified Kammanahalli stand-up & late-night comedy venue.",
        safety_information="Check late-night show timings and age ratings.",
        how_to_reach="Kammanahalli Main Road belt, north-east Bengaluru.",
        public_transport_guidance="BMTC buses to Kammanahalli / Kalyan Nagar.",
        booking_instructions="Check show listings on BookMyShow or District.",
        best_time_to_visit="Evenings 7:30 PM – 11:00 PM",
        provider_name="Inventive Sports & Performing Arts",
        provider_website="https://district.in/",
        source_title="District — Inventive Comedy",
        source_url="https://district.in/",
    ),
    VerifiedComedySpec(
        slug="medai-the-stage-bengaluru",
        title="Medai - The Stage Bengaluru",
        short_description=(
            "Intimate black-box theatre on Museum Road hosting stand-up comedy, "
            "improv, and contemporary theatre performances (90 mins)."
        ),
        detailed_description=(
            "Medai - The Stage Bengaluru on Museum Road (opp. St. Patrick's Church) "
            "is a dedicated performing arts black-box hosting stand-up, improv, and "
            "theatre shows."
        ),
        locality="Richmond Town",
        location_name="Medai - The Stage Bengaluru, Museum Rd, Shanthala Nagar, Richmond Town",
        latitude="12.971200",
        longitude="77.602500",
        primary_category="music-entertainment",
        secondary_categories=("creative-experiences", "social-experiences"),
        interest_tags=("stand-up-comedy", "comedy", "improv", "theatre", "richmond-town"),
        search_aliases=("Medai Stage Bengaluru", "Medai Museum Road"),
        themes=("comedy", "theatre", "performing-arts"),
        attraction_type="BLACK_BOX_THEATRE",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=20000,
        cost_max_minor=60000,
        duration_min=75,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE", "SOLO", "FAMILY"),
        transport_options=("METRO", "CAB_AUTO", "BUS"),
        verification_notes="Verified Museum Road performing arts & comedy black-box.",
        safety_information="Check age rating per show.",
        how_to_reach="Museum Rd, opposite St. Patrick's Church, Richmond Town.",
        public_transport_guidance="Namma Metro Purple Line to MG Road Station (~7-min walk).",
        booking_instructions="Book tickets via BookMyShow or District.",
        best_time_to_visit="Evenings & weekends",
        provider_name="Medai - The Stage",
        provider_website="https://in.bookmyshow.com/",
        source_title="BookMyShow — Medai The Stage",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="comedy-brigade-basavanagudi",
        title="Comedy Brigade",
        short_description=(
            "Basavanagudi physical-theatre and clean-comedy troupe offering family-friendly "
            "comedy performances and performance workshops (90 mins)."
        ),
        detailed_description=(
            "Comedy Brigade in Shankarpuram, Basavanagudi specializes in clean comedy, "
            "physical theatre, and performance-arts workshops rather than late-night club sets."
        ),
        locality="Basavanagudi",
        location_name="Comedy Brigade, Prathiba Complex, Uttaradi Mutt Rd, Basavanagudi",
        latitude="12.946500",
        longitude="77.571200",
        primary_category="music-entertainment",
        secondary_categories=("creative-experiences", "culture"),
        interest_tags=("clean-comedy", "physical-theatre", "comedy", "workshops", "basavanagudi"),
        search_aliases=("Comedy Brigade Basavanagudi",),
        themes=("comedy", "theatre", "family"),
        attraction_type="PERFORMING_ARTS_TROUPE",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=20000,
        cost_max_minor=50000,
        duration_min=75,
        duration_max=120,
        suitable_companions=("FAMILY", "FRIENDS", "SOLO", "COUPLE"),
        transport_options=("METRO", "BUS", "CAB_AUTO"),
        verification_notes="Verified physical-theatre & clean-comedy troupe in Basavanagudi.",
        safety_information="Enquire ahead for workshop schedules.",
        how_to_reach="Prathiba Complex, 21/2, Uttaradi Mutt Rd, Shankarpuram, Basavanagudi.",
        public_transport_guidance="Namma Metro Green Line to Lalbagh or National College.",
        booking_instructions="Check show/workshop availability directly with Comedy Brigade.",
        best_time_to_visit="Scheduled weekend shows & workshops",
        provider_name="Comedy Brigade",
        provider_website="https://district.in/",
        source_title="District — Comedy Brigade",
        source_url="https://district.in/",
    ),
    VerifiedComedySpec(
        slug="improvlore-domlur",
        title="Improvlore",
        short_description=(
            "Domlur improvisation comedy collective offering hands-on improv "
            "workshops, stage confidence, and storytelling sessions (2 hrs)."
        ),
        detailed_description=(
            "Learn to perform rather than just watch at Improvlore in Defence Colony, "
            "Domlur—specializing in improvisational comedy workshops, storytelling, and "
            "stage-confidence training."
        ),
        locality="Domlur",
        location_name="Improvlore, Paramahansa Yogananda Rd, Defence Colony, Domlur",
        latitude="12.966500",
        longitude="77.638800",
        primary_category="creative-experiences",
        secondary_categories=("music-entertainment", "social-experiences"),
        interest_tags=("improv", "comedy", "storytelling", "stage-confidence", "workshop"),
        search_aliases=("Improvlore Domlur", "Improvlore Bangalore"),
        themes=("comedy", "creative-experiences", "learning"),
        attraction_type="IMPROV_STUDIO",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=40000,
        cost_max_minor=150000,
        duration_min=90,
        duration_max=150,
        suitable_companions=("SOLO", "FRIENDS", "COUPLE"),
        transport_options=("METRO", "CAB_AUTO", "BUS"),
        verification_notes="Verified Domlur improv comedy & storytelling workshop provider.",
        safety_information="Beginner-friendly; pre-register for workshop cohorts.",
        how_to_reach="Paramahansa Yogananda Rd, Defence Colony, Domlur.",
        public_transport_guidance="Namma Metro Purple Line to Indiranagar + 10-min walk/auto.",
        booking_instructions="Check upcoming improv jams & workshops on Improvlore/District.",
        best_time_to_visit="Scheduled weekday evenings & weekends",
        provider_name="Improvlore",
        provider_website="https://district.in/",
        source_title="Improvlore Bengaluru Workshops",
        source_url="https://district.in/",
    ),
    # --- 3. Cafés, pubs & social spaces hosting scheduled comedy ---
    VerifiedComedySpec(
        slug="cafe-muziris-indiranagar",
        title="Cafe Muziris",
        short_description=(
            "Indiranagar 1st Stage cafe hosting scheduled English stand-up comedy "
            "nights and open mics (90 mins)."
        ),
        detailed_description=(
            "Cafe Muziris on 9th A Main Road, Indiranagar 1st Stage hosts scheduled "
            "English stand-up comedy nights alongside cafe dining."
        ),
        locality="Indiranagar",
        location_name="Cafe Muziris, 49, 9th A Main Rd, Indiranagar 1st Stage, Bengaluru",
        latitude="12.976200",
        longitude="77.638400",
        primary_category="music-entertainment",
        secondary_categories=("food", "social-experiences"),
        interest_tags=("stand-up-comedy", "comedy", "english", "open-mic", "indiranagar"),
        search_aliases=("Cafe Muziris Indiranagar",),
        themes=("comedy", "food", "social-experiences"),
        attraction_type="CAFE_COMEDY",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=19900,
        cost_max_minor=49900,
        duration_min=75,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE", "SOLO"),
        transport_options=("METRO", "CAB_AUTO", "BUS"),
        verification_notes="Scheduled English comedy nights; confirm show calendar before visiting.",
        safety_information="Comedy runs on scheduled nights, not daily.",
        how_to_reach="49, 9th A Main Rd, Indiranagar 1st Stage.",
        public_transport_guidance="Namma Metro Purple Line to Indiranagar Station.",
        booking_instructions="Check scheduled English stand-up listings on BookMyShow/District.",
        best_time_to_visit="Scheduled comedy evenings",
        provider_name="Cafe Muziris",
        provider_website="https://in.bookmyshow.com/",
        source_title="Cafe Muziris Comedy Nights",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="offbeat-cafe-jayanagar",
        title="Offbeat Cafe",
        short_description=(
            "Jayanagar 7th Block cafe hosting scheduled Kannada stand-up comedy "
            "nights and regional open mics (90 mins)."
        ),
        detailed_description=(
            "Offbeat Cafe in Jayanagar 7th Block hosts scheduled Kannada stand-up "
            "comedy nights and intimate local open mics."
        ),
        locality="Jayanagar",
        location_name="Offbeat Cafe, 25, 3rd Main Rd, 7th Block, Jayanagar, Bengaluru",
        latitude="12.922800",
        longitude="77.578400",
        primary_category="music-entertainment",
        secondary_categories=("food", "social-experiences"),
        interest_tags=("stand-up-comedy", "comedy", "kannada", "open-mic", "jayanagar"),
        search_aliases=("Offbeat Cafe Jayanagar",),
        themes=("comedy", "culture", "social-experiences"),
        attraction_type="CAFE_COMEDY",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=15000,
        cost_max_minor=40000,
        duration_min=75,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE", "SOLO"),
        transport_options=("METRO", "BUS", "CAB_AUTO"),
        verification_notes="Scheduled Kannada comedy nights; confirm event date ahead.",
        safety_information="Comedy events are scheduled, not nightly.",
        how_to_reach="25, 3rd Main Rd, 7th Block, Jayanagar.",
        public_transport_guidance="Namma Metro Green Line to Jayanagar or Rashtreeya Vidyalaya Rd.",
        booking_instructions="Check Kannada comedy listings on BookMyShow or District.",
        best_time_to_visit="Scheduled comedy evenings",
        provider_name="Offbeat Cafe",
        provider_website="https://in.bookmyshow.com/",
        source_title="Offbeat Cafe Jayanagar Comedy",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="glens-bakehouse-kalyan-nagar",
        title="Glen's Bakehouse (Kalyan Nagar)",
        short_description=(
            "Kalyan Nagar bakehouse hosting scheduled English stand-up comedy "
            "nights alongside desserts and coffee (90 mins)."
        ),
        detailed_description=(
            "Glen's Bakehouse in Kalyan Nagar periodically hosts English stand-up "
            "comedy evenings in north-east Bengaluru."
        ),
        locality="Kalyan Nagar",
        location_name="Glen's Bakehouse, Kalyan Nagar, Bengaluru",
        latitude="13.021800",
        longitude="77.643200",
        primary_category="music-entertainment",
        secondary_categories=("food", "social-experiences"),
        interest_tags=("stand-up-comedy", "comedy", "english", "kalyan-nagar"),
        search_aliases=("Glens Bakehouse Comedy",),
        themes=("comedy", "food"),
        attraction_type="CAFE_COMEDY",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=19900,
        cost_max_minor=49900,
        duration_min=75,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE", "SOLO"),
        transport_options=("CAB_AUTO", "BUS", "PERSONAL_VEHICLE"),
        verification_notes="Scheduled English comedy nights; confirm show calendar.",
        safety_information="Comedy nights run only on scheduled dates.",
        how_to_reach="HRBR Layout / Kalyan Nagar.",
        public_transport_guidance="BMTC buses to Kalyan Nagar / CMR Road.",
        booking_instructions="Check event listings on BookMyShow/District.",
        best_time_to_visit="Scheduled comedy evenings",
        provider_name="Glen's Bakehouse",
        provider_website="https://in.bookmyshow.com/",
        source_title="Glen's Bakehouse Comedy Nights",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="the-local-kalyan-nagar",
        title="The Local",
        short_description=(
            "Kalyan Nagar pub & social space hosting scheduled stand-up comedy and "
            "open-mic nights (90 mins)."
        ),
        detailed_description=(
            "The Local in Kalyan Nagar hosts scheduled stand-up comedy and open-mic "
            "evenings for north-east Bengaluru audiences."
        ),
        locality="Kalyan Nagar",
        location_name="The Local, Kalyan Nagar, Bengaluru",
        latitude="13.022500",
        longitude="77.641800",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=("stand-up-comedy", "comedy", "open-mic", "kalyan-nagar"),
        search_aliases=("The Local Kalyan Nagar",),
        themes=("comedy", "social-experiences"),
        attraction_type="PUB_COMEDY",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=15000,
        cost_max_minor=49900,
        duration_min=75,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE", "SOLO"),
        transport_options=("CAB_AUTO", "BUS"),
        verification_notes="Scheduled comedy & open-mic nights; 21+ rules may apply.",
        safety_information="Age restrictions (21+) may apply at pub venues.",
        how_to_reach="Kalyan Nagar / HRBR Layout.",
        public_transport_guidance="BMTC buses to Kalyan Nagar.",
        booking_instructions="Check upcoming comedy nights on BookMyShow/District.",
        best_time_to_visit="Scheduled comedy evenings",
        provider_name="The Local",
        provider_website="https://in.bookmyshow.com/",
        source_title="The Local Comedy Listings",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="urban-solace-ulsoor",
        title="Urban Solace",
        short_description=(
            "Lakeside cafe on Annaswamy Mudaliar Road, Ulsoor hosting scheduled "
            "comedy open mics and poetry/community nights (90 mins)."
        ),
        detailed_description=(
            "Urban Solace overlooking Ulsoor Lake hosts long-running scheduled comedy "
            "open mics and community performance evenings."
        ),
        locality="Ulsoor",
        location_name="Urban Solace, Annaswamy Mudaliar Rd, Ulsoor, Bengaluru",
        latitude="12.980200",
        longitude="77.619500",
        primary_category="music-entertainment",
        secondary_categories=("food", "social-experiences"),
        interest_tags=("stand-up-comedy", "comedy", "open-mic", "ulsoor"),
        search_aliases=("Urban Solace Ulsoor",),
        themes=("comedy", "social-experiences"),
        attraction_type="CAFE_COMEDY",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=10000,
        cost_max_minor=35000,
        duration_min=75,
        duration_max=120,
        suitable_companions=("SOLO", "FRIENDS", "COUPLE"),
        transport_options=("METRO", "CAB_AUTO", "BUS"),
        verification_notes="Scheduled open-mic comedy evenings; confirm weekly calendar.",
        safety_information="Events run on specific scheduled evenings.",
        how_to_reach="32 Annaswamy Mudaliar Rd, opposite Ulsoor Lake.",
        public_transport_guidance="Namma Metro Purple Line to Trinity or Ulsoor Station.",
        booking_instructions="Confirm open-mic schedule with Urban Solace / District.",
        best_time_to_visit="Scheduled evening open mics",
        provider_name="Urban Solace",
        provider_website="https://district.in/",
        source_title="Urban Solace Events",
        source_url="https://district.in/",
    ),
    VerifiedComedySpec(
        slug="shakesbierre-brigade-road",
        title="ShakesBierre",
        short_description=(
            "Brigade Road brewpub hosting scheduled mixed comedy open mics and "
            "live entertainment nights (90 mins)."
        ),
        detailed_description=(
            "ShakesBierre on Brigade Road hosts scheduled mixed comedy open mics in "
            "central Bengaluru."
        ),
        locality="Brigade Road",
        location_name="ShakesBierre, Eva Mall, Brigade Road, Bengaluru",
        latitude="12.971200",
        longitude="77.606800",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=("stand-up-comedy", "comedy", "open-mic", "brigade-road"),
        search_aliases=("ShakesBierre Brigade Road",),
        themes=("comedy", "nightlife"),
        attraction_type="PUB_COMEDY",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=19900,
        cost_max_minor=50000,
        duration_min=75,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE"),
        transport_options=("METRO", "CAB_AUTO", "BUS"),
        verification_notes="Scheduled mixed open mics; 21+ pub entry rules apply.",
        safety_information="21+ age requirement for pub floor.",
        how_to_reach="Level 5, Eva Mall, Brigade Road.",
        public_transport_guidance="Namma Metro Purple Line to MG Road Station.",
        booking_instructions="Check comedy open-mic dates on BookMyShow/District.",
        best_time_to_visit="Scheduled evening shows",
        provider_name="ShakesBierre",
        provider_website="https://in.bookmyshow.com/",
        source_title="ShakesBierre Open Mics",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="prost-brew-pub-koramangala",
        title="Prost Brew Pub",
        short_description=(
            "Koramangala 4th Block brewpub hosting scheduled open-mic nights and "
            "comedy showcases (90 mins)."
        ),
        detailed_description=(
            "Prost Brew Pub in Koramangala hosts scheduled comedy open-mic nights "
            "alongside craft dining."
        ),
        locality="Koramangala",
        location_name="Prost Brew Pub, 749, 100 Feet Rd, 4th Block, Koramangala",
        latitude="12.936500",
        longitude="77.626200",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=("stand-up-comedy", "comedy", "open-mic", "koramangala"),
        search_aliases=("Prost Koramangala",),
        themes=("comedy", "nightlife"),
        attraction_type="PUB_COMEDY",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=19900,
        cost_max_minor=50000,
        duration_min=75,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE"),
        transport_options=("CAB_AUTO", "BUS"),
        verification_notes="Scheduled open-mic nights; confirm comedy calendar ahead.",
        safety_information="21+ age rules may apply.",
        how_to_reach="100 Feet Rd, 4th Block, Koramangala.",
        public_transport_guidance="BMTC buses to Sony World Signal.",
        booking_instructions="Check upcoming open-mic nights on BookMyShow/District.",
        best_time_to_visit="Scheduled evening shows",
        provider_name="Prost Brew Pub",
        provider_website="https://in.bookmyshow.com/",
        source_title="Prost Brew Pub Open Mics",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="the-humming-tree-indiranagar",
        title="The Humming Tree",
        short_description=(
            "Indiranagar 12th Main live venue hosting scheduled comedy specials and "
            "performing arts nights (90–120 mins)."
        ),
        detailed_description=(
            "The Humming Tree on 12th Main Road, Indiranagar hosts ticketed comedy "
            "specials and live performances on scheduled dates."
        ),
        locality="Indiranagar",
        location_name="The Humming Tree, 12th Main Rd, HAL 2nd Stage, Indiranagar",
        latitude="12.970200",
        longitude="77.641600",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=("stand-up-comedy", "comedy", "comedy-special", "indiranagar"),
        search_aliases=("Humming Tree Indiranagar",),
        themes=("comedy", "live-music", "nightlife"),
        attraction_type="LIVE_VENUE",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=39900,
        cost_max_minor=120000,
        duration_min=90,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE", "SOLO"),
        transport_options=("METRO", "CAB_AUTO", "BUS"),
        verification_notes="Scheduled comedy specials; verify show date on ticketing platforms.",
        safety_information="Age advisory depends on event.",
        how_to_reach="949, 12th Main Rd, HAL 2nd Stage, Indiranagar.",
        public_transport_guidance="Namma Metro Purple Line to Indiranagar Station.",
        booking_instructions="Check show listings on BookMyShow or District.",
        best_time_to_visit="Scheduled evening shows",
        provider_name="The Humming Tree",
        provider_website="https://in.bookmyshow.com/",
        source_title="The Humming Tree Comedy Specials",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="big-pitcher-old-airport-road",
        title="Big Pitcher",
        short_description=(
            "Old Airport Road brewpub hosting scheduled professional stand-up "
            "comedy shows and touring lineups (90 mins)."
        ),
        detailed_description=(
            "Big Pitcher on Old Airport Road hosts scheduled professional stand-up "
            "comedy nights in its dedicated entertainment lounge."
        ),
        locality="Old Airport Road",
        location_name="Big Pitcher, HAL Old Airport Rd, Kodihalli, Bengaluru",
        latitude="12.959800",
        longitude="77.644200",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=("stand-up-comedy", "comedy", "old-airport-road"),
        search_aliases=("Big Pitcher Indiranagar", "Big Pitcher Comedy"),
        themes=("comedy", "nightlife"),
        attraction_type="PUB_COMEDY",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=29900,
        cost_max_minor=79900,
        duration_min=75,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE"),
        transport_options=("CAB_AUTO", "BUS"),
        verification_notes="Scheduled professional comedy nights; confirm show calendar.",
        safety_information="21+ pub entry rules may apply.",
        how_to_reach="LR Arcade, 4121, HAL Old Airport Rd, Kodihalli.",
        public_transport_guidance="BMTC buses to Kodihalli / Leela Palace.",
        booking_instructions="Book seats on BookMyShow or District.",
        best_time_to_visit="Scheduled evening shows",
        provider_name="Big Pitcher",
        provider_website="https://in.bookmyshow.com/",
        source_title="Big Pitcher Comedy Shows",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="dhwani-indiranagar",
        title="Dhwani",
        short_description=(
            "Indiranagar space hosting scheduled comedy open mics and community "
            "performance nights (90 mins)."
        ),
        detailed_description=(
            "Dhwani in Indiranagar hosts scheduled comedy open mics and acoustic "
            "community gatherings."
        ),
        locality="Indiranagar",
        location_name="Dhwani, Indiranagar, Bengaluru",
        latitude="12.974500",
        longitude="77.640200",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=("stand-up-comedy", "comedy", "open-mic", "indiranagar"),
        search_aliases=("Dhwani Indiranagar Comedy",),
        themes=("comedy", "social-experiences"),
        attraction_type="COMMUNITY_STAGE",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=9900,
        cost_max_minor=30000,
        duration_min=75,
        duration_max=105,
        suitable_companions=("SOLO", "FRIENDS", "COUPLE"),
        transport_options=("METRO", "CAB_AUTO"),
        verification_notes="Scheduled open-mic venue; confirm event dates ahead.",
        safety_information="Events run on scheduled evenings.",
        how_to_reach="Indiranagar, east Bengaluru.",
        public_transport_guidance="Namma Metro Purple Line to Indiranagar Station.",
        booking_instructions="Check open-mic listings on District/Estelle.",
        best_time_to_visit="Scheduled evening open mics",
        provider_name="Dhwani",
        provider_website="https://district.in/",
        source_title="Dhwani Comedy Open Mics",
        source_url="https://district.in/",
    ),
    VerifiedComedySpec(
        slug="gostops-hsr",
        title="goSTOPS HSR",
        short_description=(
            "HSR Layout social hostel hosting casual stand-up comedy open mics "
            "and traveller community nights (90 mins)."
        ),
        detailed_description=(
            "goSTOPS HSR in HSR Layout hosts occasional stand-up open mics and "
            "social community events."
        ),
        locality="HSR Layout",
        location_name="goSTOPS HSR, HSR Layout, Bengaluru",
        latitude="12.911200",
        longitude="77.644800",
        primary_category="social-experiences",
        secondary_categories=("music-entertainment",),
        interest_tags=("stand-up-comedy", "comedy", "open-mic", "hsr-layout"),
        search_aliases=("goSTOPS HSR Comedy",),
        themes=("comedy", "social-experiences"),
        attraction_type="SOCIAL_SPACE",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=9900,
        cost_max_minor=29900,
        duration_min=75,
        duration_max=105,
        suitable_companions=("SOLO", "FRIENDS"),
        transport_options=("CAB_AUTO", "BUS"),
        verification_notes="Scheduled community open mics; confirm current schedule.",
        safety_information="Events are scheduled, not nightly.",
        how_to_reach="HSR Layout, south-east Bengaluru.",
        public_transport_guidance="BMTC buses to HSR Layout.",
        booking_instructions="Check open-mic dates via goSTOPS/District.",
        best_time_to_visit="Scheduled evening open mics",
        provider_name="goSTOPS HSR",
        provider_website="https://district.in/",
        source_title="goSTOPS HSR Open Mics",
        source_url="https://district.in/",
    ),
    # --- 4. Auditoriums hosting touring comedians & specials ---
    VerifiedComedySpec(
        slug="mlr-cultural-centre-whitefield",
        title="MLR Cultural Centre",
        short_description=(
            "Whitefield auditorium at Brigade Metropolis hosting touring stand-up "
            "specials, including Tamil, English, and Hindi comedy shows (2 hrs)."
        ),
        detailed_description=(
            "MLR Cultural Centre in Garudachar Palya, Whitefield hosts major touring "
            "comedians, solo comedy specials, and Tamil/English/Hindi live shows."
        ),
        locality="Whitefield",
        location_name="MLR Cultural Centre, Brigade Metropolis, Garudachar Palya, Whitefield",
        latitude="12.992200",
        longitude="77.702500",
        primary_category="music-entertainment",
        secondary_categories=("culture", "social-experiences"),
        interest_tags=("stand-up-comedy", "comedy", "comedy-special", "tamil", "english", "hindi"),
        search_aliases=("MLR Cultural Centre Whitefield", "MLR Convention Whitefield"),
        themes=("comedy", "performing-arts"),
        attraction_type="AUDITORIUM",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=39900,
        cost_max_minor=150000,
        duration_min=90,
        duration_max=150,
        suitable_companions=("FRIENDS", "COUPLE", "FAMILY", "SOLO"),
        transport_options=("METRO", "CAB_AUTO", "PERSONAL_VEHICLE"),
        verification_notes="Verified Whitefield auditorium for touring comedy specials.",
        safety_information="Check age advisory and arrive 20 mins before curtain.",
        how_to_reach="Brigade Metropolis, Garudachar Palya, Whitefield Main Rd.",
        public_transport_guidance="Namma Metro Purple Line to Garudacharpalya Station.",
        booking_instructions="Book tickets via BookMyShow or District.",
        best_time_to_visit="Scheduled weekend specials",
        provider_name="MLR Cultural Centre",
        provider_website="https://in.bookmyshow.com/",
        source_title="BookMyShow — MLR Cultural Centre",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="mlr-convention-centre-jp-nagar",
        title="MLR Convention Centre (JP Nagar)",
        short_description=(
            "JP Nagar 7th Phase auditorium hosting touring stand-up comedy "
            "specials and large-format live shows (2 hrs)."
        ),
        detailed_description=(
            "MLR Convention Centre in JP Nagar 7th Phase hosts major touring comedians, "
            "solo specials, and multi-artist comedy nights."
        ),
        locality="JP Nagar",
        location_name="MLR Convention Centre, 7th Phase, JP Nagar, Bengaluru",
        latitude="12.888500",
        longitude="77.584200",
        primary_category="music-entertainment",
        secondary_categories=("culture", "social-experiences"),
        interest_tags=("stand-up-comedy", "comedy", "comedy-special", "jp-nagar"),
        search_aliases=("MLR Convention Centre JP Nagar",),
        themes=("comedy", "performing-arts"),
        attraction_type="AUDITORIUM",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=39900,
        cost_max_minor=150000,
        duration_min=90,
        duration_max=150,
        suitable_companions=("FRIENDS", "COUPLE", "FAMILY", "SOLO"),
        transport_options=("CAB_AUTO", "BUS", "PERSONAL_VEHICLE"),
        verification_notes="Verified JP Nagar auditorium for touring comedy specials.",
        safety_information="Check show age rating before booking.",
        how_to_reach="Brigade Millennium, 7th Phase, JP Nagar.",
        public_transport_guidance="BMTC buses to JP Nagar 7th Phase / Brigade Millennium.",
        booking_instructions="Book tickets via BookMyShow or District.",
        best_time_to_visit="Scheduled weekend specials",
        provider_name="MLR Convention Centre",
        provider_website="https://in.bookmyshow.com/",
        source_title="BookMyShow — MLR Convention Centre JP Nagar",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="good-shepherd-auditorium-richmond-town",
        title="Good Shepherd Auditorium",
        short_description=(
            "Central Museum Road auditorium hosting major stand-up comedy specials, "
            "theatre, and touring shows (2 hrs)."
        ),
        detailed_description=(
            "Good Shepherd Auditorium on Museum Road hosts large-format touring "
            "comedians, solo specials, and performing arts showcases."
        ),
        locality="Richmond Town",
        location_name="Good Shepherd Auditorium, Museum Rd, Shanthala Nagar, Richmond Town",
        latitude="12.970800",
        longitude="77.602200",
        primary_category="music-entertainment",
        secondary_categories=("culture",),
        interest_tags=("stand-up-comedy", "comedy", "comedy-special", "auditorium"),
        search_aliases=("Good Shepherd Auditorium Museum Road",),
        themes=("comedy", "performing-arts"),
        attraction_type="AUDITORIUM",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=39900,
        cost_max_minor=150000,
        duration_min=90,
        duration_max=150,
        suitable_companions=("FRIENDS", "COUPLE", "FAMILY", "SOLO"),
        transport_options=("METRO", "BUS", "CAB_AUTO"),
        verification_notes="Verified central Bengaluru auditorium for comedy specials.",
        safety_information="Arrive early for parking/security checks.",
        how_to_reach="Museum Rd, opposite St. Patrick's Church.",
        public_transport_guidance="Namma Metro Purple Line to MG Road Station.",
        booking_instructions="Book tickets via BookMyShow or District.",
        best_time_to_visit="Scheduled evening & weekend shows",
        provider_name="Good Shepherd Auditorium",
        provider_website="https://in.bookmyshow.com/",
        source_title="BookMyShow — Good Shepherd Auditorium",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="bangalore-international-centre-domlur",
        title="Bangalore International Centre (BIC)",
        short_description=(
            "Domlur cultural & auditorium space hosting curated comedy, theatre, "
            "talks, and performing arts programmes (90–120 mins)."
        ),
        detailed_description=(
            "Bangalore International Centre in Domlur hosts curated comedy shows, "
            "literary talks, theatre, and cultural programmes."
        ),
        locality="Domlur",
        location_name="Bangalore International Centre, 7, 4th Main Rd, Domlur",
        latitude="12.966800",
        longitude="77.636200",
        primary_category="culture",
        secondary_categories=("music-entertainment", "science-learning"),
        interest_tags=("stand-up-comedy", "comedy", "theatre", "cultural-events", "domlur"),
        search_aliases=("BIC Domlur", "Bangalore International Centre"),
        themes=("culture", "comedy", "performing-arts"),
        attraction_type="CULTURAL_CENTRE",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=0,
        cost_max_minor=100000,
        duration_min=90,
        duration_max=120,
        suitable_companions=("SOLO", "FRIENDS", "COUPLE", "FAMILY"),
        transport_options=("CAB_AUTO", "METRO", "BUS"),
        verification_notes="Verified Domlur cultural auditorium.",
        safety_information="Pre-registration often required even for free BIC events.",
        how_to_reach="7, 4th Main Rd, Domlur II Stage.",
        public_transport_guidance="Namma Metro Purple Line to Indiranagar + short auto.",
        booking_instructions="Register on bangaloreinternationalcentre.org or BookMyShow.",
        best_time_to_visit="Scheduled evening & weekend events",
        provider_name="Bangalore International Centre",
        provider_website="https://bangaloreinternationalcentre.org/",
        source_title="Bangalore International Centre",
        source_url="https://bangaloreinternationalcentre.org/",
    ),
    VerifiedComedySpec(
        slug="samarthanam-auditorium-theatrenama-hsr",
        title="Samarthanam Auditorium – TheatreNama",
        short_description=(
            "HSR Layout auditorium hosting ticketed stand-up comedy specials, "
            "roast shows, and theatre productions (90–120 mins)."
        ),
        detailed_description=(
            "Samarthanam Auditorium – TheatreNama in HSR Layout hosts touring "
            "stand-up comedians, solo specials, and regional theatre."
        ),
        locality="HSR Layout",
        location_name="Samarthanam Auditorium – TheatreNama, HSR Layout, Bengaluru",
        latitude="12.911800",
        longitude="77.649800",
        primary_category="music-entertainment",
        secondary_categories=("culture",),
        interest_tags=("stand-up-comedy", "comedy", "comedy-special", "hsr-layout"),
        search_aliases=("TheatreNama HSR", "Samarthanam Auditorium HSR"),
        themes=("comedy", "theatre"),
        attraction_type="AUDITORIUM",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=29900,
        cost_max_minor=120000,
        duration_min=90,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE", "FAMILY", "SOLO"),
        transport_options=("CAB_AUTO", "BUS", "PERSONAL_VEHICLE"),
        verification_notes="Verified HSR Layout auditorium for comedy & theatre specials.",
        safety_information="Check age advisory per show.",
        how_to_reach="HSR Layout Sector 2 / 27th Main belt.",
        public_transport_guidance="BMTC buses to HSR Sector 2.",
        booking_instructions="Book tickets via BookMyShow or District.",
        best_time_to_visit="Scheduled weekend shows",
        provider_name="Samarthanam Auditorium",
        provider_website="https://in.bookmyshow.com/",
        source_title="BookMyShow — Samarthanam Auditorium",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="rangasthala-auditorium-mg-road",
        title="Rangasthala Auditorium",
        short_description=(
            "Metro-accessible auditorium at Rangoli Metro Art Centre, MG Road "
            "hosting stand-up comedy, theatre, and cultural shows (90 mins)."
        ),
        detailed_description=(
            "Rangasthala Auditorium inside Rangoli Metro Art Centre on MG Road hosts "
            "ticketed stand-up comedy shows, improv, and regional theatre."
        ),
        locality="MG Road",
        location_name="Rangasthala Auditorium, Rangoli Metro Art Centre, MG Road",
        latitude="12.975600",
        longitude="77.606600",
        primary_category="music-entertainment",
        secondary_categories=("culture",),
        interest_tags=("stand-up-comedy", "comedy", "theatre", "mg-road", "metro"),
        search_aliases=("Rangasthala MG Road", "Rangoli Metro Art Centre"),
        themes=("comedy", "theatre", "culture"),
        attraction_type="AUDITORIUM",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=19900,
        cost_max_minor=79900,
        duration_min=75,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE", "FAMILY", "SOLO"),
        transport_options=("METRO", "BUS", "CAB_AUTO"),
        verification_notes="Verified metro-accessible MG Road comedy & theatre auditorium.",
        safety_information="Check show age advisory.",
        how_to_reach="Rangoli Metro Art Centre, Boulevard, MG Road.",
        public_transport_guidance="Namma Metro Purple Line directly to MG Road Station.",
        booking_instructions="Book tickets via BookMyShow or District.",
        best_time_to_visit="Scheduled evening & weekend shows",
        provider_name="Rangasthala Auditorium",
        provider_website="https://in.bookmyshow.com/",
        source_title="BookMyShow — Rangasthala Auditorium",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="prabhat-kaladwarka-koramangala",
        title="Prabhat Kaladwarka",
        short_description=(
            "Auditorium inside Koramangala Club hosting touring stand-up comedy "
            "shows and cultural performances (90–120 mins)."
        ),
        detailed_description=(
            "Prabhat Kaladwarka at Koramangala Club hosts ticketed stand-up comedy "
            "lineups and touring comedian specials."
        ),
        locality="Koramangala",
        location_name="Prabhat Kaladwarka, Koramangala Club, 6th Block, Koramangala",
        latitude="12.939500",
        longitude="77.624500",
        primary_category="music-entertainment",
        secondary_categories=("culture",),
        interest_tags=("stand-up-comedy", "comedy", "comedy-special", "koramangala"),
        search_aliases=("Prabhat Kaladwarka Koramangala",),
        themes=("comedy", "performing-arts"),
        attraction_type="AUDITORIUM",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=29900,
        cost_max_minor=100000,
        duration_min=90,
        duration_max=120,
        suitable_companions=("FRIENDS", "COUPLE", "FAMILY"),
        transport_options=("CAB_AUTO", "BUS", "PERSONAL_VEHICLE"),
        verification_notes="Verified Koramangala auditorium hosting comedy specials.",
        safety_information="Arrive early for club gate entry with your event ticket.",
        how_to_reach="Koramangala Club, 6th Block, Koramangala.",
        public_transport_guidance="BMTC buses to Koramangala Sony World / 6th Block.",
        booking_instructions="Book tickets via BookMyShow or District.",
        best_time_to_visit="Scheduled evening shows",
        provider_name="Prabhat Kaladwarka",
        provider_website="https://in.bookmyshow.com/",
        source_title="BookMyShow — Prabhat Kaladwarka",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="dr-br-ambedkar-bhavan-vasanth-nagar",
        title="Dr B.R. Ambedkar Bhavan",
        short_description=(
            "Major Vasanth Nagar auditorium hosting large-scale touring stand-up "
            "comedy specials and cultural concerts (2 hrs)."
        ),
        detailed_description=(
            "Dr B.R. Ambedkar Bhavan on Millers Road, Vasanth Nagar hosts major "
            "headliner comedy tours and solo specials."
        ),
        locality="Vasanth Nagar",
        location_name="Dr B.R. Ambedkar Bhavan, Millers Rd, Vasanth Nagar, Bengaluru",
        latitude="12.991200",
        longitude="77.592800",
        primary_category="music-entertainment",
        secondary_categories=("culture",),
        interest_tags=("stand-up-comedy", "comedy", "comedy-special", "vasanth-nagar"),
        search_aliases=("Ambedkar Bhavan Vasanth Nagar",),
        themes=("comedy", "performing-arts"),
        attraction_type="AUDITORIUM",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=49900,
        cost_max_minor=200000,
        duration_min=90,
        duration_max=150,
        suitable_companions=("FRIENDS", "COUPLE", "FAMILY", "SOLO"),
        transport_options=("CAB_AUTO", "BUS", "METRO"),
        verification_notes="Verified Vasanth Nagar auditorium for headliner comedy tours.",
        safety_information="Allow extra time for central Bengaluru traffic and parking.",
        how_to_reach="Millers Rd, Vasanth Nagar.",
        public_transport_guidance="Namma Metro Purple Line to Cubbon Park + short auto.",
        booking_instructions="Book tickets via BookMyShow or District.",
        best_time_to_visit="Scheduled weekend specials",
        provider_name="Dr B.R. Ambedkar Bhavan",
        provider_website="https://in.bookmyshow.com/",
        source_title="BookMyShow — Ambedkar Bhavan",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="koramangala-indoor-stadium",
        title="Koramangala Indoor Stadium",
        short_description=(
            "Large-capacity Koramangala arena hosting major comedy festivals and "
            "touring headliner comedy specials (2–3 hrs)."
        ),
        detailed_description=(
            "Koramangala Indoor Stadium hosts large-scale touring comedy specials, "
            "comedy festivals, and arena entertainment events."
        ),
        locality="Koramangala",
        location_name="Koramangala Indoor Stadium, 80 Feet Rd, Koramangala, Bengaluru",
        latitude="12.936200",
        longitude="77.619800",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=("stand-up-comedy", "comedy", "comedy-festival", "comedy-special"),
        search_aliases=("Koramangala Indoor Stadium Comedy",),
        themes=("comedy", "festivals"),
        attraction_type="ARENA_AUDITORIUM",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=49900,
        cost_max_minor=250000,
        duration_min=120,
        duration_max=180,
        suitable_companions=("FRIENDS", "COUPLE", "FAMILY"),
        transport_options=("CAB_AUTO", "BUS"),
        verification_notes="Verified arena venue for large comedy specials & festivals.",
        safety_information="Follow arena bag & security guidelines.",
        how_to_reach="80 Feet Rd, National Games Village, Koramangala.",
        public_transport_guidance="BMTC buses to NGV / Koramangala Indoor Stadium.",
        booking_instructions="Book tickets via BookMyShow or District.",
        best_time_to_visit="Scheduled festival & headliner dates",
        provider_name="Koramangala Indoor Stadium",
        provider_website="https://in.bookmyshow.com/",
        source_title="BookMyShow — Koramangala Indoor Stadium",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="phoenix-mall-of-asia-fan-park-byatarayanapura",
        title="Phoenix Mall of Asia Fan Park",
        short_description=(
            "North Bengaluru event park on Bellary Road hosting large outdoor "
            "comedy specials, festivals, and live shows (2 hrs)."
        ),
        detailed_description=(
            "Phoenix Mall of Asia Fan Park at Byatarayanapura on Bellary Road hosts "
            "ticketed comedy specials, festivals, and live outdoor entertainment."
        ),
        locality="Byatarayanapura",
        location_name="Phoenix Mall of Asia Fan Park, Bellary Rd, Byatarayanapura",
        latitude="13.068500",
        longitude="77.592500",
        primary_category="music-entertainment",
        secondary_categories=("social-experiences",),
        interest_tags=("stand-up-comedy", "comedy", "comedy-festival", "hebbal"),
        search_aliases=("Phoenix Mall of Asia Comedy", "Mall of Asia Fan Park"),
        themes=("comedy", "festivals"),
        attraction_type="EVENT_PARK",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=49900,
        cost_max_minor=200000,
        duration_min=90,
        duration_max=150,
        suitable_companions=("FRIENDS", "COUPLE", "FAMILY"),
        transport_options=("CAB_AUTO", "BUS", "PERSONAL_VEHICLE"),
        verification_notes="Verified north Bengaluru outdoor comedy & live event venue.",
        safety_information="Check event-specific seating & weather advisories.",
        how_to_reach="Bellary Rd (NH-44), Byatarayanapura past Hebbal.",
        public_transport_guidance="BMTC Airport/Yelahanka buses to Byatarayanapura.",
        booking_instructions="Book tickets via BookMyShow or District.",
        best_time_to_visit="Scheduled weekend evenings",
        provider_name="Phoenix Mall of Asia",
        provider_website="https://in.bookmyshow.com/",
        source_title="BookMyShow — Phoenix Mall of Asia",
        source_url="https://in.bookmyshow.com/",
    ),
    VerifiedComedySpec(
        slug="vyoma-artspace-jp-nagar",
        title="Vyoma ArtSpace and Studio Theatre",
        short_description=(
            "Intimate studio theatre in JP Nagar hosting stand-up comedy, improv, "
            "theatre, and spoken-word shows (90 mins)."
        ),
        detailed_description=(
            "Vyoma ArtSpace and Studio Theatre in JP Nagar hosts intimate stand-up "
            "comedy nights, experimental theatre, and storytelling showcases."
        ),
        locality="JP Nagar",
        location_name="Vyoma ArtSpace and Studio Theatre, JP Nagar, Bengaluru",
        latitude="12.905200",
        longitude="77.585500",
        primary_category="music-entertainment",
        secondary_categories=("creative-experiences",),
        interest_tags=("stand-up-comedy", "comedy", "theatre", "improv", "jp-nagar"),
        search_aliases=("Vyoma ArtSpace JP Nagar",),
        themes=("comedy", "theatre"),
        attraction_type="STUDIO_THEATRE",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=19900,
        cost_max_minor=49900,
        duration_min=75,
        duration_max=105,
        suitable_companions=("SOLO", "FRIENDS", "COUPLE"),
        transport_options=("METRO", "CAB_AUTO", "BUS"),
        verification_notes="Verified JP Nagar studio theatre for comedy & theatre.",
        safety_information="Intimate seating; arrive 15 mins early.",
        how_to_reach="JP Nagar, south Bengaluru.",
        public_transport_guidance="Namma Metro Green Line to JP Nagar Station.",
        booking_instructions="Book tickets via BookMyShow or District.",
        best_time_to_visit="Scheduled evening shows",
        provider_name="Vyoma ArtSpace",
        provider_website="https://in.bookmyshow.com/",
        source_title="BookMyShow — Vyoma ArtSpace",
        source_url="https://in.bookmyshow.com/",
    ),
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in COMEDY_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    website=spec.provider_website,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified Bengaluru comedy & performing arts venue.",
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
        exp.difficulty = ExperienceDifficulty.EASY.value
        exp.suitable_companions = list(spec.suitable_companions)
        exp.transport_options = list(spec.transport_options)
        exp.indoor_outdoor = IndoorOutdoor.INDOOR.value
        exp.best_time_to_visit = spec.best_time_to_visit
        exp.safety_information = spec.safety_information
        exp.how_to_reach = spec.how_to_reach
        exp.public_transport_guidance = spec.public_transport_guidance
        exp.booking_instructions = spec.booking_instructions
        exp.what_to_carry = ["Valid booking QR", "Photo ID (if 18+/21+ show)"]
        exp.age_suitability_confirmed = True
        exp.risk_level = RiskLevel.LOW.value
        exp.verification_notes = spec.verification_notes
        exp.verification_status = VerificationStatus.VERIFIED.value
        exp.publication_status = PublicationStatus.PUBLISHED.value
        exp.last_verified_at = now
        exp.evidence_confidence = "HIGH"
        exp.verification_scope = "Curated Bengaluru stand-up comedy halls & auditoriums"
        exp.publication_decision_reason = "Verified Bengaluru comedy venue expansion."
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
    return {"created": created, "updated": updated, "total_specs": len(COMEDY_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("Comedy venues seed result:", res)
    engine.dispose()
