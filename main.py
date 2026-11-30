#!/usr/bin/env python3
"""news-image-20261129: draw one day of world news (Sun 29 Nov 2026)
as a dense 1024x1024 front page PNG.

Stdlib only (os/struct/sys/zlib). No network, no fonts from disk:
every glyph is a hand-built 5x7 bitmap font stored below as integer
bit-rows. Deterministic: every run writes byte-identical output.

Layout (top to bottom): masthead with the date, a red DATE CHECK
banner, a 6-entry UTC timeline, a world map with 16 numbered dots
plus 34 small dots, 4 hero stories, 12 stories in brief, and 34
one-liners. Every one-liner is measured and forced onto exactly one
line; the renderer raises if any one-liner would need a second line.

Usage: python3 main.py [output-path]   (default /output/entry.png)
"""

import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
# One palette, one type scale, one spacing rhythm. No ad-hoc colours.
PAPER = (248, 243, 230)     # warm newsprint cream
INK = (24, 24, 24)          # near-black body text
MUTED = (100, 94, 82)       # secondary text on paper
RULE = (120, 114, 100)      # hairlines
LAND = (213, 203, 181)      # map landmass fill
GRAT = (228, 221, 205)      # map graticule lines
WHITE = (255, 255, 255)
BANNER = (158, 30, 22)      # date-check red

# Region colours: dark enough that white numbers on them and the
# coloured labels on paper both stay legible. Same tokens on the
# map, the legend and the story tags everywhere.
REGION = {
    "EUROPE": (22, 78, 148),
    "MIDDLE EAST": (168, 68, 8),
    "ASIA": (92, 48, 142),
    "AMERICAS": (158, 30, 22),
    "AFRICA": (36, 106, 40),
    "OCEANIA": (8, 104, 102),
    "GLOBAL": (78, 78, 78),
}
REGION_ORDER = ["EUROPE", "MIDDLE EAST", "ASIA", "AMERICAS",
                "AFRICA", "OCEANIA", "GLOBAL"]

# Type scale (bitmap font is 5x7; scale multiplies it).
S_BODY = 1
S_HEAD = 2
S_MAST = 3
ADV = 6          # advance per glyph at scale 1 (5 px glyph + 1 px gap)
LH = 8           # line height at scale 1
MARGIN = 24
CONTENT_W = W - 2 * MARGIN

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows, each a 5-bit integer (bit 4 = leftmost pixel).
# Lowercase 'g' is one loop with a tail that sweeps down-LEFT
# (rows 5-6 are 00110 / 11000), so it stays clearly distinct from
# '9' (straight right stem, closed bottom) and from '8' (symmetric).
# The entry itself is set in capitals; lowercase lives here for the
# glyph QA strip and for any mixed-case text a later edit may add.
FONT = {
    "A": (0b01110, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    "B": (0b11110, 0b10001, 0b10001, 0b11110, 0b10001, 0b10001, 0b11110),
    "C": (0b01110, 0b10001, 0b10000, 0b10000, 0b10000, 0b10001, 0b01110),
    "D": (0b11110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b11110),
    "E": (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b11111),
    "F": (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b10000),
    "G": (0b01110, 0b10001, 0b10000, 0b10111, 0b10001, 0b10001, 0b01111),
    "H": (0b10001, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    "I": (0b01110, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    "J": (0b00111, 0b00010, 0b00010, 0b00010, 0b00010, 0b10010, 0b01100),
    "K": (0b10001, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010, 0b10001),
    "L": (0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b11111),
    "M": (0b10001, 0b11011, 0b10101, 0b10101, 0b10001, 0b10001, 0b10001),
    "N": (0b10001, 0b11001, 0b10101, 0b10011, 0b10001, 0b10001, 0b10001),
    "O": (0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    "P": (0b11110, 0b10001, 0b10001, 0b11110, 0b10000, 0b10000, 0b10000),
    "Q": (0b01110, 0b10001, 0b10001, 0b10001, 0b10101, 0b10010, 0b01101),
    "R": (0b11110, 0b10001, 0b10001, 0b11110, 0b10100, 0b10010, 0b10001),
    "S": (0b01111, 0b10000, 0b10000, 0b01110, 0b00001, 0b00001, 0b11110),
    "T": (0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100),
    "U": (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    "V": (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100),
    "W": (0b10001, 0b10001, 0b10001, 0b10101, 0b10101, 0b11011, 0b10001),
    "X": (0b10001, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001, 0b10001),
    "Y": (0b10001, 0b10001, 0b01010, 0b00100, 0b00100, 0b00100, 0b00100),
    "Z": (0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b10000, 0b11111),
    "a": (0b00000, 0b00000, 0b01110, 0b00001, 0b01111, 0b10001, 0b01111),
    "b": (0b10000, 0b10000, 0b11110, 0b10001, 0b10001, 0b10001, 0b11110),
    "c": (0b00000, 0b00000, 0b01110, 0b10001, 0b10000, 0b10001, 0b01110),
    "d": (0b00001, 0b00001, 0b01111, 0b10001, 0b10001, 0b10001, 0b01111),
    "e": (0b00000, 0b00000, 0b01110, 0b10001, 0b11111, 0b10000, 0b01110),
    "f": (0b00110, 0b01001, 0b01000, 0b11110, 0b01000, 0b01000, 0b01000),
    "g": (0b00000, 0b01110, 0b10001, 0b10001, 0b01111, 0b00100, 0b11100),
    "h": (0b10000, 0b10000, 0b11110, 0b10001, 0b10001, 0b10001, 0b10001),
    "i": (0b00100, 0b00000, 0b01100, 0b00100, 0b00100, 0b00100, 0b01110),
    "j": (0b00010, 0b00000, 0b00110, 0b00010, 0b00010, 0b10010, 0b01100),
    "k": (0b10000, 0b10000, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010),
    "l": (0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    "m": (0b00000, 0b00000, 0b11010, 0b10101, 0b10101, 0b10101, 0b10101),
    "n": (0b00000, 0b00000, 0b11110, 0b10001, 0b10001, 0b10001, 0b10001),
    "o": (0b00000, 0b00000, 0b01110, 0b10001, 0b10001, 0b10001, 0b01110),
    "p": (0b00000, 0b00000, 0b11110, 0b10001, 0b10001, 0b11110, 0b10000),
    "q": (0b00000, 0b00000, 0b01111, 0b10001, 0b10001, 0b01111, 0b00001),
    "r": (0b00000, 0b00000, 0b10110, 0b11001, 0b10000, 0b10000, 0b10000),
    "s": (0b00000, 0b00000, 0b01111, 0b10000, 0b01110, 0b00001, 0b11110),
    "t": (0b01000, 0b01000, 0b11100, 0b01000, 0b01000, 0b01000, 0b00110),
    "u": (0b00000, 0b00000, 0b10001, 0b10001, 0b10001, 0b10011, 0b01101),
    "v": (0b00000, 0b00000, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100),
    "w": (0b00000, 0b00000, 0b10001, 0b10101, 0b10101, 0b10101, 0b01010),
    "x": (0b00000, 0b00000, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001),
    "y": (0b00000, 0b00000, 0b10001, 0b10001, 0b01111, 0b00001, 0b01110),
    "z": (0b00000, 0b00000, 0b11111, 0b00010, 0b00100, 0b01000, 0b11111),
    "0": (0b01110, 0b10001, 0b10011, 0b10101, 0b11001, 0b10001, 0b01110),
    "1": (0b00100, 0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    "2": (0b01110, 0b10001, 0b00001, 0b00110, 0b01000, 0b10000, 0b11111),
    "3": (0b11111, 0b00010, 0b00100, 0b00010, 0b00001, 0b10001, 0b01110),
    "4": (0b00010, 0b00110, 0b01010, 0b10010, 0b11111, 0b00010, 0b00010),
    "5": (0b11111, 0b10000, 0b11110, 0b00001, 0b00001, 0b10001, 0b01110),
    "6": (0b00110, 0b01000, 0b10000, 0b11110, 0b10001, 0b10001, 0b01110),
    "7": (0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b01000, 0b01000),
    "8": (0b01110, 0b10001, 0b10001, 0b01110, 0b10001, 0b10001, 0b01110),
    "9": (0b01110, 0b10001, 0b10001, 0b01111, 0b00001, 0b00001, 0b01110),
    " ": (0, 0, 0, 0, 0, 0, 0),
    ".": (0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b01100, 0b01100),
    ",": (0b00000, 0b00000, 0b00000, 0b00000, 0b01100, 0b00100, 0b01000),
    ":": (0b00000, 0b01100, 0b01100, 0b00000, 0b01100, 0b01100, 0b00000),
    ";": (0b00000, 0b01100, 0b01100, 0b00000, 0b01100, 0b00100, 0b01000),
    "!": (0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00000, 0b00100),
    "?": (0b01110, 0b10001, 0b00001, 0b00110, 0b00100, 0b00000, 0b00100),
    "'": (0b00100, 0b00100, 0b01000, 0b00000, 0b00000, 0b00000, 0b00000),
    '"': (0b01010, 0b01010, 0b01010, 0b00000, 0b00000, 0b00000, 0b00000),
    "-": (0b00000, 0b00000, 0b00000, 0b01110, 0b00000, 0b00000, 0b00000),
    "/": (0b00001, 0b00010, 0b00010, 0b00100, 0b01000, 0b01000, 0b10000),
    "(": (0b00010, 0b00100, 0b01000, 0b01000, 0b01000, 0b00100, 0b00010),
    ")": (0b01000, 0b00100, 0b00010, 0b00010, 0b00010, 0b00100, 0b01000),
    "%": (0b11001, 0b11010, 0b00010, 0b00100, 0b01000, 0b01011, 0b10011),
    "$": (0b00100, 0b01111, 0b10100, 0b01110, 0b00101, 0b11110, 0b00100),
    "&": (0b01100, 0b10010, 0b10100, 0b01000, 0b10101, 0b10010, 0b01101),
    "+": (0b00000, 0b00100, 0b00100, 0b11111, 0b00100, 0b00100, 0b00000),
    "=": (0b00000, 0b00000, 0b11111, 0b00000, 0b11111, 0b00000, 0b00000),
    "*": (0b00000, 0b10101, 0b01110, 0b11111, 0b01110, 0b10101, 0b00000),
    "_": (0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b11111),
    "#": (0b01010, 0b01010, 0b11111, 0b01010, 0b11111, 0b01010, 0b01010),
    "@": (0b01110, 0b10001, 0b10111, 0b10101, 0b10110, 0b10000, 0b01110),
    "[": (0b01110, 0b01000, 0b01000, 0b01000, 0b01000, 0b01000, 0b01110),
    "]": (0b01110, 0b00010, 0b00010, 0b00010, 0b00010, 0b00010, 0b01110),
    "<": (0b00010, 0b00100, 0b01000, 0b10000, 0b01000, 0b00100, 0b00010),
    ">": (0b01000, 0b00100, 0b00010, 0b00001, 0b00010, 0b00100, 0b01000),
    "\u00b7": (0b00000, 0b00000, 0b00000, 0b01100, 0b01100, 0b00000, 0b00000),
}

# ---------------------------------------------------------------- content
# 50 stories, all happened or first reported on Sun 29 Nov 2026.
# Tally: Europe 9, Middle East 7, Asia 9, Americas 11, Africa 7,
# Oceania 4, Global 3. Sources in research-2026-11-29.md.

HEROES = [
    {"n": 1, "region": "EUROPE", "topic": "ELECTION",
     "headline": "SPAIN SWINGS RIGHT: PP AND VOX WIN MAJORITY",
     "deck": "SANCHEZ CONCEDES AFTER 8 YEARS AS PP WINS 132 SEATS "
             "AND VOX 52; TURNOUT 79.5%. (AP)"},
    {"n": 2, "region": "MIDDLE EAST", "topic": "GULF",
     "headline": "THIRD TANKER HIT BY MINE IN HORMUZ; US SINKS IRAN SEA DRONE",
     "deck": "IRAN SAYS THREE TANKERS STRUCK; US DESTROYS IRGC BOAT "
             "LAYING MINES AS TEHRAN VOWS TO BREAK THE BLOCKADE. (REUTERS)"},
    {"n": 3, "region": "MIDDLE EAST", "topic": "DEFENCE",
     "headline": "PAKISTAN TO SEND TROOPS TO DEFEND SAUDI ARABIA",
     "deck": "ISLAMABAD ACTS UNDER ITS DEFENCE PACT WITH RIYADH AS "
             "HOUTHI ATTACKS MOUNT; FIRST DEPLOYMENT OF ITS KIND. "
             "(PAKISTAN ARMY)"},
    {"n": 4, "region": "AFRICA", "topic": "HEALTH",
     "headline": "EBOLA DEATHS PASS 6,000 IN DR CONGO",
     "deck": "6,025 DEAD AND 12,254 CASES IN THE COUNTRY'S DEADLIEST "
             "OUTBREAK; NO APPROVED VACCINE FOR THIS STRAIN. (AL JAZEERA)"},
]

# (number, region, headline, deck) — headline and deck each fit one
# line at scale 1 in a 484 px column (checked by the renderer).
MIDS = [
    (5, "AMERICAS", "SPACEX FLIES TWO FALCON 9 ROCKETS 12 HOURS APART",
     "CYGNUS CARGO LIFTS OFF FOR THE ISS, THEN THE CLASSIFIED USSF-380. (SPACEX)"),
    (6, "MIDDLE EAST", "ISRAEL OKS PILOT GAZA STABILISATION FORCE",
     "CABINET BACKS A FIRST DEPLOYMENT TO DISARM HAMAS; NETANYAHU UNITY TALKS FAIL."),
    (7, "EUROPE", "SWISS VOTERS EASE ARMS EXPORTS, 54.3% TO 45.7%",
     "SALES TO 36 WESTERN STATES ALLOWED; FIREWORKS BANNED, VAT RISE REJECTED."),
    (8, "ASIA", "BANGLADESH: 386 ARRESTED AS TROOPS TAKE TO STREETS",
     "PROTESTS BURN THROUGH THE NIGHT; GARMENT FACTORIES HIT FOR A THIRD DAY."),
    (9, "AMERICAS", "MEXICO ACCUSES US DEA OF INTERFERENCE",
     "SHEINBAUM BLASTS ANONYMOUS TIP LINES IN MEXICO; FORMAL COMPLAINT LODGED."),
    (10, "EUROPE", "ZELENSKYY CHASES ALLIES FOR MISSING INTERCEPTORS",
     "KYIV WARNS RUSSIA IS STOCKPILING MISSILES; 140 DRONES SENT OVERNIGHT."),
    (11, "ASIA", "ON EVE OF DUTERTE TRIAL, VICTIMS' FAMILIES WAIT",
     "THE ICC TRIAL OPENS MONDAY; FAMILIES OF DRUG-WAR VICTIMS SEEK JUSTICE."),
    (12, "AMERICAS", "WHO CHIEF URGES US TO LIFT CUBA SANCTIONS",
     "TEDROS CITES CHILDREN FILLING HOSPITAL CORRIDORS AFTER A TRIP TO CUBA."),
    (13, "AMERICAS", "EL SALVADOR SENDS 2,000 TROOPS TO HAITI",
     "BUKELE DEPLOYS SOLDIERS AS HAITI'S PRESIDENT URGES GANGS TO SURRENDER."),
    (14, "AFRICA", "S&P UPGRADES SOUTH AFRICA TO BB+",
     "RATINGS AGENCY CITES IMPROVING PUBLIC FINANCES AND A STRONGER OUTLOOK."),
    (15, "GLOBAL", "OPEC+ SPLIT OVER 2027 OIL OUTPUT",
     "NO DEAL ON NEXT YEAR'S QUOTAS AS THE IRAN WAR DISRUPTS GULF EXPORTS."),
    (16, "AMERICAS", "TRUMP: BRING FILM AND TV PRODUCTION HOME",
     "PRESIDENT SAYS HE IS WORKING ON A LAW TO CUT HOLLYWOOD'S OVERSEAS RELIANCE."),
]

# (number, region, text) — every item MUST fit on exactly one line in
# a 484 px column at scale 1; the renderer measures and raises if any
# item is too long, so a too-long item can never silently wrap and
# overlap the row below it (the news28 v2 defect).
ONE_LINERS = [
    (17, "EUROPE", "UK CONFIRMS DWP OUTAGE WAS A CYBERATTACK"),
    (18, "EUROPE", "TENS OF THOUSANDS RALLY IN TBILISI FOR EU PATH"),
    (19, "EUROPE", "GREEK MINISTER QUITS AFTER 15 DAYS IN POST"),
    (20, "EUROPE", "SPAIN TO TOW CAPSIZED DIESEL TANKER OFF IBIZA"),
    (21, "EUROPE", "MAN CHARGED OVER MURDER OF GIRL, 16, IN NEWHAM"),
    (22, "EUROPE", "UKRAINE HITS CHEMICAL PLANTS IN TOLYATTI"),
    (23, "MIDDLE EAST", "COALITION STOPS 3 HOUTHI MISSILES AND A DRONE"),
    (24, "MIDDLE EAST", "FRANCE CONDEMNS IRAN ATTACKS ON KUWAIT, BAHRAIN"),
    (25, "MIDDLE EAST", "UN CHIEF CONDEMNS KILLING OF 2 MSF AID WORKERS"),
    (26, "MIDDLE EAST", "WSJ: ISRAEL USED PALESTINIANS AS HUMAN SHIELDS"),
    (27, "ASIA", "CHINA WARNS JAPAN OVER PHILIPPINES MILITARY TIES"),
    (28, "ASIA", "INDONESIA TO MERGE THREE STATE INSURERS"),
    (29, "ASIA", "KYODO: KIM-XI SUMMIT EYED FOR EARLY DECEMBER"),
    (30, "ASIA", "USTR EYES 25% TARIFFS ON KOREAN CHIPS"),
    (31, "ASIA", "SRI LANKA A EDGE PAKISTAN IN RISING STARS FINAL"),
    (32, "ASIA", "DRONE CRASHES ON TEA FARM IN TURKIYE'S RIZE"),
    (33, "ASIA", "SAMSUNG TO SHOW FIRST HUMANOID AT CES 2027"),
    (34, "AMERICAS", "TRUMP ENDS THANKSGIVING STAY AT MAR-A-LAGO"),
    (35, "AMERICAS", "DUFFY SEEKS $50BN TO MODERNISE US AIR SAFETY"),
    (36, "AMERICAS", "LA QUAKE AFTERSHOCKS PASS 90, MORE EXPECTED"),
    (37, "AMERICAS", "VENEZUELA TO REPEAL BAN ON OPPOSITION CANDIDATES"),
    (38, "AMERICAS", "HONDURAS BUS CRASH KILLS AT LEAST NINE"),
    (39, "AMERICAS", "EL NINO FLOODS KILL 34 IN ECUADOR"),
    (40, "AFRICA", "NIGERIA BOAT CAPSIZES IN BAYELSA, 24 DEAD"),
    (41, "AFRICA", "SUDAN ARMY TAKES SAMSOUR VILLAGE IN BLUE NILE"),
    (42, "AFRICA", "ETHIOPIA-TIGRAY FIGHTING FLARES NEAR ERITREA"),
    (43, "AFRICA", "RWANDA LAUNCHES TWICE-YEARLY HIV INJECTION"),
    (44, "AFRICA", "EGYPT ARRESTS DRIVER IN CAIRO TANKER CRASH"),
    (45, "OCEANIA", "VICTORIA PREMIER VOWS TO SCRAP INDIGENOUS TREATY"),
    (46, "OCEANIA", "BONDI BEACH HERO GETS TOP BRAVERY HONOUR"),
    (47, "OCEANIA", "GOLD COAST FLOODS SUBMERGE CARS"),
    (48, "OCEANIA", "ENGLAND SEAL T20 SERIES WITH WIN OVER AUSTRALIA"),
    (49, "GLOBAL", "CITI EXECUTIVES EXIT AFTER $35BN CAPITAL ERROR"),
    (50, "GLOBAL", "BEACH BOYS CO-FOUNDER MIKE LOVE DIES AT 85"),
]

TIMELINE = [
    ("06:29", "MIKE LOVE DEATH FIRST REPORTED (NPR)."),
    ("11:00", "SWISS POLLS CLOSE; ARMS VOTE LEADS (BBC)."),
    ("14:55", "SWISS RESULTS: ARMS EASING PASSES 54.3%."),
    ("15:47", "CYGNUS XL LIFTS OFF FOR THE ISS (SPACEX)."),
    ("18:40", "CITI SHAKE-UP REPORTED AFTER $35BN ERROR."),
    ("20:40", "SANCHEZ CONCEDES DEFEAT IN SPAIN (BBC)."),
]

# Map dots: (number, lon, lat, region). 1-4 heroes, 5-16 mids.
DOTS = [
    (1, -4, 40, "EUROPE"), (2, 56, 26, "MIDDLE EAST"),
    (3, 47, 25, "MIDDLE EAST"), (4, 25, -2, "AFRICA"),
    (5, -81, 28, "AMERICAS"), (6, 34, 31, "MIDDLE EAST"),
    (7, 8, 47, "EUROPE"), (8, 90, 24, "ASIA"),
    (9, -99, 19, "AMERICAS"), (10, 31, 50, "EUROPE"),
    (11, 121, 15, "ASIA"), (12, -79, 21, "AMERICAS"),
    (13, -72, 19, "AMERICAS"), (14, 28, -26, "AFRICA"),
    (15, 16, 48, "GLOBAL"), (16, -77, 39, "AMERICAS"),
]
# Numbered dots that would collide are drawn offset, with a leader
# line to the true position: (dot number -> dx, dy in px).
DOT_OFFSET = {3: (0, 15), 12: (-18, 10), 15: (0, 14), 16: (12, -6)}

# Small map dots for the one-liners: (number, lon, lat, region).
SMALL_DOTS = [
    (17, -1, 52, "EUROPE"), (18, 45, 42, "EUROPE"),
    (19, 24, 38, "EUROPE"), (20, 2, 39, "EUROPE"),
    (21, 0, 51, "EUROPE"), (22, 50, 53, "EUROPE"),
    (23, 43, 15, "MIDDLE EAST"), (24, 2, 49, "MIDDLE EAST"),
    (25, 34, 31, "MIDDLE EAST"), (26, 36, 33, "MIDDLE EAST"),
    (27, 139, 36, "ASIA"), (28, 107, -6, "ASIA"),
    (29, 116, 40, "ASIA"), (30, 127, 37, "ASIA"),
    (31, 51, 25, "ASIA"), (32, 41, 41, "ASIA"),
    (33, 129, 35, "ASIA"), (34, -80, 27, "AMERICAS"),
    (35, -77, 39, "AMERICAS"), (36, -118, 34, "AMERICAS"),
    (37, -67, 10, "AMERICAS"), (38, -87, 15, "AMERICAS"),
    (39, -78, -2, "AMERICAS"), (40, 6, 5, "AFRICA"),
    (41, 34, 11, "AFRICA"), (42, 39, 14, "AFRICA"),
    (43, 30, -2, "AFRICA"), (44, 31, 30, "AFRICA"),
    (45, 145, -38, "OCEANIA"), (46, 150, -34, "OCEANIA"),
    (47, 153, -28, "OCEANIA"), (48, 152, -34, "OCEANIA"),
    (49, -74, 41, "GLOBAL"), (50, -117, 33, "AMERICAS"),
]

FOOTER_SOURCES = ("SOURCES: REUTERS, AP, AFP, BBC, ABC, GUARDIAN, AL JAZEERA, "
                  "SPACEX, ICC, S&P, FAZ, KYIV INDEPENDENT, THE NEW TIMES.")
FOOTER_CLAIM = ("CLAIM = ONE SIDE'S ACCOUNT, NOT INDEPENDENTLY CONFIRMED. "
                "MAP DOTS ARE APPROXIMATE.")

# ---------------------------------------------------------------- canvas
class Canvas:
    """An RGB pixel buffer with the few drawing ops the page needs."""

    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                self.px[i], self.px[i + 1], self.px[i + 2] = c
                i += 3

    def hline(self, x, y, w, c, t=1):
        self.rect(x, y, w, t, c)

    def vline(self, x, y, h, c, t=1):
        self.rect(x, y, t, h, c)

    def line(self, x0, y0, x1, y1, c):
        # Bresenham, 1 px.
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)

    def ring(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.set(cx - dx, cy + dy, c)
            self.set(cx + dx, cy + dy, c)

    def polyfill(self, pts, c):
        # Scanline fill of a simple polygon given as (x, y) points.
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(int(x0 + (y - y0) * (x1 - x0) / (y1 - y0)))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.rect(xs[j], y, xs[j + 1] - xs[j], 1, c)


def tw(s, scale):
    return len(s) * ADV * scale


def draw_text(cv, s, x, y, scale, color, bold=False):
    """Draw s with its top-left at (x, y). Raises on a missing glyph."""
    cx = x
    for ch in s:
        g = FONT.get(ch)
        if g is None:
            raise ValueError("no glyph for %r" % ch)
        for row in range(7):
            bits = g[row]
            for col in range(5):
                if bits & (1 << (4 - col)):
                    cv.rect(cx + col * scale, y + row * scale,
                            scale, scale, color)
                    if bold:
                        cv.rect(cx + col * scale + 1, y + row * scale,
                                scale, scale, color)
        cx += ADV * scale
    return cx


def draw_centered(cv, s, cx, y, scale, color, bold=False):
    draw_text(cv, s, cx - tw(s, scale) // 2, y, scale, color, bold)


def wrap(s, max_w, scale):
    """Greedy word wrap to lines of at most max_w px. A single word
    longer than the line is hard-split, never dropped or overflowed."""
    unit = ADV * scale
    max_chars = max_w // unit
    lines, cur = [], ""
    for word in s.split(" "):
        while len(word) > max_chars:
            lines.append(word[:max_chars])
            word = word[max_chars:]
        trial = word if not cur else cur + " " + word
        if len(trial) <= max_chars:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- map data
# Rough continent outlines as (lon, lat) polygons (equirectangular).
# Stylised, not surveyed: the dots, not the coastlines, carry the news.
LAND_POLYS = [
    # North America
    [(-168, 66), (-140, 70), (-120, 72), (-95, 70), (-80, 73), (-65, 60),
     (-55, 52), (-60, 46), (-75, 39), (-80, 32), (-81, 26), (-90, 21),
     (-97, 16), (-105, 20), (-115, 28), (-125, 40), (-125, 49),
     (-140, 60), (-158, 58)],
    # Greenland
    [(-58, 64), (-45, 60), (-32, 68), (-22, 70), (-30, 76), (-50, 76),
     (-58, 70)],
    # South America
    [(-80, 9), (-72, 12), (-62, 10), (-52, 5), (-50, 0), (-44, -3),
     (-35, -8), (-40, -20), (-48, -28), (-58, -38), (-65, -45),
     (-70, -54), (-73, -40), (-73, -20), (-77, -12), (-80, -3)],
    # Europe
    [(-10, 36), (-9, 43), (-2, 48), (0, 51), (5, 53), (8, 57), (10, 59),
     (18, 56), (21, 55), (24, 58), (30, 60), (30, 70), (40, 68),
     (45, 68), (50, 60), (40, 55), (35, 50), (30, 46), (28, 44),
     (23, 40), (19, 42), (12, 44), (3, 42), (-2, 37)],
    # Africa
    [(-6, 35), (10, 37), (20, 32), (32, 31), (35, 28), (40, 20),
     (43, 12), (51, 11), (48, 2), (41, -5), (40, -12), (36, -20),
     (32, -29), (26, -34), (19, -35), (15, -27), (12, -18), (9, -1),
     (9, 4), (-8, 5), (-15, 11), (-17, 15), (-16, 20), (-10, 30)],
    # Asia
    [(40, 68), (50, 69), (60, 69), (70, 72), (80, 73), (90, 75),
     (100, 77), (110, 74), (120, 73), (130, 72), (140, 72), (150, 70),
     (160, 69), (170, 66), (178, 65), (170, 60), (162, 58), (156, 52),
     (150, 60), (142, 50), (140, 40), (135, 35), (130, 33), (127, 35),
     (122, 38), (120, 32), (115, 23), (109, 20), (105, 10), (100, 8),
     (98, 12), (95, 16), (92, 21), (88, 22), (85, 19), (80, 13),
     (77, 8), (75, 12), (72, 20), (68, 23), (62, 25), (57, 26),
     (52, 27), (48, 29), (44, 29), (40, 20), (43, 12), (50, 26),
     (55, 26), (58, 25), (60, 25), (62, 25), (58, 22), (55, 17),
     (50, 15), (45, 13), (42, 15), (40, 20), (38, 22), (36, 28),
     (35, 33), (36, 36), (40, 38), (42, 42), (44, 46), (42, 50),
     (40, 55), (38, 60), (35, 65)],
    # Australia
    [(113, -22), (114, -30), (115, -35), (120, -34), (129, -32),
     (132, -32), (137, -35), (140, -38), (145, -38), (150, -37),
     (153, -32), (153, -27), (150, -23), (146, -19), (142, -11),
     (137, -12), (135, -15), (132, -12), (130, -13), (126, -14),
     (122, -17), (118, -20)],
    # Indonesia
    [(95, 5), (105, -5), (115, -8), (120, -10), (125, -9), (130, -3),
     (135, -4), (140, -8), (138, -2), (128, 1), (118, -2), (108, -7),
     (100, -2)],
    # Japan
    [(130, 31), (133, 34), (137, 35), (140, 38), (141, 42), (143, 44),
     (141, 45), (139, 41), (137, 37), (133, 34)],
    # United Kingdom
    [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (1, 51),
     (-2, 50)],
    # New Zealand
    [(167, -45), (170, -42), (174, -38), (177, -38), (175, -40),
     (172, -43), (167, -46)],
]

MAP_X, MAP_Y, MAP_W, MAP_H = 24, 198, 640, 158
MAP_LAT_TOP, MAP_LAT_BOT = 85, -60


def map_xy(lon, lat):
    x = MAP_X + (lon + 180.0) * MAP_W / 360.0
    y = MAP_Y + (MAP_LAT_TOP - lat) * MAP_H / (MAP_LAT_TOP - MAP_LAT_BOT)
    return int(round(x)), int(round(y))


def check_dots():
    """Report (and fail on) numbered dots that would touch each other
    after offsets. Small dots only warn: two stories in one city sit
    a few pixels apart on a 640 px world map, which is inherent."""
    pts = {}
    for n, lon, lat, _reg in DOTS:
        x, y = map_xy(lon, lat)
        dx, dy = DOT_OFFSET.get(n, (0, 0))
        pts[n] = (x + dx, y + dy)
    bad = []
    nums = sorted(pts)
    for i in range(len(nums)):
        for j in range(i + 1, len(nums)):
            a, b = pts[nums[i]], pts[nums[j]]
            d = ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5
            if d < 16:
                bad.append((nums[i], nums[j], round(d, 1)))
    if bad:
        raise ValueError("numbered map dots too close: %r" % (bad,))
    print("map dots: %d numbered, min pairwise distance ok" % len(pts))
    near = []
    small = [(n, map_xy(lon, lat)) for n, lon, lat, _r in SMALL_DOTS]
    allpts = [(n, p) for n, p in pts.items()] + small
    for i in range(len(allpts)):
        for j in range(i + 1, len(allpts)):
            a, b = allpts[i][1], allpts[j][1]
            d = ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5
            if d < 3:
                near.append((allpts[i][0], allpts[j][0], round(d, 1)))
    if near:
        print("map dots: small-dot near pairs (<3px): %r" % (near,))
    return pts


def check_oneliners():
    """Hard rule: every one-liner fits on exactly one line in its
    column. Measure with the real font metrics; raise otherwise."""
    col_w = 484
    for n, _reg, text in ONE_LINERS:
        full = "%d. %s" % (n, text)
        w = tw(full, S_BODY)
        if w > col_w:
            raise ValueError("one-liner %d too long (%d px > %d): %r"
                             % (n, w, col_w, full))
    print("one-liners: %d items, all fit one line (max %d px of %d)"
          % (len(ONE_LINERS),
             max(tw("%d. %s" % (n, t), S_BODY) for n, _r, t in ONE_LINERS),
             col_w))


def check_counts():
    total = len(HEROES) + len(MIDS) + len(ONE_LINERS)
    assert total == 50, "need 50 stories, have %d" % total
    assert len(TIMELINE) == 6
    tally = {}
    for _h in HEROES:
        tally[_h["region"]] = tally.get(_h["region"], 0) + 1
    for _n, r, _a, _b in MIDS:
        tally[r] = tally.get(r, 0) + 1
    for _n, r, _t in ONE_LINERS:
        tally[r] = tally.get(r, 0) + 1
    print("tally: %s" % ", ".join("%s %d" % (r, tally.get(r, 0))
                                  for r in REGION_ORDER))


# ---------------------------------------------------------------- sections
def draw_header(cv):
    y = 12
    draw_text(cv, "ONE DAY OF WORLD NEWS, ONE PICTURE", MARGIN, y,
              S_BODY, INK, bold=True)
    right = "50 STORIES \u00b7 7 REGIONS"
    draw_text(cv, right, W - MARGIN - tw(right, S_BODY), y,
              S_BODY, INK, bold=True)
    cv.hline(MARGIN, 28, CONTENT_W, RULE, 2)
    draw_centered(cv, "SUNDAY, 29 NOVEMBER 2026", W // 2, 36,
                  S_MAST, INK, bold=True)
    draw_centered(cv,
                  "ALL 50 STORIES HAPPENED OR WERE FIRST REPORTED ON "
                  "29 NOVEMBER 2026",
                  W // 2, 62, S_BODY, MUTED, bold=True)
    cv.hline(MARGIN, 76, CONTENT_W, RULE, 2)
    return 82


def draw_banner(cv, y):
    cv.rect(MARGIN, y, CONTENT_W, 24, BANNER)
    draw_centered(cv,
                  "DATE CHECK: EVERY STORY BELOW HAPPENED OR WAS FIRST "
                  "REPORTED ON SUNDAY 29 NOVEMBER 2026",
                  W // 2, y + 8, S_BODY, WHITE, bold=True)
    return y + 24


def draw_timeline(cv, y):
    draw_text(cv, "THE DAY IN UTC", MARGIN, y, S_BODY, INK, bold=True)
    draw_text(cv, "ALL TIMES UTC",
              W - MARGIN - tw("ALL TIMES UTC", S_BODY), y,
              S_BODY, MUTED, bold=True)
    col_w, row_h = 325, 26
    for i, (t, txt) in enumerate(TIMELINE):
        col, row = i % 3, i // 3
        x = MARGIN + col * (col_w + 1)
        ty = y + 14 + row * row_h
        entry = t + "  " + txt
        lines = wrap(entry, col_w, S_BODY)
        assert len(lines) <= 2, "timeline entry too long: %r" % entry
        for li, ln in enumerate(lines):
            draw_text(cv, ln, x, ty + li * LH, S_BODY, INK,
                      bold=(li == 0))
    return y + 14 + 2 * row_h + 4


def draw_map(cv, y):
    draw_text(cv, "WHERE IT HAPPENED", MARGIN, y, S_BODY, INK, bold=True)
    draw_text(cv, "NUMBERS 1-16: HEROES AND BRIEFS",
              W - MARGIN - tw("NUMBERS 1-16: HEROES AND BRIEFS", S_BODY),
              y, S_BODY, MUTED, bold=True)
    # Graticule every 30 degrees.
    for lon in range(-180, 181, 30):
        x, _ = map_xy(lon, 0)
        cv.vline(x, MAP_Y, MAP_H, GRAT, 1)
    for lat in range(-60, 86, 30):
        _, yy = map_xy(0, lat)
        cv.hline(MAP_X, yy, MAP_W, GRAT, 1)
    for poly in LAND_POLYS:
        cv.polyfill([map_xy(lon, lat) for lon, lat in poly], LAND)
    # Small dots first, so numbered dots sit on top.
    for n, lon, lat, reg in SMALL_DOTS:
        x, yy = map_xy(lon, lat)
        cv.disc(x, yy, 2, REGION[reg])
    for n, lon, lat, reg in DOTS:
        x, yy = map_xy(lon, lat)
        dx, dy = DOT_OFFSET.get(n, (0, 0))
        if (dx, dy) != (0, 0):
            cv.disc(x, yy, 2, REGION[reg])
            cv.line(x, yy, x + dx, yy + dy, REGION[reg])
        cx, cy = x + dx, yy + dy
        cv.disc(cx, cy, 7, REGION[reg])
        cv.ring(cx, cy, 7, WHITE)
        label = str(n)
        draw_text(cv, label, cx - tw(label, S_BODY) // 2, cy - 3,
                  S_BODY, WHITE, bold=True)
    # Legend, right of the map.
    lx = MAP_X + MAP_W + 16
    ly = MAP_Y + 2
    draw_text(cv, "REGIONS", lx, ly, S_BODY, INK, bold=True)
    for i, reg in enumerate(REGION_ORDER):
        yy = ly + 14 + i * 15
        cv.rect(lx, yy, 10, 7, REGION[reg])
        count = (sum(1 for h in HEROES if h["region"] == reg)
                 + sum(1 for _n, r, _a, _b in MIDS if r == reg)
                 + sum(1 for _n, r, _t in ONE_LINERS if r == reg))
        draw_text(cv, "%s %d" % (reg, count), lx + 14, yy,
                  S_BODY, INK, bold=True)
    note = ["SMALL DOTS: THE 34", "ONE-LINERS, 17-50.", "DOTS APPROXIMATE."]
    for i, ln in enumerate(note):
        draw_text(cv, ln, lx, ly + 14 + 7 * 15 + 6 + i * 9,
                  S_BODY, MUTED, bold=True)
    return MAP_Y + MAP_H


def draw_heroes(cv, y):
    draw_text(cv, "THE BIG STORIES", MARGIN, y, S_BODY, INK, bold=True)
    cell_w, cell_h, gap = 484, 88, 8
    top = y + 12
    for i, hero in enumerate(HEROES):
        col, row = i % 2, i // 2
        x = MARGIN + col * (cell_w + gap)
        cy = top + row * (cell_h + gap)
        color = REGION[hero["region"]]
        cv.rect(x, cy, cell_w, cell_h, PAPER)
        cv.rect(x, cy, cell_w, 3, color)
        # Number circle + region/topic tag.
        cv.disc(x + 13, cy + 13, 9, color)
        label = str(hero["n"])
        draw_text(cv, label, x + 13 - tw(label, S_BODY) // 2, cy + 10,
                  S_BODY, WHITE, bold=True)
        tag = "%s - %s" % (hero["region"], hero["topic"])
        draw_text(cv, tag, x + 28, cy + 10, S_BODY, color, bold=True)
        # Headline, scale 2, at most 2 lines.
        lines = wrap(hero["headline"], cell_w - 16, S_HEAD)
        assert len(lines) <= 2, "hero headline too long: %r" % hero["headline"]
        for li, ln in enumerate(lines):
            draw_text(cv, ln, x + 8, cy + 26 + li * 15,
                      S_HEAD, INK, bold=True)
        # Deck, scale 1, at most 2 lines.
        dlines = wrap(hero["deck"], cell_w - 16, S_BODY)
        assert len(dlines) <= 2, "hero deck too long: %r" % hero["deck"]
        for li, ln in enumerate(dlines):
            draw_text(cv, ln, x + 8, cy + 58 + li * 9, S_BODY, INK)
        cv.hline(x, cy + cell_h - 1, cell_w, RULE, 1)
    return top + 2 * cell_h + gap


def draw_mids(cv, y):
    draw_text(cv, "MORE FROM SUNDAY - 12 STORIES IN BRIEF",
              MARGIN, y, S_BODY, INK, bold=True)
    cell_w, pitch = 484, 27
    top = y + 12
    for i, (n, reg, head, deck) in enumerate(MIDS):
        col, row = i % 2, i // 2
        x = MARGIN + col * (cell_w + 8)
        cy = top + row * pitch
        line1 = "%d. %s" % (n, head)
        assert tw(line1, S_BODY) <= cell_w, "mid headline too long: %r" % line1
        assert tw(deck, S_BODY) <= cell_w, "mid deck too long: %r" % deck
        draw_text(cv, "%d." % n, x, cy, S_BODY, REGION[reg], bold=True)
        draw_text(cv, head, x + tw("%d. " % n, S_BODY), cy,
                  S_BODY, INK, bold=True)
        draw_text(cv, deck, x, cy + 9, S_BODY, MUTED)
        if row < 5:
            cv.hline(x, cy + 20, cell_w, GRAT, 1)
    return top + 6 * pitch


def draw_oneliners(cv, y):
    draw_text(cv, "ALSO ON SUNDAY - 34 MORE", MARGIN, y,
              S_BODY, INK, bold=True)
    col_w, pitch = 484, 12
    top = y + 12
    for i, (n, reg, text) in enumerate(ONE_LINERS):
        col, row = i % 2, i // 2
        x = MARGIN + col * (col_w + 8)
        cy = top + row * pitch
        # One line only, by construction: check_oneliners() proves it
        # fits, and nothing here ever wraps.
        draw_text(cv, "%d." % n, x, cy, S_BODY, REGION[reg], bold=True)
        draw_text(cv, text, x + tw("%d. " % n, S_BODY), cy, S_BODY, INK)
    return top + 17 * pitch


def draw_footer(cv, y):
    cv.hline(MARGIN, y, CONTENT_W, RULE, 2)
    draw_centered(cv, FOOTER_SOURCES, W // 2, y + 6, S_BODY, MUTED)
    draw_centered(cv, FOOTER_CLAIM, W // 2, y + 16, S_BODY, MUTED)
    return y + 26


# ---------------------------------------------------------------- png
def write_png(cv, path):
    raw = bytearray()
    for yy in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[yy * cv.w * 3:(yy + 1) * cv.w * 3]

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def build():
    check_counts()
    check_oneliners()
    check_dots()  # raises if numbered dots would touch
    cv = Canvas(W, H, PAPER)
    y = draw_header(cv)
    y = draw_banner(cv, y + 6)
    y = draw_timeline(cv, y + 8)
    y = draw_map(cv, y + 8)
    y = draw_heroes(cv, y + 8)
    y = draw_mids(cv, y + 8)
    y = draw_oneliners(cv, y + 8)
    y = draw_footer(cv, y + 8)
    assert y <= 1020, "layout overflows: ends at y=%d" % y
    print("layout ends at y=%d" % y)
    return cv


def main(argv):
    if len(argv) > 1:
        out = argv[1]
    elif "MAKEFUN_OUTPUT_DIR" in os.environ:
        out = os.path.join(os.environ["MAKEFUN_OUTPUT_DIR"], "entry.png")
    else:
        out = "/output/entry.png"
    cv = build()
    size = write_png(cv, out)
    print("wrote %s (%d bytes, %dx%d)" % (out, size, W, H))


if __name__ == "__main__":
    main(sys.argv)
