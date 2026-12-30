-- 1/3 · pgAdmin > base postgres > Query Tool
-- Utiliser un compte autorisé à créer une base. Activer Auto commit.
-- Exécuter ce fichier SEUL (F5), sans BEGIN ni COMMIT.
-- Si formation_db existe déjà, ne pas relancer cette commande.

CREATE DATABASE formation_db
    WITH TEMPLATE = template0
         ENCODING = 'UTF8';

-- Actualiser Databases, puis ouvrir un NOUVEL outil de requête sur formation_db.
-- Y exécuter 02_schema.sql. Le fichier 03_demo.sql est facultatif.
