PACK BI FINANCIÈRE (CA, marge, remises)

Vocabulaire
- CA (chiffre d'affaires, revenue, rev, sales) : en BI, souvent HT, net de remises,
  parfois net de retours. Brut (gross) = avant remises ou TTC selon les sociétés : à préciser.
- Sous-total (subtotal) = somme des lignes, avant frais de port et souvent avant remise.
  Total général (grand_total) = ce que le client paie : TTC, remises déduites, port compris.
- Remise (discount) : en montant ou en % ? HT ou TTC ? par ligne ou répartie sur la commande ?
  En Magento, discount_amount est souvent TTC si les prix sont saisis TTC.
- Prix barré / prix d'origine (original_price, msrp) = prix avant promotion, pas le prix payé.
- Coût d'achat (cogs, pa, cost) = coût du produit vendu, en général HT, unitaire ou total ?
- Marge brute = CA HT − coût d'achat. Taux de marge = marge / prix de vente HT.
  Taux de marque / markup = marge / coût. Les deux s'appellent « marge % » : toujours à préciser.
- k, k€, keur, _k, en milliers : les valeurs paraissent petites (0,880 = 880 €).
  M = millions. Si un montant est bien plus petit que les prix voisins, signaler le doute k€.
- Devises : order_currency = devise payée par le client ; base_currency = devise de consolidation.
  Taux de change : sens à préciser (1 EUR = x CHF, ou l'inverse). Les totaux multi-devises
  ne s'additionnent pas sans conversion.
- Arrondis : un montant à 4 décimales est un montant technique ; un total peut différer
  de quelques centimes de la somme des lignes.

Pièges qui méritent une question
- Montant sans HT/TTC dans le nom : HT ou TTC ?
- Montant avec plusieurs devises dans le fichier : devise de la commande ou de consolidation ?
- Montant en milliers (k) ou en unités ?
- « marge % » : sur prix de vente ou sur coût ?
- Remise : HT ou TTC, incluse ou non dans le montant de la ligne ?
- Frais de port inclus ou non dans le total / le CA ?
