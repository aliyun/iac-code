# 为知识库选择切片策略（ALIYUN::Bailian::Index）

返回[百炼（Bailian）ROS 资源参考](knowledge://clouds/aliyun/products/bailian/bailian.md)。本页面向编写模板时为 `ALIYUN::Bailian::Index` 选择文档切片方式的场景：切片方式决定检索粒度，也决定 `ChunkSize`、`OverlapSize`、`Separator` 哪些必填、哪些生效、哪些传入也被忽略。「传入也不生效」指参数被忽略、不改变切分结果，调参前先确认当前模式。四个属性均为 `Properties` 下可选属性；工作空间、数据导入与向量存储等前置依赖见主入口。规则核对自官方资源定义 [ALIYUN::Bailian::Index](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bailian-index)，不宣称云端运行结果。

## 何时选哪种模式

`ChunkMode` 可能取值 `length`、`page`、`h1`、`h2`、`regex`，五种取值互斥，不支持同时传入多个值；不指定时默认使用智能分块。

- 无明确切分偏好、不想手工调参：省略 `ChunkMode`，用默认智能分块，由系统决定切分；需要确定性切分时显式指定模式。
- 精确控制切片长度与重叠：`length`，严格按指定的 `ChunkSize` 与 `OverlapSize` 切分。
- 以页为自然边界的分页文档：`page`（按页切分）。
- 标题层级清晰的文档：`h1`（按一级标题切分）或 `h2`（按二级标题切分）。
- 有自定义分隔规律的文本：`regex`（按正则切分），必须指定 `Separator`。

## 各模式参数对照（必填 / 生效 / 忽略）

| ChunkMode | 切分依据 | ChunkSize | OverlapSize | Separator |
|---|---|---|---|---|
| `length` | 严格按长度与重叠切分 | 生效，严格按其切分；未传默认 500 | 生效；未传默认 100 | 不支持，传入也不生效 |
| `page` | 按页 | 指定时一并考虑；未传默认 500 | 不支持，传入也不生效 | 不支持，传入也不生效 |
| `h1` | 按一级标题 | 指定时一并考虑；未传默认 500 | 不支持，传入也不生效 | 不支持，传入也不生效 |
| `h2` | 按二级标题 | 指定时一并考虑；未传默认 500 | 不支持，传入也不生效 | 不支持，传入也不生效 |
| `regex` | 按正则 | 指定时一并考虑；未传默认 500 | 不支持，传入也不生效 | 必填，唯一生效模式 |
| 未指定 | 智能分块 | 官方摘录未展开，查官方定义 | 官方摘录未展开，查官方定义 | 不生效（仅 `regex` 生效） |

- `length` 未传入 `ChunkSize`、`OverlapSize` 这两个参数时，系统采用默认值 `ChunkSize=500`、`OverlapSize=100`。
- `page`/`h1`/`h2`/`regex` 下官方表述为「如果指定了 ChunkSize，切分时将一并考虑」，区别于 `length` 的「严格按照」；具体切分行为以官方 Index 文档引用的《创建和使用知识库》与资源定义为准。

## 全局取值约束

- `ChunkSize`（integer）：每个文本切片的最大字符数，取值 1–6000，默认 500；小于 100 时必须同时设置 `OverlapSize`。
- `OverlapSize`（integer）：相邻文本切片的重叠字符数，取值 0–1024，默认 100；官方摘要另有「Must be less than C…」的比较约束，句子在比较对象处截断；比较对象与完整规则使用前经官方资源定义或 `GetResourceType` 核对，不在本页推断。
- `Separator`（string）：切分分隔符，仅 `ChunkMode=regex` 时生效，且该模式下必须提供。

## 易错边界

- 「传入也不生效」意味着参数被忽略：在 `page`/`h1`/`h2` 下调 `OverlapSize` 或 `Separator`、在 `length` 下调 `Separator`、在 `regex` 下调 `OverlapSize` 都不会改变切分结果；按模式只写生效参数，不要误以为调参已生效。
- `regex` 缺 `Separator` 不满足约束；`ChunkSize` 小于 100 而未同时设置 `OverlapSize` 同样不满足。
- 智能分块与 `length` 默认值是两回事：未指定 `ChunkMode` 是智能分块；`length` 未传切片参数才是 `ChunkSize=500`、`OverlapSize=100` 的按长度切分。智能分块下 `ChunkSize`/`OverlapSize` 的行为官方摘录未展开，不要套用 `length` 的规则；查官方《创建和使用知识库》文档或资源定义。
- `ChunkMode` 互斥：不能同时传多个值组合策略。

## 可检查问答

1. 按页切分（`page`）时传入 `OverlapSize` 是否生效？——不生效，即使传入也被忽略；`Separator` 同样不生效。
2. `regex` 模式缺 `Separator` 是否满足约束？——不满足，`regex` 必须指定 `Separator`。
3. 未指定 `ChunkMode` 的默认行为？——智能分块，而不是按长度切分。
4. `length` 模式未传 `ChunkSize` 与 `OverlapSize` 时的取值？——默认 `ChunkSize=500`、`OverlapSize=100`。
5. `ChunkSize=50` 且未设置 `OverlapSize` 是否可行？——不可行，`ChunkSize` 小于 100 时必须同时设置 `OverlapSize`。
6. `length` 模式传入 `Separator` 是否生效？——不生效，按长度切分不支持 `Separator`，不能借此自定义分隔。

## 最短局部片段

占位符仅示意 `Properties` 内结构，非完整模板；实际逻辑 ID 与参数名以用户指定为准，完整属性定义见官方资源页。

```json
"ChunkMode": "regex",
"Separator": "<正则分隔符>"
```

```json
"ChunkMode": "length",
"ChunkSize": 80,
"OverlapSize": 20
```
