PACK COMMANDES ET RETOURS

Vocabulaire
- Commande (order) = l'achat du client. Ligne (item, ln) = un produit dans la commande.
  Un fichier « lignes » répète souvent les infos de la commande sur chaque ligne.
- Numéros : id technique (entity_id), numéro visible client (increment_id), référence dans
  un autre système (ext_order_id, référence OMS/ERP). Même commande, identifiants différents.
- Quantités d'une ligne : commandée (ordered) ≥ allouée (alloc, stock réservé) ≥ expédiée (shipped) ;
  annulée (cancelled, cnl), facturée (invoiced), remboursée (refunded), retournée (returned).
  En général : commandée = expédiée + annulée + encore en cours.
- Magento : « state » = étape technique standard (new, processing, complete, closed, canceled) ;
  « status » = libellé personnalisable par la société (ex. oms_shipped). Deux colonnes, deux sens.
  closed = commande remboursée (avoir), pas simplement terminée.
- Statuts OMS courants : CRE/NEW créée, VAL validée, ALL/ALLOC allouée, PRP en préparation,
  RDY prête (retrait), SHP expédiée, DLV livrée, CNL annulée, RTN retournée. Ces codes varient :
  quand ils sont abrégés, liste-les et pose la question.
- Statut précédent (prev) = historique du dernier changement, pas l'état actuel.
- Client invité (guest) = commande sans compte ; customer_id alors vide ou 0.
- Groupe client : 0 = non connecté en Magento, autres numéros = groupes propres à la société.
- Coupon / code promo = code saisi ; la remise en montant est dans une autre colonne.
- Moyen de paiement : codes techniques du prestataire (adyen_cc = carte via Adyen,
  paypal_express, checkmo = chèque/virement, souvent utilisé pour les commandes magasin ou de test).
- Motif de retour : codes courts (TAIL taille, DEF défaut, CHG changement d'avis…) à confirmer.
- Canal (chnl, channel) : WEB, APP, magasin, borne (kiosk), marketplace.
- Données personnelles : id client haché, ip hachée, code postal. Le signaler en nuance
  (donnée personnelle, ne pas croiser sans raison).

Pièges qui méritent une question
- Montant de commande répété sur chaque ligne : on ne doit pas le sommer. Le dire.
- Annulations et retours : le CA « commandé » diffère du CA « expédié » et du CA « net de retours ».
  Demander lequel la colonne représente si le nom ne le dit pas.
- Une commande peut être partiellement expédiée, annulée ou remboursée.
- Quantités en décimales (1,0000) : souvent un format technique, pas des fractions.
