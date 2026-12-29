<div align="center">

# TSImage

**时序论文图库 · Time Series Figure Gallery**

[在线浏览](https://tsimage.miniavatar.top/)　·　[方法主图](https://tsimage.miniavatar.top/#methods)　·　[精选](https://tsimage.miniavatar.top/#picks)　·　[下载 ZIP](https://github.com/MiniAvatar/TSImage/releases/latest)　·　[English](README.en.md)

</div>

从 2024–2026 年的时序论文里找画图参考。可以从模型名、任务或数据集开始，也可以按构图方式浏览，看看大家怎么画一个模型、一次消融或一组预测结果。

| 想找什么 | 从这里开始 |
| --- | --- |
| 先看一批好图 | [48 张精选](https://tsimage.miniavatar.top/#picks)，前 33 张是方法主图 |
| 给模型画架构图 | [2,135 张方法主图](https://tsimage.miniavatar.top/#methods) · [每篇一张](https://tsimage.miniavatar.top/#methods?unique=1) |
| 找常用画法或少见的表达 | [高频](https://tsimage.miniavatar.top/#gallery?sort=high) · [低频](https://tsimage.miniavatar.top/#gallery?sort=low) · [137 个主题](https://tsimage.miniavatar.top/#frequency)，按不同论文的篇数计数 |
| 准备报告 | [923 张海报](https://tsimage.miniavatar.top/#posters) · [238 套 PPT](https://tsimage.miniavatar.top/#slides) · [304 张作者配图](https://tsimage.miniavatar.top/#public) |

打开[一张图](https://tsimage.miniavatar.top/#picks?fig=NP129-1)，点击 **复制绘图 Prompt**，把提示词和自己的论文材料交给 Codex。提示词包含参考图网址、构图、宽高比和取样色卡，并要求使用你自己的数据，输出可编辑的 SVG、矢量 PDF 和高清 PNG。

## 用自己的数据画图

[15 套 Python 绘图模板](templates/)都带模拟数据。点图查看脚本，替换同名 CSV 即可复用。

| [原始波形与专家路由](templates/probe/routing.py) | [消融收益的分裂小提琴](templates/compare/gain.py) |
| --- | --- |
| [![原始波形与专家路由](templates/probe/routing.png)](templates/probe/routing.py) | [![消融收益的分裂小提琴](templates/compare/gain.png)](templates/compare/gain.py) |
| [二维投影与原始波形回查](templates/structure/map.py) | [长历史与局部预测对照](templates/forecast/detail.py) |
| [![二维投影与原始波形回查](templates/structure/map.png)](templates/structure/map.py) | [![长历史与局部预测对照](templates/forecast/detail.png)](templates/forecast/detail.py) |

```sh
python -m pip install -r requirements-tools.txt
python templates/probe/routing.py --out output
python palette.py templates/probe/routing.png
```

第二条命令在 `output/` 生成同名 SVG、PDF 和 PNG。第三条命令从图片前景提取最多 6 个代表色，返回十六进制色值。

## 本地浏览

从 [Releases](https://github.com/MiniAvatar/TSImage/releases/latest) 下载 `TSImage-v1.0.0.zip`，解压后打开 `index.html`。也可以从源码构建，使用 Python 3.10 或更新版本，只需标准库。

```sh
git clone https://github.com/MiniAvatar/TSImage.git
cd TSImage
python build.py
```

打开 `dist/index.html`。检索、筛选和提示词生成都在浏览器里完成。原图、缩略图、海报和 PPT 会按需从官网加载，查看这些图片需要联网。

[公开目录](catalog/)记录了 2,900 篇论文，其中 2,309 篇有图，共 21,410 张。仓库保留出处、图号、图形标签和检索关键词。按完整图注检索请使用[在线版](https://tsimage.miniavatar.top/#gallery)。

## 部署和贡献

将 `dist/` 发布到静态服务器。自托管图片、修改目录和重建索引见[构建说明](catalog/README.md)。欢迎通过 [Issues](https://github.com/MiniAvatar/TSImage/issues) 提交错图、失效链接和论文推荐，附上图号或论文链接即可。

原创代码与绘图模板采用 [MIT](LICENSE) 许可。论文插图、海报和幻灯片等第三方作品的权利归各自权利人，原始出处见图片详情。
