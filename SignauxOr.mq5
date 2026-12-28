//+------------------------------------------------------------------+
//| SignauxOr.mq5 – exécute les signaux envoyés par bot.py           |
//| Commandes lues dans  Common/Files/signaux_or/cmd_*.txt :         |
//|   OPEN;id;BUY|SELL;sl;tp   SLTP;id;sl;tp   BE;id   CLOSE;id       |
//+------------------------------------------------------------------+
#property copyright "Bot signaux or"
#property version   "1.10"
#include <Trade\Trade.mqh>

input string InpSymbol      = "XAUUSD";        // Symbole de l'or chez ton broker
input double InpLot         = 0.01;            // Lot fixe
input int    InpTimeoutMin  = 5;               // Fermer si pas de SL/TP au bout de X minutes
input bool   InpRequireDemo = true;            // Refuser de trader sur un compte réel
input int    InpSlippage    = 50;              // Glissement max (points)
input ulong  InpMagicBase   = 770000000000;    // Base des numéros magiques du robot

#define AGE_MAX_OUVERTURE 60   // secondes : un ordre d'entrée plus vieux est jeté
#define ECART_MAX_PRIX 0.05     // SL/TP à plus de 5 % du prix = faute de frappe

CTrade trade;
string DOSSIER = "signaux_or";

//+------------------------------------------------------------------+
int OnInit()
{
   bool demo = AccountInfoInteger(ACCOUNT_TRADE_MODE) == ACCOUNT_TRADE_MODE_DEMO;
   if(InpRequireDemo && !demo)
   {
      Alert("SignauxOr : compte RÉEL détecté et InpRequireDemo = true. Robot arrêté.");
      return INIT_FAILED;
   }
   if(!SymbolSelect(InpSymbol, true))
   {
      Alert("SignauxOr : symbole ", InpSymbol, " introuvable (essaie GOLD, XAUUSDm...)");
      return INIT_FAILED;
   }
   trade.SetDeviationInPoints(InpSlippage);
   trade.SetTypeFillingBySymbol(InpSymbol);
   FolderCreate(DOSSIER, FILE_COMMON);
   EventSetMillisecondTimer(250);
   Print("SignauxOr démarré sur ", InpSymbol, " – compte ", (demo ? "DÉMO" : "RÉEL"),
         " – lot ", DoubleToString(InpLot, 2));
   Print("Dossier Common Files : ", TerminalInfoString(TERMINAL_COMMONDATA_PATH), "\\Files");
   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason) { EventKillTimer(); }

void OnTimer()
{
   LireCommandes();
   VerifierDelais();
}

//+------------------------------------------------------------------+
// Vérifié avant CHAQUE ouverture, pas seulement au démarrage
bool CompteAutorise()
{
   if(!TerminalInfoInteger(TERMINAL_CONNECTED)) { Print("Ouverture refusée : MT5 non connecté."); return false; }
   if(InpRequireDemo && AccountInfoInteger(ACCOUNT_TRADE_MODE) != ACCOUNT_TRADE_MODE_DEMO)
   {
      Alert("SignauxOr : compte RÉEL, ouverture refusée.");
      return false;
   }
   return true;
}

void LireCommandes()
{
   string noms[];
   string nom;
   long h = FileFindFirst(DOSSIER + "\\cmd_*.txt", nom, FILE_COMMON);
   if(h == INVALID_HANDLE) return;
   do { int n = ArraySize(noms); ArrayResize(noms, n + 1); noms[n] = nom; }
   while(FileFindNext(h, nom));
   FileFindClose(h);

   // tri par ordre d'arrivée (le nom commence par l'horodatage)
   for(int i = 1; i < ArraySize(noms); i++)
   {
      string k = noms[i]; int j = i - 1;
      while(j >= 0 && StringCompare(noms[j], k) > 0) { noms[j + 1] = noms[j]; j--; }
      noms[j + 1] = k;
   }

   for(int i = 0; i < ArraySize(noms); i++)
   {
      string chemin = DOSSIER + "\\" + noms[i];
      int f = FileOpen(chemin, FILE_READ | FILE_TXT | FILE_ANSI | FILE_COMMON);
      if(f == INVALID_HANDLE) continue;
      string ligne = FileReadString(f);
      FileClose(f);
      FileDelete(chemin, FILE_COMMON);
      // nom = cmd_<horodatage en nanosecondes>_<n>.txt : les 10 premiers chiffres sont les secondes
      long age = (long)TimeGMT() - StringToInteger(StringSubstr(noms[i], 4, 10));
      if(StringFind(ligne, "OPEN") == 0 && age > AGE_MAX_OUVERTURE)
      {
         Print("Signal trop ancien (", age, " s), ignoré : ", ligne);
         continue;
      }
      Executer(ligne);
   }
}

//+------------------------------------------------------------------+
void Executer(string ligne)
{
   string p[];
   int n = StringSplit(ligne, ';', p);
   if(n < 2) { Print("Commande illisible : ", ligne); return; }
   string cmd = p[0];
   ulong magic = InpMagicBase + (ulong)StringToInteger(p[1]);
   Print("Commande reçue : ", ligne);

   if(cmd == "OPEN" && n >= 5)       Ouvrir(magic, p[2], StringToDouble(p[3]), StringToDouble(p[4]), p[1]);
   else if(cmd == "SLTP" && n >= 4)  AppliquerSLTP(magic, StringToDouble(p[2]), StringToDouble(p[3]), true);
   else if(cmd == "BE")              Breakeven(magic);
   else if(cmd == "CLOSE")           Fermer(magic, "consigne close du canal");
   else Print("Commande inconnue : ", ligne);
}

//+------------------------------------------------------------------+
ulong TrouverPosition(ulong magic)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(t > 0 && PositionGetInteger(POSITION_MAGIC) == (long)magic
         && PositionGetString(POSITION_SYMBOL) == InpSymbol)
         return t;
   }
   return 0;
}

double LotNormalise()
{
   double step = SymbolInfoDouble(InpSymbol, SYMBOL_VOLUME_STEP);
   double vmin = SymbolInfoDouble(InpSymbol, SYMBOL_VOLUME_MIN);
   double vmax = SymbolInfoDouble(InpSymbol, SYMBOL_VOLUME_MAX);
   double v = MathRound(InpLot / step) * step;
   return MathMax(vmin, MathMin(vmax, v));
}

void Ouvrir(ulong magic, string sens, double sl, double tp, string id)
{
   if(TrouverPosition(magic) > 0) { Print("Signal #", id, " déjà ouvert, ignoré."); return; }
   if(!CompteAutorise()) return;
   trade.SetExpertMagicNumber(magic);
   bool ok = (sens == "BUY") ? trade.Buy(LotNormalise(), InpSymbol, 0, 0, 0, "tg " + id)
                             : trade.Sell(LotNormalise(), InpSymbol, 0, 0, 0, "tg " + id);
   if(!ok || (trade.ResultRetcode() != TRADE_RETCODE_DONE && trade.ResultRetcode() != TRADE_RETCODE_PLACED))
   {
      Print("❌ Ouverture refusée #", id, " : ", trade.ResultRetcode(), " ", trade.ResultRetcodeDescription());
      return;
   }
   Print("✅ ", sens, " ", DoubleToString(LotNormalise(), 2), " ", InpSymbol, " @ ",
         DoubleToString(trade.ResultPrice(), _Digits), " (signal #", id, ")");
   if(sl > 0 || tp > 0) AppliquerSLTP(magic, sl, tp, true);
}

// fermerSiDepasse = true : si TP1 est déjà atteint ou SL déjà dépassé, on ferme tout de suite
bool AppliquerSLTP(ulong magic, double sl, double tp, bool fermerSiDepasse)
{
   ulong t = TrouverPosition(magic);
   if(t == 0) { Print("Aucune position pour cette commande (déjà fermée ?)."); return false; }
   PositionSelectByTicket(t);
   bool buy = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY;
   if(sl <= 0) sl = PositionGetDouble(POSITION_SL);
   if(tp <= 0) tp = PositionGetDouble(POSITION_TP);
   int digits = (int)SymbolInfoInteger(InpSymbol, SYMBOL_DIGITS);
   sl = NormalizeDouble(sl, digits);
   tp = NormalizeDouble(tp, digits);

   double prix = buy ? SymbolInfoDouble(InpSymbol, SYMBOL_BID) : SymbolInfoDouble(InpSymbol, SYMBOL_ASK);
   if(prix <= 0) { Print("Pas de prix disponible, SL/TP non modifiés."); return false; }
   if((sl > 0 && MathAbs(sl / prix - 1) > ECART_MAX_PRIX) || (tp > 0 && MathAbs(tp / prix - 1) > ECART_MAX_PRIX))
   {
      Print("SL ", DoubleToString(sl, digits), " / TP ", DoubleToString(tp, digits), " aberrant, ignoré.");
      return false;
   }
   bool tpAtteint = tp > 0 && (buy ? prix >= tp : prix <= tp);
   bool slDepasse = sl > 0 && (buy ? prix <= sl : prix >= sl);
   if(tpAtteint || slDepasse)
   {
      if(fermerSiDepasse) { Fermer(magic, tpAtteint ? "TP1 déjà atteint" : "SL déjà dépassé"); return true; }
      Print("SL/TP impossible à placer (prix ", DoubleToString(prix, digits), "), on garde l'ancien.");
      return false;
   }
   if(!trade.PositionModify(t, sl, tp))
   {
      Print("❌ Modification refusée : ", trade.ResultRetcode(), " ", trade.ResultRetcodeDescription());
      return false;
   }
   Print("🎯 SL ", DoubleToString(sl, digits), " | TP1 ", DoubleToString(tp, digits));
   return true;
}

void Breakeven(ulong magic)
{
   ulong t = TrouverPosition(magic);
   if(t == 0) { Print("BE : aucune position (déjà fermée ?)."); return; }
   PositionSelectByTicket(t);
   double entree = PositionGetDouble(POSITION_PRICE_OPEN);
   double tp = PositionGetDouble(POSITION_TP);
   Print("Breakeven demandé : SL -> ", DoubleToString(entree, _Digits));
   AppliquerSLTP(magic, entree, tp, false);
}

void Fermer(ulong magic, string raison)
{
   ulong t = TrouverPosition(magic);
   if(t == 0) { Print("Close : aucune position (déjà fermée ?)."); return; }
   if(trade.PositionClose(t))
      Print("🔒 Position fermée (", raison, ") @ ", DoubleToString(trade.ResultPrice(), _Digits));
   else
      Print("❌ Fermeture refusée : ", trade.ResultRetcode(), " ", trade.ResultRetcodeDescription());
}

//+------------------------------------------------------------------+
void VerifierDelais()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      ulong magic = (ulong)PositionGetInteger(POSITION_MAGIC);
      if(magic < InpMagicBase || PositionGetString(POSITION_SYMBOL) != InpSymbol) continue;
      if(PositionGetDouble(POSITION_SL) > 0 || PositionGetDouble(POSITION_TP) > 0) continue;
      datetime ouverture = (datetime)PositionGetInteger(POSITION_TIME);
      if(TimeTradeServer() - ouverture >= InpTimeoutMin * 60)
         Fermer(magic, "pas de SL/TP reçu après " + IntegerToString(InpTimeoutMin) + " min");
   }
}
