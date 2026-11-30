import array
import random

import pygame
from pygame.locals import *

pygame.init()

WIDTH, HEIGHT = 300, 600
FPS = 60
CAR_W, CAR_H = 50, 90
MIN_X, MAX_X = 40, 260
START_SPEED = 6
MAX_SPEED = 30
COIN_SPAWN_DELAY = 1500
N = 5
ENEMY_SPEED_STEP = 2

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Racer")
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 18)
big_font = pygame.font.SysFont("arial", 22, bold=True)
coin_font = pygame.font.SysFont("arial", 12, bold=True)

INC_SPEED = pygame.USEREVENT + 1
pygame.time.set_timer(INC_SPEED, 1000)


def make_beep(freq, ms, volume=0.2):
    init = pygame.mixer.get_init()
    if not init:
        return None
    rate, _, channels = init
    samples = array.array("h")
    for i in range(int(rate * ms / 1000)):
        value = int(32767 * volume) * (1 if (i * freq * 2 // rate) % 2 == 0 else -1)
        for _ in range(channels):
            samples.append(value)
    try:
        return pygame.mixer.Sound(buffer=samples.tobytes())
    except pygame.error:
        return None


def play(sound):
    if sound:
        sound.play()


coin_sound = make_beep(1200, 80)
crash_sound = make_beep(150, 400)


def make_car_image(body_color):
    img = pygame.Surface((CAR_W, CAR_H), pygame.SRCALPHA)
    pygame.draw.rect(img, body_color, (4, 0, CAR_W - 8, CAR_H), border_radius=10)
    pygame.draw.rect(img, (170, 220, 255), (10, 18, CAR_W - 20, 22), border_radius=4)
    pygame.draw.rect(img, (170, 220, 255), (12, 62, CAR_W - 24, 12), border_radius=3)
    for y in (10, 62):
        pygame.draw.rect(img, (20, 20, 20), (0, y, 6, 20), border_radius=2)
        pygame.draw.rect(img, (20, 20, 20), (CAR_W - 6, y, 6, 20), border_radius=2)
    return img


class PlayerCar(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.image = make_car_image((30, 90, 220))
        self.rect = self.image.get_rect(center=(WIDTH // 2, HEIGHT - 80))
        self.speed = 6

    def move(self):
        keys = pygame.key.get_pressed()
        if keys[K_a] or keys[K_LEFT]:
            self.rect.centerx -= self.speed
        if keys[K_d] or keys[K_RIGHT]:
            self.rect.centerx += self.speed
        self.rect.centerx = max(MIN_X, min(MAX_X, self.rect.centerx))


class EnemyCar(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.image = make_car_image((200, 30, 30))
        self.rect = self.image.get_rect()
        self.speed = START_SPEED
        self.respawn()

    def respawn(self):
        self.rect.centerx = random.randint(MIN_X, MAX_X)
        self.rect.bottom = -random.randint(0, 200)

    def move(self):
        self.rect.centery += self.speed
        if self.rect.top > HEIGHT:
            self.respawn()
            return True
        return False


class Coin(pygame.sprite.Sprite):
    TYPES = {
        1: (8, (205, 127, 50), (110, 60, 20)),
        2: (11, (200, 200, 210), (100, 100, 110)),
        5: (14, (255, 215, 0), (160, 110, 0)),
    }

    def __init__(self):
        super().__init__()
        self.weight = random.choices([1, 2, 5], weights=[60, 30, 10])[0]
        radius, color, outline = self.TYPES[self.weight]
        self.image = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(self.image, color, (radius, radius), radius)
        pygame.draw.circle(self.image, outline, (radius, radius), radius, 2)
        label = coin_font.render(str(self.weight), True, (0, 0, 0))
        self.image.blit(label, label.get_rect(center=(radius, radius)))
        self.rect = self.image.get_rect()
        self.rect.centerx = random.randint(MIN_X, MAX_X)
        self.rect.bottom = 0

    def move(self, road_speed):
        self.rect.centery += road_speed
        if self.rect.top > HEIGHT:
            self.kill()


class Road:
    def __init__(self):
        self.offset = 0

    def move(self, speed):
        self.offset = (self.offset + speed) % 80

    def draw(self):
        screen.fill((70, 70, 70))
        pygame.draw.rect(screen, (255, 255, 255), (8, 0, 4, HEIGHT))
        pygame.draw.rect(screen, (255, 255, 255), (WIDTH - 12, 0, 4, HEIGHT))
        for lane_x in (100, 200):
            for y in range(-80, HEIGHT, 80):
                pygame.draw.rect(screen, (230, 230, 230), (lane_x - 2, y + self.offset, 4, 40))


def game_over(score, coins_collected):
    play(crash_sound)
    screen.fill((125, 20, 20))
    lines = ["Game Over!", "Score: " + str(score), "Coins: " + str(coins_collected)]
    for i, line in enumerate(lines):
        text = big_font.render(line, True, (255, 255, 255))
        screen.blit(text, text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 30 + i * 32)))
    pygame.display.flip()
    pygame.time.delay(3000)


road = Road()
player = PlayerCar()
enemy = EnemyCar()
coins = pygame.sprite.Group()

score = 0
coins_collected = 0
speedups_done = 0
last_coin_time = pygame.time.get_ticks()
running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == INC_SPEED and enemy.speed < MAX_SPEED:
            enemy.speed += 0.3

    road_speed = enemy.speed * 0.7

    now = pygame.time.get_ticks()
    if now - last_coin_time > COIN_SPAWN_DELAY:
        coin = Coin()
        if not coin.rect.inflate(0, 80).colliderect(enemy.rect):
            coins.add(coin)
        last_coin_time = now

    road.move(road_speed)
    player.move()
    if enemy.move():
        score += 10
    for coin in coins:
        coin.move(road_speed)

    for coin in pygame.sprite.spritecollide(player, coins, True):
        coins_collected += coin.weight
        play(coin_sound)

    while speedups_done < coins_collected // N:
        enemy.speed = min(MAX_SPEED, enemy.speed + ENEMY_SPEED_STEP)
        speedups_done += 1

    hit_enemy = player.rect.inflate(-10, -10).colliderect(enemy.rect.inflate(-10, -10))
    if hit_enemy:
        game_over(score, coins_collected)
        running = False
        continue

    road.draw()
    coins.draw(screen)
    screen.blit(enemy.image, enemy.rect)
    screen.blit(player.image, player.rect)

    score_text = font.render("Score: " + str(score), True, (255, 255, 255))
    screen.blit(score_text, (16, 6))

    coin_text = font.render("Coins: " + str(coins_collected), True, (255, 215, 0))
    screen.blit(coin_text, coin_text.get_rect(topright=(WIDTH - 16, 6)))

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
