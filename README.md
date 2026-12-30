# PyForma · Application locale de formation Python

Le projet utilise Flask, SQLAlchemy, Psycopg 3 et PostgreSQL 19. Les écrans, les ressources graphiques et les scripts sont servis localement. Aucune fonctionnalité d’envoi de courriels n’est activée.

## Utiliser l’installation déjà prête

1. Ouvrir le dossier `C:\application de formation interactive` dans l’Explorateur Windows.
2. Double-cliquer sur `Demarrer.cmd`. Si l’application répond déjà, le lanceur ouvre la page existante. Sinon il lance le serveur local, puis le navigateur. L’adresse est [http://127.0.0.1:5000/](http://127.0.0.1:5000/).
3. Garder la fenêtre du serveur ouverte. Pour arrêter un serveur lancé depuis cette fenêtre, utiliser **Ctrl+C**. Le service PostgreSQL 19 doit être actif.
4. Choisir l’un des trois accès ci-dessous. Il n’existe aucun mot de passe partagé par défaut. Le compte de connexion à PostgreSQL est réservé au programme.

| Accès | Première utilisation | Fonctionnalités |
|---|---|---|
| Apprenant | [S’inscrire](http://127.0.0.1:5000/inscription) avec un nom, une adresse e-mail et un mot de passe d’au moins 10 caractères. | Cours, exercices, quiz, historique, suivi et téléchargements. |
| Formateur | Ouvrir `Creer-formateur.cmd`, choisir le nom, l’adresse et un mot de passe d’au moins 12 caractères, puis [se connecter](http://127.0.0.1:5000/connexion). | Tableau de bord du groupe, suivi individuel, accès des apprenants, règles des modules, banque de questions, exports. |
| Démonstration | Ouvrir `Activer-demo.cmd` et choisir un numéro de 1 à 10. Définir le mot de passe local puis [se connecter](http://127.0.0.1:5000/connexion) avec l’identifiant affiché. | Reprendre un profil fictif sans effacer son historique. L’activation n’est possible qu’une fois par profil. |

Les mots de passe saisis dans la console ne s’affichent pas pendant la frappe. Les commandes de création de formateur et d’activation sont réservées à la personne disposant d’un accès local au dossier et à ses paramètres.

## Se repérer dans PyForma

- **Accueil** — Ouvrir un dossier avec « Aperçu du module » pour consulter l’exercice, les prérequis et le seuil de réussite. Sur téléphone, le bouton de menu donne accès à la navigation.
- **Mon espace** — Reprendre une tentative ouverte, consulter les essais restants et télécharger son bilan CSV. Le bouton « Certificat PDF » apparaît après validation des modules obligatoires.
- **Cours** — Lire l’exemple Python, le copier si le navigateur l’autorise, puis ouvrir la solution de l’exercice.
- **Quiz** — Utiliser les numéros pour rejoindre une question. Le bleu indique une réponse sélectionnée. Attendre « Réponses enregistrées » avant de quitter la page. Si une sauvegarde échoue, vérifier la connexion et utiliser « Réessayer l’enregistrement ». La validation finale est définitive.
- **Historique** — Consulter les notes par compétence et les corrigés, ou reprendre une tentative.
- **Vue d’ensemble du formateur** — Comparer les validations des modules et les moyennes par compétence. La recherche accepte les mots sans accents. Les filtres et les volets ouverts figurent dans l’adresse de la page.
- **Modules et questions** — Enregistrer les paramètres de chaque module séparément. Pour créer ou modifier une question, saisir trois propositions différentes et sélectionner le cercle de la bonne réponse.

La sauvegarde en cours de quiz et les filtres instantanés utilisent JavaScript. Les polices DM Sans et JetBrains Mono sont fournies localement avec leurs licences dans `app/static/fonts/`.

## Créer et modifier des modules

Avec un compte formateur, ouvrir [Modules](http://127.0.0.1:5000/admin/modules).

1. Choisir **Ajouter un module**. Renseigner le titre et le contenu du cours. Un sous-titre, un exemple Python, un exercice et sa solution peuvent compléter la leçon. Le code est affiché sans être exécuté.
2. Définir les compétences, à raison d’une par ligne. Si le champ reste vide, le titre sert de compétence. Choisir le nombre de questions tirées par compétence, le seuil, le maximum d’essais et les prérequis. Le nombre de questions et les compétences sont fixés à la création pour conserver la cohérence des tirages.
3. Vérifier le rendu avec **Aperçu apprenant**, puis sélectionner **Créer le module**. La leçon devient accessible immédiatement aux apprenants qui satisfont aux prérequis. Les nouveaux modules sont facultatifs pour le certificat. Les trois modules initiaux restent obligatoires.
4. Dans la liste, choisir **Ajouter une question** pour la compétence souhaitée. Le quiz s’active quand chaque compétence dispose d’assez de questions. Un module sans quiz prêt ne peut pas servir de prérequis. La consultation du cours ne consomme aucun essai.
5. Pour retoucher une leçon existante, cliquer sur **Modifier le contenu**, puis **Enregistrer les modifications**. Les questions, notes, essais et certificats sont conservés. **Paramètres et prérequis** permet de régler le seuil, le nombre d’essais et les conditions d’accès séparément.

Les leçons créées ou modifiées sont enregistrées dans PostgreSQL sous forme de documents JSON versionnés dans `modules.contenu`. Aucun script de migration n’est nécessaire. Jusqu’à leur première modification, les trois cours fournis associent leur exercice en base au contenu initial de `app/services/lessons.py`.

## Démonstration en cinq minutes

| Profil | Identifiant | Ce qu’il permet de vérifier |
|---|---|---|
| A01 | `a01@example.invalid` | Parcours réussi. Télécharger deux fois le PDF et comparer l’identifiant unique. |
| A06 | `a06@example.invalid` | Module 1 en cours. L’accès au module 2 est verrouillé, y compris par URL directe. |
| A08 | `a08@example.invalid` | Trois échecs au module 3. Le bilan CSV reste disponible sans certificat ni nouvel essai. |
| A09 | `a09@example.invalid` | Troisième tentative du module 2 avec deux réponses sauvegardées. Reprendre l’essai, changer une réponse et attendre la confirmation d’enregistrement avant de se déconnecter. |

Dans l’espace formateur, cliquer sur le nom d’un apprenant pour consulter sa progression, ses tentatives, ses réponses et ses notes par compétence. Les dix profils sont visibles dans les statistiques, même avant activation. Les exercices réalisés après activation modifient réellement la progression du profil.

## Règles appliquées

- Trois modules obligatoires, six compétences et trente questions à choix unique au départ.
- Trois questions par compétence pour chaque quiz initial. La graine est conservée avec le tirage. La reprise relit les identifiants et l’ordre enregistrés.
- La note vaut 100 fois la somme des poids des réponses justes divisée par la somme des poids de toutes les questions tirées. Les questions sans réponse comptent pour zéro. Une confirmation est demandée en cas de soumission incomplète.
- Le seuil initial est de 70 % et le maximum de trois essais par module. L’ouverture réserve un essai. Reprendre une tentative en cours conserve cet essai.
- Les contrôles de progression, la correction et la délivrance de l’UUID sont liés aux déclencheurs PostgreSQL. Les réponses des quiz terminés sont figées. La modification d’une question crée une autre version pour les prochains quiz.
- La validation de tous les modules requis crée le certificat en base. Le premier téléchargement génère et met en cache le fichier dans `instance/certificates`, hors du dossier public. Le téléchargement suivant conserve son UUID. Le bilan CSV est encodé en UTF-8 et utilise le point-virgule comme séparateur. Il fournit le détail par tentative et compétence.

## Organisation des fichiers

| Chemin | Rôle |
|---|---|
| `app/__init__.py`, `app/config.py`, `app/extensions.py` | Fabrique Flask, variables d’environnement, connexion et extensions. |
| `app/models/` | Correspondances avec les dix tables du schéma public. |
| `app/blueprints/` | Contrôleurs auth, courses, quiz, dashboard, admin et exports. |
| `app/services/` | Contenu des leçons, tirage, progression, tentatives, indicateurs, export CSV et rendu PDF. |
| `app/templates/`, `app/static/` | Pages Jinja, feuilles de style, JavaScript, polices et illustrations PNG et SVG locales. |
| `data/` | Scripts SQL et instantanés JSON du jeu fictif. PostgreSQL est la source utilisée à l’exécution. |
| `migrations/` | Environnement Flask-Migrate pour les évolutions futures. Les scripts SQL constituent le schéma initial. |
| `tests/` | Tests Flask exécutés sur un serveur PostgreSQL temporaire. |
| `instance/certificates/` | Cache privé des certificats. |

## Vérifications depuis PowerShell

Depuis le dossier du projet, cette commande indique le nom de la base, le rôle et les effectifs sans révéler de mot de passe.

```powershell
.\.venv\Scripts\python.exe -m flask --app run verifier-base
```

Pour exécuter les tests sans modifier les données de `formation_db`, utiliser le lanceur isolé. Il démarre PostgreSQL sur un autre port avec un répertoire temporaire, initialise `formation_test`, lance pytest et arrête cette instance. Si les exécutables sont ailleurs, définir `PG_BIN` avant le lancement.

```powershell
.\.venv\Scripts\python.exe -X utf8 tests\run_isolated.py
```

## Installation sur un autre poste Windows

Cette section concerne uniquement une copie neuve. Sur le poste déjà configuré, utiliser directement `Demarrer.cmd`.

1. Installer Python 3.13 et PostgreSQL 19. Ouvrir PowerShell dans le dossier extrait.
2. Créer et préparer l’environnement.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item -LiteralPath .env.example -Destination .env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

3. Dans pgAdmin, exécuter `data/01_creer_base.sql` seul depuis la base `postgres`. Ouvrir un nouvel éditeur sur `formation_db` et y exécuter `data/02_schema.sql`, puis `data/03_demo.sql` pour charger le contenu et les parcours fictifs. Chaque script doit être exécuté en entier.
4. Exécuter `data/droits.sql` dans `formation_db` pour créer le rôle limité `formation_app` sur le nouveau serveur. Lui attribuer un mot de passe dans les propriétés du rôle. Si le rôle existe déjà, faire contrôler les droits nécessaires avant l’installation.
5. Inscrire la valeur aléatoire générée à l’étape 2 dans `SECRET_KEY` et renseigner `DATABASE_URL` avec le mot de passe du rôle, encodé pour une URL. Le fichier `.env` reste privé. L’archive ne contient ni les secrets de l’installation locale ni les PDF d’utilisateurs.
6. Vérifier la connexion et lancer `Demarrer.cmd`.

Le mode livré écoute uniquement sur la boucle locale de l’ordinateur. Les règles CSS, les graphiques en barres et les scripts sont intégrés à l’application. Aucun CDN n’est nécessaire pour utiliser les écrans. Une mise en ligne publique demanderait une configuration de déploiement dédiée.
