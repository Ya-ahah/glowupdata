PACK CATALOGUE / PIM (données produit)

Vocabulaire
- sku = référence interne de l'article vendu (souvent une déclinaison taille/couleur).
- ean, gtin, gtin13, code-barres = identifiant international à 13 chiffres ;
  commence par 978/979 = ISBN (livre) ; 376… = préfixe GS1 France. 8 chiffres = EAN-8,
  14 chiffres = GTIN-14 (carton). Ce sont des identifiants, pas des nombres.
- ref_fournisseur = référence chez le fournisseur.
- Produit parent / enfant : en Magento, configurable = produit parent avec variantes,
  simple = article réel. Une ligne de commande « configurable » cache un sku enfant.
- Variantes : taille (TU = taille unique, S/M/L, pointure), couleur.
- Libellé produit : souvent marque + type + couleur + taille ; la langue dépend de la boutique.
- Catégorie : niveau 1 (cat_lvl1) ⊂ chemin complet (cat_path, séparé par « > »).
  Le niveau 1 appartient_a l'arborescence ; ne pas mettre « identique ».
- Marque (brand). Famille / gamme.
- Statut produit (actif, en sommeil, arrêté…) : codes propres à la société, à demander.
- Poids : kg ou g ? brut ou net ? Dimensions L × l × H en cm ou mm.
- Données localisées : un attribut peut varier par langue (locale) et par canal (channel).
- Produit virtuel (is_virtual) = sans expédition (carte cadeau, service).

Pièges qui méritent une question
- Poids ou dimensions sans unité.
- Statut ou cycle de vie en codes courts.
- Libellé ou prix qui dépend de la langue ou du canal.
