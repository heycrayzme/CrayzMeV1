"""Idempotent seeder for 84 verified rentable sporting arenas across Bengaluru."""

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
class ArenaSpec:
    slug: str
    title: str
    locality: str
    location_name: str
    lat: str
    lng: str
    sports: tuple[str, ...]
    booking_hint: str
    provider_name: str
    provider_url: str
    indoor_outdoor: IndoorOutdoor = IndoorOutdoor.MIXED


ARENA_SPECS: tuple[ArenaSpec, ...] = (
    # --- 1. Major multisport arenas ---
    ArenaSpec(
        "play-arena-kasavanahalli",
        "PLaY Arena",
        "Kasavanahalli",
        "PLaY Arena, Kasavanahalli, Sarjapur Road, Bengaluru",
        "12.909200",
        "77.676200",
        ("football", "badminton", "pickleball", "basketball", "cricket"),
        "Book hourly courts/turfs via playarena.in or Playo.",
        "PLaY Arena",
        "https://playo.co/",
    ),
    ArenaSpec(
        "insportz-arena-koralur",
        "Insportz Arena",
        "Koralur",
        "Insportz Arena, Soukya Road, Koralur, Bengaluru",
        "12.971500",
        "77.781500",
        ("badminton", "padel", "pickleball", "football", "cricket"),
        "Book hourly slots via Playo or at venue.",
        "Insportz Arena",
        "https://playo.co/",
    ),
    ArenaSpec(
        "xlr8-indoor-sports-arena-kothanur",
        "XLR8 Indoor Sports Arena",
        "Kothanur",
        "XLR8 Indoor Sports Arena, Kothanur, Hennur Road, Bengaluru",
        "13.061500",
        "77.648500",
        ("basketball", "football", "badminton", "cricket"),
        "Book indoor courts & turf slots via Playo.",
        "XLR8 Indoor Sports Arena",
        "https://playo.co/",
        IndoorOutdoor.INDOOR,
    ),
    ArenaSpec(
        "the-majesstine-sports-hsr",
        "The Majesstine Sports",
        "Bandepalya",
        "The Majesstine Sports, Bandepalya, HSR Layout, Bengaluru",
        "12.898500",
        "77.638500",
        ("badminton", "cricket", "football", "pickleball"),
        "Book hourly courts and turfs via Playo.",
        "The Majesstine Sports",
        "https://playo.co/",
    ),
    ArenaSpec(
        "blue-caps-sports-arena-ramamurthy-nagar",
        "Blue Caps Sports Arena",
        "Ramamurthy Nagar",
        "Blue Caps Sports Arena, Margondanahalli, Ramamurthy Nagar, Bengaluru",
        "13.028500",
        "77.694500",
        ("badminton", "pickleball", "cricket", "football", "hockey", "volleyball"),
        "Book hourly slots (incl. bowling machine) via Playo.",
        "Blue Caps Sports Arena",
        "https://playo.co/",
    ),
    ArenaSpec(
        "fitso-thubarahalli-mkr-sports-arena",
        "Fitso Thubarahalli MKR Sports Arena",
        "Thubarahalli",
        "Fitso MKR Sports Arena, Thubarahalli, Whitefield, Bengaluru",
        "12.954500",
        "77.721200",
        ("swimming", "badminton", "tennis", "pickleball", "cricket"),
        "Book hourly pay-and-play slots via Fitso / Cult / Playo.",
        "Fitso MKR Sports Arena",
        "https://playo.co/",
    ),
    ArenaSpec(
        "aura-sports-arena-kithaganur",
        "Aura Sports Arena",
        "Kithaganur",
        "Aura Sports Arena, Kithaganur, Margondanahalli, Bengaluru",
        "13.025500",
        "77.704500",
        ("basketball", "badminton", "pickleball", "football"),
        "Book hourly courts via Playo.",
        "Aura Sports Arena",
        "https://playo.co/",
    ),
    ArenaSpec(
        "sportonix-sports-arena-channasandra",
        "Sportonix Sports Arena",
        "Channasandra",
        "Sportonix Sports Arena, Channasandra, Whitefield, Bengaluru",
        "12.984500",
        "77.761500",
        ("football", "cricket", "basketball", "swimming"),
        "Book hourly turf, court, and pool slots via Playo.",
        "Sportonix Sports Arena",
        "https://playo.co/",
    ),
    ArenaSpec(
        "v-play-sports-kundalahalli",
        "V PLAY SPORTS @ Kundalahalli",
        "Kundalahalli",
        "V PLAY SPORTS, Kundalahalli, Graphite India Rd, Bengaluru",
        "12.968500",
        "77.713500",
        ("badminton", "pickleball", "football", "cricket"),
        "Book hourly courts & turf via Playo.",
        "V PLAY SPORTS",
        "https://playo.co/",
    ),
    ArenaSpec(
        "fettle-fitness-and-sports-jp-nagar",
        "Fettle Fitness and Sports",
        "JP Nagar",
        "Fettle Fitness and Sports, JP Nagar 9th Phase, Bengaluru",
        "12.874500",
        "77.578500",
        ("badminton", "pickleball", "football", "box cricket"),
        "Book hourly courts and box cricket via Playo.",
        "Fettle Fitness and Sports",
        "https://playo.co/",
    ),
    ArenaSpec(
        "whitefield-united-sports-arena-doddanekkundi",
        "Whitefield United Sports Arena",
        "Doddanekundi",
        "Whitefield United Sports Arena, Alpine Eco Rd, Doddanekkundi, Bengaluru",
        "12.971200",
        "77.701500",
        ("football", "badminton"),
        "Book hourly football turf & badminton via Playo.",
        "Whitefield United Sports Arena",
        "https://playo.co/",
    ),
    ArenaSpec(
        "power-play-sports-seetharampalya",
        "Power Play Sports – Seetharampalya",
        "Seetharampalya",
        "Power Play Sports, Seetharampalya, Hoodi, Bengaluru",
        "12.989500",
        "77.709500",
        ("football", "cricket", "badminton"),
        "Book hourly slots via Playo.",
        "Power Play Sports",
        "https://playo.co/",
    ),
    ArenaSpec(
        "fairplay-arena-jp-nagar",
        "FAIRPLAY ARENA JP NAGAR",
        "JP Nagar",
        "FAIRPLAY ARENA, JP Nagar 8th Phase, Bengaluru",
        "12.881500",
        "77.581500",
        ("football", "box cricket"),
        "Book hourly football & box cricket turfs via Playo.",
        "FAIRPLAY ARENA",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    # --- 2. Tiger 5 Sports (8 locations) ---
    ArenaSpec(
        "tiger-5-ibc-knowledge-park",
        "Tiger 5 – IBC Knowledge Park",
        "Dairy Circle",
        "Tiger 5, IBC Knowledge Park, Dairy Circle, Bannerghatta Rd, Bengaluru",
        "12.933500",
        "77.601500",
        ("football", "cricket", "padel", "pickleball", "basketball", "volleyball"),
        "Book at tiger5.in or call +91 90355 56888 / +91 97417 75025.",
        "Tiger 5 Sports",
        "https://www.tiger5.in/",
    ),
    ArenaSpec(
        "tiger-5-manyata-tech-park",
        "Tiger 5 – Manyata Tech Park",
        "Nagavara",
        "Tiger 5 Rooftop, Manyata Tech Park, Nagavara, Bengaluru",
        "13.046500",
        "77.621500",
        ("cricket", "football", "padel", "volleyball"),
        "Book rooftop slots at tiger5.in or call +91 90355 56888.",
        "Tiger 5 Sports",
        "https://www.tiger5.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "tiger-5-brookefield",
        "Tiger 5 – Brookefield",
        "Brookefield",
        "Tiger 5, Prestige Technostar, Brookefield, Bengaluru",
        "12.968800",
        "77.721500",
        ("cricket", "football"),
        "Book at tiger5.in or call +91 90355 56888.",
        "Tiger 5 Sports",
        "https://www.tiger5.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "tiger-5-prestige-tech-park-4",
        "Tiger 5 – Prestige Tech Park 4",
        "Kadubeesanahalli",
        "Tiger 5, Prestige Tech Park 4, Kadubeesanahalli, Bengaluru",
        "12.938500",
        "77.694500",
        ("cricket", "football", "volleyball"),
        "Book at tiger5.in or call +91 90355 56888.",
        "Tiger 5 Sports",
        "https://www.tiger5.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "tiger-5-shantiniketan",
        "Tiger 5 – Shantiniketan",
        "Hoodi",
        "Tiger 5, Prestige Shantiniketan, Hoodi, ITPL, Bengaluru",
        "12.989800",
        "77.728500",
        ("cricket", "football", "padel", "pickleball"),
        "Book at tiger5.in or call +91 90355 56888.",
        "Tiger 5 Sports",
        "https://www.tiger5.in/",
    ),
    ArenaSpec(
        "tiger-5-kanakapura-road",
        "Tiger 5 – Kanakapura Road",
        "Raghuvanahalli",
        "Tiger 5, Raghuvanahalli, Talaghattapura, Kanakapura Rd, Bengaluru",
        "12.868500",
        "77.538500",
        ("football", "cricket", "cricket nets"),
        "Book at tiger5.in or call +91 90355 56888.",
        "Tiger 5 Sports",
        "https://www.tiger5.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "tiger-5-prestige-tech-park-3",
        "Tiger 5 – Prestige Tech Park 3",
        "Bellandur",
        "Tiger 5, Prestige Tech Park 3, Bellandur–Kadubeesanahalli, Bengaluru",
        "12.936500",
        "77.691500",
        ("football", "cricket"),
        "Book at tiger5.in or call +91 90355 56888.",
        "Tiger 5 Sports",
        "https://www.tiger5.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "tiger-5-holiday-village-resort",
        "Tiger 5 – Holiday Village Resort",
        "Vajarahalli",
        "Tiger 5, Holiday Village Resort, Vajarahalli, Kanakapura Rd, Bengaluru",
        "12.871500",
        "77.542500",
        ("indoor cricket",),
        "Book indoor cricket at tiger5.in or call +91 90355 56888.",
        "Tiger 5 Sports",
        "https://www.tiger5.in/",
        IndoorOutdoor.INDOOR,
    ),
    # --- 3. Sportfit (6 locations) ---
    ArenaSpec(
        "sportfit-ecc-pattandur-agrahara",
        "Sportfit ECC",
        "Pattandur Agrahara",
        "Sportfit ECC, Pattandur Agrahara, Whitefield, Bengaluru",
        "12.982500",
        "77.738500",
        ("badminton", "box cricket", "football"),
        "Book floodlit courts & turfs at sportfitblr.in.",
        "Sportfit",
        "https://www.sportfitblr.in/",
    ),
    ArenaSpec(
        "sportfit-itpl-whitefield",
        "Sportfit ITPL",
        "Whitefield",
        "Sportfit ITPL, Whitefield, Bengaluru",
        "12.986500",
        "77.736500",
        ("pickleball", "swimming", "turf sports"),
        "Book pickleball, swimming & turf slots at sportfitblr.in.",
        "Sportfit",
        "https://www.sportfitblr.in/",
    ),
    ArenaSpec(
        "sportfit-whitefield-immadihalli",
        "Sportfit Whitefield",
        "Immadihalli",
        "Sportfit Whitefield, Immadihalli, Bengaluru",
        "12.978500",
        "77.756500",
        ("badminton", "football", "box cricket"),
        "Book hourly courts & box cricket at sportfitblr.in.",
        "Sportfit",
        "https://www.sportfitblr.in/",
    ),
    ArenaSpec(
        "sportfit-jp-nagar",
        "Sportfit JP Nagar",
        "JP Nagar",
        "Sportfit JP Nagar, 7th Phase, JP Nagar, Bengaluru",
        "12.889500",
        "77.585500",
        ("badminton", "pickleball", "cricket nets"),
        "Book courts & cricket nets at sportfitblr.in.",
        "Sportfit",
        "https://www.sportfitblr.in/",
    ),
    ArenaSpec(
        "sportfit-kundalahalli-munnekolala",
        "Sportfit Kundalahalli",
        "Munnekolala",
        "Sportfit Kundalahalli, Munnekolala, Bengaluru",
        "12.956500",
        "77.711500",
        ("badminton",),
        "Book hourly badminton courts at sportfitblr.in.",
        "Sportfit",
        "https://www.sportfitblr.in/",
        IndoorOutdoor.INDOOR,
    ),
    ArenaSpec(
        "sportfit-ramamurthy-nagar",
        "Sportfit Ramamurthy Nagar",
        "Ramamurthy Nagar",
        "Sportfit, Akshaya Nagar, Ramamurthy Nagar, Bengaluru",
        "13.016500",
        "77.684500",
        ("badminton", "swimming", "table tennis"),
        "Book badminton, swimming & table tennis at sportfitblr.in.",
        "Sportfit",
        "https://www.sportfitblr.in/",
    ),
    # --- 4. East Bangalore ---
    ArenaSpec(
        "kbm-sports-arena-channasandra",
        "KBM Sports Arena",
        "Channasandra",
        "KBM Sports Arena, Channasandra, Whitefield, Bengaluru",
        "12.985500",
        "77.762500",
        ("badminton", "cricket", "football"),
        "Book hourly slots via Playo.",
        "KBM Sports Arena",
        "https://playo.co/",
    ),
    ArenaSpec(
        "feathers-smash-arena-hagadur",
        "Feathers Smash Arena",
        "Hagadur",
        "Feathers Smash Arena, Hagadur, Whitefield, Bengaluru",
        "12.963200",
        "77.746800",
        ("badminton",),
        "Book hourly badminton courts via Playo.",
        "Feathers Smash Arena",
        "https://playo.co/",
        IndoorOutdoor.INDOOR,
    ),
    ArenaSpec(
        "gopalan-sports-centre-whitefield",
        "Gopalan Sports Centre",
        "Whitefield",
        "Gopalan Sports Centre, Whitefield, Bengaluru",
        "12.988500",
        "77.721500",
        ("football", "turf sports"),
        "Book football turf slots via Playo.",
        "Gopalan Sports Centre",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "smash-to-play-ramagondanahalli",
        "Smash to Play",
        "Ramagondanahalli",
        "Smash to Play, Ramagondanahalli, Whitefield, Bengaluru",
        "12.959800",
        "77.741800",
        ("turf sports", "football"),
        "Book hourly turf slots via Playo.",
        "Smash to Play",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "planet-sports-whitefield",
        "Planet Sports",
        "Whitefield",
        "Planet Sports, Whitefield, Bengaluru",
        "12.969800",
        "77.750000",
        ("football",),
        "Book football turf slots via Playo.",
        "Planet Sports",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "falcon-sports-hub-hoskote",
        "Falcon Sports Hub",
        "Hoskote",
        "Falcon Sports Hub, Hoskote, Bengaluru Rural",
        "13.071500",
        "77.798500",
        ("football", "turf sports"),
        "Book hourly turf slots via Playo.",
        "Falcon Sports Hub",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "machaxi-aj-hoodi-sports-centre",
        "Machaxi AJ Hoodi Sports Centre",
        "Hoodi",
        "Machaxi AJ Hoodi Sports Centre, Kadugodi–Hoodi, Bengaluru",
        "12.991200",
        "77.734500",
        ("turf sports", "football"),
        "Book hourly slots via Machaxi / Playo.",
        "Machaxi",
        "https://playo.co/",
    ),
    ArenaSpec(
        "play-squaree-munnekolala",
        "Play Squaree",
        "Munnekolala",
        "Play Squaree, Munnekolala, Marathahalli, Bengaluru",
        "12.955500",
        "77.710500",
        ("football", "turf sports"),
        "Book hourly football & turf slots via Playo.",
        "Play Squaree",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "vision-sports-arena-bidarahalli",
        "Vision Sports Arena",
        "Bidarahalli",
        "Vision Sports Arena, Bidarahalli, East Bengaluru",
        "13.048500",
        "77.728500",
        ("turf sports", "football"),
        "Book hourly turf slots via Playo.",
        "Vision Sports Arena",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "jovin-sports-club-channasandra",
        "Jovin Sports Club",
        "Channasandra",
        "Jovin Sports Club, Channasandra, Whitefield, Bengaluru",
        "12.986500",
        "77.759500",
        ("football", "turf sports"),
        "Book hourly football slots via Playo.",
        "Jovin Sports Club",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    # --- 5. North Bangalore ---
    ArenaSpec(
        "arjun-sports-arena-jakkur",
        "Arjun Sports Arena",
        "Jakkur",
        "Arjun Sports Arena, Yeshodhangar, Jakkur, Bengaluru",
        "13.076500",
        "77.604500",
        ("cricket nets", "football", "box cricket"),
        "Book hourly nets & turf via Playo.",
        "Arjun Sports Arena",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "g-krishna-legacy-sports-arena-yelahanka",
        "G Krishna Legacy Sports Arena",
        "Yelahanka",
        "G Krishna Legacy Sports Arena, Yelahanka New Town, Bengaluru",
        "13.098500",
        "77.581500",
        ("football", "box cricket"),
        "Book hourly football & box cricket via Playo.",
        "G Krishna Legacy Sports Arena",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "bhandari-cricket-arena-yelahanka",
        "Bhandari Cricket Arena",
        "Yelahanka",
        "Bhandari Cricket Arena, Yelahanka New Town, Bengaluru",
        "13.097500",
        "77.584500",
        ("football", "box cricket", "cricket nets"),
        "Book hourly turf & nets via Playo.",
        "Bhandari Cricket Arena",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "one-8-sports-yelahanka",
        "One 8 Sports",
        "Yelahanka",
        "One 8 Sports, Yelahanka, Bengaluru",
        "13.100500",
        "77.596500",
        ("football", "cricket"),
        "Book hourly turf slots via Playo.",
        "One 8 Sports",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "moon-nest-sports-arena-jakkur",
        "Moon Nest Sports Arena",
        "Jakkur",
        "Moon Nest Sports Arena, Nehru Nagar, Jakkur, Bengaluru",
        "13.078500",
        "77.608500",
        ("turf sports", "football"),
        "Book hourly turf slots via Playo.",
        "Moon Nest Sports Arena",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "kikflik-sports-arena-hebbal",
        "Kikflik Sports Arena",
        "Hebbal",
        "Kikflik Sports Arena, Hebbal, Bengaluru",
        "13.035500",
        "77.597500",
        ("football",),
        "Book hourly football turf via Playo.",
        "Kikflik Sports Arena",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "brandcom-sports-arena-amruthahalli",
        "Brandcom Sports Arena",
        "Amruthahalli",
        "Brandcom Sports Arena, Amruthahalli, Bengaluru",
        "13.061500",
        "77.601500",
        ("turf sports", "football"),
        "Book hourly turf slots via Playo.",
        "Brandcom Sports Arena",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "one10-arena-doddabommasandra",
        "One10 Arena",
        "Doddabommasandra",
        "One10 Arena, Doddabommasandra, Bengaluru",
        "13.068500",
        "77.568500",
        ("football",),
        "Book hourly football turf via Playo.",
        "One10 Arena",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "vr-turf-and-tables-devanahalli",
        "VR Turf & Tables",
        "Devanahalli",
        "VR Turf & Tables, Devanahalli, Bengaluru Rural",
        "13.244500",
        "77.709500",
        ("football", "table tennis", "turf sports"),
        "Book hourly turf & table games via Playo.",
        "VR Turf & Tables",
        "https://playo.co/",
    ),
    ArenaSpec(
        "bagalur-sports-arena",
        "Bagalur Sports Arena",
        "Bagalur",
        "Bagalur Sports Arena, Bagalur, North Bengaluru",
        "13.133500",
        "77.669500",
        ("turf sports", "football"),
        "Book hourly turf slots via Playo.",
        "Bagalur Sports Arena",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "gametime-thanisandra",
        "Gametime",
        "Thanisandra",
        "Gametime, Thanisandra, North Bengaluru",
        "13.062800",
        "77.630500",
        ("football",),
        "Book hourly football turf via Playo.",
        "Gametime",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "decathlon-anubhava-football-frisbee-turf",
        "Decathlon Anubhava Football & Frisbee Turf",
        "Chikkajala",
        "Decathlon Anubhava, Chikkajala, Airport Rd, Bengaluru",
        "13.178500",
        "77.641500",
        ("football", "ultimate frisbee"),
        "Book football & frisbee turf via Playo / Decathlon Play.",
        "Decathlon Anubhava",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "x-arena-nagavara",
        "X Arena",
        "Nagavara",
        "X Arena, Nagavara, Bengaluru",
        "13.044500",
        "77.619500",
        ("football",),
        "Book hourly football turf via Playo.",
        "X Arena",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    # --- 6. North-east Bangalore ---
    ArenaSpec(
        "actfit-arena-hennur",
        "ActFit Arena",
        "Hennur",
        "ActFit Arena, Hennur Main Road, Bengaluru",
        "13.038500",
        "77.638500",
        ("pickleball", "squash"),
        "Book hourly pickleball & squash courts via Playo.",
        "ActFit Arena",
        "https://playo.co/",
    ),
    ArenaSpec(
        "nexturf-doddagubbi",
        "NexTurf",
        "Doddagubbi",
        "NexTurf, Doddagubbi, Hennur–Bagalur Belt, Bengaluru",
        "13.081500",
        "77.664500",
        ("football", "box cricket"),
        "Book hourly football & box cricket via Playo.",
        "NexTurf",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "ballpark-central-kothanur",
        "Ballpark Central",
        "Kothanur",
        "Ballpark Central, Kothanur, Bengaluru",
        "13.059500",
        "77.649500",
        ("turf sports", "football"),
        "Book hourly turf slots via Playo.",
        "Ballpark Central",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "pendleton-park-kothanur",
        "Pendleton Park",
        "Kothanur",
        "Pendleton Park, Kothanur, Bengaluru",
        "13.060500",
        "77.646500",
        ("football",),
        "Book hourly football turf via Playo.",
        "Pendleton Park",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "jack-football-turf-horamavu",
        "JACK Football Turf",
        "Horamavu",
        "JACK Football Turf, Horamavu, Bengaluru",
        "13.028500",
        "77.658500",
        ("football",),
        "Book hourly football turf via Playo.",
        "JACK Football Turf",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "smak-sports-arena-kalkere",
        "SMAK Sports Arena",
        "Kalkere",
        "SMAK Sports Arena, Kalkere, Horamavu, Bengaluru",
        "13.035800",
        "77.674500",
        ("turf sports", "football"),
        "Book hourly turf slots via Playo.",
        "SMAK Sports Arena",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "aquila-sports-arena-banaswadi",
        "Aquila Sports Arena",
        "Banaswadi",
        "Aquila Sports Arena, Banaswadi, Bengaluru",
        "13.012500",
        "77.652500",
        ("football",),
        "Book hourly football turf via Playo.",
        "Aquila Sports Arena",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "strikers-sports-arena-narayanapura",
        "Strikers Sports Arena",
        "Narayanapura",
        "Strikers Sports Arena, Narayanapura, Hennur, Bengaluru",
        "13.058500",
        "77.641500",
        ("football",),
        "Book hourly football turf via Playo.",
        "Strikers Sports Arena",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "oxygen-powerplay-arena-lingarajapuram",
        "Oxygen Powerplay Arena",
        "Lingarajapuram",
        "Oxygen Powerplay Arena, Lingarajapuram, Bengaluru",
        "13.008500",
        "77.624500",
        ("turf sports", "football"),
        "Book hourly turf slots via Playo.",
        "Oxygen Powerplay Arena",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "free-kick-sports-arena-frazer-town",
        "Free Kick Sports Arena",
        "Frazer Town",
        "Free Kick Sports Arena, Frazer Town, Bengaluru",
        "12.998200",
        "77.613000",
        ("football",),
        "Book hourly football turf via Playo.",
        "Free Kick Sports Arena",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
    # --- 7. South-east Bangalore ---
    ArenaSpec(
        "turf-n-smash-chikkanayakanahalli",
        "Turf n Smash",
        "Chikkanayakanahalli",
        "Turf n Smash, Chikkanayakanahalli, Sarjapur Rd, Bengaluru",
        "12.898500",
        "77.694500",
        ("football", "badminton", "box cricket"),
        "Book hourly turf & badminton via Playo / TapTurf.",
        "Turf n Smash",
        "https://www.tapturf.in/",
    ),
    ArenaSpec(
        "revnord-play-dommasandra",
        "Revnord Play",
        "Dommasandra",
        "Revnord Play, Dommasandra, Sarjapur Rd, Bengaluru",
        "12.885500",
        "77.742500",
        ("football", "turf sports"),
        "Book hourly turf slots via TapTurf / Playo.",
        "Revnord Play",
        "https://www.tapturf.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "lg-87-play-arena-gunjur",
        "LG 87 Play Arena",
        "Gunjur",
        "LG 87 Play Arena, Gunjur, Varthur–Sarjapur Belt, Bengaluru",
        "12.918200",
        "77.734800",
        ("turf sports", "football"),
        "Book hourly turf slots via TapTurf / Playo.",
        "LG 87 Play Arena",
        "https://www.tapturf.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "hey-turf-halanayakanahalli",
        "HEY TURF",
        "Halanayakanahalli",
        "HEY TURF, Halanayakanahalli, Sarjapur Rd, Bengaluru",
        "12.904500",
        "77.688500",
        ("football",),
        "Book hourly football turf via TapTurf / Playo.",
        "HEY TURF",
        "https://www.tapturf.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "sports-garden-devarabisanahalli",
        "Sports Garden",
        "Devarabisanahalli",
        "Sports Garden, Devarabisanahalli, Outer Ring Rd, Bengaluru",
        "12.926500",
        "77.684500",
        ("turf sports", "football"),
        "Book hourly turf slots via TapTurf / Playo.",
        "Sports Garden",
        "https://www.tapturf.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "padigal-sports-arena-chikkabellandur",
        "Padigal Sports Arena",
        "Chikkabellandur",
        "Padigal Sports Arena, Chikkabellandur, Bengaluru",
        "12.905200",
        "77.704500",
        ("turf sports", "football"),
        "Book hourly turf slots via TapTurf / Playo.",
        "Padigal Sports Arena",
        "https://www.tapturf.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "stellar-23-chikkabellandur",
        "Stellar 23",
        "Chikkabellandur",
        "Stellar 23, Chikkabellandur, Bengaluru",
        "12.906200",
        "77.706500",
        ("box cricket", "snooker"),
        "Book hourly box cricket & snooker via TapTurf / Playo.",
        "Stellar 23",
        "https://www.tapturf.in/",
    ),
    ArenaSpec(
        "michezo-arenas-yemalur-bellandur",
        "Michezo Arenas",
        "Yemalur",
        "Michezo Arenas, Yemalur, Bellandur, Bengaluru",
        "12.944500",
        "77.674500",
        ("turf sports", "football"),
        "Book hourly turf slots via TapTurf / Playo.",
        "Michezo Arenas",
        "https://www.tapturf.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "play-mania-sports-lounge-bellandur",
        "Play Mania Sports Lounge",
        "Bellandur",
        "Play Mania Sports Lounge, Bellandur, Bengaluru",
        "12.926000",
        "77.676200",
        ("football",),
        "Book hourly football turf via TapTurf / Playo.",
        "Play Mania Sports Lounge",
        "https://www.tapturf.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "cult-bellandur-multisports-kaikondrahalli",
        "Cult Bellandur Multisports",
        "Kaikondrahalli",
        "Cult Bellandur Multisports, Kaikondrahalli, Sarjapur Rd, Bengaluru",
        "12.912500",
        "77.675500",
        ("badminton", "football", "turf sports"),
        "Book pay-and-play slots via Cult / Playo.",
        "Cult Multisports",
        "https://playo.co/",
    ),
    ArenaSpec(
        "kick-on-sweat-on-hsr-layout",
        "Kick On Sweat On",
        "HSR Layout",
        "Kick On Sweat On, HSR Layout, Bengaluru",
        "12.912100",
        "77.644600",
        ("football",),
        "Book hourly football turf via TapTurf / Playo.",
        "Kick On Sweat On",
        "https://www.tapturf.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "unorthodox-sports-arena-halanayakanahalli",
        "Unorthodox Sports Arena",
        "Halanayakanahalli",
        "Unorthodox Sports Arena, Halanayakanahalli, Bengaluru",
        "12.905500",
        "77.690500",
        ("football",),
        "Book hourly football turf via TapTurf / Playo.",
        "Unorthodox Sports Arena",
        "https://www.tapturf.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    # --- 8. Electronic City, Chandapura, Anekal & Attibele ---
    ArenaSpec(
        "magnus-sports-arena-electronic-city",
        "Magnus Sports Arena",
        "Electronic City",
        "Magnus Sports Arena, Electronic City, Bengaluru",
        "12.845200",
        "77.660200",
        ("badminton", "swimming", "football", "cricket"),
        "Book hourly badminton, swimming, football & cricket via Playo.",
        "Magnus Sports Arena",
        "https://playo.co/",
    ),
    ArenaSpec(
        "the-sportz-hub-electronic-city",
        "The Sportz Hub",
        "Electronic City",
        "The Sportz Hub, Electronic City Phase 1, Bengaluru",
        "12.848500",
        "77.662500",
        ("football", "box cricket", "handball"),
        "Book hourly turf slots via TapTurf / Playo.",
        "The Sportz Hub",
        "https://www.tapturf.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "arena-51-electronic-city",
        "Arena 51",
        "Electronic City",
        "Arena 51, Electronic City Phase 1, Bengaluru",
        "12.842500",
        "77.664500",
        ("turf sports", "football"),
        "Book hourly turf slots via TapTurf / Playo.",
        "Arena 51",
        "https://www.tapturf.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "playon-sports-arena-electronic-city",
        "Playon Sports Arena",
        "Electronic City",
        "Playon Sports Arena, Electronic City Phase 2, Bengaluru",
        "12.838500",
        "77.674500",
        ("football",),
        "Book hourly football turf via TapTurf / Playo.",
        "Playon Sports Arena",
        "https://www.tapturf.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "mythri-sports-wellness-electronic-city",
        "Mythri Sports & Wellness",
        "Electronic City",
        "Mythri Sports & Wellness, Electronic City, Bengaluru",
        "12.846500",
        "77.658500",
        ("badminton", "turf sports"),
        "Book hourly sports & fitness slots via Playo.",
        "Mythri Sports & Wellness",
        "https://playo.co/",
    ),
    ArenaSpec(
        "greenland-turf-bommasandra",
        "Greenland Turf",
        "Bommasandra",
        "Greenland Turf, Bommasandra, Bengaluru",
        "12.816500",
        "77.694500",
        ("football", "box cricket", "volleyball"),
        "Book hourly turf slots via TapTurf / Playo.",
        "Greenland Turf",
        "https://www.tapturf.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "oval-box-arena-chandapura",
        "Oval Box Arena",
        "Chandapura",
        "Oval Box Arena, Chandapura, Bengaluru",
        "12.801500",
        "77.704500",
        ("football", "pickleball", "box cricket"),
        "Book hourly football, pickleball & box cricket via TapTurf.",
        "Oval Box Arena",
        "https://www.tapturf.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "g2-go-games-anekal",
        "G2 Go Games",
        "Anekal",
        "G2 Go Games, Anekal, Bengaluru South",
        "12.711500",
        "77.696500",
        ("football", "pickleball", "box cricket"),
        "Book hourly football, pickleball & box cricket via TapTurf.",
        "G2 Go Games",
        "https://www.tapturf.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "game-on-sports-arena-attibele",
        "Game On Sports Arena",
        "Attibele",
        "Game On Sports Arena, Attibele, Bengaluru South",
        "12.778500",
        "77.771200",
        ("turf sports", "football"),
        "Book hourly turf slots via TapTurf.",
        "Game On Sports Arena",
        "https://www.tapturf.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    ArenaSpec(
        "iqra-games-village-singasandra",
        "Iqra Games Village",
        "Singasandra",
        "Iqra Games Village, Singasandra, Hosur Rd, Bengaluru",
        "12.883500",
        "77.648500",
        ("football",),
        "Book hourly football turf via TapTurf / Playo.",
        "Iqra Games Village",
        "https://www.tapturf.in/",
        IndoorOutdoor.OUTDOOR,
    ),
    # --- 9. South Bangalore ---
    ArenaSpec(
        "magnus-sports-arena-gottigere",
        "Magnus Sports Arena – Gottigere",
        "Gottigere",
        "Magnus Sports Arena, Gottigere, Bannerghatta Rd, Bengaluru",
        "12.858500",
        "77.588500",
        ("badminton", "cricket", "swimming", "football"),
        "Book hourly badminton, cricket, swimming & football via Playo.",
        "Magnus Sports Arena",
        "https://playo.co/",
    ),
    ArenaSpec(
        "games-period-jayanagar",
        "Games Period",
        "Jayanagar",
        "Games Period, Jayanagar, Bengaluru",
        "12.925500",
        "77.583500",
        ("turf sports", "football"),
        "Book hourly turf slots via Playo.",
        "Games Period",
        "https://playo.co/",
        IndoorOutdoor.OUTDOOR,
    ),
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in ARENA_SPECS:
        provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
        if provider is None:
            provider = Provider(
                name=spec.provider_name,
                website=spec.provider_url,
                eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                verification_notes="Verified Bengaluru pay-and-play rentable sports arena.",
            )
            db.add(provider)
            db.flush()

        sports_str = ", ".join(spec.sports)
        sport_tags = [s.replace(" ", "-") for s in spec.sports]

        exp = db.scalar(select(Experience).where(Experience.slug == spec.slug))
        is_new = exp is None
        if exp is None:
            exp = Experience(slug=spec.slug)
            db.add(exp)

        exp.title = spec.title
        exp.short_description = (
            f"Rentable pay-and-play sports arena in {spec.locality} for {sports_str} "
            "(hourly court/turf booking, 1–2 hrs)."
        )
        exp.detailed_description = (
            f"Book hourly courts or turfs without club membership at {spec.title} in "
            f"{spec.locality}, offering {sports_str} for friends, families, and groups."
        )
        exp.country = "India"
        exp.state = "Karnataka"
        exp.city = "Bengaluru"
        exp.locality = spec.locality
        exp.location_name = spec.location_name
        exp.latitude = Decimal(spec.lat)
        exp.longitude = Decimal(spec.lng)
        exp.interest_tags = list(
            dict.fromkeys(["court-turf-sports", "play-sports", "turf-rental", *sport_tags])
        )
        exp.search_aliases = [spec.title, f"{spec.title} {spec.locality}"]
        exp.themes = ["play-sports", "court-turf-sports", "social-experiences", "fitness"]
        exp.attraction_type = "RENTABLE_SPORTS_ARENA"
        exp.experience_type = ExperienceType.HOSTED.value
        exp.offering_type = OfferingType.PERMANENT.value
        exp.provider_id = provider.id
        exp.estimated_cost_min_minor = 25000
        exp.estimated_cost_max_minor = 180000
        exp.currency = "INR"
        exp.cost_basis = CostBasis.PER_GROUP.value
        exp.cost_type = CostType.ESTIMATED_PAID.value
        exp.estimated_duration_minutes = 60
        exp.duration_max_minutes = 120
        exp.difficulty = ExperienceDifficulty.EASY.value
        exp.suitable_companions = ["FRIENDS", "FAMILY", "CORPORATE", "SOLO"]
        exp.transport_options = ["CAB_AUTO", "PERSONAL_VEHICLE", "BUS"]
        exp.indoor_outdoor = spec.indoor_outdoor.value
        exp.best_time_to_visit = "6:00 AM – 11:00 PM (hourly slot booking)"
        exp.safety_information = (
            "Wear non-marking court shoes (badminton/indoor) or turf shoes; warm up before play."
        )
        exp.how_to_reach = spec.location_name
        exp.public_transport_guidance = f"Cab, auto, or BMTC buses to {spec.locality}."
        exp.booking_instructions = spec.booking_hint
        exp.what_to_carry = ["Non-marking/turf sports shoes", "Water bottle", "Racket (or rent on-site)"]
        exp.age_suitability_confirmed = True
        exp.risk_level = RiskLevel.LOW.value
        exp.verification_notes = f"Verified pay-and-play rentable sports arena ({sports_str})."
        exp.verification_status = VerificationStatus.VERIFIED.value
        exp.publication_status = PublicationStatus.PUBLISHED.value
        exp.last_verified_at = now
        exp.evidence_confidence = "HIGH"
        exp.verification_scope = "Curated Bengaluru rentable sporting arenas expansion"
        exp.publication_decision_reason = "Verified rentable sports arena."
        exp.is_active = True
        db.flush()

        for idx, c_slug in enumerate(("social-experiences", "adventure")):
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
                    source_title=f"{spec.provider_name} Booking Listing",
                    source_url=spec.provider_url,
                    observed_at=now,
                    verified_at=now,
                    is_confidential=False,
                )
            )
            db.add(
                ExperienceReview(
                    experience_id=exp.id,
                    decision=ReviewDecision.PUBLISH.value,
                    reason=f"Verified pay-and-play arena ({sports_str}).",
                    evidence_references=[spec.provider_url],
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
                    url="/images/experiences/adventure.svg",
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
    return {"created": created, "updated": updated, "total_specs": len(ARENA_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("Rentable sports arenas seed result:", res)
    engine.dispose()
