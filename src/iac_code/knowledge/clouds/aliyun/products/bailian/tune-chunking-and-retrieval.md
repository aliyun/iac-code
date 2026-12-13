# 调优分块与检索效果

本页适用于 `ALIYUN::Bailian::Index` 的可选调优：能力按需启用，未启用时不必显式填写等于默认值的可选项。字段依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bailian-index)。

## 分块策略

- `ChunkMode` 未指定时使用智能分块；可选 `regex`/`length`/`h1`/`h2`/`page`，按文档结构选择。
- `ChunkMode=regex` 时必须同时提供 `Separator`；`Separator` 仅在该模式下生效，其他模式下写入不起作用。
- `ChunkSize` 为单切片最大字符数，1–6000，默认 500；`OverlapSize` 为相邻切片重叠字符数，0–1024，默认 100，且必须小于 `ChunkSize`。`ChunkSize` 小于 100 时对 `OverlapSize` 另有附加约束，官方摘要截断，调小切片前查官方 schema，不凭记忆补全。

## 检索召回

- `DenseSimilarityTopK`（向量相似度召回）与 `SparseSimilarityTopK`（关键词精确匹配召回）各为 0–100，默认 100。两者之和存在联合上限约束，官方摘要截断，同时调大前查官方 schema。
- `RerankMinScore` 为相似度阈值，0.01–1.00，默认 0.01，仅召回相似度超过该值的切片；调高阈值会收紧召回。

## 重排

- `RerankMode`：`qa`（问答场景，默认）、`similar`（相似度场景）、`custom`（自定义指令）；取 `custom` 时必须提供 `RerankInstruct`。
- `RerankModelName` 默认 `qwen3-rerank`，可换 `qwen3-rerank-hybrid`、`gte-rerank-hybrid`、`gte-rerank`；仅在业务要求换模型时显式写入。

## 向量模型与解析开关

- `EmbeddingModelName` 默认 `text-embedding-v3`，另支持 `text-embedding-v4`。
- `EnableHeaders` 默认 false（文档解析是否启用 headers）；`EnableRewrite` 默认 true（多轮对话改写）。仅在业务明确需要改变默认行为时写入。
- `MetaExtractColumns`（list）为元数据抽取配置，列表项结构官方摘要未展开，使用前经 `GetResourceType` 确认，不得凭 API/SDK 参数推断嵌套。
