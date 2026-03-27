
import sys
import os
import pygame
import collections
import math
import time
import random
from datetime import datetime

try:
    from blob_character import Blob
except ImportError:
    print("ERROR: blob_character.py not found.")
    sys.exit(1)

# --- Config ---
WIDTH, HEIGHT = 1280, 720
FPS           = 60
CAPTION       = "Teacher Blob - Interactive Whiteboard"

BLOB_SIZE_FACTOR = 5.0
BLOB_SPEED       = 4.0
BLOB_HUE         = 0.08
BLOB_START_X     = WIDTH // 2 - 150 
BLOB_START_Y     = HEIGHT - 140

FLOOR_Y = HEIGHT // 2 + 50
MOVE_BOUNDS = (60, FLOOR_Y - 60, WIDTH - 60, HEIGHT - 60)

# Board - 16:9 WHITE BOARD
BOARD_W = 640
BOARD_H = 360                 
BOARD_X = WIDTH // 2 - BOARD_W // 2                              
BOARD_Y = 35                                    

BOARD_COLOR = (255, 255, 255)

# 9 Marker colors 
MARKER_COLORS = {
    1: (20, 20, 25),       # Black
    2: (255, 65, 75),      # Vibrant Red
    3: (55, 130, 255),     # Bright Blue
    4: (50, 210, 100),     # Vibrant Green
    5: (190, 85, 255),     # Bright Purple
    6: (255, 160, 40),     # Bright Orange
    7: (255, 235, 55),     # Bright Yellow
    8: (255, 110, 190),    # Hot Pink
    9: (55, 220, 230),     # Bright Cyan
}

COLOR_NAMES = {
    1: "Black", 2: "Red", 3: "Blue", 4: "Green", 5: "Purple",
    6: "Orange", 7: "Yellow", 8: "Pink", 9: "Teal"
}

# Colors
WALL_COLOR      = (250, 239, 224)
FLOOR_COLOR     = (200, 165, 120)
FLOOR_DARK      = (175, 140, 95)
BASEBOARD       = (130, 95, 55)

# Chat Bubble
BUBBLE_FONT_SIZE = 26
BUBBLE_PADDING   = 16
BUBBLE_MAX_WIDTH = 420
BUBBLE_BG        = (255, 248, 235)
BUBBLE_BORDER    = (180, 150, 120)
BUBBLE_DURATION  = 200
BUBBLE_TAIL_H    = 20

# Input Box
INPUT_BOX_W     = 420
INPUT_BOX_H     = 50
INPUT_BG        = (50, 45, 40)
INPUT_BORDER    = (130, 120, 105)
INPUT_TEXT_COL  = (255, 250, 235)

# Desk position
DESK_X = WIDTH - 320
DESK_Y = FLOOR_Y + 15
DESK_W = 240
DESK_H = 95

SLIDES_FOLDER = "slides"


BIRTHDAY_MODE = (datetime.now().month == 4 and datetime.now().day == 16)

EMOTION_KEYS = {
    pygame.K_1: "happy",
    pygame.K_2: "confused",
    pygame.K_3: "sad",
    pygame.K_4: "excited",
    pygame.K_5: "thinking",
    pygame.K_6: "focus",
    pygame.K_7: "proud",
    pygame.K_8: "neutral",
}

# ---------------------------------------------------------------------------
#  BIRTHDAY CONFETTI 
# ---------------------------------------------------------------------------

class ConfettiParticle:
    def __init__(self):
        self.reset()
        self.y = random.randint(-100, HEIGHT)
        
    def reset(self):
        self.x = random.randint(0, WIDTH)
        self.y = random.randint(-50, -10)
        self.vx = random.uniform(-1, 1)
        self.vy = random.uniform(1, 3)
        self.rotation = random.uniform(0, 360)
        self.rot_speed = random.uniform(-5, 5)
        self.size = random.randint(6, 12)
        self.color = random.choice([
            (255, 100, 150), (100, 200, 255), (255, 220, 100),
            (150, 255, 150), (255, 150, 100), (200, 150, 255),
        ])
        self.shape = random.choice(["rect", "circle", "star"])
        
    def update(self):
        self.x += self.vx + math.sin(self.y / 30) * 0.5
        self.y += self.vy
        self.rotation += self.rot_speed
        if self.y > HEIGHT + 20:
            self.reset()
            
    def draw(self, screen):
        surf = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
        if self.shape == "rect":
            pygame.draw.rect(surf, self.color, (self.size//2, self.size//2, self.size, self.size//2))
        elif self.shape == "circle":
            pygame.draw.circle(surf, self.color, (self.size, self.size), self.size//2)
        else:
            cx, cy = self.size, self.size
            points = []
            for i in range(5):
                angle = math.radians(i * 72 - 90)
                points.append((cx + math.cos(angle) * self.size//2, cy + math.sin(angle) * self.size//2))
                angle2 = math.radians(i * 72 + 36 - 90)
                points.append((cx + math.cos(angle2) * self.size//4, cy + math.sin(angle2) * self.size//4))
            if len(points) >= 3:
                pygame.draw.polygon(surf, self.color, points)
        rotated = pygame.transform.rotate(surf, self.rotation)
        screen.blit(rotated, (self.x - rotated.get_width()//2, self.y - rotated.get_height()//2))

confetti_particles = [ConfettiParticle() for _ in range(50)] if BIRTHDAY_MODE else []

# ---------------------------------------------------------------------------
#  SLIDESHOW SYSTEM 
# ---------------------------------------------------------------------------

class SlideshowManager:
    def __init__(self):
        self.slides = []
        self.current_index = 0
        self.active = False
        self.folder_path = ""
        
    def load_slides(self, folder_path=SLIDES_FOLDER):
        self.slides = []
        self.folder_path = folder_path
        
        if not os.path.exists(folder_path):
            print(f"Creating slides folder: {folder_path}/")
            os.makedirs(folder_path)
            return False
        
        valid_extensions = ('.png', '.jpg', '.jpeg', '.bmp', '.gif')
        files = sorted([f for f in os.listdir(folder_path) 
                       if f.lower().endswith(valid_extensions)])
        
        for filename in files:
            filepath = os.path.join(folder_path, filename)
            try:
                img = pygame.image.load(filepath).convert_alpha()
                img = self._scale_to_fit(img, BOARD_W - 20, BOARD_H - 20)
                self.slides.append({'image': img, 'name': filename})
            except Exception as e:
                print(f"Could not load {filename}: {e}")
        
        if self.slides:
            self.current_index = 0
            print(f"Loaded {len(self.slides)} slides from {folder_path}/")
            return True
        else:
            print(f"No images found in {folder_path}/")
            return False
    
    def _scale_to_fit(self, image, max_w, max_h):
        img_w, img_h = image.get_size()
        scale = min(max_w / img_w, max_h / img_h)
        return pygame.transform.smoothscale(image, (int(img_w * scale), int(img_h * scale)))
    
    def start(self):
        if not self.slides:
            if not self.load_slides():
                return False
        if self.slides:
            self.active = True
            self.current_index = 0
            return True
        return False
    
    def stop(self):
        self.active = False
    
    def next_slide(self):
        if self.slides:
            self.current_index = (self.current_index + 1) % len(self.slides)
    
    def prev_slide(self):
        if self.slides:
            self.current_index = (self.current_index - 1) % len(self.slides)
    
    def get_current_slide(self):
        if self.slides and 0 <= self.current_index < len(self.slides):
            return self.slides[self.current_index]['image']
        return None
    
    def get_slide_info(self):
        if self.slides:
            return f"{self.current_index + 1}/{len(self.slides)}"
        return "No slides"
    
    def reload(self):
        return self.load_slides(self.folder_path if self.folder_path else SLIDES_FOLDER)

# ---------------------------------------------------------------------------
#  DRAWING SYSTEM 
# ---------------------------------------------------------------------------

class DrawingBoard:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.surface = pygame.Surface((width, height), pygame.SRCALPHA)
        self.clear()
        
        self.drawing = False
        self.last_pos = None
        self.current_color = MARKER_COLORS[1]  # Black default
        self.current_color_num = 1
        self.brush_size = 4
        self.eraser_mode = False
        self.draw_mode_active = False
        
    def clear(self):
        self.surface.fill((0, 0, 0, 0))
        
    def set_color(self, color_key):
        if color_key in MARKER_COLORS:
            self.current_color = MARKER_COLORS[color_key]
            self.current_color_num = color_key
            self.eraser_mode = False
            
    def set_eraser(self):
        self.eraser_mode = True
        
    def increase_brush(self):
        self.brush_size = min(30, self.brush_size + 2)
        
    def decrease_brush(self):
        self.brush_size = max(2, self.brush_size - 2)
        
    def start_drawing(self, pos):
        self.drawing = True
        self.last_pos = pos
        self._draw_point(pos)
        
    def continue_drawing(self, pos):
        if self.drawing and self.last_pos:
            self._draw_line(self.last_pos, pos)
            self.last_pos = pos
            
    def stop_drawing(self):
        self.drawing = False
        self.last_pos = None
        
    def _draw_point(self, pos):
        if self.eraser_mode:
            pygame.draw.circle(self.surface, (255, 255, 255, 255), pos, self.brush_size + 4)
        else:
            pygame.draw.circle(self.surface, self.current_color, pos, self.brush_size)
            
    def _draw_line(self, start, end):
        if self.eraser_mode:
            dist = math.sqrt((end[0] - start[0])**2 + (end[1] - start[1])**2)
            steps = max(1, int(dist / 2))
            for i in range(steps + 1):
                t = i / steps if steps > 0 else 0
                x = int(start[0] + (end[0] - start[0]) * t)
                y = int(start[1] + (end[1] - start[1]) * t)
                pygame.draw.circle(self.surface, (255, 255, 255, 255), (x, y), self.brush_size + 2)
        else:
            pygame.draw.line(self.surface, self.current_color, start, end, self.brush_size * 2)
            pygame.draw.circle(self.surface, self.current_color, end, self.brush_size)
            
    def get_surface(self):
        return self.surface

# ---------------------------------------------------------------------------
# SEASON DETECTION
# ---------------------------------------------------------------------------

def get_current_season():
    month = datetime.now().month
    if month in [12, 1, 2]:
        return "winter"
    elif month in [3, 4, 5]:
        return "spring"
    elif month in [6, 7, 8]:
        return "summer"
    else:
        return "autumn"

def get_season_colors(season):
    palettes = {
        "winter": {
            "primary": (180, 210, 235), "secondary": (220, 235, 250), "accent": (200, 80, 80),
            "plant": [(200, 210, 220), (180, 190, 200), (220, 230, 240)],
            "fairy_light": [(255, 220, 180), (255, 200, 150), (255, 240, 200)],
        },
        "spring": {
            "primary": (255, 200, 220), "secondary": (200, 230, 200), "accent": (255, 180, 200),
            "plant": [(255, 180, 200), (255, 200, 150), (200, 180, 255), (255, 220, 100)],
            "fairy_light": [(255, 200, 220), (200, 255, 200), (255, 255, 180)],
        },
        "summer": {
            "primary": (255, 220, 100), "secondary": (255, 180, 120), "accent": (100, 180, 255),
            "plant": [(255, 200, 100), (255, 150, 100), (255, 180, 80)],
            "fairy_light": [(255, 240, 150), (255, 200, 100), (255, 180, 120)],
        },
        "autumn": {
            "primary": (230, 140, 60), "secondary": (200, 100, 60), "accent": (180, 80, 60),
            "plant": [(215, 85, 55), (235, 115, 50), (195, 60, 50), (245, 140, 55), (230, 175, 60)],
            "fairy_light": [(255, 200, 100), (255, 180, 80), (255, 220, 120)],
        }
    }
    return palettes.get(season, palettes["autumn"])

# ---------------------------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------------------------

def draw_speech_bubble(surf, x, y, text, font):
    if not text: return
    words = text.split(" ")
    lines, current = [], []
    for word in words:
        test_line = " ".join(current + [word])
        if font.size(test_line)[0] <= BUBBLE_MAX_WIDTH:
            current.append(word)
        else:
            if current: lines.append(" ".join(current))
            current = [word]
    if current: lines.append(" ".join(current))
    if not lines: return

    rendered = [font.render(line, True, (60, 50, 40)) for line in lines]
    max_w = max(r.get_width() for r in rendered)
    line_h = rendered[0].get_height()
    bub_w = max_w + BUBBLE_PADDING * 2
    bub_h = line_h * len(rendered) + BUBBLE_PADDING * 2

    bub_x = max(10, min(x - bub_w // 2, WIDTH - bub_w - 10))
    bub_y = max(10, y - bub_h - BUBBLE_TAIL_H)

    rect = pygame.Rect(bub_x, bub_y, bub_w, bub_h)
    pygame.draw.rect(surf, (0, 0, 0, 15), rect.move(4, 4), border_radius=25)
    pygame.draw.rect(surf, BUBBLE_BG, rect, border_radius=25)
    pygame.draw.rect(surf, BUBBLE_BORDER, rect, 3, border_radius=25)

    tail_top = bub_y + bub_h
    tx = max(bub_x + 20, min(x, bub_x + bub_w - 20))
    tail_pts = [(tx - 16, tail_top - 2), (tx + 16, tail_top - 2), (tx, tail_top + BUBBLE_TAIL_H)]
    pygame.draw.polygon(surf, BUBBLE_BG, tail_pts)
    pygame.draw.line(surf, BUBBLE_BORDER, tail_pts[0], tail_pts[2], 3)
    pygame.draw.line(surf, BUBBLE_BORDER, tail_pts[1], tail_pts[2], 3)

    ty = bub_y + BUBBLE_PADDING
    for r in rendered:
        surf.blit(r, (bub_x + (bub_w - r.get_width()) // 2, ty))
        ty += line_h

def draw_pointer_cursor(surf, x, y):
    pts = [(x, y), (x + 1, y + 32), (x + 11, y + 24),
           (x + 17, y + 37), (x + 24, y + 34), (x + 16, y + 21), (x + 26, y + 17)]
    pygame.draw.polygon(surf, (255, 255, 255), pts)
    pygame.draw.polygon(surf, (40, 35, 30), pts, 2)
    pygame.draw.circle(surf, (220, 55, 55), (x + 1, y + 1), 3)

def _draw_soft_shadow(screen, rect, offset=6, alpha=30, border_radius=0):
    shadow = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    pygame.draw.rect(shadow, (0, 0, 0, alpha), (0, 0, rect.w, rect.h), border_radius=border_radius)
    screen.blit(shadow, (rect.x + offset, rect.y + offset))

# ---------------------------------------------------------------------------
#  BIRTHDAY HAT & DECORATIONS 
# ---------------------------------------------------------------------------

def draw_birthday_hat(screen, blob, size_factor):
    x, y = blob.x, blob.y
    z = getattr(blob, 'z', 0)
    vz = getattr(blob, 'vz', 0)
    is_jumping = getattr(blob, 'is_jumping', False)
    landing_timer = getattr(blob, 'landing_timer', 0)
    
    time_ticks = pygame.time.get_ticks()
    breath = math.sin(time_ticks / 300.0) * 0.025
    
    stretch_x, stretch_y = 1.0 - breath, 1.0 + breath
    
    if is_jumping:
        v_stretch = min(0.25, abs(vz) * 0.015)
        stretch_y += v_stretch
        stretch_x -= v_stretch * 0.5
    elif landing_timer > 0:
        factor = math.sin((15 - landing_timer) / 15.0 * math.pi)
        stretch_x += factor * 0.25
        stretch_y -= factor * 0.25
    
    size = 12.0 * size_factor
    rad = int(size)
    base_y = y + rad + z
    blob_top_y = base_y - int(2 * rad * stretch_y)
    
    hat_x, hat_y = int(x), int(blob_top_y)
    hat_height = int(55 * stretch_y)
    hat_base_width = int(45 * stretch_x)
    
    stripe_colors = [(255, 100, 150), (255, 220, 100), (100, 200, 255), (255, 150, 100), (200, 150, 255)]
    
    for i in range(5):
        t1, t2 = i / 5, (i + 1) / 5
        y1, y2 = hat_y - hat_height * t1, hat_y - hat_height * t2
        w1, w2 = hat_base_width * (1 - t1), hat_base_width * (1 - t2)
        stripe_pts = [(hat_x - w2//2, y2), (hat_x + w2//2, y2), (hat_x + w1//2, y1), (hat_x - w1//2, y1)]
        pygame.draw.polygon(screen, stripe_colors[i], stripe_pts)
    
    pygame.draw.polygon(screen, (80, 60, 60), [(hat_x, hat_y - hat_height), (hat_x - hat_base_width//2, hat_y), (hat_x + hat_base_width//2, hat_y)], 3)
    
    pom_colors = [(255, 100, 150), (255, 220, 100), (100, 200, 255)]
    for i, col in enumerate(pom_colors):
        pygame.draw.circle(screen, col, (int(hat_x + math.cos(i * 2.1) * 6), int(hat_y - hat_height + math.sin(i * 2.1) * 6)), 8)
    pygame.draw.circle(screen, (255, 255, 255), (hat_x, hat_y - hat_height - 2), 5)
    
    band_y = int(base_y - rad * stretch_y * 0.5)
    pygame.draw.line(screen, (100, 80, 80), (hat_x - hat_base_width//2, hat_y), (int(hat_x - rad * stretch_x - 5), band_y), 2)
    pygame.draw.line(screen, (100, 80, 80), (hat_x + hat_base_width//2, hat_y), (int(hat_x + rad * stretch_x + 5), band_y), 2)

def get_blob_head_position(blob, size_factor):
    z = getattr(blob, 'z', 0)
    vz = getattr(blob, 'vz', 0)
    is_jumping = getattr(blob, 'is_jumping', False)
    landing_timer = getattr(blob, 'landing_timer', 0)
    
    breath = math.sin(pygame.time.get_ticks() / 300.0) * 0.025
    stretch_y = 1.0 + breath
    
    if is_jumping:
        stretch_y += min(0.25, abs(vz) * 0.015)
    elif landing_timer > 0:
        stretch_y -= math.sin((15 - landing_timer) / 15.0 * math.pi) * 0.25
    
    size = 12.0 * size_factor
    rad = int(size)
    return int(blob.x), int(blob.y + rad + z - int(2 * rad * stretch_y))

def draw_balloon(screen, x, y, color, string_bottom_y):
    t = pygame.time.get_ticks() / 1000.0
    float_x = x + math.sin(t * 2 + x) * 5
    float_y = y + math.sin(t * 1.5 + x * 0.1) * 8
    
    pygame.draw.ellipse(screen, color, (float_x - 20, float_y - 30, 40, 55))
    pygame.draw.ellipse(screen, (255, 255, 255, 150), (float_x - 12, float_y - 22, 12, 18))
    pygame.draw.polygon(screen, color, [(float_x - 5, float_y + 22), (float_x + 5, float_y + 22), (float_x, float_y + 30)])
    
    string_points = [(float_x + math.sin(t * 3 + i * 0.5) * 5, float_y + 30 + (string_bottom_y - float_y - 30) * (i / 9)) for i in range(10)]
    if len(string_points) > 1:
        pygame.draw.lines(screen, (150, 150, 150), False, string_points, 2)

def draw_birthday_banner(screen, x, y, width):
    banner_h = 40
    pygame.draw.rect(screen, (255, 100, 150), (x, y, width, banner_h), border_radius=10)
    pygame.draw.rect(screen, (255, 150, 180), (x + 4, y + 4, width - 8, banner_h - 8), border_radius=8)
    
    for i in range(int(width // 20)):
        pygame.draw.circle(screen, (255, 100, 150), (x + 10 + i * 20, y + banner_h), 8)
    
    font = pygame.font.SysFont("comic sans ms,arial", 22, bold=True)
    text_surf = font.render("HAPPY BIRTHDAY!", True, (255, 255, 255))
    screen.blit(text_surf, (x + width//2 - text_surf.get_width()//2, y + 8))

def draw_birthday_cake(screen, cx, cy):
    pygame.draw.ellipse(screen, (240, 235, 230), (cx - 30, cy + 15, 60, 15))
    pygame.draw.rect(screen, (255, 220, 200), (cx - 25, cy - 5, 50, 25), border_radius=4)
    for i in range(5):
        pygame.draw.ellipse(screen, (255, 180, 200), (cx - 20 + i * 10, cy - 5, 8, 8 + (i % 2) * 5))
    pygame.draw.rect(screen, (255, 200, 220), (cx - 20, cy - 25, 40, 22), border_radius=4)
    pygame.draw.ellipse(screen, (255, 240, 245), (cx - 18, cy - 28, 36, 10))
    
    candle_colors = [(255, 100, 150), (100, 200, 255), (255, 220, 100)]
    for i, col in enumerate(candle_colors):
        candle_x = cx - 12 + i * 12
        pygame.draw.rect(screen, col, (candle_x - 3, cy - 42, 6, 18), border_radius=2)
        t = pygame.time.get_ticks() / 100.0
        flame_y = cy - 48 + math.sin(t + i * 2) * 2
        pygame.draw.ellipse(screen, (255, 200, 100), (candle_x - 4, flame_y - 8, 8, 12))
        pygame.draw.ellipse(screen, (255, 255, 200), (candle_x - 2, flame_y - 4, 4, 8))

# ---------------------------------------------------------------------------
# FAIRY LIGHTS
# ---------------------------------------------------------------------------

def _draw_fairy_lights(screen, start_x, end_x, y, season_colors, birthday=False):
    t = pygame.time.get_ticks() / 1000.0
    
    points = [(x, y + math.sin((x - start_x) / (end_x - start_x) * math.pi) * 12) for x in range(start_x, end_x + 1, 8)]
    if len(points) > 1:
        pygame.draw.lines(screen, (80, 70, 60), False, points, 2)
    
    light_colors = [(255, 100, 150), (100, 200, 255), (255, 220, 100), (150, 255, 150), (255, 150, 100), (200, 150, 255)] if birthday else season_colors["fairy_light"]
    
    for i, x in enumerate(range(start_x + 15, end_x - 10, 25)):
        progress = (x - start_x) / (end_x - start_x)
        ly = y + math.sin(progress * math.pi) * 12 + 3
        twinkle = (math.sin(t * 3 + i * 1.5) + 1) / 2
        size = int(4 + twinkle * 2)
        col = light_colors[i % len(light_colors)]
        
        glow_surf = pygame.Surface((size * 4, size * 4), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*col, int(50 + twinkle * 50)), (size * 2, size * 2), size * 2)
        screen.blit(glow_surf, (x - size * 2, int(ly) - size * 2))
        pygame.draw.circle(screen, col, (x, int(ly)), size)

# ---------------------------------------------------------------------------
# TEACHER'S DESK & DECORATIONS
# ---------------------------------------------------------------------------

def _draw_teacher_desk(screen, dx, dy, dw, dh, season, birthday=False):
    _draw_soft_shadow(screen, pygame.Rect(dx, dy, dw, dh), offset=10, alpha=35)
    
    desk_top, desk_front, accent, metal = (85, 65, 50), (70, 52, 40), (180, 140, 100), (80, 85, 90)
    
    pygame.draw.rect(screen, metal, (dx + 20, dy + 20, 8, dh - 20))
    pygame.draw.rect(screen, metal, (dx + dw - 28, dy + 20, 8, dh - 20))
    pygame.draw.rect(screen, metal, (dx + 20, dy + dh - 25, dw - 40, 6))
    pygame.draw.ellipse(screen, (60, 60, 65), (dx + 15, dy + dh - 8, 18, 8))
    pygame.draw.ellipse(screen, (60, 60, 65), (dx + dw - 33, dy + dh - 8, 18, 8))
    
    pygame.draw.rect(screen, desk_front, (dx + 30, dy + 25, dw - 60, dh - 35), border_radius=3)
    pygame.draw.rect(screen, desk_top, (dx - 8, dy, dw + 16, 22), border_radius=3)
    pygame.draw.rect(screen, accent, (dx - 8, dy + 18, dw + 16, 4), border_radius=1)
    
    # Props
    props_surf = pygame.Surface((dw + 50, 100), pygame.SRCALPHA)
    
    if not birthday:
        pygame.draw.circle(props_surf, (200, 45, 45), (30, 73), 14)
        pygame.draw.circle(props_surf, (180, 35, 35), (33, 77), 14)
        pygame.draw.line(props_surf, (90, 60, 40), (30, 59), (32, 53), 3)
    
    for i, col in enumerate([(70, 100, 160), (160, 70, 90), (200, 160, 60)]):
        pygame.draw.rect(props_surf, col, (65, 73 - i*8, 35, 7), border_radius=1)
    
    pygame.draw.rect(props_surf, (220, 180, 140), (120, 57, 22, 28), border_radius=3)
    pygame.draw.line(props_surf, (240, 210, 80), (125, 57), (123, 43), 3)
    pygame.draw.line(props_surf, (80, 80, 200), (131, 57), (133, 45), 3)
    pygame.draw.line(props_surf, (200, 60, 60), (137, 57), (140, 47), 3)
    
    pygame.draw.polygon(props_surf, (60, 60, 65), [(155, 80), (210, 80), (210, 63), (155, 63)])
    pygame.draw.polygon(props_surf, (180, 150, 90), [(158, 77), (207, 77), (207, 66), (158, 66)])
    font_tiny = pygame.font.SysFont("georgia,times", 11, bold=True)
    props_surf.blit(font_tiny.render("Marko", True, (50, 40, 30)), (163, 67))
    
    pygame.draw.rect(props_surf, (240, 240, 235), (225, 63, 20, 22), border_radius=4)
    pygame.draw.arc(props_surf, (200, 200, 195), (239, 67, 14, 14), -math.pi/2, math.pi/2, 3)
    pygame.draw.rect(props_surf, (101, 67, 33), (228, 66, 14, 6), border_radius=2)
    
    t = pygame.time.get_ticks() / 250.0
    for i in range(3):
        sy = 59 - (t * 4 + i * 7) % 18
        sx = 235 + math.sin(t * 1.5 + i * 2) * 4
        alpha = max(0, 200 - int((59 - sy) * 15))
        if alpha > 0:
            pygame.draw.circle(props_surf, (255, 255, 255, alpha//2), (int(sx), int(sy)), 3)
    
    screen.blit(props_surf, (dx - 25, dy - 75))
    
    if birthday:
        draw_birthday_cake(screen, dx + 35, dy - 30)

def _draw_welcome_sign(screen, wx, wy, season_colors, birthday=False):
    _draw_soft_shadow(screen, pygame.Rect(wx, wy, 120, 50), offset=4, border_radius=10)
    bg_color = (255, 150, 180) if birthday else season_colors["primary"]
    text = "🎂 Birthday!" if birthday else "Welcome!"
    
    pygame.draw.rect(screen, (255, 245, 230), (wx, wy, 120, 50), border_radius=10)
    pygame.draw.rect(screen, bg_color, (wx + 4, wy + 4, 112, 42), border_radius=8)
    pygame.draw.rect(screen, (200, 180, 150), (wx, wy, 120, 50), 3, border_radius=10)
    
    font_welcome = pygame.font.SysFont("comic sans ms,arial", 16, bold=True)
    screen.blit(font_welcome.render(text, True, (255, 255, 255)), (wx + 60 - font_welcome.size(text)[0]//2, wy + 14))
    
    pygame.draw.line(screen, (160, 140, 120), (wx + 30, wy - 15), (wx + 30, wy), 2)
    pygame.draw.line(screen, (160, 140, 120), (wx + 90, wy - 15), (wx + 90, wy), 2)

def _draw_window_with_season(screen, wx, wy, ww, wh, season, season_colors):
    _draw_soft_shadow(screen, pygame.Rect(wx, wy, ww, wh))
    sky_colors = {"winter": (200, 215, 235), "spring": (180, 220, 255), "summer": (135, 200, 255), "autumn": (200, 180, 160)}
    pygame.draw.rect(screen, sky_colors.get(season, (180, 210, 240)), (wx, wy, ww, wh))
    
    pygame.draw.rect(screen, (245, 245, 245), (wx, wy, ww, wh), 6, border_radius=2)
    pygame.draw.rect(screen, (245, 245, 245), (wx + ww//2 - 3, wy, 6, wh))
    pygame.draw.rect(screen, (245, 245, 245), (wx, wy + wh//2 - 3, ww, 6))
    
    c_col = season_colors["primary"]
    pygame.draw.polygon(screen, c_col, [(wx - 8, wy - 4), (wx + 22, wy - 4), (wx + 14, wy + wh), (wx - 8, wy + wh)])
    pygame.draw.polygon(screen, c_col, [(wx + ww - 22, wy - 4), (wx + ww + 8, wy - 4), (wx + ww + 8, wy + wh), (wx + ww - 14, wy + wh)])
    
    pygame.draw.rect(screen, (100, 90, 85), (wx - 15, wy - 10, ww + 30, 6), border_radius=3)
    pygame.draw.rect(screen, (180, 130, 80), (wx - 10, wy + wh, ww + 20, 12), border_radius=2)

def _draw_student_artwork(screen, ax, ay, season):
    pygame.draw.line(screen, (160, 140, 120), (ax - 10, ay), (ax + 95, ay - 5), 2)
    for i, col in enumerate([(255, 235, 200), (255, 230, 210), (255, 220, 220)]):
        px, py = ax + i * 32, ay + 5 + (i % 2) * 8
        paper_surf = pygame.Surface((28, 35), pygame.SRCALPHA)
        pygame.draw.rect(paper_surf, col, (0, 0, 28, 35), border_radius=2)
        pygame.draw.circle(paper_surf, (255, 200, 50), (14, 18), 8)
        screen.blit(pygame.transform.rotate(paper_surf, (i - 1) * 5), (px - 14, py))
        pygame.draw.rect(screen, (200, 180, 160), (px - 3, py - 4, 8, 8))

def _draw_calendar(screen, cx, cy, cw, ch):
    _draw_soft_shadow(screen, pygame.Rect(cx, cy, cw, ch), offset=3)
    now = datetime.now()
    month_names = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    day_names = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
    
    pygame.draw.rect(screen, (255, 250, 245), (cx, cy, cw, ch), border_radius=4)
    pygame.draw.rect(screen, (180, 170, 160), (cx, cy, cw, ch), 2, border_radius=4)
    
    header_col = (255, 100, 150) if BIRTHDAY_MODE else (200, 100, 70)
    pygame.draw.rect(screen, header_col, (cx, cy, cw, 20), border_radius=4)
    pygame.draw.rect(screen, header_col, (cx, cy + 12, cw, 8))
    
    font_month = pygame.font.SysFont("arial", 10, bold=True)
    screen.blit(font_month.render(month_names[now.month - 1], True, (255, 255, 255)), (cx + cw//2 - 12, cy + 4))
    
    font_day = pygame.font.SysFont("arial", 26, bold=True)
    day_text = font_day.render(str(now.day), True, (60, 50, 50))
    screen.blit(day_text, (cx + cw//2 - day_text.get_width()//2, cy + 24))
    
    font_dow = pygame.font.SysFont("arial", 9)
    screen.blit(font_dow.render(day_names[now.weekday()], True, (120, 110, 100)), (cx + cw//2 - 12, cy + ch - 15))

def _draw_clock(screen, cx, cy, radius):
    _draw_soft_shadow(screen, pygame.Rect(cx-radius, cy-radius, radius*2, radius*2), offset=4, border_radius=radius)
    now = datetime.now()
    
    pygame.draw.circle(screen, (250, 245, 235), (cx, cy), radius)
    pygame.draw.circle(screen, (100, 85, 70), (cx, cy), radius, 5)
    
    for i in range(12):
        a = math.radians(i * 30 - 90)
        pygame.draw.line(screen, (100, 85, 70), 
                        (int(cx + math.cos(a) * (radius - 10)), int(cy + math.sin(a) * (radius - 10))),
                        (int(cx + math.cos(a) * (radius - 5)), int(cy + math.sin(a) * (radius - 5))), 2)
    
    hour = now.hour % 12 + now.minute / 60.0
    minute = now.minute + now.second / 60.0
    second = now.second + now.microsecond / 1000000.0
    
    for angle, length, width, color in [
        (hour * 30 - 90, radius * 0.45, 4, (60, 50, 45)),
        (minute * 6 - 90, radius * 0.65, 3, (60, 50, 45)),
        (second * 6 - 90, radius * 0.7, 2, (200, 80, 80))
    ]:
        rad_angle = math.radians(angle)
        pygame.draw.line(screen, color, (cx, cy), (int(cx + math.cos(rad_angle) * length), int(cy + math.sin(rad_angle) * length)), width)
    
    pygame.draw.circle(screen, (200, 80, 80), (cx, cy), 5)

def _draw_motivational_poster(screen, px, py, pw, ph, season_colors, birthday=False):
    _draw_soft_shadow(screen, pygame.Rect(px, py, pw, ph), offset=4)
    bg_col = (255, 200, 220) if birthday else season_colors["primary"]
    
    pygame.draw.rect(screen, (255, 250, 245), (px, py, pw, ph), border_radius=5)
    pygame.draw.rect(screen, bg_col, (px + 4, py + 4, pw - 8, ph - 8), border_radius=4)
    pygame.draw.rect(screen, (200, 180, 150), (px, py, pw, ph), 3, border_radius=5)
    
    font_med = pygame.font.SysFont("comic sans ms,arial", 11, bold=True)
    lines = ["MAKE A", "WISH!", "🎂"] if birthday else ["YOU'RE", "DOING", "GREAT!"]
    
    y_offset = 18
    for line in lines:
        text = font_med.render(line, True, (255, 255, 255))
        screen.blit(text, (px + pw//2 - text.get_width()//2, py + y_offset))
        y_offset += 16

def _draw_hanging_plant(screen, px, py, season_colors):
    for dx, dy in [(-15, 10), (15, 10), (0, 15)]:
        pygame.draw.line(screen, (210, 190, 160), (px, py - 30), (px + dx, py + dy), 2)
    pygame.draw.circle(screen, (200, 180, 150), (px, py - 30), 4)
    
    pygame.draw.polygon(screen, (200, 120, 80), [(px - 14, py + 5), (px + 14, py + 5), (px + 10, py + 28), (px - 10, py + 28)])
    pygame.draw.rect(screen, (210, 130, 90), (px - 16, py, 32, 8), border_radius=2)
    
    rng = random.Random(42)
    for i in range(5):
        vx, vy = px + rng.randint(-12, 12), py + 28
        for j in range(4):
            vx += rng.randint(-8, 8)
            vy += rng.randint(8, 15)
            pygame.draw.circle(screen, rng.choice(season_colors["plant"]), (vx, vy), rng.randint(5, 8))

def _draw_plant(screen, px, py, season_colors):
    pygame.draw.ellipse(screen, (0, 0, 0, 25), (px - 25, py + 18, 50, 14))
    pot_pts = [(px - 18, py - 18), (px + 18, py - 18), (px + 12, py + 22), (px - 12, py + 22)]
    pygame.draw.polygon(screen, (190, 105, 65), pot_pts)
    pygame.draw.polygon(screen, (145, 75, 45), pot_pts, 3)
    pygame.draw.rect(screen, (200, 115, 75), (px - 21, py - 26, 42, 10), border_radius=3)
    
    rng = random.Random(px)
    for _ in range(14):
        pygame.draw.circle(screen, rng.choice(season_colors["plant"]), 
                          (px + rng.randint(-28, 28), py - 38 + rng.randint(-32, 8)), rng.randint(12, 22))

def _draw_cozy_rug(screen, rx, ry, rw, rh, season_colors):
    rug_surf = pygame.Surface((rw, rh), pygame.SRCALPHA)
    pygame.draw.ellipse(rug_surf, (*season_colors["primary"], 190), (0, 0, rw, rh))
    for shrink in range(20, 85, 20):
        color = (*season_colors["secondary"], 180) if shrink % 40 == 0 else (*season_colors["primary"][:3], 160)
        pygame.draw.ellipse(rug_surf, color, (shrink, shrink//2, rw - shrink*2, rh - shrink))
    screen.blit(rug_surf, (rx, ry))

def _draw_alphabet_banner(screen, font_small, y_top, x_start, x_end, season_colors, birthday=False):
    if birthday:
        letters = "HAPPY BIRTHDAY!"
        base_colors = [(255, 100, 150), (255, 180, 100), (255, 220, 100), (100, 220, 150), (100, 180, 255), (180, 100, 255)]
    else:
        letters = "WELCOME TO CLASS"
        base_colors = [season_colors["primary"], season_colors["secondary"], (245, 165, 65), season_colors["accent"], (80, 165, 230), (165, 95, 215)]
    
    n = len(letters)
    points = [(x, y_top + math.sin((x - x_start) / (x_end - x_start) * math.pi) * 14) for x in range(int(x_start), int(x_end) + 10, 10)]
    pygame.draw.lines(screen, (165, 145, 125), False, points, 2)

    for i, ch in enumerate(letters):
        if ch == " ": continue
        progress = (i + 0.5) / n
        cx = x_start + progress * (x_end - x_start)
        cy = y_top + math.sin(progress * math.pi) * 14
        
        pygame.draw.polygon(screen, base_colors[i % len(base_colors)], [(cx - 14, cy), (cx + 14, cy), (cx, cy + 32)])
        screen.blit(font_small.render(ch, True, (255, 255, 255)), (cx - font_small.size(ch)[0] // 2, cy + 3))

# ---------------------------------------------------------------------------
# CLASSROOM DRAWING
# ---------------------------------------------------------------------------

def draw_classroom_background(screen, fonts):
    floor_y = FLOOR_Y
    season = get_current_season()
    season_colors = get_season_colors(season)
    birthday = BIRTHDAY_MODE

    wall_color = (255, 245, 248) if birthday else (
        int(WALL_COLOR[0] * 0.95 + season_colors["primary"][0] * 0.05),
        int(WALL_COLOR[1] * 0.95 + season_colors["primary"][1] * 0.05),
        int(WALL_COLOR[2] * 0.95 + season_colors["primary"][2] * 0.05)
    )
    
    screen.fill(wall_color)
    pygame.draw.rect(screen, FLOOR_COLOR, (0, floor_y, WIDTH, HEIGHT - floor_y))

    for row, py in enumerate(range(floor_y + 10, HEIGHT, 35)):
        pygame.draw.rect(screen, FLOOR_COLOR if row % 2 == 0 else (220, 185, 140), (0, py, WIDTH, 33))
        pygame.draw.line(screen, FLOOR_DARK, (0, py), (WIDTH, py), 1)
        for px in range(80 if row % 2 == 0 else 150, WIDTH, 180):
            pygame.draw.line(screen, FLOOR_DARK, (px, py), (px, py + 33), 1)

    pygame.draw.rect(screen, BASEBOARD, (0, floor_y, WIDTH, 10))
    pygame.draw.line(screen, (160, 115, 75), (0, floor_y + 10), (WIDTH, floor_y + 10), 2)

    if birthday:
        balloon_colors = [(255, 100, 150), (100, 200, 255), (255, 220, 100), (150, 255, 180)]
        for i, (bx, by) in enumerate([(80, 120), (160, 150), (1120, 130), (1200, 160)]):
            draw_balloon(screen, bx, by, balloon_colors[i], floor_y)

    _draw_fairy_lights(screen, 30, BOARD_X - 20, 55, season_colors, birthday)
    _draw_fairy_lights(screen, BOARD_X + BOARD_W + 20, WIDTH - 30, 55, season_colors, birthday)

    if birthday:
        draw_birthday_banner(screen, BOARD_X + 50, 8, BOARD_W - 100)
    
    _draw_welcome_sign(screen, 35, 75, season_colors, birthday)
    _draw_window_with_season(screen, 35, 145, 120, 100, season, season_colors)
    _draw_student_artwork(screen, 35, 265, season)
    _draw_hanging_plant(screen, 100, 330, season_colors)
    
    right_start = BOARD_X + BOARD_W + 25
    _draw_clock(screen, right_start + 50, 90, radius=32)
    _draw_motivational_poster(screen, right_start + 10, 140, 80, 80, season_colors, birthday)
    _draw_calendar(screen, right_start + 100, 140, 55, 75)
    _draw_hanging_plant(screen, right_start + 50, 260, season_colors)

    if not birthday:
        _draw_alphabet_banner(screen, pygame.font.SysFont("arial", 15, bold=True), 8, BOARD_X, BOARD_X + BOARD_W, season_colors, birthday)

    # Board stand
    leg_color, leg_shadow, leg_w = (155, 160, 165), (105, 110, 115), 16
    leg_left_x, leg_right_x = BOARD_X + 50, BOARD_X + BOARD_W - 66
    leg_top, leg_h = BOARD_Y + BOARD_H, floor_y - BOARD_Y - BOARD_H

    for lx in [leg_left_x, leg_right_x]:
        pygame.draw.rect(screen, leg_color, (lx, leg_top, leg_w, leg_h))
        pygame.draw.line(screen, leg_shadow, (lx + leg_w - 3, leg_top), (lx + leg_w - 3, floor_y), 3)

    crossbar_y = floor_y - (leg_h // 2) - 5
    pygame.draw.rect(screen, leg_color, (leg_left_x, crossbar_y, leg_right_x - leg_left_x + leg_w, 10))
    pygame.draw.line(screen, leg_shadow, (leg_left_x, crossbar_y + 7), (leg_right_x + leg_w, crossbar_y + 7), 3)

    for lx in [leg_left_x, leg_right_x]:
        pygame.draw.rect(screen, (75, 80, 85), (lx - 8, floor_y - 10, leg_w + 16, 10), border_radius=4)

    # Marker tray
    tray_x, tray_y = BOARD_X - 10, BOARD_Y + BOARD_H
    pygame.draw.rect(screen, (215, 220, 225), (tray_x, tray_y, BOARD_W + 20, 14), border_radius=4)
    pygame.draw.rect(screen, (165, 170, 175), (tray_x, tray_y, BOARD_W + 20, 14), 2, border_radius=4)

    # Show first 6 markers on tray
    for i in range(6):
        col = MARKER_COLORS[i + 1]
        mx = tray_x + 25 + (i * 32)
        pygame.draw.rect(screen, col, (mx, tray_y - 4, 24, 5), border_radius=2)
        pygame.draw.rect(screen, (35, 35, 35), (mx + 18, tray_y - 4, 6, 5), border_radius=2)

    _draw_cozy_rug(screen, WIDTH // 2 - 200, floor_y + 45, 400, 160, season_colors)
    _draw_plant(screen, 55, floor_y - 5, season_colors)
    _draw_plant(screen, WIDTH - 55, floor_y - 5, season_colors)

def draw_board(screen, drawing_board, slideshow):
    _draw_soft_shadow(screen, pygame.Rect(BOARD_X, BOARD_Y, BOARD_W, BOARD_H), offset=8)
    
    board_rect = pygame.Rect(BOARD_X, BOARD_Y, BOARD_W, BOARD_H)
    pygame.draw.rect(screen, BOARD_COLOR, board_rect)
    
    if slideshow.active:
        slide = slideshow.get_current_slide()
        if slide:
            screen.blit(slide, (BOARD_X + (BOARD_W - slide.get_width()) // 2, BOARD_Y + (BOARD_H - slide.get_height()) // 2))
    else:
        screen.blit(drawing_board.get_surface(), (BOARD_X, BOARD_Y))
    
    pygame.draw.rect(screen, (65, 70, 75), board_rect, 10, border_radius=4)
    
    inner_shadow = pygame.Surface((BOARD_W - 20, BOARD_H - 20), pygame.SRCALPHA)
    pygame.draw.rect(inner_shadow, (0, 0, 0, 12), (0, 0, BOARD_W - 20, 8))
    pygame.draw.rect(inner_shadow, (0, 0, 0, 8), (0, 0, 8, BOARD_H - 20))
    screen.blit(inner_shadow, (BOARD_X + 10, BOARD_Y + 10))

def draw_teacher_desk_layer(screen):
    _draw_teacher_desk(screen, DESK_X, DESK_Y, DESK_W, DESK_H, get_current_season(), BIRTHDAY_MODE)

def draw_confetti(screen):
    for particle in confetti_particles:
        particle.update()
        particle.draw(screen)

# ---------------------------------------------------------------------------
# COLOR PICKER UI
# ---------------------------------------------------------------------------

def draw_color_picker(screen, drawing_board, fonts):
    """Draw a color picker panel when in draw mode"""
    panel_x = BOARD_X + BOARD_W + 15
    panel_y = BOARD_Y + 10
    panel_w = 80
    panel_h = 200
    
    # Panel background
    panel_surf = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
    panel_surf.fill((40, 40, 45, 220))
    screen.blit(panel_surf, (panel_x, panel_y))
    pygame.draw.rect(screen, (80, 80, 85), (panel_x, panel_y, panel_w, panel_h), 2, border_radius=8)
    
    # Title
    title = fonts["status"].render("Colors", True, (255, 255, 255))
    screen.blit(title, (panel_x + panel_w//2 - title.get_width()//2, panel_y + 5))
    
    # Color swatches (3x3 grid)
    swatch_size = 20
    start_x = panel_x + 10
    start_y = panel_y + 28
    
    for i in range(9):
        row, col = i // 3, i % 3
        sx = start_x + col * (swatch_size + 5)
        sy = start_y + row * (swatch_size + 5)
        color = MARKER_COLORS[i + 1]
        
        # Highlight selected color
        if drawing_board.current_color_num == i + 1 and not drawing_board.eraser_mode:
            pygame.draw.rect(screen, (255, 255, 255), (sx - 3, sy - 3, swatch_size + 6, swatch_size + 6), border_radius=4)
        
        pygame.draw.rect(screen, color, (sx, sy, swatch_size, swatch_size), border_radius=3)
        pygame.draw.rect(screen, (100, 100, 100), (sx, sy, swatch_size, swatch_size), 1, border_radius=3)
        
        # Number label
        num_text = fonts["status"].render(str(i + 1), True, (200, 200, 200))
        screen.blit(num_text, (sx + swatch_size//2 - num_text.get_width()//2, sy + swatch_size + 2))
    
    # Eraser button
    eraser_y = start_y + 3 * (swatch_size + 5) + 20
    eraser_rect = pygame.Rect(panel_x + 10, eraser_y, panel_w - 20, 24)
    
    if drawing_board.eraser_mode:
        pygame.draw.rect(screen, (255, 255, 255), eraser_rect, border_radius=4)
        pygame.draw.rect(screen, (100, 100, 100), eraser_rect, 2, border_radius=4)
        eraser_text = fonts["status"].render("🧽 Eraser", True, (40, 40, 40))
    else:
        pygame.draw.rect(screen, (70, 70, 75), eraser_rect, border_radius=4)
        pygame.draw.rect(screen, (100, 100, 100), eraser_rect, 1, border_radius=4)
        eraser_text = fonts["status"].render("🧽 Eraser", True, (200, 200, 200))
    
    screen.blit(eraser_text, (eraser_rect.centerx - eraser_text.get_width()//2, eraser_rect.centery - eraser_text.get_height()//2))
    
    # Brush size indicator
    size_y = eraser_y + 35
    size_text = fonts["status"].render(f"Size: {drawing_board.brush_size}", True, (200, 200, 200))
    screen.blit(size_text, (panel_x + panel_w//2 - size_text.get_width()//2, size_y))
    
    # Brush preview
    preview_y = size_y + 20
    pygame.draw.circle(screen, drawing_board.current_color if not drawing_board.eraser_mode else (200, 200, 200), 
                      (panel_x + panel_w//2, preview_y + 10), drawing_board.brush_size)
    
    return panel_x, panel_y, panel_w, panel_h

# ---------------------------------------------------------------------------
# GAME CLASS
# ---------------------------------------------------------------------------

class TeacherBlobGame:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(CAPTION)
        self.clock = pygame.time.Clock()

        self.fonts = {
            "bubble": pygame.font.SysFont("segoeui,arial", BUBBLE_FONT_SIZE),
            "small":  pygame.font.SysFont("segoeui,arial", 17),
            "input":  pygame.font.SysFont("segoeui,arial", 24),
            "status": pygame.font.SysFont("segoeui,arial", 14),
        }

        self.blob = Blob(
            x=BLOB_START_X, y=BLOB_START_Y,
            cfg={"hue": BLOB_HUE, "eyes": 2, "outline": 3, "size_factor": BLOB_SIZE_FACTOR},
            skin="Default", max_hp=9999, speed=BLOB_SPEED,
        )

        self.message = ""
        self.message_timer = 0
        self.input_active = False
        self.input_text = ""
        self.input_rect = pygame.Rect(20, HEIGHT - INPUT_BOX_H - 20, INPUT_BOX_W, INPUT_BOX_H)
        self.show_controls = True
        
        self.drawing_board = DrawingBoard(BOARD_W, BOARD_H)
        self.slideshow = SlideshowManager()
        
        self.status_message = ""
        self.status_timer = 0

    def show_status(self, message, duration=120):
        self.status_message = message
        self.status_timer = duration

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
                
            if event.type == pygame.KEYDOWN:
                if self.input_active:
                    if event.key == pygame.K_RETURN:
                        stripped = self.input_text.strip()
                        if stripped:
                            self.message = stripped
                            self.message_timer = BUBBLE_DURATION
                        self.input_active = False
                        self.input_text = ""
                    elif event.key == pygame.K_ESCAPE:
                        self.input_active = False
                        self.input_text = ""
                    elif event.key == pygame.K_BACKSPACE:
                        self.input_text = self.input_text[:-1]
                    elif event.unicode and event.unicode.isprintable():
                        self.input_text += event.unicode
                else:
                    # TAB - Toggle draw mode
                    if event.key == pygame.K_TAB:
                        if not self.slideshow.active:
                            self.drawing_board.draw_mode_active = not self.drawing_board.draw_mode_active
                            self.drawing_board.eraser_mode = False
                            self.show_status("✏️ Draw mode ON - Use 1-9 for colors!" if self.drawing_board.draw_mode_active else "Draw mode OFF")
                    
                    # ESC - Exit modes
                    elif event.key == pygame.K_ESCAPE:
                        if self.slideshow.active:
                            self.slideshow.stop()
                            self.show_status("Slideshow ended")
                        elif self.drawing_board.draw_mode_active:
                            self.drawing_board.draw_mode_active = False
                            self.show_status("Draw mode OFF")
                    
                    # P - Slideshow
                    elif event.key == pygame.K_p:
                        if not self.drawing_board.draw_mode_active:
                            if not self.slideshow.active:
                                if self.slideshow.start():
                                    self.show_status(f"📊 Slideshow started - {self.slideshow.get_slide_info()}")
                                else:
                                    self.show_status("No slides found! Add images to 'slides/' folder")
                            else:
                                self.slideshow.stop()
                                self.show_status("Slideshow ended")
                    
                    # Arrow keys for slideshow
                    elif event.key == pygame.K_RIGHT and self.slideshow.active:
                        self.slideshow.next_slide()
                        self.show_status(f"Slide {self.slideshow.get_slide_info()}")
                    
                    elif event.key == pygame.K_LEFT and self.slideshow.active:
                        self.slideshow.prev_slide()
                        self.show_status(f"Slide {self.slideshow.get_slide_info()}")
                    
                    elif event.key == pygame.K_r and self.slideshow.active:
                        self.slideshow.reload()
                        self.show_status(f"Slides reloaded - {len(self.slideshow.slides)} slides")
                    
                    # Drawing controls
                    elif event.key == pygame.K_c and not self.slideshow.active:
                        self.drawing_board.clear()
                        self.show_status("Board cleared!")
                    
                    elif event.key == pygame.K_e and self.drawing_board.draw_mode_active:
                        self.drawing_board.set_eraser()
                        self.show_status("🧽 Eraser selected")
                    
                    # Number keys 1-9 for colors (when in draw mode)
                    elif self.drawing_board.draw_mode_active and event.key in [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6, pygame.K_7, pygame.K_8, pygame.K_9]:
                        color_num = event.key - pygame.K_0
                        self.drawing_board.set_color(color_num)
                        self.show_status(f"🎨 {COLOR_NAMES[color_num]} marker")
                    
                    # Brush size
                    elif event.key == pygame.K_LEFTBRACKET and self.drawing_board.draw_mode_active:
                        self.drawing_board.decrease_brush()
                        self.show_status(f"Brush size: {self.drawing_board.brush_size}")
                    
                    elif event.key == pygame.K_RIGHTBRACKET and self.drawing_board.draw_mode_active:
                        self.drawing_board.increase_brush()
                        self.show_status(f"Brush size: {self.drawing_board.brush_size}")
                    
                    # Expression keys (only when NOT in draw mode)
                    elif event.key in EMOTION_KEYS and not self.drawing_board.draw_mode_active:
                        self.blob.set_expression(EMOTION_KEYS[event.key])
                    
                    elif event.key == pygame.K_F1:
                        self.show_controls = not self.show_controls
                        
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    if self.drawing_board.draw_mode_active and not self.slideshow.active:
                        mx, my = event.pos
                        if BOARD_X <= mx <= BOARD_X + BOARD_W and BOARD_Y <= my <= BOARD_Y + BOARD_H:
                            self.drawing_board.start_drawing((mx - BOARD_X, my - BOARD_Y))
                
                elif event.button == 3:
                    if not self.drawing_board.draw_mode_active:
                        self.input_active = True
                        self.input_text = ""
                        
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    self.drawing_board.stop_drawing()
                    
            elif event.type == pygame.MOUSEMOTION:
                if self.drawing_board.drawing and self.drawing_board.draw_mode_active:
                    mx, my = event.pos
                    if BOARD_X <= mx <= BOARD_X + BOARD_W and BOARD_Y <= my <= BOARD_Y + BOARD_H:
                        self.drawing_board.continue_drawing((mx - BOARD_X, my - BOARD_Y))
                        
        return True

    def update(self):
        mouse_pos = pygame.mouse.get_pos()
        all_keys = pygame.key.get_pressed()

        if self.input_active or self.drawing_board.draw_mode_active:
            self.blob.update(mouse_pos=mouse_pos, keys=collections.defaultdict(bool), world_bounds=MOVE_BOUNDS)
        else:
            self.blob.update(mouse_pos=mouse_pos, keys=all_keys, world_bounds=MOVE_BOUNDS)

        if not self.input_active and self.message_timer > 0:
            self.message_timer -= 1
            if self.message_timer <= 0:
                self.message = ""
                
        if self.status_timer > 0:
            self.status_timer -= 1

    def draw(self):
        draw_classroom_background(self.screen, self.fonts)
        draw_board(self.screen, self.drawing_board, self.slideshow)
        
        desk_foot_y = DESK_Y + DESK_H
        
        if self.blob.y < desk_foot_y - 20:
            self.blob.draw(self.screen)
            if BIRTHDAY_MODE:
                draw_birthday_hat(self.screen, self.blob, BLOB_SIZE_FACTOR)
            draw_teacher_desk_layer(self.screen)
        else:
            draw_teacher_desk_layer(self.screen)
            self.blob.draw(self.screen)
            if BIRTHDAY_MODE:
                draw_birthday_hat(self.screen, self.blob, BLOB_SIZE_FACTOR)

        if BIRTHDAY_MODE:
            draw_confetti(self.screen)

        # Speech bubble
        display_text = ""
        if self.input_active:
            display_text = self.input_text + ("|" if (pygame.time.get_ticks() // 500) % 2 == 0 else "") if self.input_text else "..."
        elif self.message and self.message_timer > 0:
            display_text = self.message

        if display_text:
            head_x, head_y = get_blob_head_position(self.blob, BLOB_SIZE_FACTOR)
            draw_speech_bubble(self.screen, head_x, head_y - 15 - (60 if BIRTHDAY_MODE else 0), display_text, self.fonts["bubble"])

        # Color picker when in draw mode
        if self.drawing_board.draw_mode_active and not self.slideshow.active:
            draw_color_picker(self.screen, self.drawing_board, self.fonts)

        # Drawing cursor
        if self.drawing_board.draw_mode_active and not self.slideshow.active:
            mx, my = pygame.mouse.get_pos()
            if BOARD_X <= mx <= BOARD_X + BOARD_W and BOARD_Y <= my <= BOARD_Y + BOARD_H:
                color = (200, 200, 200) if self.drawing_board.eraser_mode else self.drawing_board.current_color
                pygame.draw.circle(self.screen, color, (mx, my), self.drawing_board.brush_size, 2)

        # Pointer cursor
        if pygame.mouse.get_pressed()[0] and not self.drawing_board.draw_mode_active:
            draw_pointer_cursor(self.screen, *pygame.mouse.get_pos())

        self._draw_ui()
        pygame.display.flip()

    def _draw_ui(self):
        # Status message
        if self.status_timer > 0:
            status_surf = self.fonts["status"].render(self.status_message, True, (255, 255, 255))
            status_bg = pygame.Surface((status_surf.get_width() + 20, 28), pygame.SRCALPHA)
            status_bg.fill((0, 0, 0, 150))
            self.screen.blit(status_bg, (WIDTH//2 - status_bg.get_width()//2, BOARD_Y + BOARD_H + 20))
            self.screen.blit(status_surf, (WIDTH//2 - status_surf.get_width()//2, BOARD_Y + BOARD_H + 24))
        
        # Slideshow indicator
        if self.slideshow.active:
            slide_info = self.fonts["status"].render(f"📊 {self.slideshow.get_slide_info()}", True, (255, 255, 255))
            slide_bg = pygame.Surface((slide_info.get_width() + 16, 24), pygame.SRCALPHA)
            slide_bg.fill((0, 0, 0, 150))
            self.screen.blit(slide_bg, (BOARD_X + BOARD_W - slide_info.get_width() - 20, BOARD_Y + 10))
            self.screen.blit(slide_info, (BOARD_X + BOARD_W - slide_info.get_width() - 12, BOARD_Y + 14))
        
        # Draw mode indicator
        if self.drawing_board.draw_mode_active and not self.slideshow.active:
            mode_text = "✏️ DRAW" if not self.drawing_board.eraser_mode else "🧽 ERASE"
            mode_surf = self.fonts["status"].render(mode_text, True, (255, 255, 255))
            mode_bg = pygame.Surface((mode_surf.get_width() + 16, 24), pygame.SRCALPHA)
            mode_bg.fill((0, 0, 0, 150))
            self.screen.blit(mode_bg, (BOARD_X + 10, BOARD_Y + 10))
            self.screen.blit(mode_surf, (BOARD_X + 18, BOARD_Y + 14))

        # Controls
        if self.show_controls:
            hints = ["🎂 HAPPY BIRTHDAY MR. BLOB! 🎉"] if BIRTHDAY_MODE else []
            
            if self.slideshow.active:
                hints += ["← / → - Change slides", "R - Reload slides", "ESC - Exit slideshow"]
            elif self.drawing_board.draw_mode_active:
                hints += [
                    "Click+Drag - Draw on board",
                    "1-9 - Select color",
                    "E - Eraser",
                    "[ / ] - Brush size",
                    "C - Clear board",
                    "TAB / ESC - Exit draw mode",
                ]
            else:
                hints += [
                    "WASD / Arrows - Move blob",
                    "Spacebar - Jump!",
                    "TAB - Draw mode",
                    "P - Slideshow mode",
                    "C - Clear board",
                    "Right-click - Type message",
                    "F1 - Toggle hints",
                ]
            
            y = 10
            for line in hints:
                bg = pygame.Surface((320, 22), pygame.SRCALPHA)
                bg.fill((0, 0, 0, 60))
                self.screen.blit(bg, (10, y - 1))
                self.screen.blit(self.fonts["small"].render(line, True, (255, 252, 245)), (14, y))
                y += 23

        # Text input
        if self.input_active:
            box_surf = pygame.Surface((INPUT_BOX_W, INPUT_BOX_H), pygame.SRCALPHA)
            box_surf.fill((*INPUT_BG, 240))
            self.screen.blit(box_surf, self.input_rect.topleft)
            pygame.draw.rect(self.screen, INPUT_BORDER, self.input_rect, 3, border_radius=8)

            cursor = "|" if (pygame.time.get_ticks() // 500) % 2 == 0 else ""
            txt_surf = self.fonts["input"].render(self.input_text + cursor, True, INPUT_TEXT_COL)

            clip_w = INPUT_BOX_W - 24
            if txt_surf.get_width() > clip_w:
                sub = txt_surf.subsurface((txt_surf.get_width() - clip_w, 0, clip_w, txt_surf.get_height()))
                self.screen.blit(sub, (self.input_rect.x + 12, self.input_rect.y + 12))
            else:
                self.screen.blit(txt_surf, (self.input_rect.x + 12, self.input_rect.y + 12))

    def run(self):
        running = True
        while running:
            running = self.handle_events()
            if not running:
                break
            self.update()
            self.draw()
            self.clock.tick(FPS)
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = TeacherBlobGame()
    game.run()