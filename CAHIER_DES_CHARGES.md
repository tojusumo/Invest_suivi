# Cahier des charges — Invest_suivi

## Objectif
Un site web personnel, hébergé gratuitement sur GitHub Pages, pour saisir ses investissements et suivre leur évolution au même endroit.

## Principes
- **Confidentialité** : les données sont enregistrées uniquement dans le navigateur (stockage local). Elles ne sont jamais envoyées dans le dépôt GitHub.
- **Sauvegarde** : boutons « Exporter » et « Importer » (fichier JSON) pour sauvegarder les données ou les déplacer vers un autre appareil.
- **Simplicité** : une seule page, sans installation ni serveur.

## Version 0

### 1. Tableau principal (page d'accueil)
Quatre indicateurs :
- Total investi (somme des montants payés)
- Valeur actuelle du portefeuille
- +/- du jour (en € et en %)
- +/- depuis la date d'investissement (en € et en %)

### 2. Boutons d'action
- **Ajouter un investissement**
- **Supprimer un investissement** (choix dans la liste des achats, avec confirmation)

### 3. Ajout d'un investissement
Catégories (v0.1) :
| Catégorie | Suggestions | Cours | Champs |
|---|---|---|---|
| Crypto | Bitcoin, Solana, Dogecoin + recherche de toute autre crypto | Automatique | date, quantité, montant payé |
| ETF | MSCI World Swap PEA EUR (Trade Republic) | Saisi à la main | date, quantité, montant payé |
| Actions | Anthropic | Saisi à la main | date, quantité, montant payé |
| PEE | Vinci | Saisi à la main | date, nombre de parts reçues, versement personnel, abondement employeur |
| Banque | Livret A, Livret Jeune Mozaïc | — | date, montant déposé ; intérêts saisis au 31 décembre de chaque année |
| Autre | — | Saisi à la main | date, quantité, montant payé |

Règles :
- On peut toujours taper un nouveau nom : la liste n'est qu'une suggestion.
- PEE : le montant investi correspond au versement personnel. L'abondement compte dans le gain.
- Banque : la valeur correspond aux dépôts plus les intérêts. Le gain correspond aux intérêts.

Affichage : thème sombre ; la liste est regroupée par catégorie, avec un sous-total pour chacune.

### 4. Liste des investissements
- Une ligne par actif (les achats successifs d'un même actif sont regroupés) : quantité, investi, valeur, +/- jour, +/- total.
- Un clic sur le nom de l'actif affiche sa **courbe** : valeur de la position et montant investi dans le temps, ainsi que la liste de ses achats.

### 5. Source des cours
- Actions et ETF cotés aux États-Unis (ex. Anthropic, symbole ANT, au Nasdaq) : cours automatique via l'API Twelve Data. Il faut une clé gratuite, saisie dans ⚙ Paramètres et gardée dans le navigateur, et un symbole boursier pour l'actif. Les cours en dollars sont convertis en euros.
- Les ETF européens (Euronext) ne sont pas couverts par la version gratuite de Twelve Data : leur prix reste saisi à la main.
- Crypto : API publique CoinGecko (gratuite, sans clé). L'historique est limité aux 365 derniers jours.
- Autres actifs : prix saisi à la main (bouton « Mettre à jour le prix » sur la fiche de l'actif). Chaque saisie ajoute un point à la courbe.

## Pistes pour les versions suivantes
- Cours automatiques pour les actions et ETF
- Répartition du portefeuille (camembert par catégorie ou par enveloppe)
- Enveloppes : PEA, compte-titres, assurance-vie
- Ventes et dividendes
- Synchronisation entre appareils

### 6. Synchronisation entre appareils (v0.3)
- Les données (et la clé API) sont chiffrées dans le navigateur (AES-256-GCM, clé tirée d'une phrase secrète) puis stockées dans un Gist GitHub privé du compte.
- Chaque appareil a besoin du même jeton GitHub (droit « gist » uniquement) et de la même phrase secrète, saisis une fois dans ⚙ Paramètres.
- Chaque modification est envoyée automatiquement. La dernière version est récupérée à l'ouverture du site et au retour sur l'onglet. En cas de conflit, la modification la plus récente l'emporte.

### 7. Cours automatiques de tous les actifs cotés (v0.4)
- Une tâche GitHub Actions (« Mise à jour des cours », `scripts/cours.py`) tourne toutes les heures en semaine.
- Elle lit les symboles dans le Gist chiffré, récupère le cours, la clôture de la veille et l'historique (Yahoo Finance : actions, ETF, toutes places), convertit en euros, chiffre le résultat avec la même phrase secrète et l'écrit dans le Gist (`invest_suivi_cours.json`).
- Secrets du dépôt : `GIST_TOKEN` (jeton « gist ») et `PHRASE` (phrase secrète). Aucun cours ni symbole n'est publié en clair.
- Symboles par défaut : Anthropic → `ANT`, MSCI World Swap PEA EUR → `WPEA.PA`.
- Restent manuels : les fonds d'épargne salariale (PEE) et les livrets, qui n'ont pas de cotation publique.
