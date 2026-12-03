"""Idempotent seeder for the CRAYZME Complete Directory of Famous Religious Places in Bengaluru (184 entries, 25 festivals, 18 trails, 18 experience categories)."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import psycopg

from app.core.config import get_settings


@dataclass(frozen=True, slots=True)
class ReligiousPlaceSpec:
    place_no: int
    name: str
    religion_or_tradition: str
    subregion: str
    locality: str
    address: str | None
    primary_speciality: str
    experience_categories: tuple[str, ...]
    visitor_eligibility: str = "Public"
    unique_priority: bool = False
    is_extended_day_trip: bool = False
    is_research_lead: bool = False
    data_quality_note: str | None = None
    linked_experience_slug: str | None = None


def _h(
    no: int,
    name: str,
    sub: str,
    loc: str,
    spec: str,
    cats: tuple[str, ...] = ("Sacred architecture", "Spiritual pilgrimage"),
    *,
    unique: bool = False,
    extended: bool = False,
    note: str | None = None,
    slug: str | None = None,
) -> ReligiousPlaceSpec:
    return ReligiousPlaceSpec(
        place_no=no,
        name=name,
        religion_or_tradition="Hinduism",
        subregion=sub,
        locality=loc,
        address=f"{loc}, Bengaluru region",
        primary_speciality=spec,
        experience_categories=cats,
        visitor_eligibility="Outstation / Day trip" if extended else "Public",
        unique_priority=unique,
        is_extended_day_trip=extended,
        is_research_lead=False,
        data_quality_note=note,
        linked_experience_slug=slug,
    )


RELIGIOUS_PLACES_184: tuple[ReligiousPlaceSpec, ...] = (
    # =========================================================================
    # 1. FAMOUS HINDU TEMPLES (1 - 85)
    # South Bengaluru (1 - 18)
    # =========================================================================
    _h(1, "Dodda Basavana Gudi (Bull Temple)", "South Bengaluru", "Basavanagudi", "Giant monolithic Nandi and Kadalekayi Parishe festival", ("Sacred sculpture", "Religious festivals", "Ancient history"), unique=True, slug="dodda-basavana-gudi-bull-temple"),
    _h(2, "Dodda Ganapathi Temple", "South Bengaluru", "Basavanagudi", "Massive Ganesha idol and butter decoration", ("Sacred sculpture", "Spiritual pilgrimage"), unique=True, slug="dodda-basavana-gudi-bull-temple"),
    _h(3, "Gavi Gangadhareshwara Temple", "South Bengaluru", "Gavipuram", "Ancient cave temple and solar alignment during Makara Sankranti", ("Sacred astronomy", "Sacred architecture", "Ancient history"), unique=True, slug="gavi-gangadhareshwara-temple-cave-temple-architecture-and-heritage-visit-36"),
    _h(4, "Ragigudda Anjaneya Temple", "South Bengaluru", "Jayanagar 9th Block", "Hilltop Hanuman shrine", ("Hill pilgrimage", "Spiritual pilgrimage"), slug="ragigudda-anjaneya-temple-jayanagar"),
    _h(5, "Banashankari Amma Temple", "South Bengaluru", "Banashankari", "Goddess worship and Rahu Kala rituals", ("Spiritual pilgrimage", "Sacred food traditions"), slug="banashankari-temple-bengaluru"),
    _h(6, "Karya Siddhi Anjaneya Temple", "South Bengaluru", "Girinagar", "Hanuman devotion and coconut offerings", ("Spiritual pilgrimage",), slug="sri-karya-siddhi-anjaneya-temple-girinagar"),
    _h(7, "Ramanjaneya Temple", "South Bengaluru", "Hanumanthanagar", "Hilltop Rama and Hanuman sculptures", ("Sacred sculpture", "Hill pilgrimage"), slug="ramanjaneya-temple-hanumanthanagar"),
    _h(8, "Vasantha Vallabharaya Temple", "South Bengaluru", "Vasanthapura", "Historic Vishnu shrine", ("Ancient history", "Sacred architecture")),
    _h(9, "Hulimavu Cave Temple", "South Bengaluru", "Hulimavu", "Natural rock cave and meditation", ("Meditation", "Sacred architecture")),
    _h(10, "Panchalinga Nageshwara Temple", "South Bengaluru", "Begur", "Ancient inscription mentioning Bengaluru", ("Archaeology and inscriptions", "Ancient history"), unique=True, slug="nageshwara-temple-begur-electronic-city"),
    _h(11, "Raghavendra Swamy Mutt", "South Bengaluru", "N.R. Colony", "Madhwa philosophy", ("Religious philosophy", "Religious literature")),
    _h(12, "Sringeri Shankara Math", "South Bengaluru", "Shankarapura", "Advaita Vedanta and Vedic traditions", ("Religious philosophy", "Religious literature")),
    _h(13, "Subramanya Swamy Temple", "South Bengaluru", "V.V. Puram", "Subramanya worship", ("Spiritual pilgrimage",)),
    _h(14, "Prasanna Ganapathi Temple", "South Bengaluru", "Jayanagar", "Ganesha devotion", ("Spiritual pilgrimage",)),
    _h(15, "Champakadhama Swamy Temple", "South Bengaluru", "Bannerghatta", "Hill temple and Vishnu worship", ("Hill pilgrimage", "Ancient history"), slug="champakadama-swamy-temple-bannerghatta"),
    _h(16, "Thimmarayaswamy Fort Temple", "South Bengaluru", "Bettadasanapura", "Hilltop temple and fort heritage", ("Ancient history", "Hill pilgrimage"), slug="thimmarayaswamy-fort-temple-bettadasanapura"),
    _h(17, "Meenakshi Sundareswarar Temple", "South Bengaluru", "Bannerghatta Road", "Tamil temple architecture", ("Sacred architecture",)),
    _h(18, "Shanmukha Temple", "South Bengaluru", "Rajarajeshwari Nagar", "Six-faced Murugan-themed temple tower", ("Sacred architecture", "Sacred sculpture"), unique=True),
    # Central Bengaluru (19 - 27)
    _h(19, "Kote Venkataramana Temple", "Central Bengaluru", "Kalasipalya", "Mysore royal heritage and carved pillars", ("Sacred architecture", "Ancient history")),
    _h(20, "Dharmaraya Swamy Temple", "Central Bengaluru", "Nagarathpet", "Bengaluru Karaga festival and Draupadi worship", ("Religious festivals", "Interfaith discovery", "Ancient history"), unique=True),
    _h(21, "Halasuru Someshwara Temple", "Central Bengaluru", "Ulsoor", "Historic Shiva temple and Vijayanagara architecture", ("Ancient history", "Sacred architecture", "Archaeology and inscriptions")),
    _h(22, "Muthyalamma Temple", "Central Bengaluru", "Shivajinagar", "Local goddess traditions", ("Spiritual pilgrimage",)),
    _h(23, "Annamma Devi Temple", "Central Bengaluru", "Gandhinagar", "Bengaluru's traditional guardian goddess", ("Spiritual pilgrimage", "Religious festivals")),
    _h(24, "Dandu Mariamman Temple", "Central Bengaluru", "Shivajinagar", "Tamil devotional and Cantonment heritage", ("Spiritual pilgrimage", "Ancient history")),
    _h(25, "Kote Anjaneya Temple", "Central Bengaluru", "KR Market", "Traditional Hanuman worship", ("Spiritual pilgrimage",)),
    _h(26, "Sri Ranganathaswamy Temple", "Central Bengaluru", "Balepet", "Historic old-city Vishnu shrine", ("Ancient history", "Sacred architecture")),
    _h(27, "Sri Kashi Vishwanatha Temple", "Central Bengaluru", "Balepet", "Traditional Shiva worship", ("Spiritual pilgrimage",)),
    # West Bengaluru (28 - 39)
    _h(28, "ISKCON Sri Radha Krishna Temple", "West Bengaluru", "Rajajinagar", "Krishna devotion, monumental architecture and devotional music", ("Sacred architecture", "Sacred music", "Sacred food traditions"), slug="iskcon-sri-radha-krishna-temple-rajajinagar"),
    _h(29, "Kadu Malleshwara Temple", "West Bengaluru", "Malleshwaram", "Historic Shiva temple associated with the neighbourhood's name", ("Ancient history", "Sacred architecture"), slug="kadu-malleshwara-temple"),
    _h(30, "Dakshina Mukha Nandi Tirtha Temple", "West Bengaluru", "Malleshwaram", "Continuous water flow from Nandi onto a Shiva lingam", ("Sacred architecture", "Ancient history"), unique=True, slug="dakshina-mukha-nandi-tirtha-temple"),
    _h(31, "Gangamma Devi Temple", "West Bengaluru", "Malleshwaram", "Gangamma Jatre festival", ("Religious festivals", "Spiritual pilgrimage")),
    _h(32, "Lakshmi Narasimha Swamy Temple", "West Bengaluru", "Malleshwaram", "Narasimha worship", ("Spiritual pilgrimage",)),
    _h(33, "Rajarajeshwari Temple", "West Bengaluru", "RR Nagar", "Elaborate goddess temple architecture", ("Sacred architecture", "Spiritual pilgrimage"), slug="sri-rajarajeshwari-temple-rr-nagar"),
    _h(34, "Dwadasha Jyotirlinga Temple", "West Bengaluru", "Omkar Hills", "Twelve Jyotirlinga representations in one complex", ("Spiritual pilgrimage", "Hill pilgrimage"), unique=True, slug="omkar-hills-dwadasha-jyotirlinga-temple"),
    _h(35, "Gali Anjaneya Swamy Temple", "West Bengaluru", "Mysore Road", "Historic Hanuman shrine", ("Spiritual pilgrimage",), slug="gali-anjaneya-swamy-temple-mysore-road"),
    _h(36, "Lakshmi Narasimha Swamy Temple", "West Bengaluru", "Attiguppe", "Narasimha devotion", ("Spiritual pilgrimage",)),
    _h(37, "Panchamukhi Ganesha Temple", "West Bengaluru", "Kengeri", "Five-faced Ganesha", ("Sacred sculpture", "Spiritual pilgrimage"), slug="shri-panchamukhi-ganesha-temple-kengeri"),
    _h(38, "Maruthi Mandir", "West Bengaluru", "Vijayanagar", "Prominent neighbourhood Hanuman shrine", ("Spiritual pilgrimage",)),
    _h(39, "ISKCON Vaikuntha Hill", "West Bengaluru", "Vasanthapura", "Monumental Venkateshwara temple inspired by Tirumala", ("Sacred architecture", "Spiritual pilgrimage")),
    # East Bengaluru (40 - 51)
    _h(40, "Chokkanathaswamy Temple", "East Bengaluru", "Domlur", "Chola-period Vishnu temple and inscriptions", ("Archaeology and inscriptions", "Ancient history", "Sacred architecture"), unique=True),
    _h(41, "Sri Surya Narayana Temple", "East Bengaluru", "Domlur", "Rare temple dedicated to the Sun God", ("Sacred astronomy", "Sacred architecture"), unique=True),
    _h(42, "Shivoham Shiva Temple", "East Bengaluru", "Murugeshpalya", "65-foot Shiva sculpture", ("Sacred sculpture", "Spiritual pilgrimage"), unique=True),
    _h(43, "Kashi Vishveshwara Temple", "East Bengaluru", "Kadugodi", "Historic Shiva shrine", ("Ancient history", "Spiritual pilgrimage")),
    _h(44, "Mahabaleshwara Temple", "East Bengaluru", "KR Puram", "Shiva devotion", ("Spiritual pilgrimage",)),
    _h(45, "Sathya Sai Brindavan Ashram", "East Bengaluru", "Kadugodi", "Sai devotional gatherings and bhajans", ("Sacred music", "Meditation")),
    _h(46, "Jagannath Temple", "East Bengaluru", "Agara, HSR Layout", "Odia traditions and Rath Yatra", ("Religious festivals", "Spiritual pilgrimage")),
    _h(47, "Someshwara Temple", "East Bengaluru", "Agara", "Traditional Shiva worship", ("Spiritual pilgrimage",)),
    _h(48, "Venkateshwara Swamy Temple", "East Bengaluru", "Bellandur", "Vishnu devotion", ("Spiritual pilgrimage",), slug="sri-venkateshwara-swamy-temple-bellandur"),
    _h(49, "Ayyappa Temple", "East Bengaluru", "Indiranagar", "Kerala-style Ayyappa worship", ("Sacred architecture", "Religious festivals")),
    _h(50, "Ayyappa Temple", "East Bengaluru", "Madiwala", "Mandala season and Kerala religious traditions", ("Religious festivals", "Spiritual pilgrimage")),
    _h(51, "Shirdi Sai Baba Temple", "East Bengaluru", "Cambridge Layout", "Sai devotional traditions", ("Spiritual pilgrimage", "Sacred music")),
    # North Bengaluru (52 - 58)
    _h(52, "Venugopalaswamy Temple", "North Bengaluru", "Yelahanka Old Town", "Historic Krishna worship", ("Ancient history", "Spiritual pilgrimage")),
    _h(53, "Vishwanatheshwara Temple", "North Bengaluru", "Yelahanka", "Shiva worship", ("Spiritual pilgrimage",)),
    _h(54, "Varadaraja Swamy Temple", "North Bengaluru", "Singapura", "Vishnu devotion", ("Spiritual pilgrimage",)),
    _h(55, "Venugopalaswamy Temple", "North Bengaluru", "Devanahalli Fort", "Historical temple with carved pillars", ("Sacred architecture", "Ancient history"), slug="venugopalaswamy-temple-devanahalli"),
    _h(56, "Ganesha Temple", "North Bengaluru", "RT Nagar", "Local devotional traditions", ("Spiritual pilgrimage",)),
    _h(57, "Anjaneya Swamy Temple", "North Bengaluru", "Hebbal", "Hanuman devotion", ("Spiritual pilgrimage",)),
    _h(58, "Kodigehalli Anjaneya Temple", "North Bengaluru", "Kodigehalli", "Neighbourhood spiritual heritage", ("Spiritual pilgrimage",)),
    # Outskirts of Bengaluru (59 - 85)
    _h(59, "Bhoga Nandeeshwara Temple", "Outskirts of Bengaluru", "Nandi village", "Ancient temple complex, intricate stone carvings and sacred stepped tank", ("Sacred architecture", "Ancient history", "Religious heritage photography"), unique=True, slug="bhoga-nandeeshwara-temple"),
    _h(60, "Yoga Nandeeshwara Temple", "Outskirts of Bengaluru", "Nandi Hills", "Historic hilltop Shiva shrine", ("Hill pilgrimage", "Ancient history"), slug="nandi-hills-hilltop-walk-sunrise-viewpoints-fort-heritage-walk-20"),
    _h(61, "Ghati Subramanya Temple", "Outskirts of Bengaluru", "Doddaballapura", "Subramanya and Narasimha worship", ("Spiritual pilgrimage",), slug="ghati-subramanya-temple-visit-spiritual-cultural-experience-38"),
    _h(62, "Chikka Tirupati Temple", "Outskirts of Bengaluru", "Sarjapura–Malur Road", "Venkateshwara pilgrimage", ("Spiritual pilgrimage",), slug="chikka-tirupathi-temple"),
    _h(63, "Gangadhareshwara Temple", "Outskirts of Bengaluru", "Shivagange", "Sacred hill, cave shrine and pilgrimage trek", ("Hill pilgrimage", "Spiritual pilgrimage"), slug="shivagange-hill"),
    _h(64, "Lakshmi Narasimha Temple", "Outskirts of Bengaluru", "Devarayanadurga", "Hilltop pilgrimage and scenic surroundings", ("Hill pilgrimage", "Spiritual pilgrimage"), extended=True, note="Devarayanadurga should be classified as an extended day trip rather than a Bengaluru city destination.", slug="devarayana-durga-hill-temples-temple-to-temple-walk-viewpoints-nearby-namada-chilume-51"),
    _h(65, "Bhoga Narasimha Temple", "Outskirts of Bengaluru", "Devarayanadurga", "Historic Vishnu shrine", ("Ancient history", "Hill pilgrimage"), extended=True, note="Devarayanadurga should be classified as an extended day trip rather than a Bengaluru city destination.", slug="devarayana-durga-hill-temples-temple-to-temple-walk-viewpoints-nearby-namada-chilume-51"),
    _h(66, "Ranganathaswamy Temple", "Outskirts of Bengaluru", "Magadi", "Vijayanagara architectural heritage", ("Sacred architecture", "Ancient history"), slug="magadi-ranganatha-swamy-temple"),
    _h(67, "Chennakeshava Temple", "Outskirts of Bengaluru", "Haragadde, Jigani", "Historical stone architecture", ("Sacred architecture", "Ancient history"), slug="chennakeshava-temple-haragadde"),
    _h(68, "Kambada Ganapathi Temple", "Outskirts of Bengaluru", "Anekal", "Ganesha shrine associated with a stone pillar", ("Sacred architecture", "Spiritual pilgrimage"), slug="kambada-ganapathi-temple-anekal"),
    _h(69, "Chennakeshava Temple", "Outskirts of Bengaluru", "Anekal", "Traditional Vishnu temple", ("Sacred architecture", "Spiritual pilgrimage"), slug="chennakeshava-temple-anekal"),
    _h(70, "Amrita Mallikarjuna Temple", "Outskirts of Bengaluru", "Anekal", "Shiva worship", ("Spiritual pilgrimage",), slug="ancient-shiva-temple-anekal"),
    _h(71, "Lakshmi Thimmaraya Swamy Temple", "Outskirts of Bengaluru", "Avathi Betta", "Hilltop temple and countryside views", ("Hill pilgrimage", "Ancient history"), slug="sri-lakshmi-thimmaraya-swamy-temple-avathi"),
    _h(72, "Amaranarayana Temple", "Outskirts of Bengaluru", "Kaiwara", "Vishnu worship and historical heritage", ("Ancient history", "Sacred architecture"), slug="kaiwara-amaranarayana-kailasagiri-circuit"),
    _h(73, "Kailasagiri Cave Temple", "Outskirts of Bengaluru", "Kaiwara", "Rock-cut cave temple complex", ("Sacred architecture", "Hill pilgrimage"), slug="kaiwara-amaranarayana-kailasagiri-circuit"),
    _h(74, "Chennakeshava Temple", "Outskirts of Bengaluru", "Sondekoppa", "Traditional temple craftsmanship", ("Sacred architecture",)),
    _h(75, "Chandramouleshwara Temple", "Outskirts of Bengaluru", "Sondekoppa", "Shiva temple heritage", ("Ancient history", "Sacred architecture")),
    _h(76, "Dharmeshwara Temple", "Outskirts of Bengaluru", "Aigandapura", "Rural religious heritage", ("Ancient history",)),
    _h(77, "Gopalakrishna Temple", "Outskirts of Bengaluru", "Aigandapura", "Traditional Krishna worship", ("Spiritual pilgrimage",)),
    _h(78, "Kodandarama Temple", "Outskirts of Bengaluru", "Sarjapura", "Rama worship", ("Spiritual pilgrimage",), slug="sri-kodanda-rama-swamy-temple-sarjapura"),
    _h(79, "Chennakeshava Temple", "Outskirts of Bengaluru", "Chikkajala", "Hoysala architectural heritage", ("Sacred architecture", "Ancient history")),
    _h(80, "Kolaramma Temple", "Outskirts of Bengaluru", "Kolar", "Chola-era inscriptions and sculpture", ("Archaeology and inscriptions", "Ancient history"), extended=True, note="Kolar should be classified as an extended day trip rather than a Bengaluru city destination.", slug="kolaramma-temple-kolar"),
    _h(81, "Someshwara Temple", "Outskirts of Bengaluru", "Kolar", "Elaborate Vijayanagara architecture", ("Sacred architecture", "Ancient history"), extended=True, note="Kolar should be classified as an extended day trip rather than a Bengaluru city destination.", slug="someshwara-temple-kolar"),
    _h(82, "Kotilingeshwara Temple", "Outskirts of Bengaluru", "Kammasandra, Kolar", "Large collection of Shiva lingams", ("Sacred sculpture", "Spiritual pilgrimage"), extended=True, note="Kolar should be classified as an extended day trip rather than a Bengaluru city destination."),
    _h(83, "Aprameya Swamy Temple", "Outskirts of Bengaluru", "Doddamallur, Channapatna", "Ambegalu Krishna, crawling Krishna idol", ("Ancient history", "Sacred sculpture"), extended=True, note="Channapatna should be classified as an extended day trip rather than a Bengaluru city destination."),
    _h(84, "Revana Siddeshwara Temple", "Outskirts of Bengaluru", "Ramanagara", "Hilltop pilgrimage", ("Hill pilgrimage", "Spiritual pilgrimage")),
    _h(85, "Vishwa Shanti Ashram", "Outskirts of Bengaluru", "Arasinakunte, Nelamangala", "Monumental Vishwaroopa sculpture", ("Sacred sculpture", "Spiritual pilgrimage"), unique=True, slug="sri-vishwaroopa-vijaya-vittala-temple-nelamangala"),

    # =========================================================================
    # 2. FAMOUS CHURCHES, CATHEDRALS & CHRISTIAN PILGRIMAGE CENTRES (86 - 115)
    # =========================================================================
    ReligiousPlaceSpec(86, "St. Mary's Basilica, Bengaluru", "Christianity", "Churches & Christian Shrines", "Shivaji Nagar", "XJM3+QQ3, MF Norrona St, Shivaji Nagar, Bengaluru, Karnataka 560051, India", "Gothic architecture, stained glass and annual September feast", ("Sacred architecture", "Religious festivals", "Religious heritage photography"), unique_priority=True),
    ReligiousPlaceSpec(87, "CSI St. Mark's Cathedral", "Christianity", "Churches & Christian Shrines", "Shivaji Nagar / MG Road", "1, Mahatma Gandhi Rd, Shanthala Nagar, Shivaji Nagar, Bengaluru, Karnataka 560001, India", "Colonial-era cathedral, historic interiors and church music", ("Sacred architecture", "Sacred music", "Ancient history")),
    ReligiousPlaceSpec(88, "St Patrick's Church", "Christianity", "Churches & Christian Shrines", "Ashok Nagar / Brigade Rd", "15K, Brigade Rd, Shanthala Nagar, Ashok Nagar, Bengaluru, Karnataka 560025, India", "Historic Catholic church associated with Irish troops", ("Sacred architecture", "Ancient history")),
    ReligiousPlaceSpec(89, "CSI Holy Trinity Church", "Christianity", "Churches & Christian Shrines", "Jogupalya / Trinity Circle", "Trinity Circle-8, Mahatma Gandhi Rd, Near head office bldg, Jogupalya, Bengaluru, Karnataka 560008, India", "English Renaissance architecture and colonial memorials", ("Sacred architecture", "Ancient history"), unique_priority=True),
    ReligiousPlaceSpec(90, "St Francis Xavier Cathedral", "Christianity", "Churches & Christian Shrines", "Cleveland Town / Fraser Town", "St Johns Church Rd, Cleveland Town, Fraser Town, Bengaluru, Karnataka 560005, India", "Cathedral of the Catholic Archdiocese of Bangalore", ("Sacred architecture", "Spiritual pilgrimage")),
    ReligiousPlaceSpec(91, "Sacred Heart Church", "Christianity", "Churches & Christian Shrines", "Richmond Rd / Victoria Layout", "Msgr, D, Souza Circle, 62, Richmond Rd, Xavier Layout, Victoria Layout, Bengaluru, Karnataka 560025, India", "Historic Catholic architecture and ornate altar", ("Sacred architecture",)),
    ReligiousPlaceSpec(92, "C.S.I St. Andrew's Church", "Christianity", "Churches & Christian Shrines", "Cubbon Rd / Shivaji Nagar", "27, Cubbon Rd, Tasker Town, Shivaji Nagar, Bengaluru, Karnataka 560001, India", "Scottish Presbyterian heritage and red-brick Gothic architecture", ("Sacred architecture", "Ancient history"), unique_priority=True),
    ReligiousPlaceSpec(93, "Infant Jesus Shrine", "Christianity", "Churches & Christian Shrines", "Viveknagar", "Viveknagar, Bengaluru", "Popular Thursday novenas and pilgrimage", ("Spiritual pilgrimage", "Religious festivals")),
    ReligiousPlaceSpec(94, "St John's Church", "Christianity", "Churches & Christian Shrines", "Cleveland Town", "Cleveland Town, Bengaluru", "Cantonment-era Anglican heritage", ("Ancient history", "Sacred architecture")),
    ReligiousPlaceSpec(95, "St Luke's Church", "Christianity", "Churches & Christian Shrines", "Chamarajpet", "Chamarajpet, Bengaluru", "Historic Christian worship in old Bengaluru", ("Ancient history",)),
    ReligiousPlaceSpec(96, "St Joseph's Church", "Christianity", "Churches & Christian Shrines", "Briand Square, Chamarajpet", "Briand Square, Chamarajpet, Bengaluru", "Catholic heritage", ("Sacred architecture",)),
    ReligiousPlaceSpec(97, "All Saints' Church", "Christianity", "Churches & Christian Shrines", "Hosur Road, Richmond Town", "Hosur Road, Richmond Town, Bengaluru", "Historic Gothic architecture", ("Sacred architecture", "Ancient history")),
    ReligiousPlaceSpec(98, "East Parade Church", "Christianity", "Churches & Christian Shrines", "MG Road", "MG Road, Bengaluru", "Methodist heritage and historic Cantonment worship", ("Ancient history", "Sacred architecture")),
    ReligiousPlaceSpec(99, "Hudson Memorial Church", "Christianity", "Churches & Christian Shrines", "Hudson Circle", "Hudson Circle, Bengaluru", "Methodist heritage and stone architecture", ("Sacred architecture",)),
    ReligiousPlaceSpec(100, "St Paul's Church", "Christianity", "Churches & Christian Shrines", "Old Poor House Road", "Old Poor House Road, Bengaluru", "Historic Tamil Christian congregation", ("Ancient history",)),
    ReligiousPlaceSpec(101, "St Anthony's Church", "Christianity", "Churches & Christian Shrines", "T.C. Palya", "T.C. Palya, Bengaluru", "St Anthony devotion", ("Spiritual pilgrimage",)),
    ReligiousPlaceSpec(102, "St Anthony's Friary Church", "Christianity", "Churches & Christian Shrines", "Koramangala", "Koramangala, Bengaluru", "Franciscan traditions", ("Spiritual pilgrimage",)),
    ReligiousPlaceSpec(103, "Christ the King Church", "Christianity", "Churches & Christian Shrines", "Malleshwaram", "Malleshwaram, Bengaluru", "Catholic community worship", ("Spiritual pilgrimage",)),
    ReligiousPlaceSpec(104, "Our Lady of Lourdes Church", "Christianity", "Churches & Christian Shrines", "Cambridge Layout", "Cambridge Layout, Bengaluru", "Marian devotion", ("Spiritual pilgrimage",)),
    ReligiousPlaceSpec(105, "Our Lady of Lourdes Church", "Christianity", "Churches & Christian Shrines", "Whitefield", "Whitefield, Bengaluru", "Catholic worship and community celebrations", ("Spiritual pilgrimage",)),
    ReligiousPlaceSpec(106, "Holy Ghost Church", "Christianity", "Churches & Christian Shrines", "Richards Town", "Richards Town, Bengaluru", "Redemptorist traditions and devotional services", ("Spiritual pilgrimage",)),
    ReligiousPlaceSpec(107, "St Thomas Forane Church", "Christianity", "Churches & Christian Shrines", "Dharmaram", "Dharmaram, Bengaluru", "Syro-Malabar liturgical traditions", ("Spiritual pilgrimage",)),
    ReligiousPlaceSpec(108, "St Thomas Orthodox Cathedral", "Christianity", "Churches & Christian Shrines", "Marathahalli", "Marathahalli, Bengaluru", "Malankara Orthodox Christian traditions", ("Spiritual pilgrimage",)),
    ReligiousPlaceSpec(109, "St Gregorios Orthodox Cathedral", "Christianity", "Churches & Christian Shrines", "Richmond Town", "Richmond Town, Bengaluru", "Orthodox liturgy and Kerala Christian heritage", ("Spiritual pilgrimage",)),
    ReligiousPlaceSpec(110, "St George Forane Church", "Christianity", "Churches & Christian Shrines", "Kothanur", "Kothanur, Bengaluru", "Syro-Malabar worship", ("Spiritual pilgrimage",)),
    ReligiousPlaceSpec(111, "St Francis Xavier Church", "Christianity", "Churches & Christian Shrines", "Somanahalli", "Somanahalli, Bengaluru outskirts", "Countryside Christian religious heritage", ("Spiritual pilgrimage",)),
    ReligiousPlaceSpec(112, "St Francis of Assisi Church", "Christianity", "Churches & Christian Shrines", "Jayanagar", "Jayanagar, Bengaluru", "Franciscan and Catholic traditions", ("Spiritual pilgrimage",)),
    ReligiousPlaceSpec(113, "Our Lady of Fatima Church", "Christianity", "Churches & Christian Shrines", "Jalahalli", "Jalahalli, Bengaluru", "Marian devotion", ("Spiritual pilgrimage",)),
    ReligiousPlaceSpec(114, "St Joseph's Church (Briand Square alias)", "Christianity", "Churches & Christian Shrines", "Briand Square area", "Briand Square area, Chamarajpet, Bengaluru", "Possible alias of entry 96; deduplicate before import", ("Sacred architecture",), is_research_lead=True, data_quality_note="Possible alias of entry 96 (St Joseph's Church, Briand Square); deduplicate before publishing."),
    ReligiousPlaceSpec(115, "St Vincent Pallotti Church", "Christianity", "Churches & Christian Shrines", "Banaswadi", "Banaswadi, Bengaluru", "Pallottine Catholic traditions", ("Spiritual pilgrimage",)),

    # =========================================================================
    # 3. FAMOUS MOSQUES IN BENGALURU (116 - 128)
    # =========================================================================
    ReligiousPlaceSpec(116, "Jamia Masjid", "Islam", "Mosques", "KR Market", "KR Market, Bengaluru", "Large white-marble mosque and prominent Islamic landmark", ("Sacred architecture", "Religious heritage photography"), unique_priority=True),
    ReligiousPlaceSpec(117, "Jumma Masjid", "Islam", "Mosques", "Shivajinagar", "Shivajinagar, Bengaluru", "Historic mosque associated with old Bengaluru's Muslim community", ("Ancient history", "Sacred architecture")),
    ReligiousPlaceSpec(118, "Masjid-e-Khadria", "Islam", "Mosques", "Millers Road", "Millers Road, Bengaluru", "Islamic architectural design and spacious prayer complex", ("Sacred architecture",)),
    ReligiousPlaceSpec(119, "Masjid-e-Eidgah Bilal", "Islam", "Mosques", "Bannerghatta Road", "Bannerghatta Road, Bengaluru", "Green dome and four prominent minarets", ("Sacred architecture",), unique_priority=True),
    ReligiousPlaceSpec(120, "Masjid-e-Askari", "Islam", "Mosques", "Richmond Town", "Richmond Town, Bengaluru", "Shia religious traditions and Muharram observances", ("Spiritual pilgrimage", "Religious festivals")),
    ReligiousPlaceSpec(121, "Masjid-e-Haji Sir Ismail Sait", "Islam", "Mosques", "Frazer Town", "Frazer Town, Bengaluru", "Historical Muslim community heritage", ("Ancient history", "Sacred architecture")),
    ReligiousPlaceSpec(122, "Masjid-e-Mamoor", "Islam", "Mosques", "Shivajinagar", "Shivajinagar, Bengaluru", "Local Islamic religious traditions", ("Spiritual pilgrimage",), is_research_lead=True, data_quality_note="Neighbourhood research lead (entries 122-128); exact identity and address require confirmation."),
    ReligiousPlaceSpec(123, "Masjid-e-Munawara", "Islam", "Mosques", "Tannery Road region", "Tannery Road region, Bengaluru", "Community worship", ("Spiritual pilgrimage",), is_research_lead=True, data_quality_note="Neighbourhood research lead (entries 122-128); exact identity and address require confirmation."),
    ReligiousPlaceSpec(124, "Masjid-e-Noor", "Islam", "Mosques", "RT Nagar", "RT Nagar, Bengaluru", "Neighbourhood Islamic worship", ("Spiritual pilgrimage",), is_research_lead=True, data_quality_note="Neighbourhood research lead (entries 122-128); exact identity and address require confirmation."),
    ReligiousPlaceSpec(125, "Masjid-e-Ayesha", "Islam", "Mosques", "BTM Layout", "BTM Layout, Bengaluru", "Community prayer and religious gatherings", ("Spiritual pilgrimage",), is_research_lead=True, data_quality_note="Neighbourhood research lead (entries 122-128); exact identity and address require confirmation."),
    ReligiousPlaceSpec(126, "Masjid-e-Firdous", "Islam", "Mosques", "HSR Layout region", "HSR Layout region, Bengaluru", "Community worship", ("Spiritual pilgrimage",), is_research_lead=True, data_quality_note="Neighbourhood research lead (entries 122-128); exact identity and address require confirmation."),
    ReligiousPlaceSpec(127, "Masjid-e-Tawheed", "Islam", "Mosques", "Banaswadi region", "Banaswadi region, Bengaluru", "Islamic worship and religious learning", ("Religious philosophy",), is_research_lead=True, data_quality_note="Neighbourhood research lead (entries 122-128); exact identity and address require confirmation."),
    ReligiousPlaceSpec(128, "Masjid-e-Ibrahim", "Islam", "Mosques", "Koramangala region", "Koramangala region, Bengaluru", "Local Islamic community worship", ("Spiritual pilgrimage",), is_research_lead=True, data_quality_note="Neighbourhood research lead (entries 122-128); exact identity and address require confirmation."),

    # =========================================================================
    # 4. FAMOUS DARGAHS & SUFI RELIGIOUS PLACES (129 - 135)
    # =========================================================================
    ReligiousPlaceSpec(129, "Dargah Hazrat Tawakkal Mastan Rehmatullah", "Islam / Sufi", "Dargahs & Sufi Shrines", "Chickpete / Cottonpete", "Akkipete Main Road, O.T.C. Road Chickpete, Upparpete, Cottonpete, Bengaluru, Karnataka 560053, India", "Historic Sufi shrine associated with Bengaluru Karaga and interfaith traditions", ("Interfaith discovery", "Ancient history", "Religious festivals"), unique_priority=True),
    ReligiousPlaceSpec(130, "Hazrat Hameed Shah Dargah", "Islam / Sufi", "Dargahs & Sufi Shrines", "Cubbonpet", "Cubbonpet, Bengaluru", "Sufi devotional heritage and charitable activities", ("Interfaith discovery", "Community service")),
    ReligiousPlaceSpec(131, "Hazrat Manik Mastan Dargah", "Islam / Sufi", "Dargahs & Sufi Shrines", "Bengaluru old-city region", "Bengaluru old-city region", "Sufi devotional traditions; exact location to confirm", ("Interfaith discovery",), is_research_lead=True, data_quality_note="Entries 131-135: Unpublished research lead until exact name, address and visitor arrangements are verified."),
    ReligiousPlaceSpec(132, "Hazrat Syed Madani Dargah", "Islam / Sufi", "Dargahs & Sufi Shrines", "Bengaluru region", "Bengaluru region", "Sufi pilgrimage; identity and location to verify", ("Interfaith discovery",), is_research_lead=True, data_quality_note="Entries 131-135: Unpublished research lead until exact name, address and visitor arrangements are verified."),
    ReligiousPlaceSpec(133, "Hazrat Quddus Shah Dargah", "Islam / Sufi", "Dargahs & Sufi Shrines", "Bengaluru region", "Bengaluru region", "Sufi traditions; exact address to verify", ("Interfaith discovery",), is_research_lead=True, data_quality_note="Entries 131-135: Unpublished research lead until exact name, address and visitor arrangements are verified."),
    ReligiousPlaceSpec(134, "Hazrat Syed Pacha Shaheed Dargah", "Islam / Sufi", "Dargahs & Sufi Shrines", "Bengaluru region", "Bengaluru region", "Traditional shrine worship; location to verify", ("Interfaith discovery",), is_research_lead=True, data_quality_note="Entries 131-135: Unpublished research lead until exact name, address and visitor arrangements are verified."),
    ReligiousPlaceSpec(135, "Hazrat Syed Shah Dargah", "Islam / Sufi", "Dargahs & Sufi Shrines", "Tannery Road region", "Tannery Road region, Bengaluru", "Local Sufi religious traditions; identity to verify", ("Interfaith discovery",), is_research_lead=True, data_quality_note="Entries 131-135: Unpublished research lead until exact name, address and visitor arrangements are verified."),

    # =========================================================================
    # 5. FAMOUS JAIN TEMPLES (136 - 150)
    # =========================================================================
    ReligiousPlaceSpec(136, "Shri Adinath Jain Shwetamber Mandir", "Jainism", "Jain Temples", "Chickpet", "Jain Temple Street, Ragipet, Mamulpet, Chickpet, Bengaluru, Karnataka 560053, India", "Adinath worship and old-city Jain heritage", ("Sacred architecture", "Ancient history")),
    ReligiousPlaceSpec(137, "Shri Dharmanatha Shwetambara Jain Temple", "Jainism", "Jain Temples", "Jayanagar 4th Block", "458, 9th Main Rd, 4th T Block East, 4th Block, Jayanagar, Bengaluru, Karnataka 560011, India", "White-marble architecture and Dharmanatha worship", ("Sacred architecture", "Religious heritage photography")),
    ReligiousPlaceSpec(138, "Shri Digambar Mahaveer Jain Temple", "Jainism", "Jain Temples", "Murugeshpalya", "XM56+CHM Sri Venkatshwara Complex, 371/112, 1st A Main Rd, behind Rajeshwari Theatre, Murugeshpalya, Rajeswari Nagar, Konena Agrahara, Bengaluru, Karnataka 560017, India", "Digambara traditions and Tirthankara sculptures", ("Sacred sculpture", "Spiritual pilgrimage")),
    ReligiousPlaceSpec(139, "Shri Gyanoday Digamber Jain Temple", "Jainism", "Jain Temples", "Thubarahalli / Munnekolala", "XP28+4XR, Vibgyor High School Rd, Thubarahalli, Munnekolala, Bengaluru, Karnataka 560066, India", "Digambara worship and Jain festivals", ("Religious festivals", "Spiritual pilgrimage")),
    ReligiousPlaceSpec(140, "Gandhinagara Shri Shwetambara Jain Temple", "Jainism", "Jain Temples", "Gandhi Nagar", "4, 3rd Cross Rd, near Sukh Sagar Shopping Mall, Gandhi Nagar, Bengaluru, Karnataka 560009, India", "Marble craftsmanship and Jain community heritage", ("Sacred architecture",)),
    ReligiousPlaceSpec(141, "Shree Digambar Simandhar Swami Samavsaran Jain Mandir", "Jainism", "Jain Temples", "Chickpet", "141, Rangaswamy Temple St, Huriopet, Chickpet, Bengaluru, Karnataka 560053, India", "Simandhar Swami worship and Samavasarana tradition", ("Sacred architecture", "Religious philosophy")),
    ReligiousPlaceSpec(142, "Shri Vimalanatha Swami Jain Temple", "Jainism", "Jain Temples", "Gandhi Bazaar, Basavanagudi", "WHWF+JCF, Krishna Rajendra Rd, Gandhi Bazaar, Basavanagudi, Bengaluru, Karnataka 560004, India", "Vimalanatha worship and Jain meditation traditions", ("Meditation", "Sacred architecture")),
    ReligiousPlaceSpec(143, "Shri Shanthinatha Digambara Jain Temple", "Jainism", "Jain Temples", "Wilson Garden", "2nd Main, 62, 7th Cross Rd, Vinayaka Nagar, Wilson Garden, Bengaluru, Karnataka 560027, India", "Shantinatha worship and Digambara ceremonies", ("Spiritual pilgrimage",)),
    ReligiousPlaceSpec(144, "Shri Sambhavanath Jain Shwetambar Temple", "Jainism", "Jain Temples", "Basavanagudi / V.V. Puram", "XH2G+F2M, 18, Jain Temple Rd, Parvathipuram, Vishweshwarapura, Basavanagudi, Bengaluru, Karnataka 560004, India", "Sambhavanatha worship and Jain monastic traditions", ("Sacred architecture", "Religious philosophy")),
    ReligiousPlaceSpec(145, "Shri Chandraprabhu Jain Temple", "Jainism", "Jain Temples", "Sivanchetti Gardens / Ulsoor", "Osborne Rd, Hermit Colony, Sivanchetti Gardens, Bengaluru, Karnataka 560042, India", "Chandraprabhu worship and marble carvings", ("Sacred architecture",)),
    ReligiousPlaceSpec(146, "Shri Nakoda Avati Jain Temple", "Jainism", "Jain Temples", "Devanahalli", "Devanahalli, Bengaluru Rural", "Jain pilgrimage and temple sculpture", ("Sacred sculpture", "Spiritual pilgrimage")),
    ReligiousPlaceSpec(147, "Shri Parshwanath Jain Temple", "Jainism", "Jain Temples", "Bengaluru", "Bengaluru", "Parshwanatha worship; specific branch to identify", ("Spiritual pilgrimage",), is_research_lead=True, data_quality_note="Specific branch address to identify before publishing."),
    ReligiousPlaceSpec(148, "Shravanabelagola", "Jainism", "Jain Temples", "Hassan district", "Shravanabelagola, Hassan district, Karnataka", "Monumental Bahubali sculpture and Jain pilgrimage", ("Sacred sculpture", "Ancient history", "Hill pilgrimage"), is_extended_day_trip=True, visitor_eligibility="Outstation / Day trip", data_quality_note="Extended regional pilgrimage destination (~145 km), not a Bengaluru neighbourhood experience."),
    ReligiousPlaceSpec(149, "Mandaragiri Jain Temple", "Jainism", "Jain Temples", "Tumakuru outskirts", "Mandaragiri, Tumakuru outskirts, Karnataka", "Peacock-feather-shaped meditation hall and hilltop basadis", ("Sacred architecture", "Hill pilgrimage", "Meditation"), unique_priority=True, is_extended_day_trip=True, visitor_eligibility="Outstation / Day trip"),
    ReligiousPlaceSpec(150, "Chandragiri Hill", "Jainism", "Jain Temples", "Shravanabelagola", "Chandragiri Hill, Shravanabelagola, Hassan district", "Historic Jain basadis and inscriptions", ("Archaeology and inscriptions", "Ancient history", "Hill pilgrimage"), is_extended_day_trip=True, visitor_eligibility="Outstation / Day trip", data_quality_note="Extended regional pilgrimage destination at Shravanabelagola."),

    # =========================================================================
    # 6. SIKH GURUDWARAS (151 - 154)
    # =========================================================================
    ReligiousPlaceSpec(151, "Sri Guru Singh Sabha Gurudwara", "Sikhism", "Sikh Gurudwaras", "Ulsoor", "Ulsoor, Bengaluru (est. 1943)", "Major Sikh shrine, Gurbani, kirtan and community langar", ("Sacred music", "Sacred food traditions", "Community service"), unique_priority=True),
    ReligiousPlaceSpec(152, "Gurudwara Sri Guru Singh Sabha", "Sikhism", "Sikh Gurudwaras", "Jalahalli", "Jalahalli, Bengaluru", "Sikh community worship and service", ("Community service", "Sacred music")),
    ReligiousPlaceSpec(153, "Gurudwara Sri Guru Nanak Darbar", "Sikhism", "Sikh Gurudwaras", "Bengaluru", "Bengaluru", "Sikh devotional traditions; branch location to confirm", ("Sacred music",), is_research_lead=True, data_quality_note="Branch location to confirm before publishing."),
    ReligiousPlaceSpec(154, "Gurudwara Sri Guru Singh Sabha (Whitefield)", "Sikhism", "Sikh Gurudwaras", "Whitefield region", "Whitefield region, Bengaluru", "Sikh community gatherings; exact address to confirm", ("Community service",), is_research_lead=True, data_quality_note="Exact address to confirm before publishing."),

    # =========================================================================
    # 7. BUDDHIST TEMPLES & MEDITATION CENTRES (155 - 159)
    # =========================================================================
    ReligiousPlaceSpec(155, "Maha Bodhi Society", "Buddhism", "Buddhist Centres", "Gandhinagar", "Gandhinagar, Bengaluru", "Theravada Buddhism, meditation and Buddhist teachings", ("Meditation", "Religious philosophy", "Religious literature"), unique_priority=True),
    ReligiousPlaceSpec(156, "Choe Khor Sum Ling", "Buddhism", "Buddhist Centres", "Domlur", "Domlur, Bengaluru", "Tibetan Buddhist philosophy and meditation", ("Meditation", "Religious philosophy")),
    ReligiousPlaceSpec(157, "Dhamma Paphulla Vipassana Centre", "Buddhism", "Buddhist Centres", "Alur, off Tumakuru Road", "Alur, off Tumakuru Road, Bengaluru", "Structured Vipassana meditation courses", ("Silent retreats", "Meditation"), visitor_eligibility="Registered course participants", data_quality_note="Residential meditation courses have registration and participation requirements."),
    ReligiousPlaceSpec(158, "Buddha Vihara", "Buddhism", "Buddhist Centres", "Bengaluru", "Bengaluru", "Buddhist community worship; specific centre to identify", ("Meditation", "Religious philosophy"), is_research_lead=True, data_quality_note="Specific centre address to identify before publishing."),
    ReligiousPlaceSpec(159, "Namdroling Monastery", "Buddhism", "Buddhist Centres", "Bylakuppe", "Bylakuppe, Mysuru district, Karnataka", "Golden Temple, Tibetan monastic traditions and monumental Buddhist sculptures", ("Sacred architecture", "Sacred sculpture", "Religious philosophy"), is_extended_day_trip=True, visitor_eligibility="Outstation / Weekend trip", data_quality_note="Suitable for a weekend trip (~220 km), not a local Bengaluru visit."),

    # =========================================================================
    # 8. SPIRITUAL ASHRAMS, MEDITATION & PHILOSOPHICAL CENTRES (160 - 179)
    # =========================================================================
    ReligiousPlaceSpec(160, "Art of Living International Center", "Spiritual / Yoga", "Spiritual Ashrams & Meditation", "Kanakapura Road", "Kanakapura Road, Bengaluru", "Yoga, meditation and Vishalakshi Mantap", ("Yoga", "Meditation", "Sacred architecture"), linked_experience_slug="art-of-living-international-center"),
    ReligiousPlaceSpec(161, "Pyramid Valley International", "Spiritual / Meditation", "Spiritual Ashrams & Meditation", "Kanakapura Road", "Kanakapura Road, Bengaluru", "Large pyramid-shaped meditation hall", ("Meditation", "Sacred architecture"), unique_priority=True, linked_experience_slug="pyramid-valley-international-kanakapura-road"),
    ReligiousPlaceSpec(162, "Ramakrishna Math", "Vedanta / Hinduism", "Spiritual Ashrams & Meditation", "Basavanagudi", "Basavanagudi, Bengaluru", "Vedanta, spiritual literature and meditation", ("Religious philosophy", "Religious literature", "Meditation")),
    ReligiousPlaceSpec(163, "Ramakrishna Mission", "Vedanta / Hinduism", "Spiritual Ashrams & Meditation", "Shivanahalli", "Shivanahalli, Bengaluru outskirts", "Spiritual learning and environmental education", ("Religious philosophy", "Community service"), linked_experience_slug="ramakrishna-mission-shivanahalli"),
    ReligiousPlaceSpec(164, "Ramakrishna Math", "Vedanta / Hinduism", "Spiritual Ashrams & Meditation", "Ulsoor", "Ulsoor, Bengaluru", "Vedanta and devotional programmes", ("Religious philosophy", "Sacred music")),
    ReligiousPlaceSpec(165, "Sadhguru Sannidhi", "Spiritual / Yoga", "Spiritual Ashrams & Meditation", "Chikkaballapura", "Chikkaballapura, Karnataka", "Adiyogi sculpture, meditation and spiritual programmes", ("Sacred sculpture", "Meditation", "Yoga"), unique_priority=True, is_extended_day_trip=True, linked_experience_slug="isha-foundation-sadhguru-sannidhi-adiyogi"),
    ReligiousPlaceSpec(166, "Sri Aurobindo Society", "Integral Yoga", "Spiritual Ashrams & Meditation", "Bengaluru", "Bengaluru", "Integral yoga and philosophical learning", ("Yoga", "Religious philosophy"), is_research_lead=True, data_quality_note="Specific branch address to verify."),
    ReligiousPlaceSpec(167, "Sri Aurobindo Complex", "Integral Yoga", "Spiritual Ashrams & Meditation", "JP Nagar", "JP Nagar, Bengaluru", "Spiritual education and meditation", ("Meditation", "Religious philosophy")),
    ReligiousPlaceSpec(168, "Chinmaya Mission", "Vedanta / Hinduism", "Spiritual Ashrams & Meditation", "Indiranagar", "Indiranagar, Bengaluru", "Bhagavad Gita and Vedanta studies", ("Religious philosophy", "Religious literature")),
    ReligiousPlaceSpec(169, "Brahma Kumaris", "Raja Yoga", "Spiritual Ashrams & Meditation", "Bengaluru, multiple branches", "Bengaluru, multiple branches", "Raja Yoga meditation", ("Meditation", "Yoga"), is_research_lead=True, data_quality_note="Multiple branches; select primary centre before publishing."),
    ReligiousPlaceSpec(170, "S-VYASA Yoga University", "Yoga / Research", "Spiritual Ashrams & Meditation", "Prashanti Kutiram, Jigani", "Prashanti Kutiram, Jigani, Bengaluru", "Yoga research, education and residential programmes", ("Yoga", "Silent retreats", "Meditation")),
    ReligiousPlaceSpec(171, "Osho Meditation Centre", "Meditation", "Spiritual Ashrams & Meditation", "Bengaluru", "Bengaluru", "Guided meditation; active branch to verify", ("Meditation",), is_research_lead=True, data_quality_note="Active branch address and schedule to verify."),
    ReligiousPlaceSpec(172, "Heartfulness Meditation Centre", "Meditation", "Spiritual Ashrams & Meditation", "Bengaluru, multiple branches", "Bengaluru, multiple branches", "Heartfulness meditation and relaxation", ("Meditation",), is_research_lead=True, data_quality_note="Multiple branches; select primary centre before publishing."),
    ReligiousPlaceSpec(173, "Mata Amritanandamayi Math", "Spiritual / Bhakti", "Spiritual Ashrams & Meditation", "Jnanabharathi area", "Jnanabharathi area, Bengaluru", "Bhajans, meditation and humanitarian service", ("Sacred music", "Community service")),
    ReligiousPlaceSpec(174, "Sri Chaitanya Saraswat Math", "Gaudiya Vaishnava", "Spiritual Ashrams & Meditation", "Bengaluru", "Bengaluru", "Gaudiya Vaishnava philosophy; branch to verify", ("Religious philosophy",), is_research_lead=True, data_quality_note="Branch address to verify."),
    ReligiousPlaceSpec(175, "Kaiwara Tatayya Ashram", "Spiritual / Bhakti", "Spiritual Ashrams & Meditation", "Kaiwara", "Kaiwara, Chikkaballapur district", "Kannada and Telugu spiritual literature", ("Religious literature", "Ancient history"), is_extended_day_trip=True, linked_experience_slug="kaiwara-amaranarayana-kailasagiri-circuit"),
    ReligiousPlaceSpec(176, "Sri Sri Siddaganga Math", "Lingayat / Education", "Spiritual Ashrams & Meditation", "Tumakuru", "Tumakuru, Karnataka", "Lingayat traditions, education and charitable service", ("Community service", "Sacred food traditions"), is_extended_day_trip=True, visitor_eligibility="Outstation / Day trip"),
    ReligiousPlaceSpec(177, "Adichunchanagiri Math", "Nath / Spiritual", "Spiritual Ashrams & Meditation", "Nagamangala region", "Nagamangala region, Mandya district", "Spiritual heritage and educational institutions", ("Spiritual pilgrimage", "Community service"), is_extended_day_trip=True, visitor_eligibility="Outstation / Day trip"),
    ReligiousPlaceSpec(178, "Sri Vishwaroopa Vijaya Vittala Temple", "Hinduism / Spiritual", "Spiritual Ashrams & Meditation", "Vishwa Shanti Ashram, Nelamangala", "Vishwa Shanti Ashram, Arasinakunte, Nelamangala", "Monumental religious sculptures; same complex as entry 85", ("Sacred sculpture",), data_quality_note="Same complex as entry 85 (Vishwa Shanti Ashram); deduplicate in public listings.", linked_experience_slug="sri-vishwaroopa-vijaya-vittala-temple-nelamangala"),
    ReligiousPlaceSpec(179, "School of Ancient Wisdom", "Philosophy / Retreat", "Spiritual Ashrams & Meditation", "Devanahalli region", "Devanahalli region, Bengaluru Rural", "Philosophical retreats and spiritual learning", ("Religious philosophy", "Silent retreats")),

    # =========================================================================
    # 9. OTHER RELIGIOUS AND PHILOSOPHICAL TRADITIONS (180 - 184)
    # =========================================================================
    ReligiousPlaceSpec(180, "Parsi Fire Temple – Agiary", "Zoroastrianism", "Other Traditions & Philosophy", "Queen's Road", "Queen's Road, Bengaluru", "Zoroastrian religious heritage and sacred fire traditions", ("Ancient history", "Interfaith discovery"), visitor_eligibility="Restricted (sacred interiors restricted)", data_quality_note="Access to sacred interiors is traditionally restricted; do not advertise as unrestricted tourist destination."),
    ReligiousPlaceSpec(181, "Theosophical Society", "Comparative Philosophy", "Other Traditions & Philosophy", "Bengaluru", "Bengaluru", "Comparative religion, philosophy and spiritual studies", ("Religious philosophy", "Religious literature")),
    ReligiousPlaceSpec(182, "Baháʼí community centre", "Baháʼí Faith", "Other Traditions & Philosophy", "Bengaluru", "Bengaluru", "Baháʼí teachings, unity and interfaith understanding", ("Interfaith discovery", "Religious philosophy")),
    ReligiousPlaceSpec(183, "Sri Narayana Guru Mandira", "Spiritual / Social Reform", "Other Traditions & Philosophy", "Bengaluru", "Bengaluru", "Spiritual philosophy and social reform traditions", ("Religious philosophy", "Community service")),
    ReligiousPlaceSpec(184, "Arya Samaj", "Vedic / Reform", "Other Traditions & Philosophy", "Bengaluru", "Bengaluru", "Vedic teachings and traditional havan ceremonies", ("Religious philosophy", "Religious literature")),
)


FESTIVALS_25: tuple[tuple[int, str, str, str, str], ...] = (
    (1, "Bengaluru Karaga", "Dharmaraya Swamy Temple", "March–April", "Historic night procession and interfaith traditions"),
    (2, "Kadalekayi Parishe", "Basavanagudi", "November–December", "Traditional groundnut fair"),
    (3, "Makara Sankranti solar alignment", "Gavi Gangadhareshwara Temple", "January", "Sunlight illuminating the shrine"),
    (4, "St Mary's Feast", "Shivajinagar", "September", "Marian pilgrimage and procession"),
    (5, "Krishna Janmashtami", "ISKCON", "August–September", "Krishna devotion and cultural programmes"),
    (6, "Rath Yatra", "Jagannath Temple, Agara", "June–July", "Traditional chariot procession"),
    (7, "Gangamma Jatre", "Malleshwaram", "April–May", "Local goddess festival"),
    (8, "Maha Shivaratri", "Shiva temples", "February–March", "Night-long devotional observances"),
    (9, "Rama Navami music festival", "Fort High School, Chamarajpet", "March–April", "Classical Carnatic music concerts"),
    (10, "Christmas celebrations", "Major churches", "December", "Carols, decorations and midnight services"),
    (11, "Easter celebrations", "Major churches", "March–April", "Christian liturgical traditions"),
    (12, "Ramadan cultural experience", "Shivajinagar, Frazer Town", "Islamic calendar", "Community traditions and evening food culture"),
    (13, "Eid celebrations", "Mosques across Bengaluru", "Islamic calendar", "Community prayers and celebrations"),
    (14, "Urs celebrations", "Sufi dargahs", "Shrine-specific dates", "Sufi commemorative traditions"),
    (15, "Guru Nanak Gurpurab", "Ulsoor Gurudwara", "October–November", "Kirtan, procession and langar"),
    (16, "Baisakhi", "Sikh gurudwaras", "April", "Sikh religious and cultural traditions"),
    (17, "Mahavir Jayanti", "Jain temples", "March–April", "Jain religious processions and teachings"),
    (18, "Paryushana", "Jain temples", "August–September", "Reflection, fasting and forgiveness"),
    (19, "Buddha Purnima", "Buddhist centres", "April–May", "Buddhist teachings and meditation"),
    (20, "Ratha Saptami", "Surya Narayana Temple, Domlur", "January–February", "Sun God worship"),
    (21, "Ayyappa Mandala season", "Ayyappa temples", "November–January", "Kerala pilgrimage traditions"),
    (22, "Hanuman Jayanti", "Hanuman temples", "Regional calendar", "Hanuman devotion"),
    (23, "Ganesh Chaturthi", "Across Bengaluru", "August–September", "Religious installations and cultural celebrations"),
    (24, "Navaratri and Dasara", "Temples across Bengaluru", "September–October", "Doll displays, music and goddess worship"),
    (25, "Vaikuntha Ekadashi", "Vishnu temples", "December–January", "Vishnu devotional traditions"),
)


TRAILS_18: tuple[tuple[str, str, str], ...] = (
    ("Ancient Bengaluru Temple Trail", "Bull Temple, Dodda Ganapathi, Gavi Gangadhareshwara", "3 hrs"),
    ("Malleshwaram Sacred Heritage Trail", "Kadu Malleshwara, Nandi Tirtha, Gangamma Temple", "2–3 hrs"),
    ("Bengaluru Cantonment Church Trail", "St Mark's, St Andrew's, St Patrick's, Holy Trinity", "4 hrs"),
    ("Catholic Pilgrimage Trail", "St Mary's Basilica, St Francis Xavier Cathedral, Infant Jesus Shrine", "Half-day"),
    ("Old Bengaluru Interfaith Trail", "Dharmaraya Temple, Tawakkal Mastan Dargah, Adinath Jain Temple, Jamia Masjid", "Half-day"),
    ("Ulsoor Interfaith Trail", "Someshwara Temple, Guru Singh Sabha, Chandraprabhu Jain Temple", "3 hrs"),
    ("Islamic Architecture Trail", "Jamia Masjid, Masjid-e-Khadria, Bilal Mosque", "Half-day"),
    ("Jain Marble Architecture Trail", "Jayanagar, Basavanagudi and V.V. Puram Jain temples", "3 hrs"),
    ("Temple Astronomy Experience", "Gavi Gangadhareshwara and Surya Narayana Temple", "Half-day"),
    ("Ancient Inscriptions Trail", "Begur, Domlur and Ulsoor temples", "Half-day"),
    ("Hilltop Sacred Trail", "Shivagange and its cave temples", "Half-day"),
    ("Nandi Heritage Trail", "Bhoga Nandeeshwara and Yoga Nandeeshwara", "Full day"),
    ("Meditation Retreat Trail", "Art of Living and Pyramid Valley", "Full day"),
    ("Monumental Sacred Sculptures", "Shivoham Shiva Temple, Shanmukha Temple, Adiyogi", "Full day or separate visits"),
    ("Engineering and Sacred Architecture", "Historic temple tanks, pillars, sculptures and solar alignments", "Half-day"),
    ("Discover Buddhist Philosophy", "Maha Bodhi Society and Choe Khor Sum Ling", "Half-day, by arrangement"),
    ("Sacred Rural Karnataka", "Devanahalli Fort Temple, Avathi Betta and Chikkajala", "Half-day"),
    ("Jain Hill Heritage", "Mandaragiri and its hilltop basadis", "Half-day"),
)


EXPERIENCE_CATEGORIES_18: tuple[tuple[str, str], ...] = (
    ("Sacred architecture", "Discover Gothic, Dravidian and Islamic architecture"),
    ("Ancient history", "Explore Chola and Vijayanagara temples"),
    ("Spiritual pilgrimage", "Visit significant places of worship"),
    ("Religious festivals", "Experience Karaga or Kadalekayi Parishe"),
    ("Meditation", "Attend an introductory meditation session"),
    ("Yoga", "Participate in an ashram yoga programme"),
    ("Sacred music", "Listen to bhajans, kirtan or church choirs"),
    ("Religious philosophy", "Learn about Vedanta, Buddhism or Jainism"),
    ("Interfaith discovery", "Understand different religious traditions"),
    ("Sacred sculpture", "Discover monumental religious sculptures"),
    ("Archaeology and inscriptions", "Explore ancient Kannada and Tamil inscriptions"),
    ("Sacred astronomy", "Understand temple solar alignments"),
    ("Religious heritage photography", "Photograph architecture where permitted"),
    ("Community service", "Participate in authorised seva activities"),
    ("Sacred food traditions", "Learn about prasadam, langar and traditional religious meals"),
    ("Hill pilgrimage", "Combine spiritual exploration and trekking"),
    ("Religious literature", "Discover spiritual texts and teachings"),
    ("Silent retreats", "Participate in structured residential meditation"),
)


DDL_SQL = """
CREATE TABLE IF NOT EXISTS bengaluru_religious_directory (
    place_no INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    religion_or_tradition TEXT NOT NULL,
    subregion TEXT NOT NULL,
    locality TEXT NOT NULL,
    address TEXT,
    primary_speciality TEXT NOT NULL,
    experience_categories TEXT[] NOT NULL DEFAULT '{}',
    visitor_eligibility TEXT NOT NULL DEFAULT 'Public',
    unique_priority BOOLEAN NOT NULL DEFAULT FALSE,
    is_extended_day_trip BOOLEAN NOT NULL DEFAULT FALSE,
    is_research_lead BOOLEAN NOT NULL DEFAULT FALSE,
    validation_status TEXT NOT NULL,
    linked_experience_slug TEXT,
    data_quality_note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS bengaluru_religious_festivals (
    festival_no INTEGER PRIMARY KEY,
    festival_name TEXT NOT NULL,
    location TEXT NOT NULL,
    usual_period TEXT NOT NULL,
    speciality TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS bengaluru_religious_trails (
    trail_name TEXT PRIMARY KEY,
    destinations TEXT NOT NULL,
    duration_text TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS bengaluru_religious_experience_categories (
    category_name TEXT PRIMARY KEY,
    example_description TEXT NOT NULL
);
"""


def main() -> None:
    assert len(RELIGIOUS_PLACES_184) == 184, f"Expected 184 places, got {len(RELIGIOUS_PLACES_184)}"
    assert len(FESTIVALS_25) == 25, f"Expected 25 festivals, got {len(FESTIVALS_25)}"
    assert len(TRAILS_18) == 18, f"Expected 18 trails, got {len(TRAILS_18)}"
    assert len(EXPERIENCE_CATEGORIES_18) == 18, f"Expected 18 categories, got {len(EXPERIENCE_CATEGORIES_18)}"

    url = get_settings().database_url.replace("postgresql+psycopg://", "postgresql://")

    with psycopg.connect(url) as conn:
        with conn.cursor() as cur:
            cur.execute(DDL_SQL)

            counts_by_status: dict[str, int] = {}
            unverified_synced = 0

            for spec in RELIGIOUS_PLACES_184:
                if spec.linked_experience_slug:
                    val_status = "VERIFIED_IN_EXPERIENCES"
                elif spec.is_research_lead or spec.visitor_eligibility.startswith("Restricted"):
                    val_status = "UNVERIFIED_RESEARCH_LEAD"
                else:
                    val_status = "DIRECTORY_CANDIDATE"

                counts_by_status[val_status] = counts_by_status.get(val_status, 0) + 1

                cur.execute(
                    """
                    INSERT INTO bengaluru_religious_directory (
                        place_no, name, religion_or_tradition, subregion, locality,
                        address, primary_speciality, experience_categories,
                        visitor_eligibility, unique_priority, is_extended_day_trip,
                        is_research_lead, validation_status, linked_experience_slug,
                        data_quality_note
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (place_no) DO UPDATE SET
                        name = EXCLUDED.name,
                        religion_or_tradition = EXCLUDED.religion_or_tradition,
                        subregion = EXCLUDED.subregion,
                        locality = EXCLUDED.locality,
                        address = EXCLUDED.address,
                        primary_speciality = EXCLUDED.primary_speciality,
                        experience_categories = EXCLUDED.experience_categories,
                        visitor_eligibility = EXCLUDED.visitor_eligibility,
                        unique_priority = EXCLUDED.unique_priority,
                        is_extended_day_trip = EXCLUDED.is_extended_day_trip,
                        is_research_lead = EXCLUDED.is_research_lead,
                        validation_status = EXCLUDED.validation_status,
                        linked_experience_slug = EXCLUDED.linked_experience_slug,
                        data_quality_note = EXCLUDED.data_quality_note,
                        updated_at = NOW()
                    """,
                    (
                        spec.place_no,
                        spec.name,
                        spec.religion_or_tradition,
                        spec.subregion,
                        spec.locality,
                        spec.address,
                        spec.primary_speciality,
                        list(spec.experience_categories),
                        spec.visitor_eligibility,
                        spec.unique_priority,
                        spec.is_extended_day_trip,
                        spec.is_research_lead,
                        val_status,
                        spec.linked_experience_slug,
                        spec.data_quality_note,
                    ),
                )

                # Sync non-linked entries to experiences_unverified so research leads,
                # addresses, timings, photography rules & deduplication can be verified.
                if not spec.linked_experience_slug:
                    clean_slug = "".join(ch if ch.isalnum() else "-" for ch in spec.name.lower()).strip("-")
                    unv_slug = f"rel-{spec.place_no:03d}-{clean_slug}"[:110]
                    reason = (
                        f"Religious directory entry #{spec.place_no} ({spec.religion_or_tradition}, {spec.subregion}). "
                        f"Speciality: {spec.primary_speciality}. Eligibility: {spec.visitor_eligibility}."
                        + (f" {spec.data_quality_note}" if spec.data_quality_note else "")
                    )
                    checklist = (
                        "Verify exact GPS coordinates, opening hours, photography rules, dress code, "
                        "accessibility, and public visitor eligibility before publishing."
                    )
                    cur.execute(
                        """
                        INSERT INTO experiences_unverified (
                            slug, title, cluster, category, locality,
                            address_or_location, contact, reason_unverified, verification_checklist
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (slug) DO UPDATE SET
                            title = EXCLUDED.title,
                            cluster = EXCLUDED.cluster,
                            category = EXCLUDED.category,
                            locality = EXCLUDED.locality,
                            address_or_location = EXCLUDED.address_or_location,
                            contact = EXCLUDED.contact,
                            reason_unverified = EXCLUDED.reason_unverified,
                            verification_checklist = EXCLUDED.verification_checklist,
                            updated_at = NOW()
                        """,
                        (
                            unv_slug,
                            f"{spec.name} (#{spec.place_no})",
                            f"Bengaluru Religious Directory — {spec.religion_or_tradition}",
                            "heritage",
                            spec.locality,
                            spec.address or spec.locality,
                            None,
                            reason,
                            checklist,
                        ),
                    )
                    unverified_synced += 1

            for fno, fname, loc, period, spec in FESTIVALS_25:
                cur.execute(
                    """
                    INSERT INTO bengaluru_religious_festivals (
                        festival_no, festival_name, location, usual_period, speciality
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (festival_no) DO UPDATE SET
                        festival_name = EXCLUDED.festival_name,
                        location = EXCLUDED.location,
                        usual_period = EXCLUDED.usual_period,
                        speciality = EXCLUDED.speciality
                    """,
                    (fno, fname, loc, period, spec),
                )

            for tname, dest, dur in TRAILS_18:
                cur.execute(
                    """
                    INSERT INTO bengaluru_religious_trails (
                        trail_name, destinations, duration_text
                    )
                    VALUES (%s, %s, %s)
                    ON CONFLICT (trail_name) DO UPDATE SET
                        destinations = EXCLUDED.destinations,
                        duration_text = EXCLUDED.duration_text
                    """,
                    (tname, dest, dur),
                )

            for cname, desc in EXPERIENCE_CATEGORIES_18:
                cur.execute(
                    """
                    INSERT INTO bengaluru_religious_experience_categories (
                        category_name, example_description
                    )
                    VALUES (%s, %s)
                    ON CONFLICT (category_name) DO UPDATE SET
                        example_description = EXCLUDED.example_description
                    """,
                    (cname, desc),
                )

        conn.commit()
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM bengaluru_religious_directory")
            total_dir = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM bengaluru_religious_festivals")
            total_fest = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM bengaluru_religious_trails")
            total_trails = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM bengaluru_religious_experience_categories")
            total_cats = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM experiences_unverified")
            total_unv = cur.fetchone()[0]

    print(
        "Bengaluru Religious Directory seed result:",
        {
            "directory_total": total_dir,
            "festivals_total": total_fest,
            "trails_total": total_trails,
            "experience_categories_total": total_cats,
            "by_validation_status": counts_by_status,
            "unverified_table_synced": unverified_synced,
            "total_experiences_unverified": total_unv,
        },
    )


if __name__ == "__main__":
    main()
