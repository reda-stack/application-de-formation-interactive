-- 3/3 · Facultatif. Base formation_db, uniquement après 02_schema.sql.
-- Données d'apprentissage Python et profils fictifs, aucun mot de passe par défaut.
-- À exécuter en entier avec F5. Une seconde exécution n'ajoute aucun doublon.
-- Un certificat est un enregistrement avec UUID. Flask produira le PDF plus tard.

BEGIN;
SET LOCAL search_path = public, pg_temp;
DO $demo$
DECLARE
    q record;
    t record;
    ids_skills integer[] := '{}';
    ids_questions integer[] := '{}';
    identifiant integer;
    utilisateur integer;
    essai integer;
    ligne integer;
    i integer;
    cible integer;
BEGIN
    IF current_database() <> 'formation_db' THEN
        RAISE EXCEPTION 'Sélectionnez formation_db avant de charger la démonstration.';
    END IF;
    IF EXISTS (SELECT 1 FROM modules) OR EXISTS (SELECT 1 FROM users) THEN
        RAISE NOTICE 'Données déjà présentes. Aucun ajout.';
        RETURN;
    END IF;

    INSERT INTO modules(code,titre,contenu) VALUES
        ('M1','Bases de Python','Prédisez le résultat de 2 + 3 * 4, puis comparez-le à (2 + 3) * 4.'),
        ('M2','Contrôle du programme','Énumérez les entiers pairs produits par range(2, 9, 2).'),
        ('M3','Fonctions et collections','Définissez une fonction qui renvoie le dernier élément d’une liste non vide.');
    INSERT INTO prerequisites(module_id,prerequis_id)
    SELECT m.id,p.id FROM modules m JOIN modules p
      ON (m.code='M2' AND p.code='M1') OR (m.code='M3' AND p.code='M2');

    FOR q IN SELECT * FROM (VALUES
        (1,'M1','Types et conversions','Comparer int(), str() et bool() sur des valeurs simples.'),
        (2,'M1','Opérateurs','Revoir les priorités et distinguer quotient et reste.'),
        (3,'M2','Conditions','Tester les valeurs limites avec if, elif et else.'),
        (4,'M2','Boucles','Dérouler la boucle et noter les valeurs successives.'),
        (5,'M3','Fonctions','Distinguer les paramètres, les arguments et la valeur de retour.'),
        (6,'M3','Listes','Repérer les indices et les bornes des tranches.')
    ) AS competences(n,code,libelle,conseil) ORDER BY n LOOP
        INSERT INTO skills(module_id,libelle,conseil)
        SELECT m.id,q.libelle,q.conseil FROM modules m WHERE m.code=q.code RETURNING id INTO identifiant;
        ids_skills[q.n] := identifiant;
    END LOOP;

    -- Cinq questions par compétence. La colonne solution est la position correcte (1 à 3).
    FOR q IN SELECT * FROM (VALUES
    (1, 'Quel est le type de 3.5 ?', 1, ARRAY['int', 'float', 'str'], 2, 'Un littéral décimal sans guillemets produit ici un float.'),
    (2, 'Que renvoie int("12") + 1 ?', 1, ARRAY['13', '121', 'Une erreur'], 1, 'La conversion en entier a lieu avant l’addition.'),
    (3, 'Quelle est la valeur de bool("") ?', 2, ARRAY['True', 'None', 'False'], 3, 'Une chaîne vide est considérée comme fausse.'),
    (4, 'Que renvoie str(5) + "2" ?', 2, ARRAY['7', '"52"', '52 (entier)'], 2, 'Les deux chaînes sont concaténées.'),
    (5, 'Quel est le type de True ?', 3, ARRAY['bool', 'str', 'float'], 1, 'True et False sont les deux valeurs booléennes.'),
    (6, 'Que vaut 2 + 3 * 4 ?', 1, ARRAY['20', '9', '14'], 3, 'La multiplication est prioritaire.'),
    (7, 'Que vaut 17 // 5 ?', 1, ARRAY['3', '2', '3.4'], 1, 'La division entière donne le quotient arrondi vers le bas.'),
    (8, 'Que vaut 17 % 5 ?', 2, ARRAY['3', '2', '5'], 2, '17 vaut 3 fois 5 plus 2.'),
    (9, 'Que vaut 2 ** 3 ?', 2, ARRAY['6', '9', '8'], 3, 'Le double astérisque représente une puissance.'),
    (10, 'Que vaut 3 < 5 and 7 == 8 ?', 3, ARRAY['False', 'True', 'None'], 1, 'Les deux comparaisons doivent être vraies pour que and renvoie True ici.'),
    (11, 'Quel mot introduit une condition ?', 1, ARRAY['for', 'if', 'else'], 2, 'Le bloc conditionnel commence par if.'),
    (12, 'Quel mot teste une autre condition après un if non satisfait ?', 1, ARRAY['elif', 'then', 'switch'], 1, 'elif est testé lorsque les conditions précédentes sont fausses.'),
    (13, 'Que vaut "oui" if 4 > 9 else "non" ?', 2, ARRAY['"oui"', 'False', '"non"'], 3, 'La condition est fausse, la branche else est choisie.'),
    (14, 'Quel test indique que n est pair ?', 2, ARRAY['n / 2 == 0', 'n % 2 == 0', 'n % 2 == 1'], 2, 'Le reste de la division par deux doit être nul.'),
    (15, 'Quel test inclut toutes les valeurs de 1 à 5, bornes comprises ?', 3, ARRAY['1 <= x <= 5', '1 < x < 5', 'x < 1 or x > 5'], 1, 'Les deux comparaisons autorisent l’égalité.'),
    (16, 'Quel mot permet de parcourir une liste ?', 1, ARRAY['elif', 'def', 'for'], 3, 'Une boucle for parcourt les éléments d’un itérable.'),
    (17, 'Que vaut list(range(3)) ?', 1, ARRAY['[1, 2, 3]', '[0, 1, 2]', '[0, 1, 2, 3]'], 2, 'Les indices commencent à zéro et la borne finale est exclue.'),
    (18, 'Quel mot interrompt immédiatement la boucle courante ?', 2, ARRAY['break', 'continue', 'pass'], 1, 'break quitte la boucle qui le contient.'),
    (19, 'Combien de valeurs produit range(2, 9, 2) ?', 2, ARRAY['3', '5', '4'], 3, 'Les valeurs sont 2, 4, 6 et 8.'),
    (20, 'Que vaut sum(i for i in range(4)) ?', 3, ARRAY['10', '6', '4'], 2, 'La somme est 0 + 1 + 2 + 3.'),
    (21, 'Quel mot permet de définir une fonction nommée ?', 1, ARRAY['def', 'func', 'class'], 1, 'Une définition de fonction commence par def.'),
    (22, 'Quel mot renvoie une valeur à l’appelant ?', 1, ARRAY['print', 'break', 'return'], 3, 'return termine l’appel et fournit le résultat.'),
    (23, 'Que renvoie une fonction qui se termine sans return explicite ?', 2, ARRAY['0', 'None', 'False'], 2, 'Le résultat implicite est None.'),
    (24, 'Avec def carre(x): return x*x, que vaut carre(4) ?', 2, ARRAY['16', '8', '4'], 1, 'La fonction multiplie 4 par 4.'),
    (25, 'Avec def f(x, y=3): return x+y, que vaut f(2) ?', 3, ARRAY['2', '6', '5'], 3, 'Le paramètre y prend sa valeur par défaut, soit 3.'),
    (26, 'Quel indice désigne le premier élément d’une liste non vide ?', 1, ARRAY['1', '0', '-2'], 2, 'Les indices positifs ou nuls commencent à zéro.'),
    (27, 'Que vaut len([4, 7, 9]) ?', 1, ARRAY['3', '2', '20'], 1, 'len compte les éléments de la liste.'),
    (28, 'Que vaut [10, 20, 30][-1] ?', 2, ARRAY['10', '20', '30'], 3, 'L’indice -1 désigne le dernier élément.'),
    (29, 'Quelle méthode ajoute un seul élément à la fin de la liste L ?', 2, ARRAY['L.pop()', 'L.append(5)', 'L.remove(5)'], 2, 'append ajoute son argument en fin de liste.'),
    (30, 'Que vaut [0, 1, 2, 3][1:3] ?', 3, ARRAY['[1, 2]', '[1, 2, 3]', '[0, 1]'], 1, 'La tranche commence à l’indice 1 et exclut l’indice 3.')
    ) AS banque(n,enonce,poids,options,solution,explication) ORDER BY n LOOP
        INSERT INTO questions(skill_id,enonce,poids,explication)
        VALUES (ids_skills[1+(q.n-1)/5],q.enonce,q.poids,q.explication)
        RETURNING id INTO identifiant;
        ids_questions[q.n] := identifiant;
        FOR i IN 1..3 LOOP
            INSERT INTO choices(question_id,texte,correct) VALUES (identifiant,q.options[i],i=q.solution);
        END LOOP;
    END LOOP;

    -- Profils statistiques désactivés. Leur activation demandera un mot de passe haché par Flask.
    INSERT INTO users(nom,email,role,actif)
    SELECT 'Apprenant A'||lpad(n::text,2,'0'), 'a'||lpad(n::text,2,'0')||'@example.invalid','apprenant',false
    FROM generate_series(1,10) AS profils(n);

    -- Numéros de questions précalculés avec random.Random(graine) en Python.
    -- Deux sample de 3 questions sur 5, dans l'ordre des compétences, puis shuffle.
    -- 1 = réponse juste, 0 = erreur. Deux réponses seulement indiquent une reprise.
    FOR t IN SELECT * FROM (VALUES
    (1, 'M1', 10101, ARRAY[8, 2, 4, 7, 9, 3], '101111'),
    (1, 'M2', 10201, ARRAY[18, 15, 14, 11, 19, 16], '111111'),
    (1, 'M3', 10301, ARRAY[21, 26, 25, 29, 22, 28], '011111'),
    (2, 'M1', 20101, ARRAY[8, 5, 3, 6, 10, 4], '111111'),
    (2, 'M2', 20201, ARRAY[16, 11, 18, 12, 20, 14], '011111'),
    (2, 'M3', 20301, ARRAY[28, 24, 27, 30, 21, 22], '111101'),
    (3, 'M1', 30101, ARRAY[3, 9, 4, 2, 8, 7], '111011'),
    (3, 'M2', 30201, ARRAY[13, 16, 17, 15, 20, 14], '110111'),
    (3, 'M3', 30301, ARRAY[26, 23, 22, 21, 27, 30], '111111'),
    (4, 'M1', 40101, ARRAY[2, 9, 4, 1, 8, 6], '111011'),
    (4, 'M2', 40201, ARRAY[14, 17, 12, 18, 13, 20], '111000'),
    (5, 'M1', 50101, ARRAY[4, 2, 3, 10, 9, 7], '111111'),
    (5, 'M2', 50201, ARRAY[18, 13, 16, 15, 17, 12], '001011'),
    (6, 'M1', 60101, ARRAY[2, 6, 1, 7, 9, 5], '111000'),
    (6, 'M1', 60102, ARRAY[10, 4, 6, 1, 8, 2], '10'),
    (7, 'M1', 70101, ARRAY[1, 7, 4, 9, 2, 6], '110010'),
    (7, 'M1', 70102, ARRAY[2, 9, 8, 7, 5, 1], '10'),
    (8, 'M1', 80101, ARRAY[10, 2, 6, 5, 9, 1], '111111'),
    (8, 'M2', 80201, ARRAY[18, 17, 16, 12, 14, 15], '101111'),
    (8, 'M3', 80301, ARRAY[28, 24, 25, 27, 21, 29], '100110'),
    (8, 'M3', 80302, ARRAY[24, 28, 29, 25, 23, 26], '100001'),
    (8, 'M3', 80303, ARRAY[29, 30, 23, 25, 26, 24], '101010'),
    (9, 'M1', 90101, ARRAY[10, 8, 4, 3, 7, 5], '111101'),
    (9, 'M2', 90201, ARRAY[12, 18, 15, 17, 13, 20], '110100'),
    (9, 'M2', 90202, ARRAY[18, 11, 12, 15, 20, 19], '011000'),
    (9, 'M2', 90203, ARRAY[13, 16, 11, 18, 20, 14], '10'),
    (10, 'M1', 100101, ARRAY[4, 6, 2, 3, 9, 8], '110111'),
    (10, 'M2', 100201, ARRAY[20, 18, 13, 19, 11, 15], '111111')
    ) AS parcours(profil,module_code,graine,tirage,masque) ORDER BY graine LOOP
        SELECT u.id INTO STRICT utilisateur FROM users u
        WHERE u.email='a'||lpad(t.profil::text,2,'0')||'@example.invalid';
        INSERT INTO attempts(user_id,module_id,graine)
        SELECT utilisateur,m.id,t.graine FROM modules m WHERE m.code=t.module_code
        RETURNING id INTO essai;
        FOR i IN 1..6 LOOP
            cible := ids_questions[t.tirage[i]];
            INSERT INTO attempt_questions(attempt_id,question_id,position)
            VALUES (essai,cible,i) RETURNING id INTO ligne;
            IF i <= length(t.masque) THEN
                INSERT INTO answers(attempt_question_id,choice_id)
                SELECT ligne,c.id FROM choices c
                WHERE c.question_id=cible AND c.correct=(substr(t.masque,i,1)='1')
                ORDER BY c.id LIMIT 1;
            END IF;
        END LOOP;
        IF length(t.masque)=6 THEN
            UPDATE attempts SET fin=clock_timestamp() WHERE id=essai;
        END IF;
    END LOOP;

    -- Contrôles avant validation. Une anomalie annule toute la démonstration.
    IF (SELECT count(*) FROM questions) <> 30 OR (SELECT count(*) FROM attempts) <> 28
       OR (SELECT count(*) FROM answers) <> 156 OR (SELECT count(*) FROM certificates) <> 3
       OR (SELECT count(*) FROM v_progression WHERE etat='valide' AND code='M1') <> 8
       OR (SELECT count(*) FROM v_progression WHERE etat='valide' AND code='M2') <> 5
       OR (SELECT count(*) FROM v_progression WHERE etat='valide' AND code='M3') <> 3
       OR NOT EXISTS (SELECT 1 FROM v_progression WHERE nom='Apprenant A06' AND code='M2' AND etat='verrouille')
       OR NOT EXISTS (SELECT 1 FROM v_progression WHERE nom='Apprenant A08' AND code='M3' AND etat='epuise')
       OR EXISTS (SELECT 1 FROM certificates c JOIN users u ON u.id=c.user_id WHERE u.nom='Apprenant A08')
       OR (SELECT count(*) FROM v_progression p JOIN attempt_questions aq ON aq.attempt_id=p.essai_ouvert
           JOIN answers r ON r.attempt_question_id=aq.id
           WHERE p.nom='Apprenant A09' AND p.code='M2' AND p.nb_essais=3 AND p.etat='en_cours') <> 2
    THEN
        RAISE EXCEPTION 'Résultats de démonstration inattendus. Chargement annulé.';
    END IF;
END $demo$;
COMMIT;

-- Résultat attendu sur le jeu fourni : 3 | 30 | 10 | 28 | 156 | 3 | 3.
SELECT (SELECT count(*) FROM modules) AS modules,
       (SELECT count(*) FROM questions) AS questions,
       (SELECT count(*) FROM users WHERE role='apprenant') AS apprenants,
       (SELECT count(*) FROM attempts) AS tentatives,
       (SELECT count(*) FROM answers) AS reponses,
       (SELECT count(*) FROM attempts WHERE statut='en_cours') AS en_cours,
       (SELECT count(*) FROM certificates) AS certificats;

-- À exécuter ensuite séparément pour explorer les données
-- SELECT * FROM v_progression ORDER BY nom, code;
-- SELECT * FROM v_bilan WHERE nom = 'Apprenant A09' ORDER BY code, numero, competence;
