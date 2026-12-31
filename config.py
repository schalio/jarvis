# Configuration de Jarvis

# Audio
MICROPHONE_DEVICE = 1          # Index du micro (voir sounddevice.query_devices())
SAMPLE_RATE = 16000

# Speech-to-Text
WHISPER_MODEL = "medium"
WHISPER_DEVICE = "cpu"         # "cuda" si CUDA est correctement installé
WHISPER_COMPUTE_TYPE = "int8"

# Text-to-Speech
TTS_VOICE = "fr-FR-HenriNeural"

# LLM (Ollama)
OLLAMA_MODEL = "huihui_ai/qwen3-abliterated"
OLLAMA_TEMPERATURE = 0.5
OLLAMA_NUM_PREDICT = 600
OLLAMA_NUM_CTX = 4096

# Recherche web
SEARCH_MAX_RESULTS = 5

# Home Assistant
HA_URL = "http://localhost:8123"
HA_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJjZDJmMWM0MmY4NDk0NGFkODg5NzFhMTliNDYxMzUxYSIsImlhdCI6MTc5ODcwMDA2MiwiZXhwIjoyMTE0MDYwMDYyfQ.1KLtPinpV8r24MLFwSo4XQVjKaNyAXg7sei4bBcRUm8"  # À remplir avec le Long-Lived Access Token
