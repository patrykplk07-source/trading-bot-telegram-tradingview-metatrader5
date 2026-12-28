#!/bin/bash
cd "$(dirname "$0")"
./ouvrir_mt5_demo.command
echo "Bot signaux or – ferme cette fenêtre (ou Ctrl+C) pour l'arrêter."
caffeinate -i python3 bot.py
