# FitTrack — Replanifier sans réduire le repos

Une marge de trajet de vingt minutes révèle un second conflit. Trois séances restent possibles sur la semaine.

**Python 3.12 · PySide6 · 14 tests sous Linux** · [Démonstration vidéo](docs/demo.mp4)

![Replanifier sans réduire le repos](agenda.png)

## Architecture et arbitrages

Les heures disponibles sont pondérées selon l’assiduité récente. Une recherche combinatoire maximise les séances compatibles et identifie le minimum de créneaux à rouvrir.

[`agenda.py`](agenda.py) · [`app.py`](app.py) · [`local_writer.py`](local_writer.py) · [`routine.py`](routine.py)

Les événements récurrents et les fuseaux nommés nécessitent une vérification manuelle. L’application ne formule aucun conseil médical.

## Guide pratique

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

## Vérifier un agenda avant de planifier

« Vérifier mon agenda » lit un fichier ICS UTF-8 de 2 Mo maximum. Les intervalles comportant DTSTART et DTEND sont comparés aux créneaux encore disponibles, avec la durée actuelle et une marge réglable avant et après. Les heures locales sans fuseau, UTC avec Z et journées entières sont acceptées. Un événement se terminant à l’heure de début de la séance ne bloque pas celle-ci si la marge est nulle.

Les événements annulés et transparents sont exclus. Les récurrences, fuseaux nommés, événements sans fin explicite et formats non pris en charge nécessitent une vérification manuelle. Le fichier ne reste pas lié au journal. Réimporter après changement de durée ou d’agenda. Les alternatives peuvent proposer de rouvrir des créneaux fermés, vérifier les conflits avant acceptation.

Appliquer ne modifie que l’aperçu. Enregistrer pour conserver les indisponibilités. Les intitulés de rendez-vous ne sont ni stockés ni envoyés au modèle. Le brouillon facultatif utilise une consigne générique avec Ollama sur 127.0.0.1:11434 et qwen2.5:1.5b. Le connecteur est testé sur serveur simulé. Aucun envoi automatique de message.

![Réorganisation d’une semaine fictive](agenda.png)
