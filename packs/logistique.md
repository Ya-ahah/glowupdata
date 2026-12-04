PACK LOGISTIQUE / OMS (order management system)

Modes de livraison (codes fréquents, à confirmer quand ils sont abrégés)
- HD (home delivery) = livraison à domicile. CC / C&C (click & collect) = retrait en magasin
  d'une commande préparée ailleurs ou en magasin. RSV / ROPIS (reserve in store) = réservation en
  magasin, paiement souvent sur place. SFS (ship from store) = colis expédié depuis un magasin au
  lieu de l'entrepôt. Dropship = expédié par le fournisseur. Point relais = PUDO.
- Lieu d'expédition (fulfilment location, ful_loc) = d'où part la marchandise ; lieu de retrait
  (pickup, pck_loc) = où le client récupère. Ce sont deux lieux différents.
- Type de lieu : WH / ENT = entrepôt, STR / MAG = magasin, DC = centre de distribution.
  Les codes de site (ENT-CDG, MAG-PAR01) sont propres à la société.
- Transporteurs : codes abrégés (COLI Colissimo, CHRP Chronopost, DPDF DPD France, UPS, GLS,
  STUA Stuart = coursier). Toujours à confirmer.
- Numéro de suivi (tracking) = identifiant du colis chez le transporteur.
- Poids du colis : en kg ou en g ? emballage compris ? Différent du poids produit du catalogue.
- Frais de port facturés au client (HT ou TTC ?) ≠ coût de transport payé au transporteur.
- SLA (sla_h) = délai promis en heures ; date promise (promise date) = date limite annoncée au client.
  Retard (late_flg) = livré ou expédié après la promesse : demander la règle (expédition ou livraison ?).
- Nombre de tentatives (attempts) : réexpéditions ou essais d'allocation : à confirmer.
- Stock (stk, stock_dispo, qte) : en unités ; physique, disponible (physique − réservé) ou
  vendable ? par lieu ou total ? À préciser si le nom ne le dit pas.
- Allocation = réservation du stock d'un lieu pour une ligne ; réallocation si le lieu est en rupture.

Pièges qui méritent une question
- Code de mode de livraison abrégé : en donner les hypothèses (HD, CC, SFS…) et demander.
- Lieu d'expédition vs lieu de retrait vs magasin de vente : lequel est dans la colonne ?
- Retard calculé sur l'expédition ou sur la livraison, en heures ouvrées ou calendaires ?
- Colonne de lieu vide : normal pour une livraison à domicile, anormal pour un retrait.
