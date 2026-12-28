#!/bin/bash
# Ouvre MetaTrader 5 sur le compte DÉMO avec le robot SignauxOr sur le graphique de l'or.
export USER=user LOGNAME=user WINEDEBUG=-all
export WINEPREFIX="$HOME/Library/Application Support/net.metaquotes.wine.metatrader5"
WINE="/Applications/MetaTrader 5.app/Contents/SharedSupport/wine/bin/wine"
echo "Ouverture de MT5 (compte démo)... environ 1 minute."
"$WINE" taskkill /IM terminal64.exe >/dev/null 2>&1
sleep 12
nohup "$WINE" 'C:\Program Files\MetaTrader 5\terminal64.exe' '/config:C:\Program Files\MetaTrader 5\config\signauxor_start.ini' >/dev/null 2>&1 &
disown
sleep 45
