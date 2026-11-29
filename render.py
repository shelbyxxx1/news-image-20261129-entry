from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Iterable, Sequence

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
WIDTH = HEIGHT = 1024
MARGIN = 16

PAPER = "#f7f2e7"
BURGUNDY = "#7a1f1f"
NAVY = "#1c2b45"
GOLD = "#b8860b"
RED = "#9b2226"
SEA = "#5b7186"
INK = "#263244"
MUTED = "#6b6b66"
PALE_BLUE = "#dce5e6"
PALE_GOLD = "#eee2b9"
PALE_RED = "#ecd6cf"
PALE_GREEN = "#d8e1d3"


def first_font(*names: str) -> str:
    locations = (
        Path("/usr/share/fonts/truetype/noto"),
        Path("/usr/share/fonts/truetype/dejavu"),
    )
    for directory in locations:
        for name in names:
            path = directory / name
            if path.exists():
                return str(path)
    return "DejaVuSans.ttf"


SERIF_BLACK = first_font("NotoSerifDisplay-Black.ttf", "DejaVuSerif-Bold.ttf")
SERIF_BOLD = first_font("NotoSerifDisplay-Bold.ttf", "DejaVuSerif-Bold.ttf")
SANS = first_font("DejaVuSans.ttf")
SANS_BOLD = first_font("DejaVuSans-Bold.ttf", "DejaVuSans.ttf")
SANS_CONDENSED = first_font("DejaVuSansCondensed.ttf", "DejaVuSans.ttf")
SANS_CONDENSED_BOLD = first_font("DejaVuSansCondensed-Bold.ttf", "DejaVuSans-Bold.ttf")


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size=size)


def text_width(draw: ImageDraw.ImageDraw, text: str, typeface: ImageFont.FreeTypeFont) -> int:
    box = draw.textbbox((0, 0), text, font=typeface)
    return box[2] - box[0]


def text_height(draw: ImageDraw.ImageDraw, typeface: ImageFont.FreeTypeFont) -> int:
    box = draw.textbbox((0, 0), "Ag", font=typeface)
    return box[3] - box[1]


def fit_text(
    image: Image.Image,
    xy: tuple[int, int],
    text: str,
    typeface: ImageFont.FreeTypeFont,
    fill: str,
    max_width: int,
    anchor: str | None = None,
) -> None:
    draw = ImageDraw.Draw(image)
    if text_width(draw, text, typeface) <= max_width:
        draw.text(xy, text, font=typeface, fill=fill, anchor=anchor)
        return
    bbox = draw.textbbox((0, 0), text, font=typeface)
    native_width = max(1, bbox[2] - bbox[0])
    native_height = max(1, bbox[3] - bbox[1] + 3)
    layer = Image.new("RGBA", (native_width + 4, native_height + 4), (0, 0, 0, 0))
    layer_draw = ImageDraw.Draw(layer)
    layer_draw.text((2 - bbox[0], 2 - bbox[1]), text, font=typeface, fill=fill)
    resized = layer.resize((max_width, layer.height), Image.Resampling.LANCZOS)
    if anchor == "mm":
        xy = (xy[0] - max_width // 2, xy[1] - resized.height // 2)
    elif anchor == "rm":
        xy = (xy[0] - max_width, xy[1] - resized.height // 2)
    elif anchor == "ra":
        xy = (xy[0] - max_width, xy[1])
    elif anchor == "ma":
        xy = (xy[0] - max_width // 2, xy[1])
    image.alpha_composite(resized, xy)


def wrap_words(
    draw: ImageDraw.ImageDraw,
    text: str,
    typeface: ImageFont.FreeTypeFont,
    max_width: int,
    max_lines: int | None = None,
) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = word if not current else f"{current} {word}"
        if current and text_width(draw, candidate, typeface) > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    if max_lines is not None and len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = " ".join(words[len(" ".join(lines[:-1]).split()) :])
    return lines


def balanced_lines(
    draw: ImageDraw.ImageDraw,
    text: str,
    typeface: ImageFont.FreeTypeFont,
    max_width: int,
    line_count: int,
) -> list[str]:
    words = text.split()
    if line_count <= 1:
        return [text]
    best: list[str] | None = None
    best_score = 10**9
    for split in range(1, len(words)):
        first = " ".join(words[:split])
        second = " ".join(words[split:])
        score = abs(text_width(draw, first, typeface) - text_width(draw, second, typeface))
        if score < best_score:
            best = [first, second]
            best_score = score
    return best or [text]


def draw_wrapped(
    image: Image.Image,
    xy: tuple[int, int],
    text: str,
    typeface: ImageFont.FreeTypeFont,
    fill: str,
    max_width: int,
    line_gap: int,
    max_lines: int,
) -> int:
    draw = ImageDraw.Draw(image)
    lines = wrap_words(draw, text, typeface, max_width, max_lines)
    for index, line in enumerate(lines):
        fit_text(image, (xy[0], xy[1] + index * line_gap), line, typeface, fill, max_width)
    return len(lines) * line_gap


def centered(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], text: str, typeface: ImageFont.FreeTypeFont, fill: str) -> None:
    x0, y0, x1, y1 = box
    draw.text(((x0 + x1) // 2, (y0 + y1) // 2), text, font=typeface, fill=fill, anchor="mm")


def rule(draw: ImageDraw.ImageDraw, y: int, x0: int = MARGIN, x1: int = WIDTH - MARGIN, fill: str = "#b9b1a2", width: int = 1) -> None:
    draw.line((x0, y, x1, y), fill=fill, width=width)


def status_color(status: str) -> str:
    return {"CONFIRMED": "#2e6f4e", "OFFICIAL": "#315b86", "REPORTED": GOLD, "CLAIM": RED}[status]


def pill(image: Image.Image, box: tuple[int, int, int, int], text: str, fill: str, text_fill: str = PAPER, size: int = 7) -> None:
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(box, radius=3, fill=fill)
    typeface = font(SANS_CONDENSED_BOLD, size)
    centered(draw, box, text, typeface, text_fill)


STORIES = [
    {"number": 1, "region": "EUROPE", "field": "Election", "status": "REPORTED", "headline": "Spain votes in a snap election the far right may decide", "deck": "38.7 million voters choose 350 Congress seats; 176 make a majority. Exit poll: PP 32.2%, Socialists 28.8%, Vox 16.2%.", "source": "EL PAÍS · REUTERS — EXIT POLL, SIGMA DOS/RTVE"},
    {"number": 2, "region": "MIDDLE EAST", "field": "War", "status": "CLAIM", "headline": "Iran says two more tankers struck mines off Hormuz", "deck": "The Revolutionary Guard says two tankers exploded on mines near Khasab; one burns east of the strait. The ships are unnamed, the claim unverified; Washington calls it a fabrication.", "source": "IRGC · REUTERS"},
    {"number": 3, "region": "EAST ASIA", "field": "Election", "status": "CONFIRMED", "headline": "Final count: KMT keeps Taipei, DPP doubles its map", "deck": "The CEC final tally: KMT 11 of 22 posts, DPP 10, one independent. Chiang holds Taipei 53.7%; the DPP flips Taichung. The nuclear referendum passes 7,434,677 to 4,557,768.", "source": "CEC FINAL TALLY · TAIPEI TIMES"},
    {"number": 4, "region": "OCEANIA", "field": "Election", "status": "CONFIRMED", "headline": "Coalition wins Victoria; Wilson, 36, to be premier", "deck": "Labor's long run ends; the Coalition sweeps the state and passes 50 of 88 seats. One Nation tops 20% of first preferences.", "source": "ABC · AAP"},
    {"number": 5, "region": "MIDDLE EAST", "field": "Politics", "status": "REPORTED", "headline": "Netanyahu–Eisenkot unity talks end with no deal", "deck": "The caretaker PM proposes a rotation; his rival would sit first. They meet on Sunday; Eisenkot has not accepted.", "source": "REUTERS · BBC"},
    {"number": 6, "region": "SE ASIA", "field": "War", "status": "REPORTED", "headline": "Strikes kill 49 in Myanmar; 60 dead in three days", "deck": "Aircraft bombed a wedding house in Moe Bye; a market and a school were also hit across three days of raids.", "source": "AFP · BBC"},
    {"number": 7, "region": "EUROPE", "field": "War", "status": "CLAIM", "headline": "Russia says it downed 1,017 drones in a night", "deck": "Moscow claims a second night over 1,000 downed; 542 flew at the Moscow region. Kyiv's drones hit a refinery in Krasnodar.", "source": "REUTERS · RUSSIAN MoD"},
    {"number": 8, "region": "MIDDLE EAST", "field": "War", "status": "REPORTED", "headline": "Saudi defences stop Houthi missiles over Riyadh", "deck": "Air defences intercept missiles aimed at the capital; the Houthis claim hits on the airport and power sites, unconfirmed. Pakistan sends troops to Saudi Arabia.", "source": "REUTERS · AL JAZEERA"},
    {"number": 9, "region": "EUROPE", "field": "Referendum", "status": "CONFIRMED", "headline": "Swiss vote to ease arms exports, 54.3% yes", "deck": "Voters ease rules for 36 partner states; direct exports to Ukraine stay banned. Fireworks curbed; a VAT rise for pensions rejected.", "source": "SWI · REUTERS"},
    {"number": 10, "region": "N. AMERICA", "field": "Earthquake", "status": "CONFIRMED", "headline": "Los Angeles aftershocks roll into Sunday", "deck": "The M5.0 quake's aftershocks continue, the largest M4.3, more than 40 so far; no major damage reported.", "source": "USGS · CNN"},
    {"number": 11, "region": "MIDDLE EAST", "field": "Sport", "status": "CONFIRMED", "headline": "Antonelli wins in Qatar by 31.5 seconds", "deck": "The world champion's 10th win of the season; debris in a pit stop ruins Russell's race. Piastri third, Verstappen fourth.", "source": "FIA · FORMULA 1"},
    {"number": 12, "region": "EUROPE", "field": "Sport", "status": "CONFIRMED", "headline": "Sindarov beats Gukesh in Game 5, leads 3–2", "deck": "The first decisive game of the world title match in Geneva: 47 moves, a 31...Qd2 blunder by the champion.", "source": "CHESSBASE · CHESS.COM"},
    {"number": 13, "region": "MIDDLE EAST", "field": "Justice", "status": "OFFICIAL", "headline": "Iraq jails seven French IS members for life", "deck": "A Baghdad court sentences seven French nationals to life and two to 15 years; 35 of 47 now convicted.", "source": "AFP · SHAFAQ NEWS"},
    {"number": 14, "region": "EUROPE", "field": "Sport", "status": "CONFIRMED", "headline": "Alcaraz levels the Davis Cup final at 1–1", "deck": "Musetti put Italy ahead; Alcaraz beat Cobolli 6-2, 7-6(4). A deciding doubles rubber follows in Bologna.", "source": "ATP · USA TODAY"},
    {"number": 15, "region": "EUROPE", "field": "War", "status": "REPORTED", "headline": "Ukraine offers a Black Sea truce; Moscow yet to answer", "deck": "A proposed pause puts shipping back at the centre of the war's diplomacy.", "source": "Reuters"},
    {"number": 16, "region": "EUROPE", "field": "Politics", "status": "REPORTED", "headline": "Zelensky calls Trump's embrace of Putin 'strange'", "deck": "The Ukrainian president reacts to a striking diplomatic image.", "source": "Wire"},
    {"number": 17, "region": "EUROPE", "field": "War", "status": "OFFICIAL", "headline": "Zelensky restricts media coverage of damage to critical infrastructure", "deck": "A new restriction changes what can be reported from attacked sites.", "source": "Wire"},
    {"number": 18, "region": "N. AMERICA", "field": "Security", "status": "REPORTED", "headline": "US forces repel a drone incursion at a British air base", "deck": "A drone episode tests protection around a key allied installation.", "source": "Wire"},
    {"number": 19, "region": "LATIN AMERICA", "field": "Climate", "status": "CONFIRMED", "headline": "Record rain floods Piura; El Niño toll in Ecuador reaches 34", "deck": "Floodwater and the climate pattern keep pressure on the Pacific coast.", "source": "Al Jazeera"},
    {"number": 20, "region": "LATIN AMERICA", "field": "Rescue", "status": "CONFIRMED", "headline": "A Peruvian Air Force helicopter crashes in the VRAEM; eight dead", "deck": "A military rescue operation becomes a deadly crash response.", "source": "AP"},
    {"number": 21, "region": "LATIN AMERICA", "field": "Disaster", "status": "CONFIRMED", "headline": "A bus plunges into a ravine in Honduras; nine killed, 28 hurt", "deck": "Emergency crews reach passengers after the road disaster.", "source": "Reuters"},
    {"number": 22, "region": "N. AMERICA", "field": "Culture", "status": "CONFIRMED", "headline": "Macy's 100th parade steps off, two days late", "deck": "The centenary parade finally moves through New York.", "source": "AP"},
    {"number": 23, "region": "S. ASIA", "field": "Disaster", "status": "CONFIRMED", "headline": "The Kunar school blast toll stands at 10 dead, 110 hurt", "deck": "A school attack leaves a large casualty count in its wake.", "source": "AP · BBC"},
    {"number": 24, "region": "EAST ASIA", "field": "Diplomacy", "status": "OFFICIAL", "headline": "Taiwan's Mainland Affairs Council calls for dialogue without preconditions", "deck": "Taipei leaves a door open to talks across the strait.", "source": "Wire"},
    {"number": 25, "region": "MIDDLE EAST", "field": "War", "status": "OFFICIAL", "headline": "The Saudi-led coalition announces a 'military response' to the Houthis", "deck": "A coalition warning raises the temperature around the Red Sea.", "source": "Wire"},
    {"number": 26, "region": "MIDDLE EAST", "field": "War", "status": "REPORTED", "headline": "Yemen forces hit Houthi positions as the UN warns of hunger", "deck": "Fighting and a worsening humanitarian alarm share the same dispatch.", "source": "Wire"},
    {"number": 27, "region": "LATIN AMERICA", "field": "Politics", "status": "OFFICIAL", "headline": "Colombia's president opens a huge new prison", "deck": "A high-profile state project opens amid a security debate.", "source": "Wire"},
    {"number": 28, "region": "LATIN AMERICA", "field": "Justice", "status": "REPORTED", "headline": "Paraguay: an ex-minister is arrested in the Ueno Bank collapse fallout", "deck": "The banking collapse reaches a former government official.", "source": "Wire"},
    {"number": 29, "region": "EUROPE", "field": "Unrest", "status": "REPORTED", "headline": "Albania: police use drones to disperse anti-government protests", "deck": "New surveillance technology enters the protest line.", "source": "Wire"},
    {"number": 30, "region": "EUROPE", "field": "War", "status": "OFFICIAL", "headline": "Belarus tests combat readiness of groups near Lithuania", "deck": "A readiness test keeps NATO's eastern edge on alert.", "source": "Wire"},
    {"number": 31, "region": "EUROPE", "field": "War", "status": "OFFICIAL", "headline": "Hungary lifts the entry ban on Ukrainian commander Brovdi", "deck": "A border decision involving a wartime commander is reversed.", "source": "Wire"},
    {"number": 32, "region": "EUROPE", "field": "Security", "status": "OFFICIAL", "headline": "Austria's army is the first in the West to ban Tesla and Chinese cars at bases", "deck": "Military bases tighten their vehicle security rules.", "source": "Wire"},
    {"number": 33, "region": "EUROPE", "field": "Business", "status": "OFFICIAL", "headline": "Norse Atlantic files for bankruptcy as the Iran war lifts fuel prices", "deck": "An airline collapse shows the conflict's economic reach.", "source": "Wire"},
    {"number": 34, "region": "N. AMERICA", "field": "Culture", "status": "OFFICIAL", "headline": "Wrestler Bronson Reed dies aged 38, WWE says", "deck": "The wrestling world mourns a performer remembered by fans.", "source": "WWE"},
    {"number": 35, "region": "N. AMERICA", "field": "Weather", "status": "OFFICIAL", "headline": "Storm alerts cover 63 million Americans as Thanksgiving travel ends", "deck": "Weather warnings shadow the final holiday journeys.", "source": "CBS"},
    {"number": 36, "region": "EUROPE", "field": "Remembrance", "status": "OFFICIAL", "headline": "Ukraine marks Holodomor Remembrance Day", "deck": "A national day of memory recalls a historic famine.", "source": "Wire"},
    {"number": 37, "region": "MIDDLE EAST", "field": "Tech", "status": "REPORTED", "headline": "'Iran used Starlink for military operations against US forces', a report says", "deck": "A disputed technology claim enters the wartime information battle.", "source": "Wire"},
    {"number": 38, "region": "EUROPE", "field": "Disaster", "status": "CONFIRMED", "headline": "Thirteen people are found safe after being lost in north-west Türkiye", "deck": "A search ends with thirteen people brought back to safety.", "source": "Wire"},
    {"number": 39, "region": "EUROPE", "field": "Protest", "status": "REPORTED", "headline": "Thousands rally in Stockholm against Israel's attacks", "deck": "Demonstrators fill Stockholm with a protest against the war.", "source": "Wire"},
    {"number": 40, "region": "MIDDLE EAST", "field": "War", "status": "OFFICIAL", "headline": "MSF funerals held for two watchmen killed in Gaza; staff toll 17", "deck": "The aid group's Gaza toll rises as colleagues are mourned.", "source": "MSF · Reuters"},
    {"number": 41, "region": "SPACE", "field": "Space", "status": "CONFIRMED", "headline": "A Cygnus cargo ship lifts off for the ISS at 15:47 UTC", "deck": "A resupply flight leaves Earth for the International Space Station.", "source": "NASA"},
    {"number": 42, "region": "MIDDLE EAST", "field": "War", "status": "REPORTED", "headline": "A US drone strike hits an Iranian fishing boat off Sirik; two hurt, one missing", "deck": "A strike at sea adds another uncertain incident to the Gulf war.", "source": "Wire"},
    {"number": 43, "region": "AFRICA", "field": "Markets", "status": "OFFICIAL", "headline": "S&P upgrades South Africa to BB+", "deck": "A ratings decision sends a cautiously brighter market signal.", "source": "Wire"},
    {"number": 44, "region": "AFRICA", "field": "Diplomacy", "status": "OFFICIAL", "headline": "Kenya and DR Congo restore full diplomatic ties", "deck": "Two governments reopen their full relationship.", "source": "Wire"},
]


REGION_ORDER = ["EUROPE", "MIDDLE EAST", "N. AMERICA", "LATIN AMERICA", "EAST ASIA", "AFRICA", "OCEANIA", "SE ASIA", "S. ASIA", "SPACE"]
FIELD_ORDER = ["Election", "War", "Referendum", "Earthquake", "Sport", "Justice", "Politics", "Diplomacy", "Disaster", "Climate", "Security", "Unrest", "Tech", "Business", "Culture", "Weather", "Remembrance", "Rescue", "Protest", "Space", "Markets"]
EXPECTED_REGIONS = {"EUROPE": 16, "MIDDLE EAST": 10, "N. AMERICA": 5, "LATIN AMERICA": 5, "EAST ASIA": 2, "AFRICA": 2, "OCEANIA": 1, "SE ASIA": 1, "S. ASIA": 1, "SPACE": 1}
EXPECTED_FIELDS = {"Election": 3, "War": 12, "Referendum": 1, "Earthquake": 1, "Sport": 3, "Justice": 2, "Politics": 3, "Diplomacy": 2, "Disaster": 3, "Climate": 1, "Security": 2, "Unrest": 1, "Tech": 1, "Business": 1, "Culture": 2, "Weather": 1, "Remembrance": 1, "Rescue": 1, "Protest": 1, "Space": 1, "Markets": 1}


def validate_story_table() -> None:
    assert len(STORIES) == 44
    assert [story["number"] for story in STORIES] == list(range(1, 45))
    region_counts = Counter(story["region"] for story in STORIES)
    field_counts = Counter(story["field"] for story in STORIES)
    assert dict(region_counts) == EXPECTED_REGIONS
    assert dict(field_counts) == EXPECTED_FIELDS
    assert sum(region_counts.values()) == 44
    assert sum(field_counts.values()) == 44


def draw_scene(image: Image.Image, box: tuple[int, int, int, int], number: int) -> None:
    draw = ImageDraw.Draw(image)
    x0, y0, x1, y1 = box
    scene_colors = ["#d6e0dc", "#d7dce7", "#e7d7c7", "#d5e3d0", "#e7d8b9", "#d8dfe3"]
    draw.rectangle(box, fill=scene_colors[(number - 1) % len(scene_colors)])
    ground = y1 - max(5, (y1 - y0) // 4)
    draw.rectangle((x0, ground, x1, y1), fill="#c3c5b5")
    navy = NAVY
    burgundy = BURGUNDY
    red = RED
    gold = GOLD
    sea = SEA
    cream = PAPER
    mid_x = (x0 + x1) // 2
    if number == 1:
        draw.rectangle((x0 + 12, y0 + 11, x0 + 60, ground), fill=burgundy)
        draw.polygon([(x0 + 8, y0 + 11), (x0 + 36, y0 + 2), (x0 + 64, y0 + 11)], fill=gold)
        draw.rectangle((x0 + 27, y0 + 18, x0 + 45, ground), fill=cream)
        draw.ellipse((x0 + 77, y0 + 7, x0 + 102, y0 + 32), fill=red)
        draw.line((x0 + 89, y0 + 12, x0 + 89, y0 + 27), fill=cream, width=2)
        draw.line((x0 + 82, y0 + 20, x0 + 96, y0 + 20), fill=cream, width=2)
        draw.line((x0 + 115, y0 + 4, x0 + 145, y0 + 19), fill=navy, width=2)
        draw.line((x0 + 145, y0 + 19, x0 + 170, y0 + 7), fill=navy, width=2)
    elif number == 2:
        draw.rectangle((x0, y0 + 7, x1, y0 + 18), fill=sea)
        draw.polygon([(x0 + 12, ground), (x0 + 63, y0 + 5), (x0 + 130, ground)], fill="#b8aa8a")
        for offset in (20, 50, 82):
            draw.polygon([(x0 + offset, ground - 2), (x0 + offset + 21, ground - 8), (x0 + offset + 43, ground - 2)], fill=navy)
        draw.rectangle((x0 + 115, y0 + 10, x0 + 168, y0 + 20), fill=burgundy)
        draw.polygon([(x0 + 168, y0 + 10), (x0 + 184, y0 + 15), (x0 + 168, y0 + 20)], fill=burgundy)
        draw.ellipse((x0 + 48, y0 + 17, x0 + 56, y0 + 25), outline=red, width=2)
        draw.line((x0 + 52, y0 + 13, x0 + 52, y0 + 29), fill=gold, width=2)
    elif number == 3:
        draw.rectangle((x0 + 12, y0 + 9, x0 + 61, ground), fill="#d0d6df")
        draw.rectangle((x0 + 20, y0 + 16, x0 + 29, y0 + 23), fill=red)
        draw.rectangle((x0 + 39, y0 + 16, x0 + 51, y0 + 23), fill=gold)
        draw.polygon([(x0 + 84, ground), (x0 + 102, y0 + 8), (x0 + 129, y0 + 15), (x0 + 144, ground)], fill=burgundy)
        draw.rectangle((x0 + 98, y0 + 17, x0 + 105, ground), fill=cream)
        draw.line((x0 + 155, y0 + 5, x0 + 184, y0 + 5), fill=red, width=3)
        draw.line((x0 + 169, y0 + 1, x0 + 169, y0 + 12), fill=red, width=3)
    elif number == 4:
        draw.rectangle((x0 + 14, y0 + 6, x0 + 66, ground), fill=burgundy)
        draw.polygon([(x0 + 10, y0 + 6), (x0 + 40, y0 - 2), (x0 + 70, y0 + 6)], fill=gold)
        draw.ellipse((x0 + 92, y0 + 5, x0 + 122, y0 + 35), fill=cream, outline=red, width=2)
        draw.line((x0 + 98, y0 + 13, x0 + 115, y0 + 27), fill=red, width=3)
        draw.line((x0 + 115, y0 + 13, x0 + 98, y0 + 27), fill=red, width=3)
        draw.rectangle((x0 + 145, y0 + 10, x0 + 183, y0 + 18), fill=navy)
        draw.rectangle((x0 + 145, y0 + 21, x0 + 173, y0 + 29), fill=red)
    elif number == 5:
        draw.rectangle((x0 + 10, y0 + 5, x0 + 53, ground), fill=burgundy)
        draw.rectangle((x0 + 18, y0 + 14, x0 + 27, y0 + 23), fill=cream)
        draw.rectangle((x0 + 68, y0 + 12, x0 + 112, y0 + 18), fill=navy)
        draw.ellipse((x0 + 75, y0 + 7, x0 + 92, y0 + 24), fill="#c58f6a")
        draw.ellipse((x0 + 98, y0 + 7, x0 + 115, y0 + 24), fill="#a87354")
        draw.line((x0 + 87, y0 + 19, x0 + 103, y0 + 10), fill=burgundy, width=3)
        draw.line((x0 + 103, y0 + 10, x0 + 113, y0 + 18), fill=burgundy, width=3)
        draw.arc((x0 + 135, y0 + 5, x0 + 185, y0 + 31), 180, 360, fill=gold, width=3)
    elif number == 6:
        draw.rectangle((x0 + 9, ground - 14, x0 + 52, ground), fill=burgundy)
        draw.polygon([(x0 + 6, ground - 14), (x0 + 31, ground - 30), (x0 + 56, ground - 14)], fill=gold)
        draw.rectangle((x0 + 73, y0 + 7, x0 + 154, y0 + 12), fill=navy)
        draw.polygon([(x0 + 110, y0 + 4), (x0 + 124, y0 + 16), (x0 + 97, y0 + 16)], fill=red)
        draw.line((x0 + 112, y0 + 12, x0 + 96, y0 + 26), fill=navy, width=2)
        draw.line((x0 + 112, y0 + 12, x0 + 129, y0 + 27), fill=navy, width=2)
        draw.ellipse((x0 + 159, y0 + 6, x0 + 166, y0 + 13), fill=red)
        draw.ellipse((x0 + 176, y0 + 14, x0 + 183, y0 + 21), fill=red)
    elif number == 7:
        draw.line((x0 + 14, y0 + 24, x0 + 85, y0 + 9), fill=navy, width=2)
        draw.line((x0 + 60, y0 + 5, x0 + 60, y0 + 28), fill=navy, width=2)
        draw.ellipse((x0 + 46, y0 + 12, x0 + 74, y0 + 21), fill=burgundy)
        draw.line((x0 + 60, y0 + 17, x0 + 49, y0 + 28), fill=navy, width=2)
        draw.line((x0 + 60, y0 + 17, x0 + 71, y0 + 28), fill=navy, width=2)
        draw.arc((x0 + 104, y0 + 2, x0 + 178, y0 + 35), 195, 345, fill=red, width=3)
        draw.line((x0 + 141, y0 + 18, x0 + 184, y0 + 18), fill=red, width=2)
    elif number == 8:
        draw.rectangle((x0, y0 + 8, x1, y0 + 17), fill=sea)
        draw.polygon([(x0 + 21, ground), (x0 + 75, ground - 22), (x0 + 135, ground)], fill="#d4be91")
        draw.rectangle((x0 + 95, y0 + 9, x0 + 160, y0 + 15), fill=red)
        draw.ellipse((x0 + 112, y0 + 4, x0 + 120, y0 + 12), fill=gold)
        draw.arc((x0 + 85, y0 - 5, x0 + 165, y0 + 29), 190, 350, fill=navy, width=2)
    elif number == 9:
        draw.rectangle((x0 + 12, y0 + 4, x0 + 65, ground), fill=red)
        draw.line((x0 + 38, y0 + 10, x0 + 38, y0 + 28), fill=cream, width=4)
        draw.line((x0 + 27, y0 + 19, x0 + 49, y0 + 19), fill=cream, width=4)
        draw.ellipse((x0 + 96, y0 + 6, x0 + 127, y0 + 35), fill=cream, outline=navy, width=2)
        draw.line((x0 + 102, y0 + 15, x0 + 119, y0 + 25), fill=gold, width=3)
        draw.line((x0 + 119, y0 + 15, x0 + 102, y0 + 25), fill=gold, width=3)
    elif number == 10:
        for offset, height in ((12, 14), (36, 25), (67, 18), (96, 32), (132, 21)):
            draw.rectangle((x0 + offset, ground - height, x0 + offset + 22, ground), fill=navy)
        draw.line((x0 + 27, y0 + 4, x0 + 51, ground - 4), fill=red, width=2)
        draw.line((x0 + 51, ground - 4, x0 + 67, y0 + 13), fill=red, width=2)
        draw.line((x0 + 67, y0 + 13, x0 + 91, y0 + 2), fill=red, width=2)
    elif number == 11:
        draw.rectangle((x0, y0 + 10, x1, y0 + 17), fill=burgundy)
        draw.ellipse((x0 + 62, y0 + 8, x0 + 145, ground + 7), fill=red)
        draw.polygon([(x0 + 80, ground), (x0 + 98, y0 + 5), (x0 + 127, y0 + 5), (x0 + 145, ground)], fill=red)
        draw.ellipse((x0 + 79, ground - 3, x0 + 94, ground + 12), fill=navy)
        draw.ellipse((x0 + 126, ground - 3, x0 + 141, ground + 12), fill=navy)
        draw.line((x0 + 8, ground - 1, x0 + 47, ground - 1), fill=gold, width=2)
    elif number == 12:
        for row in range(3):
            for col in range(5):
                color = cream if (row + col) % 2 else navy
                draw.rectangle((x0 + 22 + col * 16, y0 + 2 + row * 10, x0 + 37 + col * 16, y0 + 11 + row * 10), fill=color)
        draw.ellipse((x0 + 133, y0 + 6, x0 + 153, y0 + 28), fill=burgundy)
        draw.polygon([(x0 + 162, y0 + 28), (x0 + 172, y0 + 8), (x0 + 182, y0 + 28)], fill=gold)
    elif number == 13:
        draw.rectangle((x0 + 12, y0 + 5, x0 + 72, ground), fill=navy)
        draw.polygon([(x0 + 7, y0 + 5), (x0 + 42, y0 - 3), (x0 + 77, y0 + 5)], fill=gold)
        for offset in (23, 38, 53):
            draw.rectangle((x0 + offset, y0 + 14, x0 + offset + 6, ground), fill=cream)
        draw.ellipse((x0 + 116, y0 + 8, x0 + 155, y0 + 31), fill=red)
        draw.line((x0 + 135, y0 + 10, x0 + 135, y0 + 29), fill=cream, width=2)
    elif number == 14:
        draw.ellipse((x0 + 29, y0 + 5, x0 + 66, y0 + 27), fill=gold)
        draw.ellipse((x0 + 119, y0 + 8, x0 + 156, y0 + 30), fill=red)
        draw.line((x0 + 49, y0 + 12, x0 + 101, y0 + 28), fill=navy, width=2)
        draw.line((x0 + 136, y0 + 14, x0 + 90, y0 + 3), fill=navy, width=2)
        draw.arc((x0 + 70, y0 + 1, x0 + 119, y0 + 31), 90, 270, fill=navy, width=2)


def draw_lead_scene(image: Image.Image, box: tuple[int, int, int, int], number: int) -> None:
    draw_scene(image, box, number)
    x0, y0, x1, y1 = box
    draw = ImageDraw.Draw(image)
    if number == 1:
        chart_x = x1 - 110
        chart_y = y0 + 3
        draw.text((chart_x, chart_y), "SEAT BAR", font=font(SANS_CONDENSED_BOLD, 6), fill=NAVY)
        labels = [("PP", 0.74, BURGUNDY), ("PSOE", 0.67, NAVY), ("Vox", 0.26, RED)]
        for index, (label, fraction, fill) in enumerate(labels):
            y = chart_y + 8 + index * 6
            draw.text((chart_x, y), label, font=font(SANS_CONDENSED_BOLD, 5), fill=INK)
            draw.rectangle((chart_x + 22, y + 1, x1 - 10, y + 5), fill="#d3cbbb")
            draw.rectangle((chart_x + 22, y + 1, chart_x + 22 + int(78 * fraction), y + 5), fill=fill)
        draw.line((x1 - 35, chart_y + 7, x1 - 35, y1 - 3), fill=GOLD, width=1)
        draw.text((x1 - 33, y1 - 10), "176", font=font(SANS_CONDENSED_BOLD, 5), fill=GOLD)


def draw_chip_bar(image: Image.Image, y: int, items: Sequence[tuple[str, int]], palette: Sequence[str], label_size: int) -> None:
    draw = ImageDraw.Draw(image)
    available = WIDTH - 2 * MARGIN
    typeface = font(SANS_CONDENSED_BOLD, label_size)
    natural = [text_width(draw, f"{label} {count}", typeface) + 14 for label, count in items]
    gap = 3
    total = sum(natural) + gap * (len(items) - 1)
    if total > available:
        ratio = (available - gap * (len(items) - 1)) / max(1, sum(natural))
        widths = [max(28, int(width * ratio)) for width in natural]
    else:
        widths = natural
    x = MARGIN
    for index, ((label, count), width) in enumerate(zip(items, widths)):
        color = palette[index % len(palette)]
        draw.rounded_rectangle((x, y, x + width, y + 19), radius=3, fill=color, outline="#c3b9a7")
        fit_text(image, (x + width // 2, y + 10), f"{label} {count}", typeface, NAVY, max(12, width - 5), anchor="mm")
        x += width + gap


def draw_numbers_strip(image: Image.Image, y: int) -> None:
    draw = ImageDraw.Draw(image)
    items = [
        ("129–134", "PP seats, Spain exit poll"),
        ("1,017", "drones Russia claims it downed"),
        ("2M+", "barrels on the mined supertanker"),
        ("49", "killed in Myanmar strikes"),
        ("54.3%", "Swiss yes on arms exports"),
        ("31.5s", "Antonelli's winning margin in Qatar"),
    ]
    gap = 5
    width = (WIDTH - 2 * MARGIN - gap * (len(items) - 1)) // len(items)
    for index, (value, label) in enumerate(items):
        x = MARGIN + index * (width + gap)
        fill = [PALE_RED, PALE_BLUE, PALE_GOLD, PALE_RED, PALE_GREEN, PALE_GOLD][index]
        draw.rounded_rectangle((x, y, x + width, y + 43), radius=3, fill=fill, outline="#c7beaf")
        draw.text((x + 8, y + 3), value, font=font(SERIF_BOLD, 17), fill=BURGUNDY)
        draw_wrapped(image, (x + 8, y + 23), label, font(SANS_CONDENSED, 8), NAVY, width - 15, 8, 2)


def draw_utc_strip(image: Image.Image, y: int) -> None:
    draw = ImageDraw.Draw(image)
    draw.rectangle((MARGIN, y, WIDTH - MARGIN, y + 22), fill="#e9e2d6")
    draw.text((MARGIN + 8, y + 5), "SUNDAY IN UTC", font=font(SANS_CONDENSED_BOLD, 9), fill=BURGUNDY)
    timeline = "00:30 Taiwan final count in  ·  08:00 Spain's polls open  ·  14:00 Davis Cup final begins  ·  15:47 Cygnus lifts off  ·  17:30 Antonelli wins Qatar GP  ·  19:00 Spain's polls close"
    fit_text(image, (MARGIN + 124, y + 6), timeline, font(SANS_CONDENSED, 8), NAVY, WIDTH - MARGIN * 2 - 132)


def draw_lead_card(image: Image.Image, story: dict, box: tuple[int, int, int, int]) -> None:
    draw = ImageDraw.Draw(image)
    x0, y0, x1, y1 = box
    draw.rounded_rectangle(box, radius=4, fill="#fbf8f0", outline="#9e9585", width=1)
    draw_lead_scene(image, (x0 + 1, y0 + 1, x1 - 1, y0 + 33), story["number"])
    meta_y = y0 + 39
    tag_width = 48 if story["status"] != "CONFIRMED" else 55
    pill(image, (x1 - tag_width - 7, meta_y - 2, x1 - 7, meta_y + 11), story["status"], status_color(story["status"]), size=6)
    draw.text((x0 + 8, meta_y), f"{story['number']} · {story['region']} · {story['field'].upper()}", font=font(SANS_CONDENSED_BOLD, 7), fill=MUTED)
    headline_font = font(SERIF_BOLD, 15)
    lines = balanced_lines(draw, story["headline"], headline_font, x1 - x0 - 16, 2)
    headline_y = y0 + 54
    for index, line in enumerate(lines):
        fit_text(image, (x0 + 8, headline_y + index * 16), line, headline_font, NAVY, x1 - x0 - 16)
    deck_y = y0 + 87
    draw_wrapped(image, (x0 + 8, deck_y), story["deck"], font(SANS_CONDENSED, 8), INK, x1 - x0 - 16, 9, 3)
    why = {
        1: "A PP–Vox win puts the far right in government for the first time since Franco.",
        2: "The Gulf's oil route is shut by war; every hull is a rumour until it is named.",
        3: "The 'nuclear-free homeland' policy ends; the DPP's best local night in a decade.",
    }[story["number"]]
    draw.text((x0 + 8, y1 - 28), "WHY IT MATTERS", font=font(SANS_CONDENSED_BOLD, 6), fill=GOLD)
    fit_text(image, (x0 + 8, y1 - 20), why, font(SANS_CONDENSED_BOLD, 7), BURGUNDY, x1 - x0 - 16)
    fit_text(image, (x0 + 8, y1 - 8), story["source"], font(SANS_CONDENSED_BOLD, 6), MUTED, x1 - x0 - 16)


def draw_story_card(image: Image.Image, story: dict, box: tuple[int, int, int, int]) -> None:
    draw = ImageDraw.Draw(image)
    x0, y0, x1, y1 = box
    draw.rounded_rectangle(box, radius=3, fill="#fbf8f0", outline="#b6ad9d")
    draw_scene(image, (x0 + 1, y0 + 1, x1 - 1, y0 + 20), story["number"])
    meta_y = y0 + 23
    tag_width = 44 if story["status"] != "CONFIRMED" else 50
    pill(image, (x1 - tag_width - 5, meta_y - 2, x1 - 5, meta_y + 9), story["status"], status_color(story["status"]), size=5)
    fit_text(image, (x0 + 6, meta_y), f"{story['number']} · {story['region']} · {story['field'].upper()}", font(SANS_CONDENSED_BOLD, 6), MUTED, x1 - x0 - tag_width - 14)
    headline_font = font(SERIF_BOLD, 11)
    headline_lines = balanced_lines(draw, story["headline"], headline_font, x1 - x0 - 12, 2)
    for index, line in enumerate(headline_lines):
        fit_text(image, (x0 + 6, y0 + 34 + index * 11), line, headline_font, NAVY, x1 - x0 - 12)
    deck_y = y0 + 56
    draw_wrapped(image, (x0 + 6, deck_y), story["deck"], font(SANS_CONDENSED, 7), INK, x1 - x0 - 12, 8, 2)
    fit_text(image, (x0 + 6, y1 - 9), story["source"], font(SANS_CONDENSED_BOLD, 6), BURGUNDY, x1 - x0 - 12)


def point_in_polygon(x: float, y: float, polygon: Sequence[tuple[float, float]]) -> bool:
    inside = False
    previous = polygon[-1]
    for current in polygon:
        x1, y1 = current
        x2, y2 = previous
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-9) + x1:
            inside = not inside
        previous = current
    return inside


def map_xy(lon: float, lat: float, box: tuple[int, int, int, int]) -> tuple[int, int]:
    x0, y0, x1, y1 = box
    x = x0 + int((lon + 180) / 360 * (x1 - x0))
    y = y0 + int((75 - lat) / 140 * (y1 - y0))
    return x, y


def draw_world_map(image: Image.Image, box: tuple[int, int, int, int]) -> None:
    draw = ImageDraw.Draw(image)
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill="#e8ece8", outline="#b8c0bd")
    polygons = [
        [(-168, 72), (-145, 72), (-128, 57), (-105, 48), (-89, 28), (-80, 10), (-104, 14), (-120, 30), (-145, 42), (-168, 55)],
        [(-81, 12), (-58, 8), (-50, -10), (-62, -28), (-72, -55), (-82, -42), (-76, -15)],
        [(-11, 37), (5, 58), (35, 70), (75, 65), (120, 55), (150, 48), (175, 26), (150, 8), (117, 5), (96, 20), (70, 8), (42, 13), (30, 35), (12, 35)],
        [(-18, 35), (10, 37), (32, 21), (42, -8), (28, -35), (10, -35), (-2, -6), (-16, 9)],
        [(112, -10), (155, -10), (153, -37), (120, -40)],
        [(-53, 60), (-32, 67), (-19, 76), (-42, 82), (-61, 75)],
    ]
    for lon in range(-180, 181, 6):
        for lat in range(-55, 81, 6):
            if any(point_in_polygon(lon, lat, polygon) for polygon in polygons):
                px, py = map_xy(lon, lat, box)
                draw.ellipse((px - 1, py - 1, px + 1, py + 1), fill=SEA)
    draw.text((x0 + 8, y0 + 6), "WORLD DATELINES", font=font(SANS_CONDENSED_BOLD, 7), fill=NAVY)
    pin_locations = [
        (1, "Madrid", -3.7, 40.4), (2, "Hormuz", 56.3, 26.6), (3, "Taipei", 121.5, 25.0), (4, "Melbourne", 144.9, -37.8),
        (5, "Jerusalem", 35.2, 31.8), (6, "Myanmar", 96.0, 20.0), (7, "Moscow", 37.6, 55.8), (8, "Riyadh", 46.7, 24.7),
        (9, "Bern", 7.4, 46.9), (10, "Los Angeles", -118.2, 34.0), (11, "Lusail", 51.5, 25.4), (12, "Geneva", 6.1, 46.2),
        (13, "Baghdad", 44.4, 33.3), (14, "Bologna", 11.3, 44.5),
    ]
    for number, _, lon, lat in pin_locations:
        px, py = map_xy(lon, lat, box)
        draw.ellipse((px - 5, py - 5, px + 5, py + 5), fill=RED, outline=PAPER)
        centered(draw, (px - 5, py - 5, px + 5, py + 5), str(number), font(SANS_CONDENSED_BOLD, 6), PAPER)


def draw_datelines(image: Image.Image, y: int) -> None:
    draw = ImageDraw.Draw(image)
    draw.text((MARGIN, y), "WHERE IT HAPPENED", font=font(SERIF_BOLD, 17), fill=BURGUNDY)
    draw.text((MARGIN + 205, y + 5), "ALSO ON SUNDAY 29 NOVEMBER", font=font(SANS_CONDENSED_BOLD, 8), fill=GOLD)
    rule(draw, y + 22, MARGIN, 587, fill="#b9b1a2")
    list_stories = STORIES[14:]
    left_x = MARGIN
    right_x = 302
    line_y = y + 29
    line_gap = 10
    list_width = 278
    for index, story in enumerate(list_stories):
        column = 0 if index < 15 else 1
        row = index if index < 15 else index - 15
        x = left_x if column == 0 else right_x
        current_y = line_y + row * line_gap
        draw.rectangle((x, current_y + 3, x + 4, current_y + 7), fill=status_color(story["status"]))
        display_region = "AMERICAS" if story["number"] == 18 else story["region"]
        text = f"{story['number']} {display_region} — {story['headline']}. ({story['source']})"
        fit_text(image, (x + 7, current_y), text, font(SANS_CONDENSED, 7), INK, list_width - 8)
    draw.text((599, y + 5), "NUMBERED DATELINES", font=font(SANS_CONDENSED_BOLD, 8), fill=GOLD)
    draw_world_map(image, (599, y + 25, 1008, y + 105))
    legend = ["1 Madrid", "2 Hormuz", "3 Taipei", "4 Melbourne", "5 Jerusalem", "6 Myanmar", "7 Moscow", "8 Riyadh", "9 Bern", "10 Los Angeles", "11 Lusail", "12 Geneva", "13 Baghdad", "14 Bologna"]
    for index, item in enumerate(legend):
        col = 0 if index < 7 else 1
        row = index if index < 7 else index - 7
        x = 604 + col * 198
        fit_text(image, (x, y + 110 + row * 9), item, font(SANS_CONDENSED_BOLD, 7), NAVY, 190)


def draw_date_check(image: Image.Image, y: int) -> None:
    draw = ImageDraw.Draw(image)
    box = (MARGIN, y, WIDTH - MARGIN, HEIGHT - MARGIN)
    draw.rounded_rectangle(box, radius=4, fill="#efe7d7", outline=BURGUNDY, width=1)
    draw.text((MARGIN + 9, y + 6), "DATE CHECK", font=font(SERIF_BOLD, 14), fill=BURGUNDY)
    status_line = "CONFIRMED: official count or several outlets  ·  OFFICIAL: an authority's word  ·  REPORTED: one outlet or witnesses  ·  CLAIM: one side's word"
    fit_text(image, (MARGIN + 112, y + 9), status_line, font(SANS_CONDENSED, 8), NAVY, WIDTH - MARGIN * 2 - 124)
    date_line = "Every story happened, or was first reported, on Sunday 29 November 2026 (UTC), or was confirmed overnight into Sunday."
    fit_text(image, (MARGIN + 9, y + 28), date_line, font(SANS_CONDENSED, 8), INK, WIDTH - MARGIN * 2 - 18)
    left_out = "Left out as other days' news: the Uganda Ebola trial (Fri 27) · the US Air Force cloud breach (Fri 27) · Kenya's Mackenzie cult verdict (Fri 27) · the Magway school strike (Thu 26) · the Duterte trial, which opens Mon 30 Nov · Spain's final count, which runs 4–7 Dec (figures here are the RTVE exit poll)."
    fit_text(image, (MARGIN + 9, y + 43), left_out, font(SANS_CONDENSED, 7), INK, WIDTH - MARGIN * 2 - 18)
    final_line = "The Davis Cup doubles decider was still to come at press time.  Sources: Reuters, AP, AFP, BBC, The Guardian, ChessBase, Formula 1."
    fit_text(image, (MARGIN + 9, y + 60), final_line, font(SANS_CONDENSED_BOLD, 7), BURGUNDY, WIDTH - MARGIN * 2 - 18)


def render() -> Path:
    validate_story_table()
    image = Image.new("RGBA", (WIDTH, HEIGHT), PAPER)
    draw = ImageDraw.Draw(image)

    draw.text((MARGIN, 17), "THE WORLD IN ONE DAY · ALL THE NEWS OF ONE DAY ON ONE PAGE", font=font(SANS_CONDENSED_BOLD, 8), fill=NAVY)
    fit_text(image, (WIDTH - MARGIN, 17), "No. 2026-333", font(SANS_CONDENSED_BOLD, 8), BURGUNDY, 100, anchor="ra")
    rule(draw, 38)
    centered(draw, (MARGIN, 40, WIDTH - MARGIN, 94), "THE SUNDAY WORLD", font(SERIF_BLACK, 54), BURGUNDY)
    draw.rounded_rectangle((MARGIN, 99, WIDTH - MARGIN, 128), radius=3, fill=BURGUNDY)
    centered(draw, (MARGIN, 99, WIDTH - MARGIN, 128), "SUNDAY, 29 NOVEMBER 2026 — 44 STORIES · 10 REGIONS · ONE PAGE", font(SANS_CONDENSED_BOLD, 12), PAPER)

    region_counts = Counter(story["region"] for story in STORIES)
    field_counts = Counter(story["field"] for story in STORIES)
    assert sum(region_counts.values()) == 44
    assert sum(field_counts.values()) == 44
    region_items = [(region, region_counts[region]) for region in REGION_ORDER]
    field_items = [(field, field_counts[field]) for field in FIELD_ORDER]
    draw_chip_bar(image, 134, region_items, ["#e4d1c2", "#d7e0e4", "#e8ddb7", "#d8dfd0"], 8)
    draw_chip_bar(image, 156, field_items, ["#eadcc8", "#dbe3e3", "#e8d4d0", "#e5e0c6"], 7)
    draw_numbers_strip(image, 182)
    draw_utc_strip(image, 230)

    lead_y = 260
    gap = 8
    lead_width = (WIDTH - 2 * MARGIN - gap * 2) // 3
    for index, story in enumerate(STORIES[:3]):
        x0 = MARGIN + index * (lead_width + gap)
        x1 = WIDTH - MARGIN if index == 2 else x0 + lead_width
        draw_lead_card(image, story, (x0, lead_y, x1, 439))

    card_y = 446
    card_gap = 5
    card_width = (WIDTH - 2 * MARGIN - card_gap * 3) // 4
    card_height = 83
    illustrated_rows = [STORIES[3:7], STORIES[7:11], STORIES[11:14]]
    for row, row_stories in enumerate(illustrated_rows):
        for column, story in enumerate(row_stories):
            x0 = MARGIN + column * (card_width + card_gap)
            x1 = WIDTH - MARGIN if column == 3 else x0 + card_width
            y0 = card_y + row * (card_height + card_gap)
            draw_story_card(image, story, (x0, y0, x1, y0 + card_height))

    draw_datelines(image, 716)
    draw_date_check(image, 908)

    rgb = image.convert("RGB")
    output = ROOT / "entry.png"
    rgb.save(output, format="PNG", compress_level=9, optimize=False)
    if output.stat().st_size > 1048576:
        rgb.save(output, format="JPEG", quality=82, optimize=False, progressive=False, subsampling=0)
    assert output.stat().st_size <= 1048576
    return output


if __name__ == "__main__":
    path = render()
    with Image.open(path) as rendered:
        print(f"wrote {path.name}: {rendered.width}x{rendered.height}, {path.stat().st_size} bytes, {rendered.format}")
