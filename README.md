# Alyssie Iconizer

AI is becoming part of how we work. I'm building tools that help reduce repetitive work and unnecessary token use. Iconizer is one of them.

I wanted a way to create custom SVG icons without having to explain the same design style to an AI every time I start a project. With Iconizer, you can save the style as a **Design DNA** and use it again whenever you need more icons.

You decide what the icons look like. They can be minimal, playful, illustrated, pet-themed, filled, outlined, or something entirely different. The AI helps you define the style and keeps new icons consistent with it.

## How to use

### In an AI chat

1. Give your AI assistant access to this repository and ask it to follow [SKILL.md](SKILL.md). If it cannot access GitHub, download the repository and supply the skill and the reference files it needs.
2. Describe the icons you want in your own words. You don't need to know SVG or icon design terminology.
3. Review the sample icons and approve the style. Ask the assistant to name and save its Design DNA.
4. Ask for the icons you need. Download the SVG files and keep a copy of the DNA package somewhere you control.

Try this prompt:

> Use Alyssie Iconizer: https://github.com/alyssie/alyssie-iconizer. Follow SKILL.md. Help me create a cute, pet-themed icon collection for my website. Suggest a style, show me a few samples, and save the Design DNA once I approve it.

### Reuse a style in another project

Start a new chat, give the assistant access to Iconizer and your saved DNA folder or ZIP, and ask:

> Use my NekoPop DNA v1.0.0 to create home, search, profile and settings icons for my mobile app. Check whether any of those icons already exist before generating new ones. Keep the approved style unchanged.

Each DNA has a name, version, design rules and representative icons. Adding new icons does not change your approved style. If you want to change the style itself, create and approve a new version or a separate DNA.

Repository access does not automatically install a skill. Follow your AI tool's skill installation instructions if it supports them. File access, SVG previews and downloads depend on the tool you're using.

## How it helps reduce token use

- **Keep instructions short.** The agent starts with one skill and loads only the relevant guides.
- **Save the style once.** Use the named DNA and its rules rather than pasting an old conversation or explaining the design from scratch.
- **Reuse before generating.** Look up existing icons by name; draw only what's missing or unsuitable.
- **Let scripts do repetitive work.** Local Python handles validation, lock verification, file lookup and packaging without calling an AI model. It returns compact results instead of entire collections.
- **Approve a few samples first.** Avoid generating a whole pack in the wrong style.

Iconizer is not a model, a hosted image generator or a token compressor. The AI still draws new icons. The local tools need no API key or paid service. Actual token savings depend on your assistant, the project and how it loads context.

## Local tools

Requires Python 3.10+ with no third-party Python dependencies. Inkscape is optional for raster previews. Windows users can use `py -3` in place of `python`.

Clone the repository and run commands from its root. Store client or personal DNA in a separate, private folder.

```sh
git clone https://github.com/alyssie/alyssie-iconizer.git
cd alyssie-iconizer
python scripts/iconizer.py --help
```

### Start a DNA

```sh
python scripts/iconizer.py init ../my-dna --id my-dna --name "My DNA" --brief "Cute original icons"
```

Fill in `preset.json` and `visual-grammar.md`, place at least two representative SVGs in `references/`, list their relative paths in `assets`, and set any measurable constraints. Review the rendered samples before approving the DNA.

```sh
python scripts/iconizer.py verify ../my-dna
python scripts/iconizer.py lock ../my-dna --approve
```

### Work with an approved DNA

```sh
python scripts/iconizer.py context ../my-dna
python scripts/iconizer.py find ../my-dna home search calendar
python scripts/iconizer.py validate-svg ../my-dna/icons/calendar.svg --dna ../my-dna
python scripts/iconizer.py manifest ../my-dna --summary
python scripts/iconizer.py preview ../my-dna ../my-preview.html --sizes 16 24 48
python scripts/iconizer.py pack ../my-dna ../my-dna.zip
```

`context` checks the full lock and returns a small loading plan; use `--anchor references/home.svg` to select a different starting reference. Read the locked grammar and relevant anchors before drawing. `find` checks exact icon IDs (use quoted names for spaces) and returns paths, not SVG code. Output icons still need visual review. The manifest command validates all output icons locally; `--summary` keeps the result short. Preview optionally supports `--raster` with Inkscape.

To restore or revise a saved style:

```sh
python scripts/iconizer.py import ../my-dna.zip ../restored-dna
python scripts/iconizer.py revise ../my-dna ../my-dna-v1.1 --version 1.1.0 --kind minor
```

Revisions are separate drafts. The original remains intact. `optimize input.svg output.svg --dna ../my-dna` conservatively normalizes whitespace; compare renders before use. `publish-plan` lists a proposed publication; it never uploads anything. Publish only after explicitly approving the files, destination and license.

Technical validation is not a substitute for visual review. The validator supports a restricted SVG feature set (no scripts, external assets, fonts or arbitrary CSS) and is not a general-purpose sanitizer. The DNA lock detects accidental edits, not malicious replacement of the entire package.

## Repository files

- [SKILL.md](SKILL.md): instructions for AI assistants.
- [references/](references/): guides for design, SVG craft and managing DNA.
- [assets/examples/](assets/examples/): illustrative draft styles. Copy them before editing or locking.
- [scripts/](scripts/): local tools.
- [schemas/](schemas/) and [tests/](tests/): data shapes and automated checks.
- [presets/](presets/): registry for explicitly published designs. Private styles stay private.

Run the tests with `python -m unittest discover -s tests -v`.

## Free to use

Iconizer is free for personal and commercial work, including client projects and eligible original icon packs you sell. There is no subscription or paid commercial upgrade.

Please share the repository link rather than selling or repackaging the generator itself. The supplied example icons may be used in projects but not resold as standalone collections. Separate presets may have their own terms. See the [Free Use License](LICENSE) for details. Iconizer is source-available, not OSI-approved open source; check the rights to your inputs and your AI provider's terms.

If you'd like to support the development of more tools like this, visit [alyssie.com](https://alyssie.com). Donations are optional.
