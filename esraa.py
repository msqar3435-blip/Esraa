import math
import random
import pygame

# --- الإعدادات ---
WIDTH, HEIGHT = 960, 720
FPS = 30

FLASH_WORDS = ["I LOVE YOU", "love you", "I LOVE YOU"]
CENTER_TEXT = "I Love you"

OUTLINE_COUNT = 260   # كلمات تحدد شكل القلب الخارجي بوضوح
FILL_COUNT = 220      # كلمات تملأ داخل القلب بتناسق
AMBIENT_COUNT = 90    # كلمات خفيفة في الخلفية

PALETTE = [
    (255, 45, 25),
    (255, 80, 35),
    (240, 30, 20),
    (255, 110, 50),
    (210, 25, 20),
]


def heart_point(t: float) -> tuple[float, float]:
    """معادلة قلب متناسقة بحدود واضحة وقمة سفلية حادة."""
    x = 16 * (math.sin(t) ** 3)
    y = -(
        13 * math.cos(t)
        - 5 * math.cos(2 * t)
        - 2 * math.cos(3 * t)
        - math.cos(4 * t)
    )
    return x, y


class WordParticle:
    def __init__(
        self,
        cx: float,
        cy: float,
        scale: float,
        tx: float,
        ty: float,
        font: pygame.font.Font,
        is_outline: bool,
    ):
        self.cx = cx
        self.cy = cy
        self.scale = scale
        self.tx = tx
        self.ty = ty
        self.font = font
        self.is_outline = is_outline

        # بداية من خارج الشاشة مع انسيابية نحو مكانها في القلب
        angle = random.uniform(0, 2 * math.pi)
        dist = random.uniform(350, 780)
        self.x = cx + math.cos(angle) * dist
        self.y = cy + math.sin(angle) * dist

        self.word = random.choice(FLASH_WORDS)
        self.base_color = random.choice(PALETTE)
        self.phase = random.uniform(0, 2 * math.pi)
        self.speed = random.uniform(0.055, 0.105)
        self.alpha = random.randint(190, 255) if is_outline else random.randint(120, 205)

    def draw(self, screen: pygame.Surface, elapsed: float, beat: float):
        # حساب النقطة المستهدفة مع نبضة القلب
        dx = self.tx - self.cx
        dy = self.ty - self.cy
        dest_x = self.cx + dx * beat
        dest_y = self.cy + dy * beat

        self.x += (dest_x - self.x) * self.speed
        self.y += (dest_y - self.y) * self.speed

        # حركة اهتزاز خفيفة جداً تحافظ على وضوح شكل القلب
        jitter_amp = 0.8 if self.is_outline else 1.4
        px = self.x + math.sin(elapsed * 2.8 + self.phase) * jitter_amp
        py = self.y + math.cos(elapsed * 2.4 + self.phase) * jitter_amp

        glow = 0.72 + 0.28 * math.sin(elapsed * 4.5 + self.phase)
        color = (
            min(255, int(self.base_color[0] * glow)),
            min(255, int(self.base_color[1] * glow)),
            min(255, int(self.base_color[2] * glow)),
        )

        surf = self.font.render(self.word, True, color)
        surf.set_alpha(self.alpha)
        rect = surf.get_rect(center=(int(px), int(py)))
        screen.blit(surf, rect)


class AmbientWord:
    def __init__(self, width: int, height: int, font: pygame.font.Font):
        self.width = width
        self.height = height
        self.font = font
        self.word = random.choice(FLASH_WORDS)
        self.color = random.choice(PALETTE)
        self.reset(initial=True)

    def reset(self, initial: bool = False):
        self.x = random.uniform(0, self.width)
        self.y = random.uniform(0, self.height) if initial else self.height + 20
        self.vy = random.uniform(-0.9, -0.3)
        self.vx = random.uniform(-0.2, 0.2)
        self.alpha = random.randint(25, 75)

    def update_and_draw(self, screen: pygame.Surface):
        self.x += self.vx
        self.y += self.vy
        if self.y < -25:
            self.reset(initial=False)

        surf = self.font.render(self.word, True, self.color)
        surf.set_alpha(self.alpha)
        screen.blit(surf, (int(self.x), int(self.y)))


def build_heart_particles(
    cx: float, cy: float, scale: float, fonts: dict[str, pygame.font.Font]
) -> list[WordParticle]:
    particles: list[WordParticle] = []
    placed_positions: list[tuple[float, float]] = []

    def is_far_enough(x: float, y: float, min_dist: float) -> bool:
        for px, py in placed_positions:
            if (x - px) ** 2 + (y - py) ** 2 < min_dist ** 2:
                return False
        return True

    # 1. توزيع منتظم على حدود القلب لإبراز الشكل
    for i in range(OUTLINE_COUNT):
        t = (2 * math.pi * i / OUTLINE_COUNT) + random.uniform(-0.015, 0.015)
        hx, hy = heart_point(t)
        r = random.gauss(1.0, 0.018)
        tx = cx + hx * scale * r
        ty = cy + hy * scale * r

        if is_far_enough(tx, ty, min_dist=13.0) or len(particles) < OUTLINE_COUNT // 2:
            placed_positions.append((tx, ty))
            particles.append(
                WordParticle(cx, cy, scale, tx, ty, fonts["sm"], is_outline=True)
            )

    # 2. توزيع داخلي متوازن يترك مساحة نظيفة حول النص الأوسط
    attempts = 0
    while len(particles) < len(placed_positions) + FILL_COUNT and attempts < FILL_COUNT * 12:
        attempts += 1
        t = random.uniform(0, 2 * math.pi)
        hx, hy = heart_point(t)
        r = random.uniform(0.35, 0.92) ** 0.6
        tx = cx + hx * scale * r
        ty = cy + hy * scale * r

        # تجنب التكدس المباشر فوق منتصف الكلمة الرئيسية
        if abs(tx - cx) < 125 and abs(ty - (cy + 4)) < 28:
            continue

        if is_far_enough(tx, ty, min_dist=18.0):
            placed_positions.append((tx, ty))
            font_choice = fonts["xs"] if r < 0.65 else fonts["sm"]
            particles.append(
                WordParticle(cx, cy, scale, tx, ty, font_choice, is_outline=False)
            )

    return particles


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("heart.py")
    clock = pygame.time.Clock()

    fonts = {
        "xs": pygame.font.SysFont("arial", 10, bold=True),
        "sm": pygame.font.SysFont("arial", 12, bold=True),
        "ambient": pygame.font.SysFont("arial", 10, bold=False),
    }
    center_font = pygame.font.SysFont("georgia", 46, bold=True)

    cx, cy = WIDTH / 2, HEIGHT / 2 - 12
    scale = min(WIDTH, HEIGHT) / 39

    heart_particles = build_heart_particles(cx, cy, scale, fonts)
    ambient_words = [AmbientWord(WIDTH, HEIGHT, fonts["ambient"]) for _ in range(AMBIENT_COUNT)]

    start_ticks = pygame.time.get_ticks()
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        elapsed = (pygame.time.get_ticks() - start_ticks) / 1000.0
        beat = 1.0 + 0.045 * math.sin(elapsed * 3.0)

        screen.fill((7, 4, 6))

        for aw in ambient_words:
            aw.update_and_draw(screen)

        for p in heart_particles:
            p.draw(screen, elapsed, beat)

        # ظهور عبارة المنتصف بوضوح دون تشتيت
        if elapsed > 3.2:
            alpha = min(255, int(((elapsed - 3.2) / 1.4) * 255))

            shadow = center_font.render(CENTER_TEXT, True, (140, 15, 10))
            shadow.set_alpha(int(alpha * 0.6))
            shadow_rect = shadow.get_rect(center=(int(cx + 2), int(cy + 6)))
            screen.blit(shadow, shadow_rect)

            text_surf = center_font.render(CENTER_TEXT, True, (255, 245, 242))
            text_surf.set_alpha(alpha)
            text_rect = text_surf.get_rect(center=(int(cx), int(cy + 4)))
            screen.blit(text_surf, text_rect)

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()