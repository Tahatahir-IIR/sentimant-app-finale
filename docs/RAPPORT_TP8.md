# Rapport du TP 8

Binôme : TAHIR Taha, KHALDOUN Soufiane

## T1 : sortie du pipeline au seuil 0,80

Image construite au T0 : `tp8-kfp:latest` (`775MB`, `python:3.12-slim`, KFP 2.18.3, pandas 3.1.2, scikit-learn 1.10.0, joblib 1.6.0).

```text
train : 217 avis, test : 73 avis
15:38:44.508 - INFO - Task 'preparer' finished with status SUCCESS
ngram_max = 1 : F1 macro = 0.8445
15:38:47.162 - INFO - Task 'entrainer' finished with status SUCCESS
ngram_max = 2 : F1 macro = 0.8368
15:38:49.955 - INFO - Task 'entrainer' finished with status SUCCESS
ngram_max = 3 : F1 macro = 0.7693
15:38:52.734 - INFO - Task 'entrainer' finished with status SUCCESS
Meilleur F1 : 0.8445
15:38:53.403 - INFO - Task 'choisir' finished with status SUCCESS
Modèle promu (F1 = 0.8445)
15:38:54.181 - INFO - Task 'promouvoir' finished with status SUCCESS
15:38:54.196 - INFO - Pipeline 'sentiment-app' finished with status SUCCESS
Durée : 12.5 s (seuil 0.8, cache inactif)
```

Les trois F1 macro (`0.8445`, `0.8368`, `0.7693`) correspondent exactement à ceux du TP 5. L'artefact `champion` a été produit dans `tp8/local_outputs/sentiment-app-2026-12-23-15-38-41-661167/promouvoir/champion`.

## T2 : graphe du pipeline (DAG)

Compilation avant T5 (`python pipeline.py`) : 4 lignes `image: python:3.12-slim` et 1 ligne `condition:` (`inputs.parameter_values['pipelinechannel--choisir-Output'] >= seuil`).

```mermaid
flowchart TD
    P["preparer (source -> train, test)"]
    E1["entrainer (ngram_max = 1)"]
    E2["entrainer (ngram_max = 2)"]
    E3["entrainer (ngram_max = 3)"]
    E4["entrainer (ngram_max = 4, T4)"]
    C["choisir (dsl.Collected -> meilleur, F1)"]
    COND{"F1 >= seuil ?"}
    PR["promouvoir (champion)"]
    SR["signaler_refus (T5)"]

    P --> E1
    P --> E2
    P --> E3
    P --> E4
    E1 --> C
    E2 --> C
    E3 --> C
    E4 --> C
    C --> COND
    COND -- "oui (dsl.If)" --> PR
    COND -- "non (dsl.Else)" --> SR
```

## T3 : sortie au seuil 0,85, et pourquoi ce silence est gênant

```text
train : 217 avis, test : 73 avis
ngram_max = 1 : F1 macro = 0.8445
ngram_max = 2 : F1 macro = 0.8368
ngram_max = 3 : F1 macro = 0.7693
Meilleur F1 : 0.8445
15:39:10.552 - INFO - Pipeline 'sentiment-app' finished with status SUCCESS
Durée : 12.0 s (seuil 0.85, cache inactif)
```

**Pourquoi ce silence est gênant en production :**
- `SUCCESS` signifie seulement que toutes les tâches exécutées ont réussi sans exception, mais la branche `promouvoir` a simplement été ignorée.
- En production, un orchestrateur ou un tableau de bord qui ne regarde que le statut `SUCCESS` laisse croire qu'un nouveau modèle a été déployé alors que l'ancien reste en service. Sans trace explicite (journal, alerte ou composant de refus), une dégradation progressive des données passe inaperçue.

## T4 : durées (mesure du cache)

| Lancement | Durée | Étapes exécutées |
| --- | --- | --- |
| 1er lancement (`0.80 --cache`, `[1, 2, 3]`) | `12.6 s` | Toutes (`preparer`, 3 × `entrainer`, `choisir`, `promouvoir`) |
| 2e lancement (`0.80 --cache`, rien changé) | `0.1 s` | Aucune (tout réutilisé depuis le cache) |
| 3e lancement (`0.80 --cache`, `[1, 2, 3, 4]`) | `4.6 s` | Uniquement `entrainer` (`ngram_max = 4`, F1 = `0.7564`), `choisir` et `promouvoir` |

## T5 : code de `signaler_refus`, sorties à 0,85 et à 0,80

```python
@dsl.component(base_image=IMAGE)
def signaler_refus(f1: float, seuil: float):
    """Signale explicitement le refus de promotion lorsque le F1 est sous le seuil."""
    print(f"Refus : F1 = {f1:.4f}, sous le seuil {seuil}")
```

Branche ajoutée dans `pipeline_sentiment` :

```python
    with dsl.If(choix.outputs["Output"] >= seuil):
        promouvoir(candidat=choix.outputs["meilleur"], f1=choix.outputs["Output"])
    with dsl.Else():
        signaler_refus(f1=choix.outputs["Output"], seuil=seuil)
```

Sortie au seuil `0,85` (`15.5 s`) :

```text
train : 217 avis, test : 73 avis
ngram_max = 2 : F1 macro = 0.8368
ngram_max = 1 : F1 macro = 0.8445
ngram_max = 3 : F1 macro = 0.7693
ngram_max = 4 : F1 macro = 0.7564
Meilleur F1 : 0.8445
Refus : F1 = 0.8445, sous le seuil 0.85
15:39:51.370 - INFO - Task 'signaler-refus' finished with status SUCCESS
15:39:51.388 - INFO - Pipeline 'sentiment-app' finished with status SUCCESS
```

Sortie au seuil `0,80` (`15.4 s`) :

```text
train : 217 avis, test : 73 avis
ngram_max = 2 : F1 macro = 0.8368
ngram_max = 1 : F1 macro = 0.8445
ngram_max = 3 : F1 macro = 0.7693
ngram_max = 4 : F1 macro = 0.7564
Meilleur F1 : 0.8445
Modèle promu (F1 = 0.8445)
15:40:08.821 - INFO - Task 'promouvoir' finished with status SUCCESS
15:40:08.839 - INFO - Pipeline 'sentiment-app' finished with status SUCCESS
```

Recompilation de `pipeline.yaml` après T5 : **5 lignes `image: python:3.12-slim`** et **2 lignes `condition:`** (`>=` et son inverse `!(...)`). Le refus et la promotion ne s'affichent jamais ensemble.

## Réponses aux questions 1 à 5

1. **Orchestrer vs tracer (Kubeflow Pipelines vs MLflow / Docker Compose) :**
   - **MLflow** trace les essais, les métriques et les versions du modèle (« quel essai, quel score ? »). **Docker Compose** fait tourner ensemble des services permanents (API, interface). **Kubeflow Pipelines** orchestre des tâches finies dans un ordre fixé par un DAG, transmet leurs artefacts et gère le cache et les conditions (« quelle étape lancer maintenant ? »).
2. **DAG et isolation des composants :**
   - Un DAG interdit les cycles pour garantir qu'il existe toujours un ordre d'exécution qui se termine, sans boucle infinie ni interblocage entre étapes.
   - Chaque composant `@dsl.component` s'exécute dans un processus/conteneur isolé sans mémoire partagée : ses imports doivent être à l'intérieur de la fonction (sinon `NameError`), les petites valeurs (`ngram_max`, `seuil`, `f1`) passent comme **paramètres** et les fichiers (`train`, `test`, `modele`, `champion`) comme **artefacts** (`Input`/`Output` avec `.path`).
3. **Compilation (`pipeline.yaml`) vs exécution :**
   - Compiler avec `python pipeline.py` n'entraîne aucun modèle : cela traduit le graphe Python (`ParallelFor`, `If`/`Else`, `image:`) en description IR YAML prête à être soumise à un cluster Kubeflow.
4. **Cache et conditions :**
   - Une étape est réutilisée depuis le cache lorsque son composant et toutes ses entrées sont inchangés (passant de 12,6 s à 0,1 s, puis 4,6 s après ajout de `ngram_max = 4`).
   - Les conditions `dsl.If` / `dsl.Else` sont évaluées à l'exécution (pas à la compilation) : une seule branche s'exécute selon le F1 réel obtenu.
5. **Choix d'un orchestrateur (5 critères appliqués à deux cas) :**
   - **Entreprise avec 10 modèles en production :** essais longs (minutes/heures), réentraînements fréquents (chaque nuit ou sur dérive), plusieurs modèles suivis ensemble et plusieurs équipes -> **une plateforme d'orchestration (Kubeflow Pipelines / Azure ML) est justifiée** si l'équipe maîtrise Kubernetes ou utilise un service géré.
   - **Projet `sentiment-app` en binôme :** entraînement de quelques secondes, 1 seul modèle, réentraînement occasionnel, 2 personnes sans cluster Kubernetes dédié -> **des scripts versionnés (Git + DVC/MLflow + CI) suffisent** ; Kubeflow sert ici à apprendre l'architecture avant de passer à l'échelle.
