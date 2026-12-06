# Demure Nose Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** An open Agent Skill that takes any catalogue of finished perfumes/oils (with top/heart/base notes) and returns ranked blends with a ratio ladder to test, a heat mode, and a test log that teaches it the perfumer's taste.

**Architecture:** A `demure-nose/` skill folder: `SKILL.md` (workflow) + `references/` (notes atlas as JSON, family wheel, perfumery rules in Markdown) + `scripts/` (stdlib-only Python engine: load atlas and catalogue, score pairs, rank pairs/trios, build ratio ladders, read the test log). Private data (Demure's catalogue, test log) lives in a git-ignored `private/` folder and never ships.

**Tech Stack:** Python 3.10+ standard library only (json, argparse, itertools, difflib, pathlib); pytest for tests; Markdown; JSON.

**Spec:** Design doc "مهارة العطّار مع Claude: وثيقة التصميم" — https://claude.ai/artifact/E1vJ6JYeXdmZWA4RKLmGMR (approved 2026-12-06).

## Global Constraints

- Runtime: Python standard library only; no pip dependencies in `scripts/`.
- Skill name in frontmatter: `demure-nose`. Every rendered result ends with the exact line: `Demure Nose · by Demure Fragrance, Accra`
- Code licence Apache-2.0 with a `NOTICE` naming "Demure Fragrance (Obaida Albokaai), Accra, Ghana"; docs/atlas licence CC BY 4.0.
- Works on blends of finished perfumes/oils only. Never outputs raw aroma-chemical formulas, never reconstructs a named brand's formula, never makes medical/allergy claims. Mentions asking suppliers for IFRA certificates.
- Output is a ranked suggestion plus a ratio ladder; the nose decides. Wording never promises an exact smell.
- `private/` is in `.gitignore`; no catalogue, test log or Demure formula may enter the public repo.
- Data sources: atlas written by us from public knowledge; no scraping Fragrantica; no Leffingwell (CC BY-NC) data.

## Review Focus

1. Note names in another spelling/case, plural, or with extra words ("Bergamot ", "bergamote", "Madagascar vanilla") → normalised via aliases/fuzzy match; truly unknown notes are listed as "unknown", never crash. (Task 1)
2. A perfume with an empty tier (e.g. no top notes) → still scored; balance reflects the gap. (Task 3)
3. Duplicate perfumes or one-item catalogue → no blend of a perfume with itself; one item returns an empty ranking with a clear message. (Task 4)
4. Anchor name not found → error that lists the 3 closest catalogue names. (Task 4)
5. A 400-item catalogue asking for trios → finishes in under 10 s (trios built only by extending the top 50 pairs, not all 10.6 M combinations). (Task 4)

---

## File Structure

```
demure-nose/                      # the skill (public)
  SKILL.md
  references/notes-atlas.json     # canonical notes
  references/families.json        # Edwards wheel order
  references/accords.md  layering.md  heat-mode.md  safety.md  sources.md
  scripts/atlas.py                # load atlas, normalise note names
  scripts/catalog.py              # load + validate a catalogue
  scripts/score.py                # score a pair
  scripts/blend.py                # rank pairs/trios, ratio ladders, render, CLI
  scripts/testlog.py              # append + read test results, learned bonus
  assets/test-card.md
  examples/sample-catalog.json    # 12 generic, unbranded perfumes
tests/                            # pytest, not shipped inside the skill folder
private/                          # git-ignored: demure-catalog.json, testlog.jsonl
tools/extract_demure_catalog.py   # private helper, git-ignored output
README.md  LICENSE  LICENSE-docs  NOTICE  .gitignore
```

Data shapes (fixed here, used by every task):

- Atlas entry (`notes-atlas.json` is a list): `{"name": "bergamot", "aliases": ["bergamote"], "family": "citrus", "tier": "top", "volatility": 90, "tags": ["fresh","bright"], "pairs_with": ["neroli","vetiver"], "clashes_with": []}` — `tier` ∈ `top|heart|base`; `volatility` 1–100 (100 = fastest); `family` is a key of `families.json`.
- `families.json`: `{"wheel": ["fruity","floral","soft floral","floral amber","soft amber","amber","woody amber","woods","mossy woods","dry woods","aromatic","citrus","water","green"]}` (circular order, Edwards 2010).
- Catalogue (`list`): `{"id": "A12", "name": "Amber Night", "top": ["bergamot"], "heart": ["rose"], "base": ["amber","musk"]}`.
- Test log (`jsonl`), one record per line: `{"date": "2026-12-08", "ids": ["A12","B03"], "ratio": [7,3], "hours": 6, "temp_c": 33, "verdict": "liked"|"ok"|"rejected", "note": "..."}`.

### Task 1: Notes atlas + loader

**Files:**
- Create: `demure-nose/references/notes-atlas.json`, `demure-nose/references/families.json`, `demure-nose/scripts/atlas.py`
- Test: `tests/test_atlas.py`

**Interfaces:**
- Produces: `load_atlas(path: Path | None = None) -> dict[str, dict]` (keyed by canonical name; default path = the skill's `references/notes-atlas.json`), `load_wheel(path: Path | None = None) -> list[str]`, `normalize_note(raw: str, atlas: dict) -> str | None` (lowercase, strip, alias lookup, then `difflib.get_close_matches(cutoff=0.85)`; strips leading origin words like "madagascar", "bulgarian", "italian").

- [ ] **Step 1: Write failing tests**

```python
def test_atlas_entries_valid():
    atlas, wheel = load_atlas(), load_wheel()
    assert len(atlas) >= 150
    for n in atlas.values():
        assert n["tier"] in {"top", "heart", "base"}
        assert 1 <= n["volatility"] <= 100
        assert n["family"] in wheel

def test_normalize_variants():
    a = load_atlas()
    assert normalize_note("Bergamot ", a) == "bergamot"
    assert normalize_note("bergamote", a) == "bergamot"
    assert normalize_note("Madagascar Vanilla", a) == "vanilla"
    assert normalize_note("xyzzy", a) is None
```

- [ ] **Step 2: Run** `pytest tests/test_atlas.py -v` → FAIL (module missing).
- [ ] **Step 3: Write the atlas** — at least 150 notes covering citrus, aromatics, florals, fruits, gourmands, spices, woods, resins, musks, ambers, oud, leather, aquatic, green; `pairs_with`/`clashes_with` reference canonical names only. Include every note in the layering rules of the spec (rose↔patchouli, vanilla↔resins↔bergamot, herbs↔citrus pairs; herbal/green ↔ heavy sweet clashes).
- [ ] **Step 4: Implement `atlas.py`** per Interfaces.
- [ ] **Step 5: Run** `pytest tests/test_atlas.py -v` → PASS.
- [ ] **Step 6: Commit** `git commit -m "feat: notes atlas and normaliser"`

### Task 2: Catalogue loader

**Files:**
- Create: `demure-nose/scripts/catalog.py`, `demure-nose/examples/sample-catalog.json`
- Test: `tests/test_catalog.py`

**Interfaces:**
- Consumes: `load_atlas`, `normalize_note`.
- Produces: `load_catalog(path: Path, atlas: dict) -> tuple[list[dict], dict[str, list[str]]]` — returns perfumes with every note replaced by its canonical name (unknown notes dropped from the lists) and a report `{perfume_id: [unknown raw notes]}`. Duplicate ids raise `ValueError`. Missing tier keys become `[]`.

- [ ] **Step 1: Failing tests** — `test_sample_catalog_loads` (12 perfumes, empty report); `test_unknown_note_reported` (perfume with `"xyzzy"` → report `{"P1": ["xyzzy"]}`, perfume still loaded); `test_missing_tier_ok` (no `"top"` key → `top == []`); `test_duplicate_id_raises`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** + write `sample-catalog.json`: 12 invented, unbranded perfumes spanning ≥5 families.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat: catalogue loader with unknown-note report`

### Task 3: Pair scoring

**Files:**
- Create: `demure-nose/scripts/score.py`
- Test: `tests/test_score.py`

**Interfaces:**
- Consumes: atlas dict, wheel list, catalogue perfume dicts.
- Produces: `dominant_family(p: dict, atlas: dict) -> str` and `score_pair(a: dict, b: dict, atlas: dict, wheel: list[str], heat: bool = False, learned: float = 0.0) -> dict` returning `{"total": float, "bridge": float, "family": float, "balance": float, "clash": float, "learned": float, "reasons": list[str]}`.

Values fixed by this plan:
- `bridge = min(1, shared/3)`, `shared` = canonical notes in both perfumes (any tier) **plus** pairs listed in `pairs_with` between a note of `a` and a note of `b`, each counted once.
- `dominant_family` = family with highest weight over the perfume's notes, weights base 3, heart 2, top 1; ties → first in wheel order.
- `family = 1 - d / (len(wheel) / 2)`, `d` = circular distance between the two dominant families.
- `balance = tiers_covered / 3` over the union of both perfumes. Heat mode: `+0.1` if union has ≥ 3 base notes, `-0.1` if union top notes outnumber base notes; clamp 0–1.
- `clash = min(1, n/2)`, `n` = note pairs (one from each) listed in `clashes_with` either way.
- `total = round(clamp(0.35*bridge + 0.25*family + 0.25*balance - 0.15*clash + learned, 0, 1), 2)`.
- `reasons`: one short English line per non-zero component, e.g. `"Shared bridge: rose, patchouli"`.

- [ ] **Step 1: Failing tests**

```python
def test_classic_pair_beats_clash(atlas, wheel):
    rose_patch = score_pair(P(top=[], heart=["rose"], base=["musk"]),
                            P(top=[], heart=[], base=["patchouli","vetiver"]), atlas, wheel)
    herb_sweet = score_pair(P(top=["basil"], heart=["mint"], base=[]),
                            P(top=[], heart=["caramel"], base=["vanilla"]), atlas, wheel)
    assert rose_patch["total"] > herb_sweet["total"]
    assert herb_sweet["clash"] > 0

def test_empty_tier_scored(atlas, wheel):
    r = score_pair(P(top=[], heart=[], base=["oud"]), P(top=[], heart=[], base=["amber"]), atlas, wheel)
    assert r["balance"] == round(1/3, 2) or abs(r["balance"] - 1/3) < 0.01

def test_heat_mode_rewards_base(atlas, wheel):
    a, b = P(top=["lemon"], heart=[], base=["musk","amber"]), P(top=[], heart=["rose"], base=["oud"])
    assert score_pair(a, b, atlas, wheel, heat=True)["balance"] >= score_pair(a, b, atlas, wheel)["balance"]
```
(`P` is a test helper building a perfume dict.)
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS. **Step 5: Commit** `feat: pair scoring`

### Task 4: Ranking, ratio ladders, output, CLI

**Files:**
- Create: `demure-nose/scripts/blend.py`
- Test: `tests/test_blend.py`

**Interfaces:**
- Consumes: Tasks 1–3, `learned_bonus` from Task 5 (call with `{}` until Task 5 lands).
- Produces:
  - `rank_blends(catalog, atlas, wheel, anchor: str | None = None, size: int = 2, heat: bool = False, top: int = 5, learned: dict | None = None) -> list[dict]` — each `{"ids": [...], "names": [...], "score": dict, "ladder": list[list[int]]}`. Pairs: all unordered pairs (or anchor × others). Trios: extend each of the top 50 pairs with every third perfume, trio score = mean of its three pair totals.
  - `ratio_ladder(ids, catalog, atlas, heat: bool) -> list[list[int]]` — pairs `[[9,1],[8,2],[7,3],[6,4],[5,5]]` with the larger share on the perfume with more base weight; heat mode drops `[9,1]` when the larger share is the top-heavier perfume. Trios `[[6,3,1],[5,3,2],[4,4,2]]` ordered by base weight.
  - `render_markdown(blends, unknown_report) -> str` — numbered blends, ladder, reasons, a test-card reminder, unknown notes list, final line exactly `Demure Nose · by Demure Fragrance, Accra`.
  - CLI: `python blend.py --catalog PATH [--anchor NAME] [--size 2|3] [--heat] [--top N] [--testlog PATH]`.
- Anchor lookup: case-insensitive name or id; not found → `SystemExit` message `Anchor "<x>" not found. Closest: a, b, c` (difflib, 3 names).

- [ ] **Step 1: Failing tests** — `test_no_self_pairs` (duplicated names, different ids → no blend lists one id twice); `test_single_item_catalog` (returns `[]`, CLI prints "Need at least 2 perfumes"); `test_anchor_not_found_lists_closest`; `test_footer_exact`; `test_ladder_pair_shape` (5 rungs, each sums to 10); `test_400_trios_fast` (generate 400 random perfumes from the atlas, `size=3`, assert < 10 s).
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS.
- [ ] **Step 5: Smoke** `python demure-nose/scripts/blend.py --catalog demure-nose/examples/sample-catalog.json --size 2 --heat` → prints 5 blends and the footer.
- [ ] **Step 6: Commit** `feat: blend ranking, ladders and CLI`

### Task 5: Test log and learning

**Files:**
- Create: `demure-nose/scripts/testlog.py`, `demure-nose/assets/test-card.md`
- Modify: `demure-nose/scripts/blend.py` (load log when `--testlog` given)
- Test: `tests/test_testlog.py`

**Interfaces:**
- Produces: `append_result(path: Path, record: dict) -> None` (validates keys and `verdict` ∈ liked|ok|rejected; creates file), `learned_bonus(path: Path) -> dict[frozenset[str], float]` — per id-set: liked `+0.1`, ok `0`, rejected `-0.2`, summed, clamped to `[-0.3, 0.2]`.

- [ ] **Step 1: Failing tests** — `test_append_and_read`; `test_bad_verdict_raises`; `test_rejected_pair_drops_in_ranking` (same catalogue ranked with and without a log rejecting the #1 pair → it is no longer #1).
- [ ] **Step 2–4:** Run → FAIL, implement, run → PASS. Test card fields = the log record fields plus blotter/skin checks at 1 h, 3 h, 6 h, 8 h.
- [ ] **Step 5: Commit** `feat: test log learning`

### Task 6: Knowledge references (research-backed)

**Files:**
- Create: `demure-nose/references/accords.md`, `layering.md`, `heat-mode.md`, `safety.md`, `sources.md`

- [ ] **Step 1: Write** from the spec's research section and fresh research: classic accords (chypre, fougère, amber, gourmand, oud, aquatic, leather) each with its typical notes from the atlas; Carles ratio-series method; layering rules (bridge note, 2–3 max, heavy first); heat behaviour (top notes vanish first, oil/EDP and base-heavy blends hold); IFRA scope and supplier certificates. Each claim cites a URL in `sources.md`.
- [ ] **Step 2: Check** every note named in these files exists in the atlas: `python -c` script over the Markdown → zero missing.
- [ ] **Step 3: Commit** `docs: perfumery references`

### Task 7: SKILL.md, licences, README

**Files:**
- Create: `demure-nose/SKILL.md`, `README.md`, `LICENSE` (Apache-2.0 text), `LICENSE-docs` (CC BY 4.0 text), `NOTICE`, `.gitignore` (`private/`, `__pycache__/`)

- [ ] **Step 1: SKILL.md** — frontmatter `name: demure-nose`, description naming triggers (blend, layering, "what goes with", new scent from my oils, heat-proof, perfumer, عطر، دمج، عطارة). Body: the 6-step loop from the spec (brief → 3–5 candidates with ladders → perfumer tests 24 h → logs result → refine → name), the six modes (pair for X, scent from an idea, customer layering, heat mode, reverse lookup, name + story without revealing ingredients), what it never does, how to run `blend.py`, how to accept a catalogue pasted as text (convert to the catalogue JSON shape first), and the footer rule.
- [ ] **Step 2: Validate** the folder with the skill-creator skill's checks (frontmatter fields, file references exist).
- [ ] **Step 3: Commit** `docs: skill entry point and licences`

### Task 8: Demure private layer + first real blends

**Files:**
- Create: `tools/extract_demure_catalog.py` → writes `private/demure-catalog.json`

- [ ] **Step 1:** Clone `demureperfume2-wq/demur-website`, find where the catalogue's notes live, write the extractor to the catalogue JSON shape.
- [ ] **Step 2: Run** `python demure-nose/scripts/catalog.py`-based check: count ≥ 380 perfumes; print the unknown-note report; add every frequent unknown note to the atlas (rerun Task 1 tests).
- [ ] **Step 3:** Generate the first 10 blends (5 pairs, 3 trios, 2 heat-mode) to `private/first-10.md` and send to Obaida.
- [ ] **Step 4: Verify** `git status` shows nothing under `private/` staged.

### Task 9: Release

- [ ] **Step 1:** Obaida logs in to GitHub (session `gh` is not authenticated) or adds the repo access; create public repo `demureperfume2-wq/demure-nose`, push, tag `v0.1.0`.
- [ ] **Step 2:** Back up the skill folder to Drive "1 - المهارات (Skills)" and update the index file.
- [ ] **Step 3:** Package `demure-nose.skill` and send it to Obaida.
- [ ] **Step 4:** Zenodo DOI — Obaida links GitHub to Zenodo from his account; release `v0.1.0` gets the DOI. (His action; we prepare the steps.)
