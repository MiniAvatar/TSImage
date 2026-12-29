# TSImage

[Browse the gallery](https://tsimage.miniavatar.top/) · [Method diagrams](https://tsimage.miniavatar.top/#methods) · [Download a build](https://github.com/MiniAvatar/TSImage/releases/latest) · [中文](README.md)

TSImage is a visual index of time series research from 2024–2026. Browse 21,410 figures from 2,309 papers, or search the catalog of 2,900 papers by model, author, task and dataset. The gallery interface is in Chinese.

- Start with [48 picks](https://tsimage.miniavatar.top/#picks). The first 33 are method diagrams.
- Browse [2,135 method diagrams](https://tsimage.miniavatar.top/#methods) or [one per paper](https://tsimage.miniavatar.top/#methods?unique=1).
- Compare [common and rare layouts](https://tsimage.miniavatar.top/#frequency). Frequency counts distinct papers.
- Explore [923 posters](https://tsimage.miniavatar.top/#posters), [238 slide decks](https://tsimage.miniavatar.top/#slides) and [304 author illustrations](https://tsimage.miniavatar.top/#public).

Open a figure and choose **复制绘图 Prompt** to copy its image URL, composition notes, aspect ratio and sampled colors. Give the prompt and your own paper or data to Codex to draw an editable figure.

## Run locally

Download the TSImage ZIP from [Releases](https://github.com/MiniAvatar/TSImage/releases/latest), extract it and open `index.html`. To build from source, use Python 3.10 or newer. The site builder only needs the standard library.

```sh
git clone https://github.com/MiniAvatar/TSImage.git
cd TSImage
python build.py
```

Open `dist/index.html`. The catalog and search index are local. Figures, posters and slides load on demand from the [public gallery](https://tsimage.miniavatar.top/), so viewing them requires an internet connection. The repository includes source links, labels and extracted search terms. Full caption search is available on the live site.

## Draw with your own data

Each of the [15 plotting templates](templates/) includes a Python script, simulated CSV data and sample SVG, PDF and PNG files. Try the [expert routing example](templates/probe/routing.py).

[![Waveform, routing weights and mean expert load](templates/probe/routing.png)](templates/probe/routing.py)

```sh
python -m pip install -r requirements-tools.txt
python templates/probe/routing.py --out output
python palette.py templates/probe/routing.png
```

To supply a different CSV, pass `--csv my_data.csv`. The palette tool returns up to six hex colors.

## Hosting and contributions

Serve the generated `dist/` directory on a static host. Use `python build.py --img-prefix https://cdn.example.org/tsimage/ --precompress` for your own media host. See the [catalog guide](catalog/README.md) for the directory layout. To report a broken link or suggest a paper, [open an issue](https://github.com/MiniAvatar/TSImage/issues) with the figure ID or paper URL.

The original code and plotting templates are available under the [MIT License](LICENSE). Third-party paper figures, posters and slides remain the property of their respective rights holders. Each item links to its source.
