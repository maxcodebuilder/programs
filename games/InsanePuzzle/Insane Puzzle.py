import pygame
import json
import math
import random
import time
from dataclasses import dataclass, asdict
from pathlib import Path

pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 1440, 900
FPS = 60
TARGET_COOKIES = 999_999_999_999_999
SAVE_PATH = Path(__name__).resolve().with_name("cookie_save.json")

# ----------------------------- Visual system -----------------------------

COLORS = {
    "cream": (250, 246, 232), "panel": (31, 28, 37), "panel2": (43, 39, 51),
    "panel3": (58, 53, 68), "ink": (38, 32, 27), "gold": (255, 194, 92),
    "gold2": (255, 231, 170), "orange": (225, 137, 63), "brown": (102, 61, 34),
    "chip": (70, 43, 29), "green": (91, 196, 135), "red": (237, 104, 104),
    "blue": (108, 176, 226), "purple": (183, 133, 218), "white": (255, 255, 255),
}

screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
pygame.display.set_caption("Ultimate Cookie Empire")
clock = pygame.time.Clock()

font_small = pygame.font.SysFont("arial", 18)
font_regular = pygame.font.SysFont("arial", 22)
font_medium = pygame.font.SysFont("arial", 28, bold=True)
font_large = pygame.font.SysFont("arial", 44, bold=True)
font_huge = pygame.font.SysFont("arial", 74, bold=True)

# ----------------------------- Numbers and saves -----------------------------

SUFFIXES = [
    "", "K", "M", "B", "T", "Qa", "Qi", "Sx", "Sp", "Oc", "No", "Dc",
]


def format_number(value):
    value = max(0, float(value))
    if value < 1000:
        if value >= 100:
            return f"{value:,.0f}"
        if value >= 10:
            return f"{value:,.1f}".rstrip("0").rstrip(".")
        return f"{value:,.2f}".rstrip("0").rstrip(".")
    exp = int(min(11, max(0, math.log10(value) // 3)))
    scaled = value / (1000 ** exp)
    if scaled >= 100:
        text = f"{scaled:.0f}"
    elif scaled >= 10:
        text = f"{scaled:.1f}".rstrip("0").rstrip(".")
    else:
        text = f"{scaled:.2f}".rstrip("0").rstrip(".")
    return f"{text}{SUFFIXES[exp]}"


def clamp(value, low, high):
    return max(low, min(high, value))


@dataclass
class Building:
    id: str
    name: str
    description: str
    base_cost: float
    base_cps: float
    count: int = 0
    owned_expansion: int = 0


@dataclass
class Upgrade:
    id: str
    name: str
    description: str
    cost: float
    owned: bool = False
    building_id: str = ""
    multiplier: float = 1.0
    required_count: int = 0
    required_baked: float = 0.0


BUILDING_DATA = [
    ("cursor", "Cursor", "Clicks the cookie for you.", 15, 0.1),
    ("grandma", "Grandma", "A kindly baker with secret recipes.", 100, 1),
    ("farm", "Cookie Farm", "Grows fresh cookie crops.", 1100, 8),
    ("mine", "Sugar Mine", "Excavates sugar and chocolate veins.", 12_000, 47),
    ("factory", "Cookie Factory", "Mass-produces cookies around the clock.", 130_000, 260),
    ("bank", "Cookie Bank", "Creates interest-bearing cookie accounts.", 1_400_000, 1_400),
    ("temple", "Cookie Temple", "Channels ancient baking rituals.", 20_000_000, 7_800),
    ("wizard", "Wizard Tower", "Summons enchanted pastries.", 330_000_000, 44_000),
    ("shipment", "Cookie Shipment", "Imports cookies from distant planets.", 5_100_000_000, 260_000),
    ("alchemy", "Alchemy Lab", "Transmutes ordinary matter into cookies.", 75_000_000_000, 1_600_000),
    ("portal", "Portal", "Opens dimensions filled with cookies.", 1_000_000_000_000, 10_000_000),
    ("time", "Time Machine", "Harvests cookies from yesterday and tomorrow.", 14_000_000_000_000, 65_000_000),
]

buildings = [Building(*item) for item in BUILDING_DATA]

UPGRADE_ITEMS = [
    ("reinforced_finger", "Reinforced index finger", "The mouse and cursors are twice as efficient.", 100, False, "cursor", 2.0, 1, 0),
    ("carpal_tunnel", "Carpal tunnel prevention cream", "The mouse and cursors are twice as efficient.", 500, False, "cursor", 2.0, 1, 0),
    ("ambidextrous", "Ambidextrous", "The mouse and cursors are twice as efficient.", 10_000, False, "cursor", 2.0, 10, 0),
    ("thousand_fingers", "Thousand fingers", "The mouse and cursors are five times as efficient.", 100_000, False, "cursor", 5.0, 25, 0),
    ("million_fingers", "Million fingers", "The mouse and cursors are five times as efficient.", 10_000_000, False, "cursor", 5.0, 50, 0),
    ("billion_fingers", "Billion fingers", "The mouse and cursors are five times as efficient.", 100_000_000, False, "cursor", 5.0, 100, 0),
    ("trillion_fingers", "Trillion fingers", "The mouse and cursors are five times as efficient.", 10_000_000_000, False, "cursor", 5.0, 150, 0),
]

# Real Cookie Clicker-style building tiers: each upgrade appears after owning the listed number.
for building_index, building in enumerate(buildings):
    tier_thresholds = [(1, "for 1", 2.0), (5, "for 5", 2.0), (25, "for 25", 2.0),
                       (50, "for 50", 2.0), (100, "for 100", 2.0),
                       (150, "for 150", 2.0), (200, "for 200", 2.0),
                       (250, "for 250", 2.0)]
    for level, (threshold, phrase, multiplier) in enumerate(tier_thresholds, start=1):
        uid = f"{building.id}_tier_{threshold}"
        name = f"{building.name} tier {level}: {threshold} owned"
        cost = building.base_cost * (threshold ** 2) * 10
        desc = f"{building.name}s are twice as efficient at {phrase} owned."
        UPGRADE_ITEMS.append((uid, name, desc, cost, False, building.id, multiplier, threshold, 0))

# Classic global upgrade milestones.
MILESTONE_UPGRADES = [
    ("plain_cookies", "Plain cookies", "Cookie production is twice as efficient.", 300, "", 2.0, 0, 0),
    ("sugar_crystals", "Sugar crystals", "Cookie production is twice as efficient.", 10_000, "", 2.0, 0, 1_000),
    ("milk_chocolate", "Milk chocolate chips", "Cookie production is twice as efficient.", 100_000, "", 2.0, 0, 10_000),
    ("white_chocolate", "White chocolate chips", "Cookie production is twice as efficient.", 1_000_000, "", 2.0, 0, 100_000),
    ("dark_chocolate", "Dark chocolate coating", "Cookie production is twice as efficient.", 10_000_000, "", 2.0, 0, 1_000_000),
    ("ruby_chocolate", "Ruby chocolate chips", "Cookie production is twice as efficient.", 100_000_000, "", 2.0, 0, 10_000_000),
    ("golden_dough", "Golden dough", "Cookie production is twice as efficient.", 1_000_000_000, "", 2.0, 0, 100_000_000),
]
for uid, name, desc, cost, bid, multiplier, required_count, required_baked in MILESTONE_UPGRADES:
    UPGRADE_ITEMS.append((uid, name, desc, cost, False, bid, multiplier, required_count, required_baked))

upgrades = [Upgrade(*item) for item in UPGRADE_ITEMS]

ACHIEVEMENT_DATA = [
    ("first_bite", "Wake and bake", "Bake 1 cookie.", lambda g: g.cookies_baked >= 1),
    ("hundred", "Making some dough", "Bake 100 cookies.", lambda g: g.cookies_baked >= 100),
    ("thousand", "So baked", "Bake 1,000 cookies.", lambda g: g.cookies_baked >= 1_000),
    ("ten_thousand", "Ripe for the picking", "Bake 10,000 cookies.", lambda g: g.cookies_baked >= 10_000),
    ("hundred_thousand", "Farming the land", "Bake 100,000 cookies.", lambda g: g.cookies_baked >= 100_000),
    ("million", "A firm foothold", "Bake 1 million cookies.", lambda g: g.cookies_baked >= 1_000_000),
    ("ten_million", "A masterpiece", "Bake 10 million cookies.", lambda g: g.cookies_baked >= 10_000_000),
    ("hundred_million", "I could do this forever", "Bake 100 million cookies.", lambda g: g.cookies_baked >= 100_000_000),
    ("billion", "The wheels of progress", "Bake 1 billion cookies.", lambda g: g.cookies_baked >= 1_000_000_000),
    ("ten_billion", "The unbridled force", "Bake 10 billion cookies.", lambda g: g.cookies_baked >= 10_000_000_000),
    ("hundred_billion", "The ultimate universe", "Bake 100 billion cookies.", lambda g: g.cookies_baked >= 100_000_000_000),
    ("trillion", "The end of the world", "Bake 1 trillion cookies.", lambda g: g.cookies_baked >= 1_000_000_000_000),
    ("ten_trillion", "Legacy", "Bake 10 trillion cookies.", lambda g: g.cookies_baked >= 10_000_000_000_000),
    ("hundred_trillion", "Small talk", "Bake 100 trillion cookies.", lambda g: g.cookies_baked >= 100_000_000_000_000),
    ("quadrillion", "And then she said", "Bake 1 quadrillion cookies.", lambda g: g.cookies_baked >= 1_000_000_000_000_000),
    ("million_held", "Casual baking", "Have 1 million cookies.", lambda g: g.cookies >= 1_000_000),
    ("billion_held", "Cookie enthusiast", "Have 1 billion cookies.", lambda g: g.cookies >= 1_000_000_000),
    ("trillion_held", "Cookie fanatic", "Have 1 trillion cookies.", lambda g: g.cookies >= 1_000_000_000_000),
    ("victory", "Neverclick", "Reach the target without buying a Cursor?", lambda g: g.win),
]

# Cookie Clicker-style building ownership achievements.
for index, building in enumerate(buildings):
    thresholds = [(1, "Bought a"), (10, "Bought 10"), (50, "Bought 50"), (100, "Bought 100"), (150, "Bought 150"), (200, "Bought 200"), (250, "Bought 250")]
    names = ["apprentice", "journeyman", "craftsman", "master", "legend", "titan", "god"]
    for tier, (threshold, prefix) in enumerate(thresholds):
        aid = f"{building.id}_{threshold}_owned"
        name = f"{building.name} {names[tier]}"
        description = f"{prefix} {building.name}s."
        ACHIEVEMENT_DATA.append((aid, name, description, lambda g, i=index, n=threshold: g.buildings[i].count >= n))

# Cookie Clicker-style cumulative ownership achievements.
for threshold in [1, 25, 100, 250, 500, 1000, 2000, 5000]:
    aid = f"owned_{threshold}"
    name = f"Builder {threshold}"
    description = f"Own {threshold} buildings."
    ACHIEVEMENT_DATA.append((aid, name, description, lambda g, n=threshold: sum(b.count for b in g.buildings) >= n))

# Production, click, golden cookie, and collection achievements.
CLICK_MILESTONES = [
    (1, "Just a lick"), (10, "Now that's a cookie"), (100, "Clicktastic"),
    (1000, "Clicker"), (10000, "Finger clickin' good"), (100000, "Clickageddon"),
    (1_000_000, "Clickasmic"),
]
for threshold, name in CLICK_MILESTONES:
    ACHIEVEMENT_DATA.append((f"click_{threshold}", name, f"Make {threshold:,} manual clicks.", lambda g, n=threshold: g.manual_clicks >= n))

CPS_MILESTONES = [
    (1, "The simplest of pleasures"), (10, "A crumb from the mountain"),
    (100, "The more the merrier"), (1000, "Production line"),
    (10000, "Industrial revolution"), (100000, "You know the drill"),
    (1_000_000, "Panic mode"), (10_000_000, "Productive frenzy"),
]
for threshold, name in CPS_MILESTONES:
    ACHIEVEMENT_DATA.append((f"cps_{threshold}", name, f"Reach {threshold:,} cookies per second.", lambda g, n=threshold: g.cookies_per_second() >= n))

GOLDEN_MILESTONES = [
    (1, "Lucky!"), (7, "It's a golden age"), (27, "A stroke of luck"),
    (77, "Seven-leaf clover"), (777, "A golden chance"),
]
for threshold, name in GOLDEN_MILESTONES:
    ACHIEVEMENT_DATA.append((f"golden_{threshold}", name, f"Collect {threshold} golden cookies.", lambda g, n=threshold: g.golden_collected >= n))


# ----------------------------- Particle and UI helpers -----------------------------


class Particle:
    def __init__(self, x, y, color, kind="crumble"):
        angle = random.uniform(0, math.tau)
        speed = random.uniform(25, 180)
        self.x = x
        self.y = y
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed - random.uniform(20, 100)
        self.color = color
        self.radius = random.uniform(2, 7)
        self.life = random.uniform(0.55, 1.4)
        self.age = 0
        self.kind = kind

    def update(self, dt):
        self.age += dt
        self.vy += 320 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, surface):
        alpha = clamp(1 - self.age / self.life, 0, 1)
        if alpha <= 0:
            return
        radius = max(1, int(self.radius * alpha))
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), radius)


class FloatingText:
    def __init__(self, x, y, text, color=(255, 255, 255), size=24):
        self.x = x
        self.y = y
        self.text = text
        self.color = color
        self.life = 1.15
        self.age = 0
        self.font = pygame.font.SysFont("arial", size, bold=True)

    def update(self, dt):
        self.age += dt
        self.y -= 70 * dt

    def draw(self, surface):
        if self.age >= self.life:
            return
        alpha = int(clamp(255 * (1 - self.age / self.life), 0, 255))
        surf = self.font.render(self.text, True, self.color)
        surf.set_alpha(alpha)
        surface.blit(surf, (self.x - surf.get_width() // 2, self.y))


class GoldenCookie:
    def __init__(self):
        self.reset()

    def reset(self):
        self.active = False
        self.timer = random.uniform(25, 55)
        self.x = 0
        self.y = 0
        self.age = 0

    def update(self, dt):
        if self.active:
            self.age += dt
            if self.age > 12:
                self.reset()
        else:
            self.timer -= dt
            if self.timer <= 0:
                self.active = True
                self.age = 0
                self.x = random.randint(370, 650)
                self.y = random.randint(130, 720)

    def rect(self):
        return pygame.Rect(self.x - 34, self.y - 34, 68, 68)

    def draw(self, surface):
        if not self.active:
            return
        pulse = 1 + math.sin(pygame.time.get_ticks() * 0.008) * 0.08
        pygame.draw.circle(surface, COLORS["gold"], (int(self.x), int(self.y)), int(30 * pulse))
        pygame.draw.circle(surface, COLORS["gold2"], (int(self.x), int(self.y)), int(20 * pulse), 4)
        for angle in range(0, 360, 45):
            rad = math.radians(angle)
            x = self.x + math.cos(rad) * 42
            y = self.y + math.sin(rad) * 42
            pygame.draw.circle(surface, COLORS["gold"], (int(x), int(y)), 5)


# ----------------------------- Main game state -----------------------------


class Game:
    def __init__(self):
        self.cookies = 0.0
        self.cookies_baked = 0.0
        self.manual_clicks = 0
        self.golden_collected = 0
        self.start_time = time.time()
        self.play_seconds = 0.0
        self.global_multiplier = 1.0
        self.cps_override = None
        self.buildings = buildings
        self.upgrades = upgrades
        self.achievement_state = {item[0]: False for item in ACHIEVEMENT_DATA}
        self.achievement_popup = None
        self.achievement_popup_time = 0
        self.particles = []
        self.floaters = []
        self.golden = GoldenCookie()
        self.auto_save_timer = 0
        self.win = False
        self.bakery_name = "Cookie Empire"
        self.hacks_enabled = False
        self.secret_bakery_names = {
            "saysopensesame",
            "345676543",
            "thefirstrefrigeratorwasinventedin",
            "prestigesucks",
        }
        self.log = ["Welcome to the Cookie Empire!"]

    def add_cookie(self, amount):
        self.cookies += amount
        self.cookies_baked += amount
        if not self.win and self.cookies_baked >= TARGET_COOKIES:
            self.win = True
            self.add_log("Congratulations — you conquered the cookie universe!")

    def add_log(self, message):
        self.log.insert(0, message)
        self.log = self.log[:5]

    def cookies_per_click(self):
        click = 1.0
        owned_cursors = self.buildings[0].count
        click += owned_cursors * 0.1
        for upgrade in self.upgrades:
            if upgrade.owned and upgrade.building_id == "cursor":
                click *= upgrade.multiplier
        return click * self.global_multiplier

    def cookies_per_second(self):
        if self.cps_override is not None:
            return float(self.cps_override)
        total = 0.0
        for building in self.buildings:
            count = building.count
            if count:
                production = count * building.base_cps
                for upgrade in self.upgrades:
                    if upgrade.owned and upgrade.building_id == building.id:
                        production *= upgrade.multiplier
                total += production
        for upgrade in self.upgrades:
            if upgrade.owned and upgrade.building_id == "":
                total *= upgrade.multiplier
        return total * self.global_multiplier

    def building_cost(self, building):
        return building.base_cost * (1.15 ** building.count)

    def is_building_unlocked(self, building):
        index = next((i for i, item in enumerate(self.buildings) if item.id == building.id), -1)
        if index == 0:
            return True
        if index < 0:
            return False
        return self.buildings[index - 1].count >= 1

    def is_upgrade_unlocked(self, upgrade):
        if upgrade.owned:
            return True

        if upgrade.required_baked and self.cookies_baked < upgrade.required_baked:
            return False

        if upgrade.required_count:
            if upgrade.building_id:
                building = next((item for item in self.buildings if item.id == upgrade.building_id), None)
                if building is None or building.count < upgrade.required_count:
                    return False

        cursor_upgrade_ids = [
            "reinforced_finger", "carpal_tunnel", "ambidextrous",
            "thousand_fingers", "million_fingers", "billion_fingers", "trillion_fingers",
        ]
        if upgrade.id in cursor_upgrade_ids:
            position = cursor_upgrade_ids.index(upgrade.id)
            if position > 0:
                previous = next((item for item in self.upgrades if item.id == cursor_upgrade_ids[position - 1]), None)
                if previous is None or not previous.owned:
                    return False

        if "_tier_" in upgrade.id:
            building_prefix, threshold_text = upgrade.id.rsplit("_tier_", 1)
            thresholds = [1, 5, 25, 50, 100, 150, 200, 250]
            current_threshold = int(threshold_text)
            position = thresholds.index(current_threshold)
            if position > 0:
                previous_id = f"{building_prefix}_tier_{thresholds[position - 1]}"
                previous = next((item for item in self.upgrades if item.id == previous_id), None)
                if previous is None or not previous.owned:
                    return False

        milestone_ids = [
            "plain_cookies", "sugar_crystals", "milk_chocolate", "white_chocolate",
            "dark_chocolate", "ruby_chocolate", "golden_dough",
        ]
        if upgrade.id in milestone_ids:
            position = milestone_ids.index(upgrade.id)
            if position > 0:
                previous = next((item for item in self.upgrades if item.id == milestone_ids[position - 1]), None)
                if previous is None or not previous.owned:
                    return False

        return True

    def buy_building(self, building):
        if not self.is_building_unlocked(building):
            return False
        cost = self.building_cost(building)
        if self.cookies >= cost:
            self.cookies -= cost
            building.count += 1
            if building.count == 1:
                index = next((i for i, item in enumerate(self.buildings) if item.id == building.id), -1)
                if 0 <= index < len(self.buildings) - 1:
                    next_building = self.buildings[index + 1]
                    self.add_log(f"Unlocked {next_building.name}!")
                else:
                    self.add_log(f"Purchased 1 {building.name}.")
            else:
                self.add_log(f"Purchased 1 {building.name}.")
            return True
        return False

    def buy_upgrade(self, upgrade):
        if upgrade.owned:
            return False
        if not self.is_upgrade_unlocked(upgrade):
            return False
        if self.cookies >= upgrade.cost:
            self.cookies -= upgrade.cost
            upgrade.owned = True
            self.add_log(f"Unlocked {upgrade.name}!")
            return True
        return False

    def update_achievements(self):
        now = pygame.time.get_ticks()
        for aid, name, description, condition in ACHIEVEMENT_DATA:
            if not self.achievement_state[aid] and condition(self):
                self.achievement_state[aid] = True
                self.achievement_popup = (name, description)
                self.achievement_popup_time = now

    def save(self):
        data = {
            "cookies": self.cookies,
            "cookies_baked": self.cookies_baked,
            "manual_clicks": self.manual_clicks,
            "golden_collected": self.golden_collected,
            "play_seconds": self.play_seconds,
            "bakery_name": self.bakery_name,
            "hacks_enabled": self.hacks_enabled,
            "buildings": [asdict(building) for building in self.buildings],
            "upgrades": [asdict(upgrade) for upgrade in self.upgrades],
            "achievement_state": self.achievement_state,
        }
        SAVE_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def load(self):
        if not SAVE_PATH.exists():
            return
        try:
            data = json.loads(SAVE_PATH.read_text(encoding="utf-8"))
            self.cookies = float(data.get("cookies", 0))
            self.cookies_baked = float(data.get("cookies_baked", 0))
            self.manual_clicks = int(data.get("manual_clicks", 0))
            self.golden_collected = int(data.get("golden_collected", 0))
            self.play_seconds = float(data.get("play_seconds", 0))
            self.bakery_name = str(data.get("bakery_name", "Cookie Empire"))[:24]
            self.hacks_enabled = self.bakery_name.lower() in self.secret_bakery_names
            building_data = data.get("buildings", [])
            for saved in building_data:
                for building in self.buildings:
                    if building.id == saved["id"]:
                        building.count = int(saved.get("count", 0))
                        break
            upgrade_data = data.get("upgrades", [])
            for saved in upgrade_data:
                for upgrade in self.upgrades:
                    if upgrade.id == saved["id"]:
                        upgrade.owned = bool(saved.get("owned", False))
                        break
            self.achievement_state.update(data.get("achievement_state", {}))
            self.add_log("Save loaded successfully.")
        except Exception as exc:
            self.add_log(f"Could not load save: {exc}")

    def reset_progress(self):
        self.cookies = 0.0
        self.cookies_baked = 0.0
        self.manual_clicks = 0
        self.golden_collected = 0
        self.play_seconds = 0.0
        self.global_multiplier = 1.0
        self.win = False
        for building in self.buildings:
            building.count = 0
            building.owned_expansion = 0
        for upgrade in self.upgrades:
            upgrade.owned = False
        self.achievement_state = {item[0]: False for item in ACHIEVEMENT_DATA}
        self.achievement_popup = None
        self.achievement_popup_time = 0
        self.log = ["Progress reset successfully."]
        self.save()

    def hack_add_cookies(self, amount):
        self.add_cookie(float(amount))
        self.add_log(f"Hack: added {format_number(amount)} cookies.")

    def hack_unlock_all_buildings(self):
        for building in self.buildings:
            building.count = max(building.count, 100)
        self.add_log("Hack: all buildings unlocked and set to 100.")

    def hack_unlock_all_upgrades(self):
        for upgrade in self.upgrades:
            upgrade.owned = True
        self.add_log("Hack: all upgrades unlocked.")

    def hack_unlock_all_achievements(self):
        for aid in self.achievement_state:
            self.achievement_state[aid] = True
        self.add_log("Hack: all achievements unlocked.")

    def hack_set_cookies_per_second(self, cps):
        # Adds enough Cursor/CPS-equivalent production by creating a temporary multiplier.
        current = self.cookies_per_second()
        if current <= 0:
            self.global_multiplier = float(cps)
        else:
            self.global_multiplier *= float(cps) / current
        self.add_log(f"Hack: production set to {format_number(cps)} CPS.")

    def hack_instant_win(self):
        self.add_cookie(TARGET_COOKIES)
        self.win = True
        self.add_log("Hack: victory reached.")

    def hack_rename_bakery(self, name):
        clean_name = " ".join(str(name).strip().split())
        if not clean_name:
            clean_name = "Cookie Empire"
        self.bakery_name = clean_name[:24]

        is_secret_name = self.bakery_name.lower() in self.secret_bakery_names
        self.hacks_enabled = is_secret_name

        if is_secret_name:
            self.add_log("Secret name accepted — Hacks enabled.")
        else:
            self.add_log(f"Bakery renamed to {self.bakery_name}. Hacks disabled.")
        self.save()


game = Game()
game.load()

# ----------------------------- Drawing -----------------------------


def rounded_rect(surface, rect, color, radius=16, border=0, border_color=(0, 0, 0)):
    pygame.draw.rect(surface, color, rect, border_radius=radius)
    if border:
        pygame.draw.rect(surface, border_color, rect, border, border_radius=radius)


def draw_text(surface, text, font, color, x, y, center=False):
    image = font.render(str(text), True, color)
    rect = image.get_rect()
    rect.topleft = (x, y)
    if center:
        rect.center = (x, y)
    surface.blit(image, rect)


def draw_cookie(surface, cx, cy, radius, rotation=0):
    cookie = pygame.Surface((radius * 2 + 20, radius * 2 + 20), pygame.SRCALPHA)
    c = radius + 10
    pygame.draw.circle(cookie, COLORS["gold"], (c, c), radius)
    pygame.draw.circle(cookie, (183, 112, 55), (c, c), radius, 5)

    random.seed(8437)
    for _ in range(46):
        angle = random.uniform(0, math.tau)
        dist = random.uniform(radius * 0.12, radius * 0.78)
        x = c + math.cos(angle) * dist
        y = c + math.sin(angle) * dist
        size = random.uniform(3, 9)
        pygame.draw.circle(cookie, COLORS["chip"], (int(x), int(y)), int(size))
        if random.random() < 0.22:
            pygame.draw.circle(cookie, (45, 28, 20), (int(x - size * 0.3), int(y - size * 0.3)), max(1, int(size * 0.25)))

    if rotation:
        cookie = pygame.transform.rotate(cookie, rotation)
    rect = cookie.get_rect(center=(cx, cy))
    surface.blit(cookie, rect)
    return rect


def cookie_click_rect():
    side = min(WIDTH // 3, 420)
    return pygame.Rect(WIDTH // 2 - side // 2, HEIGHT // 2 - side // 2, side, side)


shop_scroll = 0
upgrade_scroll = 0
achievement_scroll = 0
hacks_scroll = 0
selected_tab = "shop"
renaming_bakery = False
rename_buffer = ""
reset_confirm = False
restart_confirm = False
cookie_rotation = 0
running = True


def point_in_rect(pos, rect):
    return rect.collidepoint(pos)


def update_layout():
    global left_panel, cookie_zone, shop_panel, upgrade_panel, tab_rects
    left_panel = pygame.Rect(0, 0, int(WIDTH * 0.27), HEIGHT)
    cookie_zone = pygame.Rect(left_panel.width, 0, int(WIDTH * 0.43), HEIGHT)
    shop_panel = pygame.Rect(left_panel.width + cookie_zone.width, 0,
                             WIDTH - left_panel.width - cookie_zone.width, HEIGHT)
    upgrade_panel = pygame.Rect(left_panel.width + cookie_zone.width, 0,
                                WIDTH - left_panel.width - cookie_zone.width, HEIGHT)
    tab_rects = {
        "shop": pygame.Rect(shop_panel.left + 12, 18, 112, 42),
        "upgrade": pygame.Rect(shop_panel.left + 130, 18, 112, 42),
        "achievement": pygame.Rect(shop_panel.left + 248, 18, 112, 42),
    }
    if game.hacks_enabled:
        tab_rects["hacks"] = pygame.Rect(shop_panel.left + 366, 18, 112, 42)


update_layout()


def draw_background(surface):
    surface.fill(COLORS["cream"])
    for x in range(0, WIDTH, 44):
        pygame.draw.line(surface, (239, 232, 210), (x, 0), (x, HEIGHT), 1)
    pygame.draw.rect(surface, (246, 239, 218), left_panel)
    pygame.draw.rect(surface, (222, 205, 174), cookie_zone)
    pygame.draw.rect(surface, COLORS["panel"], shop_panel)


def draw_left_panel(surface):
    draw_text(surface, "ULTIMATE", font_medium, COLORS["brown"], left_panel.centerx, 24, True)
    draw_text(surface, game.bakery_name.upper(), font_large, COLORS["ink"], left_panel.centerx, 58, True)
    cookie_count = format_number(game.cookies)
    draw_text(surface, cookie_count, font_huge, COLORS["brown"], left_panel.centerx, 128, True)
    draw_text(surface, "cookies", font_medium, COLORS["ink"], left_panel.centerx, 178, True)
    draw_text(surface, f"{format_number(game.cookies_per_second())} per second", font_regular,
              COLORS["ink"], left_panel.centerx, 218, True)

    MILESTONE_COOKIES = 999_999_999_999
    milestone_progress = clamp(game.cookies_baked / MILESTONE_COOKIES, 0, 1)
    final_progress = clamp(game.cookies_baked / TARGET_COOKIES, 0, 1)

    bar = pygame.Rect(38, 254, left_panel.width - 76, 18)
    pygame.draw.rect(surface, (220, 210, 190), bar, border_radius=9)
    pygame.draw.rect(surface, COLORS["gold"],
                     (bar.x, bar.y, int(bar.width * milestone_progress), bar.height), border_radius=9)
    draw_text(surface, f"999 Billion milestone: {milestone_progress * 100:.6f}%",
              font_small, COLORS["ink"], left_panel.centerx, 280, True)
    draw_text(surface, f"Final target: {final_progress * 100:.6f}%",
              font_small, COLORS["brown"], left_panel.centerx, 303, True)

    stats = [
        ("Total baked", format_number(game.cookies_baked)),
        ("Per click", format_number(game.cookies_per_click())),
        ("Manual clicks", f"{game.manual_clicks:,}"),
        ("Golden cookies", str(game.golden_collected)),
        ("Achievements", f"{achievement_count()}/{len(ACHIEVEMENT_DATA)}"),
        ("Play time", f"{int(game.play_seconds // 3600):02}:{int((game.play_seconds % 3600) // 60):02}:{int(game.play_seconds % 60):02}"),
    ]
    y = 330
    for label, value in stats:
        rounded_rect(surface, pygame.Rect(34, y, left_panel.width - 68, 44), COLORS["cream"], 10)
        draw_text(surface, label, font_small, COLORS["ink"], 48, y + 12)
        draw_text(surface, value, font_regular, COLORS["brown"], left_panel.right - 48, y + 10, True)
        y += 54

    rename_button = pygame.Rect(34, 654, left_panel.width - 68, 38)
    rounded_rect(surface, rename_button, COLORS["gold"], 9)
    draw_text(surface, "RENAME BAKERY", font_small, COLORS["ink"], rename_button.centerx, rename_button.centery, True)

    restart_button = pygame.Rect(34, 698, left_panel.width - 68, 38)
    rounded_rect(surface, restart_button, COLORS["red"], 9)
    draw_text(surface, "RESET PROGRESS", font_small, COLORS["ink"], restart_button.centerx, restart_button.centery, True)


def draw_cookie_zone(surface):
    draw_text(surface, "THE GREAT OVEN", font_medium, COLORS["brown"], cookie_zone.centerx, 32, True)
    cx = cookie_zone.centerx
    cy = cookie_zone.centery - 20
    radius = int(min(cookie_zone.width, cookie_zone.height) * 0.28)

    pygame.draw.circle(surface, (255, 225, 160), (cx, cy), radius + 12, 3)
    draw_cookie(surface, cx, cy, radius, 0)

    game.golden.draw(surface)

    for particle in game.particles:
        particle.draw(surface)
    for floater in game.floaters:
        floater.draw(surface)


def draw_tabs(surface):
    for key, rect in tab_rects.items():
        if key == selected_tab:
            color = COLORS["brown"]
            text_color = COLORS["cream"]
        else:
            color = COLORS["panel2"]
            text_color = COLORS["ink"]
        rounded_rect(surface, rect, color, 9)
        draw_text(surface, key.upper(), font_regular, text_color, rect.centerx, rect.centery, True)


def draw_shop(surface):
    content_x = shop_panel.left + 18
    content_width = shop_panel.width - 36

    y = 78 - shop_scroll
    for building in game.buildings:
        row = pygame.Rect(content_x, y, content_width, 76)
        if row.height > 0:
            if row.collidepoint(pygame.mouse.get_pos()):
                color = COLORS["panel3"]
            else:
                color = COLORS["panel2"]
            rounded_rect(surface, row, color, 9)
            draw_text(surface, building.name, font_regular, COLORS["ink"], row.left + 8, row.top + 8)
            amount_text = f"{building.count} x {format_number(game.building_cost(building))} cookies"
            draw_text(surface, amount_text, font_regular, COLORS["brown"], row.right - 8, row.top + 8, True)
            desc_lines = wrap_text(building.description, font_small, content_width - 16)
            for i, line in enumerate(desc_lines):
                draw_text(surface, line, font_small, COLORS["ink"], row.left + 8, row.top + 40 + i * 20)
        y += 84

    scroll_bar_height = max(20, int(shop_panel.height * (shop_panel.height / max(1, y - 78))))
    scroll_bar = pygame.Rect(shop_panel.right - 12, 78 + int(shop_scroll / max(1, y - 78) * (shop_panel.height - scroll_bar_height)), 8, scroll_bar_height)
    rounded_rect(surface, scroll_bar, COLORS["gold"], 4)


def draw_upgrades(surface):
    content_x = shop_panel.left + 18
    content_width = shop_panel.width - 36

    y = 138 - upgrade_scroll
    visible_upgrades = [upgrade for upgrade in game.upgrades if game.is_upgrade_unlocked(upgrade)]
    for upgrade in visible_upgrades:
        row = pygame.Rect(content_x, y, content_width, 64)
        if row.height > 0:
            if row.collidepoint(pygame.mouse.get_pos()):
                color = COLORS["panel3"]
            else:
                color = COLORS["panel2"]
            rounded_rect(surface, row, color, 9)
            draw_text(surface, upgrade.name, font_regular, COLORS["ink"], row.left + 8, row.top + 8)
            draw_text(surface, f"{format_number(upgrade.cost)} cookies", font_regular, COLORS["brown"], row.right - 8, row.top + 8, True)
            desc_lines = wrap_text(upgrade.description, font_small, content_width - 16)
            for i, line in enumerate(desc_lines):
                draw_text(surface, line, font_small, COLORS["ink"], row.left + 8, row.top + 40 + i * 20)
        y += 72

    scroll_bar_height = max(20, int(shop_panel.height * (shop_panel.height / max(1, len(visible_upgrades) * 72 - shop_panel.height))))
    scroll_bar = pygame.Rect(shop_panel.right - 12, 138 + int(upgrade_scroll / max(1, len(visible_upgrades) * 72 - shop_panel.height) * (shop_panel.height - scroll_bar_height)), 8, scroll_bar_height)
    rounded_rect(surface, scroll_bar, COLORS["gold"], 4)


def draw_hacks(surface):
    content_x = shop_panel.left + 18
    content_width = shop_panel.width - 36

    exit_row = pygame.Rect(content_x, 78 - hacks_scroll, content_width, 46)
    rounded_rect(surface, exit_row, COLORS["gold"], 9)
    draw_text(surface, "EXIT HACKS / RETURN TO SHOP", font_regular, COLORS["ink"], exit_row.centerx, exit_row.centery, True)

    y = 132 - hacks_scroll
    for i, (label, desc) in enumerate([
        ("Add 1 million cookies", "Gives you 1,000,000 cookies."),
        ("Unlock all buildings", "Instantly unlocks all buildings."),
        ("Unlock all upgrades", "Instantly unlocks all upgrades."),
        ("Unlock all achievements", "Instantly unlocks all achievements."),
        ("Set CPS to 1 million", "Sets your cookies per second to 1,000,000."),
        ("Instant win", "Reach the victory condition immediately."),
        ("Reset progress", "Reset all buildings, upgrades, cookies, and achievements."),
    ], start=1):
        row = pygame.Rect(content_x, y, content_width, 64)
        if row.height > 0:
            if row.collidepoint(pygame.mouse.get_pos()):
                color = COLORS["panel3"]
            else:
                color = COLORS["panel2"]
            rounded_rect(surface, row, color, 9)
            draw_text(surface, label, font_regular, COLORS["ink"], row.left + 8, row.top + 8)
            draw_text(surface, desc, font_small, COLORS["ink"], row.left + 8, row.top + 36)
        y += 72


def draw_achievements(surface):
    content_x = shop_panel.left + 18
    content_width = shop_panel.width - 36

    y = 78 - achievement_scroll
    for aid, name, description, _ in ACHIEVEMENT_DATA:
        unlocked = game.achievement_state[aid]
        row = pygame.Rect(content_x, y, content_width, 64)
        if row.height > 0:
            if row.collidepoint(pygame.mouse.get_pos()):
                color = COLORS["panel3"]
            else:
                color = COLORS["panel2"]
            rounded_rect(surface, row, color, 9)
            draw_text(surface, name, font_regular, COLORS["ink"], row.left + 8, row.top + 8)
            if unlocked:
                draw_text(surface, "✓", font_regular, COLORS["green"], row.right - 8, row.top + 8, True)
            else:
                draw_text(surface, "Locked", font_regular, COLORS["red"], row.right - 8, row.top + 8, True)
            desc_lines = wrap_text(description, font_small, content_width - 16)
            for i, line in enumerate(desc_lines):
                draw_text(surface, line, font_small, COLORS["ink"], row.left + 8, row.top + 36 + i * 20)
        y += 72

    scroll_bar_height = max(20, int(shop_panel.height * (shop_panel.height / max(1, len(ACHIEVEMENT_DATA) * 72 - shop_panel.height))))
    scroll_bar = pygame.Rect(shop_panel.right - 12, 78 + int(achievement_scroll / max(1, len(ACHIEVEMENT_DATA) * 72 - shop_panel.height) * (shop_panel.height - scroll_bar_height)), 8, scroll_bar_height)
    rounded_rect(surface, scroll_bar, COLORS["gold"], 4)


def draw_log_and_achievement(surface):
    log_y = HEIGHT - 150
    for i, message in enumerate(game.log):
        draw_text(surface, message, font_small, COLORS["ink"], 20, log_y + i * 22)

    if game.achievement_popup:
        name, description = game.achievement_popup
        popup_rect = pygame.Rect(WIDTH // 2 - 250, HEIGHT // 2 - 100, 500, 200)
        rounded_rect(surface, popup_rect, COLORS["panel3"], 12)
        draw_text(surface, name, font_medium, COLORS["gold"], popup_rect.centerx, popup_rect.top + 24, True)
        desc_lines = wrap_text(description, font_regular, popup_rect.width - 40)
        for i, line in enumerate(desc_lines):
            draw_text(surface, line, font_regular, COLORS["cream"], popup_rect.centerx, popup_rect.top + 70 + i * 28, True)


def draw_win(surface):
    title = "YOU WIN!"
    text = "You have conquered the cookie universe."
    draw_text(surface, title, font_huge, COLORS["brown"], WIDTH // 2, HEIGHT // 2 - 50, True)
    draw_text(surface, text, font_regular, COLORS["ink"], WIDTH // 2, HEIGHT // 2 + 10, True)
    draw_text(surface, "Press R to restart", font_small, COLORS["ink"], WIDTH // 2, HEIGHT // 2 + 70, True)


def draw_hack_dialogs(surface):
    if renaming_bakery:
        box = pygame.Rect(WIDTH // 2 - 300, HEIGHT // 2 - 75, 600, 150)
        rounded_rect(surface, box, COLORS["panel"], 16, 3, COLORS["gold"])
        draw_text(surface, "Rename Bakery", font_medium, COLORS["gold2"], box.centerx, box.y + 24, True)
        input_box = pygame.Rect(box.x + 40, box.y + 55, box.width - 80, 48)
        rounded_rect(surface, input_box, COLORS["white"], 8)
        draw_text(surface, rename_buffer + "|", font_regular, COLORS["ink"], input_box.x + 12, input_box.centery, True)
        draw_text(surface, "Enter: save  •  Esc: cancel", font_small, COLORS["white"], box.centerx, box.bottom - 20, True)

    if reset_confirm:
        box = pygame.Rect(WIDTH // 2 - 280, HEIGHT // 2 - 75, 560, 150)
        rounded_rect(surface, box, COLORS["panel"], 16, 3, COLORS["red"])
        draw_text(surface, "Reset all progress?", font_large, COLORS["white"], box.centerx, box.y + 28, True)
        draw_text(surface, "Y = reset  •  N / Esc = cancel", font_regular, COLORS["red"], box.centerx, box.bottom - 28, True)

    if restart_confirm:
        box = pygame.Rect(WIDTH // 2 - 280, HEIGHT // 2 - 75, 560, 150)
        rounded_rect(surface, box, COLORS["panel"], 16, 3, COLORS["red"])
        draw_text(surface, "Restart the entire game?", font_large, COLORS["white"], box.centerx, box.y + 28, True)
        draw_text(surface, "Y = restart  •  N / Esc = cancel", font_regular, COLORS["red"], box.centerx, box.bottom - 28, True)


# ----------------------------- UI helpers -----------------------------

def achievement_count():
    return sum(1 for value in game.achievement_state.values() if value)


def wrap_text(text, font, max_width):
    words = str(text).split()
    lines = []
    current = ""
    for word in words:
        candidate = word if not current else current + " " + word
        if font.size(candidate)[0] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [""]


def handle_click(pos):
    global selected_tab, renaming_bakery, rename_buffer, restart_confirm, reset_confirm
    global shop_scroll, upgrade_scroll, achievement_scroll, hacks_scroll

    rename_button = pygame.Rect(34, 654, left_panel.width - 68, 38)
    if rename_button.collidepoint(pos):
        renaming_bakery = True
        rename_buffer = game.bakery_name
        pygame.key.start_text_input()
        return

    restart_button = pygame.Rect(34, 698, left_panel.width - 68, 38)
    if restart_button.collidepoint(pos):
        restart_confirm = True
        reset_confirm = False
        renaming_bakery = False
        pygame.key.stop_text_input()
        return

    if pos[0] <= left_panel.right:
        return

    if pos[0] < shop_panel.left:
        if game.golden.active and game.golden.rect().collidepoint(pos):
            game.golden_collected += 1
            reward = max(7777, game.cookies_per_second() * 60)
            game.add_cookie(reward)
            game.floaters.append(FloatingText(pos[0], pos[1], f"GOLDEN +{format_number(reward)}", COLORS["gold"], 28))
            game.golden.reset()
            return

        cx = cookie_zone.centerx
        cy = cookie_zone.centery - 20
        radius = int(min(cookie_zone.width, cookie_zone.height) * 0.28)
        if math.hypot(pos[0] - cx, pos[1] - cy) <= radius:
            amount = game.cookies_per_click()
            game.add_cookie(amount)
            game.manual_clicks += 1
            for _ in range(12):
                particle_colors = [COLORS["gold"], COLORS["chip"], COLORS["brown"]]
                game.particles.append(Particle(pos[0], pos[1], random.choice(particle_colors)))
            game.floaters.append(FloatingText(pos[0], pos[1], f"+{format_number(amount)}", COLORS["brown"], 28))
        return

    for key, rect in tab_rects.items():
        if rect.collidepoint(pos):
            selected_tab = key
            return

    content_x = shop_panel.left + 18
    content_width = shop_panel.width - 36

    if selected_tab == "shop":
        y = 78 - shop_scroll
        for building in game.buildings:
            row = pygame.Rect(content_x, y, content_width, 76)
            if row.collidepoint(pos):
                game.buy_building(building)
                return
            y += 84

    elif selected_tab == "upgrade":
        y = 138 - upgrade_scroll
        for upgrade in game.upgrades:
            if not game.is_upgrade_unlocked(upgrade):
                continue
            row = pygame.Rect(content_x, y, content_width, 64)
            if row.collidepoint(pos):
                game.buy_upgrade(upgrade)
                return
            y += 72

    elif selected_tab == "hacks":
        y = 78 - hacks_scroll
        exit_row = pygame.Rect(content_x, y, content_width, 46)
        if exit_row.collidepoint(pos):
            selected_tab = "shop"
            hacks_scroll = 0
            return

        y = 132 - hacks_scroll
        action_names = [
            "cookies", "buildings", "upgrades", "achievements", "cps", "win", "reset"
        ]
        for action_name in action_names:
            row = pygame.Rect(content_x, y, content_width, 64)
            if row.collidepoint(pos):
                try:
                    if action_name == "cookies":
                        game.hack_add_cookies(1_000_000)
                    elif action_name == "buildings":
                        game.hack_unlock_all_buildings()
                    elif action_name == "upgrades":
                        game.hack_unlock_all_upgrades()
                    elif action_name == "achievements":
                        game.hack_unlock_all_achievements()
                    elif action_name == "cps":
                        game.hack_set_cookies_per_second(1_000_000)
                    elif action_name == "win":
                        game.hack_instant_win()
                    elif action_name == "reset":
                        reset_confirm = True
                        restart_confirm = False
                    game.save()
                except Exception as exc:
                    game.add_log(f"Hack error: {exc}")
                return
            y += 72


# ----------------------------- Main loop -----------------------------

prev_time = time.time()
while running:
    now = time.time()
    dt = min(0.05, now - prev_time)
    prev_time = now

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            game.save()
            running = False
        elif event.type == pygame.KEYDOWN:
            if renaming_bakery:
                if event.key == pygame.K_RETURN:
                    game.hack_rename_bakery(rename_buffer)
                    renaming_bakery = False
                    pygame.key.stop_text_input()
                    if not game.hacks_enabled:
                        selected_tab = "shop"
                    update_layout()
                elif event.key == pygame.K_ESCAPE:
                    renaming_bakery = False
                    pygame.key.stop_text_input()
                elif event.key == pygame.K_BACKSPACE:
                    rename_buffer = rename_buffer[:-1]
                elif event.unicode and len(rename_buffer) < 24:
                    rename_buffer += event.unicode
            elif reset_confirm:
                if event.key == pygame.K_y:
                    game.reset_progress()
                    reset_confirm = False
                elif event.key in (pygame.K_n, pygame.K_ESCAPE):
                    reset_confirm = False
            elif restart_confirm:
                if event.key == pygame.K_y:
                    for building in game.buildings:
                        building.count = 0
                    for upgrade in game.upgrades:
                        upgrade.owned = False
                    game.cookies = 0
                    game.cookies_baked = 0
                    game.manual_clicks = 0
                    game.golden_collected = 0
                    game.start_time = time.time()
                    game.win = False
                    restart_confirm = False
                elif event.key in (pygame.K_n, pygame.K_ESCAPE):
                    restart_confirm = False
            elif event.key == pygame.K_ESCAPE:
                game.save()
                running = False
            elif event.key == pygame.K_s:
                game.save()
                game.add_log("Game saved.")
            elif event.key == pygame.K_r and game.win:
                for building in game.buildings:
                    building.count = 0
                for upgrade in game.upgrades:
                    upgrade.owned = False
                game.cookies = 0
                game.cookies_baked = 0
                game.manual_clicks = 0
                game.golden_collected = 0
                game.start_time = time.time()
                game.win = False
            elif event.key == pygame.K_r:
                restart_confirm = True
                reset_confirm = False
                renaming_bakery = False
            elif event.key == pygame.K_BACKSPACE:
                game.save()
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                handle_click(event.pos)
            elif event.button == 4:
                if event.pos[0] > shop_panel.left:
                    if selected_tab == "shop":
                        shop_scroll = max(0, shop_scroll - 70)
                    elif selected_tab == "upgrade":
                        upgrade_scroll = max(0, upgrade_scroll - 70)
                    elif selected_tab == "achievement":
                        achievement_scroll = max(0, achievement_scroll - 70)
                    elif selected_tab == "hacks":
                        hacks_scroll = max(0, hacks_scroll - 70)
            elif event.button == 5:
                if event.pos[0] > shop_panel.left:
                    if selected_tab == "shop":
                        shop_scroll = min(max(0, len(game.buildings) * 84 - shop_panel.height + 200), shop_scroll + 70)
                    elif selected_tab == "upgrade":
                        upgrade_scroll = min(max(0, len(game.upgrades) * 72 - shop_panel.height + 200), upgrade_scroll + 70)
                    elif selected_tab == "achievement":
                        achievement_scroll = min(max(0, len(ACHIEVEMENT_DATA) * 72 - shop_panel.height + 200), achievement_scroll + 70)
                    elif selected_tab == "hacks":
                        hacks_scroll = min(max(0, 6 * 72 - shop_panel.height + 200), hacks_scroll + 70)
        elif event.type == pygame.VIDEORESIZE:
            WIDTH, HEIGHT = max(960, event.w), max(650, event.h)
            screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
            update_layout()

    expected_hacks_state = game.bakery_name.lower() in game.secret_bakery_names
    if game.hacks_enabled != expected_hacks_state:
        game.hacks_enabled = expected_hacks_state
        if not expected_hacks_state and selected_tab == "hacks":
            selected_tab = "shop"
        update_layout()

    cps = game.cookies_per_second()
    game.add_cookie(cps * dt)
    game.play_seconds += dt

    game.golden.update(dt)

    for particle in game.particles:
        particle.update(dt)
    game.particles = [particle for particle in game.particles if particle.age < particle.life]

    for floater in game.floaters:
        floater.update(dt)
    game.floaters = [floater for floater in game.floaters if floater.age < floater.life]

    game.update_achievements()

    game.auto_save_timer += dt
    if game.auto_save_timer >= 30:
        game.save()
        game.auto_save_timer = 0

    draw_background(screen)
    draw_left_panel(screen)
    draw_cookie_zone(screen)
    draw_tabs(screen)
    if selected_tab == "shop":
        draw_shop(screen)
    elif selected_tab == "upgrade":
        draw_upgrades(screen)
    elif selected_tab == "hacks":
        draw_hacks(screen)
    else:
        draw_achievements(screen)
    draw_log_and_achievement(screen)

    if game.win:
        draw_win(screen)

    draw_hack_dialogs(screen)

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
