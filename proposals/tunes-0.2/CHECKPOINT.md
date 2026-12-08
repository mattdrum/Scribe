# CHECKPOINT (tunes expansion, PR #164, draft)
Goal: ~100 tunes, occasions tags. Ids 1-16 frozen.

## Done
- [x] Spec §22 / addenda 97.113 sentence softened (pushed, f9900af0)
- [x] Starter library expanded to 100 tunes, ids 1-100 (ids 1-16 byte-identical, append-only check passes)
- [x] `occasions` tag on every catalog entry; occasions column in README table
- [x] Bluegrass/old-time: Wildwood Flower (I'll Twine 'Mid the Ringlets), Soldier's Joy, Arkansas Traveler, Cripple Creek, Old Joe Clark, Sally Goodin, Bile Them Cabbage Down, Sourwood Mountain, Salt Creek (Salt River), John Henry, Down in the Valley, Wabash Cannonball (Great Rock Island Route), Will the Circle Be Unbroken (1907 Gabriel), Keep on the Sunny Side, Shall We Gather at the River, Simple Gifts (+ Turkey in the Straw)
- [x] Occasions: Irish Washerwoman, Londonderry Air, Scotland the Brave (melody only), We Gather Together, Eternal Father, Drunken Sailor, Pomp and Circumstance (66)
- [x] 10 original ham jingles, ids 91-100
- [x] Melody fixes vs published scores: Away in a Manger, O Little Town, Brahms' Lullaby, Blue Danube, Eternal Father (Mutopia soprano), Wildwood Flower, Scotland the Brave (thesession setting 1), Shall We Gather at the River (seed), America the Beautiful, Hark
- [x] Vectors 23, 0 bad; README table + sizes; ADR heading 100 tunes
- [x] Tests: 1504 passed; 1,281/1,281 budgets; spec vectors match

## Left
- [ ] Funeral March of a Marionette (Gounod, 1872) NOT included: removed because its melody was not checked against a score. Re-add only after verifying (would be a new id at the end, or reinsert and shift later ids).
- [ ] Scotland the Brave, bar 9-10: library has "A4 G4 F#4 E4 | E4 D4 E4", thesession setting has "(3)ABA FE | D2 D3/2E". Fix to A B A F# E | D D E.
- [ ] Brahms' Lullaby bars 5-8 were filled from the second system of the Commons score at a glance; recheck.
- [ ] Londonderry Air not compared with the 1855 Petrie print (that print's top line looked different); verify.
- [ ] Bluegrass fiddle tunes taken from NMD/hand transcription not individually checked against a score.
