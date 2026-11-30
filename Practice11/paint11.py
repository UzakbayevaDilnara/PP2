import math
import sys

import pygame

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

SIZES = [2, 5, 10]

SHAPE_TOOLS = {"Rect", "Circle", "Square", "R-Tri", "Eq-Tri", "Rhombus"}


def shape_points(tool, start, end):
    x0, y0 = start
    x1, y1 = end

    if tool == "R-Tri":
        return [(x0, y0), (x0, y1), (x1, y1)]

    if tool == "Eq-Tri":
        base = x1 - x0
        h = abs(base) * math.sqrt(3) / 2
        apex_y = y1 - h if y0 <= y1 else y1 + h
        return [(x0, y1), (x1, y1), ((x0 + x1) / 2, apex_y)]

    if tool == "Rhombus":
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        return [(mx, y0), (x1, my), (mx, y1), (x0, my)]

    return []


def draw_shape(surf, tool, color, start, end, width):
    x0, y0 = start
    x1, y1 = end

    if tool == "Rect":
        rect = pygame.Rect(min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0))
        pygame.draw.rect(surf, color, rect, width)

    elif tool == "Square":
        side = min(abs(x1 - x0), abs(y1 - y0))
        sx = x0 if x1 >= x0 else x0 - side
        sy = y0 if y1 >= y0 else y0 - side
        pygame.draw.rect(surf, color, pygame.Rect(sx, sy, side, side), width)

    elif tool == "Circle":
        radius = int(math.hypot(x1 - x0, y1 - y0))
        if radius > 0:
            pygame.draw.circle(surf, color, start, radius, width)

    elif tool in ("R-Tri", "Eq-Tri", "Rhombus"):
        pygame.draw.polygon(surf, color, shape_points(tool, start, end), width)


def draw_stroke(surf, color, p0, p1, width):
    pygame.draw.line(surf, color, p0, p1, width)
    if width > 2:
        pygame.draw.circle(surf, color, p1, width // 2)

pygame.init()

WIDTH, HEIGHT = 1000, 720
TOOLBAR_H = 104
CANVAS_W, CANVAS_H = WIDTH, HEIGHT - TOOLBAR_H
FPS = 60

GRAY = (225, 225, 225)
DARK = (70, 70, 70)
HILITE = (120, 180, 255)

PALETTE = [
    (0, 0, 0), (255, 255, 255), (128, 128, 128), (200, 0, 0),
    (255, 120, 0), (255, 220, 0), (0, 170, 0), (0, 200, 200),
    (0, 90, 220), (120, 0, 200), (230, 80, 160), (130, 80, 30),
]

TOOLS = [
    ("Pencil", pygame.K_p), ("Rect", pygame.K_r), ("Circle", pygame.K_c),
    ("Eraser", pygame.K_x),
    ("Square", pygame.K_s), ("R-Tri", pygame.K_t), ("Eq-Tri", pygame.K_e),
    ("Rhombus", pygame.K_h),
]

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Paint")
clock = pygame.time.Clock()
ui_font = pygame.font.SysFont("arial", 15)
small_font = pygame.font.SysFont("arial", 13)

BTN_W, BTN_H, BTN_GAP = 78, 32, 4
tool_rects = [
    pygame.Rect(6 + i * (BTN_W + BTN_GAP), 6, BTN_W, BTN_H)
    for i in range(len(TOOLS))
]
SWATCH = 30
palette_rects = [
    pygame.Rect(6 + i * (SWATCH + 4), 46, SWATCH, SWATCH)
    for i in range(len(PALETTE))
]
size_rects = [pygame.Rect(520 + i * 46, 44, 40, 34) for i in range(3)]
cur_color_rect = pygame.Rect(720, 44, 34, 34)

canvas = pygame.Surface((CANVAS_W, CANVAS_H))
canvas.fill(WHITE)
history = []

tool = "Pencil"
color = BLACK
size_idx = 1
dragging = False
start_pos = None
last_pos = None


def push_history():
    history.append(canvas.copy())
    if len(history) > 20:
        history.pop(0)


def to_canvas(pos):
    return pos[0], pos[1] - TOOLBAR_H


def clamp_to_canvas(pos):
    return (max(0, min(CANVAS_W - 1, pos[0])),
            max(0, min(CANVAS_H - 1, pos[1])))


def in_canvas(pos):
    return pos[1] >= TOOLBAR_H


def handle_toolbar_click(pos):
    global tool, color, size_idx
    for r, (name, _) in zip(tool_rects, TOOLS):
        if r.collidepoint(pos):
            tool = name
            return
    for r, c in zip(palette_rects, PALETTE):
        if r.collidepoint(pos):
            color = c
            return
    for i, r in enumerate(size_rects):
        if r.collidepoint(pos):
            size_idx = i
            return


def stroke_width():
    return SIZES[size_idx] * (3 if tool == "Eraser" else 1)


def draw_toolbar():
    pygame.draw.rect(screen, GRAY, (0, 0, WIDTH, TOOLBAR_H))
    pygame.draw.line(screen, DARK, (0, TOOLBAR_H - 1), (WIDTH, TOOLBAR_H - 1))

    for r, (name, key) in zip(tool_rects, TOOLS):
        active = name == tool
        pygame.draw.rect(screen, HILITE if active else WHITE, r, border_radius=4)
        pygame.draw.rect(screen, DARK, r, 2 if active else 1, border_radius=4)
        label = ui_font.render(name, True, BLACK)
        screen.blit(label, label.get_rect(center=(r.centerx, r.centery - 4)))
        hint = small_font.render(pygame.key.name(key).upper(), True, DARK)
        screen.blit(hint, hint.get_rect(center=(r.centerx, r.bottom - 7)))

    for r, c in zip(palette_rects, PALETTE):
        pygame.draw.rect(screen, c, r)
        pygame.draw.rect(screen, HILITE if c == color else DARK, r,
                         3 if c == color else 1)

    for i, r in enumerate(size_rects):
        active = i == size_idx
        pygame.draw.rect(screen, HILITE if active else WHITE, r, border_radius=4)
        pygame.draw.rect(screen, DARK, r, 2 if active else 1, border_radius=4)
        pygame.draw.circle(screen, BLACK, r.center, SIZES[i] // 2 + 1)
        n = small_font.render(str(i + 1), True, DARK)
        screen.blit(n, (r.x + 3, r.y + 1))

    screen.blit(ui_font.render("Size:", True, BLACK), (470, 52))
    screen.blit(ui_font.render("Color:", True, BLACK), (668, 52))
    pygame.draw.rect(screen, color, cur_color_rect)
    pygame.draw.rect(screen, BLACK, cur_color_rect, 2)

    info = f"Tool: {tool}   Size: {SIZES[size_idx]} px   [1/2/3] size   [Ctrl+Z] undo"
    screen.blit(ui_font.render(info, True, BLACK), (8, 84))


def render():
    screen.fill(WHITE)
    view = canvas

    if dragging and tool in SHAPE_TOOLS and start_pos and last_pos:
        view = canvas.copy()
        draw_shape(view, tool, color, start_pos, last_pos, SIZES[size_idx])

    screen.blit(view, (0, TOOLBAR_H))
    draw_toolbar()
    pygame.display.flip()


def main():
    global tool, color, size_idx, dragging, start_pos, last_pos

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                ctrl = event.mod & pygame.KMOD_CTRL

                if ctrl and event.key == pygame.K_z:
                    if history:
                        canvas.blit(history.pop(), (0, 0))
                    continue

                if event.key == pygame.K_1:
                    size_idx = 0
                elif event.key == pygame.K_2:
                    size_idx = 1
                elif event.key == pygame.K_3:
                    size_idx = 2
                elif event.key == pygame.K_ESCAPE:
                    dragging = False
                else:
                    for name, key in TOOLS:
                        if event.key == key:
                            tool = name

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if not in_canvas(event.pos):
                    handle_toolbar_click(event.pos)
                    continue
                cpos = to_canvas(event.pos)

                if tool in ("Pencil", "Eraser"):
                    push_history()
                    dragging = True
                    last_pos = cpos
                    col = WHITE if tool == "Eraser" else color
                    pygame.draw.circle(canvas, col, cpos, max(1, stroke_width() // 2))
                else:
                    dragging = True
                    start_pos = cpos
                    last_pos = cpos

            elif event.type == pygame.MOUSEMOTION and dragging:
                cpos = clamp_to_canvas(to_canvas(event.pos))
                if tool in ("Pencil", "Eraser"):
                    col = WHITE if tool == "Eraser" else color
                    draw_stroke(canvas, col, last_pos, cpos, stroke_width())
                last_pos = cpos

            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                if dragging and tool in SHAPE_TOOLS and start_pos:
                    push_history()
                    end = clamp_to_canvas(to_canvas(event.pos))
                    draw_shape(canvas, tool, color, start_pos, end, SIZES[size_idx])
                dragging = False
                start_pos = None

        render()
        clock.tick(FPS)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
