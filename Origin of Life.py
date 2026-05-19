import pygame
import random
import sys
import math
import os

pygame.init()

# =========================
# TELA
# =========================
WIDTH, HEIGHT = 1200, 700
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Origem da Vida — Simulação 2D")

clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 22)
small = pygame.font.SysFont(None, 18)

# =========================
# SPRITES (Vents)
# =========================
# Coloque o PNG na mesma pasta do .py (ou ajuste o caminho)
VENT_SPRITE_PATH = "vent.png"

# =========================
# SPRITES (Vents)
# =========================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VENT_SPRITE_PATH = os.path.join(BASE_DIR, "vent.png")
VENT_SPRITE_CACHE = None  # add near the sprite section

try:
    VENT_SPRITE_RAW = pygame.image.load(VENT_SPRITE_PATH).convert_alpha()
except Exception as e:
    print("Failed to load vent sprite:", VENT_SPRITE_PATH)
    print("CWD:", os.getcwd())
    print("Error:", e)
    VENT_SPRITE_RAW = None

def get_vent_sprite():
    """Fixed-size vent sprite (cached)."""
    global VENT_SPRITE_CACHE
    if VENT_SPRITE_RAW is None:
        return None
    if VENT_SPRITE_CACHE is None:
        scale = 0.15  # <-- pick one fixed value you like (0.7–1.1)
        w = max(10, int(VENT_SPRITE_RAW.get_width() * scale))
        h = max(10, int(VENT_SPRITE_RAW.get_height() * scale))
        VENT_SPRITE_CACHE = pygame.transform.smoothscale(VENT_SPRITE_RAW, (w, h))
    return VENT_SPRITE_CACHE
# =========================
# CORES
# =========================
WHITE = (245, 245, 245)
BLACK = (15, 15, 18)

# Base palette (will be modulated by sliders)
OCEAN_BASE = (20, 90, 200)
CRUST_BASE = (55, 45, 35)

# =========================
# UTIL
# =========================
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x

def lerp(a, b, t):
    return a + (b - a) * t

def lerp_color(c1, c2, t):
    return (
        int(lerp(c1[0], c2[0], t)),
        int(lerp(c1[1], c2[1], t)),
        int(lerp(c1[2], c2[2], t)),
    )

def smoothstep(edge0, edge1, x):
    x = clamp((x - edge0) / (edge1 - edge0 + 1e-9))
    return x * x * (3 - 2 * x)

# =========================
# SLIDER
# =========================
class Slider:
    def __init__(self, x, y, label, value=50):
        self.x = x
        self.y = y
        self.w = 190
        self.h = 6
        self.label = label
        self.value = value  # 0..100
        self.dragging = False

    def draw(self):
        pygame.draw.rect(screen, WHITE, (self.x, self.y, self.w, self.h), 2)
        knob_x = self.x + int((self.value / 100) * self.w)
        pygame.draw.circle(screen, WHITE, (knob_x, self.y + 3), 8)
        text = font.render(f"{self.label}: {int(self.value)}", True, WHITE)
        screen.blit(text, (self.x, self.y - 24))

    def update(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = pygame.mouse.get_pos()
            if pygame.Rect(self.x, self.y - 10, self.w, 20).collidepoint(mx, my):
                self.dragging = True
        if event.type == pygame.MOUSEBUTTONUP:
            self.dragging = False
        if event.type == pygame.MOUSEMOTION and self.dragging:
            mx = pygame.mouse.get_pos()[0]
            mx = max(self.x, min(mx, self.x + self.w))
            self.value = ((mx - self.x) / self.w) * 100

# =========================
# SLIDERS (inclui Hidrotermalismo)
# =========================
sliders = [
    Slider(20, 40,  "Oxigênio"),
    Slider(20, 90,  "Temperatura"),
    Slider(20, 140, "Radiação UV"),
    Slider(20, 190, "Orgânicos/Nutrientes"),
    Slider(20, 240, "Ciclos (wet-dry)"),
    Slider(20, 290, "Salinidade"),
    Slider(20, 340, "Hidrotermalismo"),
]

# =========================
# “VIDA” (entidades)
# =========================
KIND_COLORS = {
    "Molecula":    (255, 255, 180),
    "Polimero":    (180, 255, 220),
    "Protocelula": (255, 200, 255),
    "Microbio":    (120, 255, 120),
}

class Entity:
    def __init__(self, kind, x, y):
        self.kind = kind
        self.x = float(x)
        self.y = float(y)

        base_size = {
            "Molecula": 2.5,
            "Polimero": 4.0,
            "Protocelula": 7.0,
            "Microbio": 5.0
        }[kind]
        self.size = base_size + random.random() * (2.0 if kind != "Molecula" else 1.2)

        self.life = {
            "Molecula": random.randint(180, 420),
            "Polimero": random.randint(260, 520),
            "Protocelula": random.randint(320, 650),
            "Microbio": random.randint(420, 900),
        }[kind]

        ang = random.random() * 2 * math.pi
        spd = {
            "Molecula": 0.15,
            "Polimero": 0.10,
            "Protocelula": 0.06,
            "Microbio": 0.18,
        }[kind]
        self.vx = math.cos(ang) * spd
        self.vy = math.sin(ang) * spd

        self.phase = random.random() * 2 * math.pi

    def update(self, world):
        self.life -= 1

        uv = world["uv"]
        if self.kind in ("Molecula", "Polimero") and uv > 0.75 and random.random() < (uv - 0.75) * 0.15:
            self.life -= 4

        self.phase += 0.08
        drift = 0.05 if self.kind == "Microbio" else 0.02

        self.x += self.vx + math.sin(self.phase) * drift
        self.y += self.vy + math.cos(self.phase) * drift

        ocean_top = world["ocean_top"]
        ocean_bottom = world["ocean_bottom"]

        ymin = ocean_top + 15
        ymax = ocean_bottom - 15

        if self.kind == "Molecula" and world["lightning"] > 0.7:
            ymin = ocean_top - 40

        self.x = clamp(self.x, 20, WIDTH - 20)
        self.y = clamp(self.y, ymin, ymax)

    def draw(self, world):
        c = KIND_COLORS[self.kind]
        glow = world["organics"]

        if self.kind == "Molecula":
            col = lerp_color(c, (255, 255, 255), 0.25 * glow)
            pygame.draw.circle(screen, col, (int(self.x), int(self.y)), int(self.size))

        elif self.kind == "Polimero":
            col = lerp_color(c, (255, 255, 255), 0.15 * glow)
            pygame.draw.circle(screen, col, (int(self.x), int(self.y)), int(self.size))
            pygame.draw.line(screen, col, (int(self.x) - 6, int(self.y)), (int(self.x) + 6, int(self.y)), 2)

        elif self.kind == "Protocelula":
            col = lerp_color(c, (255, 255, 255), 0.10)
            pygame.draw.circle(screen, col, (int(self.x), int(self.y)), int(self.size), 2)
            inner = lerp_color((80, 60, 120), col, 0.25)
            pygame.draw.circle(screen, inner, (int(self.x), int(self.y)), max(1, int(self.size) - 3))

        elif self.kind == "Microbio":
            col = lerp_color(c, (255, 255, 255), 0.10)
            pygame.draw.circle(screen, col, (int(self.x), int(self.y)), int(self.size))
            fx = int(self.x + math.cos(self.phase) * (self.size + 5))
            fy = int(self.y + math.sin(self.phase) * (self.size + 5))
            pygame.draw.line(screen, col, (int(self.x), int(self.y)), (fx, fy), 2)

entities = []

# =========================
# MUNDO / SCORES
# =========================
def get_state():
    o2 = sliders[0].value / 100.0
    temp = sliders[1].value / 100.0
    uv = sliders[2].value / 100.0
    organics = sliders[3].value / 100.0
    cycles = sliders[4].value / 100.0
    sal = sliders[5].value / 100.0
    hydro = sliders[6].value / 100.0

    lightning = clamp(0.25 * temp + 0.35 * cycles + 0.25 * hydro)
    return {
        "o2": o2,
        "temp": temp,
        "uv": uv,
        "organics": organics,
        "cycles": cycles,
        "sal": sal,
        "hydro": hydro,
        "lightning": lightning,
    }

def compute_scores(st):
    o2 = st["o2"]
    temp = st["temp"]
    uv = st["uv"]
    organics = st["organics"]
    cycles = st["cycles"]
    sal = st["sal"]
    hydro = st["hydro"]
    lightning = st["lightning"]

    mix = clamp(0.30 + 0.45 * temp)
    concentration = clamp(0.15 + 0.75 * cycles + 0.35 * hydro - 0.50 * mix)

    temp_opt = 1.0 - abs(temp - 0.55) / 0.55
    stability = clamp(0.20 + 0.65 * temp_opt - 0.75 * uv)

    energy = clamp(0.10 + 0.65 * hydro + 0.35 * lightning) * clamp(0.35 + 0.65 * organics)

    sal_opt = 1.0 - abs(sal - 0.45) / 0.45
    compartments = clamp(0.15 + 0.65 * sal_opt - 0.45 * uv)

    catalysis = clamp(0.10 + 0.60 * hydro + 0.35 * organics)

    plausibility = clamp(1.0 - smoothstep(0.25, 0.70, o2))

    bottleneck = (concentration * stability * energy) ** (1/3)
    final = 100 * plausibility * bottleneck * (0.45 + 0.55 * (0.5 * compartments + 0.5 * catalysis))
    final = clamp(final / 100.0) * 100

    pond = 0.55 * cycles + 0.30 * organics + 0.15 * (1 - uv)
    vent = 0.65 * hydro + 0.20 * (1 - o2) + 0.15 * (1 - uv)
    atm = 0.45 * lightning + 0.35 * uv + 0.20 * (1 - o2)
    pathway = max(
        [("Poças (wet-dry)", pond), ("Vents hidrotermais", vent), ("Atmosfera + deposição", atm)],
        key=lambda x: x[1]
    )[0]

    expl = []
    if plausibility < 0.6:
        expl.append("O2 muito alto para Terra primitiva -> reduz plausibilidade do cenário.")
    if uv > 0.7:
        expl.append("UV alto tende a degradar moléculas complexas mais rápido do que acumulam.")
    if cycles > 0.6:
        expl.append("Ciclos wet-dry aumentam concentração local e favorecem reações de condensação.")
    if hydro > 0.6:
        expl.append("Hidrotermalismo fornece gradientes e superfícies reativas (energia/catálise).")
    if sal > 0.75:
        expl.append("Salinidade alta pode dificultar compartimentos estáveis (membranas frágeis).")
    if len(expl) < 2:
        expl.append("A combinação atual favorece um acúmulo moderado de química pré-biótica.")
    expl = expl[:4]

    return {
        "concentration": concentration,
        "stability": stability,
        "energy": energy,
        "compartments": compartments,
        "catalysis": catalysis,
        "plausibility": plausibility,
        "final": final,
        "pathway": pathway,
        "expl": expl
    }

# =========================
# VISUALS (mundo 2D)
# =========================
def draw_world(world, scores, t):
    ocean_top = world["ocean_top"]
    ocean_bottom = world["ocean_bottom"]

    o2 = world["o2"]
    uv = world["uv"]
    hydro = world["hydro"]
    sal = world["sal"]
    temp = world["temp"]
    organics = world["organics"]

    # -------------------------
    # SKY (more dramatic with temp/UV)
    # -------------------------
    sky_clean = (35, 60, 105)
    sky_hazy = (75, 55, 45)   # warmer/browner haze
    haze_t = clamp(0.55 * (1 - o2) + 0.40 * uv + 0.25 * temp)
    sky = lerp_color(sky_clean, sky_hazy, clamp(haze_t))
    screen.fill(sky)

    # -------------------------
    # OCEAN (temp + salinity + organics tint)
    # -------------------------
    ocean_warm = (40, 135, 215)
    ocean_salty = (8, 55, 135)
    ocean_turbid = (85, 70, 55)  # subtle brown tint for organics

    ocean_c = lerp_color(OCEAN_BASE, ocean_salty, clamp(0.95 * sal))
    ocean_c = lerp_color(ocean_c, ocean_warm, clamp(0.70 * temp))
    ocean_c = lerp_color(ocean_c, ocean_turbid, clamp(0.22 * organics))  # subtle

    ocean_rect = pygame.Rect(0, ocean_top, WIDTH, ocean_bottom - ocean_top)
    pygame.draw.rect(screen, ocean_c, ocean_rect)

    # Turbidity overlay for organics (soft fog in the water column)
    if organics > 0.05:
        alpha = int(45 * organics)
        turb = pygame.Surface((WIDTH, ocean_bottom - ocean_top), pygame.SRCALPHA)
        turb.fill((110, 95, 75, alpha))
        screen.blit(turb, (0, ocean_top))

    # Salinity surface streaks (more dramatic)
    if sal > 0.55:
        streaks = int(12 + 40 * (sal - 0.55))
        for i in range(streaks):
            y = ocean_top + int((i / max(1, streaks)) * (ocean_bottom - ocean_top) * 0.22) + int(6 * math.sin((t * 0.015) + i))
            x1 = int((i * 73 + 40) % WIDTH)
            x2 = min(WIDTH, x1 + 120 + (i * 19) % 140)
            pygame.draw.line(screen, (235, 240, 245), (x1, y), (x2, y + ((i % 5) - 2)), 1)

    # Temperature heat shimmer (wavy distortion bands in the air + near surface)
    if temp > 0.60:
        shimmer_alpha = int(35 * (temp - 0.60) / 0.40)
        shimmer = pygame.Surface((WIDTH, ocean_top), pygame.SRCALPHA)
        bands = 8 + int(12 * (temp - 0.60))
        for i in range(bands):
            y = int((i + 1) * ocean_top / (bands + 1))
            amp = 10 + 22 * (temp - 0.60)
            for x in range(0, WIDTH, 40):
                yy = y + int(math.sin((t * 0.03) + x * 0.02 + i) * amp)
                pygame.draw.line(shimmer, (255, 255, 255, shimmer_alpha), (x, yy), (x + 40, yy + (i % 5 - 2)), 2)
        screen.blit(shimmer, (0, 0))

    # -------------------------
    # SEAFLOOR / CRUST
    # -------------------------
    crust_h = 110
    crust_rect = pygame.Rect(0, ocean_bottom, WIDTH, crust_h)
    crust_hot = (105, 70, 40)
    crust_c = lerp_color(CRUST_BASE, crust_hot, clamp(0.70 * temp))
    pygame.draw.rect(screen, crust_c, crust_rect)

    for x in range(0, WIDTH, 90):
        pygame.draw.line(screen, (40, 30, 25), (x + 10, ocean_bottom + 10), (x + 40, ocean_bottom + 70), 2)

    # -------------------------
    # HYDROTHERMAL VENTS
    # -------------------------
    vent_count = int(2 + hydro * 6)
    for i in range(vent_count):
        vx = int((i + 1) * WIDTH / (vent_count + 1))
        base_y = ocean_bottom - 5
        stack_h = int(22 + hydro * 40)
        # Vent body: sprite if available, otherwise fallback shapes
        vent_sprite = get_vent_sprite()
        if vent_sprite is not None:
            # ancora o sprite pelo "pé" no fundo do mar
            rect = vent_sprite.get_rect(midbottom=(vx, base_y))
            rect.y += 40  # <-- increase if still floating (try 6, 10, 14)
            # se seu PNG tiver margem transparente estranha, ajuste aqui:
            # rect.x += 0
            # rect.y += 0

            screen.blit(vent_sprite, rect)
        else:
            pygame.draw.rect(screen, (30, 25, 22), pygame.Rect(vx - 10, base_y - stack_h, 20, stack_h))
            glow = int(120 + 130 * hydro + 60 * temp)
            glow = max(0, min(255, glow))  # evita crash
            pygame.draw.circle(screen, (glow, 85, 40), (vx, base_y - stack_h), 7)

        for k in range(10):
            yoff = (t * 0.75 + k * 18 + i * 13) % 210
            px = vx + int(math.sin((t * 0.02 + k) + i) * (10 + 14 * hydro))
            py = base_y - stack_h - int(yoff)
            if py < ocean_top + 10:
                continue
            pygame.draw.circle(screen, (225, 225, 225), (px, py), 2, 0)

    # -------------------------
    # UV overlay (slightly stronger)
    # -------------------------
    if uv > 0.05:
        alpha = int(105 * uv)
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((120, 60, 180, alpha))
        screen.blit(overlay, (0, 0))

        if uv > 0.6:
            for i in range(6):
                y = int((t * 1.5 + i * 120) % HEIGHT)
                pygame.draw.line(screen, (170, 110, 220), (0, y), (WIDTH, y + 25), 1)

    haze_alpha = int(85 * clamp(0.65 * (1 - o2) + 0.30 * uv + 0.25 * temp))
    haze = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    haze.fill((60, 55, 50, haze_alpha))
    screen.blit(haze, (0, 0))

    cyc = world["cycles"]
    wl = ocean_top + int(10 * math.sin(t * 0.01) * cyc)
    pygame.draw.line(screen, (220, 240, 255), (0, wl), (WIDTH, wl), 2)

# =========================
# SPAWN (vida)
# =========================
def spawn_life(st, scores):
    uv = st["uv"]
    organics = st["organics"]
    cycles = st["cycles"]
    sal = st["sal"]

    conc = scores["concentration"]
    stab = scores["stability"]
    ener = scores["energy"]
    comp = scores["compartments"]
    plaus = scores["plausibility"]

    r_mol = 0.10
    r_pol = 0.06
    r_pro = 0.035
    r_mic = 0.02

    p_mol = r_mol * plaus * (0.35 + 0.65 * organics) * (0.30 + 0.70 * ener) * (1 - 0.55 * uv)
    p_pol = r_pol * plaus * (0.25 + 0.75 * conc) * (0.25 + 0.75 * stab) * (0.40 + 0.60 * organics)
    p_pro = r_pro * plaus * (0.25 + 0.75 * comp) * (0.30 + 0.70 * stab) * (1 - 0.25 * sal)
    p_mic = r_mic * plaus * (0.25 + 0.75 * comp) * (0.35 + 0.65 * ener) * (0.35 + 0.65 * conc)

    boost = clamp(scores["final"] / 100.0)

    ocean_top = world_params["ocean_top"]
    ocean_bottom = world_params["ocean_bottom"]

    def spawn(kind, n=1):
        for _ in range(n):
            x = random.randint(30, WIDTH - 30)
            y = random.randint(ocean_top + 25, ocean_bottom - 25)
            entities.append(Entity(kind, x, y))

    if random.random() < p_mol:
        spawn("Molecula", n=1 + int(2 * boost))
    if random.random() < p_pol:
        spawn("Polimero", n=1 if boost < 0.6 else 2)
    if random.random() < p_pro:
        spawn("Protocelula", n=1)
    if random.random() < p_mic:
        spawn("Microbio", n=1)

    # simple progression: molecules -> polymers, polymers -> protocells
    if cycles > 0.65 and conc > 0.55 and len(entities) > 10 and random.random() < 0.15:
        mols = [e for e in entities if e.kind == "Molecula"]
        if mols:
            random.choice(mols).kind = "Polimero"

    if comp > 0.6 and stab > 0.5 and len(entities) > 12 and random.random() < 0.10:
        polys = [e for e in entities if e.kind == "Polimero"]
        if polys:
            random.choice(polys).kind = "Protocelula"

# =========================
# UI
# =========================
def wrap_text(text, font_obj, max_width):
    """Split a string into multiple lines that fit max_width (in pixels)."""
    words = text.split()
    if not words:
        return [""]
    lines = []
    cur = words[0]
    for w in words[1:]:
        test = cur + " " + w
        if font_obj.size(test)[0] <= max_width:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines

def draw_gauge(x, y, w, label, v01):
    pygame.draw.rect(screen, WHITE, (x, y, w, 10), 1)
    pygame.draw.rect(screen, WHITE, (x + 1, y + 1, int((w - 2) * clamp(v01)), 8), 0)
    txt = small.render(label, True, WHITE)
    screen.blit(txt, (x, y - 16))

def draw_panel(scores):
    # ---- Precompute wrapped explanation lines so panel can size correctly
    max_w = 330  # content width inside panel
    wrapped_expl = []
    for line in scores["expl"]:
        wrapped_expl.extend(wrap_text("• " + line, small, max_w))

    # ---- Dynamic panel height (everything above explanations + wrapped lines)
    base_h = 225  # up to and including "Mecanismo favorecido"
    line_h = 18
    padding_bottom = 12
    panel_h = base_h + len(wrapped_expl) * line_h + padding_bottom

    # Keep panel on-screen
    panel_h = min(panel_h, HEIGHT - 30)

    panel = pygame.Surface((360, panel_h), pygame.SRCALPHA)
    panel.fill((0, 0, 0, 140))
    screen.blit(panel, (WIDTH - 380, 20))

    title = font.render("Leitura do Modelo", True, WHITE)
    screen.blit(title, (WIDTH - 370, 30))

    final = scores["final"]
    t1 = font.render(f"Probabilidade (didática): {final:0.1f}/100", True, WHITE)
    screen.blit(t1, (WIDTH - 370, 50))

    draw_gauge(WIDTH - 370, 85, 330, "Concentração", scores["concentration"])
    draw_gauge(WIDTH - 370, 115, 330, "Estabilidade", scores["stability"])
    draw_gauge(WIDTH - 370, 145, 330, "Energia", scores["energy"])
    draw_gauge(WIDTH - 370, 175, 330, "Compartimentos", scores["compartments"])
    draw_gauge(WIDTH - 370, 205, 330, "Plausibilidade", scores["plausibility"])

    path = small.render(f"Mecanismo favorecido: {scores['pathway']}", True, WHITE)
    screen.blit(path, (WIDTH - 370, 225))

    # Render wrapped explanations
    y = 245
    for wrapped in wrapped_expl:
        if y > 20 + panel_h - 18:
            break
        txt = small.render(wrapped, True, WHITE)
        screen.blit(txt, (WIDTH - 370, y))
        y += line_h

def draw_legend():
    legend = [
        ("Moléculas", "Molecula"),
        ("Polímeros", "Polimero"),
        ("Protocélulas", "Protocelula"),
        ("Micróbios", "Microbio"),
    ]
    panel = pygame.Surface((260, 120), pygame.SRCALPHA)
    panel.fill((0, 0, 0, 120))
    screen.blit(panel, (20, HEIGHT - 160))

    y = HEIGHT - 150
    for name, kind in legend:
        pygame.draw.circle(screen, KIND_COLORS[kind], (35, y + 8), 6)
        txt = font.render(name, True, WHITE)
        screen.blit(txt, (50, y))
        y += 26

# =========================
# WORLD PARAMS
# =========================
world_params = {
    "ocean_top": 170,
    "ocean_bottom": HEIGHT - 110,
    "flash_timer": 0,
    "o2": 0, "temp": 0, "uv": 0, "organics": 0, "cycles": 0, "sal": 0, "hydro": 0, "lightning": 0
}

# =========================
# LOOP
# =========================
running = True
timer = 0

while running:
    clock.tick(60)
    timer += 1

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        for s in sliders:
            s.update(event)

    st = get_state()

    world_params.update(st)
    scores = compute_scores(st)

    if timer % 12 == 0:
        spawn_life(st, scores)

    draw_world(world_params, scores, timer)

    for e in entities[:]:
        e.update(world_params)
        if e.life <= 0:
            entities.remove(e)
        else:
            e.draw(world_params)

    for s in sliders:
        s.draw()

    draw_panel(scores)
    draw_legend()

    title = font.render("Origin of Life", True, WHITE)
    screen.blit(title, (WIDTH // 2 - 100, 12))

    pygame.display.flip()

pygame.quit()
sys.exit()
