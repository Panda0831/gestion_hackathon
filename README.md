# ESMIA HackHub — Prototype de gestion des hackathons internes

**Livrable 2 — Prototype (L3 SIO, ESMIA Innovation).**
Plateforme web qui centralise l'organisation des hackathons internes : publication
des événements, inscriptions des équipes, autorisations parentales, budget et
restauration, suivi des présences et compétition CTF.

Le projet est réalisé avec **Django 5** et une base **SQLite**. Aucun service externe
n'est nécessaire : tout tourne en local pour la démonstration.

---

## 1. Prérequis

- **Python 3.10 ou supérieur** (testé avec Python 3.13)
- **pip** et, de préférence, un environnement virtuel
- Aucun serveur de base de données à installer (SQLite est inclus avec Python)

Vérifier la version de Python :

```bash
python3 --version
```

---

## 2. Installation

Depuis la racine du dépôt :

```bash
cd gestion_hackathon
```

### 2.1 Créer et activer un environnement virtuel (recommandé)

```bash
python3 -m venv .venv
source .venv/bin/activate        # Linux / macOS
# .venv\Scripts\activate         # Windows (PowerShell)
```

### 2.2 Installer les dépendances

```bash
pip install -r requirements.txt
```

Les dépendances sont :

- `Django==5.2.19` — framework web
- `reportlab>=4.0` — génération des autorisations parentales en PDF

---

## 3. Lancer le projet

Toujours depuis `gestion_hackathon/` :

```bash
# 1. Créer les tables de la base SQLite
python3 manage.py migrate

# 2. Charger le jeu de données de démonstration (idempotent)
python3 manage.py seed_demo

# 3. Démarrer le serveur de développement
python3 manage.py runserver
```

Ouvrir ensuite : **<http://127.0.0.1:8000/>**

Pour arrêter le serveur : `Ctrl+C`.

> `seed_demo` peut être relancé sans risque : il met à jour les données existantes
> au lieu de les dupliquer.

---

## 4. Comptes de démonstration

Mot de passe commun : **`esmia2026`**

| Compte | Rôle | Accès |
| --- | --- | --- |
| `tojo` | Organisateur / responsable SIO | espace organisation + `/admin/` |
| `lauren` | Étudiante (cheffe d'équipe) | espace étudiant |
| `kanto` | Étudiant mineur | autorisation parentale |
| `ryan`, `mullane`, `daniella`, `fanamby` | Étudiants | espace étudiant |

La page de connexion propose aussi un **accès démo en un clic** pour chaque compte,
sans saisir de mot de passe.

---

## 5. Parcours de démonstration conseillé

1. **Organisateur** (`tojo`) : créer un événement, valider une équipe, consulter
   le budget, le plan de repas et la feuille d'appel.
2. **Étudiante** (`lauren`) : consulter l'équipe « Les ByteMe », jouer au CTF,
   lire les notifications.
3. **Étudiant mineur** (`kanto`) : télécharger l'autorisation parentale en PDF.
4. **Organisateur** : marquer l'autorisation comme reçue et vérifier la notification.

---

## 6. Ce que couvre le prototype

### Côté étudiant

- Consultation des hackathons, du programme, des repas et des règles.
- Inscription en ligne : création d'équipe, adhésion par code, ajout de membres.
- Suivi de l'équipe et de la validation par l'organisation.
- Notifications automatiques (nouvel événement, validation, autorisation…).
- Téléchargement de l'**autorisation parentale en PDF** (mineurs).
- Compétition **CTF** : épreuves, soumission de flags, classement en temps réel.
- Gestion du profil (NIE, régime alimentaire, tuteur…).

### Côté organisateur

- Tableau de bord global et par événement.
- Création / modification d'un hackathon.
- Validation ou refus des inscriptions d'équipes (avec notification).
- Liste des participants, export **CSV**.
- **Budget** logistique et restauration recalculé automatiquement.
- Plan de **repas** et répartition des régimes alimentaires.
- Feuilles d'**appel** et suivi présents / absents / retards.
- Gestion des **épreuves CTF** et classement.
- Gestion du **programme**.
- Envoi de **notifications** aux participants.
- Suivi des **autorisations parentales** et génération des PDF.

### Administration Django

L'interface `/admin/` est disponible avec le compte `tojo` pour manipuler
directement toutes les données.

---

## 7. Routes principales

| URL | Description |
| --- | --- |
| `/` | Accueil public |
| `/hackathons/` | Liste des hackathons |
| `/connexion/` | Connexion |
| `/inscription/` | Création d'un compte étudiant |
| `/tableau-de-bord/` | Espace personnel |
| `/hackathons/<id>/inscription/` | Inscription à un événement |
| `/hackathons/<id>/mon-equipe/` | Gestion de son équipe |
| `/hackathons/<id>/ctf/` | Arène CTF |
| `/notifications/` | Centre de notifications |
| `/profil/` | Profil étudiant |
| `/organisation/` | Tableau de bord organisateur |
| `/admin/` | Administration Django |

---

## 8. Structure du projet

```
gestion_hackathon/
├── gestion_hackathon/        # configuration Django (settings, urls)
├── hackathon/
│   ├── models.py             # Profils, Hackathons, Équipes, Repas, CTF…
│   ├── views.py              # logique des parcours étudiant et organisateur
│   ├── forms.py              # formulaires
│   ├── urls.py               # routes
│   ├── pdf_utils.py          # génération de l'autorisation parentale
│   ├── admin.py              # interface d'administration
│   ├── templatetags/         # icônes SVG et filtres de template
│   └── management/commands/seed_demo.py
├── templates/                # pages HTML
├── static/                   # CSS / JS
├── requirements.txt
└── manage.py
```

---

## 9. Vérifications et maintenance

### Vérifier la configuration Django

```bash
python3 manage.py check
```

### Vérifier que les pages répondent

```bash
python3 manage.py runserver
```

Puis ouvrir les routes principales listées à la section 7.

### Repartir d'une base propre

La base `db.sqlite3` et les migrations sont locales et non versionnées. Pour
réinitialiser complètement la démonstration :

```bash
rm db.sqlite3
python3 manage.py migrate
python3 manage.py seed_demo
```

> Attention : cette opération supprime toutes les données saisies localement.

### Changer de port

Si le port `8000` est déjà utilisé :

```bash
python3 manage.py runserver 8001
```

Puis ouvrir <http://127.0.0.1:8001/>.

---

## 10. Problèmes fréquents

| Symptôme | Solution |
| --- | --- |
| `ModuleNotFoundError: No module named 'django'` | Activer l'environnement virtuel puis `pip install -r requirements.txt` |
| `no such table: hackathon_hackathon` | Lancer `python3 manage.py migrate` |
| Les données de démo sont absentes | Lancer `python3 manage.py seed_demo` |
| `That port is already in use` | Choisir un autre port (`runserver 8001`) ou arrêter le processus sur le port 8000 |
| Erreur lors du téléchargement d'un PDF | Vérifier que `reportlab` est bien installé (`pip install -r requirements.txt`) |
| Les styles ne s'affichent pas | Vérifier que le serveur tourne et recharger avec `Ctrl+Shift+R` |

---

## 11. Notes

- Les données générées par `seed_demo` sont **fictives** et servent uniquement à la démonstration.
- `db.sqlite3`, `__pycache__/`, `.venv/` et `staticfiles/` sont ignorés par Git.
- Le projet est un prototype académique : `DEBUG = True` et `ALLOWED_HOSTS = ["*"]`
  conviennent au développement local, pas à une mise en production.
