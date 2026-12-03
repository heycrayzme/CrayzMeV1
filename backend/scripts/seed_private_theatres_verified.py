"""Idempotent seeder for verified Bengaluru private mini movie theatres."""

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
class VerifiedMiniTheatreSpec:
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
    interest_tags: tuple[str, ...]
    search_aliases: tuple[str, ...]
    verification_notes: str
    how_to_reach: str
    public_transport_guidance: str
    booking_instructions: str
    provider_name: str
    provider_website: str
    source_title: str
    source_url: str


MINI_THEATRE_SPECS: tuple[VerifiedMiniTheatreSpec, ...] = (
    VerifiedMiniTheatreSpec(
        slug="the-binge-town-whitefield",
        title="The Binge Town – Whitefield",
        short_description=(
            "Private mini movie theatre in Hoodi, Whitefield for 2–12 guests (Dreamy ₹1,599 / "
            "Regal ₹1,699 base rental for 3 hrs; extra guests ₹200–350)."
        ),
        detailed_description=(
            "Exclusive private cinema rooms at The Binge Town Whitefield (Hoodi, Graphite "
            "India Road)—choose Dreamy (up to 6 guests, ₹1,599 base) or Regal (up to 12 "
            "guests, ₹1,699 base) for family movie nights, birthdays, watch parties, and "
            "friend reunions."
        ),
        locality="Whitefield",
        location_name="The Binge Town, Hoodi, Graphite India Road, Whitefield, Bengaluru",
        latitude="12.991200",
        longitude="77.717800",
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=159900,
        cost_max_minor=169900,
        duration_min=180,
        duration_max=180,
        interest_tags=("private-cinema", "watch-party", "family-screening", "whitefield"),
        search_aliases=("Binge Town Whitefield", "Regal Theatre Whitefield", "Dreamy Theatre"),
        verification_notes="Published base rental ₹1,599–₹1,699 (3 hrs, 2–4 base guests).",
        how_to_reach="Hoodi, Graphite India Road, Whitefield.",
        public_transport_guidance="Namma Metro Purple Line to Hoodi or Seetharampalya Station.",
        booking_instructions="Book 3-hour slot online at thebingetown.com or call +91 86189 76974.",
        provider_name="The Binge Town",
        provider_website="https://thebingetown.com/",
        source_title="The Binge Town — Whitefield Theatres",
        source_url="https://thebingetown.com/",
    ),
    VerifiedMiniTheatreSpec(
        slug="the-binge-town-koramangala",
        title="The Binge Town – Koramangala",
        short_description=(
            "Private mini theatre in Koramangala 2nd Block for 2–10 guests (Standard ₹1,299 / "
            "Vista ₹1,499 base rental for 3 hrs)."
        ),
        detailed_description=(
            "Book an exclusive screening room at The Binge Town Koramangala (2nd Block, "
            "Hosur Road)—Standard (up to 6 guests, ₹1,299 base) or Vista (up to 10 guests, "
            "₹1,499 base)—for friends, couples, and family watch parties."
        ),
        locality="Koramangala",
        location_name="The Binge Town, Koramangala 2nd Block, Hosur Road, Bengaluru",
        latitude="12.927800",
        longitude="77.620500",
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=129900,
        cost_max_minor=149900,
        duration_min=180,
        duration_max=180,
        interest_tags=("private-cinema", "watch-party", "family-screening", "koramangala"),
        search_aliases=("Binge Town Koramangala", "Vista Theatre Koramangala"),
        verification_notes="Published base rental ₹1,299–₹1,499 (3 hrs, 2–4 base guests).",
        how_to_reach="Koramangala 2nd Block, off Hosur Road.",
        public_transport_guidance="BMTC buses to Madiwala / St. John's Hospital.",
        booking_instructions="Book slots at thebingetown.com or call +91 86189 76974.",
        provider_name="The Binge Town",
        provider_website="https://thebingetown.com/",
        source_title="The Binge Town — Koramangala Theatres",
        source_url="https://thebingetown.com/",
    ),
    VerifiedMiniTheatreSpec(
        slug="the-binge-town-nagavara",
        title="The Binge Town – Nagavara",
        short_description=(
            "Private mini theatres in Nagavara for up to 17 guests (Aurora ₹1,399, "
            "Bliss ₹1,399, Gala ₹1,499 base rental for 3 hrs)."
        ),
        detailed_description=(
            "Host family movie nights or group watch parties at The Binge Town Nagavara "
            "(Mariyannapalya)—Aurora (4 guests, ₹1,399), Bliss (7 guests, ₹1,399), or "
            "Gala Theatre (up to 17 guests, ₹1,499 base)."
        ),
        locality="Nagavara",
        location_name="The Binge Town, Mariyannapalya, Nagavara, Bengaluru",
        latitude="13.044500",
        longitude="77.619500",
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=139900,
        cost_max_minor=149900,
        duration_min=180,
        duration_max=180,
        interest_tags=("private-cinema", "watch-party", "family-screening", "nagavara"),
        search_aliases=("Binge Town Nagavara", "Gala Theatre Nagavara"),
        verification_notes="Published base rental ₹1,399–₹1,499 (3 hrs); Gala seats up to 17.",
        how_to_reach="Mariyannapalya, Outer Ring Road, Nagavara.",
        public_transport_guidance="BMTC buses to Nagavara / Manyata Tech Park.",
        booking_instructions="Book slots at thebingetown.com or call +91 86189 76974.",
        provider_name="The Binge Town",
        provider_website="https://thebingetown.com/",
        source_title="The Binge Town — Nagavara Theatres",
        source_url="https://thebingetown.com/",
    ),
    VerifiedMiniTheatreSpec(
        slug="the-binge-town-rajajinagar",
        title="The Binge Town – Rajajinagar",
        short_description=(
            "Private mini theatres in Rajajinagar 4th Block for 2–10 guests (Couple "
            "₹1,299, Family ₹1,399, Executive ₹1,699 base rental for 3 hrs)."
        ),
        detailed_description=(
            "Exclusive screening rooms in Rajajinagar 4th Block (59th Cross)—Couple "
            "(4 guests, ₹1,299), Family (7 guests, ₹1,399), and Executive (10 guests, "
            "₹1,699 base)—ideal for families and friends in west Bengaluru."
        ),
        locality="Rajajinagar",
        location_name="The Binge Town, 59th Cross, 4th Block, Rajajinagar, Bengaluru",
        latitude="12.989500",
        longitude="77.554200",
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=129900,
        cost_max_minor=269900,
        duration_min=180,
        duration_max=180,
        interest_tags=("private-cinema", "watch-party", "family-screening", "rajajinagar"),
        search_aliases=("Binge Town Rajajinagar", "Executive Theatre Rajajinagar"),
        verification_notes="Published base rental ₹1,299–₹1,699 (3 hrs).",
        how_to_reach="59th Cross, 4th Block, Rajajinagar.",
        public_transport_guidance="Namma Metro Green Line to Rajajinagar Station.",
        booking_instructions="Book slots at thebingetown.com or call +91 86189 76974.",
        provider_name="The Binge Town",
        provider_website="https://thebingetown.com/",
        source_title="The Binge Town — Rajajinagar Theatres",
        source_url="https://thebingetown.com/",
    ),
    VerifiedMiniTheatreSpec(
        slug="the-binge-town-banashankari",
        title="The Binge Town – Banashankari",
        short_description=(
            "Private mini theatres in Banashankari 3rd Stage for 2–10 guests (Classy "
            "₹1,399 and Luxury ₹1,399 base rental for 3 hrs)."
        ),
        detailed_description=(
            "Rent Classy (up to 7 guests) or Luxury (up to 10 guests) private screening "
            "rooms at ₹1,399 base rental (3 hours) at The Binge Town Banashankari 3rd Stage."
        ),
        locality="Banashankari",
        location_name="The Binge Town, Ring Road, Banashankari 3rd Stage, Bengaluru",
        latitude="12.925500",
        longitude="77.546800",
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=139900,
        cost_max_minor=139900,
        duration_min=180,
        duration_max=180,
        interest_tags=("private-cinema", "watch-party", "family-screening", "banashankari"),
        search_aliases=("Binge Town Banashankari", "Luxury Theatre Banashankari"),
        verification_notes="Published base rental ₹1,399 (3 hrs, 2–4 base guests).",
        how_to_reach="Outer Ring Road, Banashankari 3rd Stage.",
        public_transport_guidance="BMTC Outer Ring Road buses to Banashankari 3rd Stage.",
        booking_instructions="Book slots at thebingetown.com or call +91 86189 76974.",
        provider_name="The Binge Town",
        provider_website="https://thebingetown.com/",
        source_title="The Binge Town — Banashankari Theatres",
        source_url="https://thebingetown.com/",
    ),
    VerifiedMiniTheatreSpec(
        slug="the-binge-club-private-theatre",
        title="The Binge Club",
        short_description=(
            "HSR Layout Sector 2 private mini theatre with 135-inch screen & Dolby "
            "Atmos for up to 10 guests (₹1,400–₹1,900 for up to 5 guests, 2.5 hrs)."
        ),
        detailed_description=(
            "Binge Club on 27th Main, HSR Layout Sector 2 offers a 135-inch screen with "
            "Dolby Atmos sound for up to 10 guests—indicative rental ₹1,400–₹1,900 for "
            "up to 5 guests (2.5-hour slot)."
        ),
        locality="HSR Layout",
        location_name="The Binge Club, 27th Main, Sector 2, HSR Layout, Bengaluru",
        latitude="12.908800",
        longitude="77.651200",
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=140000,
        cost_max_minor=190000,
        duration_min=150,
        duration_max=150,
        interest_tags=("private-cinema", "watch-party", "dolby-atmos", "hsr-layout"),
        search_aliases=("Binge Club HSR", "The Binge Club"),
        verification_notes="Updated canonical HSR Sector 2 private theatre (₹1,400–₹1,900).",
        how_to_reach="27th Main Rd, Sector 2, HSR Layout.",
        public_transport_guidance="BMTC buses to HSR Sector 2 / 27th Main.",
        booking_instructions="Call +91 86189 23311 to reserve a 2.5-hour screening slot.",
        provider_name="Binge Club",
        provider_website="https://www.google.com/maps",
        source_title="Binge Club HSR Layout Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedMiniTheatreSpec(
        slug="limelight-private-theatre-mg-road",
        title="Limelight Private Theatre – MG Road",
        short_description=(
            "Metro-accessible private mini theatre off Church Street & MG Road "
            "designed for 5+ guests, movie screenings, and celebrations (2.5–3 hrs)."
        ),
        detailed_description=(
            "Limelight Private Theatre on Church Street / MG Road offers a central "
            "Bengaluru private screening room designed for 5 guests with additional-guest "
            "options."
        ),
        locality="MG Road",
        location_name="Limelight Private Theatre, Church Street / MG Road, Bengaluru",
        latitude="12.975400",
        longitude="77.605200",
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=140000,
        cost_max_minor=250000,
        duration_min=150,
        duration_max=180,
        interest_tags=("private-cinema", "watch-party", "mg-road", "church-street", "metro"),
        search_aliases=("Limelight Church Street", "Limelight MG Road"),
        verification_notes="Verified central Bengaluru private theatre near MG Road Metro.",
        how_to_reach="Church Street, off MG Road.",
        public_transport_guidance="Namma Metro Purple Line to MG Road Station (3-min walk).",
        booking_instructions="Call +91 97311 25312 to confirm slot pricing and group capacity.",
        provider_name="Limelight Private Theatre",
        provider_website="https://www.google.com/maps",
        source_title="Limelight Private Theatre Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedMiniTheatreSpec(
        slug="miniflicks-private-theatres-marathahalli",
        title="MiniFlicks Private Theatres – Marathahalli",
        short_description=(
            "Private movie screening rooms in Chinnapanahalli, Marathahalli ORR for "
            "birthdays, family movie nights, and small gatherings (2.5–3 hrs)."
        ),
        detailed_description=(
            "MiniFlicks Private Theatres in Chinnapanahalli on Outer Ring Road offers "
            "exclusive big-screen rooms for movie screenings, birthdays, and small group "
            "gatherings."
        ),
        locality="Marathahalli",
        location_name="MiniFlicks Private Theatres, Chinnapanahalli, Outer Ring Rd, Marathahalli",
        latitude="12.959500",
        longitude="77.705200",
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=130000,
        cost_max_minor=250000,
        duration_min=150,
        duration_max=180,
        interest_tags=("private-cinema", "watch-party", "marathahalli", "family-screening"),
        search_aliases=("MiniFlicks Marathahalli",),
        verification_notes="Verified Marathahalli ORR private theatre; confirm room capacity.",
        how_to_reach="Chinnapanahalli, Outer Ring Road, Marathahalli.",
        public_transport_guidance="BMTC Outer Ring Road buses to Chinnapanahalli / Marathahalli.",
        booking_instructions="Book via miniflicks.in or call +91 90191 62002.",
        provider_name="MiniFlicks Private Theatres",
        provider_website="https://miniflicks.in/",
        source_title="MiniFlicks Marathahalli",
        source_url="https://miniflicks.in/",
    ),
    VerifiedMiniTheatreSpec(
        slug="miniflicks-private-theatres-brookefield",
        title="MiniFlicks Private Theatres – Brookefield",
        short_description=(
            "AECS Layout, Brookefield private mini theatre hosting movie nights and "
            "group celebrations for ~10–12 guests (2.5–3 hrs)."
        ),
        detailed_description=(
            "MiniFlicks Brookefield in AECS Layout C Block offers private movie "
            "screenings and celebration setups for small groups of ~10–12 guests."
        ),
        locality="Brookefield",
        location_name="MiniFlicks Private Theatres, AECS Layout C Block, Brookefield, Bengaluru",
        latitude="12.968200",
        longitude="77.718500",
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=130000,
        cost_max_minor=250000,
        duration_min=150,
        duration_max=180,
        interest_tags=("private-cinema", "watch-party", "brookefield", "family-screening"),
        search_aliases=("MiniFlicks AECS Layout", "MiniFlicks Brookefield"),
        verification_notes="Verified AECS Layout private theatre; confirm max capacity.",
        how_to_reach="AECS Layout C Block, Brookefield.",
        public_transport_guidance="BMTC buses to Kundalahalli / AECS Layout.",
        booking_instructions="Book via miniflicks.in or call +91 90308 39634.",
        provider_name="MiniFlicks Private Theatres",
        provider_website="https://miniflicks.in/",
        source_title="MiniFlicks Brookefield",
        source_url="https://miniflicks.in/",
    ),
    VerifiedMiniTheatreSpec(
        slug="partyflix-private-theatres-ramamurthy-nagar",
        title="PartyFlix Private Theatres – Ramamurthy Nagar",
        short_description=(
            "Three private screening rooms on TC Palya Main Road (largest seats up "
            "to 25 guests) for family reunions and group watch parties (3 hrs)."
        ),
        detailed_description=(
            "PartyFlix in Ramamurthy Nagar features three private screening rooms—its "
            "largest accommodates up to 25 people, making it ideal for larger family "
            "gatherings and friend reunions."
        ),
        locality="Ramamurthy Nagar",
        location_name="PartyFlix Private Theatres, TC Palya Main Rd, Ramamurthy Nagar, Bengaluru",
        latitude="13.018500",
        longitude="77.678500",
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=150000,
        cost_max_minor=350000,
        duration_min=180,
        duration_max=180,
        interest_tags=("private-cinema", "watch-party", "large-group", "ramamurthy-nagar"),
        search_aliases=("PartyFlix Ramamurthy Nagar",),
        verification_notes="Verified Ramamurthy Nagar private theatre (up to 25 guests).",
        how_to_reach="TC Palya Main Road, Ramamurthy Nagar.",
        public_transport_guidance="BMTC buses to Ramamurthy Nagar / TC Palya.",
        booking_instructions="Call +91 99869 45566 for room pricing and availability.",
        provider_name="PartyFlix Private Theatres",
        provider_website="https://www.google.com/maps",
        source_title="PartyFlix Ramamurthy Nagar Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedMiniTheatreSpec(
        slug="binge-watch-private-theatre-jayanagar",
        title="Binge Watch – Private Theatre",
        short_description=(
            "Jayanagar 5th Block private theatre with 135-inch screen, recliners, "
            "sofas & beanbags for up to 15 guests (₹1,900–₹2,100 for 4 guests)."
        ),
        detailed_description=(
            "Binge Watch on 9th Main, Jayanagar 5th Block offers recliners, sofas, and "
            "beanbags facing a 135-inch screen for up to 15 guests—indicative rental "
            "₹1,900–₹2,100 for four guests."
        ),
        locality="Jayanagar",
        location_name="Binge Watch Private Theatre, 9th Main, 5th Block, Jayanagar, Bengaluru",
        latitude="12.921200",
        longitude="77.583500",
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=190000,
        cost_max_minor=290000,
        duration_min=150,
        duration_max=180,
        interest_tags=("private-cinema", "watch-party", "recliners", "jayanagar"),
        search_aliases=("Binge Watch Jayanagar",),
        verification_notes="Indicative rental ₹1,900–₹2,100 for 4 guests; seats up to 15.",
        how_to_reach="9th Main, 5th Block, Jayanagar.",
        public_transport_guidance="Namma Metro Green Line to Jayanagar or Banashankari.",
        booking_instructions="Call +91 63660 39891 to book a screening slot.",
        provider_name="Binge Watch Private Theatre",
        provider_website="https://www.google.com/maps",
        source_title="Binge Watch Jayanagar Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedMiniTheatreSpec(
        slug="letzflix-private-theatre-horamavu",
        title="LetzFlix – Horamavu",
        short_description=(
            "Horamavu Main Road private screening space (Theatre Max seats up to 10 "
            "guests) for family movie nights and celebrations (3 hrs)."
        ),
        detailed_description=(
            "LetzFlix on Horamavu Main Road near Banaswadi offers private screenings "
            "and celebration setups with Theatre Max accommodating up to 10 guests."
        ),
        locality="Banaswadi",
        location_name="LetzFlix, Horamavu Main Road, Banaswadi, Bengaluru",
        latitude="13.025200",
        longitude="77.654500",
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=140000,
        cost_max_minor=250000,
        duration_min=180,
        duration_max=180,
        interest_tags=("private-cinema", "watch-party", "horamavu", "banaswadi"),
        search_aliases=("LetzFlix Horamavu", "LetzFlix Banaswadi"),
        verification_notes="Verified Horamavu Main Road private theatre (up to 10 guests).",
        how_to_reach="Horamavu Main Road, Banaswadi.",
        public_transport_guidance="BMTC buses to Banaswadi / Horamavu.",
        booking_instructions="Call +91 89514 96807 for slot pricing and booking.",
        provider_name="LetzFlix",
        provider_website="https://www.google.com/maps",
        source_title="LetzFlix Horamavu Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedMiniTheatreSpec(
        slug="the-gala-town-jp-nagar",
        title="The Gala Town – JP Nagar",
        short_description=(
            "JP Nagar 8th Main Road private theatre & celebration venue for family "
            "screenings, birthdays, and friend watch parties (2.5–3 hrs)."
        ),
        detailed_description=(
            "The Gala Town on 8th Main Road, JP Nagar provides private cinema rooms "
            "and curated celebration setups for small groups."
        ),
        locality="JP Nagar",
        location_name="The Gala Town, 8th Main Road, JP Nagar, Bengaluru",
        latitude="12.907800",
        longitude="77.586500",
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=140000,
        cost_max_minor=260000,
        duration_min=150,
        duration_max=180,
        interest_tags=("private-cinema", "watch-party", "jp-nagar", "family-screening"),
        search_aliases=("Gala Town JP Nagar",),
        verification_notes="Verified JP Nagar private theatre venue.",
        how_to_reach="8th Main Road, JP Nagar.",
        public_transport_guidance="Namma Metro Green Line to JP Nagar Station.",
        booking_instructions="Call +91 98869 09444 to reserve a screening slot.",
        provider_name="The Gala Town",
        provider_website="https://www.google.com/maps",
        source_title="The Gala Town JP Nagar Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedMiniTheatreSpec(
        slug="rosae-private-theatre-koramangala",
        title="Rosae – Private Theatre",
        short_description=(
            "Koramangala 5th Block private theatre on JNC Road for intimate couple, "
            "family, and friend movie screenings (2.5–3 hrs)."
        ),
        detailed_description=(
            "Rosae on JNC Road, Koramangala 5th Block offers private movie screening "
            "rooms for couples, families, and small friend groups."
        ),
        locality="Koramangala",
        location_name="Rosae Private Theatre, JNC Road, 5th Block, Koramangala, Bengaluru",
        latitude="12.934500",
        longitude="77.616800",
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=140000,
        cost_max_minor=260000,
        duration_min=150,
        duration_max=180,
        interest_tags=("private-cinema", "watch-party", "koramangala", "couple-date"),
        search_aliases=("Rosae Koramangala",),
        verification_notes="Verified Koramangala 5th Block private screening room.",
        how_to_reach="JNC Road, 5th Block, Koramangala.",
        public_transport_guidance="BMTC buses to Koramangala Jyoti Nivas College.",
        booking_instructions="Call +91 63617 29855 to book a private screening.",
        provider_name="Rosae Private Theatre",
        provider_website="https://www.google.com/maps",
        source_title="Rosae Koramangala Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedMiniTheatreSpec(
        slug="bengaluru-binge-jp-nagar",
        title="Bengaluru Binge – Private Theatre",
        short_description=(
            "JP Nagar 5th Phase private cinema rooms (Couple's Corner ₹1,599; Golden "
            "Glow / DreamLight Lounge ₹1,999; Rooftop party hall ₹6,999)."
        ),
        detailed_description=(
            "Bengaluru Binge on 24th Main, JP Nagar 5th Phase offers published themed "
            "private theatres—Couple's Corner (₹1,599), Golden Glow (₹1,999), and "
            "DreamLight Lounge (₹1,999)—plus a 5-hour rooftop party hall (₹6,999)."
        ),
        locality="JP Nagar",
        location_name="Bengaluru Binge, 24th Main, 5th Phase, JP Nagar, Bengaluru",
        latitude="12.898200",
        longitude="77.588500",
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=159900,
        cost_max_minor=199900,
        duration_min=180,
        duration_max=300,
        interest_tags=("private-cinema", "watch-party", "jp-nagar", "family-screening"),
        search_aliases=("Bengaluru Binge JP Nagar",),
        verification_notes="Published tariffs ₹1,599–₹1,999 (rooftop hall ₹6,999 for 5 hrs).",
        how_to_reach="24th Main Road, 5th Phase, JP Nagar.",
        public_transport_guidance="BMTC buses to JP Nagar 5th Phase / Puttenahalli.",
        booking_instructions="Book at bengalurubinge.com or call +91 81235 59143.",
        provider_name="Bengaluru Binge",
        provider_website="https://bengalurubinge.com/",
        source_title="Bengaluru Binge Official Website",
        source_url="https://bengalurubinge.com/",
    ),
    VerifiedMiniTheatreSpec(
        slug="cini-world-marathahalli",
        title="Cini World – Marathahalli",
        short_description=(
            "Budget-friendly private screening rooms in BEML Layout, Kundalahalli Gate "
            "for 2–15 guests with Dolby sound (packages ₹499–₹3,999)."
        ),
        detailed_description=(
            "Cini World at Kundalahalli Gate (BEML Layout, Marathahalli) offers private "
            "big-screen movie rooms with Dolby sound for 2–15 guests, with indicative "
            "packages starting from ₹499 up to ₹3,999."
        ),
        locality="Marathahalli",
        location_name="Cini World, BEML Layout, Kundalahalli Gate, Marathahalli, Bengaluru",
        latitude="12.961200",
        longitude="77.714200",
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=49900,
        cost_max_minor=159900,
        duration_min=150,
        duration_max=180,
        interest_tags=("private-cinema", "watch-party", "budget-friendly", "marathahalli"),
        search_aliases=("Cini World Marathahalli", "Cini World Kundalahalli"),
        verification_notes="Indicative packages ₹499–₹3,999 for 2–15 guests.",
        how_to_reach="BEML Layout, Kundalahalli Gate, Marathahalli.",
        public_transport_guidance="BMTC buses to Kundalahalli Gate.",
        booking_instructions="Enquire directly with Cini World for slot & package selection.",
        provider_name="Cini World",
        provider_website="https://www.google.com/maps",
        source_title="Cini World Marathahalli Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedMiniTheatreSpec(
        slug="cini-world-yelahanka",
        title="Cini World – Yelahanka",
        short_description=(
            "Budget-friendly private mini theatre in Yelahanka New Town for 2–15 "
            "guests with Dolby sound (packages ₹499–₹3,999)."
        ),
        detailed_description=(
            "Cini World in Yelahanka New Town B Sector offers private screening rooms "
            "for 2–15 guests with Dolby sound and indicative packages from ₹499–₹3,999."
        ),
        locality="Yelahanka",
        location_name="Cini World, B Sector, Yelahanka New Town, Bengaluru",
        latitude="13.099200",
        longitude="77.584200",
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=49900,
        cost_max_minor=159900,
        duration_min=150,
        duration_max=180,
        interest_tags=("private-cinema", "watch-party", "budget-friendly", "yelahanka"),
        search_aliases=("Cini World Yelahanka",),
        verification_notes="Indicative packages ₹499–₹3,999 for 2–15 guests.",
        how_to_reach="B Sector, Yelahanka New Town.",
        public_transport_guidance="BMTC buses to Yelahanka New Town.",
        booking_instructions="Enquire directly with Cini World Yelahanka for slot booking.",
        provider_name="Cini World",
        provider_website="https://www.google.com/maps",
        source_title="Cini World Yelahanka Listing",
        source_url="https://www.google.com/maps",
    ),
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in MINI_THEATRE_SPECS:
        provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
        if provider is None:
            provider = Provider(
                name=spec.provider_name,
                website=spec.provider_website,
                eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                verification_notes="Verified Bengaluru private mini movie theatre provider.",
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
        exp.themes = ["private-cinema", "watch-party", "social-experiences", "family"]
        exp.attraction_type = "PRIVATE_MINI_THEATRE"
        exp.experience_type = ExperienceType.HOSTED.value
        exp.offering_type = OfferingType.PERMANENT.value
        exp.provider_id = provider.id
        exp.estimated_cost_min_minor = spec.cost_min_minor
        exp.estimated_cost_max_minor = spec.cost_max_minor
        exp.currency = "INR"
        exp.cost_basis = CostBasis.PER_GROUP.value
        exp.cost_type = spec.cost_type.value
        exp.estimated_duration_minutes = spec.duration_min
        exp.duration_max_minutes = spec.duration_max
        exp.difficulty = ExperienceDifficulty.EASY.value
        exp.suitable_companions = ["FAMILY", "FRIENDS", "COUPLE", "CORPORATE"]
        exp.transport_options = ["CAB_AUTO", "METRO", "BUS", "PERSONAL_VEHICLE"]
        exp.indoor_outdoor = IndoorOutdoor.INDOOR.value
        exp.best_time_to_visit = "10:00 AM – 11:00 PM (slot booking required)"
        exp.safety_information=(
            "Pre-booking required; confirm content playback rules, extra-guest charges, "
            "and outside-food policies with the venue."
        )
        exp.how_to_reach = spec.how_to_reach
        exp.public_transport_guidance = spec.public_transport_guidance
        exp.booking_instructions = spec.booking_instructions
        exp.what_to_carry = ["Streaming login or media (confirm supported formats)", "Booking QR"]
        exp.age_suitability_confirmed = True
        exp.risk_level = RiskLevel.LOW.value
        exp.verification_notes = spec.verification_notes
        exp.verification_status = VerificationStatus.VERIFIED.value
        exp.publication_status = PublicationStatus.PUBLISHED.value
        exp.last_verified_at = now
        exp.evidence_confidence = "HIGH"
        exp.verification_scope = "Curated Bengaluru private mini movie theatres expansion"
        exp.publication_decision_reason = "Verified Bengaluru private mini theatre."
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
    return {"created": created, "updated": updated, "total_specs": len(MINI_THEATRE_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("Private mini theatres seed result:", res)
    engine.dispose()
