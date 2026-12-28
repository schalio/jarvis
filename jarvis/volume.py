from pycaw.pycaw import AudioUtilities


def get_volume() -> int:
    """Retourne le volume actuel en pourcentage (0-100)."""
    device = AudioUtilities.GetSpeakers()
    return int(device.volume_percent)


def set_volume(percent: int):
    """Définit le volume en pourcentage (0-100)."""
    percent = max(0, min(100, percent))
    device = AudioUtilities.GetSpeakers()
    device.volume_percent = percent
    return percent


def change_volume(delta: int):
    """Modifie le volume de delta pourcents (+ ou -)."""
    current = get_volume()
    return set_volume(current + delta)


def mute():
    """Mute le son."""
    device = AudioUtilities.GetSpeakers()
    device.muted = True


def unmute():
    """Démute le son."""
    device = AudioUtilities.GetSpeakers()
    device.muted = False


def toggle_mute():
    """Inverse l'état mute."""
    device = AudioUtilities.GetSpeakers()
    device.muted = not device.muted
    return device.muted


def is_muted() -> bool:
    device = AudioUtilities.GetSpeakers()
    return bool(device.muted)
