-- Pour une nouvelle installation uniquement. Le propriétaire exécute ce script.
-- Définir ensuite le mot de passe du rôle via pgAdmin et le reporter dans .env.
-- Le déploiement local fournit à PostgreSQL un vérificateur SCRAM à la création.
BEGIN;
DO $$
BEGIN
    IF current_database() <> 'formation_db' OR current_setting('server_version_num')::int / 10000 <> 19 THEN
        RAISE EXCEPTION 'La cible doit être formation_db sur PostgreSQL 19.';
    END IF;
END $$;
CREATE ROLE formation_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION /* AUTHENTIFICATION */;
GRANT CONNECT ON DATABASE formation_db TO formation_app;
GRANT USAGE ON SCHEMA public TO formation_app;
GRANT SELECT ON public.users, public.modules, public.prerequisites, public.skills,
    public.questions, public.choices, public.attempts, public.attempt_questions,
    public.answers, public.certificates, public.v_progression, public.v_points,
    public.v_resultats_competences, public.v_bilan TO formation_app;
GRANT INSERT, UPDATE ON public.users, public.modules, public.questions,
    public.choices, public.skills TO formation_app;
GRANT INSERT, DELETE ON public.prerequisites TO formation_app;
GRANT INSERT ON public.attempts, public.attempt_questions, public.certificates TO formation_app;
GRANT UPDATE(fin) ON public.attempts TO formation_app;
GRANT UPDATE(chemin_pdf) ON public.certificates TO formation_app;
GRANT INSERT, UPDATE, DELETE ON public.answers TO formation_app;
COMMIT;
SELECT current_database() AS base, rolname AS compte, rolcanlogin AS connexion,
       rolsuper AS superutilisateur, has_table_privilege(rolname,'public.modules','SELECT') AS lecture
FROM pg_roles WHERE rolname='formation_app';
