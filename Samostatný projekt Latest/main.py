import pygame
import random
import math
import sys
import os
import json
import hashlib

pygame.init()
FPS = 60

# === SCREEN / LEVEL (gameplay globals) ===
SCREEN_W, SCREEN_H = 1920, 1080
screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
pygame.display.set_caption("Camera + Enemies + XP System")
clock = pygame.time.Clock()

# =============================
# ACCOUNTS (JSON) UTILITIES
# =============================
ACCOUNTS_FILE = "accounts.json"

def load_accounts():
    if not os.path.exists(ACCOUNTS_FILE):
        data = {"users": {}}
        with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        return data
    with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except Exception:
            return {"users": {}}

def save_accounts(data):
    with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

accounts_data = load_accounts()

# logged in user (None if not logged in)
logged_in_user = None

# === NEW: update_kills helper ===
def update_kills(username, kills):
    """Update stored high kills for username if kills is greater.
    Safe no-op if username is None or not found.
    """
    if not username:
        return
    data = load_accounts()
    users = data.setdefault("users", {})
    user = users.get(username)
    if not user:
        # user not found -- do nothing
        return
    try:
        current = int(user.get("kills", 0))
    except Exception:
        current = 0
    if kills > current:
        users[username]["kills"] = int(kills)
        save_accounts(data)

# =============================
# MENU (wrapper) with animations
# =============================
MENU_BG = (20, 0, 35)
MENU_PURPLE = (180, 0, 255)
MENU_NEON = (220, 120, 255)
MENU_WHITE = (255, 255, 255)

# vertical offset (kept for compatibility)
MENU_Y_OFFSET = 60

# load scaled images for menu visuals (optional)
try:
    menu_zombie_img = pygame.image.load("zombie.png").convert_alpha()
    menu_zombie_img = pygame.transform.scale(menu_zombie_img, (80, 60))
except Exception:
    menu_zombie_img = None

try:
    menu_fireball_img = pygame.image.load("fireball.png").convert_alpha()
    menu_fireball_img = pygame.transform.scale(menu_fireball_img, (20, 20))
except Exception:
    menu_fireball_img = None

# menu text input state
menu_username = ""
menu_password = ""
menu_active_input = None

menu_available_fps = [30, 60, 120]
menu_fps_index = 1

menu_resolutions = [(1280, 720), (1600, 900), (1920, 1080)]
menu_res_index = 2

# simple animated menu actors
class MenuZombie:
    def __init__(self):
        self.x = random.randint(-200, SCREEN_W)
        self.y = random.randint(100, SCREEN_H - 100)
        self.speed = random.uniform(30.0, 90.0)
        self.y_offset = random.uniform(-6, 6)

    def update(self, dt):
        self.x += self.speed * dt
        self.y += math.sin(pygame.time.get_ticks() * 0.001 + self.y_offset) * 0.2
        if self.x > SCREEN_W + 200:
            self.x = -200
            self.y = random.randint(100, SCREEN_H - 100)
            self.speed = random.uniform(30.0, 90.0)

    def draw(self, surf):
        if menu_zombie_img:
            r = menu_zombie_img.get_rect(center=(int(self.x), int(self.y)))
            surf.blit(menu_zombie_img, r)
        else:
            pygame.draw.circle(surf, (100, 200, 100), (int(self.x), int(self.y)), 18)

class MenuFireball:
    def __init__(self):
        self.x = random.randint(0, SCREEN_W)
        self.y = SCREEN_H + random.randint(0, 400)
        self.speed = random.uniform(120.0, 220.0)
        self.angle = random.uniform(-0.3, 0.3)

    def update(self, dt):
        self.y -= self.speed * dt
        self.x += math.sin(pygame.time.get_ticks() * 0.001 + self.angle) * 10 * dt
        if self.y < -50:
            self.y = SCREEN_H + random.randint(0, 300)
            self.x = random.randint(0, SCREEN_W)

    def draw(self, surf):
        if menu_fireball_img:
            r = menu_fireball_img.get_rect(center=(int(self.x), int(self.y)))
            surf.blit(menu_fireball_img, r)
        else:
            pygame.draw.circle(surf, (255, 140, 0), (int(self.x), int(self.y)), 6)

# create some menu actors
_menu_zombies = [MenuZombie() for _ in range(8)]
_menu_fireballs = [MenuFireball() for _ in range(14)]

def _draw_menu_text(text, size, x, y, color=MENU_WHITE, center=True):
    font = pygame.font.SysFont("consolas", size)
    surf = font.render(text, True, color)
    r = surf.get_rect(center=(x, y)) if center else surf.get_rect(topleft=(x, y))
    screen.blit(surf, r)
    return r

def _neon_button_text(text, x, y, size=48):
    """Render text, highlight in NEON when mouse is over its rect, returns rect."""
    mx, my = pygame.mouse.get_pos()
    font = pygame.font.SysFont("consolas", size)
    surf = font.render(text, True, MENU_PURPLE)
    r = surf.get_rect(center=(x, y))
    screen.blit(surf, r)
    if r.collidepoint(mx, my):
        surf2 = font.render(text, True, MENU_NEON)
        screen.blit(surf2, r)
    return r

def _respawn_menu_actors():
    for z in _menu_zombies:
        z.x = random.randint(-200, SCREEN_W)
        z.y = random.randint(100, SCREEN_H - 100)
    for f in _menu_fireballs:
        f.x = random.randint(0, SCREEN_W)
        f.y = SCREEN_H + random.randint(0, 400)

# ----------------------
# OPTIONS screen (menu-only)
# ----------------------
def menu_options_screen():
    global menu_fps_index, FPS, menu_res_index, SCREEN_W, SCREEN_H, screen

    while True:
        dt = clock.tick(FPS) / 1000.0
        screen.fill(MENU_BG)

        # background activity
        for z in _menu_zombies:
            z.update(dt)
            z.draw(screen)
        for f in _menu_fireballs:
            f.update(dt)
            f.draw(screen)

        _draw_menu_text("OPTIONS", 68, SCREEN_W // 2, 140 + MENU_Y_OFFSET, MENU_PURPLE)

        fps_r = _draw_menu_text(f"FPS: {menu_available_fps[menu_fps_index]}", 34, SCREEN_W // 2, 360 + MENU_Y_OFFSET, MENU_PURPLE)
        res_r = _draw_menu_text(f"Resolution: {menu_resolutions[menu_res_index]}", 34, SCREEN_W // 2, 420 + MENU_Y_OFFSET, MENU_PURPLE)
        back_r = _draw_menu_text("BACK", 44, SCREEN_W // 2, 660 + MENU_Y_OFFSET, MENU_PURPLE)

        mx, my = pygame.mouse.get_pos()
        if fps_r.collidepoint(mx, my):
            _draw_menu_text(f"FPS: {menu_available_fps[menu_fps_index]}", 34, SCREEN_W // 2, 360 + MENU_Y_OFFSET, MENU_NEON)
        if res_r.collidepoint(mx, my):
            _draw_menu_text(f"Resolution: {menu_resolutions[menu_res_index]}", 34, SCREEN_W // 2, 420 + MENU_Y_OFFSET, MENU_NEON)
        if back_r.collidepoint(mx, my):
            _draw_menu_text("BACK", 44, SCREEN_W // 2, 660 + MENU_Y_OFFSET, MENU_NEON)

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if ev.type == pygame.MOUSEBUTTONDOWN:
                if fps_r.collidepoint(ev.pos):
                    menu_fps_index = (menu_fps_index + 1) % len(menu_available_fps)
                    FPS = menu_available_fps[menu_fps_index]
                if res_r.collidepoint(ev.pos):
                    menu_res_index = (menu_res_index + 1) % len(menu_resolutions)
                    SCREEN_W, SCREEN_H = menu_resolutions[menu_res_index]
                    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
                    _respawn_menu_actors()
                if back_r.collidepoint(ev.pos):
                    return

        pygame.display.flip()

# ----------------------
# LOGIN / SIGNUP screen (mode: "login" or "signup")
# ----------------------
def menu_login_screen(mode):
    global menu_username, menu_password, menu_active_input, accounts_data, logged_in_user

    # use the sizes you set earlier
    user_box = pygame.Rect(SCREEN_W // 2 - 180, SCREEN_H // 2 - 40, 360, 30)
    pass_box = pygame.Rect(SCREEN_W // 2 - 180, SCREEN_H // 2 + 20, 360, 30)

    message = ""
    message_timer = 0.0

    while True:
        dt = clock.tick(FPS) / 1000.0
        screen.fill(MENU_BG)

        # background
        for z in _menu_zombies:
            z.update(dt)
            z.draw(screen)
        for f in _menu_fireballs:
            f.update(dt)
            f.draw(screen)

        _draw_menu_text(mode.upper(), 52, SCREEN_W // 2, 140 + MENU_Y_OFFSET, MENU_PURPLE)
        _draw_menu_text("Username:", 26, user_box.x, user_box.y - 26, MENU_WHITE, center=False)
        _draw_menu_text("Password:", 26, pass_box.x, pass_box.y - 26, MENU_WHITE, center=False)

        pygame.draw.rect(screen, MENU_WHITE, user_box, 2)
        pygame.draw.rect(screen, MENU_WHITE, pass_box, 2)

        # draw typed text (username & masked password)
        small_font = pygame.font.SysFont("consolas", 24)
        usr_surf = small_font.render(menu_username, True, MENU_WHITE)
        screen.blit(usr_surf, (user_box.x + 8, user_box.y + 4))
        pwd_surf = small_font.render("*" * len(menu_password), True, MENU_WHITE)
        screen.blit(pwd_surf, (pass_box.x + 8, pass_box.y + 4))

        # instructions differ by mode
        if mode == "signup":
            _draw_menu_text("ENTER = Create account | ESC = Back", 20, SCREEN_W // 2, SCREEN_H - 80, MENU_PURPLE)
        else:
            _draw_menu_text("ENTER = Login | ESC = Back", 20, SCREEN_W // 2, SCREEN_H - 80, MENU_PURPLE)

        # temporary message display
        if message and message_timer > 0:
            _draw_menu_text(message, 20, SCREEN_W // 2, SCREEN_H - 120, MENU_NEON)
            message_timer -= dt
        elif message_timer <= 0:
            message = ""

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if ev.type == pygame.MOUSEBUTTONDOWN:
                if user_box.collidepoint(ev.pos):
                    menu_active_input = "user"
                elif pass_box.collidepoint(ev.pos):
                    menu_active_input = "pass"
                else:
                    menu_active_input = None

            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE:
                    return
                elif ev.key == pygame.K_RETURN:
                    # SIGNUP: create new account only if username doesn't exist
                    if mode == "signup":
                        name = menu_username.strip()
                        pwd = menu_password
                        if not name or not pwd:
                            message = "Username and password required"
                            message_timer = 2.5
                        else:
                            if name in accounts_data.get("users", {}):
                                message = "Account already exists"
                                message_timer = 2.5
                            else:
                                accounts_data.setdefault("users", {})[name] = {
                                    "password_hash": hash_password(pwd),
                                    "kills": 0
                                }
                                save_accounts(accounts_data)
                                message = "Account created! Return to menu and LOGIN."
                                message_timer = 3.5
                                menu_username = ""
                                menu_password = ""
                                return
                    else:
                        # LOGIN: verify
                        name = menu_username.strip()
                        pwd = menu_password
                        user = accounts_data.get("users", {}).get(name)
                        if not name or not pwd:
                            message = "Enter username and password"
                            message_timer = 2.5
                        elif not user:
                            message = "No such account"
                            message_timer = 2.5
                        else:
                            if user.get("password_hash") == hash_password(pwd):
                                logged_in_user = name
                                message = f"Logged in as {name}"
                                message_timer = 2.0
                                menu_username = ""
                                menu_password = ""
                                return
                            else:
                                message = "Wrong password"
                                message_timer = 2.5
                elif ev.key == pygame.K_BACKSPACE:
                    if menu_active_input == "user":
                        menu_username = menu_username[:-1]
                    elif menu_active_input == "pass":
                        menu_password = menu_password[:-1]
                else:
                    if menu_active_input == "user":
                        if ev.unicode and ev.unicode.isprintable():
                            menu_username += ev.unicode
                    elif menu_active_input == "pass":
                        if ev.unicode and ev.unicode.isprintable():
                            menu_password += ev.unicode

        pygame.display.flip()

# ----------------------
# MAIN MENU (anchored layout)
# ----------------------
def main_menu():
    """Anchored menu:
       Title centered, logged-in text under it, then buttons vertically:
       [ PLAY ]
       [ LOGIN ]
       [ SIGN UP ]
       [ OPTIONS ]
       [ EXIT ]
    """
    global logged_in_user

    # button sizes and positions relative to center
    btn_w = 360
    btn_h = 64
    spacing = 24  # space between buttons

    # compute y positions anchored to center
    title_y = SCREEN_H // 2 - 220
    user_y = SCREEN_H // 2 - 150
    first_button_y = SCREEN_H // 2 - 40  # PLAY
    # subsequent buttons increment by btn_h + spacing

    while True:
        dt = clock.tick(FPS) / 1000.0
        screen.fill(MENU_BG)

        # update and draw background actors
        for z in _menu_zombies:
            z.update(dt)
            z.draw(screen)
        for f in _menu_fireballs:
            f.update(dt)
            f.draw(screen)

        # TITLE (centered)
        title_font = pygame.font.SysFont("consolas", 82)
        title_surf = title_font.render("ZOMBIE FIREBALL SURVIVAL", True, MENU_PURPLE)
        title_rect = title_surf.get_rect(center=(SCREEN_W // 2, title_y))
        screen.blit(title_surf, title_rect)

        # LOGGED IN text (centered under title)
        menu_font = pygame.font.SysFont("consolas", 28)
        if logged_in_user:
            user_surf = menu_font.render(f"Logged in as: {logged_in_user}", True, MENU_NEON)
        else:
            user_surf = menu_font.render("Not logged in", True, MENU_WHITE)
        user_rect = user_surf.get_rect(center=(SCREEN_W // 2, user_y))
        screen.blit(user_surf, user_rect)

        # Buttons: PLAY, LOGIN, SIGN UP, OPTIONS, EXIT
        # compute rects
        play_rect = pygame.Rect(SCREEN_W // 2 - btn_w // 2, first_button_y - btn_h // 2, btn_w, btn_h)
        login_rect = pygame.Rect(SCREEN_W // 2 - btn_w // 2, first_button_y + (btn_h + spacing) * 1 - btn_h // 2, btn_w, btn_h)
        signup_rect = pygame.Rect(SCREEN_W // 2 - btn_w // 2, first_button_y + (btn_h + spacing) * 2 - btn_h // 2, btn_w, btn_h)
        options_rect = pygame.Rect(SCREEN_W // 2 - btn_w // 2, first_button_y + (btn_h + spacing) * 3 - btn_h // 2, btn_w, btn_h)
        exit_rect = pygame.Rect(SCREEN_W // 2 - btn_w // 2, first_button_y + (btn_h + spacing) * 4 - btn_h // 2, btn_w, btn_h)

        mx, my = pygame.mouse.get_pos()

        # draw buttons (outline + text), highlight on hover
        def draw_button(rect, text):
            if rect.collidepoint(mx, my):
                pygame.draw.rect(screen, MENU_NEON, rect, border_radius=10)
                # fill lightly
                s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
                s.fill((220, 120, 255, 20))
                screen.blit(s, (rect.x, rect.y))
                _draw_menu_text(text, 36, rect.centerx, rect.centery, MENU_NEON)
            else:
                pygame.draw.rect(screen, MENU_PURPLE, rect, 2, border_radius=10)
                _draw_menu_text(text, 36, rect.centerx, rect.centery, MENU_PURPLE)

        draw_button(play_rect, "PLAY")
        draw_button(login_rect, "LOGIN")
        draw_button(signup_rect, "SIGN UP")
        draw_button(options_rect, "OPTIONS")
        draw_button(exit_rect, "EXIT")

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if ev.type == pygame.MOUSEBUTTONDOWN:
                if play_rect.collidepoint(ev.pos):
                    return
                if login_rect.collidepoint(ev.pos):
                    menu_login_screen("login")
                if signup_rect.collidepoint(ev.pos):
                    menu_login_screen("signup")
                if options_rect.collidepoint(ev.pos):
                    menu_options_screen()
                if exit_rect.collidepoint(ev.pos):
                    pygame.quit()
                    sys.exit()

        pygame.display.flip()

# =========================================================
# ============ ORIGINAL GAME CODE (UNCHANGED) ============
# =========================================================

# === LEVEL / CAMERA ===
class Level:
    def __init__(self, width, height, grid_size=200):
        self.width = width
        self.height = height
        self.grid_size = grid_size
        self.bg_color = (40, 40, 50)
        self.grid_color = (60, 60, 70)
        self.boundary_color = (200, 80, 80)

    def draw(self, surface, camera):
        surface.fill(self.bg_color)
        view_rect = pygame.Rect(camera.x, camera.y, camera.screen_w, camera.screen_h)
        start_x = (view_rect.left // self.grid_size) * self.grid_size
        end_x = ((view_rect.right // self.grid_size) + 1) * self.grid_size
        start_y = (view_rect.top // self.grid_size) * self.grid_size
        end_y = ((view_rect.bottom // self.grid_size) + 1) * self.grid_size

        for x in range(start_x, end_x + 1, self.grid_size):
            pygame.draw.line(surface, self.grid_color, (x - camera.x, 0), (x - camera.x, camera.screen_h))
        for y in range(start_y, end_y + 1, self.grid_size):
            pygame.draw.line(surface, self.grid_color, (0, y - camera.y), (camera.screen_w, y - camera.y))

        pygame.draw.rect(surface, self.boundary_color,
                         pygame.Rect(-camera.x, -camera.y, self.width, self.height), 4)

class Camera:
    def __init__(self, screen_w, screen_h, level_w, level_h):
        self.screen_w = screen_w
        self.screen_h = screen_h
        self.level_w = level_w
        self.level_h = level_h
        self.x = 0
        self.y = 0

    def update(self, target_x, target_y):
        desired_x = int(target_x - self.screen_w / 2)
        desired_y = int(target_y - self.screen_h / 2)
        max_x = max(0, self.level_w - self.screen_w)
        max_y = max(0, self.level_h - self.screen_h)
        self.x = max(0, min(desired_x, max_x))
        self.y = max(0, min(desired_y, max_y))

# === CHARACTER ===
class Character:
    def __init__(self, x, y, speed=400, image_path="character.png", image_size=(128,128)):
        self.x = float(x)
        self.y = float(y)
        self.speed = speed
        self.radius = 20
        self.hp = 100
        self.max_hp = 100
        self.level = 1
        self.xp = 0
        self.xp_to_next = 100
        self.kills = 0  # kill count

        try:
            self.image = pygame.image.load(image_path).convert_alpha()
            self.image = pygame.transform.scale(self.image, image_size)
        except:
            self.image = None

    def handle_input(self, keys, dt):
        dx, dy = 0, 0
        if keys[pygame.K_w]: dy -= 1
        if keys[pygame.K_s]: dy += 1
        if keys[pygame.K_a]: dx -= 1
        if keys[pygame.K_d]: dx += 1
        if dx != 0 and dy != 0:
            dx *= 0.7071
            dy *= 0.7071
        self.x += dx * self.speed * dt
        self.y += dy * self.speed * dt

    def clamp_to_level(self, level_w, level_h):
        self.x = max(self.radius, min(self.x, level_w - self.radius))
        self.y = max(self.radius, min(self.y, level_h - self.radius))

    def draw(self, surface, camera):
        cx, cy = int(self.x - camera.x), int(self.y - camera.y)
        if self.image:
            rect = self.image.get_rect(center=(cx, cy))
            surface.blit(self.image, rect)
        else:
            pygame.draw.circle(surface, (255,0,0), (cx, cy), self.radius)

    def gain_xp(self, amount):
        self.xp += amount
        while self.xp >= self.xp_to_next:
            self.xp -= self.xp_to_next
            self.level += 1
            self.xp_to_next = int(self.xp_to_next * 1.25)

    def take_damage(self, dmg):
        self.hp -= dmg
        if self.hp < 0:
            self.hp = 0

# === ZOMBIE ===
class Zombie:
    def __init__(self, x, y, speed=250, hp=50, damage=10, image_path="zombie.png", image_size=(160,120)):
        self.x = float(x)
        self.y = float(y)
        self.speed = speed
        self.hp = hp
        self.max_hp = hp
        self.damage = damage
        self.hitbox_radius = 25
        try:
            self.image = pygame.image.load(image_path).convert_alpha()
            self.image = pygame.transform.scale(self.image, image_size)
        except:
            self.image = None
        self.cooldown = 0.0

    def update(self, dt, player):
        dx = player.x - self.x
        dy = player.y - self.y
        dist = math.hypot(dx, dy)
        if dist > 0.001:
            nx = dx / dist
            ny = dy / dist
            self.x += nx * self.speed * dt
            self.y += ny * self.speed * dt
        if self.cooldown > 0:
            self.cooldown -= dt

    def draw(self, surface, camera):
        cx, cy = int(self.x - camera.x), int(self.y - camera.y)
        if self.image:
            rect = self.image.get_rect(center=(cx, cy))
            surface.blit(self.image, rect)
        else:
            pygame.draw.circle(surface, (80,200,80), (cx, cy), self.hitbox_radius)

        hp_w, hp_h = 40, 5
        ratio = max(0, self.hp / self.max_hp)
        pygame.draw.rect(surface, (0,0,0), (cx - hp_w//2, cy - 40, hp_w, hp_h))
        pygame.draw.rect(surface, (200,50,50), (cx - hp_w//2, cy - 40, int(hp_w * ratio), hp_h))

    def collides(self, player):
        dist = math.hypot(self.x - player.x, self.y - player.y)
        return dist < (self.hitbox_radius + player.radius)

    def take_damage(self, dmg):
        self.hp -= dmg

# === FIREBALL ===
class Fireball:
    def __init__(self, x, y, target, damage=25, speed=350, image_path="fireball.png", image_size=(32,32)):
        self.x = float(x)
        self.y = float(y)
        self.target = target
        self.speed = speed
        self.damage = damage
        self.radius = 8
        self.dead = False
        try:
            self.image = pygame.image.load(image_path).convert_alpha()
            self.image = pygame.transform.scale(self.image, image_size)
        except:
            self.image = None

    def update(self, dt):
        if not self.target or self.target.hp <= 0:
            self.dead = True
            return
        dx = self.target.x - self.x
        dy = self.target.y - self.y
        dist = math.hypot(dx, dy)
        if dist > 2:
            nx, ny = dx / dist, dy / dist
            self.x += nx * self.speed * dt
            self.y += ny * self.speed * dt
        else:
            self.target.take_damage(self.damage)
            self.dead = True

    def draw(self, surface, camera):
        cx, cy = int(self.x - camera.x), int(self.y - camera.y)
        if self.image:
            rect = self.image.get_rect(center=(cx, cy))
            surface.blit(self.image, rect)
        else:
            pygame.draw.circle(surface, (255,140,0), (cx, cy), self.radius)

# === HELPERS ===
def spawn_outside_camera(level, camera):
    side = random.choice(["left","right","top","bottom"])
    margin = 100
    if side == "left":
        x = max(0, camera.x - margin)
        y = random.uniform(camera.y, camera.y + camera.screen_h)
    elif side == "right":
        x = min(level.width, camera.x + camera.screen_w + margin)
        y = random.uniform(camera.y, camera.y + camera.screen_h)
    elif side == "top":
        x = random.uniform(camera.x, camera.x + camera.screen_w)
        y = max(0, camera.y - margin)
    else:
        x = random.uniform(camera.x, camera.x + camera.screen_w)
        y = min(level.height, camera.y + camera.screen_h, )
    return x, y

# === DRAW MINIMAP ===
def draw_minimap(surface, level, player, camera, pos, size):
    map_surf = pygame.Surface((size, size), pygame.SRCALPHA)
    map_surf.fill((255,255,0,50))
    scale_x = size / level.width
    scale_y = size / level.height
    px = int(player.x * scale_x)
    py = int(player.y * scale_y)
    pygame.draw.circle(map_surf, (255,0,0), (px, py), 4)
    surface.blit(map_surf, pos)

# === MAIN ===
def main():
    global logged_in_user
    level = Level(SCREEN_W * 10, SCREEN_H * 10)
    camera = Camera(SCREEN_W, SCREEN_H, level.width, level.height)
    player = Character(level.width/2, level.height/2)

    enemies = []
    fireballs = []

    spawn_timer = 5.0
    fire_timer = 5.0
    fire_timer_reset = 5.0  # initial spawn delay

    font = pygame.font.SysFont(None, 32)

    minimap_size = 200
    minimap_margin = 200
    minimap_pos = (SCREEN_W - minimap_size - minimap_margin, minimap_margin)

    xp_bar_width = 10
    xp_bar_margin = 200
    xp_bar_height = SCREEN_H - 2 * xp_bar_margin
    xp_bar_pos = (xp_bar_margin, xp_bar_margin)

    text_x = xp_bar_margin + xp_bar_width + 10
    text_y = xp_bar_margin
    level_text_pos = (text_x, text_y)
    hp_text_pos = (text_x, text_y + 22)
    kill_text_pos = (text_x, text_y + 44)

    running = True
    while running:
        dt = clock.tick(FPS)/1000
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                # Save kills (if logged in) before quitting
                update_kills(logged_in_user, player.kills)
                running = False

        keys = pygame.key.get_pressed()
        player.handle_input(keys, dt)
        player.clamp_to_level(level.width, level.height)
        camera.update(player.x, player.y)

        spawn_timer -= dt
        if spawn_timer <= 0:
            spawn_timer = 5.0
            sx, sy = spawn_outside_camera(level, camera)
            enemies.append(Zombie(sx, sy))

        fire_timer -= dt
        if fire_timer <= 0:
            fire_timer = fire_timer_reset
            if enemies:
                target = min(enemies, key=lambda e: math.hypot(player.x - e.x, player.y - e.y))
                fireballs.append(Fireball(player.x, player.y, target))

        for z in enemies[:]:
            z.update(dt, player)
            if z.collides(player) and z.cooldown <= 0:
                player.take_damage(z.damage)
                z.cooldown = 0.5

                # === GAME OVER ===
                if player.hp <= 0:
                    # update kills for logged in user before quitting
                    update_kills(logged_in_user, player.kills)
                    pygame.quit()
                    sys.exit()

            if z.hp <= 0:
                enemies.remove(z)
                player.gain_xp(50)

                # === KILL COUNT & FIREBALL SPAWN SPEED ===
                player.kills += 1
                fire_timer_reset = max(0.5, 5.0 * (0.95 ** player.kills))  # spawn 5% faster per kill, min 0.5s

        for f in fireballs[:]:
            f.update(dt)
            if f.dead:
                fireballs.remove(f)

        level.draw(screen, camera)
        for z in enemies: z.draw(screen, camera)
        for f in fireballs: f.draw(screen, camera)
        player.draw(screen, camera)

        draw_minimap(screen, level, player, camera, minimap_pos, minimap_size)

        xp_surface = pygame.Surface((xp_bar_width, xp_bar_height), pygame.SRCALPHA)
        xp_surface.fill((0,0,0,120))
        fill_ratio = player.xp / player.xp_to_next
        fill_h = int(xp_bar_height * fill_ratio)
        pygame.draw.rect(xp_surface, (80,255,80), (0, xp_bar_height - fill_h, xp_bar_width, fill_h))
        screen.blit(xp_surface, xp_bar_pos)

        screen.blit(font.render(f"Level {player.level}", True, (255,255,255)), level_text_pos)
        screen.blit(font.render(f"HP: {int(player.hp)}/{player.max_hp}", True, (255,255,255)), hp_text_pos)
        screen.blit(font.render(f"Kills: {player.kills}", True, (255,255,255)), kill_text_pos)

        pygame.display.flip()

    # when loop exits normally, do final save & quit
    update_kills(logged_in_user, player.kills)
    pygame.quit()
    sys.exit()

# === START ===
if __name__ == "__main__":
    # show the menu first (menu may update FPS/resolution globals)
    main_menu()
    # then run your unchanged game
    main()