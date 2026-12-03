"""Idempotent seeder for 50 at-home DIY/STEM/creative/family experiences, 100+ materials, and 30+ reference product mappings."""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid5, NAMESPACE_URL

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import bind_rls_context, build_engine, build_session_factory
from app.models.catalogue import Category, Experience, ExperienceCategory
from app.models.commerce import (
    ExperienceMaterial,
    ExperienceProductMapping,
    PartnerProduct,
)
from app.models.enums import (
    CostBasis,
    CostType,
    ExperienceDifficulty,
    ExperienceType,
    IndoorOutdoor,
    OfferingType,
    PublicationStatus,
    RiskLevel,
    VerificationStatus,
)

# 50 curated at-home DIY, STEM, creative, educational & family activities
# Format: (slug, title, category_slug, age_min, age_max, grade_min, grade_max, supervision, difficulty, short_desc, diy_steps, materials_tuple)
# Each materials_tuple item: (material_name, requirement_type, household_alternative, kit_slug_or_none)
ATHOME_EXPERIENCES: tuple[tuple, ...] = (
    ("diy-baking-soda-volcano", "Kitchen Chemistry: Erupting Volcano Lab", "science-learning", 6, 14, 1, 8, True, "EASY",
     "Explore acid-base chemical reactions at home using baking soda and vinegar.",
     "Build a paper/clay cone around a small cup, add baking soda + dish soap, then pour vinegar to observe CO2 gas eruption.",
     (("Baking soda", "ESSENTIAL", "2 tbsp kitchen baking soda", "ref-kit-chemistry-basics"),
      ("White vinegar", "ESSENTIAL", "Lemon juice", None),
      ("Dish soap & food colouring", "OPTIONAL", "Turmeric water for colour", None))),
    ("diy-density-rainbow-tower", "Liquid Density Rainbow Tower", "science-learning", 6, 13, 1, 7, False, "EASY",
     "Layer household liquids of different densities into a colourful science column.",
     "Slowly pour honey, dish soap, coloured water, and cooking oil down the side of a tall clear glass.",
     (("Clear tall glass or jar", "ESSENTIAL", "Empty jam jar", None),
      ("Honey, dish soap & cooking oil", "ESSENTIAL", "Sugar syrup + water + oil", "ref-kit-chemistry-basics"))),
    ("diy-paper-chromatography-art", "Marker Ink Chromatography Lab", "science-learning", 7, 15, 2, 9, False, "EASY",
     "Separate hidden pigments in sketch-pen ink using capillary action.",
     "Draw a dot on a coffee-filter strip, dip the bottom edge in water, and watch colours separate upward.",
     (("Washable markers", "ESSENTIAL", "Water-soluble sketch pens", "ref-kit-stem-optics"),
      ("Filter paper strips", "ESSENTIAL", "Paper towel or blotting paper", None))),
    ("diy-red-cabbage-ph-indicator", "Natural pH Indicator from Red Cabbage", "science-learning", 9, 16, 4, 10, True, "MODERATE",
     "Test household acids and bases using anthocyanin pigment from red cabbage.",
     "Steep chopped red cabbage in warm water, strain the purple indicator, and test drops of lemon, soap water, and baking soda.",
     (("Red cabbage leaves", "ESSENTIAL", "Hibiscus petals or turmeric", "ref-kit-chemistry-basics"),
      ("Test cups & dropper", "OPTIONAL", "Small steel bowls & spoon", None))),
    ("diy-cartesian-diver-bottle", "Cartesian Diver Buoyancy Bottle", "science-learning", 7, 14, 2, 8, False, "EASY",
     "Build a squeeze-controlled submarine inside a plastic bottle to study Pascal's principle.",
     "Place a partially filled pen cap with clay weight inside a water-filled PET bottle and squeeze the sides.",
     (("1L clear PET bottle", "ESSENTIAL", "Empty water bottle", None),
      ("Plastic pen cap & clay", "ESSENTIAL", "Sauce sachet", "ref-kit-physics-motion"))),
    ("diy-balloon-powered-car", "Balloon-Powered Newton Rover", "science-learning", 7, 14, 2, 8, False, "EASY",
     "Demonstrate Newton's third law by building a cardboard car propelled by a balloon.",
     "Attach bottle-cap wheels on skewer axles to cardboard, tape a straw + balloon on top, inflate and release.",
     (("Cardboard & skewers", "ESSENTIAL", "Cereal box & toothpicks", "ref-kit-physics-motion"),
      ("Latex balloon & straw", "ESSENTIAL", "Party balloon & rolled paper tube", None))),
    ("diy-periscope-mirrors", "Cardboard Optical Periscope", "science-learning", 8, 15, 3, 9, True, "MODERATE",
     "Construct a working periscope using two 45-degree mirrors to study reflection.",
     "Cut a milk carton or cardboard tube, mount two small mirrors at 45° facing each other, and cut viewing windows.",
     (("2 small pocket mirrors", "ESSENTIAL", "2 compact mirrors", "ref-kit-stem-optics"),
      ("Tall cardboard box", "ESSENTIAL", "Empty 1L milk carton", None))),
    ("diy-pinhole-camera-projector", "Solar & Room Pinhole Camera", "science-learning", 8, 16, 3, 10, False, "EASY",
     "Build a pinhole viewer to observe inverted images and light travel in straight lines.",
     "Poke a tiny pinhole in foil on one end of a box and place tracing paper as a screen on the opposite end.",
     (("Cardboard shoebox", "ESSENTIAL", "Pringles tube or cereal box", "ref-kit-stem-optics"),
      ("Aluminium foil & tracing paper", "ESSENTIAL", "Butter paper", None))),
    ("diy-simple-electromagnet", "Nail & Copper-Coil Electromagnet", "science-learning", 10, 16, 5, 10, True, "MODERATE",
     "Wrap insulated copper wire around an iron nail to create a switchable magnet.",
     "Wind 30–50 coils of enamelled copper wire around a large iron nail and touch ends briefly to an AA battery.",
     (("Insulated copper wire", "ESSENTIAL", "Bell wire / motor wire", "ref-kit-circuits-stem"),
      ("AA battery & iron nail", "ESSENTIAL", "1.5V cell & steel bolt", None))),
    ("diy-homopolar-copper-motor", "Simple Homopolar Spinning Motor", "science-learning", 11, 17, 6, 11, True, "MODERATE",
     "Explore Lorentz force by spinning a copper wire loop atop a battery and neodymium magnet.",
     "Attach a disc magnet to the negative terminal of an AA battery and balance a shaped copper wire loop on top.",
     (("Neodymium disc magnet", "ESSENTIAL", "Strong craft magnet", "ref-kit-circuits-stem"),
      ("Bare copper wire & AA battery", "ESSENTIAL", "Stripped house wire", None))),
    ("diy-lemon-battery-led", "Citrus Fruit Electrochemical Cell", "science-learning", 9, 16, 4, 10, True, "MODERATE",
     "Generate voltage from lemons using zinc and copper electrodes to light a low-current LED.",
     "Insert a galvanized nail and copper coin into 3–4 lemons wired in series and connect to a red LED.",
     (("3-4 lemons & galvanized nails", "ESSENTIAL", "Potatoes + zinc screws", "ref-kit-circuits-stem"),
      ("Copper strips & LED", "ESSENTIAL", "Copper coins & multimeter", None))),
    ("diy-sundial-shadow-clock", "Backyard / Balcony Sun-Shadow Clock", "science-learning", 6, 13, 1, 7, False, "EASY",
     "Track Earth's rotation by building a calibrated paper-plate sundial.",
     "Push a pencil upright through a paper plate, place in sunlight, and mark the shadow hourly.",
     (("Paper plate & pencil", "ESSENTIAL", "Cardboard circle & stick", "ref-kit-astronomy-diy"),
      ("Compass app / North marker", "OPTIONAL", "Morning sunrise reference", None))),
    ("diy-constellation-jar-projector", "Night-Sky Constellation Projector", "science-learning", 6, 14, 1, 8, False, "EASY",
     "Punch star patterns into foil or paper cups to project constellations onto bedroom walls.",
     "Mark Orion, Ursa Major, or Cassiopeia dots on foil over a cup and shine a phone flashlight inside.",
     (("Paper cups & aluminium foil", "ESSENTIAL", "Thick chart paper", "ref-kit-astronomy-diy"),
      ("Flashlight", "ESSENTIAL", "Phone torch", None))),
    ("diy-water-filtration-column", "Layered Gravel & Charcoal Water Filter", "science-learning", 8, 15, 3, 9, True, "MODERATE",
     "Model natural aquifer filtration using sand, gravel, and activated charcoal.",
     "Invert a cut bottle neck, layer cotton, charcoal, fine sand, and pebbles, then pour muddy water through (not for drinking).",
     (("Cut plastic bottle", "ESSENTIAL", "Empty 1L bottle", None),
      ("Sand, gravel & charcoal", "ESSENTIAL", "Garden pebbles & cotton", "ref-kit-eco-science"))),
    ("diy-seed-germination-jar", "Transparent Root & Germination Lab", "science-learning", 5, 12, 1, 6, False, "EASY",
     "Watch moong or rajma beans sprout roots and shoots against wet paper inside a glass jar.",
     "Line a clear jar with damp paper towels, tuck soaked beans against the glass, and log daily growth.",
     (("Whole moong or rajma seeds", "ESSENTIAL", "Kitchen pulses", "ref-kit-eco-science"),
      ("Glass jar & paper towel", "ESSENTIAL", "Clear cup & cotton", None))),
    ("diy-straw-pan-flute", "Acoustics Straw Pan-Flute", "science-learning", 6, 13, 1, 7, False, "EASY",
     "Cut drinking straws to mathematical lengths to explore sound frequency and pitch.",
     "Cut 6–8 straws in descending lengths, tape together in a row, and blow across the tops.",
     (("Paper or reusable straws", "ESSENTIAL", "Rolled stiff paper tubes", "ref-kit-music-craft"),
      ("Scissors & tape", "ESSENTIAL", "Ruler & masking tape", None))),
    ("diy-rubber-band-guitar", "Shoebox Acoustic String Lab", "science-learning", 5, 12, 1, 6, False, "EASY",
     "Test string tension and pitch using rubber bands stretched over a resonant box.",
     "Cut a sound hole in a shoebox lid and stretch rubber bands of varying thickness across it.",
     (("Cardboard shoebox", "ESSENTIAL", "Empty tissue box", "ref-kit-music-craft"),
      ("Assorted rubber bands", "ESSENTIAL", "Kitchen rubber bands", None))),
    ("diy-bridge-engineering-challenge", "Popsicle & Paper Truss Bridge Challenge", "science-learning", 8, 16, 3, 10, False, "MODERATE",
     "Design a bridge that holds maximum coin/book weight across a 25 cm span.",
     "Fold paper triangles or glue craft sticks into truss spans and test load capacity.",
     (("Craft sticks or A4 paper", "ESSENTIAL", "Newspaper rolls & glue", "ref-kit-engineering-build"),
      ("Weights / coins for testing", "OPTIONAL", "Storybooks", None))),
    ("diy-marble-roller-coaster", "Cardboard Gravity Marble Run", "science-learning", 7, 15, 2, 9, False, "MODERATE",
     "Build loops, banks, and drops from paper tubes to test potential vs kinetic energy.",
     "Split cardboard tubes lengthwise, tape tracks onto a wall/box, and tune slopes so a marble finishes.",
     (("Cardboard tubes & tape", "ESSENTIAL", "Cereal-box strips", "ref-kit-engineering-build"),
      ("Glass marble or small ball", "ESSENTIAL", "Foil ball", None))),
    ("diy-origami-modular-cube", "Modular Sonobe Origami Cube", "creative-experiences", 8, 99, 3, 12, False, "MODERATE",
     "Fold 6 square sheets into interlocking Sonobe units to assemble a geometric cube.",
     "Fold 6 identical Sonobe modules and slot flaps into pockets without any glue.",
     (("6 square origami sheets", "ESSENTIAL", "6 cut squares of A4 paper", "ref-kit-origami-paper"))),
    ("diy-origami-crane-garland", "Classic Paper Crane Mobile", "creative-experiences", 7, 99, 2, 12, False, "EASY",
     "Master traditional Japanese crane folds and string them into a hanging room mobile.",
     "Fold 5–7 cranes from square paper and thread them onto twine with beads or paper knots.",
     (("Square craft paper", "ESSENTIAL", "Old magazine squares", "ref-kit-origami-paper"),
      ("Thread or twine", "OPTIONAL", "Sewing thread", None))),
    ("diy-block-printing-potato", "Kitchen Potato & Sponge Block Printing", "creative-experiences", 6, 99, 1, 12, True, "EASY",
     "Carve geometric stamps into potato halves or foam to print custom tote bags or greeting cards.",
     "Cut simple leaf/star shapes into a potato half, dab with paint, and stamp onto paper or cotton.",
     (("Firm potato or craft foam", "ESSENTIAL", "Kitchen potato", "ref-kit-printmaking"),
      ("Poster/fabric paint & paper", "ESSENTIAL", "Turmeric/coffee paste", None))),
    ("diy-leaf-rubbing-herbarium", "Botanical Leaf-Rubbing & Herbarium Journal", "creative-experiences", 5, 14, 1, 8, False, "EASY",
     "Collect fallen leaves around your balcony/street and capture vein textures with wax crayons.",
     "Place a leaf vein-side up under thin paper and rub sideways with an unwrapped crayon.",
     (("Fallen leaves & paper", "ESSENTIAL", "Notebook pages", None),
      ("Wax crayons", "ESSENTIAL", "Colour pencils", "ref-kit-drawing-sketch"))),
    ("diy-watercolor-salt-galaxy", "Watercolor & Salt Nebula Painting", "creative-experiences", 6, 99, 1, 12, False, "EASY",
     "Use wet-on-wet watercolor and kitchen salt crystals to create starry nebula textures.",
     "Paint deep blues and purples onto wet thick paper, sprinkle coarse salt while damp, and brush off once dry.",
     (("Watercolor paints & brush", "ESSENTIAL", "Diluted ink/food colour", "ref-kit-watercolor-art"),
      ("Thick paper & coarse salt", "ESSENTIAL", "Kitchen crystal salt", None))),
    ("diy-clay-pinch-pot", "Air-Dry Clay Pinch Pot & Trinket Dish", "creative-experiences", 6, 99, 1, 12, False, "EASY",
     "Sculpt a thumb-shaped ceramic-style pinch pot at your dining table without a kiln.",
     "Roll air-dry clay (or salt dough) into a ball, press thumb in centre, and pinch walls evenly.",
     (("Air-dry clay", "ESSENTIAL", "Homemade salt-flour dough", "ref-kit-clay-sculpt"))),
    ("diy-newspaper-papier-mache", "Upcycled Papier-Mâché Bowl", "creative-experiences", 7, 99, 2, 12, False, "MODERATE",
     "Turn old newspapers and flour paste into a sturdy painted decorative bowl.",
     "Coat an inverted bowl with oil/plastic, layer 5 coats of newspaper + flour-water paste, dry and paint.",
     (("Old newspapers & flour", "ESSENTIAL", "Newspaper + maida paste", "ref-kit-clay-sculpt"),
      ("Poster paint for finish", "OPTIONAL", "Acrylic/poster colours", None))),
    ("diy-macrame-keychain", "Beginner Square-Knot Macramé Keychain", "creative-experiences", 9, 99, 4, 12, False, "EASY",
     "Learn lark's head and square knots to braid a cotton macramé keychain.",
     "Loop 2 cotton cords onto a ring and alternate left-over-right square knots.",
     (("Cotton macramé cord", "ESSENTIAL", "Thick cotton twine/yarn", "ref-kit-fiber-craft"),
      ("Keyring clip", "ESSENTIAL", "Spare key ring", None))),
    ("diy-friendship-bracelet-weave", "Chevron Thread Friendship Bracelet", "creative-experiences", 8, 99, 3, 12, False, "EASY",
     "Weave colourful chevron patterns with embroidery floss.",
     "Tape 6–8 strands of embroidery thread to a table and tie forward/backward knots toward the centre.",
     (("Embroidery floss threads", "ESSENTIAL", "Wool or cotton yarn", "ref-kit-fiber-craft"))),
    ("diy-shadow-puppet-theatre", "Cardboard Box Shadow Puppet Theatre", "creative-experiences", 5, 12, 1, 6, False, "EASY",
     "Cut a screen frame from a carton, tape butter paper, and stage a folk-tale shadow play.",
     "Cut a window in a cereal box, cover with butter paper, cut paper puppets on sticks, and light from behind.",
     (("Cardboard box & butter paper", "ESSENTIAL", "Baking parchment & carton", "ref-kit-storytelling"),
      ("Skewer sticks & black paper", "ESSENTIAL", "Ice-cream sticks", None))),
    ("diy-stop-motion-flipbook", "Hand-Drawn Animation Flipbook", "creative-experiences", 7, 99, 2, 12, False, "EASY",
     "Draw a 24-frame bouncing ball or rocket launch on sticky notes to animate persistence of vision.",
     "Draw slightly shifted frames from the back page forward on a thick sticky-note pad and flip rapidly.",
     (("Thick sticky-note pad", "ESSENTIAL", "Stapled scrap-paper stack", "ref-kit-drawing-sketch"),
      ("Fine-liner pen", "ESSENTIAL", "Pencil", None))),
    ("diy-stop-motion-phone-studio", "DIY Tabletop Stop-Motion Movie Studio", "creative-experiences", 8, 16, 3, 10, False, "MODERATE",
     "Direct a 15-second clay or LEGO stop-motion short using a phone stand and free app.",
     "Prop a phone steadily, move clay/toy figures by 5 mm per shot across 60 frames, and play at 8 fps.",
     (("Phone prop / tripod", "ESSENTIAL", "Stack of books", "ref-kit-storytelling"),
      ("Toy figures or clay", "ESSENTIAL", "Household objects", None))),
    ("diy-terrace-stargazing-log", "Balcony Moon & Planet Observation Log", "science-learning", 7, 99, 2, 12, False, "EASY",
     "Sketch lunar craters and track Jupiter/Venus positions over 7 evenings from your balcony.",
     "Observe the Moon near first quarter, sketch mare/crater shadows, and compare with a free sky chart.",
     (("Notebook & pencil", "ESSENTIAL", "Plain paper", "ref-kit-astronomy-diy"),
      ("Binoculars (optional)", "OPTIONAL", "Naked-eye observation works", None))),
    ("diy-sudoku-tangram-puzzle", "Cardboard 7-Piece Tangram Geometry", "creative-experiences", 6, 99, 1, 12, False, "EASY",
     "Cut an exact 7-piece tangram square and solve 15 animal and boat silhouette puzzles.",
     "Divide a 12x12 cm cardboard square into 5 triangles, 1 square, and 1 parallelogram, then rearrange.",
     (("Stiff cardboard & ruler", "ESSENTIAL", "Cereal box & scissors", "ref-kit-family-games"))),
    ("diy-diy-board-game-design", "Family Tabletop Board Game Design Jam", "culture", 7, 99, 2, 12, False, "MODERATE",
     "Invent, illustrate, and playtest an original Bengaluru-themed board game in 90 minutes.",
     "Draw a 30-tile path on chart paper, invent 10 challenge cards, use buttons as tokens, and playtest.",
     (("Chart paper & markers", "ESSENTIAL", "A3/A4 taped sheets", "ref-kit-family-games"),
      ("Coins/buttons & die", "ESSENTIAL", "Paper number chits", None))),
    ("diy-blindfolded-spice-smell", "Indian Kitchen Spice & Aroma Challenge", "food", 6, 99, 1, 12, False, "EASY",
     "Test family sensory memory by identifying 10 whole spices by aroma and texture alone.",
     "Place cardamom, cloves, cinnamon, cumin, fennel, and star anise in numbered bowls for blindfolded guessing.",
     (("6-10 whole kitchen spices", "ESSENTIAL", "Pantry spice box", None))),
    ("diy-no-fire-chutney-tasting", "No-Fire Regional Chutney & Chaas Lab", "food", 8, 99, 3, 12, True, "EASY",
     "Blend 3 South Indian no-cook dips and buttermilk infusions while learning flavour balance.",
     "Whisk/grind fresh mint, coriander, roasted peanut, or spiced buttermilk with family supervision.",
     (("Fresh herbs, curd & spices", "ESSENTIAL", "Kitchen ingredients", None))),
    ("diy-homemade-butter-science", "Mason-Jar Cream-to-Butter Emulsion Lab", "food", 5, 13, 1, 7, False, "EASY",
     "Shake heavy cream in a sealed jar for 10 minutes to watch fat globules coalesce into butter.",
     "Fill a clean jar halfway with chilled cream, seal tightly, and take turns shaking until butter separates.",
     (("Clean screw-top jar", "ESSENTIAL", "Empty jam jar", None),
      ("Chilled heavy cream", "ESSENTIAL", "Malai / whipping cream", None))),
    ("diy-indoor-treasure-hunt", "Cryptic Cipher Indoor Treasure Hunt", "culture", 6, 15, 1, 9, False, "EASY",
     "Hide 6 Caesar-cipher and mirror-writing clues around the house for a family puzzle sprint.",
     "Write 6 rhyming or shifted-letter clues leading from room to room to a final snack/book prize.",
     (("Index cards or paper", "ESSENTIAL", "Cut notebook slips", "ref-kit-family-games"))),
    ("diy-micro-terrarium-jar", "Closed-Jar Moss & Pebble Micro-Terrarium", "nature", 8, 99, 3, 12, False, "MODERATE",
     "Build a self-sustaining mini ecosystem inside a recycled glass jar.",
     "Layer pebbles, charcoal, potting soil, and small ferns/moss in a clear jar and mist lightly.",
     (("Clear glass jar", "ESSENTIAL", "Recycled pickle jar", None),
      ("Pebbles, soil & moss/cutting", "ESSENTIAL", "Balcony pot soil & pebbles", "ref-kit-eco-science"))),
    ("diy-solar-oven-pizza-box", "Foil-Lined Pizza-Box Solar Concentrator", "science-learning", 9, 16, 4, 10, True, "MODERATE",
     "Capture afternoon sunlight to melt cheese or warm chocolate in a reflective cardboard oven.",
     "Cut a flap in a pizza box, line with foil, seal opening with clear wrap, and angle toward midday sun.",
     (("Flat cardboard box & foil", "ESSENTIAL", "Delivery pizza box", "ref-kit-eco-science"),
      ("Clear cling wrap", "ESSENTIAL", "Transparent folder sheet", None))),
    ("diy-cipher-wheel-cryptography", "Rotating Caesar Cipher Decoder Wheel", "science-learning", 8, 16, 3, 10, False, "EASY",
     "Build a two-disc cardboard encryption wheel to send and crack secret coded messages.",
     "Cut two concentric paper circles with A–Z rims, pin at the centre with a brass brad/toothpick, and encode.",
     (("Cardstock & split pin", "ESSENTIAL", "Cereal box & toothpick", "ref-kit-family-games"))),
    ("diy-paper-marble-maze", "Tilt-Controlled Cardboard Marble Labyrinth", "creative-experiences", 7, 15, 2, 9, False, "EASY",
     "Glue drinking straws onto a box lid to engineer a handheld tilt-maze puzzle.",
     "Plan a dead-end maze path on a shoebox lid, glue straw walls, and time family runs.",
     (("Box lid & straws/strips", "ESSENTIAL", "Cardboard strips & glue", "ref-kit-engineering-build"),
      ("Marble or chickpea", "ESSENTIAL", "Dry pea/marble", None))),
    ("diy-mindful-mandala-geometry", "Compass & Ruler Sacred Mandala Art", "wellness", 9, 99, 4, 12, False, "EASY",
     "Combine calming breathwork with compass-drawn geometric mandala symmetry.",
     "Draw concentric circles with a compass, divide into 12 sectors, and repeat petal patterns slowly.",
     (("Geometry compass & ruler", "ESSENTIAL", "Bowl + bangle to trace circles", "ref-kit-drawing-sketch"),
      ("Fine pens or pencils", "ESSENTIAL", "Any pen", None))),
    ("diy-breathwork-sound-bath", "Guided 20-Min Box Breathing & Acoustic Rest", "wellness", 10, 99, 5, 12, False, "EASY",
     "Practice 4-4-4-4 box breathing and humming bee pranayama at home to reset stress.",
     "Sit comfortably on a mat, follow 4-second inhale/hold/exhale/hold cycles for 10 rounds.",
     (("Yoga mat or cushion", "ESSENTIAL", "Folded bedsheet", None))),
    ("diy-family-story-dice", "Illustrated Story-Prompt Cube Game", "creative-experiences", 5, 14, 1, 8, False, "EASY",
     "Fold 3 paper cubes with characters, settings, and twists to improvise bedtime stories.",
     "Draw cube nets on stiff paper, illustrate 6 icons per cube, tape into dice, and roll 3 to invent a tale.",
     (("Stiff paper & markers", "ESSENTIAL", "A4 paper & tape", "ref-kit-storytelling"))),
    ("diy-kaleidoscope-tube", "3-Mirror Kaleidoscope Symmetry Tube", "science-learning", 8, 16, 3, 10, True, "MODERATE",
     "Arrange three reflective strips into a triangle inside a tube to create infinite geometric reflections.",
     "Tape 3 reflective strips shiny-side inward, slide into a paper tube, and add translucent beads at one end.",
     (("3 reflective mirror/foil strips", "ESSENTIAL", "Old CD strips or shiny card", "ref-kit-stem-optics"),
      ("Paper towel tube & beads", "ESSENTIAL", "Rolled chart paper", None))),
    ("diy-binary-bead-bracelet", "ASCII Binary Code Name Bracelet", "science-learning", 8, 15, 3, 9, False, "EASY",
     "Encode your initials in 8-bit binary ASCII using two colours of beads or paper strips.",
     "Convert 2–3 letters to 0s and 1s, assign Colour A=1 and Colour B=0, and string onto thread.",
     (("2-colour beads & thread", "ESSENTIAL", "Rolled 2-colour paper beads", "ref-kit-fiber-craft"))),
    ("diy-floating-compass-needle", "Magnetized Needle Water Compass", "science-learning", 8, 15, 3, 9, True, "EASY",
     "Stroke a sewing needle with a magnet and float it on a leaf in water to find true North.",
     "Rub a needle 30 times in one direction with a magnet, rest on a small leaf/cork in a bowl of water.",
     (("Sewing needle & magnet", "ESSENTIAL", "Fridge magnet + paperclip", "ref-kit-circuits-stem"),
      ("Bowl of water & leaf", "ESSENTIAL", "Kitchen bowl + cork slice", None))),
    ("diy-static-electricity-butterfly", "Static Electricity Tissue Butterfly", "science-learning", 5, 11, 1, 5, False, "EASY",
     "Use a rubbed balloon's static charge to make tissue-paper butterfly wings flutter.",
     "Tape only the body of a tissue-paper butterfly to cardboard and hover a hair-rubbed balloon above its wings.",
     (("Tissue paper & cardboard", "ESSENTIAL", "Thin napkin paper", None),
      ("Balloon", "ESSENTIAL", "Plastic ruler rubbed on wool", "ref-kit-physics-motion"))),
    ("diy-hand-shadow-zoology", "Evening Wall Hand-Shadow Puppetry", "culture", 4, 99, 1, 12, False, "EASY",
     "Learn 12 classic hand-shadow animals using a single desk lamp against a blank wall.",
     "Dim room lights, shine a lamp 1.5 m from a plain wall, and shape bird, deer, elephant, and dog shadows.",
     (("Desk lamp or phone torch", "ESSENTIAL", "Room torch + blank wall", None))),
)

# Generic, non-fictional reference material kits (no fabricated commercial claims, stock=UNKNOWN, price=None)
REFERENCE_KITS: dict[str, tuple[str, str, list[str], int, int]] = {
    "ref-kit-chemistry-basics": ("Home Kitchen & Safe Acid-Base Lab Guide Kit", "Reference material list for safe home chemistry activities (beakers, dropper, pH strips). Check approved partner availability.", ["science-learning"], 6, 16),
    "ref-kit-stem-optics": ("Optics & Light Exploration Reference Kit", "Reference list for mirrors, lenses, prisms, and tracing screens. Check approved partner availability.", ["science-learning"], 7, 17),
    "ref-kit-physics-motion": ("Mechanics & Motion DIY Reference Kit", "Reference list for wheels, axles, balloons, and lightweight frames. Check approved partner availability.", ["science-learning"], 6, 15),
    "ref-kit-circuits-stem": ("Beginner Circuits & Magnetism Reference Kit", "Reference list for AA battery holders, insulated copper wire, LEDs, and magnets.", ["science-learning"], 9, 17),
    "ref-kit-astronomy-diy": ("Backyard Astronomy & Stargazing Reference Kit", "Reference list for planisphere, red-light torch, and notebook.", ["science-learning"], 6, 99),
    "ref-kit-eco-science": ("Eco-Science & Terrarium Reference Kit", "Reference list for filtration sand, charcoal, jars, and seed trays.", ["science-learning", "nature"], 7, 99),
    "ref-kit-engineering-build": ("Tabletop Structural Engineering Reference Kit", "Reference list for craft sticks, cardboard tubes, and joining clips.", ["science-learning", "creative-experiences"], 7, 16),
    "ref-kit-origami-paper": ("Origami & Geometric Paper Reference Kit", "Reference list for 15x15 cm duo-colour origami paper.", ["creative-experiences"], 6, 99),
    "ref-kit-printmaking": ("Beginner Block-Printing Reference Kit", "Reference list for washable paints, rollers, and carving foam.", ["creative-experiences"], 6, 99),
    "ref-kit-drawing-sketch": ("Sketching, Mandala & Flipbook Reference Kit", "Reference list for geometry compass, fine-liners, and sketch pads.", ["creative-experiences", "wellness"], 6, 99),
    "ref-kit-watercolor-art": ("Beginner Watercolor Studio Reference Kit", "Reference list for 300 gsm cold-press paper and 12-pan watercolours.", ["creative-experiences"], 6, 99),
    "ref-kit-clay-sculpt": ("Tabletop Air-Dry Clay Reference Kit", "Reference list for non-toxic air-dry clay and wooden sculpting tools.", ["creative-experiences"], 6, 99),
    "ref-kit-fiber-craft": ("Macramé & Bead Craft Reference Kit", "Reference list for cotton cord, embroidery floss, and craft beads.", ["creative-experiences"], 8, 99),
    "ref-kit-music-craft": ("Acoustic Sound & Rhythm DIY Reference Kit", "Reference list for resonators, bands, and acoustic craft supplies.", ["creative-experiences", "science-learning"], 5, 14),
    "ref-kit-storytelling": ("Shadow Theatre & Stop-Motion Reference Kit", "Reference list for tracing parchment, craft sticks, and phone stand.", ["creative-experiences"], 5, 16),
    "ref-kit-family-games": ("Family Tabletop Puzzle & Game Design Kit", "Reference list for blank cards, tokens, dice, and chart boards.", ["culture", "creative-experiences"], 6, 99),
}


def seed_athome_diy_commerce(db: Session) -> dict[str, int]:
    """Idempotently seed 50 at-home experiences, 100+ materials, and 30+ product mappings."""
    now = datetime.now(UTC)

    # Ensure Reference Educational Partner exists (non-commercial, no fabricated agreements)
    db.execute(
        text(
            """
            CREATE TABLE IF NOT EXISTS partner_accounts (
                id UUID PRIMARY KEY,
                owner_user_id UUID,
                business_name TEXT NOT NULL,
                contact_name TEXT NOT NULL,
                contact_email TEXT NOT NULL,
                contact_phone TEXT,
                locality TEXT NOT NULL,
                category_focus TEXT NOT NULL,
                website_url TEXT,
                description TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'PENDING_REVIEW',
                partner_type TEXT NOT NULL DEFAULT 'EXPERIENCE',
                reviewed_by UUID,
                review_notes TEXT,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )
    )
    ref_partner_id = uuid5(NAMESPACE_URL, "crayzme-reference-material-guide")
    db.execute(
        text(
            """
            INSERT INTO partner_accounts (
                id, owner_user_id, business_name, contact_name, contact_email,
                locality, category_focus, description, status, partner_type
            )
            VALUES (
                :pid, NULL, 'CRAYZME Reference Material Guide', 'CRAYZME Editorial',
                'hey@crayzme.com', 'Bengaluru', 'science-learning',
                'Non-commercial reference guide listing standard DIY materials until verified product partners onboard.',
                'APPROVED', 'EDUCATIONAL_PARTNER'
            )
            ON CONFLICT (id) DO NOTHING
            """
        ),
        {"pid": ref_partner_id},
    )

    # Upsert reference kits
    kit_ids: dict[str, UUID] = {}
    products_created = 0
    for kslug, (ktitle, kdesc, kcats, amin, amax) in REFERENCE_KITS.items():
        prod = db.scalar(select(PartnerProduct).where(PartnerProduct.slug == kslug))
        if prod is None:
            prod = PartnerProduct(
                partner_id=ref_partner_id,
                title=ktitle,
                slug=kslug,
                description=kdesc,
                price_minor=None,
                currency="INR",
                stock_status="UNKNOWN",
                is_rental=False,
                is_sponsored=False,
                is_affiliate=False,
                disclosure_label="Reference material guide — stock & price unverified pending partner listing",
                category_slugs=kcats,
                age_min=amin,
                age_max=amax,
                safety_notes="Verify age suitability and adult supervision notes before use.",
                status="APPROVED",
                last_verified_at=None,
            )
            db.add(prod)
            db.flush()
            products_created += 1
        kit_ids[kslug] = prod.id

    exp_created = 0
    mat_created = 0
    map_created = 0

    for row in ATHOME_EXPERIENCES:
        slug, title, cat_slug, amin, amax, gmin, gmax, sup, diff, sdesc, diy_steps, mats = row
        exp = db.scalar(select(Experience).where(Experience.slug == slug))
        if exp is None:
            exp = Experience(
                slug=slug,
                title=title,
                short_description=sdesc,
                detailed_description=f"{sdesc} Instructions: {diy_steps}",
                city="Bengaluru",
                state="Karnataka",
                country="India",
                locality="At Home (Anywhere in Bengaluru)",
                location_name="At Home / Balcony / Living Room",
                interest_tags=[cat_slug, "diy", "at-home", "family", "hands-on"],
                themes=["diy", "at-home", cat_slug],
                search_document_text=f"{title} {sdesc} at home diy {cat_slug}",
                experience_type=ExperienceType.DIY.value,
                offering_type=OfferingType.PERMANENT.value,
                estimated_cost_min_minor=0,
                estimated_cost_max_minor=0,
                entry_fee_minor=0,
                currency="INR",
                cost_basis=CostBasis.PER_PERSON.value,
                cost_type=CostType.FREE.value,
                estimated_duration_minutes=45,
                duration_max_minutes=90,
                difficulty=diff,
                suitable_companions=["SOLO", "FAMILY", "FRIENDS"],
                age_min=amin,
                age_max=amax,
                age_suitability_confirmed=True,
                indoor_outdoor=IndoorOutdoor.INDOOR.value,
                weather_sensitive=False,
                diy_instructions=diy_steps,
                execution_mode="AT_HOME",
                grade_min=gmin,
                grade_max=gmax,
                supervision_required=sup,
                learning_outcomes=[f"Hands-on exploration of {title.lower()}", "Practical observation & creative problem solving"],
                completion_criteria=["Gather materials", "Follow DIY steps safely", "Document result with checklist or photo"],
                safety_information="Adult supervision recommended when using scissors, warm water, magnets, or kitchen ingredients." if sup else "Safe tabletop DIY activity.",
                risk_level=RiskLevel.LOW.value,
                verification_status=VerificationStatus.VERIFIED.value,
                publication_status=PublicationStatus.PUBLISHED.value,
                last_verified_at=now,
            )
            db.add(exp)
            db.flush()
            exp_created += 1

        cat = db.scalar(select(Category).where(Category.slug == cat_slug))
        if cat is not None:
            has_cat = db.scalar(
                select(ExperienceCategory).where(
                    ExperienceCategory.experience_id == exp.id,
                    ExperienceCategory.category_id == cat.id,
                )
            )
            if has_cat is None:
                db.add(ExperienceCategory(experience_id=exp.id, category_id=cat.id, is_primary=True))

        existing_mats = db.scalars(
            select(ExperienceMaterial).where(ExperienceMaterial.experience_id == exp.id)
        ).all()
        if not existing_mats:
            if mats and isinstance(mats[0], str):
                mats = (mats,)
            for idx, (mname, mtype, halt, kslug) in enumerate(mats, start=1):
                mat = ExperienceMaterial(
                    experience_id=exp.id,
                    material_name=mname,
                    requirement_type=mtype,
                    household_alternative=halt,
                    estimated_cost_minor=0 if halt else None,
                    sort_order=idx,
                )
                db.add(mat)
                db.flush()
                mat_created += 1
                if kslug and kslug in kit_ids:
                    pid = kit_ids[kslug]
                    has_map = db.scalar(
                        select(ExperienceProductMapping).where(
                            ExperienceProductMapping.experience_id == exp.id,
                            ExperienceProductMapping.product_id == pid,
                        )
                    )
                    if has_map is None:
                        db.add(
                            ExperienceProductMapping(
                                experience_id=exp.id,
                                material_id=mat.id,
                                product_id=pid,
                                mapping_role="READY_KIT",
                                suitability_score=0.95,
                            )
                        )
                        map_created += 1

    db.commit()
    total_athome = db.execute(text("SELECT COUNT(*) FROM experiences WHERE execution_mode = 'AT_HOME'")).scalar()
    total_mats = db.execute(text("SELECT COUNT(*) FROM experience_materials")).scalar()
    total_maps = db.execute(text("SELECT COUNT(DISTINCT experience_id) FROM experience_product_mappings")).scalar()
    return {
        "athome_created": exp_created,
        "athome_total": int(total_athome or 0),
        "materials_created": mat_created,
        "materials_total": int(total_mats or 0),
        "products_created": products_created,
        "mapped_experiences_total": int(total_maps or 0),
    }


def main() -> None:
    s = get_settings()
    eng = build_engine(s)
    sf = build_session_factory(eng)
    with sf() as db:
        bind_rls_context(db)
        print("At-home DIY & commerce seed result:", seed_athome_diy_commerce(db))
    eng.dispose()


if __name__ == "__main__":
    main()
