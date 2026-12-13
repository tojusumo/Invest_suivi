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
Champs :
- Catégorie : *Crypto* (cours automatique) ou *Autre* (action, ETF, fonds, PEA… prix mis à jour à la main)
- Actif : recherche par nom pour une crypto (ex. « Solana »), nom libre sinon
- Date d'achat
- Quantité
- Montant payé (€)

### 4. Liste des investissements
- Une ligne par actif (les achats successifs d'un même actif sont regroupés) : quantité, investi, valeur, +/- jour, +/- total.
- Un clic sur le nom de l'actif affiche sa **courbe** : valeur de la position et montant investi dans le temps, ainsi que la liste de ses achats.

### 5. Source des cours
- Crypto : API publique CoinGecko (gratuite, sans clé). L'historique est limité aux 365 derniers jours.
- Autres actifs : prix saisi à la main (bouton « Mettre à jour le prix » sur la fiche de l'actif). Chaque saisie ajoute un point à la courbe.

## Pistes pour les versions suivantes
- Cours automatiques pour les actions et ETF
- Répartition du portefeuille (camembert par catégorie ou par enveloppe)
- Enveloppes : PEA, compte-titres, assurance-vie
- Ventes et dividendes
- Synchronisation entre appareils
