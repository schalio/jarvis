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
    from pywinauto import Desktop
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


def _click_play_by_position() -> bool:
    """
    Clique sur le bouton Play de Deezer par position relative
    (cercle violet en bas au centre de la fenêtre).
    """
    if not PYWINAUTO_AVAILABLE:
        print("[Media] pywinauto non disponible")
        return False

    try:
        _bring_deezer_to_front()
        time.sleep(0.4)

        desktop = Desktop(backend="uia")
        windows = desktop.windows(title_re=".*Deezer.*", visible_only=True)

        if not windows:
            print("[Media] Fenêtre Deezer non trouvée")
            return False

        win = windows[0]
        win.set_focus()
        time.sleep(0.3)

        rect = win.rectangle()
        # Bouton Play ≈ centre horizontal, ~40 px au-dessus du bas de la fenêtre
        x = rect.left + (rect.width() // 2)
        y = rect.bottom - 40

        print(f"[Media] Clic Play à ({x}, {y})")
        win.click_input(coords=(x - rect.left, y - rect.top))
        return True

    except Exception as e:
        print(f"[Media] Erreur clic position : {e}")
        return False


def _send_space_to_deezer() -> bool:
    """Amène Deezer au premier plan et envoie Espace."""
    try:
        import keyboard
        _bring_deezer_to_front()
        time.sleep(0.4)
        keyboard.send("space")
        print("[Media] Touche Espace envoyée")
        return True
    except Exception as e:
        print(f"[Media] Erreur envoi Espace : {e}")
        return False


def _ensure_deezer_session(timeout: float = 4.0) -> bool:
    """S'assure qu'une session Deezer existe."""
    if not WINRT_AVAILABLE:
        return False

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

    # Secours 1 : clic sur le bouton Play par position
    print("[Media] Tentative clic sur bouton Play...")
    if _click_play_by_position():
        time.sleep(0.8)
        return ""

    # Secours 2 : touche Espace
    print("[Media] Tentative touche Espace...")
    if _send_space_to_deezer():
        time.sleep(0.5)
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
    """Retourne titre et artiste uniquement."""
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
