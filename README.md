# FitTrack

Pour les personnes aux horaires variables, comment placer des séances aux heures où elles sont généralement tenues ? Les demandes [wger #121](https://github.com/wger-project/wger/issues/121) et [#2638](https://github.com/wger-project/wger/issues/2638) ont motivé une vue directe des sept prochains jours avec objectif mesurable. Hypothèse à vérifier sur plusieurs semaines, sans promesse de résultat sportif ni conseil médical.

![Semaine fictive](demo.png)

## Lancement

Python 3.12 et Qt pour Python (PySide6 Essentials, édition libre LGPLv3). Remplacer .venv/bin/python par .venv/Scripts/python.exe sous Windows.

```sh
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py --demo
```

La démo démarre en mémoire. Sans --demo, les données restent dans FitTrack.sqlite dans le dossier personnel, sans chiffrement. Aucun compte ou service connecté.

## Démonstration

- Désactiver un créneau vert. Le planning se réorganise immédiatement. Demander sept séances espacées de deux jours pour voir le déficit explicite.
- Enregistrer pour remplacer le programme des sept jours à partir de demain. Le journal conserve les séances précédentes. Saisir une séance réalisée ou manquée par date. Une absence de réponse ne compte pas comme un échec.
- Exporter l’aperçu en iCalendar avec horaires locaux flottants. Import manuel sans synchronisation. Un second import peut créer des doublons selon le calendrier.

L’assistant local estime la régularité des trois horaires avec une moyenne bayésienne initiale de 2/4. Les observations du même jour de semaine pèsent double et le poids diminue de moitié tous les 28 jours. Les 100 derniers bilans renseignés alimentent le calcul. Un solveur privilégie le nombre de séances puis le score cumulé. La dernière séance réalisée compte dans l’écart minimal entre dates. La durée choisie est identique pour toutes les séances et l’utilisateur doit vérifier que le créneau est assez long. Les horaires sont fixes et la planification reste une estimation.

## Validation

Exécuter `.venv/bin/python -m unittest`. Huit tests sous Linux avec Qt hors écran, dont reprise après fermeture, apprentissage des horaires, replanification et année bissextile. Import dans des calendriers tiers non testé.

## Trouver le minimum de créneaux à libérer

Avec un objectif de trois séances espacées de deux jours, ne conserver que deux journées disponibles. Si une amélioration est possible, ouvrir « Voir les alternatives ». Les propositions maximisent le nombre de séances possibles, puis minimisent les disponibilités à ajouter. L’historique départage les solutions et choisit un horaire par journée fermée. Modifier manuellement la grille pour essayer une autre heure.

Appliquer modifie l’aperçu seulement. Cliquer sur « Enregistrer la semaine » pour conserver les changements. L’assistant ne réduit jamais l’espacement de lui-même. Il ignore les contraintes absentes du journal et ne donne aucun avis médical.

![Alternative simulée](options.png)
