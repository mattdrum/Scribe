"""New starter-library tunes (ids 17+), transcribed by hand from the basic melody.

Each item: dict(title, category, occasions, tempo, program, pickup, bars=[bar strings],
text_fallback, source, license). Bar strings use 'pitch/duration' tokens; durations are in
quarter-lengths (q=1, e=1/2, s=1/4, h=2, dq=3/2, de=3/4, dh=3, w=4) or 'n/m' fractions.
'r' is a rest. pickup=True means the first bar is a pickup.
"""

PD = "Public domain: "
ORIG = "Original SCRIBE composition, dedicated to the public domain (CC0) with the project"


def T(title, category, occasions, bars, tempo=100, program=0, pickup=False, text_fallback=None,
      source="Transcribed by hand from the basic melody", license="", tpq=4):
    return dict(title=title, category=category, occasions=occasions, bars=bars, tempo=tempo, program=program,
                pickup=pickup, text_fallback=text_fallback or title, source=source, license=license, tpq=tpq)


EXTRA = []
A = EXTRA.append

# ---------------- Christmas ----------------
A(T("Deck the Halls", "Holiday", ["christmas"], [
    "F4/dq F4/e Eb4/q D4/q", "C4/q D4/q Eb4/q C4/q", "D4/e Eb4/e F4/q D4/e C4/e Bb3/q", "A3/q G3/q F3/h",
    "F4/dq F4/e Eb4/q D4/q", "C4/q D4/q Eb4/q C4/q", "D4/e Eb4/e F4/q D4/e C4/e Bb3/q", "A3/q G3/q F3/h"],
    tempo=120, license=PD + "Welsh tune 'Nos Galan', published with the English words 1862"))
A(T("O Christmas Tree (O Tannenbaum)", "Holiday", ["christmas"], [
    "C4/q", "F4/q F4/q F4/q", "A4/q A4/q A4/q", "G4/q A4/q Bb4/q", "A4/dq G4/e F4/q"],
    tempo=100, pickup=True, license=PD + "German folk melody, words by Ernst Anschutz 1824"))
A(T("We Wish You a Merry Christmas", "Holiday", ["christmas"], [
    "G4/q", "C5/q C5/q D5/e C5/e", "B4/q A4/q A4/q", "D5/q D5/q E5/e D5/e", "C5/q B4/q G4/q",
    "E5/q E5/q F5/e E5/e", "D5/q C5/q A4/q", "G4/q A4/q B4/q", "C5/dh"],
    tempo=132, pickup=True, license=PD + "traditional English carol, 16th century"))
A(T("Up on the Housetop", "Holiday", ["christmas"], [
    "C5/q C5/e C5/e C5/q G4/q", "C5/q G4/q G4/h", "C5/q C5/e C5/e C5/q E5/q", "D5/q D5/q C5/h"],
    tempo=132, license=PD + "Benjamin Hanby, 1864"))
A(T("Jolly Old Saint Nicholas", "Holiday", ["christmas"], [
    "G4/q G4/q G4/h", "A4/q G4/q F#4/q E4/q", "D4/q E4/q F#4/q G4/q", "A4/q A4/q A4/h"],
    tempo=112, license=PD + "traditional American, words 1865, printed with music in the Franklin Square Song Collection 1881"))
A(T("Angels We Have Heard on High", "Holiday", ["christmas"], [
    "G4/q", "C5/dq C5/e C5/q C5/q", "B4/q A4/q G4/h", "G4/dq G4/e G4/q E4/q", "F4/q E4/q D4/h"],
    tempo=104, pickup=True, license=PD + "traditional French carol 'Les Anges dans nos campagnes', 18th century"))

# ---------------- Patriotic and military ----------------
A(T("The Star-Spangled Banner", "Patriotic", ["july4", "memorial", "veterans", "sports"], [
    "C4/e C4/e", "F4/q A4/q C5/q", "F5/h C5/q", "A5/q G5/q F5/q", "G5/h C5/e C5/e", "F5/q G5/q A5/q", "Bb5/dh"],
    tempo=96, pickup=True, license=PD + "melody of the English song 'To Anacreon in Heaven' (c. 1770s), words by Francis Scott Key 1814"))
A(T("America the Beautiful", "Patriotic", ["july4", "thanksgiving"], [
    "C5/h C5/q", "A4/h A4/q", "G4/h C5/q", "C5/q B4/q A4/q", "G4/dh"],
    tempo=92, license=PD + "tune 'Materna' by Samuel A. Ward, 1882; words by Katharine Lee Bates 1895"))
A(T("My Country, 'Tis of Thee", "Patriotic", ["july4", "memorial", "veterans"], [
    "G4/q G4/q G4/q", "F#4/h A4/q", "B4/q B4/q B4/q", "A4/h G4/q", "A4/q B4/q A4/q", "G4/dh"],
    tempo=100, license=PD + "melody of 'God Save the King' (published 1744); words by Samuel Francis Smith 1831"))
A(T("Battle Hymn of the Republic", "Patriotic", ["july4", "memorial", "veterans"], [
    "G4/q G4/q G4/dq G4/e", "G4/q E5/q D5/h", "C5/q C5/q C5/dq B4/e", "A4/q A4/q G4/h"],
    tempo=108, license=PD + "melody of the camp-meeting song 'Say, Brothers, Will You Meet Us' (1850s); words by Julia Ward Howe 1862"))
A(T("Yankee Doodle", "Patriotic", ["july4"], [
    "C5/q C5/q D5/q E5/q", "C5/q E5/q D5/q G4/q", "C5/q C5/q D5/q E5/q", "C5/h B4/h"],
    tempo=120, license=PD + "traditional, mid-18th century"))
A(T("Hail to the Chief", "Patriotic", ["celebration"], [
    "G4/q", "C5/de B4/s C5/q E5/q G4/q", "C5/de B4/s C5/q A4/q G4/q", "E4/de G4/s G4/q G4/e A4/e G4/q", "F4/q D4/q C4/h"],
    tempo=112, pickup=True, license=PD + "melody by James Sanderson, from Walter Scott's 'The Lady of the Lake', 1812"))
A(T("Anchors Aweigh", "Patriotic", ["navy", "veterans"], [
    "C5/e", "F5/de E5/s D5/q C5/q A4/q", "Bb4/de C5/s D5/e C5/q E5/q Bb4/e", "D5/de C5/s Bb4/q G4/e E4/e Bb4/q", "F4/de G4/s A4/q Bb4/q C5/q", "F4/w"],
    tempo=120, pickup=True, program=56, license=PD + "Charles A. Zimmermann, composed 1906, published 1907"))
A(T("The Marines' Hymn", "Patriotic", ["marines", "veterans"], [
    "E4/e", "C5/q B4/e A4/e G4/e F4/e", "E4/q E4/e A4/q A4/e", "C5/q B4/e A4/e G4/e F4/e", "E4/dh"],
    tempo=108, pickup=True, license=PD + "melody from Jacques Offenbach's opera 'Genevieve de Brabant', 1859"))
A(T("Reveille (bugle call)", "Bugle call", ["army", "veterans"], [
    "G4/e", "C5/q G4/q E5/q C5/q", "G5/q E5/q C5/q E5/q", "G5/h C5/q G4/q", "E5/q C5/q G5/q E5/q", "C5/q E5/q G5/h"],
    tempo=108, pickup=True, program=56, license=PD + "US Army bugle call, 19th century"))
A(T("Mess Call (bugle call)", "Bugle call", ["army", "navy", "marines"], [
    "C5/s", "G4/de C5/s E5/de C5/s", "G4/s C5/s E5/s C5/de G4/s C5/s", "E5/de C5/s G4/de C5/s", "E5/de C5/s G4/q"],
    tempo=116, pickup=True, program=56, license=PD + "US Army bugle call ('Soupy, soupy, soupy'), 19th century"))

# ---------------- Folk and children's songs ----------------
A(T("Camptown Races", "Folk and Traditional", ["celebration"], [
    "G4/q", "G4/q E4/q G4/q A4/q", "G4/h E4/q D4/q", "D4/q E4/q G4/q G4/q", "E4/q D4/h D4/q"],
    tempo=132, pickup=True, license=PD + "Stephen Foster, 1850"))
A(T("Home on the Range", "Folk and Traditional", ["field-day"], [
    "G4/q", "C5/h E5/q", "G5/h E5/q", "D5/q E5/q D5/q", "C5/dh"],
    tempo=96, pickup=True, license=PD + "traditional American, words by Brewster Higley 1873"))
A(T("Red River Valley", "Folk and Traditional", ["celebration"], [
    "G4/q", "C5/q C5/q C5/q E5/q", "G5/h E5/q D5/q", "C5/q E5/q D5/q C5/q", "D5/w"],
    tempo=100, pickup=True, license=PD + "traditional North American, 1890s"))
A(T("She'll Be Coming 'Round the Mountain", "Folk and Traditional", ["celebration", "field-day"], [
    "G4/e G4/e", "C5/q C5/q C5/q C5/q", "C5/q A4/q F4/h", "A4/q A4/q A4/q A4/q", "A4/q F4/q C5/h"],
    tempo=132, pickup=True, license=PD + "traditional American, based on the spiritual 'When the Chariot Comes' (1890s)"))
A(T("Shenandoah", "Folk and Traditional", ["navy"], [
    "D4/q", "F4/q A4/h Bb4/q", "C5/q D5/q C5/h", "A4/q C5/q A4/q F4/q", "G4/h F4/h"],
    tempo=72, pickup=True, license=PD + "traditional American river song, early 19th century"))
A(T("When the Saints Go Marching In", "Folk and Traditional", ["celebration", "funeral"], [
    "C4/q", "E4/q F4/q G4/h", "C4/q E4/q F4/q G4/q", "C4/q E4/q F4/q G4/q", "E4/q C4/q E4/q D4/q"],
    tempo=116, pickup=True, license=PD + "traditional spiritual, published 1896"))
A(T("Mary Had a Little Lamb", "Children's", ["jota-scouts"], [
    "E4/q D4/q C4/q D4/q", "E4/q E4/q E4/h", "D4/q D4/q D4/h", "E4/q G4/q G4/h",
    "E4/q D4/q C4/q D4/q", "E4/q E4/q E4/q E4/q", "D4/q D4/q E4/q D4/q", "C4/w"],
    tempo=112, license=PD + "Lowell Mason (music set to Sarah Josepha Hale's 1830 poem)"))
A(T("Row, Row, Row Your Boat", "Children's", ["jota-scouts"], [
    "C4/q C4/q C4/e D4/e E4/q", "E4/e D4/e E4/e F4/e G4/h", "C5/t C5/t C5/t G4/t G4/t G4/t E4/t E4/t E4/t C4/t C4/t C4/t", "G4/e F4/e E4/e D4/e C4/h"],
    tempo=112, tpq=12, license=PD + "traditional, published 1852"))
A(T("London Bridge Is Falling Down", "Children's", ["jota-scouts"], [
    "G4/dq A4/e G4/q F4/q", "E4/q F4/q G4/h", "D4/q E4/q F4/h", "E4/q F4/q G4/h"],
    tempo=112, license=PD + "traditional English, 18th century"))
A(T("Frere Jacques", "Children's", ["jota-scouts"], [
    "C4/q D4/q E4/q C4/q", "C4/q D4/q E4/q C4/q", "E4/q F4/q G4/h", "E4/q F4/q G4/h"],
    tempo=112, license=PD + "traditional French, 18th century"))
A(T("Old MacDonald Had a Farm", "Children's", ["jota-scouts", "field-day"], [
    "C5/q C5/q C5/q G4/q", "A4/q A4/q G4/h", "E5/q E5/q D5/q D5/q", "C5/h r/h"],
    tempo=120, license=PD + "traditional, published as 'Old Macdougal Had a Farm' in Tommy's Tunes 1917"))
A(T("Take Me Out to the Ball Game", "Folk and Traditional", ["sports"], [
    "C5/e", "C5/e E5/e G5/e E5/e C5/e A4/e", "G4/dh", "D5/e B4/e D5/e G5/e G5/e F#5/e", "D5/dh"],
    tempo=132, pickup=True, license=PD + "Albert Von Tilzer (music), Jack Norworth (words), 1908"))
A(T("For He's a Jolly Good Fellow", "Folk and Traditional", ["celebration", "birthday"], [
    "C4/q", "F4/q F4/q F4/q F4/e F4/e", "E4/q F4/q G4/h", "G4/q G4/q G4/q G4/e G4/e", "F4/q G4/q A4/h"],
    tempo=120, pickup=True, license=PD + "melody of the French song 'Marlbrough s'en va-t-en guerre', 18th century"))

# ---------------- Classical themes ----------------
A(T("Fur Elise (Beethoven)", "Classical themes", ["celebration"], [
    "E5/s D#5/s", "E5/s D#5/s E5/s B4/s D5/s C5/s", "A4/e r/s C4/s E4/s A4/s", "B4/e r/s E4/s G#4/s B4/s", "C5/e r/s E4/s E5/s D#5/s",
    "E5/s D#5/s E5/s B4/s D5/s C5/s", "A4/e r/s C4/s E4/s A4/s", "B4/e r/s E4/s C5/s B4/s", "A4/dq"],
    tempo=72, pickup=True, license=PD + "Ludwig van Beethoven, Bagatelle in A minor WoO 59, 1810"))
A(T("Canon in D (Pachelbel)", "Classical themes", ["wedding"], [
    "F#5/h E5/h", "D5/h C#5/h", "B4/h A4/h", "B4/h C#5/h",
    "D5/h C#5/h", "B4/h A4/h", "G4/h F#4/h", "G4/h E4/h"],
    tempo=60, license=PD + "Johann Pachelbel, Canon and Gigue in D, c. 1680"))
A(T("William Tell Overture (finale)", "Classical themes", ["celebration", "sports"], [
    "G4/e G4/s G4/s G4/s G4/s G4/e", "G4/e G4/s G4/s G4/s G4/s G4/e", "G4/s C5/s E5/s G5/s C6/e E5/e", "D5/e B4/e G4/q"],
    tempo=144, license=PD + "Gioachino Rossini, 1829"))
A(T("In the Hall of the Mountain King (Grieg)", "Classical themes", ["halloween"], [
    "B3/e C#4/e D4/e E4/e", "F#4/e D4/e F#4/e r/e", "F4/e D4/e F4/e r/e", "E4/e C#4/e E4/e r/e",
    "B3/e C#4/e D4/e E4/e", "F#4/e D4/e F#4/e B4/e", "A4/e F#4/e A4/e E4/e", "F#4/h"],
    tempo=138, license=PD + "Edvard Grieg, Peer Gynt Suite No. 1, 1875"))
A(T("Wedding March (Mendelssohn)", "Classical themes", ["wedding"], [
    "C5/q", "G5/h F5/e E5/e D5/e C5/e", "B4/q C5/q D5/q G4/q", "C5/w", "G5/h F5/e E5/e D5/e E5/e", "C5/w"],
    tempo=116, pickup=True, license=PD + "Felix Mendelssohn, incidental music to A Midsummer Night's Dream, 1842"))
A(T("Bridal Chorus (Wagner)", "Classical themes", ["wedding"], [
    "G4/e A4/e", "B4/h E5/e D#5/e", "E5/q B4/h", "E5/h D#5/e E5/e", "B4/h A4/e G4/e", "G4/h E5/e D#5/e", "E5/q B4/h", "C5/h B4/e A4/e", "G4/dh"],
    tempo=80, pickup=True, license=PD + "Richard Wagner, Lohengrin, 1850"))
A(T("The Blue Danube (Strauss)", "Classical themes", ["celebration"], [
    "D4/q", "D4/q F#4/q A4/q", "A4/h A4/q", "A4/h F#4/q", "F#4/h D4/q", "D4/q F#4/q A4/q", "A4/dh"],
    tempo=150, pickup=True, license=PD + "Johann Strauss II, 1866"))
A(T("Eine kleine Nachtmusik (Mozart)", "Classical themes", ["celebration"], [
    "G4/q D5/q G5/q", "D5/q G4/q D5/q", "G5/e D5/e G4/e D5/e B4/e C5/e", "A4/dh"],
    tempo=132, license=PD + "Wolfgang Amadeus Mozart, Serenade No. 13 K. 525, 1787"))
A(T("Morning Mood (Grieg)", "Classical themes", ["celebration"], [
    "G5/q E5/q D5/q C5/q", "D5/q E5/q G5/h", "E5/q D5/q C5/q D5/q", "C5/q G4/dh"],
    tempo=60, license=PD + "Edvard Grieg, Peer Gynt Suite No. 1, 1875"))
A(T("Hallelujah Chorus (Handel)", "Classical themes", ["christmas", "easter", "celebration"], [
    "A4/e A4/e", "A4/e A4/e A4/e E5/e", "A4/q A4/q", "A4/e A4/e A4/e A4/e", "A4/e G#4/e A4/q"],
    tempo=72, pickup=True, license=PD + "George Frideric Handel, Messiah, 1741"))

# ---------------- Bluegrass and old-time: songs ----------------
A(T("Wildwood Flower (I'll Twine 'Mid the Ringlets)", "Bluegrass and old-time", ["celebration"], [
    "E4/q F4/q", "F4/h F4/q G4/q", "E4/h F4/q E4/q", "D4/h E4/e D4/e B3/q", "C4/w"],
    tempo=112, pickup=True, license=PD + "melody of J. P. Webster and Maud Irving, 'I'll Twine 'Mid the Ringlets', 1860"))
A(T("John Henry", "Bluegrass and old-time", ["field-day"], [
    "A4/q", "D5/de D5/s D5/e D5/e D5/q F5/q", "E5/q D5/q C5/q A4/q", "A4/dq C5/e D5/h", "A4/w"],
    tempo=116, pickup=True, license=PD + "traditional American ballad, late 19th century"))
A(T("Down in the Valley", "Bluegrass and old-time", ["field-day"], [
    "D4/e E4/e", "G4/h G4/q A4/q", "B4/h D5/q B4/q", "A4/dq G4/e G4/q E4/q", "D4/w"],
    tempo=88, pickup=True, license=PD + "traditional American folk song, 19th century"))
A(T("Wabash Cannonball (The Great Rock Island Route)", "Bluegrass and old-time", ["celebration"], [
    "G4/q", "C5/dq E5/e G5/q E5/q", "G5/h E5/q C5/q", "D5/q E5/q D5/q C5/q", "A4/dh G4/q",
    "C5/dq E5/e G5/q E5/q", "G5/h E5/q C5/q", "D5/q C5/q A4/q C5/q", "G4/w"],
    tempo=120, pickup=True, license=PD + "melody of J. A. Roff, 'The Great Rock Island Route', 1882"))
A(T("Will the Circle Be Unbroken", "Bluegrass and old-time", ["funeral", "celebration"], [
    "G4/q", "C5/h E5/q G5/q", "E5/h C5/q G4/q", "A4/h G4/q E4/q", "G4/w",
    "C5/h C5/q E5/q", "G5/h G5/q E5/q", "D5/q C5/q A4/q C5/q", "G4/w"],
    tempo=104, pickup=True, license=PD + "hymn melody by Charles H. Gabriel, 1907 (not the 1935 Carter Family version)"))
A(T("Keep on the Sunny Side", "Bluegrass and old-time", ["celebration"], [
    "G4/q", "C5/q C5/e C5/e D5/q E5/q", "E5/dq D5/e C5/dq G4/e", "A4/q A4/e A4/e B4/q C5/q", "C5/dq B4/e A4/h"],
    tempo=120, pickup=True, license=PD + "J. Howard Entwisle (music), Ada Blenkhorn (words), 1899"))
A(T("Simple Gifts", "Bluegrass and old-time", ["thanksgiving", "celebration"], [
    "D4/q", "G4/e G4/e G4/q B4/q B4/q", "A4/q G4/q E4/q D4/q", "E4/q G4/q A4/q B4/q", "A4/h G4/dq D4/e",
    "G4/e G4/e G4/q B4/q B4/q", "A4/q G4/q E4/q D4/q", "E4/q G4/q A4/q B4/q", "A4/h G4/h"],
    tempo=100, pickup=True, license=PD + "Joseph Brackett, Shaker song, 1848"))

# ---------------- Occasion tunes ----------------
A(T("Londonderry Air (Danny Boy)", "Folk and Traditional", ["st-patricks"], [
    "C5/q", "F5/q G5/q A5/dq Bb5/e", "A5/q F5/q D5/de E5/s F5/q", "G5/q E5/q C5/de D5/s C5/q", "D5/dh C5/q"],
    tempo=72, pickup=True, license=PD + "traditional Irish air, published by George Petrie 1855 (melody only; 'Danny Boy' words 1910)"))
A(T("Scotland the Brave", "Patriotic", ["celebration"], [
    "A3/e D4/e", "D4/q D4/de E4/s", "F#4/e D4/e F#4/e A4/e", "D5/q D5/de C#5/s", "D5/e A4/e F#4/e D4/e",
    "G4/q B4/de G4/s", "F#4/e A4/e F#4/e D4/e", "E4/q A4/de B4/s", "A4/e G4/e F#4/e E4/e",
    "E4/q D4/de E4/s", "D4/h"],
    pickup=True,
    tempo=112, license=PD + "traditional Scottish pipe march, printed 1878 (melody only; 1950 words not included)"))
A(T("We Gather Together", "Hymns and Sacred", ["thanksgiving"], [
    "F4/q", "F4/q C5/h A4/q", "C5/e D5/e C5/q Bb4/q A4/q", "G4/h A4/dq A4/e", "A4/q F5/h D5/q", "D5/e E5/e D5/q C5/q Bb4/q", "A4/h G4/h", "F4/w"],
    tempo=96, pickup=True, license=PD + "Dutch melody 'Wilt heden nu treden', 1626; Kremser setting 1877"))

# ---------------- From the Nottingham Music Database (ABC, traditional tunes), first part ----------------
NMD = "Nottingham Music Database (ABC edition, J. Allwright), "
A(T("Oh! Susanna", "Folk and Traditional", ["celebration", "field-day"], [
    "G4/s A4/s", "B4/e D5/e D5/de E5/s", "D5/e B4/e G4/e A4/e", "B4/e B4/e A4/e G4/e", "A4/dq G4/s A4/s",
    "B4/e D5/e D5/de E5/s", "D5/e B4/e G4/e A4/e", "B4/e B4/e A4/e A4/e", "G4/h"],
    tempo=120, pickup=True, license=PD + "Stephen Foster, 1848", source=NMD + "reelsR-T.abc #63"))
A(T("God Rest Ye Merry, Gentlemen", "Holiday", ["christmas"], [
    "E4/q", "E4/q B4/q B4/q A4/q", "G4/q F#4/q E4/q D4/q", "E4/q F#4/q G4/q A4/q", "B4/dh E4/q",
    "E4/q B4/q B4/q A4/q", "G4/q F#4/q E4/q D4/q", "E4/q F#4/q G4/q A4/q", "B4/w"],
    tempo=100, pickup=True, license=PD + "traditional English carol, 18th century", source=NMD + "xmas.abc #4"))
A(T("Turkey in the Straw", "Bluegrass and old-time", ["celebration", "field-day"], [
    "B4/e A4/e", "G4/e F#4/e G4/e A4/e G4/q B3/e C4/e", "D4/e E4/e D4/e B3/e D4/q G4/e A4/e", "B4/q B4/q B4/e A4/e G4/e A4/e", "B4/q A4/q A4/q B4/e A4/e",
    "G4/e F#4/e G4/e A4/e G4/q B3/e C4/e", "D4/e E4/e D4/e B3/e D4/q G4/e A4/e", "B4/e D5/q E5/e D5/e B4/e G4/e A4/e", "B4/q A4/q G4/h"],
    tempo=132, pickup=True, license=PD + "traditional American, published 1834", source=NMD + "reelsR-T.abc #91"))
A(T("Soldier's Joy", "Bluegrass and old-time", ["veterans", "celebration"], [
    "F#4/e G4/e", "A4/e F#4/e D4/e F#4/e A4/e F#4/e D4/e F#4/e", "A4/q D5/q D5/q C#5/e B4/e", "A4/e F#4/e D4/e F#4/e A4/e F#4/e D4/e F#4/e", "G4/q E4/q E4/q F#4/e G4/e",
    "A4/e F#4/e D4/e F#4/e A4/e F#4/e D4/e F#4/e", "A4/q D5/q D5/q G5/q", "F#5/e A5/e F#5/e D5/e E5/e G5/e E5/e C#5/e", "E5/q D5/q D5/h"],
    tempo=132, pickup=True, license=PD + "traditional Scottish/American fiddle tune, 18th century", source=NMD + "reelsR-T.abc #49"))
A(T("Cripple Creek", "Bluegrass and old-time", ["field-day"], [
    "A5/q A5/q E5/e Ab5/e F#5/e E5/e", "D5/q F#5/q E5/h", "A5/q A5/q E5/e F#5/e E5/e D5/e", "C#5/e A4/e B4/q A4/h",
    "A5/q A5/q E5/e Ab5/e F#5/e E5/e", "D5/q F#5/q E5/h", "A5/q A5/q E5/e F#5/e E5/e D5/e", "C#5/e A4/e B4/q A4/h"],
    tempo=132, license=PD + "traditional American fiddle tune, 19th century", source=NMD + "reelsA-C.abc #76"))
A(T("Old Joe Clark", "Bluegrass and old-time", ["field-day"], [
    "E5/q", "E5/q F#5/q G5/q F#5/q", "E5/q D5/q C#5/q A4/q", "E5/q F#5/q G5/q F#5/q", "E5/w",
    "E5/q F#5/q G5/q F#5/q", "E5/q D5/q C#5/h", "A4/e B4/e C#5/e A4/e B4/q G4/q", "A4/w"],
    tempo=132, pickup=True, license=PD + "traditional American fiddle tune, 19th century", source=NMD + "reelsM-Q.abc #51"))
A(T("Bile Them Cabbage Down", "Bluegrass and old-time", ["field-day"], [
    "A4/e A4/s A4/s A4/e A4/e", "B4/e B4/s B4/s B4/e B4/e", "A4/e A4/s A4/s A4/e F#4/e", "E4/h",
    "A4/e A4/s A4/s A4/e A4/e", "B4/e B4/s B4/s B4/e B4/e", "A4/e C#5/s C#5/s E5/e C#5/e", "D5/h"],
    tempo=132, license=PD + "traditional American fiddle tune, 19th century", source=NMD + "reelsA-C.abc #36"))
A(T("Drunken Sailor", "Folk and Traditional", ["navy"], [
    "D5/e B4/e", "A4/q A4/e B4/e A4/q A4/e B4/e", "A4/q D5/q D5/q C#5/q", "B4/q B4/e C#5/e B4/q B4/e C#5/e", "B4/q E5/q E5/e D5/e C#5/e B4/e",
    "A4/q A4/e B4/e A4/q A4/e B4/e", "A4/q D5/q D5/q C#5/q", "B4/q E5/q B4/q C#5/q", "D5/w"],
    tempo=120, pickup=True, license=PD + "traditional sea shanty, 19th century", source=NMD + "reelsD-G.abc #20"))
A(T("Irish Washerwoman", "Folk and Traditional", ["st-patricks"], [
    "D5/s C5/s", "B4/e G4/e G4/e D4/e G4/e G4/e", "B4/e G4/e B4/e D5/e C5/e B4/e", "C5/e A4/e A4/e E4/e A4/e A4/e", "C5/e A4/e C5/e E5/e D5/e C5/e",
    "B4/e G4/e G4/e D4/e G4/e G4/e", "B4/e G4/e B4/e D5/e C5/e B4/e", "C5/e B4/e C5/e A4/e D5/e C5/e", "B4/e G4/e G4/e G4/dq"],
    tempo=132, pickup=True, license=PD + "traditional Irish jig, 18th century", source=NMD + "jigs.abc #141"))

# ---------------- Bluegrass and old-time: fiddle tunes transcribed by hand ----------------
A(T("Arkansas Traveler", "Bluegrass and old-time", ["field-day"], [
    "E5/q D5/e C#5/e", "D5/e F#5/e A4/q D5/e F#5/e A4/q", "D5/e F#5/e A5/e F#5/e G5/e F#5/e E5/e D5/e", "C#5/e E5/e A4/q C#5/e E5/e A4/q",
    "D5/e F#5/e A4/q D5/e F#5/e A4/q", "A5/e G5/e F#5/e E5/e D5/e E5/e F#5/e D5/e", "E5/e C#5/e D5/q D5/h"],
    tempo=132, pickup=True, license=PD + "traditional American fiddle tune, mid-19th century",
    source="Transcribed by hand from the basic melody"))
A(T("Sally Goodin", "Bluegrass and old-time", ["field-day"], [
    "A4/q A4/e A4/e C#5/q E5/q", "A4/q A4/e A4/e C#5/e A4/e E5/q", "A4/q A4/e A4/e C#5/q E5/q", "F#5/e E5/e D5/e C#5/e B4/q A4/q",
    "A4/q A4/e A4/e C#5/q E5/q", "A4/q A4/e A4/e C#5/e A4/e E5/q", "F#5/e A5/e E5/e C#5/e D5/e B4/e C#5/e A4/e", "A4/w"],
    tempo=132, license=PD + "traditional American fiddle tune, 19th century (recorded by Eck Robertson 1922)",
    source="Transcribed by hand from the basic melody"))
A(T("Sourwood Mountain", "Bluegrass and old-time", ["field-day"], [
    "A4/q", "A4/e A4/e C#5/q C#5/e C#5/e E5/q", "C#5/e C#5/e E5/q C#5/e C#5/e A4/q", "A4/e A4/e C#5/q C#5/e C#5/e E5/q", "F#5/e E5/e D5/e C#5/e B4/q A4/q"],
    tempo=132, pickup=True, license=PD + "traditional Appalachian song and fiddle tune, 19th century",
    source="Transcribed by hand from the basic melody"))
A(T("Salt Creek (Salt River)", "Bluegrass and old-time", ["field-day"], [
    "A4/q A4/e A4/e A4/q A4/e B4/e", "C5/e A4/e B4/e C5/e D5/q A4/q", "B4/e A4/e G4/e A4/e B4/e A4/e G4/e A4/e", "B4/e A4/e G4/e F#4/e E4/h",
    "A4/q A4/e A4/e A4/q A4/e B4/e", "C5/e A4/e B4/e C5/e D5/q E5/e D5/e", "C5/e E5/e F#5/e G5/e A5/e F#5/e E5/e D5/e", "C5/e A4/e B4/e C5/e A4/h"],
    tempo=132, license=PD + "traditional American reel 'Salt River', recorded by the Kessinger Brothers 1929",
    source="Transcribed by hand from the basic melody"))

# ---------------- Graduation ----------------
A(T("Pomp and Circumstance (Elgar)", "Classical themes", ["graduation"], [
    "D5/q", "G5/dq G5/e F#5/q E5/q", "D5/q C5/q B4/q A4/q", "B4/q C5/q D5/q D5/q",
    "G5/dq G5/e F#5/q E5/q", "A5/q G5/q F#5/q G5/q", "G5/w"],
    tempo=96, pickup=True, license=PD + "Edward Elgar, Pomp and Circumstance March No. 1, 1901"))

# ---------------- Original ham jingles (CC0) ----------------
HJ = "Ham jingle"
OS = "SCRIBE project (original)"
A(T("Net Open", HJ, ["net"], ["C5/e E5/e G5/q", "C6/q G5/e E5/e", "G5/e C6/dq"], tempo=120, program=56,
    source=OS, license=ORIG))
A(T("Net Close", HJ, ["net"], ["C6/e G5/e E5/q", "G5/q E5/e C5/e", "E5/e C5/dq"], tempo=108, program=56,
    source=OS, license=ORIG))
A(T("QSL Thanks", HJ, ["new-qso"], ["G5/e G5/e C6/q", "B5/e A5/e G5/q", "E5/q G5/e C6/e", "C6/h"], tempo=120, program=11,
    source=OS, license=ORIG))
A(T("Weather Alert", HJ, ["skywarn"], ["A5/e r/e A5/e r/e", "A5/e r/e A5/e r/e", "E5/q A5/q"], tempo=132, program=56,
    source=OS, license=ORIG))
A(T("EMCOM Drill", HJ, ["emcom"], ["C5/e G5/e C5/e G5/e", "E5/e B5/e E5/e B5/e", "C6/q G5/q", "C6/h"], tempo=144, program=56,
    source=OS, license=ORIG))
A(T("New QSO", HJ, ["new-qso", "contest"], ["E5/s G5/s A5/e C6/q", "A5/e G5/e A5/q", "E5/q G5/q"], tempo=132, program=12,
    source=OS, license=ORIG))
A(T("73 Cheers", HJ, ["celebration", "new-qso"], ["C5/e E5/e G5/e C6/e", "B5/q G5/q", "A5/e C6/e E6/q"], tempo=120, program=11,
    source=OS, license=ORIG))

# ---------------- More Christmas, patriotic, children, classical and hymns (hand-transcribed) ----------------
A(T("Joy to the World (Antioch)", "Holiday", ["christmas"], [
    "D5/q C#5/de B4/s", "A4/dq G4/e", "F#4/q E4/q", "D4/dq A4/e", "B4/h", "C#5/h", "D5/h"],
    tempo=100, license=PD + "melody arranged by Lowell Mason 1836 from Handel; words by Isaac Watts 1719"))
A(T("Hark! The Herald Angels Sing (Mendelssohn)", "Holiday", ["christmas"], [
    "G4/q C5/h B4/q", "C5/q E5/h D5/q", "G5/dh F5/q", "E5/q D5/q E5/h",
    "G4/q C5/h B4/q", "C5/q E5/h D5/q", "G5/q D5/h B4/q", "A4/q G4/dh"],
    tempo=104, license=PD + "Felix Mendelssohn, 1840; words by Charles Wesley 1739"))
A(T("Good King Wenceslas", "Holiday", ["christmas"], [
    "G4/dh A4/q", "G4/h D4/h", "E4/q D4/q E4/q F#4/q", "G4/w",
    "G4/dh A4/q", "G4/h D4/h", "E4/q D4/q E4/q F#4/q", "G4/w"],
    tempo=108, license=PD + "melody from 'Tempus adest floridum', Piae Cantiones 1582; words by J. M. Neale 1853"))
A(T("The First Noel", "Holiday", ["christmas"], [
    "D4/e C#4/e B3/dq C#4/e", "D4/e E4/e F#4/h", "G4/e A4/e B4/q A4/q", "G4/q F#4/h",
    "G4/e A4/e B4/q A4/q", "G4/q F#4/q G4/q", "A4/q B4/q F#4/q", "E4/q D4/h"],
    tempo=100, license=PD + "traditional English carol, published 1823"))
A(T("Away in a Manger (Mueller)", "Holiday", ["christmas"], [
    "C5/q", "C5/dq B4/e A4/q", "A4/dq G4/e F4/q", "F4/q E4/q D4/q", "C4/h C4/q"],
    tempo=92, pickup=True, license=PD + "James R. Murray, 1887"))
A(T("O Little Town of Bethlehem (St. Louis)", "Holiday", ["christmas"], [
    "A4/q", "A4/q A4/q G#4/q A4/q", "C5/q B4/q D4/q G4/q", "F4/q E4/e F4/e G4/q C4/q", "A4/w"],
    pickup=True,
    tempo=96, license=PD + "Lewis H. Redner, 1868; words by Phillips Brooks"))
A(T("The Stars and Stripes Forever (trio)", "Patriotic", ["july4", "veterans", "celebration"], [
    "C5/h Bb4/dq C5/e", "Ab4/q C5/h Eb5/q", "E5/q F5/q Gb5/q G5/q", "Ab5/h Ab4/h",
    "F5/h F5/q Gb5/q", "Eb5/e D5/e Eb5/e F5/e Eb5/q Db5/q", "C5/q Bb4/q C5/q Ab4/q", "C5/w"],
    tempo=120, program=72, license=PD + "John S. Sousa, 1896"))
A(T("Twinkle, Twinkle, Little Star", "Children's", ["jota-scouts"], [
    "C4/q C4/q G4/q G4/q", "A4/q A4/q G4/h", "F4/q F4/q E4/q E4/q", "D4/q D4/q C4/h",
    "G4/q G4/q F4/q F4/q", "E4/q E4/q D4/h", "G4/q G4/q F4/q F4/q", "E4/q E4/q D4/h"],
    tempo=104, license=PD + "French melody 'Ah, vous dirai-je, maman', 1761; English words 1806"))
A(T("Brahms' Lullaby", "Children's", ["celebration"], [
    "E4/e E4/e", "G4/dq E4/e E4/q", "G4/q r/q E4/e G4/e", "C5/q B4/dq A4/e", "A4/q G4/q D4/e E4/e",
    "F4/q D4/q D4/e E4/e", "F4/q r/q D4/e F4/e", "B4/e A4/e G4/q B4/q", "C5/dh"],
    tempo=80, pickup=True, license=PD + "Johannes Brahms, Wiegenlied Op. 49 No. 4, 1868"))
A(T("Eternal Father, Strong to Save (Navy Hymn)", "Hymns and Sacred", ["navy", "veterans", "memorial"], [
    "C4/q", "E4/dq E4/e G4/q G4/q", "A4/q A4/q G4/q G4/q", "C5/q D5/q B4/q G4/q", "G4/q F#4/q G4/h"],
    tempo=80, pickup=True, program=19, license=PD + "John B. Dykes, 1861; words by William Whiting 1860"))
A(T("Shall We Gather at the River", "Bluegrass and old-time", ["funeral", "celebration"], [
    "F#4/q F#4/q F#4/de E4/s F#4/de G4/s", "A4/h F#4/h", "G4/q G4/q G4/de A4/s G4/de F#4/s", "E4/h A4/h",
    "F#4/q F#4/q F#4/de E4/s F#4/de G4/s", "A4/h F#4/dq G4/e", "E4/dq F#4/e G4/q F#4/e E4/e", "D4/w"],
    tempo=92, pickup=False, license=PD + "Robert Lowry, 1864"))
