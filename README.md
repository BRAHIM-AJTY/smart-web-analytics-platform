# Smart Web Analytics Platform — Semaine 1

Stage Creative Internet Solutions — Brahim (SDBDIA, ENSA Agadir)

## Contenu de la Semaine 1

Conformément au cahier des charges et à l'analyse UML :

- Projet Django + app `tracking`
- Modèles : `Website`, `Visitor`, `PageVisit`, `TrafficAlert` (diagramme de classes)
- API REST (Django REST Framework) :
  - `POST /api/track/` — enregistre une visite (Visitor + PageVisit) à partir du payload envoyé par le script de tracking JS
  - `GET/POST /api/websites/` — liste / crée les sites suivis (génère une `tracking_key`)
- Script client `static/tracker/tracker.js` (MVP, à insérer sur le site du client)
- Interface admin Django pour consulter les données en base
- Tests automatisés validant la persistance (`tracking/tests.py`)

## Installation

```bash
python -m venv venv
source venv/bin/activate          # ou venv\Scripts\activate sous Windows
pip install -r requirements.txt
cp .env.example .env
```

### Option A — avec PostgreSQL (recommandé, conforme au cahier des charges)

1. Créer la base : `createdb smart_web_analytics`
2. Renseigner `DB_USER` / `DB_PASSWORD` dans `.env`
3. `USE_SQLITE=False` (valeur par défaut)

### Option B — test rapide sans PostgreSQL

Dans `.env` : `USE_SQLITE=True`

### Lancer le projet

```bash
python manage.py migrate
python manage.py createsuperuser   # pour accéder à /admin/
python manage.py runserver
```

## Tester la persistance

```bash
python manage.py test tracking -v 2
```

Les 3 tests vérifient :
1. La création d'un `Website` (génération automatique de la `tracking_key`)
2. `POST /api/track/` -> création correcte d'un `Visitor` + `PageVisit`
3. Le rejet d'une `tracking_key` inconnue (400 Bad Request)

## Exemple d'appel manuel à l'API

```bash
# 1. Créer un site suivi via l'admin ou le shell Django
python manage.py shell -c "
from tracking.models import Website
w = Website.objects.create(name='Client Demo', domain='monclient.com')
print(w.tracking_key)
"

# 2. Envoyer un événement de visite
curl -X POST http://127.0.0.1:8000/api/track/ \
  -H "Content-Type: application/json" \
  -d '{"tracking_key":"<UUID_OBTENU>","page":"/accueil","browser":"Chrome","device":"mobile","country":"MA","duration":22}'
```

## Livrable Semaine 1 (rappel du planning)

> Une base de données qui stocke les visites.

-> Atteint : modèles migrés, API fonctionnelle, persistance testée.

## Semaine 2 — Dashboard (Bootstrap + Chart.js)

Nouveauté : une page `/dashboard/` (protégée par connexion) affiche les
statistiques de trafic d'un site suivi.

### Contenu

- `/login/`, `/logout/` — page de connexion dédiée (distincte de `/admin/`)
- `/dashboard/` — page HTML (Bootstrap) avec 4 KPIs et 4 graphiques Chart.js :
  visites par jour, répartition par appareil, répartition par navigateur,
  top pages
- API de statistiques (réservées à un utilisateur connecté) :
  - `GET /api/stats/summary/?website=<id>&days=30`
  - `GET /api/stats/visits-per-day/?website=<id>&days=30`
  - `GET /api/stats/devices/?website=<id>&days=30`
  - `GET /api/stats/browsers/?website=<id>&days=30`
  - `GET /api/stats/top-pages/?website=<id>&days=30`

### Utilisation

```bash
python manage.py runserver
```

Ouvrir `http://127.0.0.1:8000/` (redirige vers `/login/` si non connecté) ->
se connecter avec un compte superuser -> le dashboard s'affiche, avec un
sélecteur de site suivi et de période (7 / 30 / 90 jours) en haut à droite.

### Générer des données de démonstration

Utilise la commande dédiée (Semaine 3), plus fiable que le script manuel
utilisé en Semaine 2 — elle gère correctement les fuseaux horaires et
permet d'inclure un pic de trafic volontaire :

```bash
python manage.py generate_demo_data --domain atelier-amal.demo --days 30 --spike-day 0 --spike-multiplier 5 --reset
```

- `--spike-day 0` -> le pic est placé aujourd'hui (0 = aujourd'hui, 1 = hier, etc.)
- `--spike-multiplier 5` -> le trafic de ce jour est multiplié par 5 par rapport à un jour normal
- `--reset` -> supprime les visites existantes de ce site avant de regénérer

## Semaine 3 — Analyse Pandas & détection d'anomalie

### Contenu

- `tracking/analysis.py` — analyse Pandas : agrégation des visites en
  DataFrame, comptage par jour, répartition par appareil, top pages, et
  détection d'anomalie (comparaison du trafic du jour à la moyenne mobile
  des 7 jours précédents, seuil ±30%).
- `GET /api/stats/anomaly/?website=<id>` — calcule et retourne l'état du
  trafic en direct (`hausse`, `baisse`, `stable` ou `indisponible`), avec un
  message prêt à afficher.
- Bannière d'alerte sur le dashboard (`/dashboard/`), visible automatiquement
  au-dessus des KPIs lorsqu'une anomalie est détectée.
- `python manage.py detect_anomalies` — commande à exécuter (manuellement ou
  via une tâche planifiée) qui analyse chaque site suivi et enregistre une
  `TrafficAlert` en base en cas de hausse ou de baisse anormale.
- `python manage.py generate_demo_data` — génère un historique de visites
  réaliste avec un pic de trafic volontaire, pour pouvoir démontrer la
  détection (voir ci-dessus).

### Tester la détection d'anomalie

```bash
python manage.py generate_demo_data --domain atelier-amal.demo --days 30 --spike-day 0 --spike-multiplier 5 --reset
python manage.py detect_anomalies
```

Puis ouvrir `http://127.0.0.1:8000/dashboard/` -> la bannière d'alerte doit
apparaître automatiquement au-dessus des KPIs.

## Prochaine étape (Semaine 4)

Finalisation : correction des derniers détails d'interface, données de
démonstration propres, dépôt GitHub, rapport de stage complet et support de
présentation PowerPoint.
