---
source: "produits_exemple.csv"
score_ai_ready: 100
colonnes:
  - nom: "sku"
    sens: "Identifiant unique interne du produit chez le vendeur."
    type: "code"
    unite: ""
    valeurs_possibles: []
    synonymes: ["référence interne", "référence produit"]
    liens: []
    confiance: confirme_humain
  - nom: "ref_fournisseur"
    sens: "Identifiant unique du produit chez le fournisseur."
    type: "code"
    unite: ""
    valeurs_possibles: []
    synonymes: ["référence fournisseur", "référence externe"]
    liens: []
    confiance: confirme_humain
  - nom: "libelle"
    sens: "Description du produit en langage humain."
    type: "texte"
    unite: ""
    valeurs_possibles: []
    synonymes: ["nom produit", "description"]
    liens:
      - type: appartient_a
        vers: "marque"
        confiance: confirme_humain
    confiance: confirme_humain
  - nom: "cat_id"
    sens: "Identifiant numérique associé à une catégorie de produit, avec correspondance possible vers un libellé descriptif."
    type: "code"
    unite: ""
    valeurs_possibles: ["12", "47"]
    synonymes: ["ID catégorie", "référence catégorie"]
    liens: []
    confiance: confirme_humain
  - nom: "marque"
    sens: "Nom de la marque associée au produit."
    type: "texte"
    unite: ""
    valeurs_possibles: []
    synonymes: ["fabricant", "enseigne"]
    liens: []
    confiance: confirme_humain
  - nom: "px_ht"
    sens: "Prix de vente du produit avant application de la TVA, calculé pour correspondre au taux de TVA indiqué."
    type: "nombre"
    unite: "€ (hors TVA)"
    valeurs_possibles: []
    synonymes: ["prix HT", "prix de vente hors taxes"]
    liens: []
    confiance: confirme_humain
  - nom: "px_ttc"
    sens: "Prix de vente du produit après application de la TVA, calculé à partir du taux indiqué et cohérent avec le prix HT."
    type: "nombre"
    unite: "€ (toutes taxes comprises)"
    valeurs_possibles: []
    synonymes: ["prix TTC", "prix de vente toutes taxes comprises"]
    liens:
      - type: calcule_a_partir_de
        vers: "px_ht"
        confiance: prouve_calcul
      - type: calcule_a_partir_de
        vers: "tva"
        confiance: prouve_calcul
    confiance: confirme_humain
  - nom: "tva"
    sens: "Taux de TVA applicable au produit, utilisé pour calculer le prix TTC à partir du prix HT."
    type: "nombre"
    unite: "%"
    valeurs_possibles: []
    synonymes: ["taux TVA", "taux de taxe sur la valeur ajoutée"]
    liens: []
    confiance: confirme_humain
  - nom: "cout_achat"
    sens: "Coût d'achat du produit auprès du fournisseur, hors taxes."
    type: "nombre"
    unite: "€ HT"
    valeurs_possibles: []
    synonymes: ["prix d'achat", "coût unitaire"]
    liens: []
    confiance: confirme_humain
  - nom: "poids"
    sens: "Poids du produit, exprimé en grammes (g) ou kilogrammes (kg) selon la taille."
    type: "nombre"
    unite: "g ou kg (grammes ou kilogrammes)"
    valeurs_possibles: []
    synonymes: ["poids net", "poids unitaire"]
    liens: []
    confiance: confirme_humain
  - nom: "dim_lxlxh"
    sens: "Dimensions du produit sous forme longueur × largeur × hauteur."
    type: "texte"
    unite: "généralement en centimètres (cm), mais peut être indiqué dans d'autres unités (ex. mètres)"
    valeurs_possibles: []
    synonymes: ["dimensions", "format"]
    liens: []
    confiance: confirme_humain
  - nom: "stock_dispo"
    sens: "Quantité de produits disponibles en stock."
    type: "nombre"
    unite: "unité"
    valeurs_possibles: []
    synonymes: ["stock", "quantité disponible"]
    liens: []
    confiance: confirme_humain
  - nom: "statut"
    sens: "Code représentant l'état actuel du produit dans son cycle de vie (ex. 'A' pour Actif, 'R' pour Retiré, etc.)."
    type: "code"
    unite: "Code alphanumérique (ex. 'A', 'R')"
    valeurs_possibles: ["A", "R"]
    synonymes: ["état", "statut produit"]
    liens: []
    confiance: confirme_humain
  - nom: "ean"
    sens: "Identifiant international unique du produit (code-barres)."
    type: "texte"
    unite: ""
    valeurs_possibles: []
    synonymes: ["code-barres", "GTIN"]
    liens: []
    confiance: confirme_humain
  - nom: "date_maj"
    sens: "Date de la dernière mise à jour des informations du produit."
    type: "date"
    unite: "YYYY-MM-DD"
    valeurs_possibles: []
    synonymes: ["date de modification", "dernière mise à jour"]
    liens: []
    confiance: confirme_humain
  - nom: "ca_12m"
    sens: "Chiffre d'affaires généré par le produit sur les 12 derniers mois, **hors taxes**, en milliers d'euros."
    type: "nombre"
    unite: "k€ HT"
    valeurs_possibles: []
    synonymes: ["CA 12 mois", "chiffre d'affaires mensuel"]
    liens: []
    confiance: confirme_humain
---

## Nuances
- Les unités de poids semblent mélangées (grammes pour les vêtements, kilogrammes pour le livre). Vérifier.
- Les codes de statut ('A', 'R') n'ont pas de légende pour expliquer leur signification.
- Les valeurs de 'ca_12m' sont en milliers d'euros, mais il faut confirmer si elles sont HT ou TTC.
- Les dimensions sont données sous forme de texte (ex. '30x25x2'), il faudrait vérifier si les unités sont cohérentes (cm).
- Les prix TTC et HT sont fournis, mais il faudrait vérifier si les valeurs de TVA correspondent bien aux calculs (ex. 19.90 / 16.58 ≈ 1.20, soit 20%).

## Confirmé par un humain
- Les prix TTC et HT sont-ils cohérents avec les taux de TVA indiqués ? → Oui, cohérents _(colonnes : px_ht, px_ttc, tva)_
- Les codes de statut 'A' et 'R' correspondent-ils à des statuts comme 'Actif' et 'Retiré' ? → Actif / Retiré _(colonnes : statut)_
- Les unités de poids sont-elles bien en grammes pour tous les produits, ou certains sont-ils en kilogrammes ? → Toutes en grammes _(colonnes : poids)_
- Les valeurs de 'ca_12m' sont-elles en milliers d'euros HT ou TTC ? → HT _(colonnes : ca_12m)_
- Les dimensions 'dim_lxlxh' sont-elles toujours en centimètres ? → Non, autre unité (ex. mètres) _(colonnes : dim_lxlxh)_
- La colonne 'cat_id' a-t-elle une légende ou une correspondance avec des libellés de catégories ? → Oui, correspondance disponible _(colonnes : cat_id)_

---
_Fait avec [GlowUpData](https://github.com/Ya-ahah/glowupdata), gratuit et open source._
