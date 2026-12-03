import math
import random
from array import array

import pygame

# ---------------------------------------------------------------- constants
WIDTH, HEIGHT = 480, 720
FPS = 60
ROAD_LEFT, ROAD_RIGHT = 60, 420
LANES = 4
LANE_W = (ROAD_RIGHT - ROAD_LEFT) // LANES
PX_PER_METER = 8

CAR_COLORS = {
    "red": (220, 45, 45),
    "blue": (45, 115, 230),
    "green": (40, 180, 85),
    "yellow": (240, 200, 35),
    "purple": (150, 75, 205),
}
TRAFFIC_COLORS = [(90, 90, 100), (200, 120, 40), (60, 150, 160),
                  (170, 60, 110), (230, 230, 230), (110, 80, 50)]

DIFFICULTY = {
    "easy":   dict(base_speed=5.0, traffic_speed=2.5, traffic_every=100, hazard_every=160,
                   event_every=600, race_m=3000, max_blocked=1),
    "normal": dict(base_speed=6.0, traffic_speed=3.0, traffic_every=80, hazard_every=130,
                   event_every=480, race_m=4000, max_blocked=2),
    "hard":   dict(base_speed=7.0, traffic_speed=3.5, traffic_every=60, hazard_every=105,
                   event_every=380, race_m=5000, max_blocked=2),
}

POWERUP_LIFETIME = 6 * FPS       
NITRO_TIME = 4 * FPS              
STRIP_BOOST_TIME = int(2.5 * FPS)  
MAX_DAMAGE = 3                    
LEVEL_EVERY_M = 400               

POWERUP_INFO = {
    "nitro":  ("N", (255, 120, 0), "Nitro"),
    "shield": ("S", (60, 200, 255), "Shield"),
    "repair": ("+", (60, 220, 90), "Repair"),
}


def lane_center(lane):
    return ROAD_LEFT + LANE_W * lane + LANE_W // 2


def lane_of(x):
    return max(0, min(LANES - 1, int((x - ROAD_LEFT) // LANE_W)))


def lanes_covered(rect):
    first = lane_of(rect.left + 1)
    last = lane_of(rect.right - 1)
    return set(range(first, last + 1))


def draw_car(surf, rect, color, up=True):
    x, y, w, h = rect.x, rect.y, rect.w, rect.h
    for wx in (x - 3, x + w - 4):
        for wy in (y + 8, y + h - 21):
            pygame.draw.rect(surf, (15, 15, 15), (wx, wy, 7, 13), border_radius=2)
    pygame.draw.rect(surf, color, rect, border_radius=9)
    glass = (35, 45, 65)
    front_y = y + int(h * 0.20) if up else y + int(h * 0.58)
    back_y = y + int(h * 0.66) if up else y + int(h * 0.16)
    pygame.draw.rect(surf, glass, (x + 5, front_y, w - 10, int(h * 0.22)), border_radius=4)
    pygame.draw.rect(surf, glass, (x + 7, back_y, w - 14, int(h * 0.13)), border_radius=3)
    light_y = y + 2 if up else y + h - 6
    light = (255, 250, 200) if up else (255, 70, 70)
    pygame.draw.rect(surf, light, (x + 5, light_y, 8, 4))
    pygame.draw.rect(surf, light, (x + w - 13, light_y, 8, 4))


class SoundBank:

    TONES = {
        "coin": [(880, 60), (1320, 80)],
        "power": [(520, 70), (780, 70), (1040, 90)],
        "crash": [(140, 260)],
        "shield": [(300, 90), (200, 120)],
        "hazard": [(220, 120)],
        "click": [(660, 40)],
        "finish": [(660, 100), (880, 100), (1320, 220)],
    }

    def __init__(self, enabled=True):
        self.enabled = enabled
        self.sounds = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 1, 512)
            freq, _fmt, channels = pygame.mixer.get_init()
            for name, parts in self.TONES.items():
                self.sounds[name] = pygame.mixer.Sound(buffer=self._build(parts, freq, channels))
        except Exception:  
            self.sounds = {}

    @staticmethod
    def _build(parts, rate, channels, vol=0.25):
        buf = array("h")
        for freq, ms in parts:
            n = int(rate * ms / 1000)
            period = max(1, int(rate / freq))
            for i in range(n):
                fade = 1.0 - i / n
                v = int(vol * 32767 * fade * (1 if (i // (period // 2 or 1)) % 2 == 0 else -1))
                for _ in range(channels):
                    buf.append(v)
        return buf.tobytes()

    def play(self, name):
        if self.enabled and name in self.sounds:
            self.sounds[name].play()


class Entity:
    lethal = False     
    blocks_lane = False  

    def __init__(self, rect):
        self.rect = rect
        self.y = float(rect.y)
        self.dead = False

    def dy(self, game):
        return game.speed

    def update(self, game):
        self.y += self.dy(game)
        self.rect.y = int(self.y)
        if self.rect.top > HEIGHT + 40:
            self.dead = True

    def on_hit(self, game):
        pass

    def draw(self, surf, game):
        pass


class Player:
    W, H = 40, 70

    def __init__(self, color):
        self.color = color
        self.x = float(lane_center(1) - self.W // 2)
        self.rect = pygame.Rect(int(self.x), HEIGHT - 120, self.W, self.H)

    @property
    def hitbox(self):
        return self.rect.inflate(-8, -10)

    def update(self, keys, game):
        steer = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            steer -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            steer += 1
        control = 5.5
        if game.skid > 0: 
            control = 2.5
            self.x += math.sin(game.frame * 0.25) * 3.2
        self.x += steer * control
        self.x = max(ROAD_LEFT + 4, min(ROAD_RIGHT - self.W - 4, self.x))
        self.rect.x = int(self.x)

    def draw(self, surf, game):
        draw_car(surf, self.rect, self.color, up=True)
        if game.active and game.active["kind"] == "nitro" or game.boost > 0:
            for i in range(3):
                fy = self.rect.bottom + 2 + i * 6 + (game.frame % 4)
                pygame.draw.circle(surf, (255, 160 - i * 40, 0), (self.rect.x + 10, fy), 5 - i)
                pygame.draw.circle(surf, (255, 160 - i * 40, 0), (self.rect.right - 10, fy), 5 - i)
        if game.active and game.active["kind"] == "shield":
            r = 46 + int(math.sin(game.frame * 0.15) * 3)
            pygame.draw.circle(surf, (80, 210, 255), self.rect.center, r, 3)


class Traffic(Entity):
    lethal = True
    blocks_lane = True
    W, H = 40, 70

    def __init__(self, lane, y=-90):
        super().__init__(pygame.Rect(lane_center(lane) - self.W // 2, y, self.W, self.H))
        self.x = float(self.rect.x)
        self.target_x = self.x
        self.color = random.choice(TRAFFIC_COLORS)

    def dy(self, game):
        return game.speed * 0.5 + game.enemy_speed

    def update(self, game):
        if abs(self.x - self.target_x) < 1:
            lane = lane_of(self.rect.centerx)
            ahead = pygame.Rect(self.rect.x, self.rect.bottom, self.W, 150)
            if any(h.rect.colliderect(ahead) for h in game.hazards if h.blocks_lane):
                for nl in random.sample([lane - 1, lane + 1], 2):
                    if 0 <= nl < LANES:
                        probe = pygame.Rect(lane_center(nl) - self.W // 2, self.rect.y - 40,
                                            self.W, self.H + 200)
                        if not game.any_object_in(probe, exclude=self):
                            self.target_x = float(lane_center(nl) - self.W // 2)
                            break
        if self.x < self.target_x:
            self.x = min(self.target_x, self.x + 3)
        elif self.x > self.target_x:
            self.x = max(self.target_x, self.x - 3)
        self.rect.x = int(self.x)
        super().update(game)

    def on_hit(self, game):
        game.lethal_hit(self, "Crashed into traffic")

    def draw(self, surf, game):
        draw_car(surf, self.rect, self.color, up=False)


class Obstacle(Entity):
    SIZES = {"barrier": (78, 26), "oil": (64, 46), "pothole": (46, 34)}

    def __init__(self, kind, lane, y=-60):
        w, h = self.SIZES[kind]
        super().__init__(pygame.Rect(lane_center(lane) - w // 2, y, w, h))
        self.kind = kind
        self.used = False
        self.lethal = kind == "barrier"
        self.blocks_lane = True

    def on_hit(self, game):
        if self.kind == "barrier":
            game.lethal_hit(self, "Hit a road barrier")
        elif self.used:
            return
        elif self.kind == "oil":
            self.used = True
            game.skid = int(1.5 * FPS)
            game.message("Oil spill! Skidding", (255, 220, 80))
            game.sounds.play("hazard")
        elif self.kind == "pothole":
            self.used = True
            game.slow = FPS
            if game.active and game.active["kind"] == "shield":
                game.active = None
                game.message("Shield absorbed pothole", (80, 210, 255))
                game.sounds.play("shield")
                return
            game.damage += 1
            game.sounds.play("hazard")
            if game.damage >= MAX_DAMAGE:
                game.end_run("Car wrecked by potholes")
            else:
                game.message(f"Pothole! Damage {game.damage}/{MAX_DAMAGE}", (255, 120, 80))

    def draw(self, surf, game):
        r = self.rect
        if self.kind == "barrier":
            pygame.draw.rect(surf, (235, 235, 235), r, border_radius=3)
            for i in range(0, r.w, 16):
                pygame.draw.rect(surf, (220, 40, 40), (r.x + i, r.y, 8, r.h))
            pygame.draw.rect(surf, (40, 40, 40), r, 2, border_radius=3)
        elif self.kind == "oil":
            pygame.draw.ellipse(surf, (20, 20, 25), r)
            pygame.draw.ellipse(surf, (70, 50, 110), r.inflate(-24, -20))
            pygame.draw.ellipse(surf, (40, 90, 110), r.inflate(-40, -32))
        else:
            pygame.draw.ellipse(surf, (45, 38, 32), r)
            pygame.draw.ellipse(surf, (25, 20, 18), r.inflate(-12, -10))


class MovingBarrier(Entity):
    lethal = True
    blocks_lane = True

    def __init__(self, y=-40):
        w = int(LANE_W * 1.1)
        x = random.randint(ROAD_LEFT, ROAD_RIGHT - w)
        super().__init__(pygame.Rect(x, y, w, 22))
        self.vx = random.choice([-2.2, 2.2])
        self.fx = float(x)

    def update(self, game):
        self.fx += self.vx
        if self.fx < ROAD_LEFT or self.fx + self.rect.w > ROAD_RIGHT:
            self.vx = -self.vx
            self.fx = max(ROAD_LEFT, min(ROAD_RIGHT - self.rect.w, self.fx))
        self.rect.x = int(self.fx)
        super().update(game)

    def on_hit(self, game):
        game.lethal_hit(self, "Hit a moving barrier")

    def draw(self, surf, game):
        r = self.rect
        pygame.draw.rect(surf, (255, 200, 0), r, border_radius=4)
        for i in range(0, r.w, 18):
            pygame.draw.polygon(surf, (30, 30, 30), [(r.x + i, r.bottom), (r.x + i + 9, r.y),
                                                     (r.x + i + 15, r.y), (r.x + i + 6, r.bottom)])
        blink = (255, 60, 60) if (game.frame // 10) % 2 else (120, 20, 20)
        pygame.draw.circle(surf, blink, (r.x + 6, r.y - 4), 4)
        pygame.draw.circle(surf, blink, (r.right - 6, r.y - 4), 4)


class SpeedBump(Entity):

    def __init__(self, y=-30):
        super().__init__(pygame.Rect(ROAD_LEFT, y, ROAD_RIGHT - ROAD_LEFT, 16))
        self.used = False

    def on_hit(self, game):
        if self.used:
            return
        self.used = True
        if (game.active and game.active["kind"] == "nitro") or game.boost > 0:
            game.message("Jumped the speed bump!", (255, 180, 60))
            game.bonus += 20
        else:
            game.slow = int(0.8 * FPS)
            game.message("Speed bump", (255, 230, 120))

    def draw(self, surf, game):
        r = self.rect
        pygame.draw.rect(surf, (230, 190, 30), r, border_radius=6)
        for i in range(0, r.w, 30):
            pygame.draw.rect(surf, (40, 40, 40), (r.x + i, r.y + 3, 15, r.h - 6))


class NitroStrip(Entity):

    def __init__(self, lane, y=-110):
        super().__init__(pygame.Rect(lane_center(lane) - (LANE_W - 14) // 2, y, LANE_W - 14, 100))
        self.used = False

    def on_hit(self, game):
        if not self.used:
            self.used = True
            game.boost = STRIP_BOOST_TIME
            game.bonus += 25
            game.message("NITRO STRIP!", (255, 140, 0))
            game.sounds.play("power")

    def draw(self, surf, game):
        r = self.rect
        pygame.draw.rect(surf, (40, 60, 90), r, border_radius=6)
        shift = (game.frame * 2) % 25
        for i in range(-25, r.h, 25):
            yy = r.y + i + shift
            if r.y <= yy <= r.bottom - 12:
                pygame.draw.polygon(surf, (0, 220, 255), [(r.centerx, yy), (r.x + 8, yy + 12),
                                                          (r.right - 8, yy + 12)])
        pygame.draw.rect(surf, (0, 220, 255), r, 2, border_radius=6)


class Coin(Entity):
    STYLES = {1: ((230, 190, 40), 11), 3: ((200, 200, 215), 13), 5: ((255, 120, 200), 15)}

    def __init__(self, lane, y=-30):
        self.value = random.choices([1, 3, 5], weights=[70, 22, 8])[0]
        r = self.STYLES[self.value][1]
        super().__init__(pygame.Rect(lane_center(lane) - r, y, r * 2, r * 2))

    def draw(self, surf, game):
        color, r = self.STYLES[self.value]
        pygame.draw.circle(surf, color, self.rect.center, r)
        pygame.draw.circle(surf, (120, 90, 10), self.rect.center, r, 2)
        img = game.font_s.render(str(self.value), True, (60, 40, 0))
        surf.blit(img, img.get_rect(center=self.rect.center))


class PowerUp(Entity):
    def __init__(self, kind, lane, y=-40):
        super().__init__(pygame.Rect(lane_center(lane) - 17, y, 34, 34))
        self.kind = kind
        self.timer = POWERUP_LIFETIME

    def dy(self, game):
        return game.speed * 0.45  

    def update(self, game):
        self.timer -= 1
        if self.timer <= 0:
            self.dead = True  
        super().update(game)

    def draw(self, surf, game):
        if self.timer < 2 * FPS and (self.timer // 6) % 2 == 0:
            return  # blink before disappearing
        letter, color, _ = POWERUP_INFO[self.kind]
        c = self.rect.center
        pygame.draw.circle(surf, (20, 20, 30), c, 19)
        pygame.draw.circle(surf, color, c, 16)
        frac = self.timer / POWERUP_LIFETIME
        pygame.draw.arc(surf, (255, 255, 255), self.rect.inflate(8, 8), math.pi / 2,
                        math.pi / 2 + 2 * math.pi * frac, 3)
        t = game.font_m.render(letter, True, (20, 20, 20))
        surf.blit(t, t.get_rect(center=c))


# ---------------------------------------------------------------- game
class RacerGame:
    def __init__(self, settings, sounds, name):
        self.cfg = DIFFICULTY.get(settings.get("difficulty"), DIFFICULTY["normal"])
        self.sounds = sounds
        self.name = name
        self.base_speed = self.cfg["base_speed"]
        self.speed = self.base_speed
        self.enemy_speed = self.cfg["traffic_speed"]
        self.race_m = self.cfg["race_m"]
        self.player = Player(CAR_COLORS.get(settings.get("car_color"), CAR_COLORS["red"]))

        self.traffic, self.hazards, self.coins, self.powerups = [], [], [], []
        self.distance = 0.0
        self.coin_count = 0
        self.coin_value = 0
        self.bonus = 0
        self.damage = 0
        self.active = None         
        self.skid = self.slow = self.boost = 0
        self.timers = {"traffic": 90, "hazard": 120, "event": self.cfg["event_every"],
                       "coin": 30, "power": 5 * FPS}
        self.scroll = 0.0
        self.frame = 0
        self.messages = []
        self.over = False
        self.finished = False
        self.reason = ""
        self.end_timer = 0

        self.font_s = pygame.font.Font(None, 20)
        self.font_m = pygame.font.Font(None, 28)
        self.font_l = pygame.font.Font(None, 56)

    # ------------------------------------------------ derived values
    @property
    def level(self):
        return 1 + int(self.distance // LEVEL_EVERY_M)

    @property
    def score(self):
        return self.coin_value * 10 + int(self.distance) + self.bonus

    @property
    def remaining(self):
        return max(0, self.race_m - self.distance)

    def all_objects(self):
        return self.traffic + self.hazards + self.coins + self.powerups

    def message(self, text, color=(255, 255, 255)):
        self.messages.append([text, color, 90])
        self.messages = self.messages[-3:]

    # ------------------------------------------------ outcomes
    def lethal_hit(self, obj, reason):
        if self.over:
            return
        if self.active and self.active["kind"] == "shield":
            self.active = None
            obj.dead = True
            self.bonus += 100
            self.message("Shield saved you! +100", (80, 210, 255))
            self.sounds.play("shield")
            return
        self.sounds.play("crash")
        self.end_run(reason)

    def end_run(self, reason, finished=False):
        if not self.over:
            self.over = True
            self.finished = finished
            self.reason = reason

    def result(self):
        return {"name": self.name, "score": self.score, "distance": int(self.distance),
                "coins": self.coin_count, "finished": self.finished, "reason": self.reason}

    # ------------------------------------------------ spawning helpers
    def any_object_in(self, rect, exclude=None):
        return any(o is not exclude and o.rect.colliderect(rect) for o in self.all_objects())

    def blocked_lanes(self, y1, y2):
        lanes = set()
        for o in self.traffic + self.hazards:
            if o.blocks_lane and o.rect.bottom >= y1 and o.rect.top <= y2:
                lanes |= lanes_covered(o.rect)
        return lanes

    def can_place(self, rect, blocking):
        """Safe spawn: no overlap with other objects, never near the player,
        and a blocking object must leave at least one lane open nearby."""
        if rect.inflate(60, 260).colliderect(self.player.rect):
            return False
        if self.any_object_in(rect.inflate(10, 70)):
            return False
        if blocking:
            blocked = self.blocked_lanes(rect.top - 180, rect.bottom + 180) | lanes_covered(rect)
            if len(blocked) >= LANES:
                return False
        return True

    def interval(self, base):
        # Difficulty scaling: spawn intervals shrink as the level rises.
        return max(int(base * 0.4), int(base * (1 - 0.07 * (self.level - 1))))

    def max_blocked(self):
        return min(LANES - 1, self.cfg["max_blocked"] + (self.level - 1) // 3)

    def free_lane(self, height=60, y=-80):
        for lane in random.sample(range(LANES), LANES):
            probe = pygame.Rect(lane_center(lane) - LANE_W // 2 + 6, y, LANE_W - 12, height)
            if not self.any_object_in(probe.inflate(0, 60)):
                return lane
        return None

    # ------------------------------------------------ spawning
    def spawn(self):
        t = self.timers
        for k in t:
            t[k] -= 1

        if t["traffic"] <= 0:
            t["traffic"] = self.interval(self.cfg["traffic_every"]) + random.randint(-10, 15)
            cars = 2 if self.level >= 4 and random.random() < 0.35 else 1
            for lane in random.sample(range(LANES), LANES):
                if cars == 0:
                    break
                car = Traffic(lane, y=-90 - random.randint(0, 40))
                if self.can_place(car.rect, True):
                    self.traffic.append(car)
                    cars -= 1

        if t["hazard"] <= 0:  
            t["hazard"] = self.interval(self.cfg["hazard_every"]) + random.randint(-15, 20)
            n = random.randint(1, self.max_blocked())
            for lane in random.sample(range(LANES), n):
                kind = random.choices(["barrier", "oil", "pothole"], weights=[4, 3, 3])[0]
                ob = Obstacle(kind, lane, y=-60)
                if self.can_place(ob.rect, True):
                    self.hazards.append(ob)

        if t["event"] <= 0:
            t["event"] = self.interval(self.cfg["event_every"]) + random.randint(-60, 60)
            kind = random.choice(["moving_barrier", "speed_bump", "nitro_strip"])
            if kind == "moving_barrier":
                ev = MovingBarrier()
                zone = pygame.Rect(ROAD_LEFT, ev.rect.y - 200, ROAD_RIGHT - ROAD_LEFT, 420)
                if not any(o.rect.colliderect(zone) for o in self.traffic + self.hazards):
                    self.hazards.append(ev)
                    self.message("Warning: moving barrier!", (255, 200, 0))
            elif kind == "speed_bump":
                ev = SpeedBump()
                if not self.any_object_in(ev.rect.inflate(0, 120)):
                    self.hazards.append(ev)
            else:
                lane = self.free_lane(height=110, y=-110)
                if lane is not None:
                    ev = NitroStrip(lane)
                    if self.can_place(ev.rect, False):
                        self.hazards.append(ev)

        if t["coin"] <= 0:
            t["coin"] = random.randint(35, 70)
            lane = self.free_lane(height=30, y=-30)
            if lane is not None:
                c = Coin(lane)
                if self.can_place(c.rect, False):
                    self.coins.append(c)

        if t["power"] <= 0:
            t["power"] = random.randint(6 * FPS, 10 * FPS)
            if not self.powerups:
                lane = self.free_lane(height=40, y=-40)
                if lane is not None:
                    kind = random.choice(list(POWERUP_INFO))
                    p = PowerUp(kind, lane)
                    if self.can_place(p.rect, False):
                        self.powerups.append(p)

    # ------------------------------------------------ power-ups
    def collect_powerup(self, p):
        p.dead = True
        self.bonus += 50
        self.sounds.play("power")
        if p.kind == "repair": 
            if self.damage > 0:
                self.damage -= 1
                self.message("Repaired! +50", (60, 220, 90))
            else:
                ahead = [o for o in self.traffic + self.hazards
                         if o.blocks_lane and o.rect.bottom < self.player.rect.top and o.rect.bottom > 0]
                if ahead:
                    max(ahead, key=lambda o: o.rect.bottom).dead = True
                    self.message("Repair cleared an obstacle!", (60, 220, 90))
                else:
                    self.message("Repair +50", (60, 220, 90))
            return
        # Only one active power-up: a new pick-up replaces the old one.
        timer = NITRO_TIME if p.kind == "nitro" else None
        self.active = {"kind": p.kind, "timer": timer}
        self.message(f"{POWERUP_INFO[p.kind][2]} activated!", POWERUP_INFO[p.kind][1])

    def update(self, keys):
        self.frame += 1
        if self.over:
            self.end_timer += 1
            return

        nitro = self.active is not None and self.active["kind"] == "nitro"
        target = self.base_speed + 0.3 * (self.level - 1)
        if nitro:
            target *= 1.7
        elif self.boost > 0:
            target *= 1.5
        elif self.slow > 0:
            target *= 0.55
        self.speed += (target - self.speed) * 0.08
        self.scroll = (self.scroll + self.speed) % 48
        self.distance += self.speed / PX_PER_METER
        self.skid = max(0, self.skid - 1)
        self.slow = max(0, self.slow - 1)
        self.boost = max(0, self.boost - 1)

        if self.active and self.active["timer"] is not None:
            self.active["timer"] -= 1
            if self.active["timer"] <= 0:
                self.active = None

        self.player.update(keys, self)
        self.spawn()
        for o in self.all_objects():
            o.update(self)

        hb = self.player.hitbox
        for o in self.traffic + self.hazards:
            if not o.dead and hb.colliderect(o.rect):
                o.on_hit(self)
        for c in self.coins:
            if not c.dead and hb.colliderect(c.rect):
                c.dead = True
                self.coin_count += 1
                before = self.coin_value // 10
                self.coin_value += c.value
                if self.coin_value // 10 > before:  
                    self.enemy_speed += 0.4
                self.sounds.play("coin")
        for p in self.powerups:
            if not p.dead and hb.colliderect(p.rect):
                self.collect_powerup(p)

        self.traffic = [o for o in self.traffic if not o.dead]
        self.hazards = [o for o in self.hazards if not o.dead]
        self.coins = [o for o in self.coins if not o.dead]
        self.powerups = [o for o in self.powerups if not o.dead]
        for m in self.messages:
            m[2] -= 1
        self.messages = [m for m in self.messages if m[2] > 0]

        if not self.over and self.distance >= self.race_m:
            self.bonus += 500
            self.sounds.play("finish")
            self.end_run("Finished the course! +500", finished=True)

    # ------------------------------------------------ drawing
    def draw_road(self, surf):
        surf.fill((50, 125, 55))
        for i in range(-1, HEIGHT // 48 + 2):  
            y = i * 48 + int(self.scroll)
            pygame.draw.rect(surf, (60, 140, 65), (0, y, ROAD_LEFT - 8, 24))
            pygame.draw.rect(surf, (60, 140, 65), (ROAD_RIGHT + 8, y, WIDTH - ROAD_RIGHT, 24))
            color = (220, 40, 40) if i % 2 else (240, 240, 240)
            pygame.draw.rect(surf, color, (ROAD_LEFT - 8, y, 8, 48))
            pygame.draw.rect(surf, color, (ROAD_RIGHT, y, 8, 48))
        pygame.draw.rect(surf, (62, 64, 70), (ROAD_LEFT, 0, ROAD_RIGHT - ROAD_LEFT, HEIGHT))
        for lane in range(1, LANES):
            x = ROAD_LEFT + lane * LANE_W
            for i in range(-1, HEIGHT // 48 + 2):
                y = i * 48 + int(self.scroll)
                pygame.draw.rect(surf, (225, 225, 225), (x - 2, y, 4, 26))
        # finish line
        finish_y = self.player.rect.top - self.remaining * PX_PER_METER
        if -40 < finish_y < HEIGHT:
            sq = 15
            for row in range(2):
                for col in range((ROAD_RIGHT - ROAD_LEFT) // sq):
                    c = (240, 240, 240) if (row + col) % 2 else (20, 20, 20)
                    pygame.draw.rect(surf, c, (ROAD_LEFT + col * sq, int(finish_y) + row * sq, sq, sq))

    def draw_hud(self, surf):
        bar = pygame.Surface((WIDTH, 66), pygame.SRCALPHA)
        bar.fill((10, 12, 20, 200))
        surf.blit(bar, (0, 0))
        w = (255, 255, 255)
        surf.blit(self.font_m.render(f"Score {self.score}", True, (255, 215, 0)), (10, 8))
        surf.blit(self.font_m.render(f"Coins {self.coin_count}", True, w), (10, 36))
        surf.blit(self.font_m.render(f"{int(self.distance)} m", True, w), (175, 8))
        surf.blit(self.font_s.render(f"{int(self.remaining)} m to finish", True, (190, 190, 200)), (175, 38))
        surf.blit(self.font_m.render(f"Lvl {self.level}", True, (120, 220, 255)), (330, 8))
        surf.blit(self.font_s.render(self.name, True, (190, 190, 200)), (330, 38))
        for i in range(MAX_DAMAGE):  # car health
            color = (230, 60, 60) if i < MAX_DAMAGE - self.damage else (70, 70, 80)
            pygame.draw.rect(surf, color, (420 + i * 18, 12, 14, 14), border_radius=3)
        surf.blit(self.font_s.render(f"{int(self.speed * FPS / PX_PER_METER * 3.6)} km/h", True, w), (414, 38))

        # progress bar on the right verge
        top, bottom = 80, HEIGHT - 30
        pygame.draw.rect(surf, (20, 20, 30), (WIDTH - 22, top, 12, bottom - top), border_radius=6)
        frac = min(1.0, self.distance / self.race_m)
        fill = int((bottom - top) * frac)
        pygame.draw.rect(surf, (255, 215, 0), (WIDTH - 22, bottom - fill, 12, fill), border_radius=6)

        # active power-up panel
        if self.active:
            letter, color, label = POWERUP_INFO[self.active["kind"]]
            panel = pygame.Surface((170, 48), pygame.SRCALPHA)
            panel.fill((10, 12, 20, 210))
            surf.blit(panel, (8, HEIGHT - 58))
            pygame.draw.circle(surf, color, (32, HEIGHT - 34), 15)
            t = self.font_m.render(letter, True, (20, 20, 20))
            surf.blit(t, t.get_rect(center=(32, HEIGHT - 34)))
            if self.active["timer"] is not None:
                secs = self.active["timer"] / FPS
                surf.blit(self.font_m.render(f"{label} {secs:.1f}s", True, w), (54, HEIGHT - 52))
                frac = self.active["timer"] / NITRO_TIME
                pygame.draw.rect(surf, (60, 60, 70), (54, HEIGHT - 26, 112, 8), border_radius=4)
                pygame.draw.rect(surf, color, (54, HEIGHT - 26, int(112 * frac), 8), border_radius=4)
            else:
                surf.blit(self.font_m.render(label, True, w), (54, HEIGHT - 52))
                surf.blit(self.font_s.render("until hit", True, (190, 190, 200)), (54, HEIGHT - 28))

        for i, (text, color, ttl) in enumerate(self.messages):
            img = self.font_m.render(text, True, color)
            if ttl < 30:
                img.set_alpha(int(255 * ttl / 30))
            surf.blit(img, img.get_rect(center=(WIDTH // 2, 110 + i * 28)))

    def draw(self, surf):
        self.draw_road(surf)
        for o in self.hazards + self.coins + self.powerups:
            o.draw(surf, self)
        for o in self.traffic:
            o.draw(surf, self)
        self.player.draw(surf, self)
        self.draw_hud(surf)
        if self.over:
            shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            shade.fill((0, 0, 0, min(160, self.end_timer * 4)))
            surf.blit(shade, (0, 0))
            title = "FINISH!" if self.finished else "CRASH!"
            color = (255, 215, 0) if self.finished else (255, 70, 70)
            img = self.font_l.render(title, True, color)
            surf.blit(img, img.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 20)))
            sub = self.font_m.render(self.reason, True, (255, 255, 255))
            surf.blit(sub, sub.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 25)))

