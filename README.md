<div align="center">

# <img src="web/logo.svg" width="42" height="42" align="absmiddle" alt=""> TSImage

**时序论文图库**

[打开图库](https://tsimage.miniavatar.top/) · [方法主图](https://tsimage.miniavatar.top/#methods) · [海报](https://tsimage.miniavatar.top/#posters) · [PPT](https://tsimage.miniavatar.top/#slides) · [English](README.en.md)

</div>

有时候打开一篇论文，只是想看看作者是怎么画 Figure 1 的。

为了少翻几份 PDF，我们把 2024–2026 年时序论文里的 [21,410 张图](https://tsimage.miniavatar.top/#gallery) 放在了一起。可以按模型、任务或数据集搜，看到感兴趣的图再点回原文。

<table>
  <tr>
    <td width="50%" align="center" valign="middle"><a href="https://tsimage.miniavatar.top/#methods?fig=NP129-1"><img src="docs/previews/flowmixer.webp" width="100%" alt="FlowMixer 的单层架构与时空预测过程，NeurIPS 2025 图 1"></a></td>
    <td width="50%" align="center" valign="middle"><a href="https://tsimage.miniavatar.top/#posters?fig=pub-IL117-poster"><img src="docs/previews/neural-functions.webp" width="100%" alt="Neural Functions for Learning Periodic Signal 的 ICLR 2025 海报"></a></td>
  </tr>
  <tr>
    <td align="center"><strong>方法主图</strong><br><a href="https://tsimage.miniavatar.top/#methods?fig=NP129-1">FlowMixer</a></td>
    <td align="center"><strong>Poster</strong><br><a href="https://tsimage.miniavatar.top/#posters?fig=pub-IL117-poster">ICLR 2025</a></td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="middle"><a href="https://tsimage.miniavatar.top/#slides?fig=pub-NP344-slides&amp;slide=17"><img src="docs/previews/njord.webp" width="100%" alt="Njord 的海表温度真值、预测偏差与标准差，NeurIPS 2026 报告第 17 页"></a></td>
    <td width="50%" align="center" valign="middle"><a href="https://tsimage.miniavatar.top/#picks?fig=RCL140-S7"><img src="docs/previews/trace.webp" width="100%" alt="TRACE 表征空间中的离群神经元及其响应波形，NeurIPS 2025 图 S7"></a></td>
  </tr>
  <tr>
    <td align="center"><strong>PPT</strong><br><a href="https://tsimage.miniavatar.top/#slides?fig=pub-NP344-slides&amp;slide=17">Njord</a></td>
    <td align="center"><strong>表征可视化</strong><br><a href="https://tsimage.miniavatar.top/#picks?fig=RCL140-S7">TRACE</a></td>
  </tr>
</table>

画模型图时，试试[每篇只看一张](https://tsimage.miniavatar.top/#methods?unique=1)，方便比较不同的画法。比如左上角的 FlowMixer，输入和预测画在同一条时间轴上，模型结构放在下方。右下角的 TRACE 也很巧，作者从散点图里挑出几个离群点，把对应的波形画在四周。

想参考某张图的布局或配色，点开后选 **复制绘图 Prompt**，把提示词和自己的方法描述或实验数据一起发给 Codex 就行。

![GPT-6.3 Astra 绘制 CDCC 方法图。左图只用论文正文，右图另参考 TSImage 中的 HyperTF 图 1。](docs/previews/cdcc-comparison.zh.png)

## 下载到本地

- [完整图库 · Google Drive（11 GB）](https://drive.google.com/uc?id=1pNva8T6JkTkx1t7bhEoo-JatrFhdr1ed&export=download)　论文图、海报和 PPT 都在包里，断网也能看。
- [轻量版 · GitHub（18 MB）](https://github.com/MiniAvatar/TSImage/releases/download/v1.0.0/TSImage-v1.0.0.zip)　网页和检索索引在本地，看图时需要联网。

解压后双击 `index.html` 就能打开图库。想确认 11 GB 的文件有没有下完整，可以核对 [SHA-256](docs/SHA256SUMS.txt)。

<details>
<summary>从源码构建或自己部署</summary>

需要 Python 3.10 或更高版本，只用到了标准库。

```sh
git clone https://github.com/MiniAvatar/TSImage.git
cd TSImage
python build.py
```

打开 `dist/index.html`，或把 `dist/` 放到静态服务器上。[公开目录](catalog/)里有论文出处、图号、标签和关键词。想按完整图注搜索，请用[在线版](https://tsimage.miniavatar.top/#gallery)。自己托管图片或修改目录的步骤见[构建说明](catalog/README.md)。

</details>

如果有图截错了、链接打不开，或者你想推荐一篇论文，欢迎[开个 Issue](https://github.com/MiniAvatar/TSImage/issues)，贴上图号或论文链接就好。

代码采用 [MIT](LICENSE) 许可。论文插图、海报和幻灯片的版权归各自权利人所有，出处见图片详情。
