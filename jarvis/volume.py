from pycaw.pycaw import AudioUtilities


def _get_volume_interface():
    """Retourne l'interface EndpointVolume du périphérique par défaut."""
    device = AudioUtilities.GetSpeakers()
    return device.EndpointVolume


def get_volume() -> int:
    """Retourne le volume actuel en pourcentage (0-100)."""
    volume = _get_volume_interface()
    return int(volume.GetMasterVolumeLevelScalar() * 100)


def set_volume(percent: int):
    """Définit le volume en pourcentage (0-100). Démute automatiquement si nécessaire."""
    percent = max(0, min(100, percent))
    volume = _get_volume_interface()

    # Démute si le son était coupé
    if volume.GetMute():
        volume.SetMute(0, None)

    volume.SetMasterVolumeLevelScalar(percent / 100.0, None)
    return percent


def change_volume(delta: int):
    """Modifie le volume de delta pourcents (+ ou -). Démute automatiquement."""
    current = get_volume()
    return set_volume(current + delta)


def mute():
    """Mute le son."""
    volume = _get_volume_interface()
    volume.SetMute(1, None)


def unmute():
    """Démute le son."""
    volume = _get_volume_interface()
    volume.SetMute(0, None)


def toggle_mute():
    """Inverse l'état mute."""
    volume = _get_volume_interface()
    current = volume.GetMute()
    volume.SetMute(0 if current else 1, None)
    return not bool(current)


def is_muted() -> bool:
    volume = _get_volume_interface()
    return bool(volume.GetMute())
