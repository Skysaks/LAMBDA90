"""Le registre du matin ne doit plus jamais rester vide en silence. Lancer : python tests/test_daily_picks.py"""
import json, subprocess, sys, tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
ICI = Path(__file__).resolve().parent.parent
MATCHS = [("Arsenal", "Chelsea", 1.8, 3.8, 4.4), ("Everton", "Fulham", 2.6, 3.2, 2.9)]

def cote(key, h, a, o, quand):
    return {"key": key, "title": key, "last_update": quand, "markets": [
        {"key": "h2h", "outcomes": [{"name": h, "price": o[0]}, {"name": a, "price": o[2]}, {"name": "Draw", "price": o[1]}]},
        {"key": "totals", "outcomes": [{"name": "Over", "price": 1.9, "point": 2.5}, {"name": "Under", "price": 1.95, "point": 2.5}]}]}

def lancer(books, registre=None):
    with tempfile.TemporaryDirectory() as d:
        R = Path(d); (R/"out").mkdir(); (R/"data").mkdir()
        k = datetime.now(timezone.utc) + timedelta(hours=3); iso = k.strftime("%Y-%m-%dT%H:%M:00Z")
        json.dump({"fixtures": [dict(league="en.1", date=k.date().isoformat(), home=h, away=a, lam=1.5, mu=1.1, rho=-.05, ens=[.5, .26, .24], band=[[.4, .5]] * 3) for h, a, *_ in MATCHS]}, open(R/"out/engine3_out.json", "w"))
        json.dump({"ts": 0, "events": [dict(sport_key="soccer_epl", commence_time=iso, home_team=h, away_team=a, bookmakers=[cote(b, h, a, o, iso) for b in books]) for h, a, *o in MATCHS]}, open(R/"out/feed_odds.json", "w"))
        if registre: json.dump(registre, open(R/"data/daily_picks.json", "w"))
        txt = subprocess.run([sys.executable, str(ICI/"pipeline/daily_picks.py"), str(R)], capture_output=True, text=True, check=True).stdout
        return json.load(open(R/"data/daily_picks.json")), txt

def dernier(L): return L[max(L)]

L, _ = lancer(["pinnacle", "bet365"]); assert [t["ref"] for t in dernier(L)["top"]] == ["Pinnacle"] * 2
L, _ = lancer(["bet365", "market_avg"]); D = dernier(L)
assert [t["ref"] for t in D["top"]] == ["Bet365"] * 2, "sans Pinnacle, Bet365 prend le relais"
assert all(0 < t["p"] < 1 and t["ev"] < 0 for t in D["top"]), "une cote comparée à elle-même sans marge est toujours sous le prix juste"
assert any(D["cats"].values()), "les paris par marché sont publiés aussi"
L, txt = lancer([]); assert not dernier(L)["top"]
if datetime.now(timezone.utc).hour < 20: assert "::warning::" in txt, "un jour de match sans pick est signalé"
vieux = {"2025-01-04": {"top": [{"key": "x", "kick": "2025-01-04T15:00:00Z", "home": "A", "away": "B", "league": "en.1", "sel": "H", "p": .6, "o": 1.5, "hg": 1, "ag": 0, "won": True}]}}
vieux |= {(datetime(2026, 1, 1) + timedelta(days=i)).date().isoformat(): {"top": []} for i in range(120)}
L, _ = lancer(["bet365"], vieux); assert "2025-01-04" in L and "2026-01-01" not in L, "un résultat réglé n'est jamais effacé"
print("registre du matin : 4 scénarios vérifiés")
