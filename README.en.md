<div align="center">

# <img src="web/logo.svg" width="42" height="42" align="absmiddle" alt=""> TSImage

**Time Series Figure Gallery**

[Gallery](https://tsimage.miniavatar.top/) · [Methods](https://tsimage.miniavatar.top/#methods) · [Posters](https://tsimage.miniavatar.top/#posters) · [Slides](https://tsimage.miniavatar.top/#slides) · [中文](README.md)

</div>

Sometimes you open a paper just to see how the authors drew Figure 1.

We gathered [21,410 figures](https://tsimage.miniavatar.top/#gallery) from time series papers published in 2024–2026 so you don't have to dig through PDFs. Search by model, task or dataset, then jump from any figure to its paper.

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

If you're sketching a model, try browsing [one method diagram per paper](https://tsimage.miniavatar.top/#methods?unique=1). In the top left, FlowMixer puts the input and forecast on the same timeline, with the model underneath. At the bottom right, the authors of TRACE picked a few outliers in the embedding and drew their waveforms around the scatterplot.

To try a figure’s layout or colors with your own data, open it and click **复制绘图 Prompt** (Copy drawing prompt). Paste the prompt into Codex along with your method description or experimental data.

![GPT-6.3 Astra draws CDCC from the paper text alone (left) and with Figure 1 from HyperTF as a TSImage reference (right).](docs/previews/cdcc-comparison.en.png)

## Download

- [Offline gallery · Google Drive (11 GB)](https://drive.google.com/uc?id=1pNva8T6JkTkx1t7bhEoo-JatrFhdr1ed&export=download) includes all the figures, posters and slides. You can browse them without an internet connection.
- [Lightweight version · GitHub (18 MB)](https://github.com/MiniAvatar/TSImage/releases/download/v1.0.0/TSImage-v1.0.0.zip) includes the site and search index. It loads images over the internet as you browse.

Extract either ZIP and open `index.html`. You can verify the offline download with its [SHA-256 checksum](docs/SHA256SUMS.txt).

<details>
<summary>Build from source or host your own copy</summary>

You need Python 3.10 or newer. The build uses only the standard library.

```sh
git clone https://github.com/MiniAvatar/TSImage.git
cd TSImage
python build.py
```

Open `dist/index.html` or serve `dist/` on any static host. The [catalog](catalog/) includes paper links, figure numbers, labels and search terms. For full caption search, use the [live site](https://tsimage.miniavatar.top/#gallery). See the [build guide](catalog/README.md) to host your own images or edit the catalog.

</details>

If you spot a bad crop or a broken link, or have a paper to suggest, [open an issue](https://github.com/MiniAvatar/TSImage/issues) with the figure ID or paper URL.

The code is available under the [MIT License](LICENSE). Figures, posters and slides belong to their respective rights holders. Each item links to its source.
