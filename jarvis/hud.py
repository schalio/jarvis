"""
Interface graphique (HUD) de Jarvis.

Affiche une petite fenêtre always-on-top avec :
- Date stylisée (haut gauche, dans un cercle animé)
- Heure actuelle
- Statut de Jarvis (avec couleur selon l'état)
- Prochain événement du calendrier (sur 2 lignes)
- Volume système
- Météo avec icône
- Animations (cercles pulsants + arcs tournants + particules)
- Zone musique en bas (bandeau défilant + progression)
- Possibilité de déplacer la fenêtre à la souris
"""

import pygame
import threading
import math
from datetime import datetime
from jarvis.weather import get_weather

# État partagé
status = "Initialisation..."
next_event = "Aucun événement"
volume_level = 50
weather_data = {"temp": "--", "icon": "cloud"}
running = True
hud_thread = None

# Infos média (SMTC / Deezer)
media_title = ""
media_artist = ""
media_position = "0:00"
media_duration = "0:00"
media_active = False

# Couleurs par statut
STATUS_COLORS = {
    "En écoute...": (0, 255, 255),      # Cyan
    "Je t'écoute...": (0, 255, 150),     # Vert
    "Transcription...": (255, 200, 0),   # Jaune
    "Réflexion...": (255, 140, 0),       # Orange
    "Réponse...": (200, 100, 255),      # Violet
    "Rien compris": (255, 80, 80),       # Rouge
    "Au revoir": (150, 150, 150),        # Gris
    "Erreur": (255, 50, 50),             # Rouge vif
}

# Noms français
MOIS = ["", "janvier", "février", "mars", "avril", "mai", "juin",
        "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


def set_status(new_status: str):
    """Met à jour le texte de statut affiché dans le HUD."""
    global status
    status = new_status


def set_next_event(event_text: str):
    """Met à jour le prochain événement affiché."""
    global next_event
    next_event = event_text


def set_volume_display(vol: int):
    """Met à jour l'affichage du volume."""
    global volume_level
    volume_level = vol


def set_weather(data: dict):
    """Met à jour les données météo."""
    global weather_data
    weather_data = data


def set_media_info(title: str = "", artist: str = "", position: str = "0:00", duration: str = "0:00", active: bool = False):
    """Met à jour les infos de lecture affichées dans le HUD."""
    global media_title, media_artist, media_position, media_duration, media_active
    media_title = title or ""
    media_artist = artist or ""
    media_position = position or "0:00"
    media_duration = duration or "0:00"
    media_active = active


def stop_hud():
    """Arrête proprement le HUD et attend la fin du thread."""
    global running
    running = False
    if hud_thread and hud_thread.is_alive():
        hud_thread.join(timeout=1.5)


def _truncate(text: str, font, max_width: int) -> str:
    """Tronque un texte pour qu'il tienne dans une largeur donnée."""
    if font.size(text)[0] <= max_width:
        return text
    while font.size(text + "...")[0] > max_width and len(text) > 0:
        text = text[:-1]
    return text + "..."


def _draw_weather_icon(screen, icon_type: str, x: int, y: int, color):
    """Dessine une icône météo simple."""
    if icon_type == "sun":
        pygame.draw.circle(screen, color, (x, y), 8)
        for i in range(8):
            angle = i * math.pi / 4
            x1 = x + int(12 * math.cos(angle))
            y1 = y + int(12 * math.sin(angle))
            x2 = x + int(16 * math.cos(angle))
            y2 = y + int(16 * math.sin(angle))
            pygame.draw.line(screen, color, (x1, y1), (x2, y2), 2)
    elif icon_type == "cloud":
        pygame.draw.circle(screen, color, (x - 6, y), 7)
        pygame.draw.circle(screen, color, (x + 6, y), 8)
        pygame.draw.circle(screen, color, (x, y - 4), 6)
    elif icon_type == "cloud_sun":
        pygame.draw.circle(screen, color, (x + 8, y - 6), 6)
        pygame.draw.circle(screen, color, (x - 4, y + 2), 7)
        pygame.draw.circle(screen, color, (x + 6, y + 2), 8)
    elif icon_type == "rain":
        pygame.draw.circle(screen, color, (x - 5, y - 4), 6)
        pygame.draw.circle(screen, color, (x + 5, y - 4), 7)
        for i in range(3):
            pygame.draw.line(screen, color, (x - 8 + i * 8, y + 6), (x - 10 + i * 8, y + 12), 2)
    elif icon_type == "snow":
        pygame.draw.circle(screen, color, (x, y), 6, 1)
        pygame.draw.line(screen, color, (x - 8, y), (x + 8, y), 1)
        pygame.draw.line(screen, color, (x, y - 8), (x, y + 8), 1)
    elif icon_type == "storm":
        pygame.draw.circle(screen, color, (x - 4, y - 4), 6)
        pygame.draw.circle(screen, color, (x + 4, y - 4), 7)
        pygame.draw.polygon(screen, color, [(x - 2, y + 4), (x + 4, y + 4), (x, y + 12)])
    else:  # fog or default
        for i in range(3):
            pygame.draw.line(screen, color, (x - 10, y - 4 + i * 5), (x + 10, y - 4 + i * 5), 2)


def run_hud():
    """Boucle principale du HUD (exécutée dans un thread séparé)."""
    global running
    try:
        pygame.init()

        width, height = 440, 420
        screen = pygame.display.set_mode((width, height), pygame.NOFRAME)
        pygame.display.set_caption("Jarvis HUD")

        hwnd = None
        try:
            import win32gui
            import win32con
            hwnd = pygame.display.get_wm_info()["window"]
            win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE,
                                   win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE) | win32con.WS_EX_LAYERED)
            win32gui.SetLayeredWindowAttributes(hwnd, 0, 210, win32con.LWA_ALPHA)
            win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST, 80, 80, 0, 0, win32con.SWP_NOSIZE)
        except Exception:
            pass

        clock = pygame.time.Clock()
        font_big = pygame.font.SysFont("consolas", 32, bold=True)
        font_day = pygame.font.SysFont("consolas", 26, bold=True)
        font_month = pygame.font.SysFont("consolas", 10)
        font_small = pygame.font.SysFont("consolas", 15)
        font_tiny = pygame.font.SysFont("consolas", 13)
        font_media = pygame.font.SysFont("consolas", 14)

        cyan = (0, 255, 255)
        cyan_dim = (0, 180, 180)
        cyan_faint = (0, 100, 100)
        dark = (8, 12, 20)

        dragging = False
        drag_offset = (0, 0)

        angle = 0
        angle2 = 0
        date_angle = 0
        pulse = 0
        scroll_x = 0.0

        # Particules flottantes
        particles = [
            (0, 95, 0.4),
            (45, 100, 0.25),
            (90, 90, 0.5),
            (135, 105, 0.3),
            (180, 92, 0.45),
            (225, 98, 0.2),
            (270, 88, 0.55),
            (315, 102, 0.35),
        ]

        while running:
            mouse_pos = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    dragging = True
                    if hwnd:
                        drag_offset = (mouse_pos[0], mouse_pos[1])
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    dragging = False
                elif event.type == pygame.MOUSEMOTION and dragging and hwnd:
                    new_x = win32gui.GetCursorPos()[0] - drag_offset[0]
                    new_y = win32gui.GetCursorPos()[1] - drag_offset[1]
                    win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST, new_x, new_y, 0, 0, win32con.SWP_NOSIZE)

            angle = (angle + 1.0) % 360
            angle2 = (angle2 - 0.6) % 360
            date_angle = (date_angle + 0.8) % 360
            pulse = (pulse + 0.03) % (2 * math.pi)
            pulse_radius = 70 + int(5 * math.sin(pulse))
            inner_pulse = 48 + int(2 * math.sin(pulse * 1.5))

            screen.fill(dark)

            center = (width // 2, 145)

            # Particules flottantes
            for i, (base_angle, radius, speed) in enumerate(particles):
                a = math.radians(base_angle + angle * speed)
                px = center[0] + int(radius * math.cos(a))
                py = center[1] + int(radius * math.sin(a))
                size = 2 + (i % 2)
                pygame.draw.circle(screen, cyan_dim, (px, py), size)

            # Cercle externe pulsant
            pygame.draw.circle(screen, cyan, center, pulse_radius, 2)

            # Cercle interne
            pygame.draw.circle(screen, cyan_dim, center, inner_pulse, 1)

            # Cercle pointillé
            for i in range(12):
                a = math.radians(i * 30 + angle * 0.5)
                x1 = center[0] + int(58 * math.cos(a))
                y1 = center[1] + int(58 * math.sin(a))
                x2 = center[0] + int(62 * math.cos(a))
                y2 = center[1] + int(62 * math.sin(a))
                pygame.draw.line(screen, cyan_faint, (x1, y1), (x2, y2), 2)

            # Arcs tournants
            arc_rect = pygame.Rect(center[0] - 85, center[1] - 85, 170, 170)
            pygame.draw.arc(screen, cyan, arc_rect, math.radians(angle), math.radians(angle + 70), 3)
            pygame.draw.arc(screen, cyan, arc_rect, math.radians(angle + 180), math.radians(angle + 250), 3)

            arc_rect2 = pygame.Rect(center[0] - 75, center[1] - 75, 150, 150)
            pygame.draw.arc(screen, cyan_dim, arc_rect2, math.radians(angle2), math.radians(angle2 + 50), 2)
            pygame.draw.arc(screen, cyan_dim, arc_rect2, math.radians(angle2 + 160), math.radians(angle2 + 210), 2)

            # === Date stylisée ===
            now = datetime.now()
            date_center = (60, 60)
            date_radius = 40

            date_rect = pygame.Rect(date_center[0] - date_radius, date_center[1] - date_radius,
                                    date_radius * 2, date_radius * 2)
            pygame.draw.arc(screen, cyan, date_rect, math.radians(date_angle), math.radians(date_angle + 280), 2)
            pygame.draw.circle(screen, cyan_dim, date_center, date_radius - 8, 1)

            mois = MOIS[now.month]
            mois_surf = font_month.render(mois, True, cyan_dim)
            screen.blit(mois_surf, (date_center[0] - mois_surf.get_width() // 2, date_center[1] - 22))

            jour_num = str(now.day)
            jour_surf = font_day.render(jour_num, True, cyan)
            screen.blit(jour_surf, (date_center[0] - jour_surf.get_width() // 2, date_center[1] - 6))

            # Heure
            heure = now.strftime("%H:%M:%S")
            time_surf = font_big.render(heure, True, cyan)
            screen.blit(time_surf, (center[0] - time_surf.get_width() // 2, center[1] - 16))

            # Statut avec couleur
            status_color = STATUS_COLORS.get(status, cyan)
            status_surf = font_small.render(status, True, status_color)
            screen.blit(status_surf, (width // 2 - status_surf.get_width() // 2, 255))

            # Titre
            label = font_small.render("JARVIS", True, cyan)
            screen.blit(label, (width // 2 - label.get_width() // 2, 25))

            # Météo
            temp = weather_data.get("temp", "--")
            icon = weather_data.get("icon", "cloud")
            _draw_weather_icon(screen, icon, width - 70, 35, cyan)
            temp_surf = font_small.render(f"{temp}°", True, cyan)
            screen.blit(temp_surf, (width - 45, 26))

            # Prochain événement
            if ", " in next_event:
                when_part, title_part = next_event.split(", ", 1)
            else:
                when_part = next_event
                title_part = ""

            when_display = _truncate(when_part, font_tiny, 280)
            title_display = _truncate(title_part, font_tiny, 280) if title_part else ""

            when_surf = font_tiny.render(when_display, True, cyan_dim)
            screen.blit(when_surf, (15, height - 108))

            if title_display:
                title_surf = font_tiny.render(title_display, True, cyan)
                screen.blit(title_surf, (15, height - 90))

            # Volume
            vol_text = f"Vol {volume_level}%"
            vol_surf = font_tiny.render(vol_text, True, cyan)
            screen.blit(vol_surf, (width - vol_surf.get_width() - 15, height - 90))

            # === Zone musique (bas) ===
            media_y = height - 48
            pygame.draw.line(screen, cyan_faint, (10, media_y - 8), (width - 10, media_y - 8), 1)

            if media_active and (media_title or media_artist):
                info_text = f"{media_artist} - {media_title}" if media_artist and media_title else (media_title or media_artist)
                progress_text = f"{media_position} / {media_duration}"

                # Progression fixe à droite
                prog_surf = font_media.render(progress_text, True, cyan)
                prog_x = width - prog_surf.get_width() - 15
                screen.blit(prog_surf, (prog_x, media_y))

                # Zone bandeau défilant à gauche
                marquee_width = prog_x - 25
                if marquee_width > 20:
                    text_surf = font_media.render(info_text + "   •   " + info_text, True, cyan)
                    text_width = text_surf.get_width() // 2

                    if text_width > marquee_width:
                        scroll_x = (scroll_x + 1.2) % text_width
                        # Clip et défilement
                        clip = screen.get_clip()
                        screen.set_clip(15, media_y, marquee_width, 24)
                        screen.blit(text_surf, (15 - scroll_x, media_y))
                        screen.set_clip(clip)
                    else:
                        # Pas besoin de défiler
                        screen.blit(font_media.render(info_text, True, cyan), (15, media_y))
            else:
                # Pas de média
                no_media = font_media.render("Aucune lecture", True, cyan_faint)
                screen.blit(no_media, (15, media_y))

            pygame.display.flip()
            clock.tick(60)

    except Exception as e:
        print(f"[HUD] Erreur : {e}")
    finally:
        try:
            pygame.display.quit()
        except Exception:
            pass


def start_hud():
    """Démarre le HUD dans un thread séparé."""
    global hud_thread
    hud_thread = threading.Thread(target=run_hud, daemon=False)
    hud_thread.start()
