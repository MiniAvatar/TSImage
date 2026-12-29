# 15 套时序绘图模板

每套模板由一个 Python 脚本、一份模拟 CSV 和对应的 SVG、PDF、PNG 组成。以专家路由为例，在仓库根目录执行

```sh
python -m pip install -r tools/requirements.txt
python tools/templates/probe/routing.py --out output
```

将自己的数据存成相同列名的 UTF-8 CSV，用 `--csv my_data.csv` 指定文件。对自制的模拟数据使用 `--simulated` 标注。每个脚本都支持 `--help`。

| 图形与脚本 | 数据和预览 | 如何替换数据 |
| --- | --- | --- |
| [二维投影与原始波形回查](structure/map.py) | [CSV](structure/map.csv) · [PNG](structure/map.png) · [SVG](structure/map.svg) · [PDF](structure/map.pdf) | 用同一投影得到各样本坐标。给需展示的一对真实与模拟样本相同的 pair 编号，wave 列用空格分隔波形值。 |
| [时空误差场与局部切片](structure/field.py) | [CSV](structure/field.csv) · [PNG](structure/field.png) · [SVG](structure/field.svg) · [PDF](structure/field.pdf) | 每个时间和位置组合一行。输入完整网格。真值和预测必须采用相同的空间坐标与单位。 |
| [频谱峰值与多尺度折叠图](structure/multiscale.py) | [CSV](structure/multiscale.csv) · [PNG](structure/multiscale.png) · [SVG](structure/multiscale.svg) · [PDF](structure/multiscale.pdf) | 每行一个等间隔观测。脚本从输入信号计算频谱和周期矩阵，无需提供模型内部的分解结果。 |
| [注意力矩阵与自相关](probe/attention.py) | [CSV](probe/attention.csv) · [PNG](probe/attention.png) · [SVG](probe/attention.svg) · [PDF](probe/attention.pdf) | 每行一个查询位置，后面依次填入对各个键的注意力权重。自相关使用 value 列。 |
| [逐层输出与分布熵](mechanism/depth.py) | [CSV](mechanism/depth.csv) · [PNG](mechanism/depth.png) · [SVG](mechanism/depth.svg) · [PDF](mechanism/depth.pdf) | 每行对应一个预测步与网络层。其余列用离散取值作表头，单元格填该层读出的 logits。 |
| [代价与收益的配对箭头](compare/cost.py) | [CSV](compare/cost.csv) · [PNG](compare/cost.png) · [SVG](compare/cost.svg) · [PDF](compare/cost.pdf) | 每行一个主干的前后结果。使用统一成本单位，损失越低越好。size 决定气泡面积。 |
| [原始波形与专家路由](probe/routing.py) | [CSV](probe/routing.csv) · [PNG](probe/routing.png) · [SVG](probe/routing.svg) · [PDF](probe/routing.pdf) | 每行一个采样点。token 标明所属词元，highlight 标出要比较的区段，专家列填写路由权重。 |
| [有无文本条件的概率扇形](intervention/context.py) | [CSV](intervention/context.csv) · [PNG](intervention/context.png) · [SVG](intervention/context.svg) · [PDF](intervention/context.pdf) | 每个时刻一行。基线与文本条件使用同一组分位点。两份预测由实际模型给出，脚本负责对照展示。 |
| [常数、错位预测与指标反例](intervention/metrics.py) | [CSV](intervention/metrics.csv) · [PNG](intervention/metrics.png) · [SVG](intervention/metrics.svg) · [PDF](intervention/metrics.pdf) | 提供一段等间隔真实波形。两种基线由脚本生成，指标从当前输入计算。 |
| [单点扰动与预测敏感度](intervention/perturb.py) | [CSV](intervention/perturb.csv) · [PNG](intervention/perturb.png) · [SVG](intervention/perturb.svg) · [PDF](intervention/perturb.pdf) | 每行一个输入位置。delta 记录对该位置的改动，w1 至 wH 是该输入到各预测步的线性权重。 |
| [预测波形与幅度谱](probe/spectrum.py) | [CSV](probe/spectrum.csv) · [PNG](probe/spectrum.png) · [SVG](probe/spectrum.svg) · [PDF](probe/spectrum.pdf) | 每行一个等间隔时刻，包含真值和两组同窗口预测值。保持三列同单位。 |
| [PIT 与区间校准](forecast/calibration.py) | [CSV](forecast/calibration.csv) · [PNG](forecast/calibration.png) · [SVG](forecast/calibration.svg) · [PDF](forecast/calibration.pdf) | 每行是一条样本的概率积分变换值。pit 是把观测值代入预测累积分布后得到的概率。 |
| [长历史与局部预测对照](forecast/detail.py) | [CSV](forecast/detail.csv) · [PNG](forecast/detail.png) · [SVG](forecast/detail.svg) · [PDF](forecast/detail.pdf) | 历史每步一行，预测段每个模型每步一行，保留相同的未来真值和区间水平。 |
| [配对胜率与误差降幅](compare/wins.py) | [CSV](compare/wins.csv) · [PNG](compare/wins.png) · [SVG](compare/wins.svg) · [PDF](compare/wins.pdf) | 每个任务的每个模型各一行。模型应在同一批任务上评测，loss 越低越好。 |
| [消融收益的分裂小提琴](compare/gain.py) | [CSV](compare/gain.csv) · [PNG](compare/gain.png) · [SVG](compare/gain.svg) · [PDF](compare/gain.pdf) | 每一行记录一个样本、一个组别和一项消融。对同一窗口填写去掉组件与完整模型的损失。 |
