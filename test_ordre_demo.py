"""Test complet sur le compte DÉMO : ouvre une vente de 0,01 lot, la gère, puis la ferme.

À lancer par Patryk (double-clic sur tester_ordre_demo.command).
Le robot SignauxOr refuse l'ordre si le compte connecté est réel.
"""
import glob
import os
import re
import sys
import time

import bot
import config

DOSSIER = bot.dossier_commandes()
PREFIXE = DOSSIER.split("/drive_c/")[0] + "/drive_c/"
ATTENTE_MAX = 90  # MT5 écrit son journal avec un peu de retard
ID = int(time.time())
_n = 0


def journal() -> str:
    fichiers = sorted(glob.glob(PREFIXE + "Program Files/MetaTrader 5/MQL5/Logs/2*.log"))
    if not fichiers:
        return ""
    with open(fichiers[-1], "rb") as f:
        return f.read().decode("utf-16", errors="ignore")


def envoyer(texte: str, attendu: str, age: int = 0):
    """Envoie une commande et attend la réponse du robot dans son journal."""
    global _n
    _n += 1
    avant = len(journal())
    nom = os.path.join(DOSSIER, f"cmd_{time.time_ns() - age * 10**9}_{_n:04d}")
    with open(nom + ".tmp", "w", encoding="ascii") as f:
        f.write(texte)
    os.replace(nom + ".tmp", nom + ".txt")
    fin = time.time() + ATTENTE_MAX
    while time.time() < fin:
        time.sleep(1)
        m = re.search(attendu, journal()[avant:])
        if m:
            return m
    return None


def etape(nom: str, m) -> bool:
    print(("  ✅ " if m else "  ❌ ") + nom + (f"  ({m.group(0)})" if m else "  (pas de réponse attendue)"), flush=True)
    return bool(m)


def main() -> int:
    if config.DRY_RUN:
        print("DRY_RUN est activé dans config.py : test impossible.")
        return 1
    print("Test d'un trade de 0,01 lot sur le compte DÉMO. MT5 doit être ouvert. 1 à 5 minutes...\n", flush=True)
    ok = etape("Vieux signal refusé", envoyer(f"OPEN;{ID + 1};SELL;0;0", r"Signal trop ancien[^\r\n]*?ignoré", age=600))
    m = envoyer(f"OPEN;{ID};SELL;0;0", rf"✅ SELL [^\r\n]*? @ ([\d.]+) \(signal #{ID}\)")
    if not etape("Vente ouverte", m):
        envoyer(f"CLOSE;{ID}", r"Position fermée|Close : aucune position")
        print("\nTest arrêté. Regarde l'onglet Trade de MT5 : il ne doit rester aucune position.")
        return 1
    prix = float(m.group(1))
    if prix > 0:
        ok &= etape("SL aberrant ignoré", envoyer(f"SLTP;{ID};{prix / 10:.2f};0", r"aberrant, ignoré"))
        ok &= etape("SL et TP1 placés", envoyer(f"SLTP;{ID};{prix + 15:.2f};{prix - 15:.2f}", r"SL [\d.]+ \| TP1 [\d.]+"))
    else:
        ok = etape("Prix d'ouverture lisible", None)
    ferme = etape("Position fermée", envoyer(f"CLOSE;{ID}", r"Position fermée[^\r\n]*"))
    print("\n" + ("🎉 TOUT FONCTIONNE" if ok and ferme else "⚠️ Au moins une étape a échoué : envoie une capture à Claude."))
    if not ferme:
        print("Vérifie l'onglet Trade de MT5 et ferme la position à la main si elle est encore là.")
    return 0 if ok and ferme else 1


if __name__ == "__main__":
    sys.exit(main())
