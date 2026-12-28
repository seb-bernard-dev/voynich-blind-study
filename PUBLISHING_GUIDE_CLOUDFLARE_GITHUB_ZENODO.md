# Publishing Guide: GitHub, Zenodo DOI & Cloudflare Pages

**Prepared for:** Sébastien Bernard  
**Project:** *Unmasking the Voynich Manuscript (Beinecke MS 408)* — Bilingual Public Edition (`EN` & `FR-CA`)  
**Release Version:** `1.0.0` · **Date:** `2026-12-28`

Everything in this repository is already **100% locally verified, self-audited, and ready for automated 1-command publication**. No files have been pushed to GitHub or deployed live yet — you stay completely in control of when and where you publish!

For ready-to-publish media notes, `Show HN`, `Voynich.ninja`, Reddit (`r/voynich`, `r/MachineLearning`, `r/Quebec`), LinkedIn / X / Bluesky launch threads (`EN` & `FR-CA`), and the launch-day posting checklist, see **[`LAUNCH_KIT_PRESS_AND_COMMUNITY_EN_FR.md`](LAUNCH_KIT_PRESS_AND_COMMUNITY_EN_FR.md)**.

---

## Turnkey Automated Publishing Engine (`./scripts/publish_all.sh`)

Instead of running manual git, GitHub CLI, and Wrangler steps by hand, use the deterministic stdlib-only publishing engine **`./scripts/publish_all.sh`** (wrapping [`scripts/publish_release_v22.py`](scripts/publish_release_v22.py)):

```bash
# 0. SAFE LOCAL DRY-RUN (DEFAULT — zero remote pushes, zero live deploys!):
#    Verifies V18/V20/V21 SHA-256 + unit tests, stages a spotless single-commit
#    GitHub export in publish_kit/github_export/ (< 35 MiB, 0 forbidden files),
#    rebuilds & audits publish_kit/cloudflare_pages/ (< 25 MiB), and checks gh/npx auth.
./scripts/publish_all.sh --dry-run

# 1. STAGE A — Build & audit spotless GitHub export, create/push public GitHub repo,
#    and deploy live to Cloudflare Pages ($0 static unlimited) + HTTP 200 smoke checks
#    (then prints the single browser URL needed before Stage B: Zenodo GitHub toggle):
./scripts/publish_all.sh --stage-a

# 2. STAGE B — After flipping Zenodo GitHub toggle ON for voynich-blind-study:
#    Cuts GitHub Release v1.0.0 uploading MANUSCRIPT_MONOGRAPH.pdf (74 MiB),
#    VOYNICH_BILINGUAL_SHARE_PACK_V20.zip (78 MiB), all 4 bilingual PDFs,
#    FINAL_RESEARCH_PAPER_V18.pdf & PUBLIC_RELEASE_SHA256_V21.txt, then rebuilds
#    Cloudflare Pages with --releases-base-url for $0 viral-proof PDF offloading!
./scripts/publish_all.sh --stage-b

# 3. STAMP LIVE ZENODO DOI — Once Zenodo mints 10.5281/zenodo.<ID> (~1–2 min):
#    Validates DOI format, stamps README.md, CITATION.cff, and monograph-download.html,
#    pushes main, and redeploys Cloudflare Pages!
./scripts/publish_all.sh --set-doi 10.5281/zenodo.XXXXXXX
```

*(The manual step-by-step reference below remains documented for full transparency and custom workflows.)*

---

## 0. What Zenodo Is & Why It's Perfect Here

**[Zenodo](https://zenodo.org)** is a free, permanent, open-science archival repository operated by **CERN** (the European Organization for Nuclear Research) in Geneva and funded by the European Commission / OpenAIRE.

Why Zenodo is the ideal permanent home for this investigation:
- **Permanent Citable DOI (`10.5281/zenodo.xxxxxxx`):** Gives your research a real, immutable academic Digital Object Identifier that never rots and is automatically indexed by **Google Scholar**, **DataCite**, and **OpenAIRE**.
- **50 GB Free per Deposit:** Easily hosts your full 57-page blind monograph (`MANUSCRIPT_MONOGRAPH.pdf`, `73.94 MiB`) and your self-contained offline bilingual share pack (`VOYNICH_BILINGUAL_SHARE_PACK_V20.zip`, `78.33 MiB`), both of which exceed Cloudflare Pages' `25 MiB` per-file static limit and GitHub's `50 MB` soft git warning.
- **Automatic GitHub Release Webhook:** Once connected once, every time you click **"Publish Release"** on GitHub (`v1.0.0`, `v1.1.0`, etc.), Zenodo automatically snapshots the repo, reads your pre-configured [`.zenodo.json`](.zenodo.json) metadata, and mints a permanent DOI!
- **Respects Yale Beinecke Library:** Neither GitHub, Zenodo, nor Cloudflare Pages re-hosts Yale's raw `2002046.pdf` (`118 MB`). Instead, `.zenodo.json` links formally to Yale's official Beinecke portal with `relation: "isSupplementTo"`.

---

## Step 1 — Publish a Clean GitHub Repository

Before pushing, confirm that `.gitignore` cleanly blocks `2002046.pdf`, `data/scans/`, `*.zip`, `MANUSCRIPT_MONOGRAPH.pdf`, and generated `publish_kit/cloudflare_pages/` artifacts!

### 1.1 Pre-Flight Verification (Local)
```bash
cd /Users/sebastienbernard/manuscrpipt

# Confirm all 692+ automated tests pass & cryptographic hashes are 100% OK
python3 -m unittest discover -s tests -v
shasum -a 256 -c RELEASE_SHA256_V18.txt
shasum -a 256 -c PUBLIC_RELEASE_SHA256_V20.txt
shasum -a 256 -c PUBLIC_RELEASE_SHA256_V21.txt

# Confirm raw Yale PDF & large archives are strictly ignored by .gitignore
git check-ignore --no-index -v 2002046.pdf data/scans/S001.jpg MANUSCRIPT_MONOGRAPH.pdf VOYNICH_BILINGUAL_SHARE_PACK_V20.zip publish_kit/cloudflare_pages/index.html
```

> **Clean Public Git History (Recommended):** Because earlier local workspace commits may have tracked large files, either initialize a fresh public repository in a clean export directory (`git init -b main && git add . && git commit -m "Initial public release v1.0.0"`) **or** create a spotless orphan branch right here (keeps all workspace files untouched):
> ```bash
> # Option A — Fresh clean public history on orphan branch `main-public` (keeps workspace files untouched)
> git checkout --orphan main-public
> git rm -rf --cached .
> git add .
> git status --short   # Verify ZERO 2002046.pdf, ZERO *.zip, ZERO MANUSCRIPT_MONOGRAPH.pdf!
> git commit -m "Release v1.0.0: Unmasking the Voynich Manuscript (Beinecke MS 408) — Bilingual Open-Science Edition"
> ```

### 1.2 Create the GitHub Repository & Push
Using the GitHub CLI (`gh`) — or create an empty public repo named `voynich-blind-study` on <https://github.com/new> and push:

```bash
# If using GitHub CLI:
gh repo create voynich-blind-study --public --source=. --remote=origin --push

# Or manually with git:
git remote add origin https://github.com/<YOUR-GITHUB-USERNAME>/voynich-blind-study.git
git branch -M main
git push -u origin main
```

### 1.3 Create GitHub Release `v1.0.0` (Attach the 74 MB Monograph & Offline Bilingual Pack!)
GitHub Releases allows free binary assets up to `2 GB` per file — ideal for the two files excluded from Git history:
- `MANUSCRIPT_MONOGRAPH.pdf` (`73.94 MiB` — 57-page, 18-chapter Chamber-1 Frozen Blind Monograph)
- `VOYNICH_BILINGUAL_SHARE_PACK_V20.zip` (`78.33 MiB` — complete 100% offline bilingual portal + all 4 public PDFs + blind paper)

```bash
gh release create v1.0.0   MANUSCRIPT_MONOGRAPH.pdf   VOYNICH_BILINGUAL_SHARE_PACK_V20.zip   VOYNICH_QUICK_STORY_EN.pdf   VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf   VOYNICH_FINAL_HUMAN_REPORT.pdf   VOYNICH_RAPPORT_FINAL_FR_CA.pdf   FINAL_RESEARCH_PAPER_V18.pdf   PUBLIC_RELEASE_SHA256_V21.txt   --title "v1.0.0 — Unmasking the Voynich Manuscript (Beinecke MS 408) Bilingual Public Edition"   --notes "18-Phase Independent Blind Computational & Forensic Investigation directed by Sébastien Bernard. Includes 638/638 permanently frozen Chamber-1 blind tests (692+ total), English & Canadian French illustrated PDFs, 57-page archival blind monograph, and 100% offline bilingual share pack. Source facsimile: Beinecke MS 408 (ID 2002046), Beinecke Rare Book and Manuscript Library, Yale University."
```

*(You can also create Release `v1.0.0` in the GitHub web UI under **Releases -> Draft a new release** and drag-and-drop those files into the asset box.)*

---

## Step 2 — Mint Your Permanent Zenodo DOI

You have two effortless ways to mint your CERN-hosted Zenodo DOI (`10.5281/zenodo.xxxxxxx`):

### Option A — Automatic GitHub-to-Zenodo Webhook (Recommended!)
1. Sign in to **[zenodo.org](https://zenodo.org)** using **"Log in with GitHub"**.
2. Click your profile menu -> **GitHub** (<https://zenodo.org/account/settings/github/>).
3. Flip the toggle **ON** next to your `voynich-blind-study` repository.
4. Now publish Release `v1.0.0` on GitHub (Step 1.3 above).
5. Within 1–2 minutes, Zenodo automatically ingests your repository **plus [`.zenodo.json`](.zenodo.json)** (pre-filled with your exact English + French-Canadian description, author credit, CC BY 4.0 license, keywords, and Yale Beinecke MS 408 `isSupplementTo` link!) and mints your permanent DOI!
6. Optional: click **Edit** on the Zenodo record to attach `MANUSCRIPT_MONOGRAPH.pdf` (`73.94 MiB`) and `VOYNICH_BILINGUAL_SHARE_PACK_V20.zip` (`78.33 MiB`) directly onto the DOI landing page so anyone clicking your DOI can download the 57-page monograph immediately.

### Option B — Direct 3-Minute Zenodo Web Upload (No GitHub Hook Needed)
1. Go to **[zenodo.org/uploads/new](https://zenodo.org/uploads/new)**.
2. Drag-and-drop:
   - `VOYNICH_QUICK_STORY_EN.pdf` (`6.19 MiB`)
   - `VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf` (`6.25 MiB`)
   - `VOYNICH_FINAL_HUMAN_REPORT.pdf` (`21.14 MiB`)
   - `VOYNICH_RAPPORT_FINAL_FR_CA.pdf` (`21.07 MiB`)
   - `FINAL_RESEARCH_PAPER_V18.pdf` (`11.57 MiB`)
   - `MANUSCRIPT_MONOGRAPH.pdf` (`73.94 MiB`)
   - `VOYNICH_BILINGUAL_SHARE_PACK_V20.zip` (`78.33 MiB`)
   - `RELEASE_SHA256_V18.txt`, `PUBLIC_RELEASE_SHA256_V20.txt`, `PUBLIC_RELEASE_SHA256_V21.txt`
3. Copy the title, creator (`Bernard, Sébastien`), description, keywords, license (`CC BY 4.0`), and Yale `related_identifiers` directly from [`.zenodo.json`](.zenodo.json).
4. Click **Publish** to receive your permanent `10.5281/zenodo.xxxxxxx` DOI!
5. *(Pro touch)* Paste the minted DOI badge into `README.md`, `CITATION.cff` (`doi: 10.5281/zenodo.xxxxxxx`), and the Zenodo link in `publish_kit/cloudflare_pages/monograph-download.html`!

---

## Step 3 — Deploy Live Bilingual Site to Cloudflare Pages

Your complete turnkey static website is pre-built and audited inside **`publish_kit/cloudflare_pages/`**:
- Every single file is strictly **`< 25 MiB`** (largest file: `VOYNICH_FINAL_HUMAN_REPORT.pdf` at `21.14 MiB`).
- Includes custom `1200x630` Open Graph preview card (`og-preview.jpg`) so sharing links on iMessage, WhatsApp, LinkedIn, Reddit, or Substack shows crisp *Beinecke MS 408* folio artwork!
- Includes clean `_redirects` shortcuts, `_headers` security/cache rules, `robots.txt`, and `monograph-download.html` (zero 404s!).
- Configured via [`wrangler.jsonc`](wrangler.jsonc) (`name: "voynich-blind-study"`).

### Option A — Instant 1-Command CLI Deploy (`wrangler`)
```bash
# (Optional) Rebuild the static bundle fresh first
python3 -B src/build_publish_kit_v21.py

# Log in to Cloudflare once (opens browser)
npx wrangler login

# Deploy live in ONE command!
npx wrangler pages deploy publish_kit/cloudflare_pages --project-name voynich-blind-study
```

Cloudflare immediately gives you a fast global HTTPS URL:
- **Main Bilingual Portal (English default):** `https://voynich-blind-study.pages.dev/`
- **Direct French-Canadian Link (shareable French-Canadian landing URL):** `https://voynich-blind-study.pages.dev/fr`
- **All Built-In Friendly Shortcut URLs (`_redirects`):**
  - `/fr` -> Interactive Bilingual Portal directly in **Français (CA)** (`public_edition/index.html#lang=fr`)
  - `/en` -> Interactive Bilingual Portal in **English**
  - `/story` -> 5-Minute Illustrated Quick Story (`VOYNICH_QUICK_STORY_EN.pdf`)
  - `/histoire` -> Histoire illustrée en 5 minutes (`VOYNICH_HISTOIRE_RAPIDE_FR_CA.pdf`)
  - `/report` -> 27-Page English Flagship Illustrated Report (`VOYNICH_FINAL_HUMAN_REPORT.pdf`)
  - `/rapport` -> Rapport complet illustré de 27 pages (`VOYNICH_RAPPORT_FINAL_FR_CA.pdf`)
  - `/reader` -> 205-Page Interactive Open-Book Reader & Live Key-Tester (`atlas/translations.html`)
  - `/observatory` -> 30-Tab Frozen Blind Scientific Observatory (`atlas/index.html`)
  - `/paper` -> 15-Page Frozen Blind Technical Paper (`FINAL_RESEARCH_PAPER_V18.pdf`)
  - `/monograph` -> 57-Page Blind Monograph Archival Download Page (`monograph-download.html`)

### Option B — Cloudflare Dashboard (Drag-and-Drop or GitHub Auto-Deploy)
1. Open **[dash.cloudflare.com](https://dash.cloudflare.com)** -> **Workers & Pages** -> **Create** -> **Pages**.
2. **Direct Upload (zero build config):** Choose **Upload assets**, name the project `voynich-blind-study`, and drag-and-drop the entire `publish_kit/cloudflare_pages/` folder!
3. **Or Connect to GitHub:** Link your `voynich-blind-study` repo, set Build command to `python3 -B src/build_publish_kit_v21.py`, and Build output directory to `publish_kit/cloudflare_pages`.
4. **Optional Custom Domain:** In your Cloudflare Pages project -> **Custom domains** -> add e.g. `voynich.yourdomain.ca` (automatic HTTPS SSL certificate in ~60 seconds!).

---

## Step 4 — Ready-to-Send Polite Outreach Templates

Replace `[LIVE-SITE-URL]`, `[GITHUB-URL]`, and `[ZENODO-DOI-URL]` with your live links before sending.

### 4A. Respectful Scholarly Note to Yale University Beinecke Library Curators

> **To:** Beinecke Rare Book and Manuscript Library (`beinecke.library@yale.edu`)  
> **Subject:** Thank you for open access to Beinecke MS 408 — Independent Open-Science Computational Study  
>
> Dear Curators and Staff of the Beinecke Rare Book and Manuscript Library,
>
> I am writing simply to express my sincere gratitude to Yale University and the Beinecke Library for placing the high-resolution public-domain digital facsimile of **Beinecke MS 408** (Digital Facsimile ID `2002046`) in open online access for independent researchers worldwide.
>
> Inspired by a lifelong fascination with MS 408, I recently completed an 18-phase open-science computational and forensic investigation designed as a **Human-Directed AI Research Experiment**. To eliminate confirmation bias, Phases 1–18 ran inside a strict zero-reference blindfold firewall (zero prior Voynich transcriptions or literature), executing deterministic local Python 3.13 scripts (image stratigraphy, spectral-ink Mahalanobis forensics, 10,000-permutation FDR tests, information-theoretic modeling, and 638 frozen automated unit tests) with multi-agent AI swarms (Google Gemini and OpenAI) audited by read-only verifiers and planted positive controls.
>
> We have now released a bilingual (**English & Canadian French**) public edition and open archival deposit with prominent institutional attribution to Yale University and the Beinecke Library (and without redistributing Yale's raw master PDF):
> - Interactive Bilingual Edition: `[LIVE-SITE-URL]` (French: `[LIVE-SITE-URL]/fr`)
> - Permanent Archival Deposit (Zenodo DOI): `[ZENODO-DOI-URL]`
> - Open-Source Code & 692+ Verification Tests (GitHub): `[GITHUB-URL]`
>
> Our study stays strictly within verifiable boundaries — including reporting where internal statistical structure hits a mathematical identifiability barrier (`6.92×` botanical species automorphism) and leaving external lexical confirmation honestly open. Thank you again for preserving MS 408 and making rigorous independent inquiry possible.
>
> Warm regards,  
> **Sébastien Bernard**  
> Independent Researcher, Canada

---

### 4B. Scientific Post for Voynich.ninja / Malta Voynich Conference Community

> **Title:** *Two-Chamber Blind Computational & Forensic Study of Beinecke MS 408 (638 Frozen Blind Tests, Ink Chronometry, Equivocation Theorem & 0/100 Anti-Pareidolia CLI Harness)*
>
> Hi everyone,
>
> I'm sharing an open-science computational & forensic study of **Beinecke MS 408** (`205` surviving folios, `35,816` clean tokens, `324` starred recipes) structured around a **Two-Chamber Blindfold Firewall**:
> - **Chamber 1 (Phases 1–18, frozen, `638/638` unit tests):** Zero EVA, zero prior Voynich papers, zero external dictionaries — all analyses run locally in deterministic Python 3.13 (`NumPy`, `SciPy`, `Pillow`, `scikit-image`, `NetworkX`).
> - **Chamber 2 (Phases 19–21):** Post-hoc concordance against classical scholarship (Currier, Davis, Zandbergen, Reddy/Knight, Lindemann/Bowern, etc.), bilingual EN/FR-CA edition, and full disclosure of our Human-Directed AI Research Experiment workflow (local Python compute + Gemini/OpenAI specialist & read-only verifier swarms — zero AI claims accepted without deterministic code & planted controls).
>
> **Headline verifiable results (plus honest negative results!):**
> 1. **Currier A/B & Hands:** 5 workshop sub-hands (`W1–W5`, quire NMI `z = +20.88`), while residual cross-scribe excess JSD in Acts II/IV/V collapses to **`-0.00439` (`q = 0.882`)** once topic/section is controlled.
> 2. **Spectral-Ink & Nib Chronometry:** All `12/12` zodiac wheel month names are statistically foreign additions (`DM = 8.81` vs same-hand `p95 = 3.27`), whereas **`f.66r`'s left-column key** matches the original scribe's ink (`DM = 2.75`, `97.1%` overlap with `f.57v` ring tokens).
> 3. **Excised 12-Page Quire 8 (`ff.59–64`):** `7/7` FDR-significant hinge-excision tests (`78.6%` vs `8.9%` null, `z = +4.95`); Layer-1 peeling boosts stranded pointers on `f.58` & `f.66` to `z = +5.113`.
> 4. **Honest Phonetic Collapse (`0/14`):** Simple alphabetic/syllabic Romance/Latin MCMC attacks yield **`0/14` dual-gate locks** despite `89.5%` exact recovery on planted syllabic controls — pointing instead to a Two-Layer Compositional Encoder (`H2`, `RMS-z = 0.4742`, `12/12` invariants within `1σ`).
> 5. **Shannon Equivocation & Open CLI Harness:** Internal structure drops token uncertainty **`-81.6%`** (`12.705 -> 2.341 bits/type`) and reveals a **`6.92×` Botanical Species Automorphism Barrier** — proving why *Gate 5* (external archival key) remains honestly OPEN. You can test **any** candidate lexical key locally with zero pareidolia (`0/100` fake keys accepted, `ROC AUC = 0.999`):
>    ```bash
>    python3 src/reading_truth_harness_v16.py --test-key candidate.json
>    ```
>
> - Interactive Bilingual Portal & 205-Page Reader: `[LIVE-SITE-URL]` (`/reader` · `/observatory`)
> - 15-Page Blind Paper (`FINAL_RESEARCH_PAPER_V18.pdf`): `[LIVE-SITE-URL]/paper`
> - Code, 692+ Tests & Data: `[GITHUB-URL]` · Zenodo DOI: `[ZENODO-DOI-URL]`
>
> Constructive critique, replication runs, and counter-tests via the `--test-key` harness are warmly welcomed!

---

### 4C. Social Posts — LinkedIn / Substack / Reddit (`EN` & `FR-CA`)

#### English (`LinkedIn` / `Substack` / `r/voynich` / `r/compsci`)
> For years, the 600-year-old **Voynich Manuscript** (*Beinecke MS 408*, Yale University) has fascinated me. Over the past weeks, I turned that long-standing curiosity into a full **Human-Directed AI Research Experiment** — running an 18-phase blind computational & forensic investigation directly on my local Mac in open-source Python 3.13 (`NumPy`, `SciPy`, `Pillow`, `scikit-image`, `NetworkX`), coordinating multi-agent Google Gemini & OpenAI swarms under one strict rule: **no AI opinion is ever accepted on faith.**
>
> Every single test ran blind (no prior Voynich books or transcriptions) and had to survive deterministic Python verification, planted positive controls, and a `0 / 100` fake-key Anti-Pareidolia Harness (`692+` automated tests total).
>
> **What we proved — and what we honestly falsified:**
> - Not a hoax (`99.86%` posterior): matches a `~1450–1510` Northern Italian medico-astrological bathhouse & apothecary guild compendium (`97.22%` Jaccard).
> - Drawings came first, text flowed left-to-right, paint washes came last (`p = 3.92e-15`).
> - All 12 zodiac month names were added later in foreign ink (`DM = 8.81`), while `f.66r`'s left-column key is in the **original scribe's ink** (`DM = 2.75`) — sitting right beside the **surgically excised 12-page Quire 8** (`z = +4.95`).
> - Simple phonetic ciphers fail (`0/14` vs `89.5%` planted control); instead, a Two-Layer Compositional Script (`H2`) reproduces `12/12` statistical invariants (`RMS-z = 0.4742`) and cuts uncertainty by `-81.6%` — while proving mathematically why external archival key recovery (Gate 5) remains honestly **open**.
>
> Everything is open-source, reproducible, and available in both **English** and **Canadian French**:
> - Interactive Bilingual Portal (start with the 5-minute illustrated story!): `[LIVE-SITE-URL]`
> - Version française (CA): `[LIVE-SITE-URL]/fr`
> - GitHub & 692+ Tests: `[GITHUB-URL]` · Permanent Zenodo DOI: `[ZENODO-DOI-URL]`
>
> Huge thanks to Yale University's Beinecke Rare Book and Manuscript Library for making MS 408 open to the world!

#### Français canadien (`LinkedIn` / `Substack` / `r/Quebec`)
> Depuis des années, le **manuscrit de Voynich** (*Beinecke MS 408*, Université Yale) — vieux de 600 ans et réputé indéchiffrable — suscite ma curiosité. J'ai décidé de transformer cette curiosité en une véritable **expérience de recherche IA dirigée par un humain** : 18 phases d'enquête informatique et forensique menées **totalement à l'aveugle** sur mon ordinateur macOS en **Python 3.13** open source (`NumPy`, `SciPy`, `Pillow`, `scikit-image`, `NetworkX`), avec des essaims multi-agents Google Gemini et OpenAI soumis à une règle absolue : **aucune intuition d'IA n'est jamais acceptée sur parole.**
>
> Chaque résultat a été vérifié par du code local déterministe, des témoins positifs implantés et notre bouclier anti-paréidolie à `0 / 100` fausses clés admises (`692+` tests automatisés, dont `638` tests aveugles gelés).
>
> **Ce que l'enquête démontre — et ce qu'elle réfute honnêtement :**
> - Ce n'est pas un canular aléatoire : il s'agit d'un manuel médico-astrologique, balnéologique et apothicaire (`~1450–1510`, nord de l'Italie) composé en 5 actes cohérents.
> - Les 12 noms de mois des roues zodiacales ont été ajoutés plus tard avec une autre encre (`DM = 8,81`), tandis que la colonne clé du folio `f.66r` est bien de la **main et de l'encre d'origine** (`DM = 2,75`) — juste à côté du cahier-clé de 12 pages (**Quire 8**) retiré chirurgicalement!
> - Les déchiffrements phonétiques simples échouent (`0/14`) : le texte suit une écriture compositionnelle à deux couches (`H2`, `12/12` invariants statistiques reproduits) qui réduit l'incertitude de `-81,6 %` tout en prouvant mathématiquement pourquoi l'étape finale (clé externe d'archive) demeure honnêtement **ouverte**.
>
> L'édition complète est bilingue (**anglais** et **français canadien**) et gratuite — commencez par l'histoire illustrée en 5 minutes :
> - **Portail interactif en français (CA) :** `[LIVE-SITE-URL]/fr`
> - **Histoire illustrée en 5 minutes (PDF) :** `[LIVE-SITE-URL]/histoire`
> - **Code open source et 692+ tests (GitHub) :** `[GITHUB-URL]` · **DOI Zenodo :** `[ZENODO-DOI-URL]`
>
> Merci à la Bibliothèque Beinecke de l'Université Yale d'offrir MS 408 en libre accès au monde entier!

*(For the complete 7-part bilingual press note, `Show HN`, `Voynich.ninja`, Reddit `r/voynich` / `r/MachineLearning` / `r/Quebec`, LinkedIn / X / Bluesky threads paired with `og-preview.jpg`, and the exact Launch-Day Posting Checklist, open **[`LAUNCH_KIT_PRESS_AND_COMMUNITY_EN_FR.md`](LAUNCH_KIT_PRESS_AND_COMMUNITY_EN_FR.md)**.)*
