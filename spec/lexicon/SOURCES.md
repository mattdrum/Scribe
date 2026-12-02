# Lexicon sources

| key | source | used for |
|---|---|---|
| itu | ITU-R Recommendation M.1172 (1995), *Miscellaneous abbreviations and signals to be used for radiocommunications in the maritime mobile service*, https://www.itu.int/dms_pubrec/itu-r/rec/m/R-REC-M.1172-0-199510-I!!PDF-E.pdf | Q codes QOA-QUZ, Section II abbreviations |
| fsd218 | ARRL FSD-218, radiogram components, Q signals, prosigns, https://www.arrl.org/files/file/Public%20Service/fsd218.pdf | amateur Q signals and question forms, QN net signals, HX handling codes, CK |
| arrlq | ARRL, *Communicating with Other Hams: Q Signals*, https://www.arrl.org/files/file/Get%20on%20the%20Air/Comm%20w%20Other%20Hams-Q%20Signals.pdf | Q-signal meanings, ITU phonetic alphabet |
| fsd3 | ARRL FSD-3, numbered radiograms and precedences, https://www.arrl.org/files/file/Public%20Service/FSD_3.pdf | ARL texts ONE..., precedences |
| fd | ARRL Field Day rules 2026, https://www.arrl.org/files/file/Field-Day/2026/2026-Field-Day-Rules.pdf | Field Day classes (`fields`), Field Day date rule |
| sections | ARRL section abbreviations, https://www.arrl.org/section-abbreviations | ARRL and RAC sections |
| w5zpv | C. Laster W5ZPV, *The Beginner's Handbook of Amateur Radio*, table 11.5, https://www.qsl.net/sp9hzx/img/The%20Beginner%27s%20Handbook%20of%20Amateur%20Radio.pdf | prosigns, popular abbreviations (73, 88, OM, YL, XYL, TNX, UR, WX, ...) |
| k4na | K4NA, *CW - Mode for the Ages*, http://www.n4idx.com/wp-content/uploads/2017/05/CW-Information-K4NA-May-2017.pdf | common CW abbreviations (FB, ES, HR, FER, AGN, PSE, ...) |
| ac6v | AC6V, *Morse Code Operating Aids* (after ARRL MPG304A), https://ac6v.com/morseaids.php | GE, GN, HW, HPE, CU, KN, ANT, TEST |
| usps | USPS Publication 28, Appendix B, https://pe.usps.com/text/pub28/28apb.htm | state codes |
| canadapost | Canada Post, province and territory symbols | province codes |
| fcc97 | 47 CFR 97.301, https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-D/section-97.301 | band names |
| modes | SCRIBE equipment dictionary, `spec/equipment/modes.csv` | mode names |
| opm | US OPM, federal holidays (5 U.S.C. 6103), https://www.opm.gov/policy-data-oversight/pay-leave/federal-holidays/ | federal holiday rules and the observed rule |
| computus | Gregorian computus (anonymous algorithm, as given by Meeus, *Astronomical Algorithms*); Julian computus (Meeus) | Easter, Good Friday, Orthodox Easter |
| notes | general calendar notes, no single source | lunar and lunisolar holiday notes |
| common | common usage, no single source | greetings, net phrases, RST, 5NN, RR73, park-name words; listed for coding only |

Names:

* **Given names**: US Social Security Administration national baby-name files, 1880-2017 (public domain, US
  government work), read from the CC0 R package `babynames` 1.0.1 on CRAN, which carries the SSA data verbatim
  (ssa.gov refused the build box). Top 5,000 by total births, both sexes summed.
* **Surnames**: US Census Bureau, *Frequently Occurring Surnames from the 2010 Census* (public domain), from the
  identical copy published by the CFPB (github.com/cfpb/proxy-methodology, `Names_2010Census.csv`; census.gov
  refused the build box). Top 10,000. The Census writes names in upper case without punctuation; SCRIBE title-cases them
  and restores the inner capital of `Mc` names (McDonald). `O'Brien` and the like stay literal.

Caveats: meanings are quoted from the source where it gives one and are blank otherwise; a term listed under `common`
has no single authoritative source and is there only because it is frequent on the air. Two sources were read through
search-engine excerpts rather than a full fetch (ac6v, k4na); every term attributed to them appears in those excerpts.
