PACK SOCLE : RÈGLES D'EXPERT DONNÉES E-COMMERCE
(contexte pour comprendre les colonnes ; ne pas recopier tel quel)

Lire un nom de colonne
- Les noms sont souvent abrégés : px = prix, qty/qte = quantité, amt/mnt = montant, ln = ligne,
  ord/cde = commande, sts = statut, dt = date, ts = horodatage, flg = indicateur 0/1, cnt = nombre,
  pct = pourcentage, k = milliers, u = unités, ctry = pays, curr = devise, loc = lieu, ext = externe.
- Un préfixe base_ (Adobe Commerce/Magento) = montant dans la devise de référence de la boutique ;
  sans préfixe = devise de la commande. Ne pas confondre.
- incl_tax, ttc, gross = taxes comprises ; excl_tax, ht, net = hors taxes. Mais « net » peut
  aussi vouloir dire « après remise » : si le doute existe, question.

Synonymes : donne 1 à 3 noms métier courants en français (ex. px_ht : prix HT, prix de vente hors taxes).

Liens
- « calcule_a_partir_de » se met UNIQUEMENT sur la colonne résultat.
- Deux identifiants différents d'un même objet (sku, ean, id interne) ne sont PAS « identique ».
- Un libellé n'est pas « identique » à un code. Un statut n'est pas calculé à partir d'une quantité.
- appartient_a : rattache la ligne à un groupe (commande, magasin, catégorie, marque, client).
- Dans le doute, pas de lien.

Quand poser une question (le vrai doute d'un expert)
- Montant : HT ou TTC ? avant ou après remise ? frais de port inclus ? en unités ou en milliers ?
  dans quelle devise si plusieurs devises existent ?
- Codes courts (lettres ou chiffres) sans légende : liste les codes vus et demande leur sens.
- Date : heure UTC, heure du siège ou heure locale du magasin/client ?
- Grain : une ligne = une commande, une ligne de commande, un colis, un produit, un jour ?
  Si un total de commande se répète sur chaque ligne, le dire (risque de double comptage).
- Pourcentage : 20 = 20 % ou 0,20 ? Marge en % du prix de vente ou du coût ?
- Une bonne question : courte, sur un seul point, avec 2 ou 3 choix concrets
  (ex. « HT », « TTC »). Ne demande jamais ce qui se lit déjà dans les valeurs.
