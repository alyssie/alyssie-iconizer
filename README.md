# Alyssie Iconizer

**Design once. Create endlessly.**

A free-to-use, source-available AI-assisted framework for original SVG icon families. Describe a style in ordinary language, approve a named **Design DNA**, and use that same portable profile in later projects to extend the family.

Iconizer is a skill and local toolset, not an AI model or hosted image generator. Your AI agent draws the artwork; the CLI verifies technical SVG rules, locks profiles, exports packages and produces previews. No paid API or network call is needed by the local tools.

## Begin
Use a compatible coding agent with access to the repository. Point it at [SKILL.md](SKILL.md), ask it to follow the procedure and reference guides, and give it a creative brief. Example:

> Create a cute pet-themed icon family for my website. Suggest a few directions, show samples and name the Design DNA. Save the settings and reference icons only after I approve them.

In a fresh chat, provide the saved DNA package or authorized path and exact ID/version:

> Extend my NekoPop 1.0.0 DNA with a mobile navigation set. Keep the original family, and propose a compact variant if necessary.

For chat-only environments, supply the skill/reference documents and the saved profile's grammar, settings and reference SVGs. File export, rendering and storage depend on that host. Repository access alone does not install the skill; consult your agent's supported skill installation mechanism. Cross-provider creativity and rendering are not guaranteed.

## Local CLI (Python 3.10+)
No third-party Python dependencies are required. Optional actual raster previews use an installed local Inkscape executable. Windows users can use `py -3` instead of `python`. Run commands from the repository root. Choose a user-owned working directory **outside** this public repository for unpublished/user/client data.

```sh
python scripts/iconizer.py --help
python scripts/iconizer.py init ../my-dna --id my-dna --name "My DNA" --brief "Cute original icons"
```

Fill in `preset.json` and `visual-grammar.md`, add two or more approved representative SVGs under `references/`, list their relative paths in `assets`, and optionally set measurable constraints. Show the user rendered examples. After their explicit approval:

```sh
python scripts/iconizer.py verify ../my-dna
python scripts/iconizer.py lock ../my-dna --approve
python scripts/iconizer.py validate-svg ../my-dna/references/home.svg --dna ../my-dna
python scripts/iconizer.py preview ../my-dna ../my-preview.html --sizes 16 24 48
# Use --raster for Inkscape PNG-backed previews if installed.
# Generate SVGs into ../my-dna/icons/ and verify results.
python scripts/iconizer.py manifest ../my-dna
python scripts/iconizer.py pack ../my-dna ../my-dna.zip
python scripts/iconizer.py import ../my-dna.zip ../restored-dna
python scripts/iconizer.py revise ../my-dna ../my-dna-v1.1 --version 1.1.0 --kind minor
python scripts/iconizer.py publish-plan ../my-dna
```

`optimize input.svg output.svg --dna ../my-dna` uses conservative whitespace normalization and does not overwrite. This is not a full SVGO replacement. Compare the original and normalized render before presentation. `publish-plan` does not upload; explicitly approve the entire file list and destination separately before publishing.

Profiles require an explicit approval step. New icons do not change locked DNA; revisions are separate drafts, and old packages remain usable. Inheritance is materialized, not remote dynamic resolution. The profile lock detects accidental changes, not an attacker able to rewrite all files. Archive import rejects unlisted or unsafe paths. The SVG checker deliberately restricts MVP features: editable paths, simple shapes, groups, gradients, local clips/masks and core safe attributes, not arbitrary SVG/CSS. Use no external sources, scripts, fonts, foreignObject, nested masks or unsupported markup. This is not a general-purpose sanitizer/security guarantee. Do not render arbitrary untrusted SVGs outside your own isolated environment.

## Files
- `SKILL.md` and `references/` — agent procedure, friendly intake and artistic craft.
- `schemas/` — portable JSON data shapes; CLI enforces the supported fields and additional integrity rules.
- `assets/examples/` — original illustrative **drafts**, not user-approved collections; copy to a separate workspace before editing or locking.
- `scripts/` — local CLI and validation helpers.
- `tests/` — automated technical checks.
- `presets/index.json` — explicitly published preset registry; initially empty.

Run `python -m unittest discover -s tests -v`. Files and CLI validation do not replace human visual review. Keep private or commercial presets in separate storage; never automatically publish them.

## Generator signature

Every newly generated standalone SVG includes:
```xml
<!-- Generated using the Alyssie Iconizer — alyssie.com -->
<metadata>Generated using the Alyssie Iconizer — alyssie.com</metadata>
```
The signature identifies the generator, is not visible attribution and can be stripped by external pipelines. It does not establish the legal ownership of AI outputs.

## Free for everyone

Use Iconizer for personal projects, commercial websites, client services, and original icon packs you sell. No subscription, paid commercial upgrade, or donation is required.

See the [Alyssie Iconizer Free Use License](LICENSE) for the full terms. In short:

- Free to use and privately modify for personal and commercial work.
- Sell eligible original icons you generate, not the generator itself or repackaged example assets.
- Share this repository link freely. Separate redistribution of generator files is restricted; GitHub's platform terms still apply.
- No mandatory public attribution or visible watermark. Separate private and premium presets may have their own terms.

## Support independent development

Iconizer is free to use. If it saves you time or helps you create something wonderful, consider supporting Alyssie's independent work. Donations are entirely optional, and they do not unlock additional rights or features.

Visit **[alyssie.com](https://alyssie.com)** for project updates and support information. A dedicated donation checkout link can be added here when available.

Iconizer is source-available, not OSI-approved open source. Users are responsible for complying with their AI provider's terms and checking rights in inputs and generated outputs.
