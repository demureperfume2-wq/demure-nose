# Demure Nose

**An open perfumer's blending skill for AI agents, made in Accra by Demure Fragrance with Claude.**

Give it the perfumes or oils you already have (with top, heart and base notes). It ranks the blends most likely to work, gives each one a ratio ladder to test (9:1 to 5:5), has a heat mode for hot climates, and learns your taste from a test log. It never works on raw aroma chemicals and never copies a brand's formula. Your nose decides.

Works with Claude and any agent that supports the open Agent Skills format.

## Install

Copy the `demure-nose/` folder into your agent's skills folder (for Claude Code: `~/.claude/skills/`), or zip it and upload it as a skill in Claude.

## Try it

```
python demure-nose/scripts/blend.py --catalog demure-nose/examples/sample-catalog.json --heat
python demure-nose/scripts/blend.py --catalog demure-nose/examples/sample-catalog.json --anchor "Velvet Rose" --size 3
```

## Tests

`python -m pytest`

## Licence and credit

Code: Apache 2.0 (`LICENSE`). Docs and notes atlas: CC BY 4.0 (`LICENSE-docs`). Keep the `NOTICE` file and credit **"Demure Nose by Demure Fragrance, Accra"** in anything you share.

Made with Claude. Not affiliated with or endorsed by Anthropic.
