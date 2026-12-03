import sys

import pygame

import ui
from persistence import load_settings, save_settings, load_leaderboard, add_score
from racer import RacerGame, SoundBank, WIDTH, HEIGHT, FPS


def run_race(screen, clock, settings, sounds, name):
    game = RacerGame(settings, sounds, name)
    paused = False
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return None, "quit"
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_p and not game.over:
                    paused = not paused
                elif e.key == pygame.K_ESCAPE:
                    return None, "menu"  
        if not paused:
            game.update(pygame.key.get_pressed())
        game.draw(screen)
        if paused:
            ui.draw_pause(screen)
        pygame.display.flip()
        clock.tick(FPS)
        if game.over and game.end_timer > int(1.2 * FPS):  
            return game.result(), "over"


def main():
    pygame.mixer.pre_init(22050, -16, 1, 512)
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Racer — TSIS 3")
    clock = pygame.time.Clock()

    settings = load_settings()           
    sounds = SoundBank(settings["sound"])  

    def apply_settings(new_settings):
        save_settings(new_settings)
        sounds.enabled = new_settings["sound"]

    state = "menu"
    name = settings.get("player_name", "")
    while state != "quit":
        if state == "menu":
            state = ui.main_menu(screen, clock, sounds)
        elif state == "settings":
            state = ui.settings_screen(screen, clock, settings, apply_settings)
        elif state == "leaderboard":
            state = ui.leaderboard_screen(screen, clock, load_leaderboard())
        elif state == "play":
            entered = ui.name_entry(screen, clock, name)
            if entered is None:
                state = "menu"
                continue
            name = entered
            settings["player_name"] = name
            save_settings(settings)
            state = "race"
        elif state == "race":
            result, state = run_race(screen, clock, settings, sounds, name)
            if result is not None:
                rank = add_score(result["name"], result["score"], result["distance"], result["coins"])
                choice = ui.game_over_screen(screen, clock, result, rank)
                state = {"retry": "race", "menu": "menu"}.get(choice, "quit")

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()

