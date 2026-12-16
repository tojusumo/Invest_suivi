"""Mise à jour automatique des cours pour Invest_suivi.

Exécuté par GitHub Actions (voir .github/workflows/cours.yml).
1. Lit le Gist privé qui contient les données chiffrées du site.
2. Déchiffre avec la phrase secrète pour connaître les symboles boursiers suivis.
3. Récupère le cours actuel, la clôture de la veille et l'historique (Yahoo Finance).
4. Convertit en euros, chiffre le résultat et l'écrit dans le même Gist
   (fichier invest_suivi_cours.json). Le fichier de données n'est jamais modifié.

Rien de lisible n'est publié : seul du contenu chiffré est écrit dans le Gist privé.
Secrets attendus : GIST_TOKEN (jeton GitHub, droit « gist ») et PHRASE (phrase secrète).
"""
import base64
import datetime as dt
import hashlib
import json
import os
import sys
import time

import requests
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

FICHIER_DONNEES = "invest_suivi.json"
FICHIER_COURS = "invest_suivi_cours.json"
ITERATIONS = 250_000
ENTETES_YAHOO = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}


# ---------- Chiffrement (identique à celui du site : PBKDF2-SHA256 + AES-256-GCM) ----------
def _cle(phrase, sel):
    return hashlib.pbkdf2_hmac("sha256", phrase.encode("utf-8"), sel, ITERATIONS, 32)


def dechiffrer(texte, phrase):
    e = json.loads(texte)
    sel, iv, donnees = (base64.b64decode(e[k]) for k in ("sel", "iv", "donnees"))
    clair = AESGCM(_cle(phrase, sel)).decrypt(iv, donnees, None)
    return json.loads(clair.decode("utf-8"))


def chiffrer(objet, phrase):
    sel, iv = os.urandom(16), os.urandom(12)
    c = AESGCM(_cle(phrase, sel)).encrypt(iv, json.dumps(objet, separators=(",", ":")).encode("utf-8"), None)
    b64 = lambda b: base64.b64encode(b).decode("ascii")
    return json.dumps({"v": 1, "sel": b64(sel), "iv": b64(iv), "donnees": b64(c)})


# ---------- GitHub ----------
def github(token, methode, chemin, **kw):
    r = requests.request(methode, "https://api.github.com" + chemin, timeout=30, headers={
        "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json"}, **kw)
    if r.status_code == 401:
        sys.exit("Jeton GitHub refusé : vérifiez le secret GIST_TOKEN.")
    r.raise_for_status()
    return r.json()


def trouver_gist(token):
    for page in range(1, 11):
        liste = github(token, "GET", f"/gists?per_page=100&page={page}")
        for g in liste:
            if FICHIER_DONNEES in (g.get("files") or {}):
                return g["id"]
        if len(liste) < 100:
            break
    sys.exit("Aucun Gist Invest_suivi trouvé : activez d'abord la synchronisation sur le site.")


def contenu_fichier(token, gist, nom):
    f = (gist.get("files") or {}).get(nom)
    if not f:
        return None
    if f.get("truncated"):
        r = requests.get(f["raw_url"], timeout=30, headers={"Authorization": "Bearer " + token})
        r.raise_for_status()
        return r.text
    return f["content"]


# ---------- Symboles à suivre ----------
def symboles_suivis(donnees):
    """Renvoie {symbole: date du premier achat} pour les actifs ayant un symbole."""
    achats = donnees.get("achats", [])
    symboles = donnees.get("symboles", {}) or {}
    resultat = {}
    for a in achats:
        actif = a.get("actif", {})
        if actif.get("categorie") == "crypto":
            continue
        cle = actif.get("categorie", "") + ":" + actif.get("nom", "").strip().lower()
        s = (symboles.get(cle) or "").strip().upper()
        if s:
            d = a.get("date", "")
            if s not in resultat or d < resultat[s]:
                resultat[s] = d
    return resultat


# ---------- Cours (Yahoo Finance) ----------
def serie_yahoo(symbole, debut):
    """Renvoie (meta, [(date ISO, clôture)]) depuis la date de début."""
    p1 = int(dt.datetime.combine(debut - dt.timedelta(days=10), dt.time()).replace(tzinfo=dt.timezone.utc).timestamp())
    p2 = int(time.time()) + 86400
    url = f"https://query2.finance.yahoo.com/v8/finance/chart/{requests.utils.quote(symbole)}"
    r = None
    for essai in range(3):
        r = requests.get(url, params={"period1": p1, "period2": p2, "interval": "1d"}, headers=ENTETES_YAHOO, timeout=30)
        if r.status_code != 429:
            break
        time.sleep(5 * (essai + 1))
    if r.status_code == 404:
        raise ValueError("symbole inconnu")
    r.raise_for_status()
    res = (r.json().get("chart") or {}).get("result")
    if not res:
        raise ValueError("aucune donnée")
    res = res[0]
    meta = res.get("meta", {})
    decalage = meta.get("gmtoffset", 0) or 0
    fermetures = ((res.get("indicators") or {}).get("quote") or [{}])[0].get("close") or []
    points = {}
    for t, c in zip(res.get("timestamp") or [], fermetures):
        if c is not None and c > 0:
            points[dt.datetime.fromtimestamp(t + decalage, dt.timezone.utc).date().isoformat()] = float(c)
    return meta, sorted(points.items())


def taux_a(serie, date):
    """Taux de change à une date (dernier taux connu à cette date)."""
    taux = None
    for d, v in serie:
        if d > date:
            break
        taux = v
    return taux if taux is not None else (serie[0][1] if serie else None)


def cours_symbole(symbole, debut, cache_change):
    meta, serie = serie_yahoo(symbole, debut)
    devise = (meta.get("currency") or "EUR")
    facteur = 1.0
    if devise == "GBp":           # cours en pence
        devise, facteur = "GBP", 0.01
    devise = devise.upper()
    prix = meta.get("regularMarketPrice")
    if prix is None and serie:
        prix = serie[-1][1]
    if prix is None:
        raise ValueError("cours vide")
    decalage = meta.get("gmtoffset", 0) or 0
    t = meta.get("regularMarketTime") or int(time.time())
    date_marche = dt.datetime.fromtimestamp(t + decalage, dt.timezone.utc).date().isoformat()
    veille = next((c for d, c in reversed(serie) if d < date_marche), None)

    if devise == "EUR":
        conv = lambda d: 1.0
        taux_actuel = 1.0
    else:
        if devise not in cache_change:
            meta_fx, serie_fx = serie_yahoo(f"{devise}EUR=X", debut)
            cache_change[devise] = (meta_fx.get("regularMarketPrice") or (serie_fx[-1][1] if serie_fx else None), serie_fx)
        taux_actuel, serie_fx = cache_change[devise]
        if not taux_actuel:
            raise ValueError(f"taux {devise}/EUR indisponible")
        conv = lambda d: taux_a(serie_fx, d) or taux_actuel

    historique = [[d, round(c * facteur * conv(d), 6)] for d, c in serie if d >= debut.isoformat()]
    return {
        "eur": round(prix * facteur * taux_actuel, 6),
        "veilleEur": round(veille * facteur * taux_actuel, 6) if veille else None,
        "devise": devise,
        "date": date_marche,
        "nom": meta.get("longName") or meta.get("shortName") or symbole,
        "historique": historique,
    }


def main():
    token, phrase = os.environ.get("GIST_TOKEN", "").strip(), os.environ.get("PHRASE", "")
    if not token or not phrase:
        sys.exit("Secrets manquants : ajoutez GIST_TOKEN et PHRASE dans Settings → Secrets and variables → Actions.")
    gist_id = trouver_gist(token)
    gist = github(token, "GET", f"/gists/{gist_id}")
    try:
        contenu = dechiffrer(contenu_fichier(token, gist, FICHIER_DONNEES), phrase)
    except Exception:
        sys.exit("Impossible de déchiffrer les données : vérifiez le secret PHRASE (même phrase que sur le site).")

    suivis = symboles_suivis(contenu.get("donnees", {}))
    print(f"{len(suivis)} symbole(s) à mettre à jour : {', '.join(sorted(suivis)) or 'aucun'}")
    cours, erreurs, cache_change = {}, {}, {}
    for s, d in sorted(suivis.items()):
        try:
            debut = dt.date.fromisoformat(d) if d else dt.date.today() - dt.timedelta(days=365)
            cours[s] = cours_symbole(s, debut, cache_change)
            print(f"  {s} : {cours[s]['eur']:.2f} €")
        except Exception as e:
            erreurs[s] = str(e)[:200]
            print(f"  {s} : ÉCHEC ({erreurs[s]})")
        time.sleep(1)

    resultat = {"majLe": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "cours": cours, "erreurs": erreurs}
    github(token, "PATCH", f"/gists/{gist_id}", json={"files": {FICHIER_COURS: {"content": chiffrer(resultat, phrase)}}})
    print("Cours chiffrés enregistrés dans le Gist.")
    if suivis and not cours:
        sys.exit("Aucun cours n'a pu être récupéré.")


if __name__ == "__main__":
    main()
