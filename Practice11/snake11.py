import random

import pygame
from pygame.locals import *

pygame.init()

WIDTH, HEIGHT = 600, 400
CELL = 10
FOODS_PER_LEVEL = 3
BASE_FPS = 5
FPS_STEP = 2
FOOD_LIFETIME = 7000

FOOD_COLORS = {
    1: (200, 120, 0),
    2: (0, 120, 220),
    3: (180, 0, 180),
}

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Snake")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 20)
small_font = pygame.font.SysFont("arial", 16)

SNAKE_COLOR = (50, 200, 50)
HEAD_COLOR = (20, 130, 20)

wall_rect = pygame.Rect(200, 200, 60, 60)


def create_food(segments):
    while True:
        x = random.randrange(0, WIDTH, CELL)
        y = random.randrange(0, HEIGHT, CELL)
        food_rect = pygame.Rect(x, y, CELL, CELL)
        on_snake = [x, y] in segments
        on_wall = food_rect.colliderect(wall_rect)
        if not on_snake and not on_wall:
            break

    # Task 1: Randomly generating food with different weights
    weight = random.choices([1, 2, 3], weights=[60, 30, 10])[0]
    spawn_time = pygame.time.get_ticks()
    return [x, y, weight, spawn_time]


def show_game_over(reason, score, level):
    screen.fill((125, 20, 20))
    lines = ["Game Over! " + reason,
             "Score: " + str(score) + "   Level: " + str(level)]
    for i, line in enumerate(lines):
        text = font.render(line, True, (255, 255, 255))
        screen.blit(text, text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 15 + i * 30)))
    pygame.display.flip()
    pygame.time.delay(3000)


segments = [[50, 50], [60, 50], [70, 50], [80, 50]]
direction = "r"
next_dir = "r"
opposite = {"r": "l", "l": "r", "u": "d", "d": "u"}
keys_to_dir = {K_UP: "u", K_DOWN: "d", K_LEFT: "l", K_RIGHT: "r"}

food = create_food(segments)
score = 0
level = 1
pending_growth = 0
foods_eaten = 0

running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key in keys_to_dir and keys_to_dir[event.key] != opposite[direction]:
                next_dir = keys_to_dir[event.key]

    direction = next_dir

    head_x, head_y = segments[-1]
    if direction == "r":
        head_x += CELL
    elif direction == "l":
        head_x -= CELL
    elif direction == "u":
        head_y -= CELL
    elif direction == "d":
        head_y += CELL
    new_head = [head_x, head_y]

    hit_border = head_x < 0 or head_x + CELL > WIDTH or head_y < 0 or head_y + CELL > HEIGHT
    hit_wall = pygame.Rect(head_x, head_y, CELL, CELL).colliderect(wall_rect)
    hit_self = new_head in segments[1:]

    if hit_border or hit_wall or hit_self:
        if hit_border:
            reason = "You hit the border."
        elif hit_wall:
            reason = "You hit the wall."
        else:
            reason = "You bit yourself."
        show_game_over(reason, score, level)
        running = False
        continue

    segments.append(new_head)
    if new_head == [food[0], food[1]]:
        score += food[2]
        pending_growth += food[2]
        foods_eaten += 1
        food = create_food(segments)

        if foods_eaten % FOODS_PER_LEVEL == 0:
            level += 1

    if pending_growth > 0:
        pending_growth -= 1
    else:
        segments.pop(0)

    # Task 2: Foods which are disappearing after some time(timer)
    time_left = FOOD_LIFETIME - (pygame.time.get_ticks() - food[3])
    if time_left <= 0:
        food = create_food(segments)
        time_left = FOOD_LIFETIME

    fps = BASE_FPS + (level - 1) * FPS_STEP

    screen.fill((255, 255, 255))
    pygame.draw.rect(screen, (110, 110, 110), wall_rect)
    pygame.draw.rect(screen, (60, 60, 60), wall_rect, 3)

    for segment in segments[:-1]:
        pygame.draw.rect(screen, SNAKE_COLOR, pygame.Rect(segment[0], segment[1], CELL - 1, CELL - 1))
    pygame.draw.rect(screen, HEAD_COLOR, pygame.Rect(new_head[0], new_head[1], CELL - 1, CELL - 1))

    pygame.draw.rect(screen, FOOD_COLORS[food[2]], pygame.Rect(food[0], food[1], CELL - 1, CELL - 1))

    score_text = font.render("Score: " + str(score), True, (0, 0, 0))
    level_text = font.render("Level: " + str(level), True, (0, 0, 0))
    screen.blit(score_text, (10, 0))
    screen.blit(level_text, (WIDTH - level_text.get_width() - 10, 0))

    info = small_font.render(
        "Food: +" + str(food[2]) + "   disappears in " + str(time_left // 1000 + 1) + " s",
        True, FOOD_COLORS[food[2]])
    screen.blit(info, (10, HEIGHT - 24))

    pygame.display.flip()
    clock.tick(fps)

pygame.quit()
