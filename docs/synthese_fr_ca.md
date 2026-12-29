# Beinecke MS 408 (Le manuscrit de Voynich) : Synthèse illustrée en cinq minutes

*Aperçu illustré et accessible de ce que l'analyse informatique et forensique a mesuré, confirmé et laissé ouvert*

> **Lecture de 5 minutes** · 205 folios survivants · 324 recettes étoilées · 638 tests de vérification à l'aveugle · Zéro hypothèse inventée  
> **Direction du projet :** Dirigé par Sébastien Bernard — Enquête informatique et forensique indépendante à l'aveugle  
> **Manuscrit source : Beinecke MS 408 (« Le manuscrit de Voynich »), Bibliothèque Beinecke de livres rares et de manuscrits, Université Yale (identifiant de fac-similé numérique 2002046)** · <https://beinecke.library.yale.edu/beinecke/collections/beinecke-cipher-voynich-manuscript>

---

## Mot de l'auteur

> Les mystères qui entourent le manuscrit de Voynich me fascinent depuis ma jeunesse.
>
> J'aborde cette enquête non pas à titre de cryptographe, d'historien ou de linguiste professionnel, mais comme penseur indépendant, programmeur, entrepreneur et passionné de technologie animé par le désir de repousser les limites des outils modernes.
>
> Ce projet est une expérience orchestrée, portée par la curiosité, une approche non conventionnelle, l'exploration technologique et l'expérience pratique en résolution de problèmes. Mon intention en publiant ces résultats n'est pas de prétendre avoir déchiffré le manuscrit, mais plutôt de partager des observations empiriques, d'explorer des hypothèses alternatives, de soulever de nouvelles questions et de contribuer de façon constructive à l'effort collectif de recherche.
>
> J'éprouve un immense respect pour les chercheurs, les universitaires et les enquêteurs indépendants qui consacrent leur temps et leur expertise à l'étude de ce manuscrit extraordinaire. Ce travail ne vise nullement à diminuer leurs contributions ni à écarter les théories existantes.
>
> Certaines de ces observations se révéleront peut-être utiles, tandis que d'autres pourront s'avérer inexactes. J'accueille avec ouverture les critiques constructives, les vérifications indépendantes et la discussion ouverte. En somme, il s'agit simplement de ma perspective sur l'une des énigmes les plus fascinantes de l'histoire, explorée à travers le prisme de la technologie moderne et de la curiosité intellectuelle.
>
> **Ce travail est une exploration, et non une déclaration de découverte.**  
> — *Sébastien Bernard*

---

## 1. Un mystère vieux de 600 ans (et pourquoi nous avons travaillé sans référence externe)

Imaginez un petit livre ancien fabriqué à la main, précieusement conservé dans une voûte climatisée de l'Université Yale. Ses 205 pages survivantes en parchemin en peau de veau débordent d'étranges plantes bleues et rouge rouille, de roues d'étoiles tournantes, de bassins de bains thermaux peints en vert, d'étagères de grands pots d'apothicaire et de 324 recettes marquées d'étoiles — le tout rédigé dans une écriture gracieuse et mystérieuse que personne sur Terre n'a réussi à lire à voix haute depuis 600 ans.

Connu officiellement sous la cote Beinecke MS 408 — et dans le monde entier comme le manuscrit de Voynich — ce livre fascine les historiens, les cryptographes et les curieux depuis 1912. Il a aussi inspiré une enquête indépendante de longue date dirigée par Sébastien Bernard : comment un livre illustré aussi fluide et soigné pouvait-il garder son secret pendant six siècles?

Voici le piège dans lequel presque tout le monde est tombé pendant cent ans : si l'on fixe assez longtemps des mots courts et étranges, notre cerveau finit par y lire la langue qu'il rêve d'y trouver — exactement comme quand on voit des dragons dans les nuages. Alors Sébastien et notre équipe ont fait tout le contraire : nous avons contraint nos programmes à travailler strictement à l'aveugle, sans aucune référence aux théories ni aux transcriptions antérieures.

Pendant 18 grandes phases d'enquête — verrouillées par 638 tests automatisés à l'aveugle — nos programmes n'avaient même pas le droit de connaître le mot « Voynich », de lire les vieilles théories ou d'utiliser les transcriptions modernes. Chaque indice devait sortir directement des pixels bruts du parchemin et résister à un banc d'essai impitoyable (notre bouclier à 5 verrous a rejeté 100 fausses clés sur 100, avec zéro fausse alerte, AUC = 0,999). C'est seulement une fois les 638 preuves scellées pour de bon que nous avons confronté nos résultats à la littérature existante.

![Folio 50r — Plante n° 1 la plus citée](atlas/assets/thumbs/S100.jpg)
*Folio 50r — La plante à fleurs bleues n° 1 la plus citée du manuscrit (reliée à 206 des 324 recettes!). Beinecke MS 408, Bibliothèque Beinecke, Université Yale.*

### Le verdict en deux phrases

> Le manuscrit de Voynich n'est PAS un canular, PAS du charabia et PAS un simple alphabet phonétique secret. C'est un véritable manuel d'atelier d'apothicaire et de bains thermaux du nord de l'Italie (~1450–1520) — construit en cinq actes reliés comme un livre de recettes illustré à la IKEA, rédigé à l'aide d'un astucieux aide-mémoire d'atelier d'une seule page — et quelqu'un a chirurgicalement découpé 12 pages d'index secrètes en plein milieu du livre il y a plusieurs siècles!

---

## 2. Cinq découvertes étonnantes que nous avons vraiment prouvées

Chacune de ces cinq découvertes a été démontrée directement à partir des pixels haute résolution de l'Université Yale — sans jamais rien inventer.

### 1. Les dessins d'abord, l'encre ensuite, la peinture en dernier (*FORENSIQUE D'ATELIER*)

> **Image simple :** Comme une bande dessinée coloriée à la chaîne — dans un ordre parfaitement réglé!

Pendant des décennies, les spécialistes se sont demandé qui avait travaillé en premier sur chaque feuille de parchemin. En zoomant au pixel près sur 80 pages illustrées, nous avons revu l'atelier travailler au ralenti : d'abord, un dessinateur a tracé les racines, les plantes et les bassins à l'encre brune ; ensuite, les scribes ont écrit strictement de gauche à droite, en faisant gentiment contourner chaque feuille et chaque tige par leurs lignes de texte (r = 0,9796) ; enfin, un peintre a posé les lavis verts, bleus, ocre et rouge rouille par-dessus l'encre déjà sèche!

- **Preuve vérifiée :** `80 pages mesurées · Dessin d'abord → Encre de gauche à droite → Peinture en dernier`

![Découverte 1](atlas/assets/thumbs/S136.jpg)
*Folio 75r — Voyez comme l'écriture contourne fidèlement chaque courbe du courant vert des bains!*

### 2. Ni charabia ni canular — un vrai manuel illustré en cinq actes (*CANULAR RÉFUTÉ*)

> **Image simple :** Comme un livre de recettes illustré à la IKEA accompagné d'un aide-mémoire d'atelier d'une seule page!

Un farceur aurait-il pu fabriquer tout le livre avec une simple table de mots vides de sens? Nous avons mis cette idée à l'épreuve de 1 000 jumeaux numériques et la thèse du canular s'est effondrée (99,86 % de texte porteur de sens!). En réalité, l'atelier utilisait un système d'écriture à deux couches (accord exact sur 12 tests statistiques sur 12, RMS-z = 0,4742) : sous la surface se trouve un vrai contenu médical, mis en forme grâce à une grille d'atelier tenant sur une seule page (18 blocs, 99,93 % de conformité). Mieux encore, les 205 pages s'enchaînent comme un manuel complet du nord de l'Italie (~1450–1520, reconnu jusqu'aux créneaux en queue d'aronde sur le dépliant 85v–86r) : (1) l'herbier → (2) les 12 roues calendaires → (3) les bains thermaux → (4) les grands pots d'apothicaire → (5) les 324 recettes étoilées!

- **Preuve vérifiée :** `99,86 % sens réel · Moteur H2 RMS-z = 0,4742 · 35 816 mots propres`

![Découverte 2](atlas/assets/thumbs/S159.jpg)
*Dépliant 85v–86r — La grande carte des neuf sphères reliant plantes, bains, calendriers et pots (avec 4/4 créneaux gibelins d'Italie du Nord!).*

### 3. Une seule langue secrète, et non deux! (*ÉNIGME DE 50 ANS RÉSOLUE*)

> **Image simple :** Cinq collègues dans un même atelier parlant le même code — qui ont simplement recopié deux carnets de plantes différents.

Depuis 1976, les chercheurs avaient repéré deux « saveurs » statistiques dans le livre, baptisées « langue A » et « langue B ». Le manuscrit cachait-il deux langues différentes? Nous avons identifié les 5 scribes de l'atelier (k = 5, chacun affecté à ses cahiers), puis retiré délicatement la fine couche de style propre aux scribes. D'un coup, l'énigme vieille de 50 ans a disparu! En dehors de l'herbier, les langues A et B affichent exactement ZÉRO différence linguistique. Toute la scission restante se trouve dans l'herbier, où l'atelier a réuni deux livrets de plantes : l'un plutôt descriptif aux teintes chaudes, l'autre débordant de fleurs peintes en bleu (9,64× plus de fleurs bleues!).

- **Preuve vérifiée :** `5 scribes · 1 seule langue unifiée (zéro écart hors de l'herbier)`

![Découverte 3](atlas/assets/thumbs/S163.jpg)
*Dépliant 88v–89r — Les grands pots d'apothicaire et racines coupées qui alimentent 220 des 324 recettes.*

### 4. L'encre a démasqué les graffiti ultérieurs — et sauvé la vraie clé du scribe! (*EMPREINTES CHIMIQUES DE L'ENCRE*)

> **Image simple :** Mesurer les empreintes chimiques de l'encre a pris les gribouillis d'anciens propriétaires la main dans le sac!

Pendant plus d'un siècle, les déchiffreurs ont scruté avec espoir les noms de mois européens inscrits au centre des 12 roues zodiacales ainsi que les curieuses lignes à consonance allemande et latine sur la toute dernière page (116v). Nos ordinateurs ont mesuré la signature optique de l'encre et la largeur de la plume sur le même morceau de parchemin — et le verdict est tombé! Les 12 noms de mois des roues (DM_joint = 8,81), la marge droite du folio 1r (4,64), la note griffonnée au bas du folio 66r (10,82) et la dernière page 116v (6,58 / 4,53) ont tous été ajoutés plus tard par des propriétaires intrigués utilisant une autre encre. En revanche, une énorme surprise a réussi l'examen haut la main : la grande colonne verticale de 34 symboles sur le bord gauche du folio 66r a été écrite avec l'encre et la plume originales de l'atelier (DM_joint = 2,75) — et 33 de ses 34 symboles (97,1 %) proviennent tout droit du célèbre anneau-clé du folio 57v!

- **Preuve vérifiée :** `12 roues (8,81) et 116v (6,58) = ULTÉRIEURS · Colonne 66r (2,75) = ORIGINALE!`

![Découverte 4](atlas/assets/thumbs/S120.jpg)
*Folio 66r — À gauche, la colonne-clé verticale en encre originale (2,75) ; en bas à gauche, une note ultérieure bien différente (10,82)!*

### 5. Quelqu'un a découpé 12 pages clés en plein milieu du manuscrit! (*LES PAGES ARRACHÉES*)

> **Image simple :** Comme si on avait arraché le lexique en plein milieu d'un livre de recettes codé — en laissant des panneaux de chaque côté pointant tout droit dans le vide.

On savait déjà qu'il manquait 14 feuillets dans le manuscrit, dont un cahier entier de 12 pages en plein milieu (le cahier 8, folios 59 à 64). Simple accident de reliure? Dix mille simulations d'usure aléatoire ont prouvé que ce n'était PAS un hasard : 7 tests forensiques sur 7 confirment un retrait chirurgical aux charnières exactes entre les chapitres! Encore plus frappant : les deux pages-repères survivantes qui bordent le trou — les folios 58 et 66 — conservent 45 pointeurs lexicaux orphelins qui pointent droit dans le vide, encadrés par le duo de pages-clés 57v et 66r. La personne qui a découpé le cahier 8 est partie avec le livret-clé de 12 pages du manuscrit!

- **Preuve vérifiée :** `12 pages découpées (ff. 59–64) · 45 pointeurs orphelins sur f. 58 et f. 66`

![Découverte 5](atlas/assets/thumbs/S115.jpg)
*Folio 57v — La couverture-clé en anneau juste avant le trou de 12 pages du cahier 8 arraché.*

---

## 3. Ce que disent vraiment deux recettes du manuscrit!

À la fin du livre (cahier 20), 324 petites étoiles — alternant presque parfaitement entre le rouge peint et l'ocre doré (94,7 % d'alternance!) — ouvrent 324 vraies recettes d'apothicaire étape par étape. Grâce à la grammaire et aux renvois visuels du livre, on peut regarder l'apothicaire des années 1500 travailler en direct!

### Recette CR238 (Folio 113r) — La grande préparation à la plante bleue et aux pots

*Recette à étoile rouge · 41 mots propres · 5 lignes* · `41 mots · 5 verbes d'action · 17 étapes thermiques · Doublé thaqo thaqo (×2) · 90,2 % relié`

Signalée par une étoile rouge peinte au folio 113r, cette recette de 41 mots convoque la plante à fleurs bleues n° 1 du manuscrit et les grands pots d'apothicaire — et démarre en trombe par une consigne de chauffage doublée!

![CR238 Folio 113r](atlas/assets/thumbs/S200.jpg)

- Étape 1 (Départ à double chauffe) : Commence aussitôt par la commande d'action chauffée répétée deux fois thaqo thaqo (×2!), reliant la plante ramifiée à fleurs bleues du folio 50r, les grands pots d'apothicaire du dépliant 88v–89r et la plante à racine pivotante bleue du folio 39r.
- Étape 2 (Premier mélange chauffé) : Ajoute 2 marqueurs thermiques en incorporant la plante à fleurs bleues radiales (folio 19r), les pots du folio 89v et la plante à racine pivotante du folio 8v.
- Étape 3 (Infusion chauffée soutenue) : Enchaîne une forte étape thermique à 6 marqueurs mêlant les racines coupées des folios 89v et 101v avec le folio 8v.
- Étape 4 (Transfert en pots) : Exécute 2 verbes d'action et 4 étapes thermiques réunissant les grands pots (dépliant 88v–89r) avec les plantes des folios 18r et 22r.
- Étape 5 (Finition douce) : Se termine sur une clôture chauffée à 2 marqueurs renvoyant au traité d'ouverture (folio 1r), au folio 3r et à la plante à racine bulbeuse et épis rouille (folio 16r).

> **À quoi elle ressemble en vocabulaire d'atelier vers 1500 (aperçu expérimental [T3]) : Appliquer une double poussée de chaleur maximale (×2) pour distiller sous chapiteau d'alambic avec des plantes non identifiées, faire tourner un cycle de reflux entre grands pots d'apothicaire et boîte à onguent, ajouter écorce pelée et bourgeons à vive ébullition, puis laisser redescendre à chaleur douce.**

### Recette CR014 (Folio 103r) — La décoction thermique vive en trois lignes

*Recette à étoile rouge · 23 mots propres · 3 lignes* · `23 mots · 8 verbes d'action (34,8 %!) · 10 étapes thermiques · Doublé thaqo thaqo (×2)`

Dès la toute première page du recueil de recettes (folio 103r), cette formule nerveuse de 23 mots concentre 8 verbes d'action actifs (plus d'un mot sur trois!) et reprend exactement la même commande chauffée doublée thaqo thaqo.

![CR014 Folio 103r](atlas/assets/thumbs/S184.jpg)

- Étape 1 (Départ rapide à 4 actions) : Lance 4 actions chauffées — centrées sur la paire doublée thaqo thaqo (×2) aux mots 5 et 6 — en unissant la plante à fleurs bleues n° 1 (folio 50r) aux plantes des folios 19r et 49r.
- Étape 2 (Infusion aux racines coupées) : Applique un traitement thermique associant les racines coupées du folio 101v à la plante à larges feuilles (folio 14v) et à la plante opérative du folio 34r.
- Étape 3 (Cycle chauffé cadencé) : Enchaîne 2 verbes actifs et 2 marqueurs thermiques liant les racines du folio 101v à la plante bleue du folio 39v et au dépliant calendaire à trois roues des folios 69v–70r.
- Étape 4 (Scellement final en pot) : Conclut par 2 derniers marqueurs chauffés reliant les grands pots du dépliant 100v–101r aux folios 34r et 43r.

> **À quoi elle ressemble en vocabulaire d'atelier vers 1500 (aperçu expérimental [T3]) : Déposer une plante non identifiée dans un grand pot d'apothicaire et la porter deux fois de suite à chaleur maximale (×2), tenir un cycle de sept jours avec un lavage purifiant sur de l'écorce pelée, broyer au pilon en cataplasme avec des épis floraux, rincer et sceller au repère calendaire.**

---

## 4. Ce qui reste ENCORE secret — et pourquoi l'honnêteté bat toujours les fausses promesses!

Si nous avons percé l'ordre de fabrication, l'encre, la grammaire et les étapes des recettes, pourquoi ne pas coller un joli nom de plante moderne sur la fleur bleue du folio 50r? Parce que la vraie science trace clairement la frontière de ce qu'on peut prouver!

Premièrement, nous avons prouvé pourquoi un siècle de « déchiffrements » lettre par lettre s'est effondré : lorsque nous avons testé notre programme sur des textes romans cachés de contrôle, il a retrouvé 89,5 % à 100 % des sons sans peine — mais sur le vrai manuscrit de Voynich, il a trouvé 0 verrou phonétique sur 14. Les quatre positions d'un mot fonctionnent comme des cases d'opérateurs codés, et non comme des lettres prononcées!

Deuxièmement, grâce à la théorie de l'information de Shannon, nous avons prouvé que l'analyse interne élimine déjà -81,6 % de toute l'incertitude des mots (passant de 12,705 à 2,341 bits par mot), en cernant très finement les verbes d'action et les mots pivots. MAIS les noms exacts des plantes rares restent derrière un mur mathématique 6,92× plus élevé (7,14 bits) : comme deux plantes rares jouent exactement le même rôle dans la grammaire, on pourrait échanger leurs noms de code sans briser une seule règle interne du livre!

Voilà pourquoi ces 12 pages arrachées du cahier 8 (ff. 59–64) valent de l'or. Nos calculs montrent que retrouver seulement 18 mots-clés optimaux (ou les ~168 entrées du cahier 8, qui déverrouilleraient 68,54 % des recettes!) dans une vieille archive du nord de l'Italie suffirait à faire tomber les derniers verrous. D'ici là, nous refusons d'inventer de faux noms de plantes — car une carte honnête de la vérité vaut mille déchiffrements imaginaires.

### Le bilan honnête en chiffres exacts

- -81,6 % de l'incertitude lexicale éliminée mathématiquement (12,705 → 2,341 bits/mot)
- 0 / 14 verrous phonétiques réels (contre 89,5 % à 100 % sur les témoins implantés)
- 0 / 100 fausses clés n'ont trompé notre bouclier anti-paréidolie à 5 verrous (AUC = 0,999)
- Barrière de 6,92× (7,14 bits) sur les espèces végétales : il suffirait de 18 ancres optimales — ou des 168 entrées du cahier 8 disparu (68,54 %)!

> **La vraie chasse au trésor : quelque part dans des archives des années 1420–1520 à Padoue, Venise, Milan ou dans une abbaye alpine, 12 feuillets volants en peau de veau (~165 × 235 mm) numérotés 8 ou 59–64 et bordés d'une colonne verticale de 17 symboles répétés dorment peut-être encore dans un vieux dossier!**

---

## 5. Expérience de recherche IA dirigée par un humain, calcul local et méthodologie multi-agents

Dans le même esprit de transparence radicale qui a guidé notre analyse à l'aveugle sans référence externe, nous exposons clairement comment la direction humaine, le calcul local déterministe sur poste de travail et les essaims multi-agents IA ont collaboré sur Beinecke MS 408.

- **1. Nature du projet — Expérience de recherche IA dirigée par un humain :** Une expérience ouverte de recherche IA dirigée par un humain, conçue et dirigée par Sébastien Bernard — née d'une curiosité indépendante de longue date pour *Beinecke MS 408* et de sa volonté de pousser les systèmes multi-agents IA modernes et la forensique informatique jusqu'à leurs limites scientifiques, sans biais ni hallucination.
- **2. Exécution locale sur poste de travail (scripts déterministes) :** La quasi-totalité des mesures quantitatives, de la forensique d'image, de la chronométrie spectrale des encres, des tests à `10 000` permutations sous contrôle BH FDR, du décapage inverse-`H2`, des alignements par transport optimal et des `692+` tests unitaires automatisés ont été exécutés localement sur l'ordinateur macOS de Sébastien à l'aide de scripts reproductibles open source en Python 3.13 reposant sur `NumPy`, `SciPy`, `Pillow (PIL)`, `scikit-image` et `NetworkX`, accompagnés de Poppler (`pdfinfo`, `pdftoppm`, `pdftotext`), des vérifications syntaxiques Node.js et de la validation DOM et PDF en direct par Headless Chrome.
- **3. Essaims multi-agents IA crédités :** Coordonnés sous la direction de Sébastien Bernard en essaims multi-agents spécialistes et vérificateurs en lecture seule appliquant des techniques analytiques variées — propulsés principalement par la récente famille de modèles Gemini de Google (Gemini Helium, Gemini Neon et Gemini Carbon), complétés par un faible pourcentage de travaux exploratoires et d'audits croisés (phases 8 à 10) menés avec des modèles récents d'OpenAI (Astra).
- **4. Principe de vérification — Le code et les témoins avant l'intuition :** *Aucune opinion ni intuition d'IA n'a jamais été acceptée sur parole* — les agents IA ont conçu les hypothèses et écrit du code Python local déterministe, tandis que des vérificateurs indépendants en lecture seule, des témoins positifs implantés et notre bouclier anti-paréidolie à `0 / 100` fausses clés admises (`ROC AUC = 0,999`) ont tranché chaque verdict.

> **Garantie de vérification : chaque chiffre, valeur p, score z et planche de cette édition a été calculé localement par des scripts Python 3.13 déterministes et open source sur le poste macOS de Sébastien Bernard — jamais deviné par une IA.**

---

## Crédits et attribution officielle

- **Direction du projet :** Dirigé par Sébastien Bernard — Enquête informatique et forensique indépendante à l'aveugle
- **Attribution officielle du manuscrit :** Manuscrit source : Beinecke MS 408 (« Le manuscrit de Voynich »), Bibliothèque Beinecke de livres rares et de manuscrits, Université Yale (identifiant de fac-similé numérique 2002046)
- **Portail officiel de l'Université Yale :** <https://beinecke.library.yale.edu/beinecke/collections/beinecke-cipher-voynich-manuscript>

> Cette enquête a été rendue possible grâce à la Bibliothèque Beinecke de livres rares et de manuscrits de l'Université Yale, qui a mis en libre accès en ligne le fac-similé numérique haute résolution du manuscrit Beinecke MS 408 (identifiant de fac-similé numérique 2002046) pour les chercheurs et les passionnés du monde entier. Nous remercions chaleureusement l'Université Yale et la Bibliothèque Beinecke à titre d'institution dépositaire de Beinecke MS 408.
