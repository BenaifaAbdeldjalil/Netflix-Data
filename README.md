
# MovieLens – Pipeline de transformation avec dbt et Snowflake

Projet de data engineering qui charge les données brutes MovieLens depuis S3 vers Snowflake, puis les transforme avec dbt (staging, dimensions, faits, marts).

## Sommaire
1. Architecture
2. Prérequis
3. Configuration de Snowflake
4. Chargement des données brutes
5. Installation de l'environnement dbt
6. Configuration du profil dbt
7. Initialisation et structure du projet
8. Configuration de `dbt_project.yml`
9. Commandes dbt utiles
10. Sécurité et bonnes pratiques
11. Dépannage

---

## 1. Architecture

S3 (CSV) → Snowflake Stage → MOVIELENS.RAW (tables brutes)
↓ dbt
staging (vues) → dim (tables) → fct (incremental) → mart (tables)

| Couche   | Matérialisation | Rôle                                  |
|----------|-----------------|---------------------------------------|
| RAW      | tables          | Données brutes chargées depuis S3     |
| staging  | view            | Nettoyage et renommage des colonnes   |
| dim      | table           | Tables de dimensions                  |
| fct      | incremental     | Tables de faits (chargement par lots)|
| mart     | table           | Tables prêtes pour l'analyse          |

## 2. Prérequis

- Un compte Snowflake avec accès au rôle `ACCOUNTADMIN`
- Python 3.9 ou supérieur et `pip`
- `virtualenv` (`pip install virtualenv`)
- Accès au bucket S3 `s3://netflixmoviedata` (public, ou clés AWS valides)
- Git (recommandé)

## 3. Configuration de Snowflake

Exécutez ce script dans une feuille SQL Snowflake (Worksheet).

```sql
-- 3.1 Rôle, warehouse, utilisateur
USE ROLE ACCOUNTADMIN;

CREATE ROLE IF NOT EXISTS TRANSFORM;
GRANT ROLE TRANSFORM TO ROLE ACCOUNTADMIN;

CREATE WAREHOUSE IF NOT EXISTS COMPUTE_WH;
GRANT OPERATE ON WAREHOUSE COMPUTE_WH TO ROLE TRANSFORM;

CREATE USER IF NOT EXISTS dbt
  PASSWORD = '<MOT_DE_PASSE_FORT>'
  LOGIN_NAME = 'dbt'
  MUST_CHANGE_PASSWORD = FALSE
  DEFAULT_WAREHOUSE = 'COMPUTE_WH'
  DEFAULT_ROLE = TRANSFORM
  DEFAULT_NAMESPACE = 'MOVIELENS.RAW'
  COMMENT = 'Utilisateur dbt pour la transformation des données';

ALTER USER dbt SET TYPE = LEGACY_SERVICE;
GRANT ROLE TRANSFORM TO USER dbt;

-- 3.2 Base et schéma
CREATE DATABASE IF NOT EXISTS MOVIELENS;
CREATE SCHEMA IF NOT EXISTS MOVIELENS.RAW;

-- 3.3 Permissions
GRANT ALL ON WAREHOUSE COMPUTE_WH TO ROLE TRANSFORM;
GRANT ALL ON DATABASE MOVIELENS TO ROLE TRANSFORM;
GRANT ALL ON ALL SCHEMAS IN DATABASE MOVIELENS TO ROLE TRANSFORM;
GRANT ALL ON FUTURE SCHEMAS IN DATABASE MOVIELENS TO ROLE TRANSFORM;
GRANT ALL ON ALL TABLES IN DATABASE MOVIELENS TO ROLE TRANSFORM;
GRANT ALL ON FUTURE TABLES IN DATABASE MOVIELENS TO ROLE TRANSFORM;
```

Explication des éléments clés :
- `TRANSFORM` : rôle utilisé par dbt, avec des droits limités au projet.
- `dbt` : utilisateur de service (`LEGACY_SERVICE`) qui se connecte avec un mot de passe.
- `FUTURE ...` : les objets créés plus tard par dbt héritent automatiquement des droits.

## 4. Chargement des données brutes

```sql
USE WAREHOUSE COMPUTE_WH;
USE DATABASE MOVIELENS;
USE SCHEMA RAW;

CREATE OR REPLACE STAGE netflixstage
  URL = 's3://netflixmoviedata'
  CREDENTIALS = (AWS_KEY_ID = '<AWS_KEY_ID>' AWS_SECRET_KEY = '<AWS_SECRET_KEY>');
```

Si le bucket est public, supprimez la ligne `CREDENTIALS`.

Le script charge six tables, chacune avec `COPY INTO ... FILE_FORMAT = (TYPE='CSV' SKIP_HEADER=1 FIELD_OPTIONALLY_ENCLOSED_BY='"')` :

| Table               | Fichier source       | Colonnes                                  |
|---------------------|----------------------|-------------------------------------------|
| raw_movies          | movies.csv           | movieId, title, genres                    |
| raw_ratings         | ratings.csv          | userId, movieId, rating, timestamp        |
| raw_tags            | tags.csv             | userId, movieId, tag, timestamp           |
| raw_genome_scores   | genome-scores.csv    | movieId, tagId, relevance                 |
| raw_genome_tags     | genome-tags.csv      | tagId, tag                                |
| raw_links           | links.csv            | movieId, imdbId, tmdbId                   |

Exemple :

```sql
CREATE OR REPLACE TABLE raw_movies (
  movieId INTEGER, title STRING, genres STRING
);
COPY INTO raw_movies
FROM '@netflixstage/movies.csv'
FILE_FORMAT = (TYPE = 'CSV' SKIP_HEADER = 1 FIELD_OPTIONALLY_ENCLOSED_BY = '"');
```

`raw_tags` utilise aussi `ON_ERROR = 'CONTINUE'`, qui ignore les lignes invalides au lieu d'arrêter le chargement.

Vérification :

```sql
SELECT 'raw_movies' AS t, COUNT(*) FROM raw_movies
UNION ALL SELECT 'raw_ratings', COUNT(*) FROM raw_ratings
UNION ALL SELECT 'raw_tags', COUNT(*) FROM raw_tags;
```

## 5. Installation de l'environnement dbt

### Windows
```bash
mkdir course && cd course
virtualenv venv
venv\Scripts\activate
mkdir %userprofile%\.dbt
```

### macOS / Linux
```bash
mkdir course && cd course
virtualenv venv
. venv/bin/activate
mkdir ~/.dbt
```

### Installation (tous systèmes)
```bash
pip install dbt-snowflake==1.9.0
dbt --version
```

## 6. Configuration du profil dbt

Créez le fichier `~/.dbt/profiles.yml` (Windows : `%userprofile%\.dbt\profiles.yml`).

```yaml
<nom_du_projet>:
  target: dev
  outputs:
    dev:
      type: snowflake
      account: <identifiant_de_compte>   # ex. xy12345.eu-west-1
      user: dbt
      password: "{{ env_var('DBT_PASSWORD') }}"
      role: TRANSFORM
      warehouse: COMPUTE_WH
      database: MOVIELENS
      schema: DEV
      threads: 4
```

Définissez le mot de passe dans une variable d'environnement plutôt qu'en clair :

```bash
# macOS / Linux
export DBT_PASSWORD='<MOT_DE_PASSE_FORT>'
# Windows (PowerShell)
$env:DBT_PASSWORD = '<MOT_DE_PASSE_FORT>'
```

Le nom en tête du fichier doit correspondre à la clé `profile:` de `dbt_project.yml`.

## 7. Initialisation et structure du projet

```bash
dbt init <nom_du_projet>
cd <nom_du_projet>
dbt debug        # teste la connexion à Snowflake
```

Structure recommandée :
models/
├── staging/ # vues : 1 modèle par table RAW (stg_movies, stg_ratings...)
├── dim/ # dimensions (dim_movies, dim_users...)
├── fct/ # faits (fct_ratings...)
└── mart/ # tables finales pour l'analyse
snapshots/


Les modèles de staging sont des vues. Ils lisent les tables RAW via `source()`, par exemple :

```sql
-- models/staging/stg_movies.sql
WITH src AS (
    SELECT * FROM {{ source('movielens', 'raw_movies') }}
)
SELECT
    movieId AS movie_id,
    title,
    genres
FROM src
```

## 8. Configuration de `dbt_project.yml`

Les clés se placent sous `models: <nom_du_projet>:`.

```yaml
models:
  <nom_du_projet>:
    staging:
      +materialized: view
    dim:
      +materialized: table
      # +schema: dim
    # fct:
    #   +materialized: incremental
    #   +schema: fct
    # mart:
    #   +materialized: table
    #   +schema: mart

# snapshots:
#   +schema: snapshots
```

Décommentez les blocs `fct`, `mart` et `snapshots` au fur et à mesure que vous créez ces couches.

## 9. Commandes dbt utiles

| Commande                    | Effet                                        |
|-----------------------------|----------------------------------------------|
| `dbt debug`                 | Vérifie la connexion et la configuration     |
| `dbt run`                   | Exécute tous les modèles                     |
| `dbt run --select dim`      | Exécute uniquement le dossier `dim`          |
| `dbt run --full-refresh`    | Reconstruit les modèles incrementals         |
| `dbt test`                  | Lance les tests de qualité                   |
| `dbt snapshot`              | Exécute les snapshots                        |
| `dbt docs generate && dbt docs serve` | Génère et affiche la documentation |

## 10. Sécurité et bonnes pratiques

- Ne commitez jamais de mot de passe ni de clés AWS. Ajoutez `profiles.yml` et `.env` au `.gitignore`.
- Remplacez le mot de passe de l'utilisateur `dbt` par une authentification par paire de clés.
- Pour S3, préférez une `STORAGE INTEGRATION` aux clés AWS en clair.
- Utilisez `CREATE OR REPLACE TABLE` avec prudence : cela écrase les données existantes.
- Le fichier s'appelle `dbt_project.yml`, et non `.yaml`.
- Suspendez le warehouse quand il est inutilisé : `ALTER WAREHOUSE COMPUTE_WH SET AUTO_SUSPEND = 60;`

## 11. Dépannage

| Problème                                   | Cause probable / solution                                           |
|--------------------------------------------|----------------------------------------------------------------------|
| `dbt debug` échoue sur la connexion        | Mauvais `account`, mot de passe ou rôle dans `profiles.yml`          |
| `Insufficient privileges`                  | Relancez les `GRANT` de la section 3 avec `ACCOUNTADMIN`             |
| `COPY INTO` renvoie une erreur d'accès S3  | Bucket privé : fournissez des clés valides ou une storage integration |
| Lignes manquantes dans `raw_tags`          | `ON_ERROR = 'CONTINUE'` ignore les lignes invalides                  |
| Le modèle `fct` ne se met pas à jour       | Vérifiez la logique `is_incremental()` ou utilisez `--full-refresh`  |
| `Profile not found`                        | Le nom du profil ne correspond pas à `profile:` dans `dbt_project.yml` |

