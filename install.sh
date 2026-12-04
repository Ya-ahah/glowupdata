#!/bin/bash
# Installation de GlowUpData sur Mac, en une commande.
#
# Ce que fait ce script, dans l'ordre (rien d'autre) :
#   1. vérifie que tu es sur un Mac récent ;
#   2. vérifie les outils de base d'Apple (Python et Git) ;
#   3. installe Ollama s'il manque (téléchargé sur ollama.com, signature Apple vérifiée) ;
#   4. télécharge le modèle Ministral 3 8B (environ 6 Go) s'il manque ;
#   5. télécharge GlowUpData dans ~/GlowUpData (ou le met à jour) ;
#   6. lance GlowUpData.
# Il ne demande jamais ton mot de passe (pas de sudo) et n'envoie aucune donnée.
#
# Pour le lire avant de le lancer :
#   curl -fsSL https://raw.githubusercontent.com/Ya-ahah/glowupdata/main/install.sh -o install.sh
#   open -e install.sh        (le lire)
#   bash install.sh           (le lancer)

set -euo pipefail

DEPOT="https://github.com/Ya-ahah/glowupdata.git"
DOSSIER="${GLOWUPDATA_DOSSIER:-$HOME/GlowUpData}"
MODELE="ministral-3:8b"
OLLAMA_DMG="https://ollama.com/download/Ollama.dmg"

titre() { printf '\n\033[1m%s\033[0m\n' "$1"; }
ok()    { printf '  ✓ %s\n' "$1"; }
stop()  { printf '\n  ✗ %s\n\n' "$1" >&2; exit 1; }

trouver_ollama() {
  for app in "/Applications/Ollama.app" "$HOME/Applications/Ollama.app"; do
    if [ -x "$app/Contents/Resources/ollama" ]; then echo "$app"; return 0; fi
  done
  return 1
}

ollama_repond() { curl -fsS --max-time 2 http://127.0.0.1:11434/api/tags >/dev/null 2>&1; }

main() {
  titre "GlowUpData : installation"

  # 1. Le Mac
  [ "$(uname -s)" = "Darwin" ] || stop "Ce script est fait pour macOS."
  majeur="$(sw_vers -productVersion | cut -d. -f1)"
  [ "$majeur" -ge 14 ] || stop "Il faut macOS 14 (Sonoma) ou plus récent pour Ollama."
  [ "$(uname -m)" = "arm64" ] || printf '  ! Mac Intel : ça marche, mais le modèle sera lent.\n'
  memoire=$(( $(sysctl -n hw.memsize) / 1073741824 ))
  [ "$memoire" -ge 16 ] || printf '  ! %s Go de mémoire : 16 Go sont conseillés.\n' "$memoire"
  ok "macOS $(sw_vers -productVersion)"

  # 2. Python et Git (fournis par Apple)
  if ! xcode-select -p >/dev/null 2>&1; then
    xcode-select --install >/dev/null 2>&1 || true
    stop "Une fenêtre d'Apple propose d'installer les « outils de développement ». Clique sur Installer, attends la fin, puis relance cette même commande."
  fi
  python3 -c 'import sys; assert sys.version_info >= (3, 9)' 2>/dev/null || stop "Python 3.9 ou plus récent est nécessaire."
  ok "Python $(python3 -c 'import platform; print(platform.python_version())') et Git"

  # 3. Ollama (on garde celui qui est déjà installé, par exemple avec Homebrew)
  if ! app="$(trouver_ollama)" && command -v ollama >/dev/null 2>&1; then
    app=""
    ok "Ollama ($(command -v ollama))"
  elif ! app="$(trouver_ollama)"; then
    titre "Installation d'Ollama (le moteur qui fait tourner le modèle sur ton Mac)"
    tmp="$(mktemp -d)"
    trap 'hdiutil detach -quiet "$tmp/vol" 2>/dev/null || true; rm -rf "$tmp"' EXIT
    curl -fL --progress-bar "$OLLAMA_DMG" -o "$tmp/Ollama.dmg"
    mkdir "$tmp/vol"
    hdiutil attach -quiet -nobrowse -readonly -mountpoint "$tmp/vol" "$tmp/Ollama.dmg"
    [ -d "$tmp/vol/Ollama.app" ] || stop "Le fichier téléchargé ne contient pas Ollama."
    # Sécurité : l'application doit être signée et validée par Apple, sinon on n'installe rien.
    codesign --verify --deep --strict "$tmp/vol/Ollama.app" || stop "Signature d'Ollama invalide : installation annulée."
    spctl --assess --type execute "$tmp/vol/Ollama.app" 2>/dev/null || stop "Ollama n'est pas validé par Apple : installation annulée."
    if [ -w /Applications ]; then cible="/Applications"; else cible="$HOME/Applications"; mkdir -p "$cible"; fi
    cp -R "$tmp/vol/Ollama.app" "$cible/"
    hdiutil detach -quiet "$tmp/vol" || true
    app="$cible/Ollama.app"
  fi
  if [ -n "$app" ]; then
    ollama="$app/Contents/Resources/ollama"
    ok "Ollama ($app)"
  else
    ollama="$(command -v ollama)"
  fi

  if ! ollama_repond; then
    if [ -n "$app" ]; then open -a "$app"; else (nohup "$ollama" serve >/dev/null 2>&1 &); fi
    for _ in $(seq 1 60); do ollama_repond && break; sleep 1; done
    ollama_repond || stop "Ollama ne démarre pas. Ouvre l'application Ollama, puis relance cette commande."
  fi

  # 4. Le modèle
  if "$ollama" list 2>/dev/null | awk '{print $1}' | grep -qx "$MODELE"; then
    ok "Modèle $MODELE déjà là"
  else
    libre=$(( $(df -k "$HOME" | awk 'NR==2 {print $4}') / 1048576 ))
    [ "$libre" -ge 10 ] || stop "Il faut environ 10 Go libres (tu en as $libre)."
    titre "Téléchargement du modèle $MODELE (environ 6 Go, une seule fois)"
    "$ollama" pull "$MODELE" || stop "Le téléchargement du modèle a échoué. Si Ollama est ancien, mets-le à jour (menu Ollama > Check for updates), puis relance."
    ok "Modèle $MODELE"
  fi

  # 5. GlowUpData
  if [ -d "$DOSSIER/.git" ]; then
    git -C "$DOSSIER" pull --ff-only --quiet || stop "Mise à jour impossible : tu as modifié des fichiers dans $DOSSIER."
    ok "GlowUpData mis à jour dans $DOSSIER"
  elif [ -e "$DOSSIER" ]; then
    stop "$DOSSIER existe déjà et n'est pas une installation de GlowUpData. Renomme-le, puis relance."
  else
    git clone --quiet --depth 1 "$DEPOT" "$DOSSIER"
    ok "GlowUpData installé dans $DOSSIER"
  fi

  # 6. Lancement
  titre "C'est prêt."
  printf '  Pour relancer GlowUpData plus tard : double-clic sur « Lancer GlowUpData » dans le dossier %s\n\n' "$DOSSIER"
  open "$DOSSIER/Lancer GlowUpData.command"
}

# Tout est dans main() : si le téléchargement du script est coupé, rien ne s'exécute à moitié.
main "$@"
