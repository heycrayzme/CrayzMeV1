# Search Normalization and Indian Place-Name Phonetic Matching

**Module:** `backend/app/discovery/normalization.py`

## Query Normalization (`normalize_query`)

Preserves the raw query (`original`) while producing:
- `folded`: NFKD Unicode decomposition with combining diacritics stripped.
- `cleaned`: Lowercased, hyphen/underscore/punctuation normalized, collapsed whitespace.
- `meaningful_tokens`: Stop-words removed (`a`, `the`, `near`, `around`, `place`, etc.).
- `singular_tokens`: Conservative plural stripping (`temples` -> `temple`, `waterfalls` -> `waterfall`).
- `phonetic_tokens`: Transliteration-aware phonetic keys (`len >= 3`).
- `expanded_terms`: Non-destructive locale/spelling equivalences (`Bengaluru` <-> `Bangalore`, `Nandi` <-> `Nandhi`, `Savandurga` <-> `Savanadurga`, `Hesaraghatta` <-> `Hesarghatta`).

## Indian Place-Name Phonetics (`indian_phonetic_key`)

Handles common English transliteration variations:
- Digraphs: `sh -> s`, `th -> t`, `dh -> d`, `bh -> b`, `gh -> g`, `kh -> k`, `ph -> f`, `chh -> ch`, `w -> v`.
- Vowels: `ee/ea/ie -> i`, `oo/ou -> u`, `aa -> a`, and `e -> i` for tokens `len > 4`.
- Repeated consonants collapsed (`nn -> n`, `ll -> l`).

### Verified Examples
- `Nandi` == `Nandhi` (`nandi`)
- `Nandeeshwara` == `Nandishwara` == `Nandeswara` (`nandisvara`)
- `Shivagange` == `Sivagange` (`sivagangi`)
- `Savandurga` vs `Savanadurga` (`phonetic_prefix_similarity >= 0.80`)
