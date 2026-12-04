PACK DATES ET FUSEAUX HORAIRES

- Un horodatage avec Z ou +00:00 (2026-10-02T22:39:00Z) est en UTC. Sans indication, il peut être
  en UTC, à l'heure du siège ou à l'heure locale du magasin/client : à demander.
- Adobe Commerce / Magento stocke created_at et updated_at en UTC (affichage converti dans l'admin).
  Une commande à 23h30 UTC en hiver tombe le lendemain en heure de Paris (UTC+1, UTC+2 l'été).
  Effet direct sur le CA par jour et par mois.
- Formats : 2026-10-02 (ISO), 02/10/2026 (jour/mois, France), 10/02/2026 (mois/jour, États-Unis).
  Si le jour ne dépasse jamais 12 dans les exemples, le format est ambigu.
- Plusieurs dates d'une commande : création, validation/paiement, facturation, expédition,
  livraison, retour, mise à jour. Le CA comptable se rattache souvent à la date de facture ou
  d'expédition, pas à la date de commande.
- updated_at = dernière modification de la ligne, pas une étape métier.
- Date promise (promise date) = engagement client ; date de validité (valid_from, valid_to) :
  borne de fin vide = toujours valide.
- Semaines : ISO (lundi) ou commerciale ; années fiscales décalées possibles.
- Un run / batch daté = date de calcul, pas date de vente.

Pièges qui méritent une question
- Horodatage sans fuseau : UTC, heure de Paris ou heure locale ?
- Deux colonnes de date dans des formats ou fuseaux différents dans le même fichier.
- Date jj/mm vs mm/jj ambiguë.
