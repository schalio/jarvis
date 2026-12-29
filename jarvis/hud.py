"""
Interface graphique (HUD) de Jarvis.

Affiche une petite fenêtre always-on-top avec :
- Heure actuelle
- Statut de Jarvis
- Animations (cercles pulsants + arcs tournants)
- Possibilité de déplacer la fenêtre à la souris
"""

import pygame
import threading
import math
from datetime import datetime

# État partagé entre le thread HUD et le thread principal
status = "En écoute..."
running = True
hud_thread = None


def set_status(new_status: str):
    """
    Met à jour le texte de statut affiché dans le HUD.

    Args:
        new_status: Nouveau statut à afficher.
    """
    global status
    status = new_status


def stop_hud():
    """Arrête proprement le HUD et attend la fin du thread."""
    global running
    running = False
    if hud_thread and hud_thread.is_alive():
        hud_thread.join(timeout=1.5)


def run_hud():
    """Boucle principale du HUD (exécutée dans un thread séparé)."""
    global running
    try:
        pygame.init()

        width, height = 420, 320
        screen = pygame.display.set_mode((width, height), pygame.NOFRAME)
        pygame.display.set_caption("Jarvis HUD")

        hwnd = None
        try:
            import win32gui
            import win32con
            hwnd = pygame.display.get_wm_info()["window"]
            # Fenêtre semi-transparente et always on top
            win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE,
                                   win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE) | win32con.WS_EX_LAYERED)
            win32gui.SetLayeredWindowAttributes(hwnd, 0, 210, win32con.LWA_ALPHA)
            win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST, 80, 80, 0, 0, win32con.SWP_NOSIZE)
        except Exception:
            pass

        clock = pygame.time.Clock()
        font_big = pygame.font.SysFont("consolas", 32, bold=True)
        font_small = pygame.font.SysFont("consolas", 16)

        cyan = (0, 255, 255)
        cyan_dim = (0, 180, 180)
        dark = (8, 12, 20)

        # Gestion du déplacement de la fenêtre
        dragging = False
        drag_offset = (0, 0)

        # Variables d'animation
        angle = 0
        pulse = 0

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
                    # Déplace la fenêtre selon le mouvement de la souris
                    new_x = win32gui.GetCursorPos()[0] - drag_offset[0]
                    new_y = win32gui.GetCursorPos()[1] - drag_offset[1]
                    win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST, new_x, new_y, 0, 0, win32con.SWP_NOSIZE)

            # Mise à jour des animations
            angle = (angle + 1.2) % 360
            pulse = (pulse + 0.04) % (2 * math.pi)
            pulse_radius = 68 + int(4 * math.sin(pulse))

            screen.fill(dark)

            center = (width // 2, 140)

            # Cercles
            pygame.draw.circle(screen, cyan, center, pulse_radius, 2)
            pygame.draw.circle(screen, cyan_dim, center, 52, 1)

            # Arcs tournants
            arc_rect = pygame.Rect(center[0] - 80, center[1] - 80, 160, 160)
            pygame.draw.arc(screen, cyan, arc_rect, math.radians(angle), math.radians(angle + 80), 3)
            pygame.draw.arc(screen, cyan_dim, arc_rect, math.radians(angle + 180), math.radians(angle + 260), 2)

            # Heure
            now = datetime.now().strftime("%H:%M:%S")
            time_surf = font_big.render(now, True, cyan)
            screen.blit(time_surf, (center[0] - time_surf.get_width() // 2, center[1] - 16))

            # Statut
            status_surf = font_small.render(status, True, cyan)
            screen.blit(status_surf, (width // 2 - status_surf.get_width() // 2, 250))

            # Titre
            label = font_small.render("JARVIS", True, cyan)
            screen.blit(label, (width // 2 - label.get_width() // 2, 30))

            pygame.display.flip()
            clock.tick(60)

    except Exception as e:
        print(f"[HUD] Erreur : {e}")
    finally:
        try:
            pygame.quit()
        except Exception:
            pass


def start_hud():
    """Démarre le HUD dans un thread séparé."""
    global hud_thread
    hud_thread = threading.Thread(target=run_hud, daemon=False)
    hud_thread.start()
