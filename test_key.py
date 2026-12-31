"""
Script de diagnostic pour identifier le nom d'une touche.

Lance ce script, appuie sur la touche que tu veux utiliser,
et note le nom qui s'affiche.

Arrête avec Ctrl+C.
"""

import keyboard

print("Appuie sur des touches pour voir leur nom.")
print("Appuie sur la touche à gauche du 1, puis note le nom affiché.")
print("Ctrl+C pour quitter.\n")

def on_press(event):
    print(f"Touche pressée : '{event.name}'  (scan_code: {event.scan_code})")

keyboard.on_press(on_press)

try:
    keyboard.wait()
except KeyboardInterrupt:
    print("\nFin.")
