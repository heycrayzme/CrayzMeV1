"""Persistent Ask CRAYZ conversation service with optional AI gateway + deterministic fallback."""

import difflib
import re
from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from pydantic import Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.ai.gateway import CrayzAIGateway, sanitize_untrusted_text, strip_indirect_injection
from app.ai.schemas import ConversationalAction, LLMIntentProposal, MinimizedAIContext
from app.core.config import Settings
from app.core.database import bind_rls_context
from app.core.exceptions import AppError, ResourceNotFoundError
from app.discovery.schemas import (
    DiscoveryRecommendationRequest,
    DiscoveryRecommendationResponse,
    GuestSessionPreferences,
    StructuredDiscoveryIntent,
)
from app.discovery.service import generate_recommendations
from app.discovery.taxonomy import (
    ACTIVITY_RELATED_ACTIVITIES,
    detect_explicit_activity_phrase,
    extract_activity_intent,
    extract_theme_intent,
)
from app.models.catalogue import Category, Experience, ExperienceCategory
from app.models.discovery import (
    DiscoveryConversation,
    DiscoveryMessage,
    UserInterestAffinity,
)
from app.models.enums import IndoorOutdoor, PublicationStatus, VerificationStatus
from app.models.journeys import ExperienceVisit
from app.models.users import User, UserPreference
from app.personal_intelligence.affinity import recalculate_user_affinities
from app.personal_intelligence.service import get_personal_intelligence_summary
from app.personal_intelligence.signals import record_learning_signal
from app.schemas.common import StrictSchema

_CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "nature": ("nature", "park", "garden", "trees", "lake", "peaceful", "green", "walk"),
    "wildlife": ("wildlife", "bird", "birding", "wetland"),
    "heritage": ("heritage", "history", "palace", "temple", "fort", "monument"),
    "culture": ("culture", "cultural", "stories", "storytelling"),
    "photography": ("photo", "photography", "camera", "sunrise", "sunset"),
    "food": (
        "food",
        "coffee",
        "breakfast",
        "lunch",
        "brunch",
        "dinner",
        "veg",
        "vegetarian",
        "restaurant",
        "dining",
        "meal",
        "kaapi",
        "eat",
        "cafe",
    ),
    "creative-experiences": ("pottery", "clay", "paint", "painting", "art", "craft", "creative"),
    "science-learning": ("science", "museum", "planetarium", "space", "astronomy"),
    "wellness": ("wellness", "calm", "quiet", "relax", "mindful"),
    "local-exploration": ("local", "neighbourhood", "neighborhood", "street"),
    "adventure": ("trek", "trekking", "hike", "climb", "adventure", "adventurous"),
    "social-experiences": ("social", "pub", "nightlife", "karaoke", "board games", "meetup"),
    "music-entertainment": ("live music", "stand-up", "comedy", "theatre", "concert", "open mic"),
}

_LOCALITY_KEYWORDS: dict[str, str] = {
    "indiranagar": "Indiranagar",
    "koramangala": "Koramangala",
    "cubbon park": "Cubbon Park",
    "lalbagh": "Lalbagh",
    "jayanagar": "Jayanagar",
    "basavanagudi": "Basavanagudi",
    "malleswaram": "Malleswaram",
    "malleshwaram": "Malleswaram",
    "sadashivanagar": "Sadashivanagar",
    "basaveshwara nagar": "Basaveshwara Nagar",
    "basaveswara nagar": "Basaveshwara Nagar",
    "rajajinagar": "Rajajinagar",
    "vijayanagar": "Vijayanagar",
    "yeshwanthpur": "Yeshwanthpur",
    "mathikere": "Mathikere",
    "jalahalli": "Jalahalli",
    "sanjaynagar": "Sanjaynagar",
    "rmv 2nd stage": "Sanjaynagar",
    "seshadripuram": "Seshadripuram",
    "kodigehalli": "Kodigehalli",
    "high grounds": "High Grounds",
    "jc nagar": "JC Nagar",
    "horamavu agara": "Horamavu Agara",
    "horamavu": "Horamavu",
    "kalkere": "Kalkere",
    "nri layout": "NRI Layout",
    "hennur": "Hennur",
    "sathanur": "Sathanur",
    "hebbal kempapura": "Hebbal Kempapura",
    "kadugodi": "Kadugodi",
    "hoodi": "Hoodi",
    "brookefield": "Brookefield",
    "varthur": "Varthur",
    "kannamangala": "Kannamangala",
    "nallurahalli": "Nallurahalli",
    "ramagondanahalli": "Ramagondanahalli",
    "hagadur": "Hagadur",
    "pattandur agrahara": "Pattandur Agrahara",
    "thubarahalli": "Thubarahalli",
    "kasavanahalli": "Kasavanahalli",
    "old airport road": "Old Airport Road",
    "hoskote": "Hoskote",
    "thavarekere": "Thavarekere",
    "dandupalya": "Dandupalya",
    "kalkunte agrahara": "Kalkunte Agrahara",
    "chikka tirupathi": "Chikka Tirupathi",
    "avati": "Avati",
    "devanahalli": "Devanahalli",
    "kolar": "Kolar",
    "malur": "Malur",
    "kothanur": "Kothanur",
    "geddalahalli": "Geddalahalli",
    "byrathi": "Byrathi",
    "chikkagubbi": "Chikkagubbi",
    "kyalasanahalli": "Kyalasanahalli",
    "thanisandra": "Thanisandra",
    "kannuru": "Kannuru",
    "bagalur": "Bagalur",
    "hbr layout": "HBR Layout",
    "chelkere": "Chelkere",
    "nagenahalli": "Nagenahalli",
    "haralur": "Haralur",
    "agara": "Agara",
    "bommanahalli": "Bommanahalli",
    "sarjapur road": "Sarjapur Road",
    "singasandra": "Singasandra",
    "madiwala": "Madiwala",
    "bannerghatta road": "Bannerghatta Road",
    "bilekahalli": "Bilekahalli",
    "arekere": "Arekere",
    "konanakunte": "Konanakunte",
    "yemalur": "Yemalur",
    "kadubeesanahalli": "Kadubeesanahalli",
    "panathur": "Panathur",
    "devarabisanahalli": "Devarabisanahalli",
    "doddanekundi": "Doddanekundi",
    "kundalahalli": "Kundalahalli",
    "kodathi": "Kodathi",
    "dommasandra": "Dommasandra",
    "jakkasandra": "Jakkasandra",
    "yelahanka new town": "Yelahanka New Town",
    "allalasandra": "Allalasandra",
    "kogilu": "Kogilu",
    "rajanukunte": "Rajanukunte",
    "singanayakanahalli": "Singanayakanahalli",
    "tarunhunse": "Tarunhunse",
    "mylappanahalli": "Mylappanahalli",
    "doddajala": "Doddajala",
    "papanahalli": "Papanahalli",
    "honnenahalli": "Honnenahalli",
    "srinivaspur": "Srinivaspur",
    "nagadasanahalli": "Nagadasanahalli",
    "rachenahalli": "Rachenahalli",
    "hesaraghatta": "Hesaraghatta",
    "nrityagram": "Nrityagram",
    "girinagar": "Girinagar",
    "hanumanthanagar": "Hanumanthanagar",
    "kathriguppe": "Kathriguppe",
    "srinagar": "Srinagar",
    "hosakerehalli": "Hosakerehalli",
    "nagarbhavi": "Nagarbhavi",
    "rajarajeshwari nagar": "Rajarajeshwari Nagar",
    "rr nagar": "Rajarajeshwari Nagar",
    "gattigere": "Gattigere",
    "turahalli": "Turahalli",
    "kanakapura road": "Kanakapura Road",
    "domlur": "Domlur",
    "hal 2nd stage": "HAL 2nd Stage",
    "jeevan bima nagar": "Jeevan Bima Nagar",
    "ejipura": "Ejipura",
    "adugodi": "Adugodi",
    "chandra layout": "Chandra Layout",
    "attiguppe": "Attiguppe",
    "rpc layout": "RPC Layout",
    "hampinagar": "Hampinagar",
    "nayandahalli": "Nayandahalli",
    "kengeri": "Kengeri",
    "kommaghatta": "Kommaghatta",
    "ullala": "Ullala",
    "bharath nagar": "Bharath Nagar",
    "manchanabele": "Manchanabele",
    "neeladri nagar": "Neeladri Nagar",
    "doddathoguru": "Doddathoguru",
    "bettadasanapura": "Bettadasanapura",
    "huskur": "Huskur",
    "hosa road": "Hosa Road",
    "hebbagodi": "Hebbagodi",
    "chandapura": "Chandapura",
    "jigani": "Jigani",
    "bommasandra": "Bommasandra",
    "bannerghatta": "Bannerghatta",
    "anekal": "Anekal",
    "hulimangala": "Hulimangala",
    "kammasandra": "Kammasandra",
    "jnanabharathi": "Jnanabharathi",
    "bangalore university": "Jnanabharathi",
    "nagadevanahalli": "Nagadevanahalli",
    "dubasipalya": "Dubasipalya",
    "heelalige": "Heelalige",
    "suryanagar": "Suryanagar",
    "iggalur": "Iggalur",
    "attibele": "Attibele",
    "haragadde": "Haragadde",
    "muthanallur": "Muthanallur",
    "hennagara": "Hennagara",
    "kommasandra": "Kommasandra",
    "thally": "Thally",
    "hosur": "Hosur",
    "sarjapura": "Sarjapura",
    "gunjur": "Gunjur",
    "carmelaram": "Carmelaram",
    "sompura": "Sompura",
    "bidaraguppe": "Bidaraguppe",
    "chikkabellandur": "Chikkabellandur",
    "s. medihalli": "S. Medihalli",
    "gonighattapura": "Gonighattapura",
    "sulikunte": "Sulikunte",
    "b hosahalli": "B Hosahalli",
    "harapanahalli": "Harapanahalli",
    "koppa": "Koppa",
    "mantapa": "Mantapa",
    "kallubalu": "Kallubalu",
    "bingipura": "Bingipura",
    "harohalli": "Harohalli",
    "shivanahalli": "Shivanahalli",
    "bilwaradahalli": "Bilwaradahalli",
    "biec": "Madavara",
    "madavara": "Madavara",
    "nagasandra": "Nagasandra",
    "dasanapura": "Dasanapura",
    "makali": "Makali",
    "anchepalya": "Anchepalya",
    "chikkabidarakallu": "Chikkabidarakallu",
    "nelamangala": "Nelamangala",
    "soladevanahalli": "Soladevanahalli",
    "peenya": "Peenya",
    "madanayakanahalli": "Madanayakanahalli",
    "shivagange": "Shivagange",
    "magadi": "Magadi",
    "devarayanadurga": "Devarayanadurga",
    "mandaragiri": "Mandaragiri",
    "madhugiri": "Madhugiri",
    "kommaghatta": "Kommaghatta",
    "kumbalgodu": "Kumbalgodu",
    "kodipalya": "Kodipalya",
    "challaghatta": "Challaghatta",
    "hemmigepura": "Hemmigepura",
    "bidadi": "Bidadi",
    "ramanagara": "Ramanagara",
    "channapatna": "Channapatna",
    "uttarahalli": "Uttarahalli",
    "ramasandra": "Ramasandra",
    "devanahalli": "Devanahalli",
    "vijayapura": "Vijayapura",
    "avathi": "Avathi",
    "kundana": "Kundana",
    "sadahalli": "Sadahalli",
    "chikkajala": "Chikkajala",
    "doddajala": "Doddajala",
    "nandi": "Nandi",
    "nandi hills": "Nandi Hills",
    "chikkaballapura": "Chikkaballapura",
    "muddenahalli": "Muddenahalli",
    "skandagiri": "Skandagiri",
    "kaiwara": "Kaiwara",
    "gudibande": "Gudibande",
    "kammanahalli": "Kammanahalli",
    "richmond town": "Richmond Town",
    "vasanth nagar": "Vasanth Nagar",
    "byatarayanapura": "Byatarayanapura",
    "church street": "Church Street",
    "brigade road": "Brigade Road",
    "mg road": "MG Road",
    "old airport road": "Old Airport Road",
    "nagavara": "Nagavara",
    "ramamurthy nagar": "Ramamurthy Nagar",
    "banaswadi": "Banaswadi",
    "kasturba road": "Kasturba Road",
    "ashok nagar": "Ashok Nagar",
    "langford town": "Langford Town",
    "palace road": "Palace Road",
    "tarahunise": "Tarahunise",
    "gandhi nagar": "Gandhi Nagar",
    "koralur": "Koralur",
    "bandepalya": "Bandepalya",
    "margondanahalli": "Margondanahalli",
    "kithaganur": "Kithaganur",
    "channasandra": "Channasandra",
    "seetharampalya": "Seetharampalya",
    "dairy circle": "Dairy Circle",
    "raghuvanahalli": "Raghuvanahalli",
    "vajarahalli": "Vajarahalli",
    "immadihalli": "Immadihalli",
    "munnekolala": "Munnekolala",
    "bidarahalli": "Bidarahalli",
    "amruthahalli": "Amruthahalli",
    "doddabommasandra": "Doddabommasandra",
    "doddagubbi": "Doddagubbi",
    "narayanapura": "Narayanapura",
    "lingarajapuram": "Lingarajapuram",
    "chikkanayakanahalli": "Chikkanayakanahalli",
    "halanayakanahalli": "Halanayakanahalli",
    "kaikondrahalli": "Kaikondrahalli",
    "gottigere": "Gottigere",
    "akshayanagar": "Akshayanagar",
    "kanakapura": "Kanakapura",
    "bheemeshwari": "Bheemeshwari",
    "shivanasamudra": "Shivanasamudra",
    "hogenakkal": "Hogenakkal",
    "kunti betta": "Kunti Betta",
    "mysuru": "Mysuru",
    "yelagiri": "Yelagiri",
    "horsley hills": "Horsley Hills",
    "yercaud": "Yercaud",
    "br hills": "BR Hills",
    "kabini": "Kabini",
    "bandipur": "Bandipur",
    "sakleshpur": "Sakleshpur",
    "chitradurga": "Chitradurga",
    "coorg": "Coorg",
    "madikeri": "Madikeri",
    "chikkamagaluru": "Chikkamagaluru",
    "agumbe": "Agumbe",
    "kodachadri": "Kodachadri",
    "hampi": "Hampi",
    "ooty": "Ooty",
    "wayanad": "Wayanad",
    "kolli hills": "Kolli Hills",
    "mulki": "Mulki",
    "mangaluru": "Mangaluru",
    "puducherry": "Puducherry",
    "hsr layout": "HSR Layout",
    "jp nagar": "JP Nagar",
    "banashankari": "Banashankari",
    "btm layout": "BTM Layout",
    "bellandur": "Bellandur",
    "marathahalli": "Marathahalli",
    "sarjapur": "Sarjapur",
    "ulsoor": "Ulsoor",
    "frazer town": "Frazer Town",
    "kalyan nagar": "Kalyan Nagar",
    "rt nagar": "RT Nagar",
    "electronic city": "Electronic City",
    "yelahanka": "Yelahanka",
    "hebbal": "Hebbal",
    "whitefield": "Whitefield",
    "jakkur": "Jakkur",
    "mg road": "MG Road",
}

_NON_LOCALITY_PHRASES: frozenset[str] = frozenset(
    {
        "bengaluru",
        "bangalore",
        "the morning",
        "morning",
        "the afternoon",
        "afternoon",
        "the evening",
        "evening",
        "night",
        "noon",
        "town",
        "city",
    }
)


def _extract_locality_from_text(text_lower: str) -> str | None:
    for kw, loc in _LOCALITY_KEYWORDS.items():
        if kw in text_lower:
            return loc
    m_loc = re.search(
        r"\b(?:in|near|around|at)\s+([a-z][a-z\s]{2,40})$",
        re.sub(r"[?!.,]+$", "", text_lower.strip()),
    )
    if m_loc:
        place = m_loc.group(1).strip()
        if place and place not in _NON_LOCALITY_PHRASES:
            close = difflib.get_close_matches(place, _LOCALITY_KEYWORDS.keys(), n=1, cutoff=0.82)
            if close:
                return _LOCALITY_KEYWORDS[close[0]]
            return " ".join(part.capitalize() for part in place.split())
    return None


class DiscoveryMessagePublic(StrictSchema):
    id: UUID
    role: str
    content: str
    extracted_intent_json: dict[str, object]
    discovery_request_id: UUID | None
    created_at: datetime


class DiscoveryConversationStateResponse(StrictSchema):
    conversation_id: UUID
    title: str
    temporary_overrides: dict[str, object]
    messages: list[DiscoveryMessagePublic]


class PendingPermanentUpdate(StrictSchema):
    confirmation_id: str
    field_key: str
    summary: str
    current_value: object
    proposed_value: object


class AskCrayzTurnRequest(StrictSchema):
    message: str = Field(min_length=1, max_length=500)
    conversation_id: UUID | None = None
    session_key: str | None = Field(default=None, max_length=128)
    quick_replies: list[str] = Field(default_factory=list, max_length=8)
    session_preferences: GuestSessionPreferences | None = None
    current_page: str | None = Field(default=None, max_length=80)
    viewing_experience_slug: str | None = Field(default=None, max_length=160)
    displayed_experience_ids: list[UUID] = Field(default_factory=list, max_length=10)


class AskCrayzTurnResponse(StrictSchema):
    action: ConversationalAction
    assistant_message: str
    used_llm: bool = False
    fallback_reason: str | None = None
    conversation: DiscoveryConversationStateResponse
    discovery_response: DiscoveryRecommendationResponse | None = None
    pending_permanent_update: PendingPermanentUpdate | None = None
    lifecycle_confirmation: dict[str, object] | None = None
    live_events: list[dict[str, str]] = Field(default_factory=list)


class ConfirmPreferencesRequest(StrictSchema):
    confirmation_id: str | None = Field(default=None, max_length=64)
    overrides: dict[str, object] = Field(default_factory=dict)


def extract_deterministic_proposal(
    message: str,
    quick_replies: list[str],
    *,
    viewing_experience_slug: str | None = None,
) -> LLMIntentProposal:
    """Deterministically parse action and constraints when AI is disabled or falls back."""
    text_lower = sanitize_untrusted_text(message).lower()

    if any(
        p in text_lower for p in ("reset my", "clear my preferences", "start over", "start fresh")
    ):
        return LLMIntentProposal(action=ConversationalAction.RESET_CONVERSATION)

    if any(
        p in text_lower
        for p in ("what are my current preferences", "my preferences", "show preferences")
    ):
        return LLMIntentProposal(action=ConversationalAction.VIEW_CURRENT_PREFERENCES)

    if any(p in text_lower for p in ("why did you recommend", "why this", "explain")):
        return LLMIntentProposal(action=ConversationalAction.EXPLAIN_RECOMMENDATION)

    # Grounded question about currently viewed experience
    if viewing_experience_slug and any(
        w in text_lower
        for w in (
            "cost",
            "price",
            "fee",
            "free",
            "duration",
            "how long",
            "reach",
            "metro",
            "bus",
            "parking",
            "safe",
            "safety",
            "accessible",
            "wheelchair",
            "hours",
            "open",
            "diy",
            "book",
            "carry",
        )
    ):
        return LLMIntentProposal(action=ConversationalAction.ASK_EXPERIENCE_QUESTION)

    # Permanent preference change proposals (never silent!)
    is_perm_budget = bool(
        re.search(r"(?:usual|permanently|always|save my).*?(?:budget|spend)", text_lower)
    )
    is_perm_dislike = bool(
        re.search(r"(?:no longer like|don't like|dislike)\s+(?:trekking|adventure)", text_lower)
    )
    if is_perm_budget:
        m_b = re.search(r"(\d{2,5})", text_lower.replace(",", ""))
        if m_b:
            return LLMIntentProposal(
                action=ConversationalAction.PROPOSE_PERMANENT_PREFERENCE_CHANGE,
                proposed_permanent_changes={"budget_max_minor": int(m_b.group(1)) * 100},
            )
    if is_perm_dislike:
        return LLMIntentProposal(
            action=ConversationalAction.PROPOSE_PERMANENT_PREFERENCE_CHANGE,
            proposed_permanent_changes={"remove_category": "adventure"},
        )

    # Request different recommendations
    is_pure_different_request = (
        "SOMETHING_DIFFERENT" in quick_replies
        or "SURPRISE_ME" in quick_replies
        or (
            any(
                p in text_lower
                for p in (
                    "something different",
                    "bored",
                    "surprise me",
                    "different options",
                    "other options",
                )
            )
            and len(text_lower.split()) <= 6
            and not any(
                w in text_lower
                for w in (
                    "birthday",
                    "anniversary",
                    "celebrat",
                    "family",
                    "kids",
                    "friends",
                    "lunch",
                    "dinner",
                    "veg",
                )
            )
            and not any(loc in text_lower for loc in _LOCALITY_KEYWORDS)
        )
    )
    if is_pure_different_request:
        diff_proposal = LLMIntentProposal(
            action=ConversationalAction.REQUEST_DIFFERENT_RECOMMENDATIONS
        )
        diff_proposal.constraints.motivations = ["TRY_SOMETHING_NEW", "ESCAPE_ROUTINE"]
        diff_proposal.constraints.novelty_preference = "ADVENTUROUS"
        return diff_proposal

    proposal = LLMIntentProposal(action=ConversationalAction.REFINE_DISCOVERY)
    c = proposal.constraints

    # Exclusions (e.g. "No trekking today", "pottery is not for me", "avoid parks")
    if re.search(r"\bno\s+(?:trekking|treks|adventure)\b", text_lower):
        c.excluded_categories = ["adventure"]
    if re.search(r"\bno\s+(?:food|eating|cafes?)\b", text_lower):
        c.excluded_categories = [*c.excluded_categories, "food"]
    if re.search(
        r"\b(not for me|not my thing|don'?t like|dislike|hate|avoid|not into|skip)\b",
        text_lower,
    ):
        for slug, keywords in _CATEGORY_KEYWORDS.items():
            if any(re.search(rf"\b{re.escape(kw)}\b", text_lower) for kw in keywords):
                if slug not in c.excluded_categories:
                    c.excluded_categories = [*c.excluded_categories, slug]
        rej_act = extract_activity_intent(text_lower)
        for implied_cat in rej_act.implied_categories:
            if implied_cat not in c.excluded_categories:
                c.excluded_categories = [*c.excluded_categories, implied_cat]

    cats: list[str] = []
    for slug, keywords in _CATEGORY_KEYWORDS.items():
        if slug in c.excluded_categories:
            continue
        if any(re.search(rf"\b{re.escape(kw)}\b", text_lower) for kw in keywords):
            cats.append(slug)
    is_celebration_or_exciting = any(
        re.search(rf"\b{kw}\b", text_lower)
        for kw in (
            "birthday",
            "anniversary",
            "celebrate",
            "celebration",
            "party",
            "exciting",
            "thrilling",
            "something different",
            "something fun",
            "enjoy",
        )
    )

    act_res = extract_activity_intent(text_lower)
    if act_res.activities:
        c.requested_activities = [a for a in act_res.activities if a not in c.excluded_categories]
        c.understood_activity_label = act_res.understood_label
        for implied_cat in act_res.implied_categories:
            if implied_cat not in c.excluded_categories and implied_cat not in cats:
                cats.append(implied_cat)
    elif not is_celebration_or_exciting:
        theme = extract_theme_intent(text_lower)
        if theme is not None:
            c.understood_activity_label = theme.label
            c.requested_activities = [
                a for a in theme.related_activities if a not in c.excluded_categories
            ]
            for t_cat in theme.categories:
                if t_cat not in c.excluded_categories and t_cat not in cats:
                    cats.append(t_cat)
            if theme.companion_mode and c.companion_mode is None:
                c.companion_mode = theme.companion_mode
        else:
            from app.discovery.live_events import extract_comedy_event_query

            comedy_q = extract_comedy_event_query(text_lower)
            if comedy_q.is_comedy_or_language and "music-entertainment" not in c.excluded_categories:
                c.requested_activities = ["stand-up-comedy"]
                c.understood_activity_label = (
                    f"{comedy_q.language} comedy" if comedy_q.language else "stand-up comedy"
                )
                if "music-entertainment" not in cats:
                    cats.append("music-entertainment")
    if cats:
        c.requested_categories = cats

    if is_celebration_or_exciting:
        c.novelty_preference = "ADVENTUROUS"
        c.motivations = ["TRY_SOMETHING_NEW", "ESCAPE_ROUTINE"]
        if not c.requested_activities:
            for exciting_cat in (
                "social-experiences",
                "creative-experiences",
                "adventure",
                "music-entertainment",
            ):
                if exciting_cat not in c.excluded_categories and exciting_cat not in cats:
                    cats.append(exciting_cat)
            c.requested_categories = cats
            c.category_intent_strength = "PREFERENCE"

    # Intent strength: exploratory vs preference vs hard requirement
    if re.search(r"\b(?:only|strictly|must be|exclusively)\b", text_lower):
        c.category_intent_strength = "HARD_REQUIREMENT"
    elif re.search(r"\b(?:i feel like|preferably|prefer|looking for)\b", text_lower):
        c.category_intent_strength = "PREFERENCE"
    else:
        c.category_intent_strength = "EXPLORATORY"

    # Motivations
    motivations: list[str] = []
    if any(w in text_lower for w in ("excite", "thrill", "adventure", "adventurous")):
        motivations.extend(["EXCITEMENT", "PHYSICAL_ACTIVITY"])
    if any(w in text_lower for w in ("relax", "peaceful", "calm", "quiet", "unwind")):
        motivations.append("RELAXATION")
        if not c.requested_categories:
            c.requested_categories = ["wellness", "nature"]
            c.category_intent_strength = "EXPLORATORY"
    if any(w in text_lower for w in ("escape routine", "routine", "bored")):
        motivations.append("ESCAPE_ROUTINE")
    if any(w in text_lower for w in ("family", "kids", "children")):
        motivations.append("FAMILY_TIME")
    if any(w in text_lower for w in ("learn", "museum", "science", "history")):
        motivations.append("LEARNING")
    if any(w in text_lower for w in ("challenge", "trek", "climb", "hike")):
        motivations.extend(["CHALLENGE", "PHYSICAL_ACTIVITY"])
    if any(w in text_lower for w in ("unfamiliar", "new place", "hidden gem")):
        motivations.append("UNFAMILIAR_PLACES")
    if any(w in text_lower for w in ("meet people", "social", "community")):
        motivations.append("SOCIAL_CONNECTION")
    if any(w in text_lower for w in ("try something new", "creative", "something new")):
        motivations.append("TRY_SOMETHING_NEW")
    if motivations:
        c.motivations = list(dict.fromkeys(motivations))

    if any(w in text_lower for w in ("wheelchair", "accessible only", "step-free")):
        c.accessibility_required = True

    extracted_locality = _extract_locality_from_text(text_lower)
    if extracted_locality:
        c.starting_locality = extracted_locality

    clean_num_text = text_lower.replace(",", "")
    if (
        re.search(r"\bfree\b|\bno cost\b|₹\s*0\b", clean_num_text)
        or "FREE_EXPERIENCES" in quick_replies
    ):
        c.budget_max_minor = 0
        c.budget_is_hard = True
    else:
        m_budget = re.search(
            r"(?:around|about|roughly|under|below|max|within|rs\.?|₹)\s*(\d{2,5})",
            clean_num_text,
        )
        if m_budget:
            c.budget_max_minor = int(m_budget.group(1)) * 100
            if re.search(r"\b(?:around|about|roughly|approx)\b", clean_num_text) and not re.search(
                r"\b(?:strictly|only|max|exact)\b", clean_num_text
            ):
                c.budget_is_hard = False
            else:
                c.budget_is_hard = True

    m_hours = re.search(r"(\d+(?:\.\d+)?)\s*(?:hr|hrs|hour|hours)\b", text_lower)
    m_mins = re.search(r"(\d{2,3})\s*(?:min|mins|minutes)\b", text_lower)
    if m_hours:
        c.available_minutes = int(float(m_hours.group(1)) * 60)
    elif m_mins:
        c.available_minutes = int(m_mins.group(1))
    elif "two hours" in text_lower:
        c.available_minutes = 120

    if any(w in text_lower for w in ("solo", "alone", "myself")):
        c.companion_mode = "SOLO"
    elif (
        any(w in text_lower for w in ("family", "kids", "children"))
        or "FAMILY_OUTING" in quick_replies
    ):
        c.companion_mode = "FAMILY"
    elif any(w in text_lower for w in ("friends", "group")):
        c.companion_mode = "FRIENDS"
    elif any(w in text_lower for w in ("partner", "couple", "date")):
        c.companion_mode = "PARTNER"

    if (
        not c.requested_activities
        and not c.requested_categories
        and not c.excluded_categories
        and not c.motivations
        and c.budget_max_minor is None
        and c.available_minutes is None
        and c.starting_locality is None
        and c.companion_mode is None
        and not c.accessibility_required
    ):
        phrase = detect_explicit_activity_phrase(message)
        if phrase:
            c.understood_activity_label = phrase
            c.requested_activities = [re.sub(r"[^a-z0-9]+", "-", phrase.lower()).strip("-")]
            c.category_intent_strength = "PREFERENCE"

    if re.search(r"\bindoors?\b", text_lower):
        c.indoor_outdoor_preference = IndoorOutdoor.INDOOR
    elif re.search(r"\boutdoors?\b", text_lower):
        c.indoor_outdoor_preference = IndoorOutdoor.OUTDOOR

    if re.search(r"\bdiy\b|self-guided", text_lower):
        c.experience_format = "DIY"
    elif re.search(r"\bhosted\b|guided|workshop", text_lower):
        c.experience_format = "HOSTED"

    # Quick replies
    if "UNDER_500" in quick_replies and c.budget_max_minor is None:
        c.budget_max_minor = 50000
    if "SOMETHING_NEARBY" in quick_replies and c.available_minutes is None:
        c.available_minutes = 120
    if (
        "CREATIVE_WORKSHOP" in quick_replies
        and "creative-experiences" not in c.requested_categories
    ):
        c.requested_categories = [*c.requested_categories, "creative-experiences"]
    if "ADVENTUROUS" in quick_replies and "adventure" not in c.requested_categories:
        c.novelty_preference = "ADVENTUROUS"

    return proposal


def _answer_experience_question(db: Session, slug: str, question: str) -> str:
    """Answer grounded questions from verified published experience fields only."""
    exp = db.scalar(
        select(Experience)
        .options(selectinload(Experience.provider))
        .where(
            Experience.slug == slug,
            Experience.publication_status == PublicationStatus.PUBLISHED.value,
            Experience.verification_status == VerificationStatus.VERIFIED.value,
            Experience.is_suspended.is_(False),
        )
    )
    if exp is None:
        return "I couldn't find verified details for that experience."

    q = question.lower()
    if any(w in q for w in ("cost", "price", "fee", "free")):
        if exp.cost_type == "FREE":
            return f"{exp.title} has free entry (excluding personal transport)."
        if exp.estimated_cost_max_minor is not None:
            min_r = round((exp.estimated_cost_min_minor or exp.estimated_cost_max_minor) / 100)
            max_r = round(exp.estimated_cost_max_minor / 100)
            basis = exp.cost_basis.lower().replace("_", " ")
            return f"Estimated cost for {exp.title} is ₹{min_r}–₹{max_r} ({basis})."
        return f"Pricing for {exp.title} is currently unconfirmed."
    if any(w in q for w in ("duration", "how long", "time")):
        return (
            f"Typical activity duration for {exp.title} is {exp.estimated_duration_minutes} minutes"
            + (f" (up to {exp.duration_max_minutes} min)." if exp.duration_max_minutes else ".")
        )
    if any(w in q for w in ("reach", "metro", "bus", "transport", "parking")):
        parts = [
            p for p in (exp.how_to_reach, exp.public_transport_guidance, exp.parking_info) if p
        ]
        return (
            " ".join(parts)
            if parts
            else f"Transport details for {exp.title} are not yet confirmed."
        )
    if any(w in q for w in ("accessible", "wheelchair")):
        if exp.accessibility_confirmed:
            return (
                exp.accessibility_information or f"{exp.title} has confirmed accessibility details."
            )
        return (
            exp.accessibility_information
            or f"Accessibility for {exp.title} has not been independently confirmed."
        )
    if any(w in q for w in ("safe", "safety")):
        return exp.safety_information or f"Standard outdoor/venue precautions apply at {exp.title}."
    if any(w in q for w in ("diy", "book", "instructions")):
        return exp.diy_instructions or exp.booking_instructions or exp.short_description
    return f"{exp.title} ({exp.locality or exp.city}): {exp.short_description}"


def _bind_scope(db: Session, *, user: User | None, session_key: str | None) -> str | None:
    if user is not None:
        bind_rls_context(db, user_id=user.id)
        return None
    clean_key = (session_key or "guest-default").strip()[:128]
    bind_rls_context(db, session_key=clean_key)
    return clean_key


def _get_or_create_conversation(
    db: Session,
    *,
    user: User | None,
    session_key: str | None,
    conversation_id: UUID | None = None,
) -> DiscoveryConversation:
    clean_key = _bind_scope(db, user=user, session_key=session_key)
    if conversation_id is not None:
        conv = db.get(DiscoveryConversation, conversation_id)
        if conv is None:
            raise ResourceNotFoundError("Conversation not found.")
        if user is not None and conv.user_id != user.id:
            raise ResourceNotFoundError("Conversation not found.")
        if user is None and conv.session_key != clean_key:
            raise ResourceNotFoundError("Conversation not found.")
        return conv

    stmt = select(DiscoveryConversation).order_by(DiscoveryConversation.created_at.desc())
    if user is not None:
        stmt = stmt.where(DiscoveryConversation.user_id == user.id)
    else:
        stmt = stmt.where(
            DiscoveryConversation.user_id.is_(None),
            DiscoveryConversation.session_key == clean_key,
        )
    conv = db.scalar(stmt)
    if conv is None:
        conv = DiscoveryConversation(
            user_id=user.id if user else None,
            session_key=None if user else clean_key,
            title="Ask CRAYZ",
            temporary_overrides={},
            last_intent_json={},
        )
        db.add(conv)
        db.flush()
    return conv


def _public_overrides(raw: dict[str, object] | None) -> dict[str, object]:
    return {k: v for k, v in (raw or {}).items() if not k.startswith("_")}


def _build_conv_state(
    db: Session, conv: DiscoveryConversation
) -> DiscoveryConversationStateResponse:
    msgs = db.scalars(
        select(DiscoveryMessage)
        .where(DiscoveryMessage.conversation_id == conv.id)
        .order_by(DiscoveryMessage.created_at.asc())
    ).all()
    return DiscoveryConversationStateResponse(
        conversation_id=conv.id,
        title=conv.title,
        temporary_overrides=_public_overrides(conv.temporary_overrides),
        messages=[
            DiscoveryMessagePublic(
                id=m.id,
                role=m.role,
                content=m.content,
                extracted_intent_json=dict(m.extracted_intent_json or {}),
                discovery_request_id=m.discovery_request_id,
                created_at=m.created_at,
            )
            for m in msgs
        ],
    )


def get_active_conversation_state(
    db: Session, *, user: User | None, session_key: str | None
) -> DiscoveryConversationStateResponse:
    conv = _get_or_create_conversation(db, user=user, session_key=session_key)
    db.commit()
    return _build_conv_state(db, conv)


def _journey_reply_only(
    db: Session,
    *,
    conv: DiscoveryConversation,
    user: User | None,
    reply: str,
    used_llm: bool,
    fallback_reason: str | None,
    recommendations: DiscoveryRecommendationResponse | None = None,
) -> AskCrayzTurnResponse:
    db.add(
        DiscoveryMessage(
            conversation_id=conv.id,
            user_id=user.id if user else None,
            session_key=conv.session_key,
            role="ASSISTANT",
            content=reply,
            discovery_request_id=recommendations.discovery_request_id if recommendations else None,
        )
    )
    db.commit()
    return AskCrayzTurnResponse(
        action=(
            ConversationalAction.NEW_DISCOVERY
            if recommendations is not None
            else ConversationalAction.ASK_EXPERIENCE_QUESTION
        ),
        assistant_message=reply,
        discovery_response=recommendations,
        used_llm=used_llm,
        fallback_reason=fallback_reason,
        conversation=_build_conv_state(db, conv),
    )


def _handle_gamification_aware_intent(
    db: Session,
    *,
    user: User | None,
    clean_msg: str,
    conv: DiscoveryConversation,
    payload: AskCrayzTurnRequest,
    used_llm: bool,
    fallback_reason: str | None,
) -> AskCrayzTurnResponse | None:
    lower = clean_msg.lower()
    is_xp_query = any(
        p in lower
        for p in (
            "how much xp",
            "my xp balance",
            "total xp",
            "why did i receive xp",
            "why did my xp change",
        )
    )
    is_level_query = any(
        p in lower
        for p in (
            "what is my current level",
            "my explorer level",
            "how much xp do i need for my next level",
            "xp for my next level",
            "next level",
        )
    )
    is_achievements_query = any(
        p in lower
        for p in ("what achievements have i earned", "my achievements", "earned achievements")
    )
    is_unexplored_cats_list = "which categories have i not explored" in lower
    is_next_milestone = "next achievable milestone" in lower
    is_wildcard_count = "verified wildcards have i completed" in lower
    is_hide_gamif = any(
        p in lower for p in ("hide my xp", "hide xp and achievements", "disable gamification")
    )
    is_ach_discovery = any(
        p in lower
        for p in (
            "help me explore a new category",
            "earn my next achievement",
            "next nature experience",
        )
    )
    is_share_personality = "share my crayz personality" in lower or "share my personality" in lower
    is_share_passport_check = (
        "share my whole passport" in lower
        or "share my entire passport" in lower
        or "can anyone see my shared" in lower
        or "can anyone see my whole passport" in lower
        or "can anyone see my passport" in lower
    )
    is_share_stamp = "share a passport stamp" in lower or "share my stamp" in lower
    is_founding_explorer = "founding explorer" in lower and any(
        w in lower for w in ("what is", "am i", "eligible", "badge", "status")
    )
    is_referral_help = (
        "invite a friend" in lower or "referral link" in lower or "refer a friend" in lower
    )
    is_revoke_share = "revoke" in lower and ("share" in lower or "shared link" in lower)

    if any(
        (
            is_share_personality,
            is_share_passport_check,
            is_share_stamp,
            is_founding_explorer,
            is_referral_help,
            is_revoke_share,
        )
    ):
        if is_share_passport_check:
            reply = (
                "Your CRAYZ Passport and My Journey are private by default. Full Passport "
                "sharing is never enabled—only individual stamps, achievements, or your CRAYZ "
                "personality card you explicitly consent to publish can be viewed via their "
                "revocable share link."
            )
        elif is_revoke_share:
            reply = (
                "You can revoke any active share link immediately from Profile -> My Shared Cards "
                "using the Revoke button (or via DELETE /api/v1/me/shares/{share_id}). Revoked "
                "links stop resolving publicly right away."
            )
        elif is_referral_help:
            reply = (
                "You can create a personal referral link in Profile -> My Shared Cards (or "
                "POST /api/v1/me/referrals) and share it via WhatsApp or copy link. CRAYZME "
                "never awards XP or cash for referrals—it simply welcomes friends to discover "
                "real-world experiences."
            )
        elif is_founding_explorer:
            status_line = (
                "Founding Explorer is an exclusive early-adopter recognition badge for the first "
                "1,000 eligible explorers who complete onboarding while the Founding Explorer "
                "campaign is active."
            )
            if user is not None:
                from app.models.growth import CampaignEntitlement

                has_ent = db.scalar(
                    select(CampaignEntitlement.id).where(
                        CampaignEntitlement.user_id == user.id,
                        CampaignEntitlement.entitlement_code == "FOUNDING_EXPLORER",
                        CampaignEntitlement.status == "ACTIVE",
                    )
                )
                if has_ent is not None:
                    status_line += (
                        " Good news—your account holds an active Founding Explorer badge!"
                    )
                else:
                    status_line += (
                        " Your account does not currently hold a Founding Explorer badge."
                    )
            reply = status_line
        elif is_share_stamp:
            reply = (
                "To share a verified Passport stamp, open your Passport, select an active stamp, "
                "and click 'Share Stamp'. Nothing is published automatically—you will review a "
                "private preview and confirm explicit consent before creating a link or "
                "downloading an image card."
            )
        else:
            reply = (
                "You can preview and download your CRAYZ Personality card from your Profile or "
                "Onboarding Reveal ('Share Personality'). No public link is created unless you "
                "explicitly consent and click Create Share Link."
            )
        return _journey_reply_only(
            db,
            conv=conv,
            user=user,
            reply=reply,
            used_llm=used_llm,
            fallback_reason=fallback_reason,
        )

    if not any(
        (
            is_xp_query,
            is_level_query,
            is_achievements_query,
            is_unexplored_cats_list,
            is_next_milestone,
            is_wildcard_count,
            is_hide_gamif,
            is_ach_discovery,
        )
    ):
        return None

    if is_hide_gamif:
        return _journey_reply_only(
            db,
            conv=conv,
            user=user,
            reply=(
                "Yes — you can hide XP, hide achievement progress, or turn off animations and "
                "notifications anytime in Profile -> Healthy Gamification Preferences without "
                "losing any rewards."
            ),
            used_llm=used_llm,
            fallback_reason=fallback_reason,
        )

    if user is None:
        return _journey_reply_only(
            db,
            conv=conv,
            user=None,
            reply="Sign in with Google to view your private XP, Explorer level, and achievements.",
            used_llm=used_llm,
            fallback_reason=fallback_reason,
        )

    from app.gamification.service import (
        get_gamification_summary,
        get_xp_history,
        list_achievements_catalog,
    )
    from app.models.enums import PassportStampStatus, XPSourceType
    from app.models.gamification import PassportStamp, RewardEntitlement

    summary = get_gamification_summary(db, user.id)

    if is_xp_query:
        hist = get_xp_history(db, user_id=user.id, limit=3)
        recent = ", ".join(
            f"{'+' if item.xp_delta > 0 else ''}{item.xp_delta} XP ({item.description})"
            for item in hist.items
        )
        reply = f"You currently have {summary.xp_balance} XP ({summary.current_level})."
        if recent:
            reply += f" Recent activity: {recent}."
        return _journey_reply_only(
            db,
            conv=conv,
            user=user,
            reply=reply,
            used_llm=used_llm,
            fallback_reason=fallback_reason,
        )

    if is_level_query:
        if summary.next_level:
            reply = (
                f"You are currently {summary.current_level} with {summary.xp_balance} XP. "
                f"You need {summary.xp_to_next_level} more XP to reach {summary.next_level}."
            )
        else:
            reply = (
                f"You have reached {summary.current_level} with {summary.xp_balance} XP — "
                "and you can keep exploring and earning XP anytime."
            )
        return _journey_reply_only(
            db,
            conv=conv,
            user=user,
            reply=reply,
            used_llm=used_llm,
            fallback_reason=fallback_reason,
        )

    if is_achievements_query:
        if summary.achievements:
            titles = ", ".join(a.title for a in summary.achievements)
            reply = f"You have earned {len(summary.achievements)} achievement(s): {titles}."
        else:
            reply = "You haven't unlocked any achievements yet."
        return _journey_reply_only(
            db,
            conv=conv,
            user=user,
            reply=reply,
            used_llm=used_llm,
            fallback_reason=fallback_reason,
        )

    if is_wildcard_count:
        w_count = int(
            db.scalar(
                select(func.count(RewardEntitlement.id)).where(
                    RewardEntitlement.user_id == user.id,
                    RewardEntitlement.source_type
                    == XPSourceType.VERIFIED_WILDCARD_COMPLETION.value,
                    RewardEntitlement.status == "ACTIVE",
                )
            )
            or 0
        )
        return _journey_reply_only(
            db,
            conv=conv,
            user=user,
            reply=f"You have completed {w_count} verified Wildcard experience(s).",
            used_llm=used_llm,
            fallback_reason=fallback_reason,
        )

    if is_unexplored_cats_list:
        all_cats = db.scalars(select(Category).where(Category.is_active.is_(True))).all()
        stamps = db.scalars(
            select(PassportStamp).where(
                PassportStamp.user_id == user.id,
                PassportStamp.status == PassportStampStatus.ACTIVE.value,
            )
        ).all()
        explored = {s.category_snapshot for s in stamps if s.category_snapshot}
        unexplored = [c.name for c in all_cats if c.slug not in explored]
        reply = (
            "Categories you haven't explored via verified Passport stamps yet: "
            f"{', '.join(unexplored)}."
            if unexplored
            else "You've explored every active category!"
        )
        return _journey_reply_only(
            db,
            conv=conv,
            user=user,
            reply=reply,
            used_llm=used_llm,
            fallback_reason=fallback_reason,
        )

    if is_next_milestone:
        catalog = list_achievements_catalog(db, user_id=user.id)
        locked = [a for a in catalog if not a.earned]
        if locked:
            nxt = locked[0]
            reply = (
                f"Next milestone: {nxt.title} ({nxt.current_progress}/{nxt.target_progress}) — "
                f"{nxt.criteria_summary}"
            )
        else:
            reply = "You've unlocked every available milestone!"
        return _journey_reply_only(
            db,
            conv=conv,
            user=user,
            reply=reply,
            used_llm=used_llm,
            fallback_reason=fallback_reason,
        )

    # Achievement-aware discovery (never overrides budget/time/safety/exclusions, max 3 picks)
    stamps = db.scalars(
        select(PassportStamp).where(
            PassportStamp.user_id == user.id,
            PassportStamp.status == PassportStampStatus.ACTIVE.value,
        )
    ).all()
    explored_cats = [s.category_snapshot for s in stamps if s.category_snapshot]
    req_cats = ["nature"] if "nature" in lower else []
    excl_cats = [] if req_cats else explored_cats
    disc = generate_recommendations(
        db,
        request=DiscoveryRecommendationRequest(
            intent=StructuredDiscoveryIntent(
                raw_query=clean_msg,
                requested_categories=req_cats,
                excluded_categories=excl_cats,
                category_intent_strength="PREFERENCE" if req_cats else "EXPLORATORY",
                novelty_preference="ADVENTUROUS" if excl_cats else "BALANCED",
                exclude_completed=True,
                uses_saved_profile_defaults=True,
            ),
            session_preferences=payload.session_preferences,
            session_key=conv.session_key,
        ),
        user=user,
    )
    _bind_scope(db, user=user, session_key=conv.session_key)
    return _journey_reply_only(
        db,
        conv=conv,
        user=user,
        reply="Here are up to 3 verified experiences aligned with your next exploration milestone.",
        used_llm=used_llm,
        fallback_reason=fallback_reason,
        recommendations=disc,
    )


def _handle_passport_aware_intent(
    db: Session,
    *,
    user: User | None,
    clean_msg: str,
    conv: DiscoveryConversation,
    payload: AskCrayzTurnRequest,
    used_llm: bool,
    fallback_reason: str | None,
) -> AskCrayzTurnResponse | None:
    lower = clean_msg.lower()
    is_stamp_count = any(
        p in lower for p in ("how many passport stamps", "passport stamps do i have", "my stamps")
    )
    is_first_crayz = any(
        p in lower for p in ("what was my first crayz", "my first verified", "first stamp")
    )
    is_categories_explored = any(
        p in lower for p in ("which categories have i explored", "categories have i explored")
    )
    is_waiting_verif = any(
        p in lower
        for p in ("waiting for verification", "pending verification", "awaiting verification")
    )
    is_completed_before = "have i completed this before" in lower
    is_visit_count_query = "how many times have i visited" in lower
    is_unexplored_cat = any(
        p in lower
        for p in (
            "category i haven't explored",
            "category i have not explored",
            "unexplored category",
        )
    )
    is_next_passport = any(
        p in lower for p in ("next passport experience", "what should my next passport")
    )

    if not any(
        (
            is_stamp_count,
            is_first_crayz,
            is_categories_explored,
            is_waiting_verif,
            is_completed_before,
            is_visit_count_query,
            is_unexplored_cat,
            is_next_passport,
        )
    ):
        return None

    if user is None:
        return _journey_reply_only(
            db,
            conv=conv,
            user=None,
            reply=(
                "Sign in with Google to view your private CRAYZ Passport stamps, "
                "verification status, and personalized next stamps."
            ),
            used_llm=used_llm,
            fallback_reason=fallback_reason,
        )

    from app.models.enums import CompletionVerificationStatus, PassportStampStatus
    from app.models.gamification import CompletionVerificationRequest, PassportStamp

    stamps = db.scalars(
        select(PassportStamp)
        .where(
            PassportStamp.user_id == user.id,
            PassportStamp.status == PassportStampStatus.ACTIVE.value,
        )
        .order_by(PassportStamp.issued_at.asc())
    ).all()
    visits = db.scalars(
        select(ExperienceVisit).where(
            ExperienceVisit.user_id == user.id,
            ExperienceVisit.is_corrected.is_(False),
        )
    ).all()

    if is_stamp_count:
        verified_total = sum(
            1
            for v in visits
            if v.completion_verification_status == CompletionVerificationStatus.VERIFIED.value
        )
        reply = (
            f"You have {len(stamps)} unique active Passport stamp(s) across "
            f"{verified_total} verified visit(s) and {len(visits)} total completed visit(s)."
        )
        return _journey_reply_only(
            db,
            conv=conv,
            user=user,
            reply=reply,
            used_llm=used_llm,
            fallback_reason=fallback_reason,
        )

    if is_first_crayz:
        if stamps:
            first = stamps[0]
            date_str = (first.first_verified_at or first.issued_at).strftime("%d %b %Y")
            reply = (
                f"Your first verified Passport stamp was {first.experience_title_snapshot} "
                f"({date_str})."
            )
        else:
            reply = (
                "You don't have a verified Passport stamp yet. Complete an experience "
                "and submit verification to earn your first stamp."
            )
        return _journey_reply_only(
            db,
            conv=conv,
            user=user,
            reply=reply,
            used_llm=used_llm,
            fallback_reason=fallback_reason,
        )

    if is_categories_explored:
        cats = list(dict.fromkeys(s.category_snapshot for s in stamps if s.category_snapshot))
        reply = (
            f"Through verified participation, you've explored: {', '.join(cats)}."
            if cats
            else "You haven't explored any categories through verified Passport stamps yet."
        )
        return _journey_reply_only(
            db,
            conv=conv,
            user=user,
            reply=reply,
            used_llm=used_llm,
            fallback_reason=fallback_reason,
        )

    if is_waiting_verif:
        pending = db.scalars(
            select(CompletionVerificationRequest).where(
                CompletionVerificationRequest.user_id == user.id,
                CompletionVerificationRequest.status.in_(
                    {
                        CompletionVerificationStatus.PENDING.value,
                        CompletionVerificationStatus.NEEDS_INFORMATION.value,
                    }
                ),
            )
        ).all()
        if not pending:
            reply = "You have no experiences currently waiting for verification."
        else:
            exp_ids = {p.experience_id for p in pending}
            exps = {
                e.id: e.title
                for e in db.scalars(select(Experience).where(Experience.id.in_(exp_ids))).all()
            }
            names = [exps.get(p.experience_id, "Experience") for p in pending]
            reply = f"Waiting for verification ({len(pending)}): {', '.join(names)}."
        return _journey_reply_only(
            db,
            conv=conv,
            user=user,
            reply=reply,
            used_llm=used_llm,
            fallback_reason=fallback_reason,
        )

    if is_completed_before and payload.viewing_experience_slug:
        exp = db.scalar(
            select(Experience).where(Experience.slug == payload.viewing_experience_slug)
        )
        if exp is not None:
            exp_visits = [v for v in visits if v.experience_id == exp.id]
            ver_count = sum(
                1
                for v in exp_visits
                if v.completion_verification_status == CompletionVerificationStatus.VERIFIED.value
            )
            reply = (
                f"You have completed {exp.title} {len(exp_visits)} time(s) "
                f"({ver_count} verified)."
                if exp_visits
                else f"You haven't completed {exp.title} yet."
            )
            return _journey_reply_only(
                db,
                conv=conv,
                user=user,
                reply=reply,
                used_llm=used_llm,
                fallback_reason=fallback_reason,
            )

    if is_visit_count_query:
        exp_ids = {v.experience_id for v in visits}
        exps = (
            db.scalars(select(Experience).where(Experience.id.in_(exp_ids))).all()
            if exp_ids
            else []
        )
        matched = next(
            (
                e
                for e in exps
                if any(tok in lower for tok in e.title.lower().split() if len(tok) > 3)
            ),
            None,
        )
        if matched is not None:
            m_visits = [v for v in visits if v.experience_id == matched.id]
            ver_count = sum(
                1
                for v in m_visits
                if v.completion_verification_status == CompletionVerificationStatus.VERIFIED.value
            )
            reply = (
                f"You have recorded {len(m_visits)} visit(s) to {matched.title} "
                f"({ver_count} verified)."
            )
        else:
            reply = "You haven't recorded any visits to that experience yet."
        return _journey_reply_only(
            db,
            conv=conv,
            user=user,
            reply=reply,
            used_llm=used_llm,
            fallback_reason=fallback_reason,
        )

    # Recommendation-producing Passport intents: unexplored category / next passport experience
    explored_cats = [s.category_snapshot for s in stamps if s.category_snapshot]
    excl_cats = explored_cats if is_unexplored_cat else []
    disc = generate_recommendations(
        db,
        request=DiscoveryRecommendationRequest(
            intent=StructuredDiscoveryIntent(
                raw_query=clean_msg,
                excluded_categories=excl_cats,
                novelty_preference="ADVENTUROUS" if is_unexplored_cat else "BALANCED",
                exclude_completed=True,
                uses_saved_profile_defaults=True,
            ),
            session_preferences=payload.session_preferences,
            session_key=conv.session_key,
        ),
        user=user,
    )
    _bind_scope(db, user=user, session_key=conv.session_key)
    reply_msg = (
        "Here are up to 3 verified experiences from categories you haven't earned a "
        "Passport stamp in yet."
        if is_unexplored_cat
        else "Here are up to 3 eligible experiences to earn your next Passport stamp."
    )
    return _journey_reply_only(
        db,
        conv=conv,
        user=user,
        reply=reply_msg,
        used_llm=used_llm,
        fallback_reason=fallback_reason,
        recommendations=disc,
    )


def _handle_journey_aware_intent(
    db: Session,
    *,
    user: User | None,
    clean_msg: str,
    conv: DiscoveryConversation,
    payload: AskCrayzTurnRequest,
    used_llm: bool,
    fallback_reason: str | None,
) -> AskCrayzTurnResponse | None:
    lower = clean_msg.lower()

    is_next = any(
        p in lower
        for p in (
            "what should i do next",
            "discover my next",
            "next crayz",
            "what's next",
            "next experience",
        )
    )
    is_similar = any(
        p in lower for p in ("similar to my last", "similar to last", "like my last experience")
    )
    is_different = any(
        p in lower
        for p in (
            "something different from what i",
            "different from what i've already done",
            "different from what i have done",
            "try something new",
        )
    )
    is_repeat = any(
        p in lower
        for p in ("do that experience again", "do it again", "repeat that", "revisit my last")
    )
    is_show_completed = any(
        p in lower
        for p in ("show me what i have completed", "what have i completed", "my completed")
    )
    is_what_enjoy = any(
        p in lower
        for p in (
            "what kind of experiences do i seem to enjoy",
            "what do i seem to enjoy",
            "what kind of experiences do i enjoy",
        )
    )
    is_enjoyed_feedback = any(p in lower for p in ("i enjoyed ", "i loved ", "really enjoyed "))
    is_disliked_feedback = any(
        p in lower for p in ("i didn't enjoy", "i did not enjoy", "i disliked")
    )

    if not any(
        (
            is_next,
            is_similar,
            is_different,
            is_repeat,
            is_show_completed,
            is_what_enjoy,
            is_enjoyed_feedback,
            is_disliked_feedback,
        )
    ):
        return None

    if user is None:
        return _journey_reply_only(
            db,
            conv=conv,
            user=None,
            reply=(
                "Sign in with Google to save your personal journey, track completed "
                "experiences, and get adaptive recommendations."
            ),
            used_llm=used_llm,
            fallback_reason=fallback_reason,
        )

    visits = db.scalars(
        select(ExperienceVisit)
        .where(
            ExperienceVisit.user_id == user.id,
            ExperienceVisit.is_corrected.is_(False),
        )
        .order_by(ExperienceVisit.visited_at.desc())
    ).all()

    if is_show_completed:
        if not visits:
            return _journey_reply_only(
                db,
                conv=conv,
                user=user,
                reply=(
                    "You haven't marked any experiences completed yet. "
                    "Check My Journey to get started."
                ),
                used_llm=used_llm,
                fallback_reason=fallback_reason,
            )
        exp_ids = {v.experience_id for v in visits[:5]}
        exps = {
            e.id: e for e in db.scalars(select(Experience).where(Experience.id.in_(exp_ids))).all()
        }
        lines = [
            f"- {exps[v.experience_id].title} ({v.visited_at.strftime('%d %b %Y')})"
            for v in visits[:5]
            if v.experience_id in exps
        ]
        return _journey_reply_only(
            db,
            conv=conv,
            user=user,
            reply="Here are your recent completed experiences:\n" + "\n".join(lines),
            used_llm=used_llm,
            fallback_reason=fallback_reason,
        )

    if is_what_enjoy:
        summary = get_personal_intelligence_summary(db, user=user)
        top = [i.category_name for i in summary.learned_interests if not i.excluded_by_user][:3]
        if not top:
            top = list(summary.onboarding_interests)[:3]
        if top:
            reply = (
                f"Based on your journey and preferences, you seem to gravitate toward "
                f"{', '.join(top)}. You can review or adjust this anytime in My Journey."
            )
        else:
            reply = (
                "Complete a few experiences or update your preferences to shape your "
                "personal profile."
            )
        return _journey_reply_only(
            db,
            conv=conv,
            user=user,
            reply=reply,
            used_llm=used_llm,
            fallback_reason=fallback_reason,
        )

    if is_enjoyed_feedback or is_disliked_feedback:
        matched_cats = [
            slug for slug, kws in _CATEGORY_KEYWORDS.items() if any(kw in lower for kw in kws)
        ]
        target_exp = None
        if matched_cats:
            target_exp = db.scalar(
                select(Experience)
                .join(ExperienceCategory, ExperienceCategory.experience_id == Experience.id)
                .join(Category, Category.id == ExperienceCategory.category_id)
                .where(Category.slug == matched_cats[0])
            )
        elif visits:
            target_exp = db.scalar(
                select(Experience).where(Experience.id == visits[0].experience_id)
            )

        if target_exp is not None:
            sig = (
                "EXPLICIT_INTEREST_CONFIRMED"
                if is_enjoyed_feedback
                else "EXPLICIT_INTEREST_REMOVED"
            )
            record_learning_signal(
                db,
                user_id=user.id,
                experience_id=target_exp.id,
                signal_type=sig,
                dedup_key=f"chat:{conv.id}:{sig}:{len(clean_msg)}:{target_exp.id}",
                signal_source="ASK_CRAYZ_CHAT",
            )
            recalculate_user_affinities(db, user_id=user.id)

        reply = (
            "Glad you enjoyed it! I've updated your personal profile to keep that in mind."
            if is_enjoyed_feedback
            else (
                "Got it — I've noted that preference without changing your visit history. "
                "Want me to suggest something different?"
            )
        )
        return _journey_reply_only(
            db,
            conv=conv,
            user=user,
            reply=reply,
            used_llm=used_llm,
            fallback_reason=fallback_reason,
        )

    # Recommendation-producing journey intents: next / similar / different / repeat
    req_cats: list[str] = []
    excl_cats: list[str] = []
    exclude_completed = True
    novelty: str = "BALANCED"

    if (is_similar or is_repeat) and visits:
        last_exp = db.scalar(
            select(Experience)
            .options(
                selectinload(Experience.category_links).selectinload(ExperienceCategory.category)
            )
            .where(Experience.id == visits[0].experience_id)
        )
        if last_exp is not None:
            req_cats = [lk.category.slug for lk in last_exp.category_links if lk.is_primary]
        if is_repeat:
            exclude_completed = False
            novelty = "FAMILIAR"
    elif is_different and visits:
        visited_exp_ids = {v.experience_id for v in visits}
        visited_exps = db.scalars(
            select(Experience)
            .options(
                selectinload(Experience.category_links).selectinload(ExperienceCategory.category)
            )
            .where(Experience.id.in_(visited_exp_ids))
        ).all()
        excl_cats = list(
            {lk.category.slug for e in visited_exps for lk in e.category_links if lk.is_primary}
        )
        novelty = "ADVENTUROUS"

    disc = generate_recommendations(
        db,
        request=DiscoveryRecommendationRequest(
            intent=StructuredDiscoveryIntent(
                raw_query=clean_msg,
                requested_categories=req_cats,
                excluded_categories=excl_cats,
                category_intent_strength="PREFERENCE" if req_cats else "EXPLORATORY",
                novelty_preference=novelty,  # type: ignore[arg-type]
                exclude_completed=exclude_completed,
                uses_saved_profile_defaults=True,
            ),
            session_preferences=payload.session_preferences,
            session_key=conv.session_key,
        ),
        user=user,
    )
    _bind_scope(db, user=user, session_key=conv.session_key)
    reply_text = (
        "Here are 3 fresh picks for your next CRAYZ."
        if is_next or is_different
        else "Here are tailored recommendations based on your journey."
    )
    return _journey_reply_only(
        db,
        conv=conv,
        user=user,
        reply=reply_text,
        used_llm=used_llm,
        fallback_reason=fallback_reason,
        recommendations=disc,
    )


def process_ask_crayz_turn(
    db: Session,
    *,
    payload: AskCrayzTurnRequest,
    user: User | None,
    settings: Settings,
    ai_gateway: CrayzAIGateway | None = None,
) -> AskCrayzTurnResponse:
    conv = _get_or_create_conversation(
        db, user=user, session_key=payload.session_key, conversation_id=payload.conversation_id
    )
    clean_msg = sanitize_untrusted_text(payload.message)

    from app.discovery.guardrails import (
        evaluate_chat_guardrails,
        record_security_audit_event,
        redact_for_audit,
    )

    partner_url = settings.get_partner_portal_url()
    guard_hit = evaluate_chat_guardrails(clean_msg, partner_portal_url=partner_url)
    if guard_hit is not None:
        record_security_audit_event(
            code=guard_hit.code,
            actor_type="USER" if user else "GUEST",
            actor_key=str(user.id) if user else (conv.session_key or "guest"),
            message=clean_msg,
        )
        db.add(
            DiscoveryMessage(
                conversation_id=conv.id,
                user_id=user.id if user else None,
                session_key=conv.session_key,
                role="USER",
                content=redact_for_audit(clean_msg),
                extracted_intent_json={"guardrail_blocked": guard_hit.code},
            )
        )
        db.add(
            DiscoveryMessage(
                conversation_id=conv.id,
                user_id=user.id if user else None,
                session_key=conv.session_key,
                role="ASSISTANT",
                content=guard_hit.reply,
                extracted_intent_json={"guardrail_blocked": guard_hit.code},
            )
        )
        db.commit()
        db.refresh(conv)
        return AskCrayzTurnResponse(
            action=ConversationalAction.UNSUPPORTED_REQUEST.value,
            assistant_message=guard_hit.reply,
            used_llm=False,
            conversation=_build_conv_state(db, conv),
        )

    from app.discovery.lifecycle_commands import try_handle_lifecycle_command

    lc_result = try_handle_lifecycle_command(
        db,
        message=clean_msg,
        user=user,
        conversation=conv,
    )
    if lc_result is not None:
        db.add(
            DiscoveryMessage(
                conversation_id=conv.id,
                user_id=user.id if user else None,
                role="USER",
                content=clean_msg,
            )
        )
        db.add(
            DiscoveryMessage(
                conversation_id=conv.id,
                user_id=user.id if user else None,
                role="ASSISTANT",
                content=lc_result["reply"],
            )
        )
        db.commit()
        db.refresh(conv)
        return AskCrayzTurnResponse(
            action=(
                "ASK_CLARIFICATION"
                if lc_result.get("lifecycle_confirmation")
                else "ASK_EXPERIENCE_QUESTION"
            ),
            assistant_message=lc_result["reply"],
            used_llm=False,
            conversation=_build_conv_state(db, conv),
            lifecycle_confirmation=lc_result.get("lifecycle_confirmation"),
        )

    valid_cats = set(db.scalars(select(Category.slug).where(Category.is_active.is_(True))).all())

    recent_msgs = list(
        reversed(
            db.scalars(
                select(DiscoveryMessage)
                .where(DiscoveryMessage.conversation_id == conv.id)
                .order_by(DiscoveryMessage.created_at.desc())
                .limit(4)
            ).all()
        )
    )
    ctx_overrides = _public_overrides(conv.temporary_overrides)
    if isinstance(conv.temporary_overrides, dict) and conv.temporary_overrides.get(
        "_shown_experience_titles"
    ):
        ctx_overrides["_shown_experience_titles"] = [
            strip_indirect_injection(str(t))[:120]
            for t in list(conv.temporary_overrides.get("_shown_experience_titles") or [])[-6:]
        ]

    gateway = ai_gateway or CrayzAIGateway(settings)
    actor_key = str(user.id) if user else (conv.session_key or "guest")
    safe_recent_turns = [
        {"role": m.role, "content": strip_indirect_injection(m.content)[:200]}
        for m in recent_msgs
        if not (isinstance(m.extracted_intent_json, dict) and m.extracted_intent_json.get("guardrail_blocked"))
    ]
    ai_ctx = MinimizedAIContext(
        city=user.home_city if user else "Bengaluru",
        active_overrides=ctx_overrides,
        recent_turns=safe_recent_turns,
        current_page=payload.current_page,
        viewing_experience_slug=payload.viewing_experience_slug,
    )
    gw_res = gateway.interpret_message(
        actor_key=actor_key,
        message=clean_msg,
        context=ai_ctx,
        valid_category_slugs=valid_cats,
    )

    proposal = gw_res.proposal or extract_deterministic_proposal(
        clean_msg, payload.quick_replies, viewing_experience_slug=payload.viewing_experience_slug
    )

    db.add(
        DiscoveryMessage(
            conversation_id=conv.id,
            user_id=user.id if user else None,
            session_key=conv.session_key,
            role="USER",
            content=clean_msg,
            extracted_intent_json=proposal.constraints.model_dump(exclude_none=True, mode="json"),
        )
    )
    db.flush()

    action = proposal.action
    if action == ConversationalAction.UNSUPPORTED_REQUEST:
        reply = proposal.clarification_question or (
            "I can only help with Bengaluru experience discovery and your own preferences."
        )
        db.add(
            DiscoveryMessage(
                conversation_id=conv.id,
                user_id=user.id if user else None,
                session_key=conv.session_key,
                role="ASSISTANT",
                content=reply,
            )
        )
        db.commit()
        return AskCrayzTurnResponse(
            action=action,
            assistant_message=reply,
            used_llm=gw_res.used_llm,
            fallback_reason=gw_res.fallback_reason,
            conversation=_build_conv_state(db, conv),
        )

    gamif_resp = _handle_gamification_aware_intent(
        db,
        user=user,
        clean_msg=clean_msg,
        conv=conv,
        payload=payload,
        used_llm=gw_res.used_llm,
        fallback_reason=gw_res.fallback_reason,
    )
    if gamif_resp is not None:
        return gamif_resp

    passport_resp = _handle_passport_aware_intent(
        db,
        user=user,
        clean_msg=clean_msg,
        conv=conv,
        payload=payload,
        used_llm=gw_res.used_llm,
        fallback_reason=gw_res.fallback_reason,
    )
    if passport_resp is not None:
        return passport_resp

    journey_resp = _handle_journey_aware_intent(
        db,
        user=user,
        clean_msg=clean_msg,
        conv=conv,
        payload=payload,
        used_llm=gw_res.used_llm,
        fallback_reason=gw_res.fallback_reason,
    )
    if journey_resp is not None:
        return journey_resp

    if action == ConversationalAction.RESET_CONVERSATION:
        conv.temporary_overrides = {}
        conv.last_intent_json = {}
        reply = (
            "Temporary session filters cleared. Showing recommendations from your saved "
            "preferences."
        )
        disc = generate_recommendations(
            db,
            request=DiscoveryRecommendationRequest(
                intent=StructuredDiscoveryIntent(starting_city="Bengaluru"),
                session_preferences=payload.session_preferences,
                session_key=conv.session_key,
            ),
            user=user,
        )
        _bind_scope(db, user=user, session_key=conv.session_key)
        db.add(
            DiscoveryMessage(
                conversation_id=conv.id,
                user_id=user.id if user else None,
                session_key=conv.session_key,
                role="ASSISTANT",
                content=reply,
                discovery_request_id=disc.discovery_request_id,
            )
        )
        db.commit()
        return AskCrayzTurnResponse(
            action=action,
            assistant_message=reply,
            used_llm=gw_res.used_llm,
            fallback_reason=gw_res.fallback_reason,
            conversation=_build_conv_state(db, conv),
            discovery_response=disc,
        )

    if action == ConversationalAction.VIEW_CURRENT_PREFERENCES:
        temp = _public_overrides(conv.temporary_overrides)
        saved_pref = (
            db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
            if user
            else None
        )
        saved_cats = saved_pref.preferred_categories if saved_pref else []
        saved_budget = (
            f"₹{round(saved_pref.budget_max_minor / 100)}"
            if saved_pref and saved_pref.budget_max_minor is not None
            else "Flexible"
        )
        reply = (
            f"Saved interests: {', '.join(saved_cats) or 'Open'} · Usual budget: {saved_budget}. "
            + (
                f"Active session filters: {temp}"
                if temp
                else "No temporary session filters active."
            )
        )
        db.add(
            DiscoveryMessage(
                conversation_id=conv.id,
                user_id=user.id if user else None,
                session_key=conv.session_key,
                role="ASSISTANT",
                content=reply,
            )
        )
        db.commit()
        return AskCrayzTurnResponse(
            action=action,
            assistant_message=reply,
            used_llm=gw_res.used_llm,
            fallback_reason=gw_res.fallback_reason,
            conversation=_build_conv_state(db, conv),
        )

    if action == ConversationalAction.ASK_EXPERIENCE_QUESTION and payload.viewing_experience_slug:
        reply = _answer_experience_question(db, payload.viewing_experience_slug, clean_msg)
        db.add(
            DiscoveryMessage(
                conversation_id=conv.id,
                user_id=user.id if user else None,
                session_key=conv.session_key,
                role="ASSISTANT",
                content=reply,
            )
        )
        db.commit()
        return AskCrayzTurnResponse(
            action=action,
            assistant_message=reply,
            used_llm=gw_res.used_llm,
            fallback_reason=gw_res.fallback_reason,
            conversation=_build_conv_state(db, conv),
        )

    if action == ConversationalAction.PROPOSE_PERMANENT_PREFERENCE_CHANGE:
        if user is None:
            reply = "Sign in to save permanent preference changes to your profile."
            db.add(
                DiscoveryMessage(
                    conversation_id=conv.id,
                    user_id=None,
                    session_key=conv.session_key,
                    role="ASSISTANT",
                    content=reply,
                )
            )
            db.commit()
            return AskCrayzTurnResponse(
                action=action,
                assistant_message=reply,
                used_llm=gw_res.used_llm,
                fallback_reason=gw_res.fallback_reason,
                conversation=_build_conv_state(db, conv),
            )

        saved_pref = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
        proposed = dict(proposal.proposed_permanent_changes)
        conf_id = str(uuid4())
        if "budget_max_minor" in proposed:
            field_key = "budget_max_minor"
            cur_val = (
                f"₹{round(saved_pref.budget_max_minor / 100)}"
                if saved_pref and saved_pref.budget_max_minor is not None
                else "Flexible"
            )
            prop_val = f"₹{round(int(proposed['budget_max_minor']) / 100)}"
            summary = f"Update usual budget from {cur_val} to {prop_val}"
        else:
            field_key = "remove_category"
            cur_val = saved_pref.preferred_categories if saved_pref else []
            prop_val = proposed.get("remove_category", "adventure")
            summary = f"Remove '{prop_val}' from your saved interests"

        overrides_copy = dict(conv.temporary_overrides or {})
        overrides_copy["_pending_confirmation"] = {
            "confirmation_id": conf_id,
            "changes": proposed,
        }
        conv.temporary_overrides = overrides_copy
        reply = f"{summary}. Please confirm if you'd like me to save this permanently."
        db.add(
            DiscoveryMessage(
                conversation_id=conv.id,
                user_id=user.id,
                role="ASSISTANT",
                content=reply,
            )
        )
        db.commit()
        return AskCrayzTurnResponse(
            action=action,
            assistant_message=reply,
            used_llm=gw_res.used_llm,
            fallback_reason=gw_res.fallback_reason,
            conversation=_build_conv_state(db, conv),
            pending_permanent_update=PendingPermanentUpdate(
                confirmation_id=conf_id,
                field_key=field_key,
                summary=summary,
                current_value=cur_val,
                proposed_value=prop_val,
            ),
        )

    # Multi-turn refinement / new discovery / request different recommendations
    merged = dict(conv.temporary_overrides or {})
    delta = proposal.constraints.model_dump(exclude_none=True, mode="json")
    prev_shown = list(merged.get("_shown_experience_ids") or [])
    prev_shown_titles = list(merged.get("_shown_experience_titles") or [])
    prev_shown_cats = list(merged.get("_last_shown_categories") or [])
    prev_excluded_cats = list(merged.get("excluded_categories") or [])
    if action == ConversationalAction.NEW_DISCOVERY:
        merged = {}
        if prev_excluded_cats:
            merged["excluded_categories"] = prev_excluded_cats
    elif (
        delta.get("clear_categories")
        or action == ConversationalAction.REQUEST_DIFFERENT_RECOMMENDATIONS
    ):
        merged.pop("requested_categories", None)
        merged.pop("requested_activities", None)
        merged.pop("understood_activity_label", None)
    if (
        action == ConversationalAction.REFINE_DISCOVERY
        and len(clean_msg.split()) >= 8
        and (
            delta.get("requested_categories")
            or delta.get("requested_activities")
            or delta.get("motivations")
        )
    ):
        if "starting_locality" not in delta:
            merged.pop("starting_locality", None)
        if "companion_mode" not in delta:
            merged.pop("companion_mode", None)
        if "budget_max_minor" not in delta:
            merged.pop("budget_max_minor", None)
    if delta.get("clear_budget"):
        merged.pop("budget_max_minor", None)
    if delta.get("requested_activities") or delta.get("understood_activity_label"):
        merged.pop("requested_categories", None)
        merged.pop("requested_activities", None)
        merged.pop("understood_activity_label", None)
        merged.pop("novelty_preference", None)
    if (
        delta.get("starting_locality")
        and not delta.get("requested_activities")
        and not delta.get("requested_categories")
    ):
        merged.pop("requested_activities", None)
        merged.pop("understood_activity_label", None)
        merged.pop("requested_categories", None)
        merged.pop("novelty_preference", None)
    if delta.get("requested_categories") and not delta.get("requested_activities"):
        merged.pop("requested_activities", None)
        merged.pop("understood_activity_label", None)
        merged.pop("novelty_preference", None)
    for key in (
        "requested_categories",
        "requested_activities",
        "understood_activity_label",
        "category_intent_strength",
        "excluded_categories",
        "motivations",
        "available_minutes",
        "budget_max_minor",
        "budget_is_hard",
        "starting_locality",
        "companion_mode",
        "accessibility_required",
        "indoor_outdoor_preference",
        "experience_format",
        "difficulty_preference",
        "novelty_preference",
    ):
        val = delta.get(key)
        if val is not None and val != []:
            if key == "excluded_categories":
                merged[key] = list(dict.fromkeys([*(merged.get(key) or []), *val]))
            else:
                merged[key] = val

    # If user explicitly rejects previous suggestions ("not for me", "don't like these"),
    # avoid the primary category of those rejected recommendations on subsequent turns
    # and enforce a 21-day no-repeat cooldown on the rejected batch.
    if re.search(
        r"\b(not for me|not my thing|don'?t like|dislike|hate|skip these|avoid these|not into)\b",
        clean_msg.lower(),
    ):
        from app.discovery.innovations import record_experience_cooldown

        recent_rej = []
        for raw_id in prev_shown[-3:]:
            try:
                recent_rej.append(UUID(str(raw_id)))
            except ValueError:
                continue
        if recent_rej:
            record_experience_cooldown(
                db,
                user_id=user.id if user else None,
                session_key=None if user else conv.session_key,
                experience_ids=recent_rej,
                days=21,
                reason="CHAT_REJECTION",
            )
        if prev_shown_cats and not delta.get("excluded_categories"):
            merged["excluded_categories"] = list(
                dict.fromkeys([*(merged.get("excluded_categories") or []), prev_shown_cats[0]])
            )

    prior_shown_uuids: list[UUID] = []
    for raw_id in prev_shown[-9:]:
        try:
            prior_shown_uuids.append(UUID(str(raw_id)))
        except ValueError:
            continue
    excluded_ids: list[UUID] = list(
        dict.fromkeys([*(payload.displayed_experience_ids or []), *prior_shown_uuids])
    )
    if action == ConversationalAction.REQUEST_DIFFERENT_RECOMMENDATIONS:
        merged["novelty_preference"] = "ADVENTUROUS"

    conv.temporary_overrides = merged
    conv.last_intent_json = _public_overrides(merged)

    from app.discovery.temporal import resolve_intended_date

    resolved_pref_date = resolve_intended_date(clean_msg)
    intent = StructuredDiscoveryIntent(
        raw_query=clean_msg[:300],
        starting_city="Bengaluru",
        preferred_date=resolved_pref_date,
        starting_locality=str(merged["starting_locality"])
        if merged.get("starting_locality")
        else None,
        requested_categories=list(merged.get("requested_categories", [])),
        requested_activities=list(merged.get("requested_activities", [])),
        understood_activity_label=(
            str(merged["understood_activity_label"])
            if merged.get("understood_activity_label")
            else None
        ),
        category_intent_strength=str(merged.get("category_intent_strength", "EXPLORATORY")),
        excluded_categories=list(merged.get("excluded_categories", [])),
        motivations=list(merged.get("motivations", [])),
        interests=list(merged.get("requested_categories", [])),
        available_minutes=int(merged["available_minutes"])
        if merged.get("available_minutes") is not None
        else None,
        budget_max_minor=int(merged["budget_max_minor"])
        if merged.get("budget_max_minor") is not None
        else None,
        budget_is_hard=bool(merged.get("budget_is_hard", True)),
        companion_mode=str(merged["companion_mode"]) if merged.get("companion_mode") else None,
        accessibility_required=bool(merged.get("accessibility_required", False)),
        indoor_outdoor_preference=(
            IndoorOutdoor(str(merged["indoor_outdoor_preference"]))
            if merged.get("indoor_outdoor_preference")
            else None
        ),
        experience_format=str(merged["experience_format"])
        if merged.get("experience_format")
        else None,
        novelty_preference=str(merged["novelty_preference"])
        if merged.get("novelty_preference")
        else None,
        excluded_experience_ids=excluded_ids,
        quick_replies=payload.quick_replies,
    )

    disc_response = generate_recommendations(
        db,
        request=DiscoveryRecommendationRequest(
            intent=intent,
            session_preferences=payload.session_preferences,
            session_key=conv.session_key,
        ),
        user=user,
    )
    if disc_response.recommendation_count < 3 and excluded_ids:
        fallback_excluded = list(payload.displayed_experience_ids or [])
        if len(fallback_excluded) < len(excluded_ids):
            intent_relaxed = intent.model_copy(
                update={"excluded_experience_ids": fallback_excluded}
            )
            disc_response = generate_recommendations(
                db,
                request=DiscoveryRecommendationRequest(
                    intent=intent_relaxed,
                    session_preferences=payload.session_preferences,
                    session_key=conv.session_key,
                ),
                user=user,
            )

    # Multi-activity combo clubbing (e.g. "adventure near Koramangala and then veg food nearby")
    from app.discovery.innovations import is_combo_request, split_combo_segments

    if is_combo_request(clean_msg) and disc_response.recommendations:
        segments = split_combo_segments(clean_msg)
        if len(segments) >= 2:
            stops = []
            first_card = disc_response.recommendations[0]
            stops.append(
                {
                    "stop_order": 1,
                    "intent_segment": segments[0],
                    "experience_id": str(first_card.experience_id),
                    "slug": first_card.slug,
                    "title": first_card.title,
                    "locality": first_card.locality,
                    "estimated_duration_minutes": first_card.estimated_duration_minutes,
                    "estimated_cost_min_minor": first_card.estimated_cost_min_minor,
                    "ticketing_url": first_card.ticketing_url,
                }
            )
            used_combo_ids = [first_card.experience_id]
            for idx, seg in enumerate(segments[1:], start=2):
                seg_prop = extract_deterministic_proposal(seg, [])
                seg_cats = list(seg_prop.constraints.requested_categories or [])
                seg_acts = list(seg_prop.constraints.requested_activities or [])
                if not seg_cats and any(k in seg.lower() for k in ("veg", "food", "lunch", "dinner", "breakfast", "cafe", "coffee", "restaurant")):
                    seg_cats = ["food"]
                seg_intent = StructuredDiscoveryIntent(
                    raw_query=seg[:300],
                    starting_city="Bengaluru",
                    starting_locality=intent.starting_locality,
                    preferred_date=intent.preferred_date,
                    requested_categories=seg_cats,
                    requested_activities=seg_acts,
                    category_intent_strength="EXPLORATORY",
                    companion_mode=intent.companion_mode,
                    excluded_experience_ids=used_combo_ids,
                )
                seg_resp = generate_recommendations(
                    db,
                    request=DiscoveryRecommendationRequest(
                        intent=seg_intent,
                        session_preferences=payload.session_preferences,
                        session_key=conv.session_key,
                    ),
                    user=user,
                )
                if seg_resp.recommendations:
                    nxt = seg_resp.recommendations[0]
                    used_combo_ids.append(nxt.experience_id)
                    stops.append(
                        {
                            "stop_order": idx,
                            "intent_segment": seg,
                            "experience_id": str(nxt.experience_id),
                            "slug": nxt.slug,
                            "title": nxt.title,
                            "locality": nxt.locality,
                            "estimated_duration_minutes": nxt.estimated_duration_minutes,
                            "estimated_cost_min_minor": nxt.estimated_cost_min_minor,
                            "ticketing_url": nxt.ticketing_url,
                        }
                    )
            if len(stops) >= 2:
                total_mins = sum((s["estimated_duration_minutes"] or 90) for s in stops)
                total_cost = sum((s["estimated_cost_min_minor"] or 0) for s in stops)
                disc_response.combo_bundle = {
                    "title": " + ".join(s["title"] for s in stops),
                    "locality": intent.starting_locality or "Bengaluru",
                    "stop_count": len(stops),
                    "total_duration_minutes": total_mins,
                    "total_cost_min_minor": total_cost,
                    "stops": stops,
                }

    new_shown = [
        *prev_shown,
        *(str(rec.experience_id) for rec in disc_response.recommendations),
    ]
    new_titles = [
        *prev_shown_titles,
        *(rec.title for rec in disc_response.recommendations),
    ]
    merged["_shown_experience_ids"] = list(dict.fromkeys(new_shown))[-12:]
    merged["_shown_experience_titles"] = list(dict.fromkeys(new_titles))[-9:]
    merged["_last_shown_categories"] = [
        rec.primary_category.slug
        for rec in disc_response.recommendations
        if rec.primary_category and rec.primary_category.slug
    ]
    conv.temporary_overrides = merged
    assistant_reply = _build_grounded_reply(disc_response, intent, action)
    if (
        proposal.clarification_question
        and disc_response.recommendation_count > 0
        and proposal.clarification_question.strip() not in assistant_reply
    ):
        assistant_reply = f"{assistant_reply}\n\n{proposal.clarification_question.strip()}"

    from app.discovery.live_events import (
        extract_comedy_event_query,
        fetch_live_comedy_happenings,
        format_live_events_summary,
    )

    comedy_q = extract_comedy_event_query(clean_msg)
    live_events_payload: list[dict[str, str]] = []
    if comedy_q.needs_live_verification:
        venue_titles = [rec.title for rec in disc_response.recommendations]
        live_results = fetch_live_comedy_happenings(
            venue_titles,
            query=comedy_q,
            settings=settings,
        )
        live_events_payload = [ev.to_dict() for ev in live_results]

        # For sports matches / parades / expos, only keep event-dependent venues
        # when a confirmed live event was found on the internet.
        if comedy_q.is_sports or comedy_q.is_parade_or_expo:
            confirmed_haystack = " ".join(
                f"{ev.venue_name or ''} {ev.title} {ev.snippet}".lower() for ev in live_results
            )
            filtered_recs = [
                rec
                for rec in disc_response.recommendations
                if (
                    live_results
                    and (
                        rec.title.lower() in confirmed_haystack
                        or any(
                            tok in confirmed_haystack
                            for tok in rec.title.lower().split()
                            if len(tok) > 4
                        )
                    )
                )
            ]
            if len(filtered_recs) != len(disc_response.recommendations):
                disc_response = disc_response.model_copy(
                    update={
                        "recommendations": filtered_recs,
                        "recommendation_count": len(filtered_recs),
                    }
                )
                if not filtered_recs:
                    assistant_reply = (
                        "I checked Bengaluru stadiums and event venues against live web "
                        "listings and didn't find any confirmed matches or events happening "
                        "for that day."
                    )

        assistant_reply = (
            assistant_reply
            + format_live_events_summary(
                live_results,
                query=comedy_q,
                venue_titles=venue_titles,
            )
        )

    _bind_scope(db, user=user, session_key=conv.session_key)
    from app.analytics.events import emit_analytics_event
    from app.discovery.retention import compute_retention_expiry
    from app.models.enums import DiscoveryEventType

    if action in {
        ConversationalAction.REFINE_DISCOVERY,
        ConversationalAction.REQUEST_DIFFERENT_RECOMMENDATIONS,
    }:
        emit_analytics_event(
            db,
            event_type=DiscoveryEventType.DISCOVERY_REFINED,
            discovery_request_id=disc_response.discovery_request_id,
            user_id=user.id if user else None,
            session_key=None if user else conv.session_key,
            dedup_key=f"refined:{disc_response.discovery_request_id}",
            metadata={"action": action.value},
        )
    ret_until = compute_retention_expiry(is_authenticated=user is not None)
    conv.retained_until = ret_until
    db.add(
        DiscoveryMessage(
            conversation_id=conv.id,
            user_id=user.id if user else None,
            session_key=conv.session_key,
            role="ASSISTANT",
            content=assistant_reply,
            extracted_intent_json=delta,
            discovery_request_id=disc_response.discovery_request_id,
            retained_until=ret_until,
        )
    )
    db.commit()

    return AskCrayzTurnResponse(
        action=action,
        assistant_message=assistant_reply,
        used_llm=gw_res.used_llm,
        fallback_reason=gw_res.fallback_reason,
        conversation=_build_conv_state(db, conv),
        discovery_response=disc_response,
        live_events=live_events_payload,
    )


def _build_grounded_reply(
    disc: DiscoveryRecommendationResponse,
    intent: StructuredDiscoveryIntent,
    action: ConversationalAction,
) -> str:
    """Build a contextual, grounded conversational reply from actual verified results."""
    if disc.conflict_detected == "FAMILY_WITH_AGE_RESTRICTED_ACTIVITY":
        return disc.status_message

    if disc.recommendation_count == 0:
        theme = extract_theme_intent(intent.raw_query) if intent.raw_query else None
        if theme is not None:
            return (
                f"I couldn't find any verified {theme.label} right now. "
                f"{theme.clarification_question}"
            )
        if intent.understood_activity_label:
            act_slug = intent.requested_activities[0] if intent.requested_activities else ""
            if act_slug in {"swimming", "water-parks", "boating", "waterfalls"}:
                return (
                    f"I couldn't find a verified {intent.understood_activity_label} experience "
                    "right now. Would you like to explore other water-related activities?"
                )
            rel_acts = ACTIVITY_RELATED_ACTIVITIES.get(act_slug, ())
            if rel_acts:
                from app.discovery.taxonomy import ACTIVITY_LABELS

                rel_names = [ACTIVITY_LABELS.get(a, a.replace("-", " ")) for a in rel_acts[:2]]
                return (
                    f"I couldn't find a verified {intent.understood_activity_label} experience "
                    f"right now. Would you like to explore {' or '.join(rel_names)}, "
                    "or try another activity?"
                )
            return (
                f"I couldn't find a verified {intent.understood_activity_label} experience "
                "right now. Would you like to try another activity?"
            )
        if "adventure" in intent.requested_categories and intent.budget_max_minor is not None:
            rupees = round(intent.budget_max_minor / 100)
            return (
                f"I couldn't find a verified adventure or trek within your ₹{rupees} budget. "
                "Would you like to consider another outdoor activity, or keep this requirement?"
            )
        if intent.requested_categories:
            cat = intent.requested_categories[0].replace("-", " ")
            return (
                f"I couldn't find an exact verified {cat} match with every strict filter. "
                "Would you like to explore closely related verified experiences instead?"
            )
        return disc.status_message

    if action == ConversationalAction.REQUEST_DIFFERENT_RECOMMENDATIONS:
        return "Let's explore something outside your usual interests."

    raw_lower = (intent.raw_query or "").lower()
    is_celebration = any(
        w in raw_lower
        for w in (
            "birthday",
            "anniversary",
            "celebrate",
            "celebration",
            "party",
            "something different",
            "something fun",
            "exciting",
        )
    )
    theme = extract_theme_intent(intent.raw_query) if (intent.raw_query and not is_celebration) else None
    if theme is not None and disc.recommendation_count > 0:
        return f"{theme.clarification_question} Here are verified options matching {theme.label}."

    if disc.match_summary_type in {"CLOSEST", "ALTERNATIVE"}:
        if intent.understood_activity_label:
            if any(
                a in {"pub-activity", "nightlife", "live-music", "stand-up-comedy"}
                for a in intent.requested_activities
            ):
                return (
                    f"I couldn't find a verified {intent.understood_activity_label} right now, "
                    "but these are the closest social and entertainment experiences available."
                )
            return (
                f"I couldn't find a verified {intent.understood_activity_label} experience "
                "right now, but these are the closest related experiences available."
            )
        if "adventure" in intent.requested_categories:
            return (
                "I don't have an exact verified adventure match right now, "
                "but these experiences offer outdoor exploration and a chance to try "
                "something different."
            )
        if "creative-experiences" in intent.requested_categories:
            return (
                "I couldn't find a verified creative workshop matching your preferences, "
                "but you might enjoy these photography or cultural experiences."
            )
        return "These are the closest verified experiences to what you're looking for."

    if intent.companion_mode == "FAMILY" and disc.recommendation_count > 0:
        raw_l = (intent.raw_query or "").lower()
        loc_note = f" around {intent.starting_locality}" if intent.starting_locality else ""
        if any(w in raw_l for w in ("birthday", "anniversary", "celebrat")):
            base_msg = (
                f"Here are exciting, family-friendly experiences{loc_note} great for a "
                "memorable birthday outing."
            )
            if any(w in raw_l for w in ("veg", "vegetarian")) and any(
                w in raw_l for w in ("lunch", "dinner", "brunch", "food")
            ):
                base_msg += (
                    " You can easily pair these with a great vegetarian family lunch nearby "
                    "(such as Bistro Claytopia's café, Sattvam, or Koramangala 4th/5th Block "
                    "veg dining)."
                )
            return base_msg
        return f"Here are some active, family-friendly experiences{loc_note}."

    return disc.status_message


def confirm_permanent_preferences(
    db: Session,
    *,
    conversation_id: UUID,
    payload: ConfirmPreferencesRequest,
    user: User,
) -> DiscoveryConversationStateResponse:
    bind_rls_context(db, user_id=user.id)
    conv = db.get(DiscoveryConversation, conversation_id)
    if conv is None or conv.user_id != user.id:
        raise ResourceNotFoundError("Conversation not found.")

    overrides_copy = dict(conv.temporary_overrides or {})
    pending = overrides_copy.get("_pending_confirmation")

    if payload.confirmation_id is not None:
        if (
            not isinstance(pending, dict)
            or pending.get("confirmation_id") != payload.confirmation_id
        ):
            raise AppError(
                message="Confirmation token is stale or has already been used.",
                code="stale_confirmation",
                status_code=409,
            )
        to_apply = dict(pending.get("changes", {}))
        overrides_copy.pop("_pending_confirmation", None)
        conv.temporary_overrides = overrides_copy
    else:
        to_apply = payload.overrides or _public_overrides(overrides_copy)

    pref = db.scalar(select(UserPreference).where(UserPreference.user_id == user.id))
    if pref is None:
        pref = UserPreference(user_id=user.id)
        db.add(pref)

    if to_apply.get("remove_category"):
        rem = str(to_apply["remove_category"])
        pref.preferred_categories = [c for c in pref.preferred_categories if c != rem]
    if to_apply.get("requested_categories"):
        cats = [str(c) for c in list(to_apply["requested_categories"])]
        pref.preferred_categories = cats
        for slug in cats:
            aff = db.scalar(
                select(UserInterestAffinity).where(
                    UserInterestAffinity.user_id == user.id,
                    UserInterestAffinity.category_slug == slug,
                )
            )
            if aff is None:
                db.add(
                    UserInterestAffinity(
                        user_id=user.id,
                        category_slug=slug,
                        affinity_score=Decimal("0.8000"),
                        source="EXPLICIT",
                        sample_count=1,
                    )
                )
            else:
                aff.affinity_score = Decimal("0.8500")
                aff.source = "EXPLICIT"
                aff.sample_count += 1

    if to_apply.get("budget_max_minor") is not None:
        pref.budget_max_minor = int(to_apply["budget_max_minor"])
    if to_apply.get("available_minutes") is not None:
        pref.preferred_duration_minutes = int(to_apply["available_minutes"])
    if to_apply.get("companion_mode"):
        pref.preferred_companion_modes = [str(to_apply["companion_mode"])]
    if to_apply.get("experience_format"):
        pref.preferred_experience_format = str(to_apply["experience_format"])
    if to_apply.get("starting_locality"):
        pref.preferred_locality = str(to_apply["starting_locality"])

    db.add(
        DiscoveryMessage(
            conversation_id=conv.id,
            user_id=user.id,
            role="SYSTEM",
            content="Confirmed and saved this preference update to your profile.",
            extracted_intent_json=to_apply,
        )
    )
    db.commit()
    return _build_conv_state(db, conv)


def reset_conversation_context(
    db: Session, *, conversation_id: UUID, user: User | None, session_key: str | None
) -> DiscoveryConversationStateResponse:
    conv = _get_or_create_conversation(
        db, user=user, session_key=session_key, conversation_id=conversation_id
    )
    conv.temporary_overrides = {}
    conv.last_intent_json = {}
    db.add(
        DiscoveryMessage(
            conversation_id=conv.id,
            user_id=user.id if user else None,
            session_key=conv.session_key,
            role="SYSTEM",
            content="Cleared temporary session preferences. Back to your saved defaults.",
            extracted_intent_json={},
        )
    )
    db.commit()
    return _build_conv_state(db, conv)


def delete_user_conversations(db: Session, *, user: User) -> int:
    """User-initiated deletion of all Ask CRAYZ conversations and raw messages."""
    from sqlalchemy import delete as sa_delete

    _bind_scope(db, user=user, session_key=None)
    res = db.execute(
        sa_delete(DiscoveryConversation).where(DiscoveryConversation.user_id == user.id)
    )
    db.commit()
    return int(res.rowcount or 0)
