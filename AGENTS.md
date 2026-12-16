# AGENTS.md: rules for every agent working in this repository

**This repository is PUBLIC** (github.com/rigplane/rig-iq). Everything you commit here, including commit
messages, branch names, PR texts and review comments, is visible to the whole world and stays in the
git history forever. Read this file completely before your first change.

Owner: Sergey Morozik, KN4KYD (MSMSoft Technologies Consulting Inc.). Hardware is CERN-OHL-S-2.0
(`LICENSE`), firmware is MIT (`firmware/LICENSE`).

## 1. Two repositories, one project

| Repository | Visibility | Local path (MacBook Pro and Mac Mini) | What it is for |
|---|---|---|---|
| `rigplane/rig-iq` (this one) | **public** | `~/Projects/rig-iq` | the open-hardware product: everything an engineer needs to understand, build, test and improve rig-iq |
| `rigplane/rig-iq-biz` | **private** | `~/Projects/rig-iq-biz` | money, people, contracts and third-party material: everything that must not be published |
| `rigplane/rig-iq-archive` | private, read-only | (none) | the old history before the split on 2026-12-16. **Never push there, never copy from it into this repo.** |

Clone the sibling next to this one if it is missing: `gh repo clone rigplane/rig-iq-biz ~/Projects/rig-iq-biz`.

## 2. What goes where (decide before you write a file)

**Here (public):**
* schematics, layouts, footprints, generators and scripts (`kicad/`), Gerbers, BOMs and placement
  files with manufacturer part numbers and LCSC numbers;
* component unit prices and BOM cost estimates used for engineering choices ("this ADC costs $X more");
* simulations (`sim/`), measurements (`docs/measurements/`), bench procedures, test results, photos of
  our own boards;
* firmware (`firmware/`), protocols and specs (`docs/spec/`), host-side tools (`tools/`);
* design notes, plans and decisions (`docs/rev07-dual-band-plan.md` etc.), reviews (`docs/reviews/`);
* enclosure and mechanics (`mechanical/`);
* public texts for the website and announcements (`docs/public/`);
* our own drawings of competitor products' *public* specs (names, published specs, public prices).

**In `rig-iq-biz` (private), never here:**
* retail prices, price ladders, margins, unit economics, sales forecasts, cash flow, business plans,
  investor or bank material;
* order packages with costs and quantities, supplier quotes, invoices, payments;
* contracts, NDAs, IP assignment, company and legal documents;
* anything about real people other than public credits: survey answers, e-mails, customer and
  beta-tester lists, addresses, call signs from private messages;
* third-party copyrighted material: manufacturer datasheets and application notes (PDF), manuals,
  competitor schematics or teardown documents, paid reports;
* anything the owner called confidential or "not for publication";
* unreleased plans the owner explicitly asked to keep private.

**Nowhere (neither repository):** passwords, API keys, tokens, private keys, `.env` files, session
cookies. Use the owner's password manager or the machine keychain.

**If you are not sure, put it in `rig-iq-biz` and say so in your report.** Moving a file from private
to public later is easy; un-publishing is impossible.

## 3. How the two repositories refer to each other

* This repo may name `rig-iq-biz` as a place ("pricing: see the private repository rig-iq-biz") but must
  **not** link to, quote or summarise its files, numbers or file names.
* `rig-iq-biz` may link to this repo freely (paths, commits, PRs).
* Datasheets: KiCad symbols and docs here reference local paths like `reference/rev07/PE4239_spdt.pdf`.
  These PDFs are a **local cache, git-ignored**: run `python3 reference/fetch_datasheets.py` to download
  them. The archived copies live in `rig-iq-biz/datasheets/`. Never `git add -f` a PDF from `reference/`.
* Only PDFs we generate ourselves (`kicad/*/output/*.pdf`, our reports) may be committed here.

## 4. Before every commit and push (mandatory)

1. `git status` and `git diff --cached --stat`: look at every file name.
2. Run `tools/public-guard.sh` (checks the staged files for forbidden paths and words). It must print
   `public-guard: OK`. Install it once as a pre-commit hook: `git config core.hooksPath .githooks`.
3. Commit messages and PR descriptions follow the same rules as files: no prices, margins, people,
   quotes from private material.
4. The same guard runs in GitHub Actions (`.github/workflows/public-guard.yml`) on every push and PR.
   A red guard means: remove the content, rewrite the commit (do not just add a "fix" commit on top,
   the history is public), and tell the owner.
5. If something private was already pushed: stop, do not try to hide it with more commits, tell the
   owner immediately (history must be rewritten and caches purged).

## 5. Working conventions

* Language: code, comments, docs, commit messages and PRs in **English**. Talk to the owner in Russian.
* Commit trailers and PR attribution as the coordinator's instructions say.
* Branches and PRs: work on a branch, open a PR. **Only the coordinator merges** (sub-agents never merge;
  Sergey does not merge either).
* Units with a space (100 W, 1.8–54 MHz); keep "rig-iq" lowercase in prose.
* Every number in a design doc carries its source: [DS] datasheet, [SIM] simulation, [MEAS] measured,
  [EST] estimate, [PUB] published elsewhere.
* Plan decisions are recorded in `docs/rev07-dual-band-plan.md` (L1, L2, ...), with date and who decided.
* Bench safety: never connect an SDR to an unpowered rig-iq unless the procedure says it is protected.
* **No uncommitted work is ever left behind.** Commit and push your changes before you stop, also when the
  task is unfinished (use a branch and a commit message starting with "WIP:"). A working tree must be
  clean at the end of every session (`git status` shows nothing to commit).
* Do not change files outside the scope of your task.

## 6. Map of this repository

| Path | Content |
|---|---|
| `docs/` | architecture, plan, specs (`spec/`), reviews (`reviews/`), measurements, public texts (`public/`) |
| `kicad/` | KiCad projects (`rig-iq` = rev 0.6, `rig-iq-rev07` = main board, `rig-iq-lite` = receiver daughterboard) and generators (`tools/`) |
| `sim/` | ngspice / openEMS / Python simulations |
| `firmware/` | CH32 firmware (MIT) |
| `mechanical/` | enclosure |
| `reference/` | datasheet index and fetch script (PDFs are a local cache, see section 3) |
| `tools/` | bench scripts (e.g. `tools/pico/si5351_test.py`) and `public-guard.sh` |
