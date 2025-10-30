import pygame
import sys
import math
import random
import copy
import time
import json
import os
from datetime import datetime

# Initialize Pygame
pygame.init()
pygame.mixer.init()

# Constants
WIDTH, HEIGHT = 800, 650
LINE_WIDTH = 15
SQUARE_SIZE = 100
SPACE = SQUARE_SIZE // 4
BASE_CIRCLE_RADIUS = SQUARE_SIZE // 3
BASE_CIRCLE_WIDTH = 15
BASE_CROSS_WIDTH = 25

# Colors
COLORS = {
    "bg": (28, 170, 156),
    "line": (23, 145, 135),
    "circle": (239, 231, 200),
    "cross": (66, 66, 66),
    "text": (255, 255, 255),
    "button": (38, 200, 180),
    "button_hover": (48, 220, 200),
    "button_disabled": (150, 150, 150),
    "indicator": (255, 215, 0),
    "win_line": (255, 50, 50),
    "grid_3x3": (23, 145, 135),
    "grid_4x4": (20, 130, 120),
    "grid_5x5": (18, 115, 105)
}

# Fonts
FONT = pygame.font.SysFont(None, 40)
BIG_FONT = pygame.font.SysFont(None, 72)
SMALL_FONT = pygame.font.SysFont(None, 30)

# Setup
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption('Enhanced TIC-TAC-TOE')
clock = pygame.time.Clock()

# Load or create settings


def load_settings():
    default_settings = {
        "sound_effects": True,
        "music_volume": 0.7,
        "sfx_volume": 0.7,
        "color_theme": "default",
        "player1_name": "Player 1",
        "player2_name": "Player 2",
        "ai_name": "AI"
    }

    if os.path.exists("tictactoe_settings.json"):
        try:
            with open("tictactoe_settings.json", "r") as f:
                settings = json.load(f)
                # Ensure all keys exist
                for key in default_settings:
                    if key not in settings:
                        settings[key] = default_settings[key]
                return settings
        except:
            return default_settings
    else:
        return default_settings


def save_settings(settings):
    with open("tictactoe_settings.json", "w") as f:
        json.dump(settings, f)


# Load sounds
SOUNDS = {
    "move": pygame.mixer.Sound(os.path.join('Game_Assets TIC-TAC-TOE', 'Move.wav')),
    "win": pygame.mixer.Sound(os.path.join('Game_Assets TIC-TAC-TOE', 'Game_Win.wav')),
    "draw": pygame.mixer.Sound(os.path.join('Game_Assets TIC-TAC-TOE', 'Game_Draw.wav')),
    "click": pygame.mixer.Sound(os.path.join('Game_Assets TIC-TAC-TOE', 'Click.wav')),
}


# Game State
settings = load_settings()
board = []
BOARD_ROWS, BOARD_COLS = 3, 3 
player = 1
game_over = False
paused = False
winner = None
win_line = None
player1_score = 0
player2_score = 0
mode = None  # "2P" or "AI"
difficulty = "Easy"  # "Easy", "Medium", or "Hard"
first_move = 1  # Who goes first (1 or 2)
# "start_menu", "game", "settings", "history", "board_select", "names"
current_state = "start_menu"
last_hover = None
selected_replay = None
animations = []
board_history = []
move_history = []
game_history = []
player_names = {1: settings["player1_name"],
                2: settings["player2_name"] if mode == "2P" else settings["ai_name"]}

# Initialize the board based on size


def init_board(rows, cols):
    global board, BOARD_ROWS, BOARD_COLS, SQUARE_SIZE
    BOARD_ROWS, BOARD_COLS = rows, cols

    # Adjust square size based on board dimensions
    max_size = min(WIDTH, HEIGHT - 150) // max(rows, cols)
    SQUARE_SIZE = min(max_size, 150)  # Cap at 150px

    board = [[0] * cols for _ in range(rows)]


init_board(3, 3)

# ---------- Animation System ----------


class Animation:
    def __init__(self, duration):
        self.duration = duration
        self.start_time = time.time()

    def update(self):
        elapsed = time.time() - self.start_time
        progress = min(elapsed / self.duration, 1.0)
        done = progress >= 1.0
        return progress, done

    def draw(self, progress):
        pass


class PieceAnimation(Animation):
    def __init__(self, row, col, player):
        super().__init__(0.3)
        self.row = row
        self.col = col
        self.player = player

    def draw(self, progress):
        x = self.col * SQUARE_SIZE + SQUARE_SIZE // 2
        y = self.row * SQUARE_SIZE + SQUARE_SIZE // 2

        if self.player == 1:  # X
            size = SQUARE_SIZE - SPACE * 2
            prog_size = size * progress
            pygame.draw.line(screen, COLORS["cross"],
                             (x - prog_size/2, y - prog_size/2),
                             (x + prog_size/2, y + prog_size/2),
                             round(BASE_CROSS_WIDTH * progress))
            pygame.draw.line(screen, COLORS["cross"],
                             (x - prog_size/2, y + prog_size/2),
                             (x + prog_size/2, y - prog_size/2),
                             round(BASE_CROSS_WIDTH * progress))
        else:  # O
            radius = BASE_CIRCLE_RADIUS * progress
            width = max(1, round(BASE_CIRCLE_WIDTH * progress))
            pygame.draw.circle(screen, COLORS["circle"], (x, y), radius, width)


class WinLineAnimation(Animation):
    def __init__(self, win_type, index, player):
        super().__init__(0.5)
        self.win_type = win_type  # 'row', 'col', 'diag', 'anti_diag'
        self.index = index
        self.player = player

    def draw(self, progress):
        if self.win_type == 'row':
            y = self.index * SQUARE_SIZE + SQUARE_SIZE // 2
            start_x = SPACE
            end_x = BOARD_COLS * SQUARE_SIZE - SPACE
            curr_end_x = start_x + (end_x - start_x) * progress
            pygame.draw.line(
                screen, COLORS["win_line"], (start_x, y), (curr_end_x, y), LINE_WIDTH)
        elif self.win_type == 'col':
            x = self.index * SQUARE_SIZE + SQUARE_SIZE // 2
            start_y = SPACE
            end_y = BOARD_ROWS * SQUARE_SIZE - SPACE
            curr_end_y = start_y + (end_y - start_y) * progress
            pygame.draw.line(
                screen, COLORS["win_line"], (x, start_y), (x, curr_end_y), LINE_WIDTH)
        elif self.win_type == 'diag':
            start_x, start_y = SPACE, SPACE
            end_x = BOARD_COLS * SQUARE_SIZE - SPACE
            end_y = BOARD_ROWS * SQUARE_SIZE - SPACE
            curr_end_x = start_x + (end_x - start_x) * progress
            curr_end_y = start_y + (end_y - start_y) * progress
            pygame.draw.line(
                screen, COLORS["win_line"], (start_x, start_y), (curr_end_x, curr_end_y), LINE_WIDTH)
        elif self.win_type == 'anti_diag':
            start_x = BOARD_COLS * SQUARE_SIZE - SPACE
            start_y = SPACE
            end_x = SPACE
            end_y = BOARD_ROWS * SQUARE_SIZE - SPACE
            curr_end_x = start_x + (end_x - start_x) * progress
            curr_end_y = start_y + (end_y - start_y) * progress
            pygame.draw.line(
                screen, COLORS["win_line"], (start_x, start_y), (curr_end_x, curr_end_y), LINE_WIDTH)

# ---------- Drawing ----------


def draw_board():
    board_width = BOARD_COLS * SQUARE_SIZE
    board_height = BOARD_ROWS * SQUARE_SIZE

    # Center the board horizontally
    board_x = (WIDTH - board_width) // 2
    board_y = 100  # Fixed position from top

    # Draw background for the board area
    pygame.draw.rect(
        screen, COLORS["bg"], (board_x, board_y, board_width, board_height))

    # Draw grid lines
    grid_color = COLORS.get(f"grid_{BOARD_ROWS}x{BOARD_COLS}", COLORS["line"])

    for i in range(1, BOARD_ROWS):
        pygame.draw.line(screen, grid_color,
                         (board_x, board_y + i * SQUARE_SIZE),
                         (board_x + board_width, board_y + i * SQUARE_SIZE),
                         LINE_WIDTH)

    for i in range(1, BOARD_COLS):
        pygame.draw.line(screen, grid_color,
                         (board_x + i * SQUARE_SIZE, board_y),
                         (board_x + i * SQUARE_SIZE, board_y + board_height),
                         LINE_WIDTH)

    return board_x, board_y


def draw_figures(board_x, board_y):
    for row in range(BOARD_ROWS):
        for col in range(BOARD_COLS):
            if board[row][col] == 1:
                x = board_x + col * SQUARE_SIZE + SQUARE_SIZE // 2
                y = board_y + row * SQUARE_SIZE + SQUARE_SIZE // 2
                size = SQUARE_SIZE - SPACE * 2
                pygame.draw.line(screen, COLORS["cross"],
                                 (x - size/2, y - size/2),
                                 (x + size/2, y + size/2),
                                 BASE_CROSS_WIDTH)
                pygame.draw.line(screen, COLORS["cross"],
                                 (x - size/2, y + size/2),
                                 (x + size/2, y - size/2),
                                 BASE_CROSS_WIDTH)
            elif board[row][col] == 2:
                x = board_x + col * SQUARE_SIZE + SQUARE_SIZE // 2
                y = board_y + row * SQUARE_SIZE + SQUARE_SIZE // 2
                pygame.draw.circle(screen, COLORS["circle"],
                                   (x, y),
                                   BASE_CIRCLE_RADIUS,
                                   BASE_CIRCLE_WIDTH)


def draw_scores():
    p1_name = player_names[1]
    p2_name = player_names[2]

    p1 = FONT.render(f"{p1_name}: {player1_score}", True, COLORS["text"])
    p2 = FONT.render(f"{p2_name}: {player2_score}", True, COLORS["text"])

    # Position scores at bottom of screen
    screen.blit(p1, (20, HEIGHT - 80))
    screen.blit(p2, (WIDTH - p2.get_width() - 20, HEIGHT - 80))


def draw_winner():
    if winner:
        winner_name = player_names[winner]
        msg = f"{winner_name} wins!"
    else:
        msg = "It's a draw!"

    shadow_text = BIG_FONT.render(msg, True, (0, 0, 0))
    text = BIG_FONT.render(msg, True, COLORS["text"])

    # Draw shadow effect
    screen.blit(shadow_text, (WIDTH // 2 - text.get_width() //
                2 + 2, HEIGHT // 2 - text.get_height() // 2 + 2))
    screen.blit(text, (WIDTH // 2 - text.get_width() //
                2, HEIGHT // 2 - text.get_height() // 2))


def draw_win_line():
    if win_line:
        win_type, index = win_line
        if win_type == 'row':
            y = index * SQUARE_SIZE + SQUARE_SIZE // 2
            pygame.draw.line(screen, COLORS["win_line"], (SPACE, y),
                             (BOARD_COLS * SQUARE_SIZE - SPACE, y), LINE_WIDTH)
        elif win_type == 'col':
            x = index * SQUARE_SIZE + SQUARE_SIZE // 2
            pygame.draw.line(screen, COLORS["win_line"], (x, SPACE),
                             (x, BOARD_ROWS * SQUARE_SIZE - SPACE), LINE_WIDTH)
        elif win_type == 'diag':
            pygame.draw.line(screen, COLORS["win_line"], (SPACE, SPACE),
                             (BOARD_COLS * SQUARE_SIZE - SPACE,
                              BOARD_ROWS * SQUARE_SIZE - SPACE),
                             LINE_WIDTH)
        elif win_type == 'anti_diag':
            pygame.draw.line(screen, COLORS["win_line"], (BOARD_COLS * SQUARE_SIZE - SPACE, SPACE),
                             (SPACE, BOARD_ROWS * SQUARE_SIZE - SPACE), LINE_WIDTH)


def draw_turn_indicator():
    if not game_over and not paused:
        current_player = player_names[player]
        indicator = FONT.render(
            f"{current_player}'s Turn", True, COLORS["indicator"])
        screen.blit(indicator, (WIDTH // 2 - indicator.get_width() // 2, 50))


def draw_button(text, rect, mouse_pos, disabled=False):
    color = COLORS["button_disabled"] if disabled else (
        COLORS["button_hover"] if rect.collidepoint(
            mouse_pos) else COLORS["button"]
    )

    # Check for hover state change
    global last_hover
    if rect.collidepoint(mouse_pos) and last_hover != rect and not disabled and settings["sound_effects"]:
        last_hover = rect
    elif not rect.collidepoint(mouse_pos) and last_hover == rect:
        last_hover = None

    pygame.draw.rect(screen, color, rect, border_radius=10)
    txt = FONT.render(text, True, (0, 0, 0))
    screen.blit(txt, (rect.centerx - txt.get_width() //
                2, rect.centery - txt.get_height() // 2))


def draw_checkbox(text, rect, checked, mouse_pos):
    # Draw checkbox outline
    box_size = 30
    box_rect = pygame.Rect(rect.x, rect.y, box_size, box_size)
    pygame.draw.rect(screen, COLORS["text"], box_rect, 2, border_radius=5)

    # Draw check if checked
    if checked:
        inner_rect = pygame.Rect(
            box_rect.x + 5, box_rect.y + 5, box_size - 10, box_size - 10)
        pygame.draw.rect(
            screen, COLORS["indicator"], inner_rect, border_radius=3)

    # Draw text
    txt = FONT.render(text, True, COLORS["text"])
    screen.blit(txt, (rect.x + box_size + 10, rect.y +
                box_size // 2 - txt.get_height() // 2))

    return box_rect  # Return the clickable area


def draw_slider(text, rect, value, mouse_pos, dragging=False):
    # Draw text
    txt = FONT.render(text, True, COLORS["text"])
    screen.blit(txt, (rect.x, rect.y - 30))

    # Draw slider track
    track_rect = pygame.Rect(
        rect.x, rect.y + rect.height // 2 - 2, rect.width, 4)
    pygame.draw.rect(screen, COLORS["text"], track_rect)

    # Draw slider handle
    handle_pos = rect.x + int(rect.width * value)
    handle_rect = pygame.Rect(handle_pos - 10, rect.y, 20, rect.height)

    color = COLORS["indicator"] if dragging or handle_rect.collidepoint(
        mouse_pos) else COLORS["button"]
    pygame.draw.rect(screen, color, handle_rect, border_radius=10)

    # Draw value
    val_txt = FONT.render(f"{int(value * 100)}%", True, COLORS["text"])
    screen.blit(val_txt, (rect.x + rect.width + 10, rect.y +
                rect.height // 2 - val_txt.get_height() // 2))

    return handle_rect


def draw_text_input(text, rect, active, value, mouse_pos):
    # Draw box with different color if active
    color = COLORS["button_hover"] if active else COLORS["button"]
    pygame.draw.rect(screen, color, rect, border_radius=5)

    # Draw label
    label = FONT.render(text, True, COLORS["text"])
    screen.blit(label, (rect.x, rect.y - 30))

    # Draw input value
    input_text = FONT.render(value, True, (0, 0, 0))
    screen.blit(input_text, (rect.x + 10, rect.centery -
                input_text.get_height() // 2))

    # Draw cursor if active
    if active and int(time.time() * 2) % 2 == 0:
        cursor_x = rect.x + 10 + input_text.get_width()
        pygame.draw.line(screen, (0, 0, 0),
                         (cursor_x, rect.y + 10),
                         (cursor_x, rect.y + rect.height - 10), 2)


def draw_start_menu(tick):
    screen.fill(COLORS["bg"])
    sine_offset = math.sin(tick * 0.05) * 15
    title = BIG_FONT.render("TIC-TAC-TOE", True, COLORS["text"])
    screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 100 + sine_offset))

    mouse_pos = pygame.mouse.get_pos()

    # Main menu buttons
    btn_2p = pygame.Rect(WIDTH // 2 - 150, 220, 300, 60)
    btn_ai_easy = pygame.Rect(WIDTH // 2 - 150, 300, 300, 60)
    btn_ai_medium = pygame.Rect(WIDTH // 2 - 150, 380, 300, 60)
    btn_ai_hard = pygame.Rect(WIDTH // 2 - 150, 460, 300, 60)
    btn_settings = pygame.Rect(WIDTH // 2 - 150, 540, 140, 60)
    btn_history = pygame.Rect(WIDTH // 2 + 10, 540, 140, 60)

    draw_button("2 Player", btn_2p, mouse_pos)
    draw_button("AI Easy", btn_ai_easy, mouse_pos)
    draw_button("AI Medium", btn_ai_medium, mouse_pos)
    draw_button("AI Hard", btn_ai_hard, mouse_pos)
    draw_button("Settings", btn_settings, mouse_pos)
    draw_button("History", btn_history, mouse_pos)

    return {
        "2p": btn_2p,
        "ai_easy": btn_ai_easy,
        "ai_medium": btn_ai_medium,
        "ai_hard": btn_ai_hard,
        "settings": btn_settings,
        "history": btn_history
    }


def draw_settings_menu():
    screen.fill(COLORS["bg"])
    title = BIG_FONT.render("Settings", True, COLORS["text"])
    screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 50))

    mouse_pos = pygame.mouse.get_pos()

    # Sound settings
    sound_checkbox = draw_checkbox("Sound Effects", pygame.Rect(100, 150, 300, 30),
                                   settings["sound_effects"], mouse_pos)

    # Volume sliders
    music_slider_rect = pygame.Rect(100, 250, 300, 30)
    music_handle = draw_slider("Music Volume", music_slider_rect,
                               settings["music_volume"], mouse_pos)

    sfx_slider_rect = pygame.Rect(100, 350, 300, 30)
    sfx_handle = draw_slider("SFX Volume", sfx_slider_rect,
                             settings["sfx_volume"], mouse_pos)

    # Player names
    btn_names = pygame.Rect(100, 450, 300, 60)
    draw_button("Change Player Names", btn_names, mouse_pos)

    # Back button
    btn_back = pygame.Rect(WIDTH // 2 - 75, 550, 150, 60)
    draw_button("Back", btn_back, mouse_pos)

    return {
        "sound_checkbox": sound_checkbox,
        "music_slider": music_slider_rect,
        "music_handle": music_handle,
        "sfx_slider": sfx_slider_rect,
        "sfx_handle": sfx_handle,
        "names": btn_names,
        "back": btn_back
    }


def draw_names_menu():
    screen.fill(COLORS["bg"])
    title = BIG_FONT.render("Player Names", True, COLORS["text"])
    screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 50))

    mouse_pos = pygame.mouse.get_pos()

    # Name input fields
    p1_rect = pygame.Rect(100, 200, 300, 50)
    draw_text_input("Player 1", p1_rect, name_active == "p1",
                    settings["player1_name"], mouse_pos)

    p2_rect = pygame.Rect(100, 300, 300, 50)
    draw_text_input("Player 2", p2_rect, name_active == "p2",
                    settings["player2_name"], mouse_pos)

    ai_rect = pygame.Rect(100, 400, 300, 50)
    draw_text_input("AI Name", ai_rect, name_active ==
                    "ai", settings["ai_name"], mouse_pos)

    # Back button
    btn_back = pygame.Rect(WIDTH // 2 - 75, 550, 150, 60)
    draw_button("Save & Back", btn_back, mouse_pos)

    return {
        "p1": p1_rect,
        "p2": p2_rect,
        "ai": ai_rect,
        "back": btn_back
    }


def draw_history_menu():
    screen.fill(COLORS["bg"])
    title = BIG_FONT.render("Game History", True, COLORS["text"])
    screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 50))

    mouse_pos = pygame.mouse.get_pos()

    if not game_history:
        no_games = FONT.render("No saved games found", True, COLORS["text"])
        screen.blit(
            no_games, (WIDTH // 2 - no_games.get_width() // 2, HEIGHT // 2))
    else:
        # Draw game history entries (most recent first)
        max_entries = 5
        start_idx = 0
        history_buttons = {}

        for i, game in enumerate(game_history[:max_entries]):
            y_pos = 150 + i * 70
            game_rect = pygame.Rect(100, y_pos, WIDTH - 200, 60)

            # Highlight selected game
            if selected_replay == i:
                pygame.draw.rect(
                    screen, COLORS["indicator"], game_rect, border_radius=10)

            pygame.draw.rect(screen, COLORS["button"] if not game_rect.collidepoint(mouse_pos)
                             else COLORS["button_hover"], game_rect, border_radius=10)

            # Format timestamp
            timestamp = datetime.fromtimestamp(
                game["timestamp"]).strftime("%Y-%m-%d %H:%M")

            # Game info
            mode_text = f"AI ({game['difficulty']})" if game["mode"] == "AI" else "2 Players"
            result_text = f"{game['winner_name']} won" if game["winner"] else "Draw"
            size_text = f"{game['rows']}x{game['cols']}"

            game_text = FONT.render(f"{timestamp} - {mode_text} - {size_text} - {result_text}",
                                    True, (0, 0, 0))
            screen.blit(game_text, (game_rect.x + 20,
                        game_rect.centery - game_text.get_height() // 2))

            history_buttons[i] = game_rect

    # Action buttons
    btn_replay = pygame.Rect(WIDTH // 2 - 160, 550, 150, 60)
    btn_back = pygame.Rect(WIDTH // 2 + 10, 550, 150, 60)

    draw_button("Replay", btn_replay, mouse_pos,
                disabled=selected_replay is None)
    draw_button("Back", btn_back, mouse_pos)

    return {
        "history": history_buttons if "history_buttons" in locals() else {},
        "replay": btn_replay,
        "back": btn_back
    }


def draw_board_select():
    screen.fill(COLORS["bg"])
    title = BIG_FONT.render("Select Board Size", True, COLORS["text"])
    screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 50))

    mouse_pos = pygame.mouse.get_pos()

    # Board size options
    btn_3x3 = pygame.Rect(WIDTH // 2 - 150, 200, 300, 60)
    btn_4x4 = pygame.Rect(WIDTH // 2 - 150, 300, 300, 60)
    btn_5x5 = pygame.Rect(WIDTH // 2 - 150, 400, 300, 60)

    # First move options
    first_move_text = FONT.render("First Move:", True, COLORS["text"])
    screen.blit(first_move_text, (100, 500))

    btn_p1_first = pygame.Rect(300, 485, 150, 50)
    btn_p2_first = pygame.Rect(470, 485, 150, 50)

    btn_color_p1 = COLORS["button_hover"] if first_move == 1 else COLORS["button"]
    btn_color_p2 = COLORS["button_hover"] if first_move == 2 else COLORS["button"]

    if btn_p1_first.collidepoint(mouse_pos) and first_move != 1:
        btn_color_p1 = COLORS["button_hover"]
    if btn_p2_first.collidepoint(mouse_pos) and first_move != 2:
        btn_color_p2 = COLORS["button_hover"]

    pygame.draw.rect(screen, btn_color_p1, btn_p1_first, border_radius=10)
    pygame.draw.rect(screen, btn_color_p2, btn_p2_first, border_radius=10)

    p1_text = FONT.render(player_names[1], True, (0, 0, 0))
    p2_text = FONT.render(player_names[2], True, (0, 0, 0))

    screen.blit(p1_text, (btn_p1_first.centerx - p1_text.get_width() // 2,
                          btn_p1_first.centery - p1_text.get_height() // 2))
    screen.blit(p2_text, (btn_p2_first.centerx - p2_text.get_width() // 2,
                          btn_p2_first.centery - p2_text.get_height() // 2))

    # Back button
    btn_back = pygame.Rect(WIDTH // 2 - 75, 570, 150, 60)

    draw_button("3x3", btn_3x3, mouse_pos)
    draw_button("4x4", btn_4x4, mouse_pos)
    draw_button("5x5", btn_5x5, mouse_pos)
    draw_button("Back", btn_back, mouse_pos)

    return {
        "3x3": btn_3x3,
        "4x4": btn_4x4,
        "5x5": btn_5x5,
        "p1_first": btn_p1_first,
        "p2_first": btn_p2_first,
        "back": btn_back
    }


def draw_pause_menu():
    # Semi-transparent overlay
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    screen.blit(overlay, (0, 0))

    # Pause menu title
    title = BIG_FONT.render("PAUSED", True, COLORS["text"])
    screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 150))

    mouse_pos = pygame.mouse.get_pos()

    # Buttons
    btn_resume = pygame.Rect(WIDTH // 2 - 100, 250, 200, 60)
    btn_restart = pygame.Rect(WIDTH // 2 - 100, 330, 200, 60)
    btn_main_menu = pygame.Rect(WIDTH // 2 - 100, 410, 200, 60)

    draw_button("Resume", btn_resume, mouse_pos)
    draw_button("Restart", btn_restart, mouse_pos)
    draw_button("Main Menu", btn_main_menu, mouse_pos)

    return {
        "resume": btn_resume,
        "restart": btn_restart,
        "main_menu": btn_main_menu
    }


def draw_main_menu_button(mouse_pos):
    pause_btn = pygame.Rect(WIDTH - 110, 10, 100, 40)
    draw_button("Pause", pause_btn, mouse_pos)
    return pause_btn

# ---------- Game Logic ----------


def mark_square(row, col, player):
    board[row][col] = player
    move_history.append((row, col, player))

    # Add animation
    animations.append(PieceAnimation(row, col, player))

    # Play sound
    if settings["sound_effects"]:
        SOUNDS["move"].play()


def available_square(row, col):
    return 0 <= row < BOARD_ROWS and 0 <= col < BOARD_COLS and board[row][col] == 0


def is_board_full():
    return all(board[r][c] != 0 for r in range(BOARD_ROWS) for c in range(BOARD_COLS))


def check_win(player):
    # Check rows
    for row in range(BOARD_ROWS):
        if all(board[row][c] == player for c in range(BOARD_COLS)):
            return True, ('row', row)

    # Check columns
    for col in range(BOARD_COLS):
        if all(board[r][col] == player for r in range(BOARD_ROWS)):
            return True, ('col', col)

    # Check diagonal (only if board is square)
    if BOARD_ROWS == BOARD_COLS:
        if all(board[i][i] == player for i in range(BOARD_ROWS)):
            return True, ('diag', 0)

        if all(board[i][BOARD_COLS-1-i] == player for i in range(BOARD_ROWS)):
            return True, ('anti_diag', 0)

    return False, None


def restart_game():
    global board, player, game_over, winner, win_line, paused, animations, move_history
    board = [[0] * BOARD_COLS for _ in range(BOARD_ROWS)]
    player = first_move
    game_over = False
    paused = False
    winner = None
    win_line = None
    animations = []
    move_history = []


def save_game_history():
    if len(move_history) > 0:  # Only save games with moves
        game_data = {
            "timestamp": time.time(),
            "mode": mode,
            "difficulty": difficulty if mode == "AI" else None,
            "rows": BOARD_ROWS,
            "cols": BOARD_COLS,
            "moves": move_history.copy(),
            "winner": winner,
            "winner_name": player_names[winner] if winner else None,
            "player_names": player_names.copy()
        }

        # Add to beginning (most recent first)
        game_history.insert(0, game_data)

        # Limit history size
        if len(game_history) > 10:
            game_history.pop()


def ai_move():
    if difficulty == "Easy":
        ai_easy()
    elif difficulty == "Medium":
        ai_medium()
    else:
        ai_hard()

    is_win, line = check_win(2)
    if is_win:
        handle_win(2, line)
    elif is_board_full():
        handle_draw()
    else:
        global player
        player = 1


def ai_easy():
    empty = [(r, c) for r in range(BOARD_ROWS)
             for c in range(BOARD_COLS) if board[r][c] == 0]
    if empty:
        row, col = random.choice(empty)
        mark_square(row, col, 2)


def ai_medium():
    # Check if AI can win in one move
    for r in range(BOARD_ROWS):
        for c in range(BOARD_COLS):
            if board[r][c] == 0:
                board[r][c] = 2
                is_win, _ = check_win(2)
                board[r][c] = 0

                if is_win:
                    mark_square(r, c, 2)
                    return

    # Block player from winning
    for r in range(BOARD_ROWS):
        for c in range(BOARD_COLS):
            if board[r][c] == 0:
                board[r][c] = 1
                is_win, _ = check_win(1)
                board[r][c] = 0

                if is_win:
                    mark_square(r, c, 2)
                    return

    # Otherwise make a random move
    ai_easy()


def ai_hard():
    if BOARD_ROWS * BOARD_COLS > 16:  # For 5x5 or larger, use medium difficulty
        ai_medium()
        return

    best_score = -float('inf')
    best_move = None

    # On larger boards, limit search depth
    max_depth = 9 if BOARD_ROWS * BOARD_COLS <= 9 else 5

    for r in range(BOARD_ROWS):
        for c in range(BOARD_COLS):
            if board[r][c] == 0:
                board[r][c] = 2
                score = minimax(board, False, 0, max_depth)
                board[r][c] = 0

                if score > best_score:
                    best_score = score
                    best_move = (r, c)

    if best_move:
        mark_square(*best_move, 2)


def minimax(b, is_maximizing, depth, max_depth):
    is_win, _ = check_win(2)
    if is_win:
        return 10 - depth

    is_win, _ = check_win(1)
    if is_win:
        return depth - 10

    if is_board_full() or depth >= max_depth:
        return 0

    if is_maximizing:
        best = -float('inf')
        for r in range(BOARD_ROWS):
            for c in range(BOARD_COLS):
                if b[r][c] == 0:
                    b[r][c] = 2
                    score = minimax(b, False, depth + 1, max_depth)
                    b[r][c] = 0
                    best = max(best, score)
        return best
    else:
        best = float('inf')
        for r in range(BOARD_ROWS):
            for c in range(BOARD_COLS):
                if b[r][c] == 0:
                    b[r][c] = 1
                    score = minimax(b, True, depth + 1, max_depth)
                    b[r][c] = 0
                    best = min(best, score)
        return best


def handle_win(winning_player, line_info):
    global game_over, winner, win_line, player1_score, player2_score

    game_over = True
    winner = winning_player
    win_line = line_info

    # Add win line animation
    animations.append(WinLineAnimation(
        line_info[0], line_info[1], winning_player))

    # Update scores
    if winning_player == 1:
        player1_score += 1
    else:
        player2_score += 1

    # Play win sound
    if settings["sound_effects"]:
        SOUNDS["win"].play()

    # Save to history
    save_game_history()


def handle_draw():
    global game_over, winner

    game_over = True
    winner = None

    # Play draw sound
    if settings["sound_effects"]:
        SOUNDS["draw"].play()

    # Save to history
    save_game_history()


def replay_game(game_data):
    global board, BOARD_ROWS, BOARD_COLS, game_over, winner, player, win_line, player_names

    # Set up board
    BOARD_ROWS = game_data["rows"]
    BOARD_COLS = game_data["cols"]
    init_board(BOARD_ROWS, BOARD_COLS)

    # Reset game state
    board = [[0] * BOARD_COLS for _ in range(BOARD_ROWS)]
    game_over = False
    winner = None
    player = 1
    win_line = None

    # Set player names
    player_names = game_data["player_names"]

    # Play back moves with timing
    return game_data["moves"]


# ---------- Main Loop ----------
tick = 0
dragging_music = False
dragging_sfx = False
name_active = None
replay_mode = False
replay_moves = []
replay_timer = 0
replay_delay = 1.0  # seconds between moves during replay

running = True
while running:
    screen.fill(COLORS["bg"])
    mouse_pos = pygame.mouse.get_pos()

    # Process events
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            save_settings(settings)
            running = False

        # Handle mouse clicks based on current state
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:  # Left click
                if settings["sound_effects"]:
                    SOUNDS["click"].play()

                if current_state == "start_menu":
                    buttons = draw_start_menu(tick)

                    if buttons["2p"].collidepoint(event.pos):
                        mode, current_state = "2P", "board_select"
                        player_names = {
                            1: settings["player1_name"], 2: settings["player2_name"]}
                    elif buttons["ai_easy"].collidepoint(event.pos):
                        mode, difficulty, current_state = "AI", "Easy", "board_select"
                        player_names = {
                            1: settings["player1_name"], 2: settings["ai_name"]}
                    elif buttons["ai_medium"].collidepoint(event.pos):
                        mode, difficulty, current_state = "AI", "Medium", "board_select"
                        player_names = {
                            1: settings["player1_name"], 2: settings["ai_name"]}
                    elif buttons["ai_hard"].collidepoint(event.pos):
                        mode, difficulty, current_state = "AI", "Hard", "board_select"
                        player_names = {
                            1: settings["player1_name"], 2: settings["ai_name"]}
                    elif buttons["settings"].collidepoint(event.pos):
                        current_state = "settings"
                    elif buttons["history"].collidepoint(event.pos):
                        current_state = "history"
                        selected_replay = None

                elif current_state == "settings":
                    elements = draw_settings_menu()

                    if elements["sound_checkbox"].collidepoint(event.pos):
                        settings["sound_effects"] = not settings["sound_effects"]
                    elif elements["music_handle"].collidepoint(event.pos):
                        dragging_music = True
                    elif elements["sfx_handle"].collidepoint(event.pos):
                        dragging_sfx = True
                    elif elements["names"].collidepoint(event.pos):
                        current_state = "names"
                        name_active = None
                    elif elements["back"].collidepoint(event.pos):
                        current_state = "start_menu"
                        save_settings(settings)

                elif current_state == "names":
                    elements = draw_names_menu()

                    if elements["p1"].collidepoint(event.pos):
                        name_active = "p1"
                    elif elements["p2"].collidepoint(event.pos):
                        name_active = "p2"
                    elif elements["ai"].collidepoint(event.pos):
                        name_active = "ai"
                    elif elements["back"].collidepoint(event.pos):
                        current_state = "settings"
                        name_active = None
                    else:
                        name_active = None

                elif current_state == "history":
                    elements = draw_history_menu()

                    for idx, rect in elements["history"].items():
                        if rect.collidepoint(event.pos):
                            selected_replay = idx

                    if elements["replay"].collidepoint(event.pos) and selected_replay is not None:
                        replay_moves = replay_game(
                            game_history[selected_replay])
                        current_state = "game"
                        replay_mode = True
                        replay_timer = time.time()

                    elif elements["back"].collidepoint(event.pos):
                        current_state = "start_menu"

                elif current_state == "board_select":
                    elements = draw_board_select()

                    if elements["3x3"].collidepoint(event.pos):
                        init_board(3, 3)
                        restart_game()
                        current_state = "game"
                    elif elements["4x4"].collidepoint(event.pos):
                        init_board(4, 4)
                        restart_game()
                        current_state = "game"
                    elif elements["5x5"].collidepoint(event.pos):
                        init_board(5, 5)
                        restart_game()
                        current_state = "game"
                    elif elements["p1_first"].collidepoint(event.pos):
                        first_move = 1
                    elif elements["p2_first"].collidepoint(event.pos):
                        first_move = 2
                    elif elements["back"].collidepoint(event.pos):
                        current_state = "start_menu"

                elif current_state == "game":
                    if paused:
                        elements = draw_pause_menu()

                        if elements["resume"].collidepoint(event.pos):
                            paused = False
                        elif elements["restart"].collidepoint(event.pos):
                            restart_game()
                            paused = False
                        elif elements["main_menu"].collidepoint(event.pos):
                            current_state = "start_menu"
                            replay_mode = False
                    else:
                        # Pause button
                        pause_btn = draw_main_menu_button(mouse_pos)
                        if pause_btn.collidepoint(event.pos):
                            paused = True

                        # Game board clicks
                        elif not game_over and not replay_mode:
                            # Calculate board position
                            board_width = BOARD_COLS * SQUARE_SIZE
                            board_x = (WIDTH - board_width) // 2
                            board_y = 100

                            # Check if click is within board
                            if (board_x <= event.pos[0] < board_x + board_width and
                                    board_y <= event.pos[1] < board_y + BOARD_ROWS * SQUARE_SIZE):

                                # Convert screen position to board position
                                col = (event.pos[0] - board_x) // SQUARE_SIZE
                                row = (event.pos[1] - board_y) // SQUARE_SIZE

                                if available_square(row, col):
                                    mark_square(row, col, player)

                                    is_win, line = check_win(player)
                                    if is_win:
                                        handle_win(player, line)
                                    elif is_board_full():
                                        handle_draw()
                                    else:
                                        player = 2 if player == 1 else 1

                                    # AI's turn
                                    if mode == "AI" and player == 2 and not game_over:
                                        # Small delay before AI move
                                        pygame.time.delay(300)
                                        ai_move()

        elif event.type == pygame.MOUSEBUTTONUP:
            dragging_music = False
            dragging_sfx = False

        elif event.type == pygame.KEYDOWN:
            if current_state == "game":
                if event.key == pygame.K_ESCAPE:
                    paused = not paused
                elif event.key == pygame.K_r and not replay_mode:
                    restart_game()

            elif current_state == "names" and name_active:
                if event.key == pygame.K_BACKSPACE:
                    if name_active == "p1":
                        settings["player1_name"] = settings["player1_name"][:-1]
                    elif name_active == "p2":
                        settings["player2_name"] = settings["player2_name"][:-1]
                    elif name_active == "ai":
                        settings["ai_name"] = settings["ai_name"][:-1]
                elif event.key == pygame.K_RETURN:
                    name_active = None
                elif event.unicode.isprintable():
                    if name_active == "p1":
                        if len(settings["player1_name"]) < 15:
                            settings["player1_name"] += event.unicode
                    elif name_active == "p2":
                        if len(settings["player2_name"]) < 15:
                            settings["player2_name"] += event.unicode
                    elif name_active == "ai":
                        if len(settings["ai_name"]) < 15:
                            settings["ai_name"] += event.unicode

    # Update sliders if dragging
    if dragging_music:
        mouse_x = pygame.mouse.get_pos()[0]
        slider_rect = pygame.Rect(100, 250, 300, 30)
        settings["music_volume"] = max(
            0, min(1, (mouse_x - slider_rect.x) / slider_rect.width))

    if dragging_sfx:
        mouse_x = pygame.mouse.get_pos()[0]
        slider_rect = pygame.Rect(100, 350, 300, 30)
        settings["sfx_volume"] = max(
            0, min(1, (mouse_x - slider_rect.x) / slider_rect.width))

        # Update sound volumes
        for sound in SOUNDS.values():
            sound.set_volume(settings["sfx_volume"] *
                             (1 if settings["sound_effects"] else 0))

    # Handle replay mode
    if replay_mode and current_state == "game" and not paused:
        current_time = time.time()
        if replay_moves and current_time - replay_timer >= replay_delay:
            row, col, p = replay_moves.pop(0)
            mark_square(row, col, p)

            # Check win/draw conditions after each move
            is_win, line = check_win(p)
            if is_win:
                handle_win(p, line)
            elif is_board_full():
                handle_draw()
            else:
                player = 2 if p == 1 else 1

            replay_timer = current_time

        if not replay_moves and not game_over:
            replay_mode = False

    # Update animations
    i = 0
    while i < len(animations):
        progress, done = animations[i].update()
        if done:
            animations.pop(i)
        else:
            i += 1

    # Draw current state
    if current_state == "start_menu":
        tick += 1
        draw_start_menu(tick)

    elif current_state == "settings":
        draw_settings_menu()

    elif current_state == "names":
        draw_names_menu()

    elif current_state == "history":
        draw_history_menu()

    elif current_state == "board_select":
        draw_board_select()

    elif current_state == "game":
        # Draw game screen
        board_x, board_y = draw_board()
        draw_figures(board_x, board_y)
        draw_scores()
        draw_turn_indicator()

        # Draw animations
        for anim in animations:
            anim.draw(anim.update()[0])

        if game_over:
            draw_winner()

        if not paused:
            pause_btn = draw_main_menu_button(mouse_pos)
        else:
            draw_pause_menu()

    pygame.display.update()
    clock.tick(60)

pygame.quit()
sys.exit()
