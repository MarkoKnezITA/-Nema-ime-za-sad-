import math
import random
import colorsys
import pygame

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
PLAYER_SPEED = 5.0

def hsv_to_rgb(h, s, v):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, max(0.0, min(1.0, s)), max(0.0, min(1.0, v)))
    return int(r * 255), int(g * 255), int(b * 255)

def darken(colour, factor=0.65):
    return (int(colour[0] * factor), int(colour[1] * factor), int(colour[2] * factor))

def lighten(colour, factor=1.15):
    return (min(255, int(colour[0] * factor)), min(255, int(colour[1] * factor)), min(255, int(colour[2] * factor)))

def clamp(value, lo, hi):
    return lo if value < lo else hi if value > hi else value

SKIN_HUES = {"Default": None, "Fire": 0.04, "Ice": 0.60, "Gold": 0.12, "Rainbow": "rainbow"}

class Blob:
    EXPRESSIONS =["happy", "confused", "sad", "excited", "thinking", "focus", "proud", "neutral"]
    
    def __init__(self, x=400, y=300, cfg=None, skin="Default", max_hp=5, speed=None):
        self.x = float(x)
        self.y = float(y)
        self.heading = 0.0          
        
        self.cfg = {"hue": 0.5, "eyes": 2, "outline": 2, "size_factor": 1.2}
        if cfg:
            for key in ("hue", "eyes", "outline", "size_factor"):
                if key in cfg: self.cfg[key] = cfg[key]
        
        self.skin = skin
        self.rainbow_mode = False
        self.max_hp = max_hp
        self.hp = max_hp
        self.speed = speed if speed is not None else PLAYER_SPEED
        self.alive = True
        self.vx = 0.0
        self.vy = 0.0
        
        # Jump & Physics Variables
        self.z = 0.0  # Height offset (negative is UP in pygame)
        self.vz = 0.0 # Vertical velocity
        self.is_jumping = False
        self.landing_timer = 0
        
        # Idle Animation Variables
        self.idle_timer = 0
        self.idle_angle_offset = 0.0
        self.idle_target_offset = 0.0
        self._last_mx = 0
        self._last_my = 0

        self._expr_override = None
        self.blink_timer = 0
        self.blink_interval = 180 
        self.blink_duration = 8  
        self.is_blinking = False
        
    def set_expression(self, expr):
        if expr in self.EXPRESSIONS or expr is None:
            self._expr_override = expr
    
    def update(self, mouse_pos, keys, world_bounds=None):
        # 1. Blinking Logic
        if self.is_blinking:
            self.blink_timer -= 1
            if self.blink_timer <= 0:
                self.is_blinking = False
                self.blink_timer = self.blink_interval
        else:
            self.blink_timer -= 1
            if self.blink_timer <= 0:
                self.is_blinking = True
                self.blink_timer = self.blink_duration
        
        # 2. Movement Logic
        dx = dy = 0.0
        try:
            if keys[pygame.K_w] or keys[pygame.K_UP]:    dy -= self.speed
            if keys[pygame.K_s] or keys[pygame.K_DOWN]:  dy += self.speed
            if keys[pygame.K_a] or keys[pygame.K_LEFT]:  dx -= self.speed
            if keys[pygame.K_d] or keys[pygame.K_RIGHT]: dx += self.speed
            
            # Jump Logic
            if keys[pygame.K_SPACE] and not self.is_jumping and self.landing_timer == 0:
                self.vz = -12.0 # Initial leap power
                self.is_jumping = True
        except Exception:
            pass
        
        if dx and dy:
            dx *= 0.7071
            dy *= 0.7071
            
        self.vx = dx
        self.vy = dy
        self.x += dx
        self.y += dy
        
        # 3. Z-Axis (Gravity) Logic
        if self.is_jumping:
            self.vz += 1.0 # Gravity pulling down
            self.z += self.vz
            
            # Hit the ground
            if self.z >= 0.0:
                self.z = 0.0
                self.vz = 0.0
                self.is_jumping = False
                self.landing_timer = 15 # Triggers the squash animation
        else:
            if self.landing_timer > 0:
                self.landing_timer -= 1
        
        if world_bounds:
            x0, y0, x1, y1 = world_bounds
            self.x = clamp(self.x, x0, x1)
            self.y = clamp(self.y, y0, y1)

        # 4. Idle Wandering Eyes Logic
        mx, my = mouse_pos
        dx_m = mx - self._last_mx
        dy_m = my - self._last_my
        is_moving = dx or dy or self.is_jumping
        
        # If completely still for a while, start looking around
        if abs(dx_m) < 2 and abs(dy_m) < 2 and not is_moving:
            self.idle_timer += 1
            if self.idle_timer > 180: # 3 seconds idle
                if self.idle_timer % 120 == 1: # Pick a new spot every 2 seconds
                    self.idle_target_offset = random.uniform(-0.8, 0.8)
                
                # Smoothly transition to the wandering glance
                self.idle_angle_offset += (self.idle_target_offset - self.idle_angle_offset) * 0.05
        else:
            # Snap out of idle instantly when moved
            self.idle_timer = 0
            self.idle_target_offset = 0.0
            self.idle_angle_offset += (0.0 - self.idle_angle_offset) * 0.2
            
        self._last_mx = mx
        self._last_my = my
        
        # Calculate heading combining mouse target and idle offsets
        target_heading = math.atan2(my - self.y, mx - self.x)
        self.heading = target_heading + self.idle_angle_offset

    def draw(self, screen, cam_x=0, cam_y=0):
        hue  = self._resolve_hue()
        size = 12.0 * self.cfg["size_factor"]
        rad  = int(size)
        sx   = int(self.x - cam_x)
        sy   = int(self.y - cam_y)
        
        body_col = hsv_to_rgb(hue, 0.35, 0.95)
        
        # ---- 1. Draw Ground Shadow (Shrinks and fades as blob jumps higher) ----
        shadow_scale = max(0.4, 1.0 - (abs(self.z) / 150.0))
        shadow_w = int(rad * 1.8 * shadow_scale)
        shadow_h = int(rad * 0.6 * shadow_scale)
        shadow_alpha = int(45 * shadow_scale)
        
        shadow_surf = pygame.Surface((shadow_w + 4, shadow_h + 4), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, (0, 0, 0, shadow_alpha), (2, 2, shadow_w, shadow_h))
        # Shadow stays glued to the floor coordinates
        screen.blit(shadow_surf, (sx - shadow_w // 2 - 1, sy + int(rad * 0.55)))
        
        # ---- 2. Render normal un-stretched blob to a subsurface ----
        # Using a 3x3 radius subsurface gives plenty of room to render it perfectly round first
        blob_surf = pygame.Surface((rad * 3, rad * 3), pygame.SRCALPHA)
        cx, cy = int(rad * 1.5), int(rad * 1.5)
        
        # Body
        pygame.draw.circle(blob_surf, body_col, (cx, cy), rad)
        pygame.draw.circle(blob_surf, darken(body_col, 0.50), (cx, cy), rad, self.cfg["outline"])
        pygame.draw.circle(blob_surf, lighten(body_col, 1.10), (cx, cy), max(1, rad - 3), 1)
        
        # Glossy highlight 
        gloss = pygame.Surface((rad * 2, rad * 2), pygame.SRCALPHA)
        gw = int(rad * 0.65)
        gh = int(rad * 0.35)
        gx = int(rad * 0.30)
        gy = int(rad * 0.18)
        pygame.draw.ellipse(gloss, (255, 255, 255, 55), (gx, gy, gw, gh))
        blob_surf.blit(gloss, (cx - rad, cy - rad))
        
        # Eyes
        expr = self._expr_override if self._expr_override else "neutral"
        self._draw_eyes(blob_surf, cx, cy, size, expr, hue)

        # ---- 3. Calculate Squash, Stretch, and Breathing Scale ----
        time_ticks = pygame.time.get_ticks()
        breath = math.sin(time_ticks / 300.0) * 0.025 # Subtle idle breathing scale
        
        stretch_x = 1.0 - breath
        stretch_y = 1.0 + breath
        
        if self.is_jumping:
            # Stretch vertically when moving fast through the air
            v_stretch = min(0.25, abs(self.vz) * 0.015)
            stretch_y += v_stretch
            stretch_x -= v_stretch * 0.5
        elif self.landing_timer > 0:
            # Squash flat against the ground upon landing
            factor = math.sin((15 - self.landing_timer) / 15.0 * math.pi)
            stretch_x += factor * 0.25
            stretch_y -= factor * 0.25
            
        # ---- 4. Scale and Position the Surface ----
        new_w = max(1, int(rad * 3 * stretch_x))
        new_h = max(1, int(rad * 3 * stretch_y))
        
        scaled_blob = pygame.transform.smoothscale(blob_surf, (new_w, new_h))
        
        # To make the squash and stretch look physically grounded, we must align 
        # the scaled image to the physical bottom of where the blob is standing.
        # Inside blob_surf, the bottom of the blob is at cy + rad = 2.5*rad (which is 2.5/3.0 of the total height)
        bottom_y_ratio = 2.5 / 3.0
        
        # The base Y position on screen (including jump height 'z')
        base_screen_y = sy + rad + self.z 
        
        blit_x = sx - new_w // 2
        blit_y = base_screen_y - int(new_h * bottom_y_ratio)
        
        screen.blit(scaled_blob, (blit_x, blit_y))
    
    def _resolve_hue(self):
        skin_val = SKIN_HUES.get(self.skin)
        if skin_val == "rainbow" or self.rainbow_mode:
            return (pygame.time.get_ticks() / 5000.0) % 1.0
        if skin_val is not None: return skin_val
        return self.cfg["hue"]
    
    def _draw_eyes(self, screen, sx, sy, size, expr, hue):
        """
        Draw expressive eyes.
        Eyes are horizontally locked on the X axis, ensuring a clean 2D look.
        """
        orig_ca = math.cos(self.heading)
        orig_sa = math.sin(self.heading)
        
        # Clamp vertical moving so eyes never look down
        effective_sa = min(0.0, orig_sa)
        ca = orig_ca
        sa = effective_sa 
        
        # Face center offset 
        face_off = size * 0.38
        fcx = sx + int(ca * face_off)
        fcy = sy + int(sa * face_off)
        
        # Eyes are ALWAYS side-by-side on the X axis relative to face center
        sep = size * 0.30
        left_pos  = (fcx - int(sep), fcy)
        right_pos = (fcx + int(sep), fcy)
        
        eye_positions = [left_pos]
        if self.cfg["eyes"] > 1:
            eye_positions.append(right_pos)
        
        eye_r   = max(5, int(size * 0.19))     
        pupil_r = max(3, int(eye_r * 0.48))    
        
        max_shift = eye_r - pupil_r - 1
        pox = int(ca * max_shift * 0.75)
        poy = int(sa * max_shift * 0.75)  
        
        WHITE = (255, 255, 255)
        BLACK = (30, 30, 35)
        body_col = hsv_to_rgb(hue, 0.35, 0.95)
        
        # ---- BLINKING ----
        if self.is_blinking:
            for (ex, ey) in eye_positions:
                pygame.draw.arc(screen, BLACK, (ex - eye_r, ey - eye_r//2, eye_r*2, eye_r), 0, math.pi, 2)
            return

        # --------------------------------------------------------
        # 1. NEUTRAL — Standard clean eyes
        # --------------------------------------------------------
        if expr == "neutral":
            for (ex, ey) in eye_positions:
                pygame.draw.circle(screen, WHITE, (ex, ey), eye_r)
                pygame.draw.circle(screen, BLACK, (ex, ey), eye_r, 2)
                pygame.draw.circle(screen, BLACK, (ex + pox, ey + poy), pupil_r)
                hx, hy = ex - int(eye_r * 0.22), ey - int(eye_r * 0.25)
                pygame.draw.circle(screen, WHITE, (hx, hy), max(1, int(eye_r * 0.20)))
            return

        # --------------------------------------------------------
        # 2. HAPPY — Cheeks push up the bottom of the eye (Duchenne smile)
        # --------------------------------------------------------
        if expr == "happy":
            for (ex, ey) in eye_positions:
                pygame.draw.circle(screen, WHITE, (ex, ey), eye_r)
                pygame.draw.circle(screen, BLACK, (ex, ey), eye_r, 2)
                pygame.draw.circle(screen, BLACK, (ex + pox, ey + poy), pupil_r)
                
                bot_y = ey + int(eye_r * 0.35)
                rect = pygame.Rect(ex - eye_r - 2, bot_y, (eye_r + 2)*2, eye_r)
                pygame.draw.rect(screen, body_col, rect)
                pygame.draw.line(screen, darken(body_col, 0.55), (ex - eye_r, bot_y), (ex + eye_r, bot_y), 2)
            return

        # --------------------------------------------------------
        # 3. SAD — Slanted inner eyelids
        # --------------------------------------------------------
        if expr == "sad":
            for i, (ex, ey) in enumerate(eye_positions):
                pygame.draw.circle(screen, WHITE, (ex, ey), eye_r)
                pygame.draw.circle(screen, BLACK, (ex, ey), eye_r, 2)
                pygame.draw.circle(screen, BLACK, (ex + pox, ey + poy), pupil_r)
                
                inner_y = ey - int(eye_r * 0.5)
                outer_y = ey + int(eye_r * 0.1)
                
                if i == 0: 
                    pts =[(ex - eye_r - 2, ey - eye_r - 2), (ex + eye_r + 2, ey - eye_r - 2), 
                           (ex + eye_r + 2, inner_y), (ex - eye_r - 2, outer_y)]
                else:     
                    pts =[(ex - eye_r - 2, ey - eye_r - 2), (ex + eye_r + 2, ey - eye_r - 2), 
                           (ex + eye_r + 2, outer_y), (ex - eye_r - 2, inner_y)]
                           
                pygame.draw.polygon(screen, body_col, pts)
                pygame.draw.line(screen, darken(body_col, 0.55), pts[2], pts[3], 2)
            return

        # --------------------------------------------------------
        # 4. EXCITED / SURPRISED — Eyes wide open, pupils slightly smaller
        # --------------------------------------------------------
        if expr == "excited":
            er = int(eye_r * 1.15)
            pr = max(2, int(pupil_r * 0.7))
            for (ex, ey) in eye_positions:
                pygame.draw.circle(screen, WHITE, (ex, ey), er)
                pygame.draw.circle(screen, BLACK, (ex, ey), er, 2)
                pygame.draw.circle(screen, BLACK, (ex + int(pox*0.6), ey + int(poy*0.6)), pr)
                hx, hy = ex - int(er * 0.22), ey - int(er * 0.25)
                pygame.draw.circle(screen, WHITE, (hx, hy), max(1, int(er * 0.20)))
            return

        # --------------------------------------------------------
        # 5. THINKING — Pupils roll up and to the corner, slight upper lid
        # --------------------------------------------------------
        if expr == "thinking":
            t_pox = int(eye_r * 0.4)
            t_poy = -int(eye_r * 0.4)
            for (ex, ey) in eye_positions:
                pygame.draw.circle(screen, WHITE, (ex, ey), eye_r)
                pygame.draw.circle(screen, BLACK, (ex, ey), eye_r, 2)
                pygame.draw.circle(screen, BLACK, (ex + t_pox, ey + t_poy), pupil_r)

                top_y = ey - int(eye_r * 0.4)
                rect_h = top_y - (ey - eye_r - 2)
                rect = pygame.Rect(ex - eye_r - 2, ey - eye_r - 2, (eye_r + 2)*2, rect_h)
                pygame.draw.rect(screen, body_col, rect)
                pygame.draw.line(screen, darken(body_col, 0.55), (ex - eye_r, top_y), (ex + eye_r, top_y), 2)
            return

        # --------------------------------------------------------
        # 6. CONFUSED / SKEPTICAL — One eyebrow down, one normal
        # --------------------------------------------------------
        if expr == "confused":
            for i, (ex, ey) in enumerate(eye_positions):
                pygame.draw.circle(screen, WHITE, (ex, ey), eye_r)
                pygame.draw.circle(screen, BLACK, (ex, ey), eye_r, 2)
                pygame.draw.circle(screen, BLACK, (ex + pox, ey + poy), pupil_r)

                top_y = ey - int(eye_r * 0.1) if i == 0 else ey - int(eye_r * 0.8)
                rect_h = top_y - (ey - eye_r - 2)
                
                if rect_h > 0:
                    rect = pygame.Rect(ex - eye_r - 2, ey - eye_r - 2, (eye_r + 2)*2, rect_h)
                    pygame.draw.rect(screen, body_col, rect)
                    pygame.draw.line(screen, darken(body_col, 0.55), (ex - eye_r, top_y), (ex + eye_r, top_y), 2)
            return

        # --------------------------------------------------------
        # 7. PROUD — Closed happy eyes
        # --------------------------------------------------------
        if expr == "proud":
            for (ex, ey) in eye_positions:
                arc_rect = pygame.Rect(ex - eye_r, ey - eye_r//2, eye_r*2, eye_r)
                pygame.draw.arc(screen, BLACK, arc_rect, 0, math.pi, 2)
            return

        # --------------------------------------------------------
        # 8. FOCUS — Top and bottom eyelids narrowed (concentration)
        # --------------------------------------------------------
        if expr == "focus":
            for (ex, ey) in eye_positions:
                pygame.draw.circle(screen, WHITE, (ex, ey), eye_r)
                pygame.draw.circle(screen, BLACK, (ex, ey), eye_r, 2)
                pygame.draw.circle(screen, BLACK, (ex + pox, ey + poy), pupil_r)

                top_y = ey - int(eye_r * 0.3)
                rect_top = pygame.Rect(ex - eye_r - 2, ey - eye_r - 2, (eye_r + 2)*2, top_y - (ey - eye_r - 2))
                pygame.draw.rect(screen, body_col, rect_top)
                pygame.draw.line(screen, darken(body_col, 0.55), (ex - eye_r, top_y), (ex + eye_r, top_y), 2)

                bot_y = ey + int(eye_r * 0.4)
                rect_bot = pygame.Rect(ex - eye_r - 2, bot_y, (eye_r + 2)*2, eye_r)
                pygame.draw.rect(screen, body_col, rect_bot)
                pygame.draw.line(screen, darken(body_col, 0.55), (ex - eye_r, bot_y), (ex + eye_r, bot_y), 2)
            return

# ═══════════════════════════════════════════════════════════════════════════
# Stand‑alone viewer — run this file directly to preview the blob
# ═══════════════════════════════════════════════════════════════════════════
def run_viewer():
    """Interactive test window for the Blob class."""
    pygame.init()
    W, H = 800, 600
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Blob Character Viewer — press Q/E to cycle expressions")
    clock = pygame.time.Clock()
    font  = pygame.font.SysFont("segoeui,arial", 16)
    
    blob = Blob(
        x=W // 2, y=H // 2,
        cfg={"hue": 0.08, "eyes": 2, "outline": 3, "size_factor": 4.0},
    )
    
    expr_index = 0
    running = True
    while running:
        clock.tick(60)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_e:
                    expr_index = (expr_index + 1) % len(Blob.EXPRESSIONS)
                    blob.set_expression(Blob.EXPRESSIONS[expr_index])
                elif event.key == pygame.K_q:
                    expr_index = (expr_index - 1) % len(Blob.EXPRESSIONS)
                    blob.set_expression(Blob.EXPRESSIONS[expr_index])
        
        keys = pygame.key.get_pressed()
        blob.update(
            mouse_pos=pygame.mouse.get_pos(),
            keys=keys,
            world_bounds=(60, 60, W - 60, H - 60),
        )
        
        screen.fill((50, 50, 70))
        blob.draw(screen)
        
        info = font.render(
            f"Expression: {Blob.EXPRESSIONS[expr_index]}  |  Q/E: cycle  |  WASD: move  |  Space: Jump",
            True, (255, 255, 255),
        )
        screen.blit(info, (10, 10))
        pygame.display.flip()
    
    pygame.quit()

if __name__ == "__main__":
    run_viewer()