import random
from array import array
from collections import deque

import pygame

from config import (CELL, COLS, ROWS, HUD_H, WIDTH, FOOD_PER_LEVEL, BASE_STEP_MS,
                    STEP_MS_PER_LEVEL, MIN_STEP_MS, FOOD_TYPES, POISON_COLOR,
                    POISON_EVERY_MS, POISON_LIFETIME_MS, POWERUP_LIFETIME_MS,
                    POWERUP_EVERY_MS, EFFECT_MS, SPEED_BOOST_FACTOR, SLOW_MOTION_FACTOR,
                    POWERUPS, OBSTACLE_START_LEVEL, SAFE_RADIUS, BG, GRID, WALL,
                    WHITE, GREY, ACCENT)

DIRS = {
    pygame.K_UP: (0, -1), pygame.K_w: (0, -1),
    pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1),
    pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0),
    pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0),
}
ALL_CELLS = [(x, y) for x in range(COLS) for y in range(ROWS)]


def cell_rect(cell, shrink=0):
    x, y = cell
    return pygame.Rect(x * CELL + shrink, HUD_H + y * CELL + shrink,
                       CELL - 2 * shrink, CELL - 2 * shrink)


class SoundBank:
    TONES = {
        "eat": [(880, 50), (1175, 60)],
        "poison": [(300, 90), (180, 160)],
        "power": [(520, 60), (780, 60), (1040, 80)],
        "shield": [(400, 80), (260, 120)],
        "level": [(660, 80), (880, 80), (1320, 140)],
        "crash": [(120, 300)],
        "click": [(660, 35)],
    }

    def __init__(self, enabled=True):
        self.enabled = enabled
        self.sounds = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 1, 512)
            rate, _fmt, channels = pygame.mixer.get_init()
            for name, parts in self.TONES.items():
                self.sounds[name] = pygame.mixer.Sound(buffer=self._build(parts, rate, channels))
        except Exception:
            self.sounds = {}

    @staticmethod
    def _build(parts, rate, channels, vol=0.22):
        buf = array("h")
        for freq, ms in parts:
            n = int(rate * ms / 1000)
            half = max(1, int(rate / freq) // 2)
            for i in range(n):
                v = int(vol * 32767 * (1 - i / n) * (1 if (i // half) % 2 == 0 else -1))
                buf.extend([v] * channels)
        return buf.tobytes()

    def play(self, name):
        if self.enabled and name in self.sounds:
            self.sounds[name].play()


class Food:

    def __init__(self, cell, now):
        values = list(FOOD_TYPES)
        self.value = random.choices(values, weights=[FOOD_TYPES[v][1] for v in values])[0]
        self.color, _, life = FOOD_TYPES[self.value]
        self.cell = cell
        self.born = now
        self.expires = now + life if life else None


class Item:

    def __init__(self, cell, kind, now, lifetime):
        self.cell = cell
        self.kind = kind
        self.born = now
        self.expires = now + lifetime


class SnakeGame:
    def __init__(self, settings, sounds, username, best, now):
        self.color = tuple(settings["snake_color"])
        self.show_grid = settings["grid"]
        self.sounds = sounds
        self.username = username
        self.best = best

        cx, cy = COLS // 2, ROWS // 2
        self.snake = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]
        self.direction = (1, 0)
        self.turns = deque(maxlen=3)
        self.score = 0
        self.level = 1
        self.eaten = 0
        self.obstacles = set()

        self.food = None
        self.poison = None
        self.powerup = None
        self.effect = None
        self.shield = False

        self.next_poison = now + random.randint(*POISON_EVERY_MS)
        self.next_powerup = now + random.randint(*POWERUP_EVERY_MS)
        self.last_step = now
        self.over = False
        self.over_at = 0
        self.reason = ""
        self.messages = []

        self.font_s = pygame.font.Font(None, 22)
        self.font_m = pygame.font.Font(None, 28)
        self.font_l = pygame.font.Font(None, 64)
        self.spawn_food(now)

    def msg(self, text, color, now, ms=1600):
        self.messages = (self.messages + [[text, color, now + ms]])[-3:]

    def item_cells(self):
        return {i.cell for i in (self.food, self.poison, self.powerup) if i is not None}

    def free_cell(self, min_head_dist=2):
        taken = set(self.snake) | self.obstacles | self.item_cells()
        hx, hy = self.snake[0]
        options = [c for c in ALL_CELLS if c not in taken
                   and abs(c[0] - hx) + abs(c[1] - hy) >= min_head_dist]
        return random.choice(options) if options else None

    def step_ms(self, now):
        ms = max(MIN_STEP_MS, BASE_STEP_MS - (self.level - 1) * STEP_MS_PER_LEVEL)
        if self.effect and self.effect[0] == "speed":
            ms *= SPEED_BOOST_FACTOR
        elif self.effect and self.effect[0] == "slow":
            ms *= SLOW_MOTION_FACTOR
        return ms

    def spawn_food(self, now):
        cell = self.free_cell()
        self.food = Food(cell, now) if cell else None

    def place_obstacles(self):
        head = self.snake[0]
        dx, dy = self.direction
        forbidden = set(self.snake) | self.item_cells()
        forbidden |= {(x, y) for x, y in ALL_CELLS
                      if max(abs(x - head[0]), abs(y - head[1])) <= SAFE_RADIUS}
        forbidden |= {(head[0] + dx * i, head[1] + dy * i) for i in range(1, 8)}

        count = min(40, 6 + 3 * (self.level - OBSTACLE_START_LEVEL))
        for _attempt in range(80):
            blocks = set()
            while len(blocks) < count:
                x, y = random.randrange(COLS), random.randrange(ROWS)
                length = random.choice([1, 2, 3])
                horizontal = random.random() < 0.5
                piece = [(x + i, y) if horizontal else (x, y + i) for i in range(length)]
                if all(0 <= px < COLS and 0 <= py < ROWS and (px, py) not in forbidden
                       for px, py in piece):
                    blocks.update(piece)
            if self.all_reachable(blocks):
                self.obstacles = blocks
                return
            count = max(4, count - 1)
        self.obstacles = set()

    def all_reachable(self, blocks):
        start = self.snake[0]
        seen = {start}
        queue = deque([start])
        while queue:
            x, y = queue.popleft()
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < COLS and 0 <= ny < ROWS and (nx, ny) not in blocks \
                        and (nx, ny) not in seen:
                    seen.add((nx, ny))
                    queue.append((nx, ny))
        return len(seen) == COLS * ROWS - len(blocks)

    def shift_timers(self, delta):
        for item in (self.food, self.poison, self.powerup):
            if item is not None:
                item.born += delta
                if item.expires:
                    item.expires += delta
        if self.effect:
            self.effect = (self.effect[0], self.effect[1] + delta)
        self.next_poison += delta
        self.next_powerup += delta
        self.last_step += delta
        for m in self.messages:
            m[2] += delta

    def handle_key(self, key):
        if key not in DIRS:
            return
        new = DIRS[key]
        last = self.turns[-1] if self.turns else self.direction
        if new != last and (new[0] + last[0], new[1] + last[1]) != (0, 0):
            self.turns.append(new)

    def update(self, now):
        if self.over:
            return
        if self.effect and now >= self.effect[1]:
            self.effect = None
        if self.food is None or (self.food.expires and now >= self.food.expires):
            self.spawn_food(now)
        if self.poison and now >= self.poison.expires:
            self.poison = None
        if self.powerup and now >= self.powerup.expires:
            self.powerup = None
            self.next_powerup = now + random.randint(*POWERUP_EVERY_MS)

        if self.poison is None and now >= self.next_poison:
            cell = self.free_cell(min_head_dist=4)
            if cell:
                self.poison = Item(cell, "poison", now, POISON_LIFETIME_MS)
            self.next_poison = now + random.randint(*POISON_EVERY_MS)
        if self.powerup is None and now >= self.next_powerup:
            cell = self.free_cell(min_head_dist=4)
            if cell:
                self.powerup = Item(cell, random.choice(list(POWERUPS)), now, POWERUP_LIFETIME_MS)
            self.next_powerup = now + POWERUP_LIFETIME_MS + random.randint(*POWERUP_EVERY_MS)

        if now - self.last_step >= self.step_ms(now):
            self.last_step = now
            self.step(now)
        self.messages = [m for m in self.messages if m[2] > now]

    def step(self, now):
        if self.turns:
            self.direction = self.turns.popleft()
        hx, hy = self.snake[0]
        nx, ny = hx + self.direction[0], hy + self.direction[1]

        growing = self.food is not None and (nx, ny) == self.food.cell
        body = self.snake if growing else self.snake[:-1]
        hit = None
        if not (0 <= nx < COLS and 0 <= ny < ROWS):
            hit = "Hit the wall"
        elif (nx, ny) in self.obstacles:
            hit = "Hit an obstacle"
        elif (nx, ny) in body:
            hit = "Bit itself"

        if hit:
            if self.shield:
                self.shield = False
                self.sounds.play("shield")
                self.msg("Shield saved you!", (60, 210, 255), now)
                nx, ny = nx % COLS, ny % ROWS
            else:
                self.game_over(hit, now)
                return

        head = (nx, ny)
        self.snake.insert(0, head)
        if self.food is not None and head == self.food.cell:
            self.score += self.food.value * 10
            self.eaten += 1
            self.sounds.play("eat")
            self.food = None
            if self.eaten % FOOD_PER_LEVEL == 0:
                self.level_up(now)
            self.spawn_food(now)
        else:
            self.snake.pop()

        if self.poison is not None and head == self.poison.cell:
            self.poison = None
            self.snake = self.snake[:-2]
            self.sounds.play("poison")
            if len(self.snake) <= 1:
                self.game_over("Poisoned — snake too short", now)
                return
            self.msg("Poison! -2 length", (255, 90, 90), now)

        if self.powerup is not None and head == self.powerup.cell:
            kind = self.powerup.kind
            self.powerup = None
            self.next_powerup = now + random.randint(*POWERUP_EVERY_MS)
            self.sounds.play("power")
            if kind == "shield":
                self.shield = True
            else:
                self.effect = (kind, now + EFFECT_MS)
            self.msg(POWERUPS[kind][1] + "!", POWERUPS[kind][0], now)

    def level_up(self, now):
        self.level += 1
        self.sounds.play("level")
        text = f"Level {self.level}!"
        if self.level >= OBSTACLE_START_LEVEL:
            self.place_obstacles()
            text += "  New walls"
        self.msg(text, ACCENT, now)

    def game_over(self, reason, now):
        self.over = True
        self.over_at = now
        self.reason = reason
        self.sounds.play("crash")

    def draw(self, surf, now):
        surf.fill(BG)
        board = pygame.Rect(0, HUD_H, WIDTH, ROWS * CELL)
        pygame.draw.rect(surf, (24, 28, 38), board)
        if self.show_grid:
            for x in range(COLS + 1):
                pygame.draw.line(surf, GRID, (x * CELL, HUD_H), (x * CELL, board.bottom))
            for y in range(ROWS + 1):
                pygame.draw.line(surf, GRID, (0, HUD_H + y * CELL), (WIDTH, HUD_H + y * CELL))
        pygame.draw.rect(surf, WALL, board, 2)

        for c in self.obstacles:
            r = cell_rect(c)
            pygame.draw.rect(surf, WALL, r)
            pygame.draw.rect(surf, (60, 64, 80), r, 2)
            pygame.draw.line(surf, (60, 64, 80), (r.x, r.centery), (r.right, r.centery))

        if self.food:
            r = cell_rect(self.food.cell, 3)
            pygame.draw.ellipse(surf, self.food.color, r)
            label = self.font_s.render(str(self.food.value), True, (20, 20, 20))
            surf.blit(label, label.get_rect(center=r.center))
            if self.food.expires:
                left = (self.food.expires - now) / (self.food.expires - self.food.born)
                pygame.draw.arc(surf, WHITE, cell_rect(self.food.cell, 0), 1.57,
                                1.57 + 6.283 * max(0.0, left), 2)

        if self.poison and not self._blinking(self.poison, now):
            r = cell_rect(self.poison.cell, 3)
            pygame.draw.ellipse(surf, POISON_COLOR, r)
            pygame.draw.line(surf, (255, 180, 180), (r.x + 5, r.y + 5), (r.right - 5, r.bottom - 5), 2)
            pygame.draw.line(surf, (255, 180, 180), (r.right - 5, r.y + 5), (r.x + 5, r.bottom - 5), 2)

        if self.powerup and not self._blinking(self.powerup, now):
            color = POWERUPS[self.powerup.kind][0]
            r = cell_rect(self.powerup.cell, 1)
            pygame.draw.rect(surf, color, r, border_radius=6)
            letter = {"speed": ">>", "slow": "<<", "shield": "S"}[self.powerup.kind]
            t = self.font_s.render(letter, True, (20, 20, 20))
            surf.blit(t, t.get_rect(center=r.center))

        dark = tuple(max(0, c - 50) for c in self.color)
        for i, seg in enumerate(self.snake):
            r = cell_rect(seg, 1)
            pygame.draw.rect(surf, self.color if i == 0 else (self.color if i % 2 else dark), r,
                             border_radius=6 if i == 0 else 4)
        if self.snake:
            head = cell_rect(self.snake[0])
            dx, dy = self.direction
            for side in (-1, 1):
                ex = head.centerx + dx * 5 + dy * side * 5
                ey = head.centery + dy * 5 + dx * side * 5
                pygame.draw.circle(surf, WHITE, (ex, ey), 3)
                pygame.draw.circle(surf, (0, 0, 0), (ex, ey), 1)
            if self.shield:
                pygame.draw.circle(surf, (60, 210, 255), head.center, CELL, 2)

        self.draw_hud(surf, now)

        for i, (text, color, _until) in enumerate(self.messages):
            img = self.font_m.render(text, True, color)
            surf.blit(img, img.get_rect(center=(WIDTH // 2, HUD_H + 40 + i * 30)))

        if self.over:
            shade = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 140))
            surf.blit(shade, (0, 0))
            img = self.font_l.render("GAME OVER", True, (235, 70, 70))
            surf.blit(img, img.get_rect(center=(WIDTH // 2, HUD_H + ROWS * CELL // 2 - 20)))
            img = self.font_m.render(self.reason, True, WHITE)
            surf.blit(img, img.get_rect(center=(WIDTH // 2, HUD_H + ROWS * CELL // 2 + 25)))

    @staticmethod
    def _blinking(item, now):
        return item.expires - now < 2000 and (now // 150) % 2 == 0

    def draw_hud(self, surf, now):
        pygame.draw.rect(surf, (12, 14, 22), (0, 0, WIDTH, HUD_H))
        best = max(self.best, self.score)
        surf.blit(self.font_m.render(f"Score {self.score}", True, ACCENT), (12, 8))
        surf.blit(self.font_m.render(f"Level {self.level}", True, WHITE), (12, 36))
        surf.blit(self.font_m.render(f"Best {best}", True, (120, 220, 255)), (150, 8))
        surf.blit(self.font_s.render(f"{self.username} · length {len(self.snake)}", True, GREY),
                  (150, 40))

        x = 380
        if self.effect:
            kind, ends = self.effect
            color, label = POWERUPS[kind]
            secs = max(0, ends - now) / 1000
            surf.blit(self.font_s.render(f"{label} {secs:.1f}s", True, color), (x, 10))
            pygame.draw.rect(surf, (50, 50, 60), (x, 30, 120, 6), border_radius=3)
            pygame.draw.rect(surf, color, (x, 30, int(120 * secs * 1000 / EFFECT_MS), 6),
                             border_radius=3)
        if self.shield:
            surf.blit(self.font_s.render("Shield ready", True, POWERUPS["shield"][0]), (x, 42))

