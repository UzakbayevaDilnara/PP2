import random

import pygame
from pygame.locals import *

pygame.init()

WIDTH, HEIGHT = 600, 400      
CELL = 10                     
FOODS_PER_LEVEL = 3           
BASE_FPS = 5                  
FPS_STEP = 2                  
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Snake")
clock = pygame.time.Clock()   
font = pygame.font.SysFont("arial", 20)

FOOD_COLOR = (200, 120, 0)
SNAKE_COLOR = (50, 200, 50)
HEAD_COLOR = (20, 130, 20)

wall_rect = pygame.Rect(200, 200, 60, 60)

#Task 2: Random food position
def random_food_position(segments):
    while True:
        x = random.randrange(0, WIDTH, CELL)
        y = random.randrange(0, HEIGHT, CELL)
        food_rect = pygame.Rect(x, y, CELL, CELL)
        on_snake = [x, y] in segments
        on_wall = food_rect.colliderect(wall_rect)
        if not on_snake and not on_wall:
            return [x, y]          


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

fruit = random_food_position(segments)
score = 0                     
level = 1                     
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

    # Task 1: Checking for border (wall) collision and whether the snake is leaving the playing area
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
    if new_head == fruit:
        score += 1
        foods_eaten += 1
        fruit = random_food_position(segments)

        # Task 3: Add levels
        if foods_eaten % FOODS_PER_LEVEL == 0:
            level += 1
    else:
        segments.pop(0)                   

    # Task 4: Increase speed when the user passes to the next level
    fps = BASE_FPS + (level - 1) * FPS_STEP

    screen.fill((255, 255, 255))
    pygame.draw.rect(screen, (110, 110, 110), wall_rect)          
    pygame.draw.rect(screen, (60, 60, 60), wall_rect, 3)

    for segment in segments[:-1]:                               
        pygame.draw.rect(screen, SNAKE_COLOR, pygame.Rect(segment[0], segment[1], CELL - 1, CELL - 1))
        pygame.draw.rect(screen, HEAD_COLOR, pygame.Rect(new_head[0], new_head[1], CELL - 1, CELL - 1))  
        pygame.draw.rect(screen, FOOD_COLOR, pygame.Rect(fruit[0], fruit[1], CELL - 1, CELL - 1))       

    # Task 5: Add counter to score and level
    score_text = font.render("Score: " + str(score), True, (0, 0, 0))
    level_text = font.render("Level: " + str(level), True, (0, 0, 0))
    screen.blit(score_text, (10, 0))
    screen.blit(level_text, (WIDTH - level_text.get_width() - 10, 0))

    pygame.display.flip()
    clock.tick(fps)

pygame.quit()
