# Site de démo — Atelier Amal

Site vitrine factice (3 pages) utilisé uniquement pour tester le tracking
de bout en bout : navigateur réel -> `tracker.js` -> `POST /api/track/` ->
PostgreSQL.

## Étape 1 — Lancer le backend Django (voir package Semaine 1)

```bash
cd smart_web_analytics
python manage.py runserver
```

## Étape 2 — Créer le site suivi et récupérer sa tracking_key

```bash
python manage.py shell -c "
from tracking.models import Website
w, _ = Website.objects.get_or_create(domain='atelier-amal.demo', defaults={'name': 'Atelier Amal'})
print(w.tracking_key)
"
```

Copie l'UUID affiché.

## Étape 3 — Configurer le site de démo

Dans les 3 fichiers HTML (`index.html`, `services.html`, `contact.html`),
remplace `REMPLACER_PAR_LA_TRACKING_KEY` par l'UUID obtenu à l'étape 2.

```bash
sed -i 's/REMPLACER_PAR_LA_TRACKING_KEY/<TON_UUID>/' *.html
```

## Étape 4 — Servir le site de démo

```bash
python -m http.server 8080
```

Ouvre `http://127.0.0.1:8080/index.html`, navigue entre les pages
(Accueil, Services, Contact), puis quitte ou change de page — le script
envoie l'événement au moment où tu quittes la page (`beforeunload`).

## Étape 5 — Vérifier la persistance

```bash
python manage.py shell -c "
from tracking.models import Visitor, PageVisit
print('Visiteurs :', Visitor.objects.count())
print('Pages vues :', PageVisit.objects.count())
for pv in PageVisit.objects.all():
    print(pv.visitor.device, pv.visitor.browser, pv.page, pv.duration)
"
```

Ou plus simplement via l'admin Django : `http://127.0.0.1:8000/admin/`.

## Note

`http://127.0.0.1:8000` est en dur dans `data-tracking-key`/`src` du script.
Si le backend tourne ailleurs, adapte l'URL dans chaque fichier HTML.
