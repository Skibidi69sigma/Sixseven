import pygame
import random
import math
import sys

from db import init_db, create_user, authenticate_user, record_run

pygame.init()
FPS = 60

# === SCREEN / LEVEL ===
SCREEN_W, SCREEN_H = 1920, 1080
screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
pygame.display.set_caption("Camera + Enemies + XP System")
clock = pygame.time.Clock()

# =============================
# DATABASE INIT
# =============================
init_db()

# =============================
# MENU / UI COLORS
# =============================
MENU_BG = (20, 0, 35)
PURPLE = (180, 0, 255)
NEON = (220, 120, 255)
WHITE = (255, 255, 255)

MENU_Y_OFFSET = 60

# Optional menu images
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

# Menu state
menu_username = ""
menu_password = ""
menu_active_input = None

menu_available_fps = [30, 60, 120]
menu_fps_index = 1

menu_resolutions = [(1280, 720), (1600, 900), (1920, 1080)]
menu_res_index = 2

logged_in_user = None


# =============================
# MENU ANIMATIONS
# =============================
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


_menu_zombies = [MenuZombie() for _ in range(8)]
_menu_fireballs = [MenuFireball() for _ in range(14)]


def _draw_menu_text(text, size, x, y, color=WHITE, center=True):
    font = pygame.font.SysFont("consolas", size)
    surf = font.render(text, True, color)
    rect = surf.get_rect(center=(x, y)) if center else surf.get_rect(topleft=(x, y))
    screen.blit(surf, rect)
    return rect


def _respawn_menu_actors():
    for z in _menu_zombies:
        z.x = random.randint(-200, SCREEN_W)
        z.y = random.randint(100, SCREEN_H - 100)
    for f in _menu_fireballs:
        f.x = random.randint(0, SCREEN_W)
        f.y = SCREEN_H + random.randint(0, 400)


# =============================
# MENU SCREENS
# =============================
def menu_options_screen():
    global menu_fps_index, FPS, menu_res_index, SCREEN_W, SCREEN_H, screen

    while True:
        dt = clock.tick(FPS) / 1000.0
        screen.fill(MENU_BG)

        for z in _menu_zombies:
            z.update(dt)
            z.draw(screen)
        for f in _menu_fireballs:
            f.update(dt)
            f.draw(screen)

        _draw_menu_text("OPTIONS", 68, SCREEN_W // 2, 140 + MENU_Y_OFFSET, PURPLE)

        fps_r = _draw_menu_text(f"FPS: {menu_available_fps[menu_fps_index]}", 34, SCREEN_W // 2, 360 + MENU_Y_OFFSET, PURPLE)
        res_r = _draw_menu_text(f"Resolution: {menu_resolutions[menu_res_index]}", 34, SCREEN_W // 2, 420 + MENU_Y_OFFSET, PURPLE)
        back_r = _draw_menu_text("BACK", 44, SCREEN_W // 2, 660 + MENU_Y_OFFSET, PURPLE)

        mx, my = pygame.mouse.get_pos()
        if fps_r.collidepoint(mx, my):
            _draw_menu_text(f"FPS: {menu_available_fps[menu_fps_index]}", 34, SCREEN_W // 2, 360 + MENU_Y_OFFSET, NEON)
        if res_r.collidepoint(mx, my):
            _draw_menu_text(f"Resolution: {menu_resolutions[menu_res_index]}", 34, SCREEN_W // 2, 420 + MENU_Y_OFFSET, NEON)
        if back_r.collidepoint(mx, my):
            _draw_menu_text("BACK", 44, SCREEN_W // 2, 660 + MENU_Y_OFFSET, NEON)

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


def menu_login_screen(mode):
    global menu_username, menu_password, menu_active_input, logged_in_user

    user_box = pygame.Rect(SCREEN_W // 2 - 180, SCREEN_H // 2 - 40, 360, 30)
    pass_box = pygame.Rect(SCREEN_W // 2 - 180, SCREEN_H // 2 + 20, 360, 30)

    message = ""
    message_timer = 0.0

    while True:
        dt = clock.tick(FPS) / 1000.0
        screen.fill(MENU_BG)

        for z in _menu_zombies:
            z.update(dt)
            z.draw(screen)
        for f in _menu_fireballs:
            f.update(dt)
            f.draw(screen)

        _draw_menu_text(mode.upper(), 52, SCREEN_W // 2, 140 + MENU_Y_OFFSET, PURPLE)
        _draw_menu_text("Username:", 26, user_box.x, user_box.y - 26, WHITE, center=False)
        _draw_menu_text("Password:", 26, pass_box.x, pass_box.y - 26, WHITE, center=False)

        pygame.draw.rect(screen, WHITE, user_box, 2)
        pygame.draw.rect(screen, WHITE, pass_box, 2)

        small_font = pygame.font.SysFont("consolas", 24)
        usr_surf = small_font.render(menu_username, True, WHITE)
        screen.blit(usr_surf, (user_box.x + 8, user_box.y + 4))
        pwd_surf = small_font.render("*" * len(menu_password), True, WHITE)
        screen.blit(pwd_surf, (pass_box.x + 8, pass_box.y + 4))

        if mode == "signup":
            _draw_menu_text("ENTER = Create account | ESC = Back", 20, SCREEN_W // 2, SCREEN_H - 80, PURPLE)
        else:
            _draw_menu_text("ENTER = Login | ESC = Back", 20, SCREEN_W // 2, SCREEN_H - 80, PURPLE)

        if message and message_timer > 0:
            _draw_menu_text(message, 20, SCREEN_W // 2, SCREEN_H - 120, NEON)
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
                    if mode == "signup":
                        ok, msg = create_user(menu_username.strip(), menu_password)
                        message = msg
                        message_timer = 3.0
                        if ok:
                            menu_username = ""
                            menu_password = ""
                            return
                    else:
                        user = authenticate_user(menu_username.strip(), menu_password)
                        if user:
                            logged_in_user = user["username"]
                            message = f"Logged in as {user['username']}"
                            message_timer = 2.0
                            menu_username = ""
                            menu_password = ""
                            return
                        else:
                            message = "Wrong username or password"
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


def main_menu():
    global logged_in_user

    btn_w = 360
    btn_h = 64
    spacing = 24

    title_y = SCREEN_H // 2 - 220
    user_y = SCREEN_H // 2 - 150
    first_button_y = SCREEN_H // 2 - 40

    while True:
        dt = clock.tick(FPS) / 1000.0
        screen.fill(MENU_BG)

        for z in _menu_zombies:
            z.update(dt)
            z.draw(screen)
        for f in _menu_fireballs:
            f.update(dt)
            f.draw(screen)

        title_font = pygame.font.SysFont("consolas", 82)
        title_surf = title_font.render("ZOMBIE FIREBALL SURVIVAL", True, PURPLE)
        title_rect = title_surf.get_rect(center=(SCREEN_W // 2, title_y))
        screen.blit(title_surf, title_rect)

        menu_font = pygame.font.SysFont("consolas", 28)
        if logged_in_user:
            user_surf = menu_font.render(f"Logged in as: {logged_in_user}", True, NEON)
        else:
            user_surf = menu_font.render("Not logged in", True, WHITE)
        user_rect = user_surf.get_rect(center=(SCREEN_W // 2, user_y))
        screen.blit(user_surf, user_rect)

        play_rect = pygame.Rect(SCREEN_W // 2 - btn_w // 2, first_button_y - btn_h // 2, btn_w, btn_h)
        login_rect = pygame.Rect(SCREEN_W // 2 - btn_w // 2, first_button_y + (btn_h + spacing) * 1 - btn_h // 2, btn_w, btn_h)
        signup_rect = pygame.Rect(SCREEN_W // 2 - btn_w // 2, first_button_y + (btn_h + spacing) * 2 - btn_h // 2, btn_w, btn_h)
        options_rect = pygame.Rect(SCREEN_W // 2 - btn_w // 2, first_button_y + (btn_h + spacing) * 3 - btn_h // 2, btn_w, btn_h)
        exit_rect = pygame.Rect(SCREEN_W // 2 - btn_w // 2, first_button_y + (btn_h + spacing) * 4 - btn_h // 2, btn_w, btn_h)

        mx, my = pygame.mouse.get_pos()

        def draw_button(rect, text):
            if rect.collidepoint(mx, my):
                pygame.draw.rect(screen, NEON, rect, border_radius=10)
                s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
                s.fill((220, 120, 255, 20))
                screen.blit(s, (rect.x, rect.y))
                _draw_menu_text(text, 36, rect.centerx, rect.centery, NEON)
            else:
                pygame.draw.rect(screen, PURPLE, rect, 2, border_radius=10)
                _draw_menu_text(text, 36, rect.centerx, rect.centery, PURPLE)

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


# =============================
# GAME CLASSES
# =============================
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


class Character:
    def __init__(self, x, y, speed=400, image_path="character.png", image_size=(128, 128)):
        self.x = float(x)
        self.y = float(y)
        self.speed = speed
        self.radius = 20
        self.hp = 100
        self.max_hp = 100
        self.level = 1
        self.xp = 0
        self.xp_to_next = 100
        self.kills = 0

        try:
            self.image = pygame.image.load(image_path).convert_alpha()
            self.image = pygame.transform.scale(self.image, image_size)
        except:
            self.image = None

    def handle_input(self, keys, dt):
        dx, dy = 0, 0
        if keys[pygame.K_w]:
            dy -= 1
        if keys[pygame.K_s]:
            dy += 1
        if keys[pygame.K_a]:
            dx -= 1
        if keys[pygame.K_d]:
            dx += 1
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
            pygame.draw.circle(surface, (255, 0, 0), (cx, cy), self.radius)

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


class Zombie:
    def __init__(self, x, y, speed=250, hp=50, damage=10, image_path="zombie.png", image_size=(160, 120)):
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
            pygame.draw.circle(surface, (80, 200, 80), (cx, cy), self.hitbox_radius)

        hp_w, hp_h = 40, 5
        ratio = max(0, self.hp / self.max_hp)
        pygame.draw.rect(surface, (0, 0, 0), (cx - hp_w // 2, cy - 40, hp_w, hp_h))
        pygame.draw.rect(surface, (200, 50, 50), (cx - hp_w // 2, cy - 40, int(hp_w * ratio), hp_h))

    def collides(self, player):
        dist = math.hypot(self.x - player.x, self.y - player.y)
        return dist < (self.hitbox_radius + player.radius)

    def take_damage(self, dmg):
        self.hp -= dmg


class Fireball:
    def __init__(self, x, y, target, damage=25, speed=350, image_path="fireball.png", image_size=(32, 32)):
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
            pygame.draw.circle(surface, (255, 140, 0), (cx, cy), self.radius)


def spawn_outside_camera(level, camera):
    side = random.choice(["left", "right", "top", "bottom"])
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
        y = min(level.height, camera.y + camera.screen_h)
    return x, y


def draw_minimap(surface, level, player, camera, pos, size):
    map_surf = pygame.Surface((size, size), pygame.SRCALPHA)
    map_surf.fill((255, 255, 0, 50))
    scale_x = size / level.width
    scale_y = size / level.height
    px = int(player.x * scale_x)
    py = int(player.y * scale_y)
    pygame.draw.circle(map_surf, (255, 0, 0), (px, py), 4)
    surface.blit(map_surf, pos)


def update_kills(username, kills):
    if not username:
        return
    record_run(username, kills)


def main():
    global logged_in_user

    level = Level(SCREEN_W * 10, SCREEN_H * 10)
    camera = Camera(SCREEN_W, SCREEN_H, level.width, level.height)
    player = Character(level.width / 2, level.height / 2)

    enemies = []
    fireballs = []

    spawn_timer = 5.0
    fire_timer = 5.0
    fire_timer_reset = 5.0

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

    def save_and_quit():
        update_kills(logged_in_user, player.kills)
        pygame.quit()
        sys.exit()

    running = True
    while running:
        dt = clock.tick(FPS) / 1000

        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                save_and_quit()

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

                if player.hp <= 0:
                    save_and_quit()

            if z.hp <= 0:
                enemies.remove(z)
                player.gain_xp(50)

                player.kills += 1
                fire_timer_reset = max(0.5, 5.0 * (0.95 ** player.kills))

        for f in fireballs[:]:
            f.update(dt)
            if f.dead:
                fireballs.remove(f)

        level.draw(screen, camera)
        for z in enemies:
            z.draw(screen, camera)
        for f in fireballs:
            f.draw(screen, camera)
        player.draw(screen, camera)

        draw_minimap(screen, level, player, camera, minimap_pos, minimap_size)

        xp_surface = pygame.Surface((xp_bar_width, xp_bar_height), pygame.SRCALPHA)
        xp_surface.fill((0, 0, 0, 120))
        fill_ratio = player.xp / player.xp_to_next
        fill_h = int(xp_bar_height * fill_ratio)
        pygame.draw.rect(xp_surface, (80, 255, 80), (0, xp_bar_height - fill_h, xp_bar_width, fill_h))
        screen.blit(xp_surface, xp_bar_pos)

        screen.blit(font.render(f"Level {player.level}", True, (255, 255, 255)), level_text_pos)
        screen.blit(font.render(f"HP: {int(player.hp)}/{player.max_hp}", True, (255, 255, 255)), hp_text_pos)
        screen.blit(font.render(f"Kills: {player.kills}", True, (255, 255, 255)), kill_text_pos)

        pygame.display.flip()

    update_kills(logged_in_user, player.kills)
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main_menu()
    main()