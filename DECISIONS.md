# Journal de décisions — QA Agents WebGoat

> Ce fichier est volontairement en français, alors que tout le reste du
> projet (code, README, prompts, commentaires) est en anglais. L'objectif
> est pédagogique : ce projet sert aussi à apprendre comment se construit
> un système multi-agents, et il est plus facile de raisonner sur ses
> propres choix dans sa langue maternelle. Ce fichier sera mis à jour à
> chaque étape du projet, pas seulement à la fin.

## Comment lire ce fichier

Chaque décision suit le même format : **Quoi** (la décision),
**Pourquoi** (le raisonnement), **Alternative écartée** (ce qu'on aurait
pu faire à la place et pourquoi ce n'est pas ce choix-là). L'idée est que
dans six mois, en relisant ce fichier, tu puisses comprendre non
seulement *ce qui* a été construit mais *pourquoi*, sans devoir redériver
le raisonnement depuis le code.

---

## Étape 1 — Agent Exigences

### Décision 1 : un seul agent à la fois, pas tout le pipeline d'un coup

**Quoi** : on construit `requirements_agent.py` seul, avec un script CLI
dédié (`run_requirements.py`), avant de toucher au Risk Agent, au
Testcase Agent ou à l'orchestrateur LangGraph.

**Pourquoi** : dans un système multi-agents, le risque principal n'est
pas un agent individuel qui se trompe, c'est la combinatoire des erreurs
qui se propagent d'un agent à l'autre. Si on construit les 4 agents et
l'orchestrateur en même temps, et que la sortie est mauvaise, on ne sait
pas lequel des 4 maillons a cassé la chaîne. En isolant chaque agent
derrière son propre script CLI, on peut valider sa sortie indépendamment
avant de la brancher sur le suivant.

**Alternative écartée** : générer toute la structure de dossiers et tous
les agents en stub d'un coup. Rejeté parce que ça donne une fausse
impression d'avancement (du code qui existe mais n'a jamais tourné) et
ça reporte la découverte des problèmes de conception au moment où ils
sont le plus coûteux à corriger (une fois les 4 agents interconnectés).

### Décision 2 : `BaseAgent` comme classe abstraite commune

**Quoi** : `base_agent.py` centralise l'appel à l'API Anthropic, la
logique de retry (3 tentatives, backoff linéaire), le chargement des
prompts système depuis un fichier, et un logger configuré de façon
identique pour tous les agents. Chaque agent concret (ex.
`RequirementsAgent`) hérite de `BaseAgent` et n'implémente que sa
logique métier propre.

**Pourquoi** : dans un système multi-agents, on veut que l'infrastructure
(comment on parle au LLM, comment on gère les erreurs réseau, comment on
logge) soit identique partout, et que la différence entre agents soit
uniquement dans *ce qu'ils font*, pas *comment ils communiquent avec
Claude*. Ça évite aussi de dupliquer la logique de retry dans 4 fichiers
différents avec 4 comportements légèrement différents qui deviendraient
difficiles à déboguer.

**Alternative écartée** : laisser chaque agent appeler directement le
SDK Anthropic. Rejeté parce que ça duplique la gestion d'erreur et rend
le comportement de retry incohérent d'un agent à l'autre — un bug dans la
gestion réseau d'un agent ne serait pas automatiquement corrigé dans les
3 autres.

### Décision 3 : les prompts système sont des fichiers `.txt` séparés, jamais des f-strings

**Quoi** : le prompt système de l'Agent Exigences vit dans
`prompts/requirements_agent_system.txt` et est chargé au runtime via
`BaseAgent.load_prompt()`. Le code Python ne contient aucun texte de
prompt.

**Pourquoi** : un prompt système est en réalité une spécification de
comportement, pas un détail d'implémentation. En le sortant du code, on
peut : (1) le faire relire/modifier par quelqu'un qui ne lit pas Python,
(2) voir son évolution dans `git diff` sans bruit de syntaxe Python
autour, (3) le réutiliser potentiellement dans un autre contexte sans
importer de module Python. C'était une contrainte explicite du cadrage
du projet, et elle a du sens technique au-delà de la consigne.

**Alternative écartée** : prompt en f-string directement dans
`requirements_agent.py`. Rejeté car ça mélange la logique de contrôle
(comment on appelle l'API, comment on gère les erreurs) avec la logique
de contenu (ce qu'on demande au modèle), ce qui rend les deux plus
difficiles à faire évoluer indépendamment.

### Décision 4 : la configuration des modules WebGoat est un fichier YAML déclaratif

**Quoi** : `config/webgoat_modules.yaml` liste les 6 modules ciblés
(sqli, xss, auth, idor, jwt, csrf) avec leur catégorie OWASP Top 10:2021,
leur niveau de risque, et une description. L'agent lit ce fichier plutôt
que d'avoir ces informations codées en dur.

**Pourquoi** : ces métadonnées (catégorie OWASP, niveau de risque) seront
réutilisées telles quelles par le futur Risk Agent (étape suivante), donc
elles doivent vivre dans un seul endroit partagé entre agents, pas
dupliquées dans le code de chacun. Un fichier déclaratif permet aussi
d'ajouter un 7ème module plus tard sans toucher au code Python.

**Alternative écartée** : une liste Python (`MODULES = [...]`) dans
`requirements_agent.py`. Rejeté parce que ce ne serait pas partageable
proprement avec le Risk Agent et le Testcase Agent sans import croisé
entre agents, ce qui couplerait inutilement leur code.

### Décision 5 : sortie au format Gherkin avec 3 tags obligatoires (`@nominal`, `@edge-case`, `@attack`)

**Quoi** : le prompt système impose au moins 3 scénarios taggués par
catégorie, plutôt que de laisser le modèle choisir librement combien de
scénarios générer et comment les nommer.

**Pourquoi** : sans contrainte explicite, un LLM a tendance à ne générer
que des scénarios "heureux" (cas nominal) parce que c'est statistiquement
ce qui domine dans les exemples Gherkin qu'il a vus à l'entraînement. Pour
un projet de tests de sécurité, le cas le plus important — le scénario
d'attaque — est justement celui qui risque d'être oublié si on ne le
demande pas explicitement. Les tags servent aussi de point d'ancrage pour
le futur Testcase Agent : il pourra parser le `.feature` et savoir
immédiatement quel stub Playwright correspond à quel type de scénario.

**Alternative écartée** : laisser le format libre et demander juste "au
moins 3 scénarios couvrant différents cas". Rejeté après réflexion : trop
vague, le modèle aurait pu interpréter "différents cas" comme 3 variantes
du cas nominal.

### Décision 6 : pas de sélecteurs CSS/XPath ni d'URLs réelles dans les `.feature`

**Quoi** : le prompt interdit explicitement à l'agent de halluciner des
détails d'implémentation (sélecteurs, URLs WebGoat précises) à l'étape
des exigences.

**Pourquoi** : c'est une séparation des responsabilités calquée sur le
pipeline humain classique (BA écrit les exigences métier, QA écrit les
tests techniques). Mais c'est aussi une mesure anti-hallucination très
concrète : un LLM qui n'a jamais inspecté le DOM réel de WebGoat ne *peut
pas* connaître le bon sélecteur CSS, donc lui en demander un à ce stade
l'inciterait à en inventer un plausible mais faux. On repousse ce
problème à l'étape 2 (Testcase Agent), où la consigne du projet impose
déjà que ces sélecteurs soient des `TODO` explicites validés par un
humain.

**Alternative écartée** : demander au modèle de proposer des sélecteurs
"à titre indicatif". Rejeté car un sélecteur plausible mais faux est plus
dangereux qu'une absence de sélecteur : il donne une fausse impression de
complétude et risque d'être copié tel quel par un humain pressé.

### Décision 7 : retry avec backoff linéaire (3 tentatives, 2s/4s/6s)

**Quoi** : `BaseAgent.call_model()` retente automatiquement en cas
d'erreur API transitoire (`APIError`, `APIStatusError`), avec une attente
croissante entre les tentatives.

**Pourquoi** : les appels API peuvent échouer pour des raisons purement
transitoires (rate limit, erreur 5xx ponctuelle côté Anthropic). Un échec
immédiat sur la première erreur réseau gâcherait inutilement une
exécution par ailleurs valide, surtout que générer 6 fichiers `.feature`
implique 6 appels API consécutifs où la probabilité cumulée d'un aléa
réseau n'est pas négligeable.

**Alternative écartée** : pas de retry du tout, échec immédiat. Rejeté
car trop fragile pour un usage répété (génération en lot sur plusieurs
modules). Un backoff exponentiel a aussi été envisagé mais jugé
disproportionné pour un MVP avec seulement 3 tentatives max.

---

## Étape 2 — Agent Risques

### Décision 8 : extraction de `agents/modules_config.py` (chargement YAML partagé)

**Quoi** : la lecture de `config/webgoat_modules.yaml` et la sélection de
modules par id, qui vivaient dans `RequirementsAgent`, sont sorties dans
un module partagé `agents/modules_config.py`. `RequirementsAgent` et
`RiskAgent` utilisent maintenant tous les deux ces fonctions.

**Pourquoi** : à l'étape 1, dupliquer ce code dans un seul agent n'aurait
eu aucun sens. Mais dès qu'un deuxième agent a besoin exactement de la
même logique (lire le YAML, valider les ids demandés), la dupliquer
créerait un risque concret : si on corrige un bug de parsing dans un
agent, on oublierait probablement de le corriger dans l'autre. C'est le
moment où l'extraction cesse d'être une abstraction prématurée et devient
une simplification réelle — la règle "trois lignes similaires valent
mieux qu'une abstraction prématurée" s'applique à *une* occurrence, pas à
une logique réellement partagée par plusieurs agents (et bientôt par
l'orchestrateur lui-même).

**Alternative écartée** : laisser chaque agent avoir sa propre copie de
`load_modules`/`select_modules`. Rejeté maintenant que la duplication est
réelle (2 agents, bientôt un 3ème avec l'orchestrateur).

### Décision 9 : l'Agent Risques propose un vecteur CVSS v3.1, ne calcule jamais le score lui-même

**Quoi** : le prompt système de l'Agent Risques interdit explicitement au
modèle de produire un score numérique. Il ne doit choisir que les 8
métriques qualitatives du vecteur CVSS v3.1 (AV, AC, PR, UI, S, C, I, A).
Le score numérique (`cvss_base_score`) est ensuite calculé par du code
Python déterministe (`compute_cvss_base_score` dans `risk_agent.py`), qui
implémente exactement la formule officielle CVSS v3.1.

**Pourquoi** : c'est la décision la plus importante de cette étape, et
elle illustre un principe général pour concevoir des agents IA fiables :
**séparer ce qui relève du jugement (confié au LLM) de ce qui relève du
calcul (confié au code déterministe)**. Un LLM peut raisonner correctement
sur "est-ce que cette vulnérabilité nécessite une interaction utilisateur
?" (jugement qualitatif, contextuel) mais reste statistiquement capable de
se tromper sur une multiplication à 5 facteurs avec des seuils
d'arrondi (calcul arithmétique précis). En forçant la frontière à cet
endroit précis, on élimine une classe entière d'erreurs silencieuses : si
le LLM se trompait sur le calcul, le score serait plausible mais faux, et
personne ne le remarquerait sans recalculer à la main.

J'ai vérifié la formule par rapport à des vecteurs de référence connus du
calculateur officiel CVSS v3.1 (par exemple `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H`
→ 9.8) avant de considérer cette implémentation comme fiable.

**Alternative écartée** : demander directement au LLM un score CVSS
chiffré dans son JSON de sortie. Rejeté car ça transforme un calcul
vérifiable en hallucination potentielle invisible — le format de sortie
(un nombre entre 0 et 10) a l'air parfaitement plausible même quand il est
faux.

### Décision 10 : la sortie est un JSON structuré, pas du texte libre

**Quoi** : `artifacts/risk_reports/<module>.json` contient un objet avec
des clés fixes (`cvss_vector`, `cvss_base_score`, `severity`,
`justification`, etc.), pas un rapport en prose.

**Pourquoi** : contrairement à l'Agent Exigences (dont la sortie Gherkin
est consommée par des humains *et* par un futur parseur), la sortie de
l'Agent Risques est avant tout consommée par du code — potentiellement le
futur orchestrateur, ou un futur tableau de bord. Un format structuré et
prévisible élimine le besoin de reparser du texte libre, et permet de
valider la sortie du LLM par un simple `json.loads` qui échoue
bruyamment si le modèle s'écarte du format attendu (voir le `try/except`
dans `score_module`).

**Alternative écartée** : un format Markdown lisible par un humain.
Rejeté pour cette étape car ça aurait nécessité un parsing plus fragile
en aval ; rien n'empêche d'ajouter un export Markdown plus tard à partir
du JSON, dans le sens inverse c'est plus difficile.

### Décision 11 : score calculé "comme si c'était en production", pas "comme c'est dans WebGoat"

**Quoi** : le prompt demande explicitement au modèle de raisonner sur la
sévérité comme si la classe de vulnérabilité était trouvée dans un vrai
déploiement de production, pas dans l'application d'entraînement WebGoat
elle-même.

**Pourquoi** : WebGoat est volontairement vulnérable à des fins
pédagogiques — y appliquer un raisonnement de risque "réel" n'aurait pas
de sens (tout y est déjà cassé exprès). Ce que l'équipe QA veut vraiment
savoir, c'est : si on retrouve ce type de faille dans le vrai produit
qu'on teste, quelle priorité lui donner ? C'est ce contexte qui rend le
score utile pour la suite du pipeline (par exemple, trier les modules à
tester en premier par sévérité décroissante).

**Alternative écartée** : laisser le modèle interpréter librement le
contexte. Rejeté car testé informellement, un LLM a tendance à hésiter
entre noter "le risque dans WebGoat" (qui n'a pas de sens, c'est fait pour
être vulnérable) et "le risque réel" — le préciser explicitement dans le
prompt lève l'ambiguïté.

---

## Étape 3 — Agent Test Cases

### Décision 12 : l'Agent Test Cases n'appelle jamais le LLM

**Quoi** : contrairement à `RequirementsAgent` et `RiskAgent`,
`TestCaseAgent` n'hérite pas de `BaseAgent` et ne fait aucun appel à
l'API Anthropic. Il parse les `.feature` avec un parseur Python
déterministe (`agents/gherkin_parser.py`) et génère les stubs Playwright
par simple templating de chaînes de caractères.

**Pourquoi** : c'est la continuité directe de la Décision 9 (séparer
jugement et calcul). Parser une syntaxe Gherkin connue à l'avance (on
contrôle sa grammaire via le prompt de l'Agent Exigences) et transformer
chaque étape en commentaire + `TODO` n'est pas une tâche qui demande du
raisonnement — c'est une transformation texte-vers-texte avec une seule
sortie correcte possible. Faire passer ça par un LLM ajouterait : (1) de
la latence et un coût API inutiles, (2) une source de non-déterminisme
sur une tâche qui devrait être parfaitement reproductible, et surtout
(3) un risque réel d'halluciner un sélecteur CSS/XPath plausible — exactement
ce que la consigne du projet interdit. En gardant cette étape 100%
déterministe, l'absence de sélecteur halluciné n'est pas une règle qu'on
*espère* voir respectée par le modèle, c'est une garantie structurelle :
le code n'a tout simplement aucun moyen de produire autre chose qu'un
`TODO`.

**Alternative écartée** : demander à Claude de générer les stubs
Playwright à partir du texte des scénarios. Rejeté précisément pour la
raison ci-dessus — un LLM à qui on demande un stub de test a une forte
tendance statistique à proposer un sélecteur "raisonnable" même quand on
le lui interdit explicitement dans le prompt, parce que ses données
d'entraînement contiennent presque exclusivement des exemples de
sélecteurs concrets.

### Décision 13 : extraction de `agents/logging_utils.py`

**Quoi** : `get_logger()`, qui vivait dans `base_agent.py`, est sorti
dans `agents/logging_utils.py`, un module qui n'importe ni `anthropic` ni
`dotenv`. `base_agent.py` l'importe maintenant depuis là.

**Pourquoi** : `TestCaseAgent` a besoin du même format de logs que les
autres agents (cohérence des sorties console pour l'utilisateur et pour
un futur orchestrateur qui agrège les logs), mais il ne doit *pas* être
obligé d'avoir une clé API pour s'instancier — `BaseAgent.__init__` lève
une erreur si `ANTHROPIC_API_KEY` est absent, ce qui n'a aucun sens pour
un agent qui n'appelle jamais le LLM. Extraire le logger casse ce
couplage artificiel entre "faire partie du pipeline d'agents" et "avoir
besoin d'un client Anthropic".

**Alternative écartée** : faire hériter `TestCaseAgent` de `BaseAgent`
quand même, en acceptant qu'il faille une clé API même inutilisée.
Rejeté car ça aurait rendu l'agent impossible à tester ou exécuter sans
`.env` configuré, alors qu'il n'a structurellement besoin d'aucun appel
réseau — un bon test pour repérer ce genre de couplage en trop, c'est de
se demander "cet agent a-t-il vraiment besoin de tout ce qu'offre la
classe parente, ou seulement d'une partie ?".

### Décision 14 : un parseur Gherkin maison plutôt qu'une librairie tierce

**Quoi** : `agents/gherkin_parser.py` est un parseur minimal écrit à la
main (une cinquantaine de lignes), pas une dépendance comme
`gherkin-official` ou `behave`.

**Pourquoi** : un parseur Gherkin général doit gérer des dizaines de cas
(Background, Scenario Outline + Examples, Doc Strings, Data Tables,
internationalisation des mots-clés, etc.). Mais ce projet ne consomme des
`.feature` que d'une seule source : le prompt système de
`RequirementsAgent`, qui fixe lui-même un sous-ensemble très restreint de
la grammaire (un seul `Feature`, des `Scenario` taggués, des étapes
Given/When/Then/And/But). Ajouter une dépendance lourde pour parser un
format qu'on contrôle entièrement soi-même aurait été une sur-ingénierie
inutile. Si un jour le format Gherkin attendu se complexifie (Scenario
Outline avec exemples, par exemple), il sera toujours temps de migrer
vers une vraie librairie.

**Alternative écartée** : `pip install gherkin-official`. Rejeté pour
cette étape car ça ajoute une dépendance, une surface d'API à apprendre,
et une capacité de parsing largement plus large que ce dont on a besoin,
pour un gain de robustesse marginal vu qu'on ne consomme que notre propre
sortie contrôlée.

### Décision 15 : chaque stub se termine par `pytest.skip(...)`

**Quoi** : chaque fonction de test générée appelle
`pytest.skip("Generated stub: selectors not yet validated against WebGoat DOM")`
en dernière ligne, plutôt que de se terminer silencieusement sans
assertion.

**Pourquoi** : un test Python qui ne contient que des commentaires et
aucune assertion *passe* par défaut (aucune exception levée = succès).
C'est dangereux : si ces stubs étaient accidentellement copiés tels
quels dans `/tests/webgoat` et exécutés en CI, ils donneraient un faux
sentiment de couverture ("3 tests passent !") alors qu'ils ne testent
rien du tout. Le `pytest.skip()` explicite transforme ce danger silencieux
en signal visible : pytest reporte ces tests comme `SKIPPED`, pas
`PASSED`, ce qui force quelqu'un à les remarquer avant de les considérer
comme une vraie couverture de test.

**Alternative écartée** : laisser le corps de fonction vide (juste des
commentaires). Rejeté car ça produirait un faux positif silencieux —
exactement le problème décrit ci-dessus.

### Décision 16 : un bug détecté et corrigé pendant le test manuel — tags avec tiret

**Quoi** : en testant `TestCaseAgent` sur un `.feature` d'exemple (sans
appel API, donc testable immédiatement), le nom de fonction généré pour
le scénario `@edge-case` était `test_sqli_edge-case_...` — un
`SyntaxError` en Python, parce que le tiret de `edge-case` était copié
tel quel dans le nom de fonction. Corrigé en passant le tag dans la même
fonction `_slugify()` que le nom du scénario.

**Pourquoi je note ça ici** : ce n'est pas une décision de conception au
sens habituel, mais ça illustre une leçon utile pour la suite du projet —
même un agent 100% déterministe (donc, en apparence, "sûr") peut produire
une sortie invalide si on ne teste pas son résultat *en l'exécutant
réellement* (ici, en le passant à `ast.parse()`). Le testcase agent
n'a pas besoin de clé API, donc rien ne justifiait de le valider seulement
"sur le papier" — il a été exécuté pour de vrai sur un exemple avant
d'être considéré comme terminé.

---

## Étape 4 — Orchestrateur LangGraph

### Décision 17 : relancer un seul agent ne passe pas par le graphe

**Quoi** : `agents/orchestrator.py` ne propose aucun mécanisme de reprise
partielle (pas de checkpointing LangGraph, pas de "rejouer à partir du
nœud X"). Pour relancer un seul agent, on appelle directement son script
CLI autonome — `run_requirements.py`, `run_risk.py` ou
`run_testcases.py` — exactement comme aux étapes 1 à 3.

**Pourquoi** : la consigne du projet demande la "possibilité de relancer
un agent seul sans refaire toute la chaîne". LangGraph sait faire ça
nativement via un *checkpointer* (persistance de l'état du graphe entre
exécutions, reprise à un nœud donné). Mais ça ajoute une vraie complexité
(stockage de l'état, gestion de versions de state, sérialisation) pour un
besoin déjà entièrement couvert par un choix de conception antérieur : en
gardant chaque agent appelable indépendamment depuis sa propre CLI
(Décisions 1 et 8), "relancer un agent seul" n'a jamais nécessité de
passer par le graphe — c'est juste "exécuter le script de cet agent".
Le graphe LangGraph ne sert donc qu'à *enchaîner automatiquement* les 3
agents quand on veut tout faire d'un coup, pas à orchestrer des reprises
partielles. Ajouter du checkpointing maintenant aurait été de la
sur-ingénierie pour un besoin déjà résolu autrement.

**Alternative écartée** : utiliser un `Checkpointer` LangGraph (ex.
`MemorySaver` ou un saver sur disque) pour permettre de reprendre le
graphe à partir du nœud `risk` sans rejouer `requirements`. Rejeté pour
le MVP — à reconsidérer seulement si la chaîne de scripts CLI
indépendants s'avère insuffisante en pratique.

### Décision 18 : l'approbation humaine est un flag CLI consommé dans l'état, pas une pause d'exécution interactive

**Quoi** : le graphe ne s'arrête jamais pour attendre une saisie humaine
en cours d'exécution. La décision d'approbation (`--approve`) est prise
*avant* de lancer le graphe, en ligne de commande, et injectée dans
`PipelineState["approved"]` dès le départ. Le nœud conditionnel
`approval_gate` lit simplement cette valeur pour décider d'aller vers
`promote` ou vers `END`.

**Pourquoi** : LangGraph propose un mécanisme `interrupt()` pour mettre le
graphe en pause au milieu de l'exécution et attendre une vraie saisie
humaine avant de continuer. C'est plus proche du sens littéral de
"human-in-the-loop", mais ça demande un checkpointer pour persister
l'état pendant la pause, et complique le test du graphe (il faut simuler
une reprise après interruption). Pour ce MVP, le flux réel attendu n'est
pas "le programme attend que je tape oui" — c'est "je lance la
génération, je vais lire les fichiers dans `artifacts/generated_tests/`
avec mon éditeur, *puis* je relance avec `--approve` une fois convaincu".
Modéliser ça comme deux invocations CLI séparées (avec ou sans
`--approve`) colle exactement à ce flux réel et reste trivialement
testable sans dépendance à un état persisté entre deux processus.

**Alternative écartée** : `interrupt()` + reprise du graphe après lecture
humaine. Rejeté pour le MVP car plus complexe à tester et à expliquer
sans bénéfice réel ici — le graphe ne reste de toute façon jamais "ouvert"
en arrière-plan entre la génération et la décision humaine, donc une pause
in-process n'apporterait rien par rapport à deux commandes séparées.

### Décision 19 : la porte d'approbation traite "non approuvé" et "erreur" de la même façon (route `halt`)

**Quoi** : `approval_gate()` retourne `"halt"` à la fois quand
`state["errors"]` n'est pas vide ET quand `state["approved"]` est faux.
Les deux cas mènent à la même destination (`END`, sans passer par
`promote`).

**Pourquoi** : du point de vue de la sécurité de la chaîne, ce sont deux
formes du même principe : *en l'absence d'un signal positif explicite
("tout s'est bien passé" + "un humain a validé"), on ne touche jamais à
`/tests/webgoat`*. Plutôt que d'avoir deux chemins de sortie différents
(un pour "erreur", un pour "pas encore approuvé") qui dupliqueraient la
même garantie, un seul chemin "halt" couvre les deux cas. Le test
manuel (Décision 22 ci-dessous) vérifie explicitement qu'une erreur dans
`RequirementsAgent`, même avec `--approve`, ne déclenche jamais
`promote_node`.

**Alternative écartée** : deux routes de sortie distinctes
("error_halt" vs "awaiting_approval"). Rejeté car ça n'aurait rien
changé au comportement, seulement ajouté un embranchement inutile dans le
graphe pour un MVP.

### Décision 20 : `promote_node` copie les fichiers, ne les déplace jamais

**Quoi** : `shutil.copyfile()`, pas `shutil.move()`. Une fois promu, le
stub reste à la fois dans `artifacts/generated_tests/` et dans
`tests/webgoat/`.

**Pourquoi** : c'est une application directe de la contrainte déjà posée
au tout début du projet — "logs et artefacts intermédiaires conservés
pour audit, pas de suppression automatique". Si `promote_node` déplaçait
le fichier, on perdrait la trace de "voici exactement ce que l'agent a
généré avant review humaine", qui est précisément ce qu'on veut pouvoir
retrouver plus tard (par exemple pour comprendre pourquoi un sélecteur a
été modifié entre la génération et la version approuvée).

**Alternative écartée** : déplacer le fichier (`shutil.move`). Rejeté
car ça casse la piste d'audit entre "ce que l'IA a produit" et "ce qui a
été approuvé et potentiellement modifié par un humain".

### Décision 21 : accumulation manuelle de `state["errors"]` (pas de reducer LangGraph)

**Quoi** : chaque nœud qui peut échouer retourne explicitement
`{"errors": state["errors"] + [f"...: {exc}"]}` plutôt que de s'appuyer
sur un mécanisme d'agrégation automatique de LangGraph.

**Pourquoi** : c'est un piège classique pour qui débute avec LangGraph,
donc ça vaut la peine de le documenter. Par défaut, quand un nœud
retourne un dictionnaire partiel, LangGraph **remplace** la valeur de
chaque clé dans le state, il ne la fusionne pas automatiquement. Pour
qu'une liste s'accumule au fil des nœuds (ex. la liste des erreurs),
il existe deux approches : (1) déclarer le champ avec un *reducer* via
`Annotated[list[str], operator.add]` dans le `TypedDict`, et laisser
LangGraph faire l'addition automatiquement, ou (2) faire la concaténation
soi-même dans le corps du nœud, comme c'est fait ici. J'ai choisi
l'option 2 parce que dans ce graphe, un seul nœud à la fois peut écrire
dans `errors` à un instant donné (le graphe est séquentiel, pas
parallèle) — un reducer automatique n'apporterait rien de plus qu'une
ligne de code explicite, et la version explicite est plus lisible pour
quelqu'un qui découvre LangGraph (on voit directement "j'ajoute à la
liste existante" sans avoir à connaître le concept de reducer).

**Alternative écartée** : `Annotated[list[str], operator.add]`. À
reconsidérer si le graphe devient parallèle (plusieurs nœuds pouvant
écrire dans `errors` au même tick) — c'est exactement le cas où un
reducer automatique devient nécessaire plutôt qu'esthétique.

### Décision 22 : test du graphe avec des agents factices (mock), jamais d'appel API réel

**Quoi** : pour valider le câblage du graphe (ordre des nœuds, routage
conditionnel, court-circuit sur erreur), j'ai remplacé
`RequirementsAgent`, `RiskAgent` et `TestCaseAgent` par de fausses classes
ne faisant aucun appel réseau, via `unittest.mock.patch`. Trois scénarios
ont été vérifiés mécaniquement : sans `--approve` (aucune promotion),
avec `--approve` (promotion effective), et avec une erreur simulée dans
le premier agent même avec `--approve` (aucune promotion, les étapes
suivantes sont sautées).

**Pourquoi** : la logique de l'orchestrateur (qui appelle qui, dans quel
ordre, sous quelle condition) est indépendante du contenu généré par
chaque agent. La tester avec de vrais appels Claude aurait mélangé deux
préoccupations différentes — "le graphe est-il câblé correctement ?" et
"le LLM produit-il un bon résultat ?" — alors que la seconde question a
déjà été validée séparément aux étapes 1 à 3. C'est le même principe que
la Décision 16 (tester réellement plutôt que sur le papier), appliqué
cette fois à un composant qui n'a pas besoin d'une vraie clé API pour
être validé : on isole ce qui peut l'être.

**Alternative écartée** : se contenter d'une relecture du code sans
exécution. Rejeté — la Décision 16 a déjà montré qu'un bug d'apparence
triviale peut passer inaperçu sans exécution réelle, et le routage
conditionnel d'un graphe est justement le genre de logique où une
inversion de condition (`if approved` vs `if not approved`) est facile à
rater à la simple lecture.

---

## Projet complet (V1)

Les 4 étapes prévues sont maintenant implémentées : Agent Exigences,
Agent Risques, Agent Test Cases, et l'orchestrateur LangGraph avec sa
porte d'approbation humaine. Les extensions possibles (lessons WebGoat
supplémentaires, vrai mécanisme `interrupt()`, export Markdown des
rapports de risque, sélecteurs validés automatiquement via une inspection
du DOM WebGoat) ne sont pas dans le périmètre de ce MVP et n'ont donc pas
été anticipées dans le code — si elles sont un jour nécessaires, elles
seront documentées ici au moment où elles seront réellement implémentées,
pas avant.

### Décision 23 : bug détecté pendant une passe de vérification post-MVP — erreurs non catchées dans `run_requirements.py` / `run_risk.py`

**Quoi** : dans `run_requirements.py` et `run_risk.py`, `RequirementsAgent()`
/ `RiskAgent()` étaient instanciés *avant* le bloc `try/except` de
`main()`. Résultat : si `ANTHROPIC_API_KEY` est absent, l'erreur
`RuntimeError` levée par `BaseAgent.__init__` n'était jamais interceptée
— l'utilisateur recevait une traceback Python brute au lieu du message
clair attendu ("Run failed: ..."). Corrigé en déplaçant la construction
de l'agent à l'intérieur du `try`.

**Pourquoi je note ça ici** : ce bug a été trouvé en installant
réellement toutes les dépendances de `requirements.txt` dans un
environnement virtuel et en exécutant chaque script CLI sans clé API
configurée — exactement le scénario que rencontrera n'importe qui clonant
ce dépôt pour la première fois sans avoir encore créé son `.env`. C'est
le même principe que la Décision 16 et la Décision 22 (tester en
exécutant, pas seulement en relisant), mais appliqué cette fois au chemin
d'erreur le plus probable en pratique : l'oubli de configuration, pas une
panne réseau exotique. Le détail technique à retenir : un appel de
constructeur qui peut échouer doit être *dans* le bloc protégé, pas
juste l'appel qui suit.

**Alternative écartée** : ne rien changer, en estimant qu'une traceback
Python reste lisible pour un développeur. Rejeté — le message d'erreur
explicite existait déjà dans le code (`"ANTHROPIC_API_KEY is not set..."`),
il suffisait qu'il soit effectivement affiché au lieu d'être noyé dans
une pile d'appels.

### Décision 24 : bug découvert avec la première vraie exécution — Background Gherkin silencieusement perdu

**Quoi** : au premier vrai appel API à Claude (Agent Exigences, module
`sqli`), le modèle a produit un bloc `Background:` — une construction
Gherkin standard regroupant les étapes partagées par tous les scénarios
(navigation vers le module, connexion). Mon parseur initial (`section`
ad hoc basée sur `in_description`) ne reconnaissait pas ce mot-clé. Les
steps du Background (`Given the user has navigated...`, `And the user is
authenticated...`) se retrouvaient silencieusement fusionnés dans le champ
`description` de la Feature, complètement perdus pour la génération de
stubs. Résultat : chaque test généré aurait manqué les étapes d'init
communes.

Corrections appliquées :
- `gherkin_parser.py` réécrit avec une vraie machine à états (`section =
  "header" → "background" → "scenario"`) plutôt que l'approche à base
  de `in_description`. Ajout du champ `background_steps: list[tuple[str,
  str]]` sur `Feature`. Les lignes de commentaire (`# ---`) sont
  maintenant explicitement ignorées partout.
- `testcase_agent.py` : `_render_scenario` accepte maintenant les
  `background_steps` et les préfixe dans chaque fonction de test avec un
  marqueur `# --- Background (applies to every scenario) ---`.
- `prompts/requirements_agent_system.txt` : le contrat entre le prompt et
  le parseur est maintenant explicite — le Background est autorisé et son
  comportement décrit, et les constructions avancées (Scenario Outline,
  Examples, Doc Strings, Data Tables) sont explicitement interdites, avec
  la raison ("le parseur aval ne les comprend pas").

**Leçon principale** : la Décision 14 ("parseur maison car on contrôle
la grammaire via notre prompt") avait une hypothèse cachée — que le LLM
produirait uniquement le sous-ensemble de Gherkin décrit dans le prompt,
sans rien y ajouter. C'est faux : Claude, entraîné sur beaucoup
d'exemples Gherkin réels qui utilisent Background, a naturellement produit
du Background même sans l'avoir été explicitement encouragé. La
correction juste ici n'est *pas* d'interdire le Background dans le prompt
(ce serait aller contre le sens de la grammaire et resterait fragile : on
ne peut pas tout interdire), mais de *rendre le parseur robuste à ce que
le LLM peut naturellement produire*. C'est un principe général qui
s'applique à tout système où la sortie d'un LLM est consommée par du code
déterministe : ne pas supposer que le LLM n'utilisera que la forme
minimale ; défendre le parseur contre les variantes idiomatiques de
l'artefact qu'on lui demande de produire.

### Décision 25 : timeout de 90 secondes ajouté au client Anthropic (bug découvert en exécution réelle)

**Quoi** : le constructeur `Anthropic(...)` dans `BaseAgent.__init__` reçoit
maintenant `timeout=90.0`. Auparavant, aucun timeout n'était configuré.

**Pourquoi** : lors des premiers vrais appels API en conditions réelles
(Risk Agent sur le module `sqli`), les processus ont passé 15-18 minutes
bloqués sans jamais terminer ni échouer. La cause : le SDK Anthropic
n'a **pas** de timeout par défaut (ou un timeout très long dépendant de
la version). Une lenteur réseau transitoire côté API faisait donc
"pendre" le processus indéfiniment, sans jamais déclencher le mécanisme
de retry prévu dans `call_model`. En ajoutant un timeout au niveau du
client, tout appel dépassant 90 secondes lève une `APITimeoutError` —
qui est une sous-classe de `APIError`, donc déjà catchée par le bloc
`except (APIError, APIStatusError)` dans `call_model` et automatiquement
retenté. Le timeout de 90 secondes est calibré pour dépasser largement le
temps normal d'une réponse Claude (typ. < 30s pour nos prompts) tout en
évitant un blocage de plusieurs minutes en cas de problème réseau.

**Ce que ce bug enseigne** : la logique de retry de `BaseAgent` ne
protège que contre les erreurs *connues du SDK* (`APIError`,
`APIStatusError`). Un appel réseau qui ne répond jamais — sans erreur,
sans timeout — ne déclenche rien, et le processus reste suspendu pour
toujours. C'est un exemple de "défense en profondeur" : la logique de
retry ne suffit pas sans un mécanisme orthogonal (le timeout) qui force
le SDK à *lever* une erreur quand la connexion est morte.

### État réel de validation, étape par étape

Pour être précis sur ce qui a été vérifié et comment, plutôt que de
laisser planer une impression de "tout marche" :

- **Agent Exigences** : testé sur le module `sqli` avec un vrai appel
  Claude. Résultat : Gherkin de qualité avec 11 scénarios (3 @nominal,
  4 @edge-case, 4 @attack) et un bloc `Background:` — ce qui a déclenché
  la correction du parseur (Décision 24).
- **Agent Risques** : testé sur le module `sqli` après correction du
  timeout (Décision 25). Résultat : JSON valide, vecteur
  `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:L`, score CVSS 9.4 (critical),
  justification détaillée et cohérente avec la nature de SQLi.
- **Agent Test Cases** : testé de bout en bout avec un `.feature`
  d'exemple réaliste, sans appel API (il n'en fait aucun). Un bug réel a
  été trouvé et corrigé (Décision 16).
- **Orchestrateur LangGraph** : câblage du graphe testé avec des agents
  factices (Décision 22), sans appel API. La formule CVSS a été testée
  séparément contre des vecteurs de référence connus (Décision 9).
- **CLI (`run_*.py`)** : testées pour leur comportement d'erreur (clé API
  absente, fichier `.feature` manquant) avec toutes les dépendances de
  `requirements.txt` réellement installées dans un environnement
  virtuel. Un bug a été trouvé et corrigé (Décision 23).
- **Playwright / WebGoat réel** : jamais exercé. Les stubs générés
  contiennent uniquement des `TODO`, donc il n'y a rien d'exécutable
  contre une vraie instance WebGoat avant qu'un humain ne remplisse les
  sélecteurs — ce qui est le comportement voulu, pas une lacune.

Autrement dit : la **plomberie** du projet (comment les pièces
s'assemblent, comment les erreurs se propagent, comment les CLI se
comportent) est vérifiée par exécution réelle. Le **contenu** produit par
les deux agents qui appellent réellement Claude n'a jamais été observé
en conditions réelles dans cet environnement — c'est la prochaine chose à
valider avec une vraie clé API avant de faire confiance aux artefacts
générés.
