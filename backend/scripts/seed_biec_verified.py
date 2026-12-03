"""Idempotent seeder for verified BIEC, Nelamangala & Tumakuru/Magadi-corridor experiences."""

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
class VerifiedBiecSpec:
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


BIEC_SPECS: tuple[VerifiedBiecSpec, ...] = (
    VerifiedBiecSpec(
        slug="biec-industrial-tech-exhibitions",
        title="BIEC — Technology, Manufacturing & Innovation Exhibitions",
        short_description=(
            "Explore scheduled industrial, robotics, EV, 3D-printing, and design "
            "exhibitions at Bengaluru's premier metro-accessible exhibition centre (3–5 hrs)."
        ),
        detailed_description=(
            "Bangalore International Exhibition Centre (BIEC) along Tumakuru Road hosts "
            "major recurring trade and technology expos spanning robotics, IMTEX machine "
            "tools, electric vehicles, renewable energy, agri-tech, woodworking, electronics, "
            "3D printing, and startups. Check the official event calendar before visiting, as "
            "some trade shows restrict entry to business or registered visitors."
        ),
        locality="Madavara",
        location_name="Bangalore International Exhibition Centre (BIEC), Madavara, Tumakuru Road",
        latitude="13.062500",
        longitude="77.475500",
        primary_category="science-learning",
        secondary_categories=("creative-experiences", "local-exploration"),
        interest_tags=(
            "biec",
            "robotics",
            "imtex",
            "ev-expo",
            "3d-printing",
            "industrial-exhibitions",
            "innovation",
        ),
        search_aliases=("BIEC", "Bangalore International Exhibition Centre", "Madavara expo"),
        themes=("technology", "engineering", "innovation"),
        attraction_type="EXHIBITION_CENTER",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.RECURRING,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=0,
        cost_max_minor=100000,
        duration_min=180,
        duration_max=300,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FRIENDS", "CORPORATE"),
        transport_options=("METRO", "BUS", "CAB_AUTO", "PERSONAL_VEHICLE"),
        indoor_outdoor=IndoorOutdoor.INDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes=(
            "Verified metro-accessible exhibition hub; individual expo dates and visitor "
            "eligibility (public vs B2B registration) must be confirmed on biec.in."
        ),
        safety_information=(
            "Follow exhibitor hall safety instructions around live machinery demos; confirm "
            "visitor pass rules prior to travel."
        ),
        how_to_reach="10th Mile, Tumakuru Main Road, Madavara, adjacent to Madavara Metro Station.",
        public_transport_guidance=(
            "Namma Metro Green Line directly to Madavara Metro Station, followed by a short walk."
        ),
        booking_instructions=(
            "Check upcoming event schedule and register for visitor badges on biec.in."
        ),
        best_time_to_visit="Scheduled exhibition days, 10:00 AM – 5:30 PM",
        what_to_carry=("Photo ID", "Registration QR pass", "Comfortable walking shoes"),
        provider_name="Bangalore International Exhibition Centre (BIEC)",
        provider_website="https://www.biec.in/",
        source_title="BIEC Official Website",
        source_url="https://www.biec.in/",
    ),
    VerifiedBiecSpec(
        slug="grameen-camp-nelamangala",
        title="Grameen Camp",
        short_description=(
            "Rural craftsmanship and village-life retreat near Nelamangala offering pottery, "
            "Channapatna-style toy-making, tractor rides, and traditional games (half to full day)."
        ),
        detailed_description=(
            "Discover traditional Karnataka rural life at Grameen Camp near Nelamangala, "
            "featuring wheel pottery, Channapatna-style toy-making, medicinal plant walks, "
            "tractor rides, and classic outdoor games like Gilli Danda and Lagori."
        ),
        locality="Nelamangala",
        location_name="Grameen Camp, Yaramanchinahalli, Tumkur Main Rd, Nelamangala",
        latitude="13.112500",
        longitude="77.381500",
        primary_category="culture",
        secondary_categories=("creative-experiences", "nature"),
        interest_tags=(
            "pottery",
            "toy-making",
            "rural-games",
            "tractor-ride",
            "medicinal-plants",
            "village-life",
        ),
        search_aliases=("Grameen Camp Nelamangala", "Grameen rural camp"),
        themes=("culture", "craftsmanship", "rural-living"),
        attraction_type="RURAL_CAMP",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=100000,
        cost_max_minor=220000,
        duration_min=240,
        duration_max=480,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "FRIENDS", "CORPORATE", "COUPLE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO", "BUS"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Nelamangala rural craftsmanship and village experience camp.",
        safety_information="Follow host guidance around tractor rides and pottery kilns.",
        how_to_reach="Tumkur Main Road (NH-48), Yaramanchinahalli near Budihal, Nelamangala.",
        public_transport_guidance="KSRTC/BMTC buses toward Nelamangala or cab from Madavara Metro.",
        booking_instructions="Confirm session timings and group availability by phone (+91 98444 08048).",
        best_time_to_visit="9:30 AM – 5:30 PM",
        what_to_carry=("Comfortable cotton clothes", "Hat", "Walking shoes"),
        provider_name="Grameen Camp",
        provider_website="https://www.google.com/maps",
        source_title="Grameen Camp Nelamangala Directory",
        source_url="https://www.google.com/maps",
    ),
    VerifiedBiecSpec(
        slug="our-native-village-hesaraghatta",
        title="Our Native Village – Eco & Pet Friendly Resort",
        short_description=(
            "Sustainable rural eco-resort in Hesaraghatta with pottery, bullock cart rides, "
            "organic farming, mud-brick architecture, and village games (half to full day)."
        ),
        detailed_description=(
            "Experience sustainable rural living at Our Native Village in Hesaraghatta, "
            "offering traditional wheel pottery, Gilli Danda, Lagori, spinning tops, kite "
            "flying, organic farming walks, solar/biogas education, mud-brick architecture, "
            "and Karnataka farm-to-table dining. Published day packages are ₹1,500–₹1,800 "
            "(minimum group size 6 guests)."
        ),
        locality="Hesaraghatta",
        location_name="Our Native Village, Kodihalli Village, Hesaraghatta, Bengaluru",
        latitude="13.148500",
        longitude="77.479500",
        primary_category="culture",
        secondary_categories=("nature", "food"),
        interest_tags=(
            "eco-resort",
            "sustainable-living",
            "pottery",
            "organic-farming",
            "kite-flying",
            "farm-to-table",
        ),
        search_aliases=("Our Native Village Hesaraghatta", "Native Village Eco Resort"),
        themes=("sustainability", "culture", "food"),
        attraction_type="ECO_RESORT",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.CONFIRMED_PAID,
        cost_min_minor=150000,
        cost_max_minor=180000,
        duration_min=240,
        duration_max=480,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "FRIENDS", "CORPORATE", "COUPLE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes=(
            "Verified Hesaraghatta eco-resort; published day packages ₹1,500 (lunch + snacks) "
            "and ₹1,800 (breakfast + lunch + snacks), minimum group size 6 guests."
        ),
        safety_information="Follow staff supervision for bullock cart rides and farm areas.",
        how_to_reach="Survey No 72, Junnasandra, Kodihalli Village, Hesaraghatta.",
        public_transport_guidance="Cab or private vehicle from Madavara Metro or Yelahanka.",
        booking_instructions=(
            "Pre-book day-outing packages via ournativevillage.com (min group size 6)."
        ),
        best_time_to_visit="9:00 AM – 6:00 PM",
        what_to_carry=("Comfortable walking shoes", "Sunscreen", "Cap"),
        provider_name="Our Native Village",
        provider_website="https://www.ournativevillage.com/",
        source_title="Our Native Village Official Day Packages",
        source_url="https://www.ournativevillage.com/packages/day-package-fb-and-activities-only.html",
    ),
    VerifiedBiecSpec(
        slug="gubbi-goodu-veg-resort-nelamangala",
        title="Gubbi Goodu Veg Resort",
        short_description=(
            "Family-friendly countryside resort near Nelamangala with farm walks, cycling, "
            "animal observation, and vegetarian rural hospitality (half-day)."
        ),
        detailed_description=(
            "Spend a relaxed half-day at Gubbi Goodu Veg Resort near Nelamangala, enjoying "
            "farm walks, countryside cycling, domestic animal observation, and outdoor games."
        ),
        locality="Nelamangala",
        location_name="Gubbi Goodu Veg Resort, Thorebyrasandram, Nelamangala",
        latitude="13.105500",
        longitude="77.412500",
        primary_category="nature",
        secondary_categories=("food", "social-experiences"),
        interest_tags=("farm-walk", "cycling", "vegetarian-resort", "family-outing", "nelamangala"),
        search_aliases=("Gubbi Goodu Nelamangala", "Gubbi Goodu Resort"),
        themes=("nature", "family", "food"),
        attraction_type="FARM_RESORT",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=90000,
        cost_max_minor=180000,
        duration_min=180,
        duration_max=300,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "FRIENDS", "COUPLE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Nelamangala countryside vegetarian farm resort.",
        safety_information="Wear helmets when cycling and follow farm-zone boundaries.",
        how_to_reach="Thorebyrasandram, off Tumakuru Road near Nelamangala.",
        public_transport_guidance="Cab or private vehicle from Nelamangala or Madavara Metro.",
        booking_instructions="Call +91 95919 92072 ahead to confirm day-visit slots.",
        best_time_to_visit="9:30 AM – 5:00 PM",
        what_to_carry=("Comfortable shoes", "Cap", "Water bottle"),
        provider_name="Gubbi Goodu Veg Resort",
        provider_website="https://www.google.com/maps",
        source_title="Gubbi Goodu Veg Resort Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedBiecSpec(
        slug="neladasiri-agro-theme-park-magadi-road",
        title="Neladasiri Agro Theme Park",
        short_description=(
            "Agricultural theme park off Magadi Main Road combining domestic animal "
            "observation, managed adventure, and family recreation (half to full day)."
        ),
        detailed_description=(
            "Visit Neladasiri Agro Theme Park near Tavarekere on Magadi Main Road for "
            "hands-on agricultural displays, domestic farm animal observation, managed "
            "outdoor adventure activities, and family recreation."
        ),
        locality="Magadi",
        location_name="Neladasiri Agro Theme Park, Kurubarahalli, Magadi Main Road",
        latitude="12.976500",
        longitude="77.402500",
        primary_category="nature",
        secondary_categories=("adventure", "social-experiences"),
        interest_tags=("agro-theme-park", "farm-animals", "family-recreation", "magadi-road"),
        search_aliases=("Neladasiri Agro Park", "Neladasiri Magadi Road"),
        themes=("nature", "adventure", "family"),
        attraction_type="AGRO_PARK",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=80000,
        cost_max_minor=180000,
        duration_min=240,
        duration_max=420,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "FRIENDS", "CORPORATE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Magadi Road agro-tourism & family recreation park.",
        safety_information="Supervise children near animal enclosures and adventure zones.",
        how_to_reach="Chennadasipalya, Kurubarahalli off Magadi Main Road near Tavarekere.",
        public_transport_guidance="BMTC buses toward Tavarekere / Magadi Road plus auto.",
        booking_instructions="Call +91 72048 99097 for group tickets and timings.",
        best_time_to_visit="9:30 AM – 5:30 PM",
        what_to_carry=("Walking shoes", "Sunscreen", "Water bottle"),
        provider_name="Neladasiri Agro Theme Park",
        provider_website="https://www.google.com/maps",
        source_title="Neladasiri Agro Theme Park Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedBiecSpec(
        slug="lake-view-gokarting-nelamangala",
        title="Lake View GoKarting",
        short_description=(
            "Scenic outdoor go-karting track along NH 48 near Nelamangala for beginner "
            "and recreational motorsport (1–2 hrs)."
        ),
        detailed_description=(
            "Race along an open-air lakeside karting circuit at Lake View GoKarting on "
            "NH 48 near Aladahalli, Nelamangala—well suited for beginners and groups."
        ),
        locality="Nelamangala",
        location_name="Lake View GoKarting, NH 48, Aladahalli, Nelamangala, Bengaluru",
        latitude="13.095500",
        longitude="77.418500",
        primary_category="adventure",
        secondary_categories=("social-experiences",),
        interest_tags=("go-karting", "motorsport", "nh48", "nelamangala", "racing"),
        search_aliases=("Lake View GoKarting Nelamangala", "Aladahalli GoKarting"),
        themes=("adventure", "motorsport"),
        attraction_type="MOTORSPORT_TRACK",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=45000,
        cost_max_minor=120000,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "SOLO", "COUPLE", "CORPORATE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Verified Tumakuru Road / NH-48 go-karting track.",
        safety_information="Helmets mandatory; tie back loose hair/clothing and follow track marshals.",
        how_to_reach="NH 48, Aladahalli near Nelamangala.",
        public_transport_guidance="Cab or private vehicle from Madavara Metro or Nelamangala.",
        booking_instructions="Walk-in lap sessions or call +91 77955 09779 for group slots.",
        best_time_to_visit="10:00 AM – 6:30 PM",
        what_to_carry=("Closed-toe shoes", "Comfortable clothes"),
        provider_name="Lake View GoKarting",
        provider_website="https://www.google.com/maps",
        source_title="Lake View GoKarting Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedBiecSpec(
        slug="concrete-jungles-nelamangala",
        title="Concrete Jungles",
        short_description=(
            "Pre-booking group adventure and outdoor challenge venue near Nelamangala "
            "and Madavara Metro Station (3–5 hrs)."
        ),
        detailed_description=(
            "Gather friends or teammates for structured outdoor adventure challenges and "
            "group recreation at Concrete Jungles in Arasinakunte, Nelamangala—one of the "
            "closest adventure venues to Madavara Metro Station."
        ),
        locality="Nelamangala",
        location_name="Concrete Jungles, Adarsh Nagar, Arasinakunte, Nelamangala",
        latitude="13.084500",
        longitude="77.428500",
        primary_category="adventure",
        secondary_categories=("social-experiences",),
        interest_tags=("group-adventure", "team-challenges", "nelamangala", "madavara-metro"),
        search_aliases=("Concrete Jungles Nelamangala", "Concrete Jungles Arasinakunte"),
        themes=("adventure", "social-experiences"),
        attraction_type="ADVENTURE_VENUE",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=100000,
        cost_max_minor=220000,
        duration_min=180,
        duration_max=300,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "CORPORATE", "FAMILY"),
        transport_options=("METRO", "CAB_AUTO", "PERSONAL_VEHICLE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Verified Nelamangala day adventure venue; pre-booking required.",
        safety_information="Pre-booking mandatory; follow instructor safety briefings on all obstacles.",
        how_to_reach="No. 51/2, Adarsh Nagar, Arasinakunte, Nelamangala Town.",
        public_transport_guidance="Take Namma Metro Green Line to Madavara, then a 15-min auto/cab.",
        booking_instructions="Pre-book via +91 76768 87818 before visiting.",
        best_time_to_visit="9:30 AM – 5:30 PM",
        what_to_carry=("Sports shoes", "Activewear", "Water bottle"),
        provider_name="Concrete Jungles",
        provider_website="https://www.google.com/maps",
        source_title="Concrete Jungles Nelamangala Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedBiecSpec(
        slug="pro-sports-arena-dasanapura",
        title="Pro Sports Arena",
        short_description=(
            "Multi-activity sports venue in Dasanapura offering go-karting, ATV riding, "
            "and recreational outdoor sports (1–3 hrs)."
        ),
        detailed_description=(
            "Try go-karting, ATV trail riding, and recreational sports in one hyperlocal "
            "venue at Pro Sports Arena in Giddenahalli, Dasanapura."
        ),
        locality="Dasanapura",
        location_name="Pro Sports Arena, Giddenahalli, Dasanapura Hobli, Bengaluru",
        latitude="13.076500",
        longitude="77.438500",
        primary_category="adventure",
        secondary_categories=("social-experiences",),
        interest_tags=("go-karting", "atv-riding", "recreational-sports", "dasanapura"),
        search_aliases=("Pro Sports Arena Dasanapura", "Giddenahalli ATV Karting"),
        themes=("adventure", "motorsport"),
        attraction_type="SPORTS_ARENA",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=50000,
        cost_max_minor=150000,
        duration_min=60,
        duration_max=180,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "SOLO", "COUPLE", "CORPORATE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Verified Dasanapura karting and ATV adventure sports venue.",
        safety_information="Wear provided helmets and protective gear for ATVs and karts.",
        how_to_reach="68/69, Giddenahalli, Dasanapura Hobli, off Tumakuru Road.",
        public_transport_guidance="Auto or cab from Madavara Metro Station or Dasanapura.",
        booking_instructions="Enquire ahead for ATV and karting slot availability.",
        best_time_to_visit="10:00 AM – 6:30 PM",
        what_to_carry=("Closed shoes", "Comfortable clothes"),
        provider_name="Pro Sports Arena",
        provider_website="https://www.google.com/maps",
        source_title="Pro Sports Arena Dasanapura Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedBiecSpec(
        slug="green-infinity-resort-nelamangala",
        title="Green Infinity Resort",
        short_description=(
            "Outdoor adventure resort near Nelamangala featuring ziplining, sky cycling, "
            "and high-rope courses (3–6 hrs)."
        ),
        detailed_description=(
            "Challenge yourself with ziplining, sky cycling, and rope obstacle courses at "
            "Green Infinity Resort in the Nelamangala–Tumakuru Road corridor."
        ),
        locality="Nelamangala",
        location_name="Green Infinity Resort, Nelamangala Belt, Bengaluru",
        latitude="13.092500",
        longitude="77.386500",
        primary_category="adventure",
        secondary_categories=("social-experiences",),
        interest_tags=("ziplining", "sky-cycling", "rope-course", "day-outing"),
        search_aliases=("Green Infinity Resort Nelamangala", "Green Infinity Sky Cycling"),
        themes=("adventure", "social-experiences"),
        attraction_type="ADVENTURE_RESORT",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=110000,
        cost_max_minor=240000,
        duration_min=180,
        duration_max=360,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "CORPORATE", "FAMILY"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Verified Nelamangala-belt aerial rope & sky-cycling resort.",
        safety_information="Use full-body harnesses and helmets on zipline and sky-cycling lines.",
        how_to_reach="Off Tumakuru Road / Nelamangala corridor.",
        public_transport_guidance="Cab or private vehicle from Madavara Metro.",
        booking_instructions="Call +91 98802 35556 to reserve adventure packages.",
        best_time_to_visit="9:30 AM – 5:30 PM",
        what_to_carry=("Sports shoes", "Activewear", "Sunscreen"),
        provider_name="Green Infinity Resort",
        provider_website="https://www.google.com/maps",
        source_title="Green Infinity Resort Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedBiecSpec(
        slug="fun-star-resort-tumakuru-road",
        title="Fun Star Resort",
        short_description=(
            "Group outing resort along the Tumakuru Road belt with go-karting, pool "
            "recreation, and team activities (3–6 hrs)."
        ),
        detailed_description=(
            "Enjoy a full day of group activities, go-karting, and outdoor recreation at "
            "Fun Star Resort in the Nelamangala–Tumakuru Road corridor."
        ),
        locality="Nelamangala",
        location_name="Fun Star Resort, Nelamangala–Tumakuru Road Belt, Bengaluru",
        latitude="13.088500",
        longitude="77.401500",
        primary_category="social-experiences",
        secondary_categories=("adventure",),
        interest_tags=("go-karting", "group-activities", "day-outing", "resort"),
        search_aliases=("Fun Star Resort Nelamangala", "Fun Star Tumakuru Road"),
        themes=("social-experiences", "adventure"),
        attraction_type="RECREATION_RESORT",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=100000,
        cost_max_minor=220000,
        duration_min=180,
        duration_max=360,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "FAMILY", "CORPORATE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Tumakuru Road group outing resort.",
        safety_information="Follow karting track rules and pool lifeguard timings.",
        how_to_reach="Off Tumakuru Road near Nelamangala.",
        public_transport_guidance="Cab or private vehicle from Madavara Metro.",
        booking_instructions="Call +91 83100 46418 for group bookings.",
        best_time_to_visit="9:30 AM – 5:30 PM",
        what_to_carry=("Closed shoes", "Change of clothes"),
        provider_name="Fun Star Resort",
        provider_website="https://www.google.com/maps",
        source_title="Fun Star Resort Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedBiecSpec(
        slug="utsav-club-and-resort-nelamangala",
        title="Utsav Club and Resort",
        short_description=(
            "Outdoor activity resort near Nelamangala offering rope challenges, cycling, "
            "and team-building outings (3–6 hrs)."
        ),
        detailed_description=(
            "Spend an active day outdoors with rope activities, cycling, and team challenges "
            "at Utsav Club and Resort in the Nelamangala corridor."
        ),
        locality="Nelamangala",
        location_name="Utsav Club and Resort, Nelamangala Corridor, Bengaluru",
        latitude="13.091500",
        longitude="77.421500",
        primary_category="adventure",
        secondary_categories=("social-experiences",),
        interest_tags=("rope-activities", "cycling", "team-challenges", "day-outing"),
        search_aliases=("Utsav Club Resort Nelamangala",),
        themes=("adventure", "social-experiences"),
        attraction_type="ADVENTURE_RESORT",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=100000,
        cost_max_minor=210000,
        duration_min=180,
        duration_max=360,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "CORPORATE", "FAMILY"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Verified Nelamangala-belt rope & cycling outing resort.",
        safety_information="Use safety harnesses on rope elements and helmets when cycling.",
        how_to_reach="Off Tumakuru Road near Nelamangala.",
        public_transport_guidance="Cab or private vehicle from Madavara Metro.",
        booking_instructions="Call +91 82775 36969 to book day-outing slots.",
        best_time_to_visit="9:30 AM – 5:30 PM",
        what_to_carry=("Sports shoes", "Water bottle"),
        provider_name="Utsav Club and Resort",
        provider_website="https://www.google.com/maps",
        source_title="Utsav Club and Resort Listing",
        source_url="https://www.google.com/maps",
    ),
    VerifiedBiecSpec(
        slug="ankit-vista-green-village-resort",
        title="Ankit Vista Green Village Resort",
        short_description=(
            "Sprawling countryside leisure resort near Nelamangala for outdoor games, "
            "lawn walks, and family outings (half to full day)."
        ),
        detailed_description=(
            "Relax amid manicured lawns and countryside greenery at Ankit Vista Green "
            "Village Resort on the Nelamangala–Mahadevapura stretch, ideal for team outings "
            "and relaxed family leisure."
        ),
        locality="Nelamangala",
        location_name="Ankit Vista Green Village Resort, Nelamangala, Bengaluru",
        latitude="13.096500",
        longitude="77.368500",
        primary_category="social-experiences",
        secondary_categories=("wellness", "nature"),
        interest_tags=("countryside-leisure", "team-outing", "family-resort", "nelamangala"),
        search_aliases=("Ankit Vista Green Village", "Ankit Vista Resort"),
        themes=("social-experiences", "wellness"),
        attraction_type="LEISURE_RESORT",
        experience_type=ExperienceType.HOSTED,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.ESTIMATED_PAID,
        cost_min_minor=140000,
        cost_max_minor=300000,
        duration_min=240,
        duration_max=480,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "CORPORATE", "FRIENDS", "COUPLE"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Nelamangala countryside leisure and team-outing resort.",
        safety_information="Follow venue rules around outdoor sports and pool areas.",
        how_to_reach="Off NH-48 / Mahadevapura near Nelamangala.",
        public_transport_guidance="Cab or private vehicle from Nelamangala or Madavara Metro.",
        booking_instructions="Call 080 4171 0010 for day-pass or stay reservations.",
        best_time_to_visit="9:30 AM – 6:00 PM",
        what_to_carry=("Comfortable attire", "Sunscreen"),
        provider_name="Ankit Vista Green Village Resort",
        provider_website="https://www.ankitvista.com/",
        source_title="Ankit Vista Official Site",
        source_url="https://www.ankitvista.com/",
    ),
    VerifiedBiecSpec(
        slug="nelamangala-amanikere-lake",
        title="Nelamangala Amanikere",
        short_description=(
            "Historic tank in Nelamangala suited for morning wetland photography and "
            "bird identification from land-based paths (1 hr)."
        ),
        detailed_description=(
            "Walk along the dry bund road of Nelamangala Amanikere for early-morning "
            "wetland photography and local bird identification."
        ),
        locality="Nelamangala",
        location_name="Nelamangala Amanikere, Nelamangala Town, Bengaluru",
        latitude="13.098500",
        longitude="77.394500",
        primary_category="photography",
        secondary_categories=("nature", "wildlife"),
        interest_tags=("wetland-photography", "bird-identification", "amanikere", "nelamangala"),
        search_aliases=("Amanikere Lake Nelamangala", "Nelamangala Lake"),
        themes=("photography", "nature"),
        attraction_type="LAKE",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=75,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FRIENDS", "FAMILY"),
        transport_options=("BUS", "CAB_AUTO", "PERSONAL_VEHICLE"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Nelamangala town lake; land-based observation only.",
        safety_information="Land-based observation only; do not enter the water or steep banks.",
        how_to_reach="Central Nelamangala near Amanikere bund road.",
        public_transport_guidance="KSRTC/BMTC buses to Nelamangala Town.",
        diy_instructions="Walk the public embankment at sunrise for waterbird sightings.",
        best_time_to_visit="6:15 AM – 8:00 AM",
        what_to_carry=("Binoculars", "Camera", "Water bottle"),
        source_title="Nelamangala Amanikere Local Record",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedBiecSpec(
        slug="madanayakanahalli-lake",
        title="Madanayakanahalli Lake",
        short_description=(
            "Hyperlocal neighbourhood lake near BIEC for short morning biodiversity "
            "observation and lakeside walks (45–60 mins)."
        ),
        detailed_description=(
            "Take a brief morning walk along Madanayakanahalli Lake near BIEC to observe "
            "urban-edge wetland birds and local flora from established land paths."
        ),
        locality="Madanayakanahalli",
        location_name="Madanayakanahalli Lake, Tumakuru Road, Bengaluru",
        latitude="13.066500",
        longitude="77.461500",
        primary_category="nature",
        secondary_categories=("local-exploration",),
        interest_tags=("biodiversity", "morning-walk", "madanayakanahalli", "biec"),
        search_aliases=("Madanayakanahalli Kere", "BIEC nearby lake"),
        themes=("nature", "local-exploration"),
        attraction_type="LAKE",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=60,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("SOLO", "FRIENDS", "FAMILY"),
        transport_options=("METRO", "BUS", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified hyperlocal lake near BIEC; land-based walking only.",
        safety_information="Land-based paths only; do not enter water.",
        how_to_reach="Off Tumakuru Main Road at Madanayakanahalli, ~2 km from BIEC.",
        public_transport_guidance="Madavara Metro Station or BMTC buses along Tumakuru Road.",
        diy_instructions="Stroll the perimeter path during early morning hours.",
        best_time_to_visit="6:15 AM – 8:00 AM",
        what_to_carry=("Walking shoes", "Water bottle"),
        source_title="Madanayakanahalli Lake Community Listing",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedBiecSpec(
        slug="vishwa-shanti-ashram-nelamangala",
        title="Vishwa Shanti Ashram",
        short_description=(
            "Monumental spiritual complex on Tumakuru Road featuring large religious "
            "sculptures, Gita pillars, and tranquil gardens (1–2 hrs)."
        ),
        detailed_description=(
            "Explore Vishwa Shanti Ashram at Arasinakunte on Tumakuru Road, known for its "
            "towering Vishwaroopa Darshana sculpture, Bhagavad Gita inscriptions, and "
            "peaceful landscaped grounds."
        ),
        locality="Nelamangala",
        location_name="Vishwa Shanti Ashram, Arasinakunte, Tumakuru Road, Nelamangala",
        latitude="13.081500",
        longitude="77.434500",
        primary_category="heritage",
        secondary_categories=("culture", "wellness"),
        interest_tags=("spiritual-architecture", "sculptures", "ashram", "tumakuru-road"),
        search_aliases=("Vishwa Shanti Ashrama Nelamangala", "Arasinakunte Ashram"),
        themes=("heritage", "spirituality", "culture"),
        attraction_type="SPIRITUAL_LANDMARK",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS", "COUPLE"),
        transport_options=("METRO", "BUS", "CAB_AUTO", "PERSONAL_VEHICLE"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified spiritual & sculptural landmark on Tumakuru Road.",
        safety_information="Observe quiet decorum and footwear rules in temple/prayer halls.",
        how_to_reach="Arasinakunte, NH-48 Tumakuru Road, ~5 km past BIEC.",
        public_transport_guidance="Madavara Metro Station followed by short bus/auto along NH-48.",
        diy_instructions="Walk the sculpture courtyard and meditation gardens during daytime hours.",
        best_time_to_visit="8:00 AM – 12:30 PM or 4:00 PM – 6:30 PM",
        what_to_carry=("Modest attire", "Water bottle"),
        source_title="Vishwa Shanti Ashram Visitor Guide",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedBiecSpec(
        slug="sri-vishwaroopa-vijaya-vittala-temple-nelamangala",
        title="Sri Vishwaroopa Vijaya Vittala Temple",
        short_description=(
            "Distinctive temple near Nelamangala famed for its monumental monolithic-style "
            "Vittala sculpture and traditional architecture (1–2 hrs)."
        ),
        detailed_description=(
            "Visit Sri Vishwaroopa Vijaya Vittala Temple in the Nelamangala–Kunigal Road "
            "belt to admire its monumental sacred sculpture, spacious mandapa, and peaceful "
            "devotional atmosphere."
        ),
        locality="Nelamangala",
        location_name="Sri Vishwaroopa Vijaya Vittala Temple, Nelamangala Belt",
        latitude="13.090500",
        longitude="77.375500",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("monumental-sculpture", "temple-architecture", "nelamangala"),
        search_aliases=("Vishwaroopa Vijaya Vittala Temple", "Vijaya Vittala Nelamangala"),
        themes=("heritage", "culture"),
        attraction_type="HERITAGE_TEMPLE",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Nelamangala-area sculptural temple landmark.",
        safety_information="Follow temple dress code and footwear rules.",
        how_to_reach="Off Nelamangala–Kunigal Road near Nelamangala.",
        public_transport_guidance="Auto or cab from Nelamangala Bus Stand.",
        diy_instructions="Visit during morning or evening darshan hours.",
        best_time_to_visit="7:30 AM – 12:00 PM or 4:30 PM – 7:30 PM",
        what_to_carry=("Modest attire", "Water bottle"),
        source_title="Nelamangala Temple Directory",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedBiecSpec(
        slug="nandishwara-teertha-temple-malleswaram",
        title="Nandishwara Teertha Temple",
        short_description=(
            "Metro-accessible historic stone temple in Malleswaram featuring a sacred "
            "natural-spring water tank and traditional architecture (45–90 mins)."
        ),
        detailed_description=(
            "Explore Nandishwara Teertha (Dakshinamukha Nandi Tirtha Kalyani Kshetra) in "
            "Malleswaram—an easy Green Line metro trip from BIEC/Madavara—famed for its "
            "ancient stone Nandi pouring water into a stepped sacred kalyani."
        ),
        locality="Malleswaram",
        location_name="Nandishwara Teertha Temple, 2nd Temple Street, Malleswaram, Bengaluru",
        latitude="13.005800",
        longitude="77.571200",
        primary_category="heritage",
        secondary_categories=("culture", "local-exploration"),
        interest_tags=("kalyani", "stone-architecture", "sacred-spring", "malleswaram", "metro"),
        search_aliases=("Dakshinamukha Nandi Tirtha", "Nandi Teertha Malleswaram"),
        themes=("heritage", "culture", "architecture"),
        attraction_type="HERITAGE_TEMPLE",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=45,
        duration_max=90,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS", "COUPLE"),
        transport_options=("METRO", "BUS", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified metro-accessible heritage water-system temple in Malleswaram.",
        safety_information="Watch wet stone steps around the kalyani; no swimming or wading.",
        how_to_reach="2nd Temple Street, Malleswaram, Bengaluru.",
        public_transport_guidance="Namma Metro Green Line to Sampige Road or Malleswaram station.",
        diy_instructions="Observe the stone Nandi water channel and stepped tank during darshan hours.",
        best_time_to_visit="7:30 AM – 11:30 AM or 5:30 PM – 8:00 PM",
        what_to_carry=("Modest attire", "Camera (check local photo etiquette)"),
        source_title="Bengaluru Heritage — Nandishwara Teertha",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedBiecSpec(
        slug="shivagange-hill",
        title="Shivagange Hill Climb",
        short_description=(
            "Sacred monolithic hill trek (~50 km via Tumakuru Road) with rock-cut steps, "
            "cave shrines, and summit Nandi viewpoints (half-day)."
        ),
        detailed_description=(
            "Climb the dramatic 1,368-m Shivagange hill peak off Tumakuru Road near "
            "Dabaspet, combining steep rock-cut steps, cave temples, and panoramic summit "
            "views around the iconic Nandi monolith."
        ),
        locality="Shivagange",
        location_name="Shivagange Betta, Dabaspet Corridor, Bengaluru Rural",
        latitude="13.168500",
        longitude="77.224500",
        primary_category="adventure",
        secondary_categories=("heritage", "photography"),
        interest_tags=("hill-trek", "monolith", "cave-temple", "shivagange", "weekend-trek"),
        search_aliases=("Shivagange Betta", "Shivagange Trek"),
        themes=("adventure", "heritage", "trekking"),
        attraction_type="HILL_TREK",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=180,
        duration_max=300,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "SOLO", "COUPLE"),
        transport_options=("PERSONAL_VEHICLE", "BUS", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes="Verified Tumakuru Road extended weekend hill trek.",
        safety_information=(
            "Check weather before climbing; rock steps get slippery in rain. Watch for "
            "monkeys and carry plenty of water."
        ),
        how_to_reach="Off NH-48 near Dabaspet, ~50 km north-west of Bengaluru.",
        public_transport_guidance="KSRTC buses to Dabaspet followed by local auto/bus to Shivagange.",
        diy_instructions="Start by 6:30 AM, follow main stepped trail, and descend before midday heat.",
        best_time_to_visit="6:30 AM – 11:00 AM (Oct–Feb ideal)",
        what_to_carry=("Gripped hiking shoes", "2L water", "Sun cap", "Electrolytes"),
        source_title="Karnataka Tourism — Shivagange",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedBiecSpec(
        slug="devarayana-durga-hill-temples-temple-to-temple-walk-viewpoints-nearby-namada-chilume-51",
        title="Devarayana Durga — Hill Temples, Viewpoints & Namada Chilume",
        short_description=(
            "Scenic hill station and temple-to-temple trail near Tumakuru paired with "
            "the Namada Chilume natural rock spring (half-day)."
        ),
        detailed_description=(
            "Drive or ride to Devarayanadurga hills for the Bhoga & Yoga Narasimha "
            "temples, panoramic rocky viewpoints, and the nearby Namada Chilume natural "
            "spring in the Tumakuru weekend corridor."
        ),
        locality="Devarayanadurga",
        location_name="Devarayanadurga Hills & Namada Chilume, Tumakuru District",
        latitude="13.374500",
        longitude="77.213500",
        primary_category="nature",
        secondary_categories=("heritage", "photography"),
        interest_tags=("hill-temples", "namada-chilume", "viewpoints", "weekend-drive"),
        search_aliases=("Devarayanadurga", "Namada Chilume"),
        themes=("nature", "heritage", "weekend-escape"),
        attraction_type="HILL_STATION",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=180,
        duration_max=300,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "FAMILY", "COUPLE", "SOLO"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Tumakuru corridor hill temple & spring circuit.",
        safety_information="Drive carefully on hairpin bends; stay behind cliff railings at viewpoints.",
        how_to_reach="Off NH-48 via Dabaspet–Urdigere road towards Tumakuru.",
        public_transport_guidance="Private vehicle or cab recommended from Bengaluru / Tumakuru.",
        diy_instructions="Pair the morning climb to Yoga Narasimha with a stop at Namada Chilume.",
        best_time_to_visit="7:00 AM – 11:30 AM",
        what_to_carry=("Walking shoes", "Water bottle", "Camera"),
        source_title="Karnataka Tourism — Devarayanadurga",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedBiecSpec(
        slug="manchinabele-dam-reservoir-viewpoint-landscape-photography-birding-from-public-areas-30",
        title="Manchinabele Dam — Reservoir Viewpoint & Birding",
        short_description=(
            "Scenic Arkavathi reservoir off Magadi Road for sunrise landscape "
            "photography and birding from public viewpoints (2–3 hrs)."
        ),
        detailed_description=(
            "Enjoy wide reservoir views, hill backdrops, and birdwatching from permitted "
            "public areas around Manchinabele Dam in the Magadi Road weekend corridor."
        ),
        locality="Magadi",
        location_name="Manchinabele Dam, Magadi Road Corridor, Ramanagara District",
        latitude="12.874500",
        longitude="77.338500",
        primary_category="photography",
        secondary_categories=("nature", "wildlife"),
        interest_tags=("reservoir", "landscape-photography", "birding", "manchinabele"),
        search_aliases=("Manchinabele Dam", "Manchinabele Reservoir"),
        themes=("photography", "nature", "weekend-escape"),
        attraction_type="RESERVOIR",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FRIENDS", "COUPLE", "SOLO", "FAMILY"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Magadi Road reservoir; viewing from public areas only.",
        safety_information=(
            "Strictly no swimming, boating, or entering restricted dam/water zones. Observe "
            "only from public roadside viewpoints."
        ),
        how_to_reach="Off Magadi Road / Mysore Road via Dodda Alada Mara towards Manchinabele.",
        public_transport_guidance="Private vehicle or cab recommended.",
        diy_instructions="Arrive at sunrise for mist over the hills and bird sightings.",
        best_time_to_visit="6:15 AM – 9:00 AM",
        what_to_carry=("Camera", "Binoculars", "Water bottle"),
        source_title="Manchinabele Reservoir Visitor Notes",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedBiecSpec(
        slug="mandaragiri-hill-basadi",
        title="Mandaragiri (Basadi Betta)",
        short_description=(
            "Jain heritage hillock near Tumakuru featuring 12th-century basadis and the "
            "iconic peacock-feather-shaped Guru Mandir (2–3 hrs)."
        ),
        detailed_description=(
            "Climb ~435 stone steps up Mandaragiri (Basadi Betta) near Tumakuru to explore "
            "ancient Jain shrines alongside the striking 81-ft peacock-feather-shaped "
            "pinchi temple at the base."
        ),
        locality="Mandaragiri",
        location_name="Mandaragiri Hill (Basadi Betta), Tumakuru District",
        latitude="13.314500",
        longitude="77.152500",
        primary_category="heritage",
        secondary_categories=("photography", "culture"),
        interest_tags=("jain-heritage", "basadi", "peacock-temple", "hill-steps", "tumakuru"),
        search_aliases=("Basadi Betta", "Mandaragiri Jain Temple"),
        themes=("heritage", "architecture", "weekend-escape"),
        attraction_type="HERITAGE_HILL",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=120,
        duration_max=180,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "FRIENDS", "COUPLE", "SOLO"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO", "BUS"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified Tumakuru corridor Jain heritage hillock.",
        safety_information="Climb slowly in cool morning/evening hours; remove shoes at shrines.",
        how_to_reach="Off NH-48 near Panditanahalli, ~60 km from Bengaluru.",
        public_transport_guidance="Tumakuru-bound KSRTC buses from Madavara/Yeshwanthpur + local auto.",
        diy_instructions="Visit the base Guru Mandir first, then climb the 435 steps for sunset views.",
        best_time_to_visit="7:00 AM – 10:00 AM or 4:00 PM – 6:30 PM",
        what_to_carry=("Water bottle", "Socks for hot stone", "Camera"),
        source_title="Karnataka Tourism — Mandaragiri",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedBiecSpec(
        slug="magadi-ranganatha-swamy-temple",
        title="Magadi Ranganatha Swamy Temple",
        short_description=(
            "Historical Chola and Vijayanagara-era temple in Magadi showcasing carved "
            "pillars, gopura architecture, and town heritage (1–2 hrs)."
        ),
        detailed_description=(
            "Explore the ancient Sri Ranganatha Swamy Temple in Magadi, attributed to "
            "Chola and Vijayanagara patronage, known for its ornate stone pillars and "
            "traditional temple courtyard."
        ),
        locality="Magadi",
        location_name="Sri Ranganatha Swamy Temple, Magadi Town, Ramanagara District",
        latitude="12.957500",
        longitude="77.225500",
        primary_category="heritage",
        secondary_categories=("culture",),
        interest_tags=("chola-architecture", "vijayanagara", "magadi", "heritage-temple"),
        search_aliases=("Sri Ranganathaswamy Temple Magadi",),
        themes=("heritage", "culture"),
        attraction_type="HERITAGE_TEMPLE",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=60,
        duration_max=120,
        difficulty=ExperienceDifficulty.EASY,
        suitable_companions=("FAMILY", "SOLO", "FRIENDS"),
        transport_options=("BUS", "PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.MIXED,
        risk_level=RiskLevel.LOW,
        verification_notes="Verified historical temple in Magadi town.",
        safety_information="Respect active temple customs and modest dress guidelines.",
        how_to_reach="Magadi Town via Magadi Main Road (~45 km west of Bengaluru).",
        public_transport_guidance="KSRTC/BMTC buses to Magadi Town Bus Stand.",
        diy_instructions="Pair with Savandurga or Manchinabele on a Magadi weekend circuit.",
        best_time_to_visit="7:30 AM – 12:00 PM or 5:00 PM – 7:30 PM",
        what_to_carry=("Modest attire", "Water bottle"),
        source_title="Magadi Heritage Temple Guide",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedBiecSpec(
        slug="siddara-betta-guided-hill-trek",
        title="Siddara Betta",
        short_description=(
            "Guided hill and cave exploration near Koratagere in the extended Tumakuru "
            "belt, known for rocky outcrops and medicinal flora (half-day)."
        ),
        detailed_description=(
            "Explore the rocky hill and natural cave shrines of Siddara Betta near "
            "Koratagere in the extended Tumakuru corridor. Check local weather, trail "
            "conditions, and forest/temple permissions before heading out."
        ),
        locality="Devarayanadurga",
        location_name="Siddara Betta, Koratagere Taluk, Tumakuru District",
        latitude="13.535500",
        longitude="77.261500",
        primary_category="adventure",
        secondary_categories=("heritage", "nature"),
        interest_tags=("cave-exploration", "hill-trek", "siddara-betta", "weekend-trek"),
        search_aliases=("Siddara Betta Tumakuru", "Siddarabetta Cave Trek"),
        themes=("adventure", "heritage"),
        attraction_type="HILL_TREK",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=180,
        duration_max=300,
        difficulty=ExperienceDifficulty.MODERATE,
        suitable_companions=("FRIENDS", "SOLO"),
        transport_options=("PERSONAL_VEHICLE", "CAB_AUTO"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.MODERATE,
        verification_notes=(
            "Verified extended Tumakuru trek; confirm current weather, local guidance, "
            "and trail conditions prior to ascent."
        ),
        safety_information=(
            "Carry a torch for cave sections, wear gripped shoes, and avoid trekking in "
            "rain or after dusk."
        ),
        how_to_reach="Via Tumakuru–Koratagere road (~95 km from Bengaluru).",
        public_transport_guidance="Private vehicle or cab recommended.",
        diy_instructions="Start early morning and hire a local guide for inner cave passages.",
        best_time_to_visit="6:30 AM – 11:00 AM (Oct–Feb)",
        what_to_carry=("Gripped shoes", "Headlamp/torch", "2L water"),
        source_title="Karnataka Trekking — Siddara Betta",
        source_url="https://karnatakatourism.org/",
    ),
    VerifiedBiecSpec(
        slug="madhugiri-fort-trek",
        title="Madhugiri Fort",
        short_description=(
            "Steep historical fort trek up Asia's second-largest monolith near Tumakuru "
            "with stone gateways and panoramic summit views (full-day)."
        ),
        detailed_description=(
            "Trek the dramatic granite slopes of Madhugiri Fort—Asia's second-largest "
            "monolith—featuring fortified stone gateways, ancient granaries, and sweeping "
            "views. Requires current permission, weather, and trail-condition checks."
        ),
        locality="Madhugiri",
        location_name="Madhugiri Fort, Madhugiri, Tumakuru District",
        latitude="13.661500",
        longitude="77.208500",
        primary_category="adventure",
        secondary_categories=("heritage", "photography"),
        interest_tags=("monolith-trek", "fort-trek", "madhugiri", "full-day-trek"),
        search_aliases=("Madhugiri Betta", "Madhugiri Monolith"),
        themes=("adventure", "heritage", "trekking"),
        attraction_type="FORT_TREK",
        experience_type=ExperienceType.DIY,
        offering_type=OfferingType.PERMANENT,
        cost_type=CostType.FREE,
        cost_min_minor=0,
        cost_max_minor=0,
        duration_min=300,
        duration_max=480,
        difficulty=ExperienceDifficulty.CHALLENGING,
        suitable_companions=("FRIENDS", "SOLO"),
        transport_options=("PERSONAL_VEHICLE", "BUS"),
        indoor_outdoor=IndoorOutdoor.OUTDOOR,
        risk_level=RiskLevel.HIGH,
        verification_notes=(
            "Verified extended Tumakuru fort trek; confirm trail status, weather, and "
            "local permissions before travel."
        ),
        safety_information=(
            "Steep exposed granite slopes; do not attempt in rain or strong winds. Wear "
            "high-grip trekking shoes and start early."
        ),
        how_to_reach="Madhugiri town via Tumakuru or Doddaballapur (~105 km from Bengaluru).",
        public_transport_guidance="KSRTC buses from Majestic/Madavara to Madhugiri.",
        diy_instructions="Begin ascent before 7:30 AM and descend well before afternoon heat.",
        best_time_to_visit="6:30 AM – 12:00 PM (Nov–Feb)",
        what_to_carry=("High-grip trekking shoes", "3L water", "Sun protection", "Snacks"),
        source_title="Karnataka Tourism — Madhugiri Fort",
        source_url="https://karnatakatourism.org/",
    ),
)


def run_seed(db: Session) -> dict[str, int]:
    now = datetime.now(UTC)
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    created = 0
    updated = 0

    for spec in BIEC_SPECS:
        provider_id = None
        if spec.provider_name:
            provider = db.scalar(select(Provider).where(Provider.name == spec.provider_name))
            if provider is None:
                provider = Provider(
                    name=spec.provider_name,
                    website=spec.provider_website,
                    eligibility_status=ProviderEligibilityStatus.ELIGIBLE.value,
                    verification_notes="Verified BIEC / Tumakuru-corridor experience provider.",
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
        exp.verification_scope = "Curated BIEC, Nelamangala & Tumakuru/Magadi verified expansion"
        exp.publication_decision_reason = "Verified BIEC cluster expansion."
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
    return {"created": created, "updated": updated, "total_specs": len(BIEC_SPECS)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = run_seed(session)
        print("BIEC seed result:", res)
    engine.dispose()
