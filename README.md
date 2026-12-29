<div align="center">

# TSImage

**时序论文图库 · Time Series Figure Gallery**

[在线浏览](https://tsimage.miniavatar.top/) · [方法主图](https://tsimage.miniavatar.top/#methods) · [精选](https://tsimage.miniavatar.top/#picks) · [下载](https://github.com/MiniAvatar/TSImage/releases/latest) · [English](README.en.md)

</div>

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

在 [21,410 张论文插图](https://tsimage.miniavatar.top/#gallery)里按模型、任务或数据集找画图参考。点击上面的图片查看高清原图和论文出处。

- [48 张精选](https://tsimage.miniavatar.top/#picks)中，前 33 张是方法主图。也可以浏览[全部 2,135 张方法主图](https://tsimage.miniavatar.top/#methods)，或[每篇只看一张](https://tsimage.miniavatar.top/#methods?unique=1)。
- 按论文篇数看[高频画法](https://tsimage.miniavatar.top/#gallery?sort=high)和[低频画法](https://tsimage.miniavatar.top/#gallery?sort=low)，或浏览 [137 个主题](https://tsimage.miniavatar.top/#frequency)。
- 准备报告时，可以参考 [923 张海报](https://tsimage.miniavatar.top/#posters)、[238 套 PPT](https://tsimage.miniavatar.top/#slides) 和 [304 张作者配图](https://tsimage.miniavatar.top/#public)。

在图片详情里点击 **复制绘图 Prompt**，把提示词和自己的论文材料交给 Codex。提示词包含参考图链接、构图、宽高比和色卡，可用自己的数据绘制可编辑的 SVG、矢量 PDF 和高清 PNG。

## 本地浏览

从 [Releases](https://github.com/MiniAvatar/TSImage/releases/latest) 下载 `TSImage-v1.0.0.zip`，解压后打开 `index.html`。也可以从源码构建，使用 Python 3.10 或更新版本，只需标准库。

```sh
git clone https://github.com/MiniAvatar/TSImage.git
cd TSImage
python build.py
```

打开 `dist/index.html`。检索、筛选和提示词生成都在浏览器里完成。原图、缩略图、海报和 PPT 会按需从官网加载，查看这些图片需要联网。

[公开目录](catalog/)记录了 2024–2026 年的 2,900 篇时序论文，其中 2,309 篇有图，共 21,410 张。仓库保留出处、图号、图形标签和检索关键词。按完整图注检索请使用[在线版](https://tsimage.miniavatar.top/#gallery)。

## 部署和贡献

将 `dist/` 发布到静态服务器。自托管图片、修改目录和重建索引见[构建说明](catalog/README.md)。欢迎通过 [Issues](https://github.com/MiniAvatar/TSImage/issues) 提交错图、失效链接和论文推荐，附上图号或论文链接即可。

原创代码采用 [MIT](LICENSE) 许可。论文插图、海报和幻灯片等第三方作品的权利归各自权利人，原始出处见图片详情。
