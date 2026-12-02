# Phrase book sources (dictionary id 6)

`phrases-v1.json` is built by `tools/build_phrases.py`. A phrase is literal text with `{}` slots.

| source | phrases | file | notes |
|---|---:|---|---|
| ARRL FSD-3 (5/05) numbered radiogram texts, groups one and two | 48 | `arl.csv` | https://www.arrl.org/files/file/Public%20Service/FSD_3.pdf; `_____` blanks become slots; categorised welfare, emergency, greeting, logistics |
| American Red Cross Safe and Well standard messages | 4 | `build_phrases.py` | "I am safe and well.", "Family and I are safe and well.", "I am at a shelter.", "I am currently at home." (brochure H21270-05/12) |
| Safe and Well style messages with a slot | 4 | `build_phrases.py` | written for SCRIBE |
| Logistics, status, welfare and emergency operations phrases | 91 | `build_phrases.py` | written for SCRIBE from ICS 213/214 and ARES net practice |
| Prowords | 73 | `prowords.csv` | USCG Radiotelephone Handbook CGTTP 6-01.1A prowords as compiled for FEMA SHARES by NEARES (https://neares.org/wp-content/uploads/2023/02/PROWORDS-long-list.pdf); these are the ACP 125(F) procedure words (Combined Communications-Electronics Board, 2001). Typos in the source list corrected (ANSER, TOYOUR, YOURO, FUTHER, PROWRD, MORE TO FOLLOWS); a stray 74th row ("Skippy") dropped; `(...)` becomes a slot |

Greetings: the holiday and greeting phrases from SPEC 30.5 stay lexicon terms (dictionary 1, kind `greeting`, 47
terms with year/call/name slots filled by `lexicon.greeting_text`); `phrases-v1.json` lists them under `greetings` and
adds the 16 ARL greeting texts as phrases.
