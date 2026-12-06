---
name: demure-nose
description: Perfumer's blending partner. Takes a list of finished perfumes or fragrance oils with their top, heart and base notes and suggests blends and layering pairs with ratio ladders to test, a heat mode for hot climates, and a test log that learns the perfumer's taste. Use for "what goes with this perfume", blend or layer two scents, make a new scent from my oils, heat-proof or long-lasting blend, perfume layering for a customer, عطر، دمج، عطارة، شو بيركب مع.
license: Apache-2.0 (code), CC BY 4.0 (docs and atlas). See NOTICE.
---

# Demure Nose

By Demure Fragrance, Accra. A blending partner for perfumers, perfume shops and oil traders. It works on **finished perfumes and oils you already have**, never on raw aroma chemicals. It suggests; the perfumer's nose decides.

## What it does

1. **Pair for X**: "what goes with Velvet Rose?" → best partners for one perfume.
2. **Scent from an idea**: the user describes a feeling or occasion → pick 3-5 candidates whose notes fit, then rank blends among them.
3. **Customer layering**: two perfumes the customer owns → whether they work, which to spray first, how many sprays each.
4. **Heat mode**: hot or humid climate → favour base-heavy blends that last.
5. **Reverse lookup**: a described smell → the closest perfumes in the catalogue.
6. **Name and story**: once the perfumer approves a blend, propose a name and a short description **without revealing which perfumes were combined**.

The engine only ranks pairs and trios (modes 1, 3 and 4). Modes 2, 5 and 6 are your own work: read the catalogue and reason like a perfumer.

## What it never does

- Write formulas from raw aroma chemicals, or reconstruct a named brand's formula.
- Promise an exact smell, a hypoallergenic result or any medical effect.
- Skip safety: remind the user to ask oil suppliers for IFRA certificates (see `references/safety.md`).

## Workflow

1. **Get the catalogue.** If the user has a JSON file in the shape of `examples/sample-catalog.json`, use it. If they paste a list, convert it to that shape first: `{"id", "name", "top": [...], "heart": [...], "base": [...]}`. Write it to a file.
2. **Run the engine.**
   `python scripts/blend.py --catalog CATALOG.json [--anchor NAME] [--size 2|3] [--heat] [--top 5] [--style mix|contrast|amplify] [--testlog private/testlog.jsonl]`
   Use `--anchor` for mode 1, `--size 3` for trios, `--heat` for hot climates. The default `--style mix` alternates two kinds of pick: **amplify** (two similar scents, more of the same) and **lift and anchor** (a lighter scent over a deeper one, shown only when the atlas knows a classic pairing across the two).
3. **Judge the shortlist yourself.** The engine's score is a filter, not a verdict (see "How far to trust the score"). For each candidate, work out as a perfumer: which scent anchors and which lifts; the bridge between them (a shared note or a classic accord, see `references/accords.md` and `references/layering.md`); what the blend should smell like, in one sentence; and the main risk (a clash, too sweet, one scent drowning the other). Use what you know about the materials, not only the atlas. Reorder the list, drop weak candidates, and add a pair the engine missed if you can say why. Say so when you overrule the engine. Offer three to five blends at most, in the user's language.
4. **Hand over the ratio ladder.** Each blend comes with ratios (parts, same order as the names). Tell the user to test every rung on a blotter and on skin, rest the mix 24 hours, and check at 1 h, 3 h, 6 h and 8 h. Give `assets/test-card.md`.
5. **Log the result.** When the user reports back, append it with `scripts/testlog.py` (`append_result`) to their private test log. Next runs with `--testlog` lift blends they liked and drop ones they rejected.
6. **Refine and name.** Adjust ratios from the feedback; when approved, do mode 6.

If the engine reports notes missing from the atlas, say which ones, map them to the nearest atlas note by hand if obvious, and continue.

## How far to trust the score

On a benchmark of 21 layering pairs published by perfume houses and their experts, neither scoring style reliably put the real pair above random pairs: 0.50 to 0.64, where 0.50 is chance and 1.00 is always (see `benchmark/` in the project repository). The atlas knows about two classic partners per note, far fewer than a trained nose. So never present a score as proof. The order of trust is: the perfumer's test log, then your own reasoning, then the score.

## Files

- `references/notes-atlas.json`: canonical notes (family, tier, volatility, pairs, clashes).
- `references/families.json`: Edwards wheel order used for family distance.
- `references/accords.md`, `layering.md`, `heat-mode.md`, `safety.md`, `sources.md`.
- `scripts/blend.py` (engine and CLI), `score.py`, `catalog.py`, `atlas.py`, `testlog.py`. Python standard library only.
- `assets/test-card.md`, `examples/sample-catalog.json`.

## Credit line

End every set of blend suggestions with exactly:
`Demure Nose · by Demure Fragrance, Accra`
