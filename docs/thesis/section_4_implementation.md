# 4. Implémentation

Cette section détaille la mise en œuvre concrète du chatbot juridique, depuis les choix technologiques jusqu'à l'interface utilisateur. L'objectif est de présenter les décisions d'ingénierie prises, les compromis effectués et les solutions techniques retenues pour répondre aux exigences fonctionnelles et non-fonctionnelles définies dans la section 3.

---

## 4.1. Stack Technologique

### 4.1.1. Philosophie de Conception

L'architecture technologique du système a été guidée par trois principes directeurs. Premièrement, la **pragmaticité** : nous avons privilégié des technologies matures et bien documentées plutôt que des solutions expérimentales, afin de réduire les risques techniques et faciliter la maintenance. Deuxièmement, la **cohérence de l'écosystème** : le choix de Python pour le backend permet d'accéder nativement à l'écosystème de l'apprentissage automatique (PyTorch, Hugging Face, LangChain) sans nécessiter de ponts inter-langages complexes. Troisièmement, la **séparation des préoccupations** : chaque composant du système possède une responsabilité unique et communique avec les autres via des interfaces bien définies.

### 4.1.2. Architecture en Couches

Le système adopte une architecture en couches classique, comprenant une couche de présentation, une couche applicative, une couche métier et une couche de persistance. Cette organisation facilite l'évolution indépendante de chaque niveau et permet de remplacer un composant sans impacter les autres.

La **couche de présentation** est implémentée sous forme d'une application web monopage (SPA) utilisant le framework Angular dans sa version 19. Ce choix s'explique par la maturité du framework, son système de typage statique via TypeScript qui réduit les erreurs à l'exécution, et son écosystème riche en composants réutilisables. L'interface utilisateur exploite la bibliothèque Angular Material pour garantir une cohérence visuelle conforme aux standards Material Design, complétée par TailwindCSS pour les ajustements de style spécifiques.

La **couche applicative** expose une API REST implémentée avec FastAPI, un framework Python moderne reconnu pour ses performances comparables à Node.js et Go grâce à son architecture asynchrone. FastAPI génère automatiquement une documentation OpenAPI, facilitant les tests et l'intégration avec le frontend. Le serveur ASGI Uvicorn assure l'exécution des requêtes concurrentes.

La **couche métier** contient la logique RAG (Retrieval-Augmented Generation) proprement dite. Elle orchestre les modèles d'intelligence artificielle, gère les requêtes vers la base vectorielle et construit les prompts pour le modèle de génération. Cette couche constitue le cœur algorithmique du système.

La **couche de persistance** repose sur PostgreSQL, choisi pour sa capacité à unifier le stockage relationnel traditionnel et le stockage vectoriel via l'extension PGVector. Cette approche évite la complexité d'une architecture polyglotte qui aurait nécessité de synchroniser une base relationnelle avec une base vectorielle dédiée comme Pinecone ou Weaviate.

### 4.1.3. Modèles d'Intelligence Artificielle

Le système mobilise trois modèles distincts, chacun optimisé pour une tâche spécifique du pipeline RAG.

Le **modèle d'embedding** Qwen3-Embedding-0.6B, développé par Alibaba, transforme les textes en représentations vectorielles denses de 1024 dimensions. Ce modèle a été sélectionné pour son excellent rapport performance/taille : avec seulement 600 millions de paramètres, il atteint des scores compétitifs sur les benchmarks de recherche sémantique multilingue tout en restant exécutable sur CPU en temps raisonnable. Son support natif du français et sa capacité à recevoir des instructions (instruction-tuning) permettent d'orienter l'embedding vers la tâche de recherche juridique.

Le **modèle de réordonnancement** BGE-Reranker-Base, développé par le Beijing Academy of Artificial Intelligence, est un cross-encoder de 278 millions de paramètres. Contrairement aux bi-encodeurs qui traitent séparément la requête et les documents, le cross-encoder évalue conjointement chaque paire (requête, document) en faisant interagir leurs tokens via le mécanisme d'attention croisée. Cette approche, plus coûteuse en calcul, capture des relations de pertinence plus fines et permet de réordonner avec précision les candidats issus de la phase de récupération.

Le **modèle de génération** GPT-3.5-Turbo d'OpenAI produit les réponses en langage naturel. Le recours à une API externe plutôt qu'à un modèle local s'explique par les contraintes matérielles du projet : les modèles de génération de qualité comparable (Llama 2 70B, Mixtral) nécessitent des ressources GPU significatives pour une inférence en temps interactif. GPT-3.5-Turbo offre un compromis satisfaisant entre qualité de génération, latence et coût.

### 4.1.4. Infrastructure et Déploiement

L'infrastructure de déploiement exploite Docker et Docker Compose pour garantir la reproductibilité de l'environnement. Trois conteneurs constituent le système : le conteneur PostgreSQL avec l'extension PGVector pré-installée, le conteneur de l'API Python et un conteneur PgAdmin pour l'administration de la base de données en développement.

Une particularité de notre architecture réside dans la séparation physique entre le calcul et le stockage. La base de données PostgreSQL est hébergée sur un Raspberry Pi 4 connecté au réseau local, tandis que les modèles d'intelligence artificielle s'exécutent sur la machine de développement principale. Cette distribution permet d'isoler les données persistantes de l'environnement de calcul et d'économiser la mémoire vive de la machine hôte pour l'exécution des modèles, qui requièrent environ 2 Go de RAM cumulés.

---

## 4.2. Détails d'Implémentation

### 4.2.1. Organisation du Code

L'application backend suit une structure modulaire inspirée des bonnes pratiques de développement Python. Le point d'entrée `main.py` configure l'application FastAPI et enregistre les routes. Le module `api` contient les définitions des endpoints REST. Le module `models` définit les schémas de validation Pydantic qui garantissent la conformité des données entrantes et sortantes. Enfin, le module `rag` encapsule toute la logique du moteur de recherche et de génération.

L'application frontend adopte l'architecture par composants caractéristique d'Angular. Un composant principal gère l'interface de chat, incluant l'affichage des messages, la saisie utilisateur et le sélecteur de mode. Un service dédié encapsule les communications HTTP avec l'API backend, permettant une séparation claire entre la logique de présentation et la logique d'accès aux données.

### 4.2.2. Gestion des Ressources

L'implémentation porte une attention particulière à la gestion efficace des ressources, contrainte par l'exécution sur matériel grand public.

Le moteur RAG est implémenté selon le patron de conception Singleton, garantissant qu'une unique instance est partagée entre toutes les requêtes HTTP. Cette approche évite de recharger les modèles d'embedding et de reranking à chaque requête, ce qui imposerait un délai de 15 à 20 secondes inacceptable pour l'expérience utilisateur.

Les modèles sont chargés selon le principe du « lazy loading » : plutôt que d'initialiser tous les composants au démarrage de l'application, chaque modèle n'est chargé en mémoire qu'à sa première utilisation effective. Cette stratégie accélère le temps de démarrage de l'application et évite de monopoliser la mémoire pour des ressources potentiellement inutilisées.

L'accès à la base de données s'effectue via un pool de connexions, dimensionné entre 1 et 10 connexions simultanées. Ce mécanisme évite le coût d'établissement d'une nouvelle connexion TCP à chaque requête tout en limitant la charge sur le serveur PostgreSQL du Raspberry Pi.

### 4.2.3. Traitement des Requêtes

Le flux de traitement d'une requête utilisateur s'articule en plusieurs étapes orchestrées par l'endpoint principal de l'API.

À la réception d'une requête, le système identifie d'abord le mode de fonctionnement souhaité parmi trois options : « naive » pour une recherche vectorielle pure servant de baseline, « advanced » pour la recherche hybride avec réordonnancement, et « compare » pour une exécution parallèle des deux approches permettant une comparaison côte-à-côte.

En mode avancé, la requête utilisateur est d'abord analysée par une expression régulière spécialisée qui détecte les références explicites à des articles juridiques. Cette étape de pré-traitement est cruciale car les utilisateurs du domaine juridique mentionnent fréquemment des articles spécifiques (« l'article L. 217-3 », « art. L221-18 »). Lorsqu'une telle référence est détectée, le système la normalise en un identifiant standardisé et ajuste sa stratégie de recherche pour privilégier la correspondance exacte.

La phase de récupération lance ensuite parallèlement une recherche vectorielle et une recherche lexicale. La requête est encodée par le modèle d'embedding et comparée aux vecteurs stockés via l'opérateur de distance cosinus de PGVector. Simultanément, le système de recherche plein texte de PostgreSQL identifie les articles contenant les termes de la requête. Les résultats des deux sources sont fusionnés et dédupliqués.

Les candidats fusionnés sont ensuite soumis au cross-encoder de réordonnancement. Celui-ci évalue indépendamment la pertinence de chaque paire (requête, article) et produit un score de confiance. Un mécanisme de protection garantit que les articles correspondant exactement à une référence explicite de l'utilisateur conservent un score maximal, reflétant la primauté de l'intention explicite dans le contexte juridique.

Les cinq documents les mieux classés sont finalement injectés dans un prompt structuré, accompagnés d'instructions précises de comportement pour le modèle de génération. La réponse générée est retournée au frontend avec les métadonnées des sources utilisées.

### 4.2.4. Contrat d'Interface

La communication entre le frontend et le backend s'appuie sur un contrat d'interface rigoureux défini via des schémas Pydantic côté Python et des interfaces TypeScript côté Angular.

La requête entrante spécifie la question de l'utilisateur et le mode de fonctionnement souhaité. La réponse sortante peut prendre deux formes selon le mode : en mode simple, elle contient la réponse générée, la liste des sources avec leurs scores de pertinence et le temps de traitement ; en mode comparaison, elle contient les résultats complets des deux pipelines permettant un affichage côte-à-côte.

Cette structuration explicite des échanges facilite l'évolution indépendante du frontend et du backend, chaque équipe pouvant travailler sur sa partie tant que le contrat est respecté.

---

## 4.3. Optimisation Matérielle

L'un des défis majeurs de ce projet réside dans la nécessité d'exécuter des modèles d'intelligence artificielle complexes sur du matériel grand public. Cette section analyse les contraintes rencontrées, les stratégies d'optimisation mises en œuvre et les compromis acceptés pour garantir des performances acceptables dans un contexte de ressources limitées.

### 4.3.1. Contexte et Contraintes Matérielles

Le développement s'est effectué dans un environnement représentatif des conditions réalistes d'un projet académique ou d'une petite structure. La machine de développement principale est un ordinateur portable disposant de 8 à 16 Go de mémoire vive, équipé d'un processeur multi-cœur mais dépourvu de carte graphique dédiée. Cette absence de GPU exclut d'emblée l'accélération matérielle pour l'inférence des réseaux de neurones, une contrainte qui a profondément influencé les choix architecturaux du projet.

Le serveur de base de données constitue une contrainte supplémentaire. Hébergé sur un Raspberry Pi 4 doté de 4 Go de RAM et d'un processeur ARM à quatre cœurs cadencé à 1,5 GHz, ce micro-ordinateur monocarte offre des performances modestes mais suffisantes pour servir une base de données PostgreSQL de taille raisonnable. Le choix de cette plateforme répond à des considérations pratiques : faible encombrement, consommation électrique négligeable (environ 5 watts sous charge) et possibilité de fonctionnement continu sans supervision.

Ces limitations matérielles, loin d'être des obstacles insurmontables, ont guidé l'ensemble des décisions d'implémentation vers des solutions économes en ressources. Elles reflètent également une réalité importante : les systèmes d'intelligence artificielle ne nécessitent pas systématiquement des infrastructures coûteuses pour délivrer une valeur utilisateur significative.

### 4.3.2. Inférence sur Processeur Central

L'exécution de modèles de deep learning sur CPU plutôt que GPU constitue un défi technique majeur. Les architectures Transformer, sur lesquelles reposent les modèles d'embedding et de reranking, ont été conçues pour exploiter le parallélisme massif des cartes graphiques. Leur exécution sur processeur central impose des adaptations significatives.

La première stratégie consiste à sélectionner des modèles de taille appropriée. Les modèles de plusieurs milliards de paramètres, bien que performants, sont inutilisables sur CPU en raison de temps d'inférence se comptant en dizaines de secondes. Le modèle d'embedding Qwen3-Embedding-0.6B, avec ses 600 millions de paramètres, représente un compromis acceptable : suffisamment expressif pour capturer les nuances sémantiques du langage juridique, suffisamment compact pour une inférence en temps interactif.

La deuxième stratégie concerne la configuration de l'environnement d'exécution. Les bibliothèques PyTorch et Hugging Face Transformers proposent diverses options d'optimisation CPU, notamment la vectorisation SIMD et le multi-threading. Cependant, dans un contexte de serveur web asynchrone où plusieurs requêtes peuvent être traitées simultanément, la parallélisation interne des modèles peut entrer en conflit avec la gestion des threads du serveur ASGI. Pour cette raison, la parallélisation des tokenizers a été explicitement désactivée, privilégiant la stabilité à la performance brute.

Les mesures empiriques réalisées sur la configuration cible montrent des temps d'inférence acceptables pour une utilisation interactive. L'encodage d'une requête textuelle en vecteur dense requiert environ 200 millisecondes. Le réordonnancement d'une liste de 50 documents candidats par le cross-encoder nécessite environ 800 millisecondes. Ces latences, bien que significativement supérieures à celles atteignables sur GPU (facteur 10 à 20), demeurent compatibles avec les attentes des utilisateurs d'applications web conversationnelles.

### 4.3.3. Architecture Distribuée Calcul-Stockage

Une particularité de l'infrastructure déployée réside dans la séparation physique entre les composants de calcul et de stockage. Cette architecture, parfois qualifiée de « disaggregated », distribue les responsabilités entre deux machines distinctes connectées par le réseau local.

La figure ci-dessous illustre cette distribution des composants :

```
┌─────────────────────────────────────┐      ┌──────────────────────────────┐
│     MACHINE HÔTE (8-16 Go RAM)      │      │   RASPBERRY PI 4 (4 Go RAM)  │
│                                     │      │                              │
│  ┌─────────────────────────────┐    │      │  ┌────────────────────────┐  │
│  │      FastAPI + Uvicorn      │    │      │  │     PostgreSQL 16      │  │
│  │    (Serveur HTTP/REST)      │    │      │  │    + PGVector 0.5      │  │
│  └─────────────────────────────┘    │      │  └────────────────────────┘  │
│              │                      │      │             │                │
│  ┌───────────┴───────────┐          │      │  ┌──────────┴─────────────┐  │
│  │                       │          │      │  │                        │  │
│  ▼                       ▼          │      │  ▼                        ▼  │
│ ┌────────────┐  ┌────────────┐      │      │ ┌──────────┐  ┌───────────┐  │
│ │  Qwen3     │  │    BGE     │      │ TCP  │ │  Index   │  │   Index   │  │
│ │ Embedding  │  │  Reranker  │◄─────┼──────┼►│   HNSW   │  │    GIN    │  │
│ │  (0.6B)    │  │   (278M)   │      │      │ │(Vecteurs)│  │(Plein texte)│ │
│ └────────────┘  └────────────┘      │      │ └──────────┘  └───────────┘  │
│              │                      │      │                              │
│              ▼                      │      └──────────────────────────────┘
│  ┌─────────────────────────────┐    │               192.168.1.3
│  │      API OpenAI Cloud       │    │
│  │      (GPT-3.5-Turbo)        │    │
│  └─────────────────────────────┘    │
│                                     │
└─────────────────────────────────────┘
          Machine de développement
```

_Figure 4.1 – Architecture distribuée calcul-stockage_

La machine hôte principale concentre les tâches de calcul intensif : exécution des modèles d'embedding et de reranking, traitement des requêtes HTTP, communication avec l'API OpenAI. Elle bénéficie ainsi de l'intégralité de sa mémoire vive pour charger les modèles, sans concurrence avec les processus de base de données.

Le Raspberry Pi assume la responsabilité du stockage persistant : base de données PostgreSQL, index vectoriels HNSW, index de recherche plein texte GIN. Sa faible consommation électrique permet un fonctionnement continu, garantissant la disponibilité des données indépendamment de l'état de la machine de développement principale. Cette isolation présente un avantage pratique considérable : les cycles de développement impliquant des redémarrages fréquents de la machine hôte n'affectent pas l'intégrité du corpus juridique indexé.

Cette architecture introduit néanmoins une latence réseau pour chaque interaction avec la base de données. Sur un réseau local filaire Gigabit, cette latence reste négligeable (inférieure à 1 milliseconde pour l'établissement de connexion). Le temps de réponse des requêtes SQL optimisées se situe typiquement entre 30 et 100 millisecondes, dominé par l'exécution des requêtes plutôt que par le transport réseau.

### 4.3.4. Optimisation des Structures d'Indexation

Les performances de la phase de récupération dépendent critiquement de l'efficacité des index utilisés. Le système exploite deux types d'index complémentaires, chacun optimisé pour un paradigme de recherche distinct.

L'index HNSW (Hierarchical Navigable Small World) accélère la recherche vectorielle approximative. Cet algorithme, proposé par Malkov et Yashunin en 2018, construit un graphe de voisinage permettant de localiser rapidement les vecteurs les plus proches d'une requête sans parcourir exhaustivement l'ensemble du corpus. Le paramètre `m`, fixé à 16, contrôle le degré de chaque nœud dans le graphe : une valeur plus élevée améliore la précision du rappel au prix d'une consommation mémoire accrue et d'un temps de construction plus long. Le paramètre `ef_construction`, fixé à 64, détermine la profondeur de recherche durant la phase de construction de l'index, influençant la qualité de la structure sans impact sur les performances à l'exécution.

Pour un corpus de 500 articles juridiques encodés en vecteurs de 1024 dimensions (représentation en simple précision flottante), l'index HNSW occupe environ 4 Mo de mémoire. Cette empreinte modeste permet son chargement intégral en RAM même sur le Raspberry Pi, garantissant des temps de recherche inférieurs à 50 millisecondes pour un rappel des 50 plus proches voisins.

L'index GIN (Generalized Inverted Index) supporte la recherche plein texte. Cette structure de données inverse associe chaque terme du vocabulaire aux documents le contenant, permettant une évaluation efficace des requêtes booléennes et des scores de pertinence TF-IDF. La configuration française active la lemmatisation et le filtrage des mots vides, améliorant la qualité des résultats pour les requêtes en langue naturelle.

### 4.3.5. Analyse des Performances Bout-en-Bout

L'évaluation des performances du système nécessite une analyse décomposée de la latence à chaque étape du pipeline. Les mesures présentées correspondent à des moyennes observées sur un échantillon représentatif de requêtes, dans les conditions matérielles décrites précédemment.

Le tableau suivant synthétise les latences mesurées pour chaque phase du pipeline :

| Phase                      | Composant            | Latence moyenne | % du total |
| -------------------------- | -------------------- | --------------- | ---------- |
| 1. Embedding de la requête | Qwen3-Embedding-0.6B | ~200 ms         | 8%         |
| 2a. Recherche vectorielle  | Index HNSW           | ~50 ms          | 2%         |
| 2b. Recherche plein texte  | Index GIN/TSVector   | ~30 ms          | 1%         |
| 3. Réordonnancement        | BGE-Reranker-Base    | ~800 ms         | 32%        |
| 4. Génération              | OpenAI GPT-3.5-Turbo | ~1400 ms        | 56%        |
| **Total**                  |                      | **~2500 ms**    | 100%       |

_Tableau 4.1 – Décomposition des latences du pipeline RAG (mode avancé)_

La première phase, l'encodage de la requête utilisateur en vecteur dense, requiert environ 200 millisecondes. Cette durée est dominée par la propagation forward à travers le modèle Transformer du module d'embedding. La latence est relativement stable quelle que soit la longueur de la requête, les variations de taille étant absorbées par le mécanisme de padding.

La deuxième phase, la récupération des candidats, exploite les index présentés précédemment. La recherche vectorielle HNSW s'exécute en environ 50 millisecondes pour retourner les 50 voisins les plus proches. La recherche plein texte TSVector ajoute environ 30 millisecondes supplémentaires. Ces deux recherches pourraient être parallélisées ; l'implémentation actuelle les exécute séquentiellement, laissant une marge d'optimisation pour des travaux futurs.

La troisième phase, le réordonnancement par cross-encoder, constitue le goulot d'étranglement du pipeline local. L'évaluation de 50 paires (requête, document) par le modèle BGE-Reranker-Base nécessite environ 800 millisecondes sur CPU. Cette latence, proportionnelle au nombre de candidats, justifie le choix de limiter la phase de récupération à 50 documents : un ensemble plus large améliorerait marginalement le rappel tout en dégradant significativement l'expérience utilisateur.

La quatrième phase, la génération de la réponse par le modèle de langage, est déléguée à l'API cloud OpenAI. Le temps de réponse, typiquement compris entre 1 et 2 secondes, dépend de facteurs externes non maîtrisés : charge des serveurs OpenAI, latence réseau Internet, longueur de la réponse générée. Cette composante représente plus de la moitié du temps total de traitement et constitue le facteur limitant principal du système.

Le temps de réponse global, de l'ordre de 2,5 secondes en mode avancé, reste compatible avec les attentes des utilisateurs d'applications conversationnelles. Les études en interaction homme-machine suggèrent qu'un délai inférieur à 10 secondes maintient l'attention de l'utilisateur, tandis qu'un délai inférieur à 1 seconde procure une sensation d'immédiateté. Le système se situe dans une zone intermédiaire acceptable, où l'utilisateur perçoit un léger temps de réflexion cohérent avec la complexité de la tâche d'analyse juridique.

---

## 4.4. Interface Utilisateur

L'interface utilisateur constitue le point de contact entre le système technique et ses utilisateurs finaux. Sa conception répond à un double objectif : offrir une expérience d'utilisation intuitive et familière, tout en exposant les mécanismes internes du système pour faciliter l'évaluation et la compréhension de son fonctionnement.

### 4.4.1. Fondements Théoriques de la Conception

La conception de l'interface s'appuie sur les principes établis du design d'interaction, adaptés au contexte spécifique des agents conversationnels. Le paradigme du chat, popularisé par les applications de messagerie instantanée puis repris par les assistants virtuels comme ChatGPT, constitue le cadre interactionnel principal. Ce choix s'explique par la familiarité des utilisateurs avec ce mode d'échange : le format question-réponse reproduit une conversation naturelle et réduit la charge cognitive associée à l'apprentissage d'une nouvelle interface.

Cependant, l'application d'un modèle conversationnel au domaine juridique impose des adaptations importantes. Contrairement aux chatbots de service client où la rapidité prime, un assistant juridique doit inspirer confiance et transparence. Les utilisateurs doivent pouvoir évaluer la fiabilité des informations fournies et identifier les sources sur lesquelles s'appuie le système. Cette exigence de traçabilité a conduit à enrichir le paradigme du chat par des éléments d'explicabilité, notamment l'affichage systématique des sources juridiques citées et de leurs scores de pertinence.

Un second principe directeur concerne l'accessibilité de l'évaluation comparative. Le projet poursuivant un objectif académique d'étude des systèmes RAG, l'interface intègre des fonctionnalités permettant de comparer visuellement les performances de différentes approches de récupération. Cette dimension « outil de recherche », inhabituelle dans les applications grand public, reflète le positionnement du projet à l'intersection de la recherche académique et du développement logiciel.

### 4.4.2. Architecture de l'Interface

L'interface s'organise en trois zones fonctionnelles distinctes, suivant une disposition verticale classique optimisée pour la lecture sur écran.

> [Insérer capture d'écran de l'interface principale montrant les trois zones : en-tête avec sélecteur de mode, zone de conversation avec messages et sources, zone de saisie en bas]
>
> _Figure 4.2 – Vue d'ensemble de l'interface utilisateur en mode Advanced_

L'en-tête occupe la partie supérieure de l'écran et remplit deux fonctions. Il affiche l'identité de l'application – un titre accompagné d'un émoji de balance évoquant le domaine juridique – établissant le contexte d'usage dès le premier regard. Il héberge également le sélecteur de mode, un groupe de trois boutons permettant de basculer entre les configurations « Naive », « Advanced » et « Compare ». Ce positionnement en en-tête garantit la visibilité permanente du mode actif et son accessibilité immédiate.

La zone de conversation occupe l'essentiel de l'espace vertical. Elle affiche la succession des échanges entre l'utilisateur et le système, dans un format de flux vertical défilant. Chaque message est visuellement différencié selon son émetteur : alignement à droite et fond coloré pour les messages utilisateur, alignement à gauche et fond neutre pour les réponses du système. Cette convention visuelle, empruntée aux applications de messagerie, permet une identification immédiate des tours de parole.

La zone de saisie, ancrée en bas de l'écran, contient un champ de texte et un bouton d'envoi. Son positionnement fixe garantit son accessibilité permanente, même lors du défilement de la conversation. Le champ de texte accepte les requêtes en langage naturel, sans contrainte de format particulière.

### 4.4.3. Transparence et Traçabilité des Sources

Un aspect distinctif de l'interface réside dans l'affichage systématique des sources juridiques utilisées pour élaborer chaque réponse. Cette fonctionnalité répond à l'exigence de transparence critique dans le domaine juridique, où la crédibilité d'une information dépend de son ancrage dans les textes faisant autorité.

Chaque réponse du système est accompagnée d'une section « Sources » listant les articles de loi mobilisés. Pour chaque source, l'interface affiche l'identifiant normalisé de l'article (format « L217-3 » pour les articles législatifs du Code de la consommation) et un score de pertinence exprimé en pourcentage. Ce score, issu du cross-encoder de réordonnancement, quantifie la confiance du système dans l'adéquation entre l'article et la requête.

Un code couleur enrichit l'interprétation des scores : les valeurs supérieures à 80% apparaissent en vert, signalant une forte pertinence, tandis que les valeurs inférieures s'affichent en couleur ambrée, invitant à une vérification accrue. Cette graduation visuelle permet une évaluation rapide de la qualité de la récupération sans nécessiter une analyse numérique détaillée.

Ce mécanisme de transparence poursuit un double objectif. Pour l'utilisateur final, il permet de vérifier les fondements juridiques des réponses et de consulter directement les articles cités si nécessaire. Pour l'évaluateur ou le chercheur, il expose le fonctionnement interne du système RAG, facilitant le diagnostic d'éventuelles erreurs de récupération ou hallucinations du modèle de génération.

### 4.4.4. Mode Comparatif pour l'Évaluation

Le mode « Compare » constitue la fonctionnalité la plus originale de l'interface du point de vue académique. Activé par le bouton correspondant dans l'en-tête, il déclenche l'exécution parallèle des deux pipelines de récupération – naïf et avancé – et présente leurs résultats côte-à-côte.

> [Insérer capture d'écran du mode Compare montrant les deux colonnes côte-à-côte : à gauche la réponse naive avec ses sources, à droite la réponse advanced avec ses sources réordonnées]
>
> _Figure 4.3 – Vue comparative présentant les résultats des deux pipelines_

L'affichage comparatif adopte une disposition en deux colonnes sur les écrans de taille suffisante. La colonne de gauche, distinguée par un bandeau de couleur grise, présente les résultats de l'approche naïve : recherche vectorielle pure sans réordonnancement. La colonne de droite, soulignée par un bandeau bleu, affiche les résultats de l'approche avancée : récupération hybride suivie du réordonnancement par cross-encoder. Chaque colonne contient la réponse générée, la liste des sources avec leurs scores, et une indication du temps de traitement.

Cette visualisation permet une évaluation immédiate et intuitive de plusieurs dimensions. La comparaison des réponses générées révèle l'impact du choix des sources sur la qualité de la génération. L'examen des listes de sources met en évidence les différences d'ordonnancement entre les deux approches et l'effet du réordonnancement sur la sélection des articles pertinents. La comparaison des temps de traitement quantifie le surcoût computationnel de l'approche avancée.

Cette fonctionnalité transforme l'interface en véritable outil d'expérimentation, permettant aux utilisateurs – qu'ils soient chercheurs, développeurs ou simplement curieux – d'observer directement l'effet des composants du pipeline RAG sur la qualité des résultats.

### 4.4.5. Gestion des États et Retour Utilisateur

L'interface accorde une attention particulière à la communication de son état vers l'utilisateur, conformément aux heuristiques d'utilisabilité établies par Nielsen. Le principe de visibilité du statut du système se traduit par plusieurs mécanismes de retour d'information.

Durant le traitement d'une requête, un indicateur de chargement animé apparaît dans la zone de conversation, signalant explicitement que le système travaille. Simultanément, le champ de saisie et le bouton d'envoi sont désactivés, prévenant les soumissions multiples qui pourraient surcharger le backend ou créer de la confusion dans l'ordre des réponses. Cette désactivation temporaire constitue une forme de contrainte bienveillante, guidant l'utilisateur vers le comportement attendu.

Le temps de traitement, affiché dans chaque bloc de réponse, offre une indication de la complexité de la requête et contribue à calibrer les attentes des utilisateurs. En mode comparatif, l'affichage distinct des temps de traitement pour chaque approche met en évidence le surcoût de l'approche avancée, information pertinente pour l'évaluation des compromis performance/qualité.

Les situations d'erreur bénéficient d'un traitement explicite. Les échecs de communication avec le backend – timeout, erreur serveur, problème réseau – sont interceptés et présentés sous forme de messages d'erreur lisibles, évitant les échecs silencieux qui laisseraient l'utilisateur dans l'incertitude quant à la prise en compte de sa requête.

### 4.4.6. Conception Responsive et Accessibilité

L'interface implémente une conception responsive s'adaptant aux différentes tailles d'écran, des moniteurs de bureau aux téléphones mobiles. Cette adaptabilité s'appuie sur les utilitaires de grille et de breakpoints fournis par TailwindCSS.

Sur les écrans larges (largeur supérieure à 768 pixels), l'en-tête s'affiche horizontalement avec le titre et les boutons de mode alignés côte-à-côte. La vue comparative s'organise en deux colonnes permettant une comparaison visuelle directe. Sur les écrans étroits, ces éléments s'empilent verticalement : les boutons de mode passent sous le titre, et les colonnes comparatives deviennent des sections superposées. Cette réorganisation préserve l'accessibilité des fonctionnalités tout en garantissant la lisibilité du contenu.

Si l'interface n'a pas fait l'objet d'un audit d'accessibilité formel selon les critères WCAG, plusieurs bonnes pratiques ont été intégrées dès la conception. Les contrastes de couleur respectent les seuils minimaux de lisibilité. Les éléments interactifs possèdent des zones de clic suffisamment larges pour une utilisation tactile. Les états focus sont visuellement distincts, permettant une navigation au clavier. La structure sémantique du HTML (utilisation appropriée des balises `header`, `main`, `button`, `input`) facilite l'interprétation par les technologies d'assistance.

### 4.4.7. Identité Visuelle et Choix Chromatiques

L'identité visuelle de l'interface a été élaborée pour évoquer le sérieux et la fiabilité attendus d'un outil manipulant des informations juridiques, tout en maintenant une esthétique moderne et engageante.

La palette chromatique principale repose sur les nuances de gris-bleu (gamme « Slate » dans la nomenclature Tailwind), créant une atmosphère professionnelle sans austérité excessive. Ces teintes neutres servent de toile de fond permettant aux accents colorés de ressortir efficacement.

Les couleurs d'accent sont utilisées avec parcimonie pour véhiculer des significations spécifiques. Le bleu, couleur traditionnellement associée à la confiance et à la technologie, distingue les messages de l'utilisateur et les éléments interactifs. Le violet identifie le mode comparatif, créant une différenciation visuelle nette avec les modes standards. Le vert et l'ambre, au sein de la section des sources, traduisent visuellement les niveaux de pertinence élevés et modérés.

L'émoji de balance (⚖️), affiché dans l'en-tête aux côtés du titre, constitue un symbole universellement reconnu du domaine juridique. Son utilisation comme identifiant visuel établit instantanément le contexte d'usage de l'application, sans nécessiter la conception d'un logo graphique élaboré.

---

## 4.5. Synthèse de l'Implémentation

L'implémentation décrite dans cette section traduit les concepts méthodologiques présentés en section 3 en un système fonctionnel. Les choix techniques ont été guidés par les contraintes matérielles et les exigences du domaine juridique, conduisant à des compromis documentés entre performance, coût et qualité.

Le tableau suivant récapitule les principales technologies et leurs justifications :

| Composant       | Technologie           | Justification                                        |
| --------------- | --------------------- | ---------------------------------------------------- |
| Frontend        | Angular 19            | Typage statique, écosystème mature                   |
| Backend         | FastAPI               | Performance, génération automatique de documentation |
| Embedding       | Qwen3-Embedding-0.6B  | Multilingue, exécutable sur CPU                      |
| Reranking       | BGE-Reranker-Base     | Cross-encoder performant, taille modeste             |
| Génération      | GPT-3.5-Turbo         | Qualité de génération, latence acceptable            |
| Base de données | PostgreSQL + PGVector | Unification relationnel/vectoriel                    |
| Infrastructure  | Docker Compose        | Reproductibilité, isolation                          |

La section suivante présentera l'évaluation expérimentale de ce système, mesurant quantitativement et qualitativement sa capacité à répondre aux exigences définies.
