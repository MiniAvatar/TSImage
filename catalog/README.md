# 目录与构建

[atlas.json](atlas.json) 是公开目录。可以用 Python 标准库直接读取。图号在目录、网址、图片路径和色卡里通用。

```python
import json
from pathlib import Path

atlas = json.loads(Path("catalog/atlas.json").read_bytes())
for item in atlas["curated"][:5]:
    paper = atlas["papers"][item["pid"]]
    print(item["id"], paper["title"], paper["url"])
```

| 字段 | 用途 |
| --- | --- |
| `papers` | 用论文 ID 查题名、作者、会刊、年份、任务、PDF 和主图编号 |
| `screening` | 每张图一条记录。用 `pid` 关联论文，用 `page` 找原文页码 |
| `topics`、`marks`、`layouts` | 分别表示图的内容、图形类型和主图构图 |
| `curated`、`displayOrder`、`methodOrder` | 精选顺序及其他视图的排序依据 |
| `publicArt` | 海报、PPT 和作者配图的来源、缩略图及展示路径 |
| `templates` | 绘图示例的输入列、文件名和关联图号 |

在 `screening` 里，`main` 标识方法主图，`keywords` 保存从图注里提取的无序检索词。自有目录可以增加 `cap` 作为完整图注。首页只加载精选与方法主图的索引，图注和出处等详情随浏览按需读取。

- [aliases.json](aliases.json) 每行一组搜索同义词。
- [similar.json](similar.json) 每组列出同一篇论文里画法和内容相近的图，首个图号是默认展示的代表图。点「同篇 +N」可以展开，原图和频次统计都保留。
- [directions.json](directions.json) 按图号提供精选图的构图提示。
- [palettes.json](palettes.json) 保存取样色卡。幻灯片用 `ID@页码` 区分各页。
- [palette.py](../tools/palette.py) 可从单张图或本地媒体目录重新取色。

## 自托管

在仓库根目录执行。默认生成的 `dist/` 可直接交给静态服务器，部署到子路径也可以使用。

```sh
python build.py --dest dist --precompress
```

`--precompress` 额外生成 gzip 文件。[Nginx 示例](../docs/nginx.conf.example) 展示了入口 HTML 和带版本号资源的缓存配置。部署时先上传资源，再切换入口 HTML。

可选的 `--previews previews` 将前 9 张精选图的缩略图放进入口 HTML，每 3 张一批。把方法主图和精选图的 368 像素宽 WebP 放在 `previews/368/`，再把精选图的 580 像素宽版本放在 `previews/580/`。文件名沿用图号，如 `NP129-1.webp`。若 `previews/avif/` 中还有更小的同名 AVIF，首屏优先用它，解码失败时回退到 WebP。

自有媒体目录需要按图号组织。以 `NP129-1` 为例，原图为 `figures/NP129-1.png`，缩略图为 `thumbs/NP129-1.webp`。海报和幻灯片存放在 `present/`，作者图存放在 `related/`，具体路径见 `publicArt` 的 `path` 和 `mini`。

| 场景 | 在仓库根目录执行 |
| --- | --- |
| 使用自己的图片服务器 | `python build.py --img-prefix https://cdn.example.org/tsimage/` |
| 将本地图片复制到独立目录 | `python build.py --media /path/to/media --copy-media --dest dist-local` |
| 在同一磁盘用硬链接预览 | `python build.py --media /path/to/media --link-media --dest dist-preview` |
| 使用自有目录和图片 | `python build.py --ccf my-atlas.json --media /path/to/media --copy-media --dest dist-custom` |
| 只重算一张图的色卡 | `python tools/palette.py --atlas catalog/atlas.json --media /path/to/media --only NP129-1` |

自定义目录请保留相同字段结构，并同步更新论文的 `count`、主图编号、精选顺序和 `summary`。修改后重新构建。不同版本使用独立输出目录可以避免发布旧的索引文件。
