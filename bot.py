"""Bot Mac : lit le canal Telegram et transmet les ordres au robot MT5 (SignauxOr.mq5).

  python3 bot.py                    lance le bot
  python3 bot.py --lister-canaux    affiche tes canaux et leurs ID
  python3 bot.py --test "texte"     montre comment un message est compris
"""
import argparse
import asyncio
import glob
import json
import logging
import os
import time
from datetime import datetime, timezone

import config
from parser_signal import analyser, coherent

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("bot.log", encoding="utf-8")],
)
log = logging.getLogger("bot")
ETAT_FICHIER = "etat_signaux.json"


# ---------- Dossier partagé avec MT5 ----------
def dossier_commandes() -> str:
    base = config.DOSSIER_COMMON_FILES
    if not base:
        motif = os.path.expanduser(
            "~/Library/Application Support/*etatrader*/drive_c/users/*/AppData/Roaming/MetaQuotes/Terminal/Common/Files"
        )
        trouves = glob.glob(motif)
        if not trouves:
            raise SystemExit(
                "Dossier 'Common/Files' de MT5 introuvable. Lance le robot dans MT5 : il affiche son chemin "
                "dans l'onglet Experts. Copie-le dans DOSSIER_COMMON_FILES (config.py)."
            )
        base = trouves[0]
    d = os.path.join(base, "signaux_or")
    os.makedirs(d, exist_ok=True)
    return d


_compteur = 0


def envoyer(dossier: str, commande: str):
    global _compteur
    _compteur += 1
    if config.DRY_RUN:
        log.info("   [DRY_RUN] commande non envoyée : %s", commande)
        return
    nom = f"cmd_{time.time_ns()}_{_compteur:04d}"
    tmp = os.path.join(dossier, nom + ".tmp")
    with open(tmp, "w", encoding="ascii") as f:
        f.write(commande)
    os.replace(tmp, os.path.join(dossier, nom + ".txt"))  # écriture atomique
    log.info("   ➜ envoyé à MT5 : %s", commande)


def charger_etat() -> dict:
    try:
        with open(ETAT_FICHIER, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def sauver_etat(etat: dict):
    # on garde les 200 derniers signaux
    garde = dict(sorted(etat.items(), key=lambda kv: int(kv[0]))[-200:])
    with open(ETAT_FICHIER, "w", encoding="utf-8") as f:
        json.dump(garde, f)


def p(x):
    return f"{x:.2f}" if x is not None else "0"


# ---------- Bot ----------
async def run():
    from telethon import TelegramClient, events

    dossier = None if config.DRY_RUN else dossier_commandes()
    if config.DRY_RUN:
        log.info("Mode DRY_RUN : aucune commande ne sera envoyée à MT5.")
    else:
        log.info("Commandes déposées dans : %s", dossier)
    etat = charger_etat()

    client = TelegramClient(config.SESSION, config.API_ID, config.API_HASH)
    await client.start()  # 1er lancement : numéro de téléphone + code Telegram
    canal = await client.get_entity(config.CANAL)
    log.info("En écoute sur : %s", getattr(canal, "title", canal))

    def consigne(a, longueur, age):
        """Consigne envoyée dans un message séparé : s'applique au dernier signal seulement."""
        if not etat or age > config.AGE_MAX_MESSAGE_S or longueur > 60:
            return
        mid = max(etat, key=int)
        st = etat[mid]
        if st["close"]:
            return
        if a.close_seul:
            st["close"] = True
            envoyer(dossier, f"CLOSE;{mid}")
        elif a.be and not st["be"]:
            st["be"] = True
            envoyer(dossier, f"BE;{mid}")
        sauver_etat(etat)

    @client.on(events.NewMessage(chats=canal))
    async def nouveau(event):
        texte = event.raw_text or ""
        age = (datetime.now(timezone.utc) - event.date).total_seconds()
        a = analyser(texte)
        apercu = texte.replace("\n", " | ")[:100]
        if not a.signal:
            log.info("Pas un signal : %s", apercu)
            consigne(a, len(texte), age)
            return
        if age > config.AGE_MAX_MESSAGE_S:
            log.info("Signal trop ancien (%ds), ignoré : %s", age, apercu)
            return
        if not coherent(a.direction, a.sl, a.tp1):
            a.sl = a.tp1 = None  # on entre quand même, SL/TP attendus dans une modification
        mid = str(event.id)
        log.info("📩 SIGNAL #%s %s | SL %s | TP1 %s | %s", mid, a.direction, p(a.sl), p(a.tp1), apercu)
        etat[mid] = {"dir": a.direction, "sl": a.sl, "tp1": a.tp1, "close": False, "be": False}
        sauver_etat(etat)
        envoyer(dossier, f"OPEN;{mid};{a.direction};{p(a.sl)};{p(a.tp1)}")

    @client.on(events.MessageEdited(chats=canal))
    async def modifie(event):
        mid = str(event.id)
        st = etat.get(mid)
        texte = event.raw_text or ""
        if not st:
            log.info("Modification d'un message inconnu #%s, ignorée.", mid)
            return
        a = analyser(texte)
        log.info("✏️  MODIF #%s : %s", mid, texte.replace("\n", " | ")[:100])

        if a.close and not st["close"]:
            st["close"] = True
            envoyer(dossier, f"CLOSE;{mid}")
        else:
            if a.be and not st["be"]:
                st["be"] = True
                envoyer(dossier, f"BE;{mid}")
            sl = a.sl if a.sl is not None else st["sl"]
            tp1 = a.tp1 if a.tp1 is not None else st["tp1"]
            if (sl, tp1) != (st["sl"], st["tp1"]):
                if coherent(st["dir"], sl, tp1):
                    st["sl"], st["tp1"] = sl, tp1
                    envoyer(dossier, f"SLTP;{mid};{p(sl)};{p(tp1)}")
                else:
                    log.warning("   SL %s / TP1 %s incohérents avec %s, ignorés.", p(sl), p(tp1), st["dir"])
        sauver_etat(etat)

    await client.run_until_disconnected()


async def lister_canaux():
    from telethon import TelegramClient
    async with TelegramClient(config.SESSION, config.API_ID, config.API_HASH) as client:
        async for d in client.iter_dialogs():
            if d.is_channel:
                print(f"{d.id:>16}  {d.name}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lister-canaux", action="store_true")
    ap.add_argument("--test", metavar="MESSAGE")
    a = ap.parse_args()
    if a.test is not None:
        print(analyser(a.test))
    elif a.lister_canaux:
        asyncio.run(lister_canaux())
    else:
        asyncio.run(run())


if __name__ == "__main__":
    main()
