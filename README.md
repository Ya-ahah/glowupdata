# GlowUpData

**Une petite beauté pour tes données ?**

GlowUpData lit un fichier de données (CSV, Excel, JSON, YAML) et écrit à côté une fiche qui explique chaque colonne : ce qu'elle veut dire, son unité, ses synonymes et ses liens avec les autres colonnes. Tu donnes cette fiche à ton IA, et elle comprend enfin tes données.

- **Gratuit et open source** (licence Apache 2.0).
- **Tout reste sur ton Mac.** Le modèle d'IA tourne en local avec Ollama. Rien n'est envoyé sur Internet.
- **Ne touche jamais à ton fichier.** La fiche est un fichier à part, rangé dans le même dossier.
- **Pensé pour l'e-commerce** : commandes, logistique, prix, TVA, catalogue, finance.

---

## Comment ça marche, en 4 étapes

1. **Tu glisses ton fichier** dans la page (un ou plusieurs).
2. **GlowUpData remplit la fiche tout seul** et affiche un score « AI ready ».
3. **Tu réponds à quelques questions** pour lever les doutes (par exemple : « ce montant est-il HT ou TTC ? »). Une réponse peut corriger plusieurs colonnes d'un coup. Tu t'arrêtes quand tu veux.
4. **Tu branches à ton IA** : bouton « Copier pour mon IA », ou le fichier `.meta.md` rangé à côté de ta source.

### Le score « AI ready »

Chaque information de la fiche a un niveau de confiance :

| Niveau | D'où ça vient | Compte dans le score ? |
|---|---|---|
| Prouvé par le calcul | GlowUpData vérifie le lien sur toutes les lignes (ex. `prix_ttc = prix_ht × 1,2`) | Oui |
| Confirmé par un humain | Tu as répondu à une question | Oui |
| Deviné par l'IA | Proposé par le modèle, pas encore vérifié | Non |

Le score est donc bas au départ, c'est normal : il monte à chaque réponse.

### Confidentialité

Le modèle ne voit que **les noms de colonnes et 3 lignes d'exemple**. Les calculs de vérification se font sur le fichier entier, mais sur ton Mac, sans IA. Rien n'est envoyé sur Internet : ni tes données, ni statistiques d'usage.

---

## Installation sur Mac, en une commande

Il te faut un Mac avec macOS 14 (Sonoma) ou plus récent, idéalement avec puce Apple (M1 ou plus) et 16 Go de mémoire.

Ouvre le **Terminal** (Cmd + Espace, tape « Terminal », Entrée), colle cette ligne et appuie sur Entrée :

```
curl -fsSL https://raw.githubusercontent.com/Ya-ahah/glowupdata/main/install.sh | bash
```

Le script installe Ollama s'il manque, télécharge le modèle (environ 6 Go, une seule fois), range GlowUpData dans le dossier `~/GlowUpData` et l'ouvre. Compte 10 minutes, surtout pour le modèle. Il ne demande jamais ton mot de passe.

Si une fenêtre d'Apple propose d'installer les « outils de développement », accepte, attends la fin, puis relance la même ligne.

**Pour mettre à jour GlowUpData plus tard**, relance la même ligne.

### Tu préfères lire le script avant de le lancer ? (conseillé)

Coller une commande trouvée sur Internet, c'est faire confiance à son auteur. Le script est court et commenté en français : lis-le d'abord.

```
curl -fsSL https://raw.githubusercontent.com/Ya-ahah/glowupdata/main/install.sh -o install.sh
open -e install.sh
bash install.sh
```

### Installation à la main

1. Installe Ollama depuis [ollama.com/download](https://ollama.com/download) et lance-le une fois.
2. Dans le Terminal : `ollama pull ministral-3:8b`
3. Sur cette page, bouton vert **Code** puis **Download ZIP**. Ouvre le ZIP et range le dossier où tu veux.
4. Double-clique sur `Lancer GlowUpData.command`. La première fois, macOS peut refuser un fichier téléchargé : clic droit, **Ouvrir**, puis **Ouvrir**.

---

## Lancer GlowUpData

Double-clique sur **`Lancer GlowUpData.command`** dans le dossier `~/GlowUpData`.

La page s'ouvre dans ton navigateur à l'adresse http://127.0.0.1:4317. Pour arrêter, ferme la fenêtre du Terminal.

Autre façon, dans le Terminal :

```
cd ~/GlowUpData
python3 app.py
```

**Pour essayer tout de suite**, glisse un fichier du dossier `exemples/` (données fictives).

**Après une mise à jour**, ferme l'ancienne fenêtre du Terminal avant de relancer.

---

## Le fichier `.meta.md`

Pour `ventes.csv`, GlowUpData écrit `ventes.meta.md` dans le même dossier. C'est un fichier texte lisible par un humain comme par une IA :

- **en haut**, un en-tête YAML avec des cases fixes pour chaque colonne ;
- **en dessous**, du texte libre : les nuances, ce que tu as confirmé, et les questions encore ouvertes.

```markdown
---
source: "produits_exemple.csv"
score_ai_ready: 100
colonnes:
  - nom: "px_ttc"
    sens: "Prix de vente du produit après application de la TVA."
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
---

## Nuances
- Les unités de poids semblent mélangées (grammes pour les vêtements, kilogrammes pour le livre).

## Confirmé par un humain
- Les valeurs de 'ca_12m' sont-elles en milliers d'euros HT ou TTC ? → HT

---
_Fait avec [GlowUpData](https://github.com/Ya-ahah/glowupdata), gratuit et open source._
```

La dernière ligne, « Fait avec GlowUpData », est ajoutée à chaque fiche. Tu peux l'enlever si tu préfères.

### Les cases, colonne par colonne

| Case | Ce qu'elle contient | Obligatoire |
|---|---|---|
| `nom` | Le nom de la colonne, tel quel | Oui |
| `sens` | Une phrase simple qui dit ce que c'est | Oui |
| `type` | texte, nombre, date, code… | Non |
| `unite` | Unité ou devise, et HT/TTC pour un prix | Non |
| `valeurs_possibles` | La liste des codes, pour une colonne de codes | Non |
| `synonymes` | Les autres noms métier de la même chose | Non |
| `liens` | Les liens vers d'autres colonnes (voir plus bas) | Non |
| `confiance` | `prouve_calcul`, `confirme_humain` ou `devine_ia` | Non |

### Les types de liens

- `identique` : la même information (ex. deux colonnes de référence produit qui contiennent la même chose).
- `converti` : la même information dans une autre unité (ex. € et k€).
- `calcule_a_partir_de` : obtenue par un calcul (ex. TTC à partir du HT).
- `appartient_a` : rattache la ligne à un groupe (commande, magasin, marque…).

Les trois premiers sont **vérifiés par le calcul** sur toutes les lignes, pas devinés.

Un exemple complet est dans [`exemples/produits_exemple.meta.md`](exemples/produits_exemple.meta.md).

---

## Les packs métier

Les packs sont des fiches d'expert que GlowUpData donne au modèle pour qu'il comprenne le jargon. Ce sont de simples fichiers texte dans le dossier `packs/` : tu peux les lire, les corriger ou en ajouter.

| Pack | Ce qu'il couvre |
|---|---|
| `socle` | Toujours chargé : abréviations courantes, HT/TTC, règles de base pour les liens |
| `commandes` | Lignes de commande, statuts, annulations, retours |
| `logistique` | OMS, entrepôts, ship-from-store, click & collect, transporteurs |
| `finance` | Chiffre d'affaires, marge, k€, devises |
| `tva` | Taux européens, OSS/IOSS, pays de livraison, Suisse |
| `prix` | Pricing, indice prix, élasticité, directive Omnibus |
| `catalogue` | Données produit (PIM), EAN/GTIN, variantes |
| `dates` | Heure UTC ou heure locale, formats de date |

GlowUpData choisit seul les packs utiles d'après les noms de colonnes. Chaque pack finit par une liste de « pièges qui méritent une question » : c'est ce qui fait poser les bonnes questions.

**Ajouter un pack** : crée un fichier `packs/mon_metier.md` sur le même modèle. Les contributions sont les bienvenues.

---

## Réglages

- **Changer de modèle** : lance avec `GLOWUPDATA_MODELE=nom-du-modele python3 app.py` (le modèle doit être installé dans Ollama).
- **Tester sans la page** : `python3 tester.py` analyse tous les fichiers du dossier `exemples/`.

## Ce que contient le dossier

| Fichier | Rôle |
|---|---|
| `Lancer GlowUpData.command` | Lance l'application d'un double-clic |
| `app.py` | Le petit serveur local et la page |
| `index.html` | L'interface |
| `moteur.py` | Lit les fichiers, interroge le modèle, vérifie les liens, écrit le `.meta.md` |
| `packs/` | Les packs métier |
| `exemples/` | Des fichiers fictifs pour essayer |
| `tester.py` | Test rapide en ligne de commande |
| `install.sh` | L'installation en une commande |
| `docs/` | La page de présentation du projet (GitHub Pages) |

## Sécurité

- **Serveur local fermé.** GlowUpData écoute seulement sur ton Mac (`127.0.0.1`). Chaque lancement tire un jeton secret au hasard : seule la page GlowUpData peut parler au serveur, pas un autre site ouvert dans ton navigateur.
- **Aucun fichier écrasé.** GlowUpData n'écrit que des fichiers `.meta.md`. Si un fichier de ce nom existe déjà et n'a pas été écrit par GlowUpData, il n'y touche pas et range la fiche dans `fiches/`.
- **Fichiers piégés.** Les fichiers trop gros (plus de 200 Mo), les faux Excel (« bombes zip ») et les noms de fichier bizarres sont refusés ou neutralisés.
- **Aucune dépendance.** Python de base uniquement : pas de bibliothèque tierce à faire confiance.
- **À savoir :** la fiche reprend les noms de colonnes et le texte écrit par le modèle. Si un fichier vient d'une source douteuse, relis la fiche avant de la donner à ton IA, comme tu relirais le fichier lui-même.

Tu trouves une faille ? Merci de la signaler en privé (onglet **Security** du dépôt GitHub) plutôt que dans une issue publique.

## Licence

Apache 2.0 : tu peux l'utiliser, le modifier et le partager librement, y compris chez tes clients. Voir [LICENSE](LICENSE).
