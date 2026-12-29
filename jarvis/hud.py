import pygame
import threading
import time
from datetime import datetime

# État partagé
status = "En écoute..."
running = True
hud_thread = None

def set_status(new_status: str):
    global status
    status = new_status

def stop_hud():
    global running
    running = False
    # Laisse le temps au thread de sortir proprement
    if hud_thread and hud_thread.is_alive():
        hud_thread.join(timeout=1.0)

def run_hud():
    global running
    try:
        pygame.init()

        screen = pygame.display.set_mode((400, 300), pygame.NOFRAME)
        pygame.display.set_caption("Jarvis HUD")

        try:
            import win32gui
            import win32con
            hwnd = pygame.display.get_wm_info()["window"]
            win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE,
                                   win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE) | win32con.WS_EX_LAYERED)
            win32gui.SetLayeredWindowAttributes(hwnd, 0, 200, win32con.LWA_ALPHA)
            win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST, 50, 50, 0, 0, win32con.SWP_NOSIZE)
        except Exception:
            pass

        clock = pygame.time.Clock()
        font_big = pygame.font.SysFont("consolas", 28, bold=True)
        font_small = pygame.font.SysFont("consolas", 18)

        cyan = (0, 255, 255)
        dark = (10, 15, 25)

        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

            screen.fill(dark)

            pygame.draw.circle(screen, cyan, (200, 120), 70, 3)
            pygame.draw.circle(screen, cyan, (200, 120), 50, 1)

            now = datetime.now().strftime("%H:%M:%S")
            time_surf = font_big.render(now, True, cyan)
            screen.blit(time_surf, (200 - time_surf.get_width() // 2, 100))

            status_surf = font_small.render(status, True, cyan)
            screen.blit(status_surf, (200 - status_surf.get_width() // 2, 220))

            label = font_small.render("JARVIS", True, cyan)
            screen.blit(label, (200 - label.get_width() // 2, 30))

            pygame.display.flip()
            clock.tick(30)

    except Exception as e:
        print(f"[HUD] Erreur : {e}")
    finally:
        try:
            pygame.quit()
        except Exception:
            pass

def start_hud():
    global hud_thread
    hud_thread = threading.Thread(target=run_hud, daemon=False)
    hud_thread.start()
