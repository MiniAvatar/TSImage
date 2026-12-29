<div align="center">

# TSImage

**Time Series Figure Gallery · 时序论文图库**

[Gallery](https://tsimage.miniavatar.top/) · [Methods](https://tsimage.miniavatar.top/#methods) · [Picks](https://tsimage.miniavatar.top/#picks) · [ZIP](https://github.com/MiniAvatar/TSImage/releases/latest) · [中文](README.md)

</div>

<table>
  <tr>
    <td width="50%" align="center" valign="middle"><a href="https://tsimage.miniavatar.top/#methods?fig=NP129-1"><img src="docs/previews/flowmixer.webp" width="100%" alt="FlowMixer architecture and spatiotemporal forecast, NeurIPS 2025, Fig. 1"></a></td>
    <td width="50%" align="center" valign="middle"><a href="https://tsimage.miniavatar.top/#posters?fig=pub-IL117-poster"><img src="docs/previews/neural-functions.webp" width="100%" alt="Neural Functions for Learning Periodic Signal, ICLR 2025 poster"></a></td>
  </tr>
  <tr>
    <td align="center"><strong>Method</strong><br><a href="https://tsimage.miniavatar.top/#methods?fig=NP129-1">FlowMixer</a></td>
    <td align="center"><strong>Poster</strong><br><a href="https://tsimage.miniavatar.top/#posters?fig=pub-IL117-poster">ICLR 2025</a></td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="middle"><a href="https://tsimage.miniavatar.top/#slides?fig=pub-NP344-slides&amp;slide=17"><img src="docs/previews/njord.webp" width="100%" alt="Sea surface temperature, ensemble bias and spread, Njord, NeurIPS 2026, slide 17"></a></td>
    <td width="50%" align="center" valign="middle"><a href="https://tsimage.miniavatar.top/#picks?fig=RCL140-S7"><img src="docs/previews/trace.webp" width="100%" alt="Outliers and corresponding neural responses in the TRACE embedding, NeurIPS 2025, Fig. S7"></a></td>
  </tr>
  <tr>
    <td align="center"><strong>Slides</strong><br><a href="https://tsimage.miniavatar.top/#slides?fig=pub-NP344-slides&amp;slide=17">Njord</a></td>
    <td align="center"><strong>Embedding</strong><br><a href="https://tsimage.miniavatar.top/#picks?fig=RCL140-S7">TRACE</a></td>
  </tr>
</table>

Search [21,410 figures](https://tsimage.miniavatar.top/#gallery) from 2,309 time series papers by model, task or dataset. Select any preview above to see the full image and its source.

- Browse [48 picks](https://tsimage.miniavatar.top/#picks), [2,135 method diagrams](https://tsimage.miniavatar.top/#methods) or [one diagram per paper](https://tsimage.miniavatar.top/#methods?unique=1).
- Explore [137 topics](https://tsimage.miniavatar.top/#frequency) or sort by [most common](https://tsimage.miniavatar.top/#gallery?sort=high) or [least common](https://tsimage.miniavatar.top/#gallery?sort=low) figure types. Frequency counts distinct papers.
- Find ideas for a talk in [923 posters](https://tsimage.miniavatar.top/#posters), [238 slide decks](https://tsimage.miniavatar.top/#slides) and [304 author illustrations](https://tsimage.miniavatar.top/#public).

Open a figure and choose **复制绘图 Prompt** to copy its image URL, composition notes, aspect ratio and sampled colors. Give the prompt and your own paper or data to Codex to draw an editable figure.

## Run locally

Download the TSImage ZIP from [Releases](https://github.com/MiniAvatar/TSImage/releases/latest), extract it and open `index.html`. To build from source, use Python 3.10 or newer. The site builder only needs the standard library.

```sh
git clone https://github.com/MiniAvatar/TSImage.git
cd TSImage
python build.py
```

Open `dist/index.html`. The catalog and search index are local. Figures, posters and slides load on demand from the [public gallery](https://tsimage.miniavatar.top/), so viewing them requires an internet connection. The catalog covers 2,900 papers from 2024–2026 and includes source links, labels and extracted search terms. Full caption search is available on the live site.

## Hosting and contributions

Serve the generated `dist/` directory on a static host. Use `python build.py --img-prefix https://cdn.example.org/tsimage/ --precompress` for your own media host. See the [catalog guide](catalog/README.md) for the directory layout. To report a broken link or suggest a paper, [open an issue](https://github.com/MiniAvatar/TSImage/issues) with the figure ID or paper URL.

The original code is available under the [MIT License](LICENSE). Third-party paper figures, posters and slides remain the property of their respective rights holders. Each item links to its source.
