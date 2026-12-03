import sys

import pygame

import ui
from config import WIDTH, HEIGHT, FPS, load_settings
from db import Database
from game import SnakeGame, SoundBank


def run_game(screen, clock, settings, sounds, username, best):
    game = SnakeGame(settings, sounds, username, best, pygame.time.get_ticks())
    paused = False
    pause_started = 0
    while True:
        now = pygame.time.get_ticks()
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return None, "quit"
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    return None, "menu"
                if e.key == pygame.K_p and not game.over:
                    paused = not paused
                    if paused:
                        pause_started = now
                    else:
                        game.shift_timers(now - pause_started)
                elif not paused:
                    game.handle_key(e.key)
        if not paused:
            game.update(now)
        game.draw(screen, now)
        if paused:
            ui.draw_pause(screen)
        pygame.display.flip()
        clock.tick(FPS)
        if game.over and now - game.over_at > 900:
            return game, "over"


def main():
    pygame.mixer.pre_init(22050, -16, 1, 512)
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Snake — TSIS 4")
    clock = pygame.time.Clock()

    settings = load_settings()
    sounds = SoundBank(settings["sound"])
    db = Database()

    username = ""
    state = "menu"
    while state != "quit":
        if state == "menu":
            state, username = ui.main_menu(screen, clock, db, username, settings, sounds)
        elif state == "leaderboard":
            state = ui.leaderboard_screen(screen, clock, db.top10(), db.ok)
        elif state == "settings":
            state = ui.settings_screen(screen, clock, settings, sounds)
        elif state == "play":
            if not db.ok:
                db.connect()
            best = db.personal_best(username)
            game, state = run_game(screen, clock, settings, sounds, username, best)
            if game is not None:
                saved = db.save_result(username, game.score, game.level)
                result = {"username": username, "score": game.score, "level": game.level,
                          "best": max(best, game.score), "new_best": game.score > best,
                          "saved": saved, "reason": game.reason}
                choice = ui.game_over_screen(screen, clock, result)
                state = {"retry": "play", "menu": "menu"}.get(choice, "quit")

    db.close()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()

