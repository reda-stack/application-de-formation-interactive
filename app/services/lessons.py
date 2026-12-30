"""Lecture des leçons livrées et du contenu édité dans PostgreSQL."""
import json
from dataclasses import asdict, dataclass, fields
from hashlib import sha256

LESSONS = {
    "M1": (
        "Types et opérations",
        "Les guillemets créent une chaîne de caractères. Convertissez-la avec int() pour effectuer un calcul. Une multiplication passe avant une addition, sauf si des parenthèses changent l’ordre.",
        'prix = "3"\nprint(int(prix) * 4)   # 12\nprint(prix * 4)        # 3333',
        "La multiplication donne d’abord 12, puis on ajoute 2 pour obtenir 14. Avec les parenthèses, on calcule 5 × 4, soit 20."
    ),
    "M2": (
        "Conditions et boucles",
        "if vérifie une condition. La boucle for parcourt les éléments d’une séquence. Dans range(début, fin, pas), la borne de fin est exclue. Le reste de la division par deux permet de repérer les nombres pairs.",
        'for i in range(1, 5):\n    if i % 2 == 0:\n        print(i)       # 2 puis 4',
        "On commence à 2, puis on avance de 2 sans atteindre 9. Les valeurs sont 2, 4, 6 et 8."
    ),
    "M3": (
        "Fonctions et listes",
        "def définit une fonction, return transmet son résultat. Pour lire le dernier élément d’une liste, utilisez l’indice -1. Commencez par vérifier que la liste contient au moins un élément.",
        'def premier(valeurs):\n    if valeurs:\n        return valeurs[0]\n\nprint(premier([4, 8]))  # 4',
        "def dernier(valeurs):\n    return valeurs[-1] if valeurs else None"
    ),
}

@dataclass(frozen=True)
class Lesson:
    sous_titre: str = ""
    contenu: str = ""
    exemple: str = ""
    exercice: str = ""
    solution: str = ""
    solution_code: bool = False

    def encode(self):
        # Document versionné dans la colonne TEXT existante, sans migration SQL.
        return json.dumps({"pyforma_lesson": 1, **asdict(self)}, ensure_ascii=False)

    @classmethod
    def read(cls, module):
        raw = module.contenu
        if raw.lstrip().startswith("{"):
            try:
                data = json.loads(raw)
                if isinstance(data, dict) and data.get("pyforma_lesson") == 1:
                    values = {f.name: data[f.name] for f in fields(cls)}
                    if all(isinstance(values[f.name], f.type) for f in fields(cls)):
                        return cls(**values)
            except (ValueError, KeyError):
                pass
        # Les modules d'origine ne stockaient que l'exercice dans modules.contenu.
        if module.code in LESSONS:
            heading, body, example, solution = LESSONS[module.code]
            return cls(heading, body, example, raw, solution, solution.startswith("def "))
        return cls(contenu=raw)


def revision(module):
    return sha256((module.titre + "\0" + module.contenu).encode("utf-8")).hexdigest()

