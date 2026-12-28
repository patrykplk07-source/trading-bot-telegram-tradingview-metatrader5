# Bot signaux or – version Mac (100 % gratuite)

**Telegram → bot.py (Python) → fichier → SignauxOr (robot dans MT5) → position**

## Ce que fait le bot
1. Signal « Sell Gold Now » / « Buy Gold Now » → **entrée immédiate au marché, 0,01 lot, sans SL**.
2. Le message est modifié avec SL et TP → le robot place le **SL** et le **TP sur TP1** (le 1er TP).
   Si TP1 est déjà atteint ou le SL déjà dépassé à ce moment-là → fermeture immédiate.
3. Pas de SL/TP au bout de **5 minutes** → fermeture.
4. Nouvelles modifications du message :
   - « close » / « close now » → fermeture
   - « SL to BE » / « breakeven » → SL au prix d'entrée (ignoré si c'est « BE after TP1 »)
   - nouveau SL ou nouveau TP1 → mis à jour
5. « Close now » ou « set BE » envoyés dans un **message séparé** (60 caractères maximum) → appliqués au dernier signal.
   « Close partials » ne ferme pas la position : 0,01 lot ne peut pas être fermé en partie.

Une phrase qui contient juste « buy » ou « sell » n'ouvre rien : la 1re ligne doit être un ordre net.

## Protections
- Compte réel refusé tant que `InpRequireDemo = true` (vérifié avant chaque ouverture).
- Ordre d'entrée vieux de plus de 60 secondes → ignoré.
- SL ou TP à plus de 5 % du prix → ignoré (faute de frappe).
- Il n'y a **pas** de limite au nombre de positions ouvertes en même temps.

## Installation (une seule fois)

### 1. MetaTrader 5 pour Mac
Télécharge MT5 pour Mac sur le site de MetaQuotes ou de ton broker et connecte-toi à ton **compte démo**.

### 2. Le robot SignauxOr
1. Dans MT5 : menu **Fichier → Ouvrir le dossier des données** → ouvre `MQL5/Experts` → copies-y `SignauxOr.mq5`.
2. Ouvre **MetaEditor** (icône dans MT5), ouvre `SignauxOr.mq5` et clique sur **Compiler**.
3. Dans MT5, ouvre un graphique **XAUUSD** (ou GOLD selon ton broker), puis glisse **SignauxOr** dessus depuis le Navigateur.
4. Dans la fenêtre qui s'ouvre : coche **Autoriser le trading algorithmique** et vérifie le symbole et le lot.
5. Active le bouton **Algo Trading** en haut de MT5 (il doit être vert).
6. Dans l'onglet **Experts** (en bas), le robot affiche « SignauxOr démarré » et le chemin du dossier Common Files.

### 3. Python et Telegram
```
pip3 install -r requirements.txt
```
- Va sur https://my.telegram.org → *API development tools* → crée une app → copie `config.example.py` sous le nom `config.py` et mets-y `api_id` et `api_hash`.
- Lance `python3 bot.py --lister-canaux` (numéro de téléphone + code Telegram la 1re fois) et mets l'ID du canal dans `CANAL`.
- Rends les lanceurs exécutables : `chmod +x *.command`

### 4. Ouverture automatique de MT5 avec le robot
Dans le dossier d'installation de MT5
(`~/Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/Program Files/MetaTrader 5/`) :
- copie `mt5/signauxor_start.example.ini` dans `config/` sous le nom `signauxor_start.ini`, et remplace `TON_LOGIN_DEMO` ;
- copie `mt5/SignauxOr.set` dans `MQL5/Presets/`.

### 5. Test d'un ordre en démo
`ouvrir_mt5_demo.command` ouvre MT5 avec le robot. Avec `DRY_RUN = False`, `tester_ordre_demo.command` ouvre ensuite
une vente de 0,01 lot, place SL et TP1, puis la ferme.

## Utilisation au quotidien
1. Double-clique sur **lancer_bot.command** : il redémarre MT5 sur le compte démo avec le robot, puis lance le bot.
   N'ouvre pas MT5 avec son icône : elle ne remet pas le robot.
2. Laisse le Mac branché, connecté à Internet et capot ouvert.
3. Pour arrêter : ferme la fenêtre du Terminal. Si une position est ouverte, laisse MT5 ouvert.

## Les 3 étapes
1. `DRY_RUN = True` dans config.py : le bot montre ce qu'il comprend, sans rien envoyer à MT5.
2. `DRY_RUN = False` + compte **démo** : vrais trades, mais en démo. 2 à 4 semaines de test.
3. Compte réel : connecte ton compte réel dans MT5 et mets **InpRequireDemo = false** dans les paramètres du robot.
   `lancer_bot.command` ouvre le compte démo : il faut donc aussi adapter le fichier de démarrage.

## Si le bot ne trouve pas le dossier MT5
Copie le chemin affiché par le robot dans l'onglet Experts, puis colle-le dans `DOSSIER_COMMON_FILES` (config.py).
Côté Mac, il ressemble à :
`~/Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/users/<nom>/AppData/Roaming/MetaQuotes/Terminal/Common/Files`

⚠️ Ne publie jamais `config.py` ni `session_telegram.session`. Le fichier de session donne un accès complet à ton compte Telegram .
