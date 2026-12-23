# Presentations

One short talk per lesson, about 5 to 10 minutes each, to give before people start. They introduce the ideas. The lesson READMEs
have the steps and the results, so the "place your bets" slides don't give the answers away.

| Slides | Before lesson |
|---|---|
| [00-setup.md](00-setup.md) | 00 Setup, and the whole course |
| [01-rag.md](01-rag.md) | 01 Retrieval (RAG) |
| [02-system1.md](02-system1.md) | 02 System 1 decision models |
| [03-lora.md](03-lora.md) | 03 Fine-tuning (LoRA) |
| [04-forecasting.md](04-forecasting.md) | 04 Time-series forecasting |
| [05-capstone.md](05-capstone.md) | 05 Capstone |

Render them with [Marp](https://marp.app/) from this folder, so that it finds the theme:

```bash
npx @marp-team/marp-cli@latest 01-rag.md            # one HTML file
npx @marp-team/marp-cli@latest --pdf 0*.md          # PDFs of everything
npx @marp-team/marp-cli@latest --preview 01-rag.md  # a window that follows your edits
```

In the HTML version, press `p` for the presenter view with speaker notes.

## Theme

`style/txi.css` follows txidigital.com: its colors, gradients, pills, cards and logo. The site's font, ABC Favorit, is
commercial and not included. If it is installed on your computer, the slides use it. Otherwise they use a similar system font.

| In a slide | Gives |
|---|---|
| `<!-- _class: dark -->` or `mist` | A black slide with a glow, or a light gray one |
| `*words*` in a heading | The gradient |
| `class: violet` or `ocean` at the top of a file | Another pair of brand colors. Repeat it in `_class`, as in `_class: dark ocean` |
| `<div class="cards">` with `<div class="card blue">` | Dark cards: `red`, `blue`, `teal`, or purple without a name |
| `<div class="flow">`, `report`, `bars`, `two`, `line at-3` | Steps, a shop report, bars, two columns, the course map |
