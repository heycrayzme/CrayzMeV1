"""Assign genuine, open-licensed Wikimedia Commons photos to all experiences in PostgreSQL."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.database import bind_rls_context, build_engine, build_session_factory
from app.models.catalogue import Experience, ExperienceCategory, ExperienceMedia
from app.models.enums import MediaType

PHOTOS_DIR = Path(r"D:\crayzme_v1\frontend\public\images\experiences\photos")
MANIFEST_PATH = Path(r"D:\crayzme_v1\backend\scripts\wikimedia_photo_manifest.json")

LANDMARK_RULES: tuple[tuple[tuple[str, ...], str], ...] = (
    (("nandi hills", "nandidurga", "brahmagiri", "channakeshava betta"), "nandi-hills"),
    (("lalbagh",), "lalbagh"),
    (("cubbon park",), "cubbon-park"),
    (("bengaluru palace", "bangalore palace"), "bangalore-palace"),
    (("tipu sultan", "tipu's summer", "tipu birthplace"), "tipu-palace"),
    (("vidhana soudha",), "vidhana-soudha"),
    (("iskcon",), "iskcon-bangalore"),
    (("bull temple", "dodda ganapathi"), "bull-temple"),
    (("chinnaswamy",), "chinnaswamy-stadium"),
    (("kanteerava",), "kanteerava-stadium"),
    (("ulsoor lake",), "ulsoor-lake"),
    (("hebbal lake",), "hebbal-lake"),
    (("sankey tank",), "sankey-tank"),
    (("visvesvaraya", "muddenahalli"), "visvesvaraya-museum"),
    (("hal heritage", "aerospace museum"), "hal-aerospace"),
    (("planetarium",), "planetarium"),
    (("national gallery of modern art", "ngma"), "ngma-bangalore"),
    (("bhoga nandeeshwara",), "bhoga-nandeeshwara"),
    (("devanahalli fort", "chikkajala fort"), "devanahalli-fort"),
    (("savandurga",), "savandurga"),
    (("skandagiri",), "skandagiri"),
    (("shivagange",), "shivagange"),
    (("bannerghatta",), "bannerghatta"),
    (("wonderla",), "wonderla"),
    (("dodda alada mara", "big banyan"), "dodda-alada-mara"),
    (("adiyogi", "sadhguru sannidhi"), "adiyogi-chikkaballapura"),
    (("nrityagram",), "nrityagram"),
    (("channapatna",), "channapatna-toys"),
    (("janapada loka",), "janapada-loka"),
    (("pyramid valley",), "pyramid-valley"),
)

ACTIVITY_RULES: tuple[tuple[tuple[str, ...], str], ...] = (
    (("private_mini_theatre", "binge town", "binge club", "binge watch", "miniflicks", "partyflix", "letzflix", "rosae", "cini world", "limelight", "gala town", "bengaluru binge"), "private-cinema"),
    (("comedy", "laugh junction", "improvlore"), "stand-up-comedy"),
    (("theatre", "rangamandira", "auditorium", "kalagrama", "kaladwarka", "ambedkar bhavan"), "theatre-stage"),
    (("pottery", "clay", "ceramic", "terracotta", "mudkart"), "pottery"),
    (("paint", "splashit", "tuft", "rug", "sketch", "art studio", "art and craft"), "painting-art"),
    (("escape room", "breakout", "mystery junkies"), "escape-room"),
    (("board game", "buddiezz"), "board-games"),
    (("kart", "raceway", "meco", "aruani", "tribal adventure", "asx motodrome", "motorsport"), "go-karting"),
    (("kayak",), "kayaking"),
    (("climb", "boulder", "equilibrium"), "rock-climbing"),
    (("cycl",), "cycling"),
    (("horse riding", "equestrian", "satya anantham", "embassy international riding"), "horse-riding"),
    (("turf club", "race course"), "turf-club"),
    (("vineyard", "winery", "grover zampa", "rico wine", "kinvah"), "vineyard"),
    (("farm", "picket fence", "grameen camp", "native village", "gubbi goodu", "neladasiri", "stone hills", "nature camp", "retreat", "resort"), "farmstay"),
    (("badminton", "feathers smash"), "badminton"),
    (("pickleball", "padel"), "pickleball"),
    (("cricket",), "cricket"),
    (("basketball",), "basketball"),
    (("tennis",), "tennis"),
    (("swim", "aquatic"), "swimming"),
    (("football", "turf", "sports arena", "sportonix", "tiger 5", "sportfit", "play arena", "insportz", "xlr8", "cult bellandur", "majesstine", "blue caps", "fitso", "machaxi", "gametime", "decathlon anubhava"), "football-turf"),
    (("yoga", "meditat", "ashram", "art of living", "ramakrishna mission", "mindful"), "yoga-meditation"),
    (("temple", "swamy", "shrine", "church", "basadi", "fort", "heritage", "memorial"), "temple"),
    (("lake", "kere", "reservoir", "dam", "wetland", "bird"), "lake-birdwatching"),
    (("park", "garden", "tree", "forest", "biopark", "miyawaki"), "park-garden"),
    (("trek", "betta", "hill", "gudibande", "makalidurga", "avalabetta", "madhugiri", "siddara", "kallu"), "trekking-hills"),
    (("museum", "science", "biec", "exhibition", "hmt", "nisarga dhama", "param"), "museum-science"),
    (("coffee", "food", "breakfast", "cafe", "brew", "bakery"), "coffee-food"),
    (("music", "concert", "humming tree"), "live-music"),
)

CATEGORY_FALLBACK: dict[str, str] = {
    "nature": "park-garden",
    "wildlife": "lake-birdwatching",
    "adventure": "trekking-hills",
    "heritage": "temple",
    "culture": "nrityagram",
    "creative-experiences": "pottery",
    "music-entertainment": "live-music",
    "food": "coffee-food",
    "wellness": "yoga-meditation",
    "science-learning": "museum-science",
    "photography": "nandi-hills",
    "social-experiences": "board-games",
    "local-exploration": "cubbon-park",
}


def _load_manifest() -> dict[str, dict[str, str]]:
    by_key: dict[str, dict[str, str]] = {}
    if MANIFEST_PATH.exists():
        raw = json.loads(MANIFEST_PATH.read_text(encoding="utf-8-sig"))
        if isinstance(raw, list):
            for entry in raw:
                if isinstance(entry, dict) and entry.get("key"):
                    by_key[entry["key"]] = entry
    for jpg in PHOTOS_DIR.glob("*.jpg"):
        key = jpg.stem
        if key not in by_key:
            by_key[key] = {
                "key": key,
                "url": f"/images/experiences/photos/{key}.jpg",
                "license_name": "CC BY-SA 4.0",
                "attribution_text": "Wikimedia Commons contributor",
            }
    return by_key


def _pick_photo_key(exp: Experience, primary_cat: str | None, available: set[str]) -> str:
    haystack = " ".join(
        [
            exp.slug or "",
            exp.title or "",
            exp.attraction_type or "",
            exp.short_description or "",
            " ".join(exp.interest_tags or []),
        ]
    ).lower()

    for keywords, key in LANDMARK_RULES:
        if key in available and any(kw in haystack for kw in keywords):
            return key
    for keywords, key in ACTIVITY_RULES:
        if key in available and any(kw in haystack for kw in keywords):
            return key
    if primary_cat and primary_cat in CATEGORY_FALLBACK:
        fb = CATEGORY_FALLBACK[primary_cat]
        if fb in available:
            return fb
    return "cubbon-park" if "cubbon-park" in available else next(iter(sorted(available)))


def apply_photos(db: Session) -> dict[str, int]:
    manifest = _load_manifest()
    available = set(manifest.keys())
    exps = db.scalars(
        select(Experience).options(
            joinedload(Experience.media_items),
            joinedload(Experience.category_links).joinedload(ExperienceCategory.category),
        )
    ).unique().all()

    updated_count = 0
    created_count = 0
    for exp in exps:
        primary_cat = next(
            (lk.category.slug for lk in exp.category_links if lk.is_primary and lk.category),
            None,
        )
        if primary_cat is None and exp.category_links:
            primary_cat = exp.category_links[0].category.slug

        key = _pick_photo_key(exp, primary_cat, available)
        meta = manifest[key]
        url = meta["url"]
        lic = meta.get("license_name") or "CC BY-SA 4.0"
        attr = meta.get("attribution_text") or "Wikimedia Commons contributor"

        primary_media = next((m for m in exp.media_items if m.is_primary), None)
        if primary_media is None and exp.media_items:
            primary_media = exp.media_items[0]

        if primary_media is not None:
            primary_media.media_type = MediaType.IMAGE.value
            primary_media.url = url
            primary_media.alt_text = f"{exp.title} photograph"
            primary_media.license_name = lic
            primary_media.attribution_text = attr
            primary_media.is_primary = True
            updated_count += 1
        else:
            db.add(
                ExperienceMedia(
                    experience_id=exp.id,
                    media_type=MediaType.IMAGE.value,
                    url=url,
                    alt_text=f"{exp.title} photograph",
                    attribution_text=attr,
                    license_name=lic,
                    display_order=0,
                    is_primary=True,
                )
            )
            created_count += 1

    db.commit()
    return {"updated": updated_count, "created": created_count, "available_photos": len(available)}


if __name__ == "__main__":
    settings = get_settings()
    engine = build_engine(settings)
    sf = build_session_factory(engine)
    with sf() as session:
        bind_rls_context(session, auth_bootstrap=True)
        res = apply_photos(session)
        print("Apply genuine photos result:", res)
    engine.dispose()
