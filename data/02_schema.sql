-- 2/3 · pgAdmin > formation_db > Query Tool > F5 (tout le fichier).
-- PostgreSQL 19, sans extension. Installation initiale, une seule fois.
-- Le compte exécutant devient propriétaire des objets. Aucune donnée n'est supprimée.
-- Si une erreur interrompt le script, exécuter ROLLBACK dans cet onglet avant de réessayer.

BEGIN;
SET LOCAL search_path = public, pg_temp;

DO $$
BEGIN
    IF current_database() <> 'formation_db' THEN
        RAISE EXCEPTION 'Ouvrez un nouvel outil de requête sur formation_db. Base actuelle : %', current_database();
    END IF;
END $$;

-- 1. Comptes, cours et compétences
CREATE TABLE users (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nom text NOT NULL CHECK (btrim(nom) <> ''),
    email text NOT NULL CHECK (email = btrim(email) AND email <> ''),
    mot_de_passe_hache text,
    role text NOT NULL DEFAULT 'apprenant' CHECK (role IN ('apprenant', 'formateur')),
    actif boolean NOT NULL DEFAULT true,
    CONSTRAINT compte_actif_avec_mot_de_passe CHECK
        (NOT actif OR NULLIF(btrim(mot_de_passe_hache), '') IS NOT NULL)
);
CREATE UNIQUE INDEX users_email_unique ON users (lower(email));

CREATE TABLE modules (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code text NOT NULL UNIQUE,
    titre text NOT NULL,
    contenu text NOT NULL DEFAULT '',
    obligatoire boolean NOT NULL DEFAULT true,
    seuil numeric(5,2) NOT NULL DEFAULT 70 CHECK (seuil BETWEEN 0 AND 100),
    max_tentatives integer NOT NULL DEFAULT 3 CHECK (max_tentatives > 0),
    questions_par_competence integer NOT NULL DEFAULT 3 CHECK (questions_par_competence > 0)
);

CREATE TABLE prerequisites (
    module_id integer NOT NULL REFERENCES modules(id),
    prerequis_id integer NOT NULL REFERENCES modules(id),
    PRIMARY KEY (module_id, prerequis_id),
    CHECK (module_id <> prerequis_id)
);

CREATE FUNCTION verifier_cycle() RETURNS trigger LANGUAGE plpgsql
SET search_path = pg_catalog, public, pg_temp AS $$
BEGIN
    IF EXISTS (
        WITH RECURSIVE parents(id) AS (
            SELECT NEW.prerequis_id
            UNION
            SELECT p.prerequis_id FROM prerequisites p JOIN parents a ON p.module_id = a.id
        )
        SELECT 1 FROM parents WHERE id = NEW.module_id
    ) THEN
        RAISE EXCEPTION 'Cycle de prérequis interdit.';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER prerequisites_sans_cycle AFTER INSERT OR UPDATE ON prerequisites
FOR EACH ROW EXECUTE FUNCTION verifier_cycle();

CREATE TABLE skills (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    module_id integer NOT NULL REFERENCES modules(id),
    libelle text NOT NULL,
    conseil text NOT NULL DEFAULT '',
    UNIQUE (module_id, libelle)
);

CREATE TABLE questions (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    skill_id integer NOT NULL REFERENCES skills(id),
    enonce text NOT NULL,
    poids numeric(8,2) NOT NULL DEFAULT 1 CHECK (poids > 0 AND poids <> 'NaN'::numeric),
    explication text NOT NULL,
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    active boolean NOT NULL DEFAULT true
);
CREATE INDEX questions_par_competence ON questions(skill_id);

CREATE TABLE choices (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    question_id integer NOT NULL REFERENCES questions(id),
    texte text NOT NULL,
    correct boolean NOT NULL DEFAULT false,
    UNIQUE (question_id, texte)
);
CREATE UNIQUE INDEX une_solution_maximum ON choices(question_id) WHERE correct;

-- 2. Historique des quiz. Le numéro et le seuil sont fixés à l'ouverture.
CREATE TABLE attempts (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id integer NOT NULL REFERENCES users(id),
    module_id integer NOT NULL REFERENCES modules(id),
    numero integer NOT NULL CHECK (numero > 0),
    graine bigint NOT NULL,
    statut text NOT NULL DEFAULT 'en_cours' CHECK (statut IN ('en_cours','reussie','echouee')),
    seuil_applique numeric(5,2) NOT NULL CHECK (seuil_applique BETWEEN 0 AND 100),
    score numeric CHECK (score BETWEEN 0 AND 100),
    debut timestamptz NOT NULL DEFAULT clock_timestamp(),
    fin timestamptz,
    UNIQUE (user_id, module_id, numero),
    CHECK ((statut = 'en_cours' AND fin IS NULL AND score IS NULL)
        OR (statut <> 'en_cours' AND fin IS NOT NULL AND score IS NOT NULL AND fin >= debut))
);
CREATE UNIQUE INDEX un_essai_ouvert ON attempts(user_id, module_id) WHERE statut = 'en_cours';
CREATE UNIQUE INDEX une_reussite ON attempts(user_id, module_id) WHERE statut = 'reussie';

CREATE TABLE attempt_questions (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    attempt_id integer NOT NULL REFERENCES attempts(id),
    question_id integer NOT NULL REFERENCES questions(id),
    position integer NOT NULL CHECK (position > 0),
    poids_applique numeric(8,2) NOT NULL CHECK (poids_applique > 0),
    UNIQUE (attempt_id, question_id),
    UNIQUE (attempt_id, position)
);
CREATE INDEX tirages_par_question ON attempt_questions(question_id);

CREATE TABLE answers (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    attempt_question_id integer NOT NULL UNIQUE REFERENCES attempt_questions(id),
    choice_id integer NOT NULL REFERENCES choices(id),
    date_sauvegarde timestamptz NOT NULL DEFAULT clock_timestamp()
);

CREATE TABLE certificates (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id integer NOT NULL UNIQUE REFERENCES users(id),
    uuid uuid NOT NULL UNIQUE DEFAULT gen_random_uuid(),
    date_emission timestamptz NOT NULL DEFAULT clock_timestamp(),
    chemin_pdf text  -- NULL tant que Flask n'a pas généré le fichier PDF.
);

-- 3. Progression. Les routes Flask doivent aussi contrôler l'accès aux pages.
CREATE VIEW v_progression AS
SELECT u.id AS user_id, u.nom, m.id AS module_id, m.code, m.titre, m.obligatoire,
       m.seuil, m.max_tentatives, t.nb_essais, t.meilleure_note, t.essai_ouvert,
       CASE WHEN t.valide THEN 'valide'
            WHEN EXISTS (
                SELECT 1 FROM prerequisites p
                WHERE p.module_id = m.id AND NOT EXISTS (
                    SELECT 1 FROM attempts a WHERE a.user_id = u.id
                      AND a.module_id = p.prerequis_id AND a.statut = 'reussie'
                )
            ) THEN 'verrouille'
            WHEN t.essai_ouvert IS NOT NULL THEN 'en_cours'
            WHEN t.nb_essais >= m.max_tentatives THEN 'epuise'
            ELSE 'disponible' END AS etat
FROM users u CROSS JOIN modules m
CROSS JOIN LATERAL (
    SELECT count(*) AS nb_essais, bool_or(statut = 'reussie') AS valide,
           max(score) FILTER (WHERE fin IS NOT NULL) AS meilleure_note,
           max(id) FILTER (WHERE fin IS NULL) AS essai_ouvert
    FROM attempts WHERE user_id = u.id AND module_id = m.id
) t WHERE u.role = 'apprenant';

-- Un tirage est persistant. Pour reprendre, relire les lignes dans l'ordre de position.
CREATE FUNCTION verifier_tirage() RETURNS trigger LANGUAGE plpgsql
SET search_path = pg_catalog, public, pg_temp AS $$
DECLARE
    cible integer;
BEGIN
    IF TG_OP <> 'INSERT' THEN
        RAISE EXCEPTION 'Le tirage enregistré doit être conservé.';
    END IF;
    SELECT module_id INTO cible FROM attempts
    WHERE id = NEW.attempt_id AND statut = 'en_cours' FOR UPDATE;
    SELECT q.poids INTO NEW.poids_applique FROM questions q
    JOIN skills s ON s.id = q.skill_id
    WHERE q.id = NEW.question_id AND q.active AND s.module_id = cible
      AND EXISTS (SELECT 1 FROM choices WHERE question_id = q.id AND correct);
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Tentative fermée ou question non admissible pour ce module.';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER controler_tirage BEFORE INSERT OR UPDATE OR DELETE ON attempt_questions
FOR EACH ROW EXECUTE FUNCTION verifier_tirage();

-- Conserver les énoncés et les solutions utilisés. Désactiver puis créer une nouvelle
-- version de la question pour apporter une correction à un quiz déjà distribué.
CREATE FUNCTION proteger_banque() RETURNS trigger LANGUAGE plpgsql
SET search_path = pg_catalog, public, pg_temp AS $$
DECLARE
    cible integer;
BEGIN
    IF TG_TABLE_NAME = 'questions' THEN
        cible := OLD.id;
    ELSE
        IF TG_OP = 'UPDATE' AND OLD.question_id <> NEW.question_id THEN
            RAISE EXCEPTION 'Une proposition ne peut pas changer de question.';
        END IF;
        cible := CASE WHEN TG_OP = 'INSERT' THEN NEW.question_id ELSE OLD.question_id END;
    END IF;
    IF EXISTS (SELECT 1 FROM attempt_questions WHERE question_id = cible) THEN
        RAISE EXCEPTION 'Question déjà utilisée. Créez une nouvelle version.';
    END IF;
    IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER figer_question BEFORE UPDATE OF skill_id, enonce, explication, version ON questions
FOR EACH ROW EXECUTE FUNCTION proteger_banque();
CREATE TRIGGER figer_choix BEFORE INSERT OR UPDATE OR DELETE ON choices
FOR EACH ROW EXECUTE FUNCTION proteger_banque();

CREATE FUNCTION verifier_reponse() RETURNS trigger LANGUAGE plpgsql
SET search_path = pg_catalog, public, pg_temp AS $$
DECLARE
    cible integer;
    question_attendue integer;
BEGIN
    IF TG_OP = 'UPDATE' AND NEW.attempt_question_id <> OLD.attempt_question_id THEN
        RAISE EXCEPTION 'Une réponse ne peut pas changer de question.';
    END IF;
    cible := CASE WHEN TG_OP = 'DELETE' THEN OLD.attempt_question_id ELSE NEW.attempt_question_id END;
    SELECT aq.question_id INTO question_attendue
    FROM attempt_questions aq JOIN attempts a ON a.id = aq.attempt_id
    WHERE aq.id = cible AND a.statut = 'en_cours' FOR UPDATE OF a;
    IF NOT FOUND THEN RAISE EXCEPTION 'Tentative absente ou déjà terminée.'; END IF;
    IF TG_OP = 'DELETE' THEN RETURN OLD; END IF;
    IF NOT EXISTS (SELECT 1 FROM choices WHERE id = NEW.choice_id AND question_id = question_attendue) THEN
        RAISE EXCEPTION 'Ce choix ne correspond pas à la question posée.';
    END IF;
    NEW.date_sauvegarde := clock_timestamp();
    RETURN NEW;
END $$;
CREATE TRIGGER controler_reponse BEFORE INSERT OR UPDATE OR DELETE ON answers
FOR EACH ROW EXECUTE FUNCTION verifier_reponse();

-- 4. Correction pondérée. Une absence de réponse rapporte zéro point.
CREATE VIEW v_points AS
SELECT aq.attempt_id, q.skill_id, aq.poids_applique AS possibles,
       CASE WHEN c.correct THEN aq.poids_applique ELSE 0 END AS obtenus
FROM attempt_questions aq JOIN questions q ON q.id = aq.question_id
LEFT JOIN answers r ON r.attempt_question_id = aq.id
LEFT JOIN choices c ON c.id = r.choice_id;

CREATE VIEW v_resultats_competences AS
SELECT a.user_id, a.module_id, a.id AS attempt_id, s.id AS skill_id, s.libelle,
       sum(p.obtenus) AS points, sum(p.possibles) AS total,
       round(100 * sum(p.obtenus) / sum(p.possibles), 2) AS note,
       CASE WHEN 100 * sum(p.obtenus) >= a.seuil_applique * sum(p.possibles)
            THEN 'Compétence acquise' ELSE s.conseil END AS retour
FROM attempts a JOIN v_points p ON p.attempt_id = a.id JOIN skills s ON s.id = p.skill_id
WHERE a.fin IS NOT NULL GROUP BY a.id, s.id;

-- Ouvrir : INSERT INTO attempts(user_id,module_id,graine) VALUES (...) RETURNING *;
-- Soumettre : UPDATE attempts SET fin=clock_timestamp() WHERE id=... AND fin IS NULL RETURNING *;
CREATE FUNCTION gerer_tentative() RETURNS trigger LANGUAGE plpgsql
SET search_path = pg_catalog, public, pg_temp AS $$
DECLARE
    progression record;
    obtenus numeric;
    possibles numeric;
BEGIN
    IF TG_OP = 'INSERT' THEN
        PERFORM 1 FROM users WHERE id = NEW.user_id AND role = 'apprenant' FOR UPDATE;
        IF NOT FOUND THEN RAISE EXCEPTION 'Apprenant inconnu.'; END IF;
        SELECT * INTO progression FROM v_progression
        WHERE user_id = NEW.user_id AND module_id = NEW.module_id;
        IF NOT FOUND OR progression.etat <> 'disponible' THEN
            RAISE EXCEPTION 'Nouvelle tentative refusée. État du module : %', progression.etat;
        END IF;
        IF NEW.fin IS NOT NULL OR NEW.statut <> 'en_cours' THEN
            RAISE EXCEPTION 'Ouvrez la tentative avant de la soumettre.';
        END IF;
        NEW.numero := progression.nb_essais + 1;
        NEW.seuil_applique := progression.seuil;
        RETURN NEW;
    END IF;
    IF TG_OP = 'DELETE' OR OLD.statut <> 'en_cours' THEN
        RAISE EXCEPTION 'Historique des tentatives protégé.';
    END IF;
    IF NEW.fin IS NULL OR
       (NEW.id,NEW.user_id,NEW.module_id,NEW.numero,NEW.graine,NEW.seuil_applique,NEW.debut)
       IS DISTINCT FROM (OLD.id,OLD.user_id,OLD.module_id,OLD.numero,OLD.graine,OLD.seuil_applique,OLD.debut) THEN
        RAISE EXCEPTION 'Seule la soumission de la tentative est autorisée.';
    END IF;
    PERFORM 1 FROM users WHERE id = NEW.user_id FOR UPDATE;
    SELECT sum(p.obtenus), sum(p.possibles) INTO obtenus, possibles
    FROM v_points p WHERE p.attempt_id = OLD.id;
    IF possibles IS NULL OR EXISTS (
        SELECT 1 FROM skills s JOIN modules m ON m.id = s.module_id
        WHERE s.module_id = OLD.module_id AND m.questions_par_competence <>
            (SELECT count(*) FROM v_points p WHERE p.attempt_id = OLD.id AND p.skill_id = s.id)
    ) THEN
        RAISE EXCEPTION 'Tirage incomplet ou nombre de questions par compétence incorrect.';
    END IF;
    NEW.statut := CASE WHEN 100 * obtenus >= OLD.seuil_applique * possibles
                       THEN 'reussie' ELSE 'echouee' END;
    NEW.score := 100 * obtenus / possibles;
    RETURN NEW;
END $$;
CREATE TRIGGER cycle_tentative BEFORE INSERT OR UPDATE OR DELETE ON attempts
FOR EACH ROW EXECUTE FUNCTION gerer_tentative();

-- 5. Un certificat par apprenant, uniquement après toutes les validations requises.
CREATE FUNCTION admissible_certificat(apprenant integer) RETURNS boolean LANGUAGE sql STABLE
SET search_path = pg_catalog, public, pg_temp AS $$
    SELECT EXISTS (SELECT 1 FROM modules WHERE obligatoire)
       AND EXISTS (SELECT 1 FROM users WHERE id = apprenant AND role = 'apprenant')
       AND NOT EXISTS (
           SELECT 1 FROM modules m WHERE m.obligatoire AND NOT EXISTS (
               SELECT 1 FROM attempts a WHERE a.user_id = apprenant
                 AND a.module_id = m.id AND a.statut = 'reussie'
           )
       );
$$;

CREATE FUNCTION verifier_certificat() RETURNS trigger LANGUAGE plpgsql
SET search_path = pg_catalog, public, pg_temp AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN RAISE EXCEPTION 'Certificat déjà émis.'; END IF;
    IF TG_OP = 'UPDATE' AND (NEW.user_id,NEW.uuid,NEW.date_emission,NEW.id)
        IS DISTINCT FROM (OLD.user_id,OLD.uuid,OLD.date_emission,OLD.id) THEN
        RAISE EXCEPTION 'Identité du certificat non modifiable.';
    END IF;
    IF TG_OP = 'INSERT' AND NOT admissible_certificat(NEW.user_id) THEN
        RAISE EXCEPTION 'Tous les modules obligatoires doivent être validés.';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER controler_certificat BEFORE INSERT OR UPDATE OR DELETE ON certificates
FOR EACH ROW EXECUTE FUNCTION verifier_certificat();

CREATE FUNCTION emettre_certificat() RETURNS trigger LANGUAGE plpgsql
SET search_path = pg_catalog, public, pg_temp AS $$
BEGIN
    IF admissible_certificat(NEW.user_id) THEN
        INSERT INTO certificates(user_id) VALUES (NEW.user_id) ON CONFLICT (user_id) DO NOTHING;
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER apres_validation AFTER UPDATE ON attempts
FOR EACH ROW WHEN (NEW.statut = 'reussie') EXECUTE FUNCTION emettre_certificat();

-- Base du bilan individuel. La jointure externe conserve les modules non commencés.
CREATE VIEW v_bilan AS
SELECT p.user_id, p.nom, p.code, p.titre, p.etat, a.id AS attempt_id,
       a.numero, a.statut, round(a.score,2) AS note, a.seuil_applique, a.debut, a.fin,
       r.libelle AS competence, r.note AS note_competence, r.retour
FROM v_progression p LEFT JOIN attempts a ON a.user_id = p.user_id AND a.module_id = p.module_id
LEFT JOIN v_resultats_competences r ON r.attempt_id = a.id;

COMMIT;

-- Résultat attendu sur une base neuve : formation_db, 10 tables et 4 vues.
SELECT current_database() AS base,
       count(*) FILTER (WHERE table_type = 'BASE TABLE') AS tables,
       count(*) FILTER (WHERE table_type = 'VIEW') AS vues
FROM information_schema.tables WHERE table_schema = 'public';
