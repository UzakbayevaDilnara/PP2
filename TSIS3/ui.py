import pygame

from racer import WIDTH, HEIGHT, FPS, CAR_COLORS, DIFFICULTY, draw_car

BG = (16, 20, 32)
PANEL = (30, 36, 54)
ACCENT = (255, 200, 0)
WHITE = (255, 255, 255)
GREY = (160, 165, 180)
RED = (235, 70, 70)

_fonts = {}


def font(size):
    if size not in _fonts:
        _fonts[size] = pygame.font.Font(None, size)
    return _fonts[size]


def draw_text(surf, text, size, color=WHITE, **pos):
    img = font(size).render(str(text), True, color)
    rect = img.get_rect(**pos) if pos else img.get_rect()
    surf.blit(img, rect)
    return rect


class Button:
    def __init__(self, text, center, size=(240, 52), color=PANEL):
        self.text = text
        self.rect = pygame.Rect(0, 0, *size)
        self.rect.center = center
        self.color = color

    def draw(self, surf):
        hover = self.rect.collidepoint(pygame.mouse.get_pos())
        base = tuple(min(255, c + 30) for c in self.color) if hover else self.color
        pygame.draw.rect(surf, base, self.rect, border_radius=12)
        pygame.draw.rect(surf, ACCENT if hover else (70, 78, 104), self.rect, 2, border_radius=12)
        draw_text(surf, self.text, 32, WHITE, center=self.rect.center)

    def clicked(self, event):
        return (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                and self.rect.collidepoint(event.pos))


class Backdrop:
    """Animated road used behind every menu."""

    def __init__(self):
        self.t = 0

    def draw(self, surf):
        self.t = (self.t + 3) % 48
        surf.fill(BG)
        pygame.draw.rect(surf, (36, 40, 52), (WIDTH // 2 - 120, 0, 240, HEIGHT))
        for x in (WIDTH // 2 - 40, WIDTH // 2 + 40):
            for i in range(-1, HEIGHT // 48 + 2):
                pygame.draw.rect(surf, (70, 74, 90), (x - 2, i * 48 + self.t, 4, 24))
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((10, 12, 20, 150))
        surf.blit(shade, (0, 0))


backdrop = Backdrop()


def _frame(clock):
    pygame.display.flip()
    clock.tick(FPS)


# ------------------------------------------------------------- main menu
def main_menu(screen, clock, sounds):
    cx = WIDTH // 2
    buttons = {
        "play": Button("Play", (cx, 330)),
        "leaderboard": Button("Leaderboard", (cx, 400)),
        "settings": Button("Settings", (cx, 470)),
        "quit": Button("Quit", (cx, 540)),
    }
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return "quit"
            if e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN:
                sounds.play("click")
                return "play"
            for key, b in buttons.items():
                if b.clicked(e):
                    sounds.play("click")
                    return key
        backdrop.draw(screen)
        draw_text(screen, "RACER", 96, ACCENT, center=(cx, 150))
        draw_text(screen, "Advanced Driving", 32, GREY, center=(cx, 210))
        for b in buttons.values():
            b.draw(screen)
        draw_text(screen, "Arrows / A-D steer  ·  P pause  ·  Esc menu", 22, GREY, center=(cx, HEIGHT - 40))
        _frame(clock)


# ------------------------------------------------------------- name entry
def name_entry(screen, clock, default=""):
    """Returns the entered name, or None if the player backs out."""
    name = default[:14]
    cx = WIDTH // 2
    start = Button("Start", (cx, 440))
    back = Button("Back", (cx, 510))
    box = pygame.Rect(0, 0, 320, 56)
    box.center = (cx, 340)
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return None
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    return None
                if e.key == pygame.K_RETURN and name.strip():
                    return name.strip()
                if e.key == pygame.K_BACKSPACE:
                    name = name[:-1]
                elif e.unicode and e.unicode.isprintable() and len(name) < 14:
                    name += e.unicode
            if start.clicked(e) and name.strip():
                return name.strip()
            if back.clicked(e):
                return None
        backdrop.draw(screen)
        draw_text(screen, "Enter your name", 48, ACCENT, center=(cx, 260))
        pygame.draw.rect(screen, PANEL, box, border_radius=10)
        pygame.draw.rect(screen, ACCENT, box, 2, border_radius=10)
        cursor = "|" if (pygame.time.get_ticks() // 500) % 2 else ""
        draw_text(screen, name + cursor, 40, WHITE, center=box.center)
        if not name.strip():
            draw_text(screen, "Name is used for the leaderboard", 22, GREY, center=(cx, 390))
        start.draw(screen)
        back.draw(screen)
        _frame(clock)


# ------------------------------------------------------------- settings
def settings_screen(screen, clock, settings, on_change):
    """Every change is passed to on_change(settings) at once (saved + applied)."""
    cx = WIDTH // 2
    colors = list(CAR_COLORS)
    diffs = list(DIFFICULTY)
    sound_btn = Button("", (cx, 230), (300, 52))
    col_l, col_r = Button("<", (cx - 120, 360), (52, 52)), Button(">", (cx + 120, 360), (52, 52))
    dif_l, dif_r = Button("<", (cx - 120, 500), (52, 52)), Button(">", (cx + 120, 500), (52, 52))
    back = Button("Back", (cx, 620))

    def cycle(options, current, step):
        i = options.index(current) if current in options else 0
        return options[(i + step) % len(options)]

    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return "quit"
            if (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE) or back.clicked(e):
                return "menu"
            changed = True
            if sound_btn.clicked(e):
                settings["sound"] = not settings["sound"]
            elif col_l.clicked(e) or col_r.clicked(e):
                settings["car_color"] = cycle(colors, settings["car_color"], 1 if col_r.clicked(e) else -1)
            elif dif_l.clicked(e) or dif_r.clicked(e):
                settings["difficulty"] = cycle(diffs, settings["difficulty"], 1 if dif_r.clicked(e) else -1)
            else:
                changed = False
            if changed:
                on_change(settings)

        backdrop.draw(screen)
        draw_text(screen, "Settings", 64, ACCENT, center=(cx, 110))
        draw_text(screen, "Sound", 28, GREY, center=(cx, 190))
        sound_btn.text = "ON" if settings["sound"] else "OFF"
        sound_btn.color = (40, 110, 60) if settings["sound"] else (110, 40, 40)
        sound_btn.draw(screen)

        draw_text(screen, "Car color", 28, GREY, center=(cx, 300))
        car = pygame.Rect(0, 0, 40, 70)
        car.center = (cx, 375)
        draw_car(screen, car, CAR_COLORS.get(settings["car_color"], CAR_COLORS["red"]))
        draw_text(screen, settings["car_color"].title(), 24, WHITE, center=(cx, 425))
        col_l.draw(screen)
        col_r.draw(screen)

        draw_text(screen, "Difficulty", 28, GREY, center=(cx, 460))
        draw_text(screen, settings["difficulty"].title(), 36, WHITE, center=(cx, 500))
        d = DIFFICULTY.get(settings["difficulty"], DIFFICULTY["normal"])
        draw_text(screen, f"Course length {d['race_m']} m", 22, GREY, center=(cx, 540))
        dif_l.draw(screen)
        dif_r.draw(screen)
        back.draw(screen)
        _frame(clock)


# ------------------------------------------------------------- leaderboard
def leaderboard_screen(screen, clock, entries):
    cx = WIDTH // 2
    back = Button("Back", (cx, HEIGHT - 70))
    cols = [(30, "#"), (75, "Name"), (260, "Score"), (360, "Distance")]
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return "quit"
            if (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE) or back.clicked(e):
                return "menu"
        backdrop.draw(screen)
        draw_text(screen, "Top 10", 64, ACCENT, center=(cx, 80))
        panel = pygame.Rect(15, 130, WIDTH - 30, 470)
        pygame.draw.rect(screen, PANEL, panel, border_radius=12)
        for x, title in cols:
            draw_text(screen, title, 26, GREY, topleft=(x, 145))
        pygame.draw.line(screen, (70, 78, 104), (25, 172), (WIDTH - 25, 172), 2)
        if not entries:
            draw_text(screen, "No scores yet — go race!", 28, GREY, center=(cx, 360))
        medal = {0: (255, 215, 0), 1: (200, 200, 215), 2: (205, 127, 50)}
        for i, ent in enumerate(entries[:10]):
            y = 185 + i * 40
            color = medal.get(i, WHITE)
            draw_text(screen, i + 1, 28, color, topleft=(30, y))
            draw_text(screen, str(ent.get("name", "?"))[:14], 28, color, topleft=(75, y))
            draw_text(screen, ent.get("score", 0), 28, color, topleft=(260, y))
            draw_text(screen, f"{ent.get('distance', 0)} m", 28, color, topleft=(360, y))
        back.draw(screen)
        _frame(clock)


# ------------------------------------------------------------- game over
def game_over_screen(screen, clock, result, rank):
    cx = WIDTH // 2
    retry = Button("Retry", (cx, 540))
    menu = Button("Main Menu", (cx, 610))
    title = "FINISHED!" if result["finished"] else "GAME OVER"
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return "quit"
            if retry.clicked(e) or (e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_r)):
                return "retry"
            if menu.clicked(e) or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                return "menu"
        backdrop.draw(screen)
        draw_text(screen, title, 72, ACCENT if result["finished"] else RED, center=(cx, 110))
        draw_text(screen, result["reason"], 26, GREY, center=(cx, 165))
        panel = pygame.Rect(60, 210, WIDTH - 120, 250)
        pygame.draw.rect(screen, PANEL, panel, border_radius=12)
        rows = [("Driver", result["name"]), ("Score", result["score"]),
                ("Distance", f"{result['distance']} m"), ("Coins", result["coins"])]
        for i, (k, v) in enumerate(rows):
            y = 240 + i * 46
            draw_text(screen, k, 32, GREY, topleft=(90, y))
            draw_text(screen, v, 32, WHITE, topright=(WIDTH - 90, y))
        if rank:
            draw_text(screen, f"New leaderboard entry: #{rank}", 28, ACCENT, center=(cx, 430))
        retry.draw(screen)
        menu.draw(screen)
        _frame(clock)


def draw_pause(screen):
    shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    shade.fill((0, 0, 0, 150))
    screen.blit(shade, (0, 0))
    draw_text(screen, "PAUSED", 64, ACCENT, center=(WIDTH // 2, HEIGHT // 2 - 20))
    draw_text(screen, "P to resume  ·  Esc to menu", 28, WHITE, center=(WIDTH // 2, HEIGHT // 2 + 30))

