# ===== CONFIGURATION DU BOT (partie Telegram) – à remplir =====
# Copie ce fichier sous le nom config.py, puis remplis-le. config.py n'est jamais envoyé sur GitHub.
# Les réglages de trading (lot, symbole, délai de 5 min...) se font dans MT5,
# dans les paramètres du robot SignauxOr.

# --- Telegram (https://my.telegram.org > API development tools) ---
API_ID = 0                          # ton api_id (un nombre)
API_HASH = "ton_api_hash"
CANAL = "nom_du_canal"              # @username du canal ou son ID numérique (voir --lister-canaux)
SESSION = "session_telegram"        # fichier créé au 1er lancement – NE LE PARTAGE JAMAIS

# --- Lien avec MT5 ---
DOSSIER_COMMON_FILES = ""           # vide = détection automatique. Sinon colle le chemin affiché par le robot.

# --- Sécurité ---
DRY_RUN = True                      # True = affiche seulement, n'envoie rien à MT5. Mettre False ensuite.
AGE_MAX_MESSAGE_S = 60              # ignore les signaux plus vieux que ça
