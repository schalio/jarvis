"""
Contrôle média via SMTC (System Media Transport Controls) - Windows.

Permet de piloter Deezer (et autres apps média) :
- Lecture / Pause / Suivant / Précédent
- Récupération des métadonnées (titre, artiste, position, durée)
- Mise à jour automatique du HUD
"""

import asyncio
import threading
import time
import subprocess
from datetime import timedelta

try:
    from winrt.windows.media.control import (
        GlobalSystemMediaTransportControlsSessionManager as SMTCManager,
        GlobalSystemMediaTransportControlsSessionPlaybackStatus as PlaybackStatus,
    )
    WINRT_AVAILABLE = True
except ImportError:
    WINRT_AVAILABLE = False

try:
    from pywinauto import Application
    from pywinauto.findwindows import ElementNotFoundError
    PYWINAUTO_AVAILABLE = True
except ImportError:
    PYWINAUTO_AVAILABLE = False

from jarvis.hud import set_media_info
from jarvis.apps import open_app

# Session Deezer (App ID partiel)
DEEZER_APP_ID_PART = "Deezer"

_media_thread = None
_media_running = False
_current_session = None


def _format_time(seconds: float) -> str:
    """Formate des secondes en M:SS."""
    if seconds < 0:
        seconds = 0
    m = int(seconds) // 60
    s = int(seconds) % 60
    return f"{m}:{s:02d}"


def _is_deezer_running() -> bool:
    """Vérifie si le processus Deezer est en cours d'exécution."""
    try:
        result = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq Deezer.exe", "/NH"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        return "Deezer.exe" in result.stdout
    except Exception:
        return False


async def _get_manager():
    return await SMTCManager.request_async()


async def _find_deezer_session():
    """Trouve la session SMTC de Deezer."""
    if not WINRT_AVAILABLE:
        return None
    try:
        manager = await _get_manager()
        sessions = manager.get_sessions()
        for session in sessions:
            app_id = session.source_app_user_model_id or ""
            if DEEZER_APP_ID_PART.lower() in app_id.lower():
                return session
        # Fallback : première session si Deezer n'est pas trouvé
        if sessions:
            return sessions[0]
    except Exception:
        pass
    return None


async def _get_media_info(session):
    """Récupère titre, artiste, position et durée."""
    try:
        props = await session.try_get_media_properties_async()
        title = props.title or ""
        artist = props.artist or ""

        timeline = session.get_timeline_properties()
        pos = timeline.position.total_seconds() if timeline else 0
        dur = timeline.end_time.total_seconds() if timeline else 0

        return title, artist, _format_time(pos), _format_time(dur)
    except Exception:
        return "", "", "0:00", "0:00"


async def _update_hud_loop():
    """Boucle qui met à jour le HUD avec les infos média."""
    global _current_session
    while _media_running:
        try:
            session = await _find_deezer_session()
            _current_session = session

            if session:
                status = session.get_playback_info().playback_status
                active = status in (PlaybackStatus.PLAYING, PlaybackStatus.PAUSED)
                title, artist, pos, dur = await _get_media_info(session)
                set_media_info(title, artist, pos, dur, active=active)
            else:
                set_media_info(active=False)
        except Exception:
            set_media_info(active=False)

        await asyncio.sleep(1.0)


def start_media_monitor():
    """Démarre le monitoring SMTC en arrière-plan."""
    global _media_thread, _media_running
    if not WINRT_AVAILABLE:
        print("[Media] winrt non disponible - contrôle SMTC désactivé")
        return
    if _media_thread and _media_thread.is_alive():
        return

    _media_running = True

    def _run():
        asyncio.run(_update_hud_loop())

    _media_thread = threading.Thread(target=_run, daemon=True)
    _media_thread.start()
    print("[Media] Monitoring SMTC démarré")


def stop_media_monitor():
    """Arrête le monitoring SMTC."""
    global _media_running
    _media_running = False


async def _send_command(action: str) -> bool:
    """Envoie une commande à la session Deezer."""
    session = await _find_deezer_session()
    if not session:
        return False
    try:
        if action == "play_pause":
            await session.try_toggle_play_pause_async()
        elif action == "next":
            await session.try_skip_next_async()
        elif action == "previous":
            await session.try_skip_previous_async()
        return True
    except Exception:
        return False


def _bring_deezer_to_front():
    """Essaie d'amener la fenêtre Deezer au premier plan."""
    try:
        ps = '''
        $wshell = New-Object -ComObject WScript.Shell
        $wshell.AppActivate("Deezer")
        '''
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True,
            timeout=5,
        )
    except Exception:
        pass


def _click_deezer_play_button() -> bool:
    """
    Essaie de cliquer sur le bouton Play dans la fenêtre Deezer via UI Automation.
    Retourne True si un clic a été tenté.
    """
    if not PYWINAUTO_AVAILABLE:
        print("[Media] pywinauto non disponible")
        return False

    try:
        _bring_deezer_to_front()
        time.sleep(0.5)

        app = Application(backend="uia").connect(title_re=".*Deezer.*", timeout=3)
        win = app.window(title_re=".*Deezer.*")
        win.set_focus()

        # Cherche un bouton dont le nom contient Play, Lecture, ou un symbole play
        candidates = [
            "Play",
            "Lecture",
            "Lire",
            "▶",
            "▶️",
        ]

        for name in candidates:
            try:
                btn = win.child_window(title_re=f".*{name}.*", control_type="Button")
                if btn.exists(timeout=1):
                    print(f"[Media] Bouton trouvé : {name}")
                    btn.click_input()
                    return True
            except Exception:
                continue

        # Fallback : cherche n'importe quel bouton dans la zone de contrôle
        print("[Media] Aucun bouton Play trouvé par nom, tentative générique...")
        buttons = win.descendants(control_type="Button")
        for btn in buttons[:10]:  # limite pour éviter de cliquer n'importe où
            try:
                title = btn.window_text() or ""
                if any(k in title.lower() for k in ["play", "lecture", "lire", "pause"]):
                    print(f"[Media] Clic sur bouton : {title}")
                    btn.click_input()
                    return True
            except Exception:
                continue

        print("[Media] Aucun bouton Play trouvé via UI Automation")
        return False

    except ElementNotFoundError:
        print("[Media] Fenêtre Deezer non trouvée")
        return False
    except Exception as e:
        print(f"[Media] Erreur UI Automation : {e}")
        return False


def _simulate_media_play():
    """Essaie plusieurs méthodes pour démarrer la lecture."""
    # 1. UI Automation (clic sur le bouton Play)
    if _click_deezer_play_button():
        return True

    # 2. Touches en secours
    try:
        import keyboard
        _bring_deezer_to_front()
        time.sleep(0.3)
        keyboard.send("play/pause media")
        time.sleep(0.2)
        keyboard.send("space")
        return True
    except Exception:
        return False


def _ensure_deezer_session(timeout: float = 4.0) -> bool:
    """
    S'assure qu'une session Deezer existe.
    Si Deezer n'est pas ouvert, le lance.
    Si ouvert mais sans session, essaie de l'activer.

    Returns:
        True si une session est disponible à la fin, False sinon.
    """
    if not WINRT_AVAILABLE:
        return False

    # Déjà une session ?
    session = asyncio.run(_find_deezer_session())
    if session:
        return True

    running = _is_deezer_running()

    if not running:
        print("[Media] Deezer n'est pas ouvert — ouverture...")
        try:
            open_app("deezer")
        except Exception as e:
            print(f"[Media] Erreur ouverture Deezer : {e}")
            return False
    else:
        print("[Media] Deezer est ouvert mais sans session — activation...")
        _bring_deezer_to_front()

    # Attend qu'une session apparaisse
    deadline = time.time() + timeout
    while time.time() < deadline:
        time.sleep(0.5)
        session = asyncio.run(_find_deezer_session())
        if session:
            print("[Media] Session Deezer détectée.")
            return True

    print("[Media] Session Deezer non apparue.")
    return False


def play_pause() -> str:
    """Bascule play/pause. Lance ou active Deezer si nécessaire."""
    if not WINRT_AVAILABLE:
        return "Contrôle média non disponible."

    has_session = _ensure_deezer_session()

    if has_session:
        ok = asyncio.run(_send_command("play_pause"))
        if ok:
            return ""

    # Secours : UI Automation + touches
    print("[Media] Tentative secours via UI Automation...")
    if _simulate_media_play():
        time.sleep(1.0)
        return ""

    return "Impossible de contrôler la lecture."


def next_track() -> str:
    """Piste suivante."""
    if not WINRT_AVAILABLE:
        return "Contrôle média non disponible."

    if not _ensure_deezer_session():
        return "Impossible de démarrer Deezer."

    ok = asyncio.run(_send_command("next"))
    return "" if ok else "Impossible d'envoyer la commande suivant."


def previous_track() -> str:
    """Piste précédente."""
    if not WINRT_AVAILABLE:
        return "Contrôle média non disponible."

    if not _ensure_deezer_session():
        return "Impossible de démarrer Deezer."

    ok = asyncio.run(_send_command("previous"))
    return "" if ok else "Impossible d'envoyer la commande précédent."


def get_now_playing() -> str:
    """Retourne titre et artiste uniquement (sans avancement ni tiret)."""
    if not WINRT_AVAILABLE:
        return "Contrôle média non disponible."
    try:
        session = asyncio.run(_find_deezer_session())
        if not session:
            return "Rien en lecture."
        title, artist, pos, dur = asyncio.run(_get_media_info(session))
        if artist and title:
            return f"{artist} {title}."
        if title:
            return f"{title}."
        return "Une lecture est en cours."
    except Exception:
        return "Impossible de lire les infos média."
