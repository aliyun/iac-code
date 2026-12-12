# 知识库检索、存储与规格配置决策（ALIYUN::Bailian::Index）

返回[百炼（Bailian）ROS 资源参考](knowledge://clouds/aliyun/products/bailian/bailian.md)。本页整理 `ALIYUN::Bailian::Index` 在切片之外的可选能力：何时启用、依赖什么、容易踩什么坑；这些属性均可选，仅在需要对应能力时写入。数据来源与条件必填、向量存储必填字段等选型结论见主入口；切片参数规则见[为知识库选择切片策略](knowledge://clouds/aliyun/products/bailian/index-chunking.md)；属性完整定义以官方资源页为准：[ALIYUN::Bailian::Index](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bailian-index)。标注「摘要截断/未展开」处表示所据官方摘录不完整，取值前经官方页面或 `GetResourceType` 核对，不凭记忆补全。

## 数据导入与连接

- 数据连接用 `ConnectId`（可在数据连接页面的数据连接器卡片上获取）；`datasourceCode` 已废弃，新模板勿用。
- `CategoryIds`、`DocumentIds`、`TableIds`、`MetaExtractColumns` 均为 list；列表项结构未展开时的核对要求与查询入口见主入口「易错边界」。

## 向量存储：托管还是自带 ADB

- 默认 `SinkType=BUILT_IN`：平台托管，无额外资源依赖，适合不想自行维护向量库的场景。
- `SinkType=ADB`：复用已有 AnalyticDB for PostgreSQL 实例（本资源不创建实例），实例 ID 与地域由调用方传入，必填字段见主入口。确需同栈创建 ADB 实例时，先经官方 ROS 资源目录核实对应资源类型，再用 `Ref` 引用形成依赖，不得虚构。

## 检索与重排调优

- 召回数量：`DenseSimilarityTopK`（向量检索）与 `SparseSimilarityTopK`（关键词检索）均 integer，取值 [0,100]、默认 100；两者之和存在联合上限约束（摘要截断），调整前经官方定义核对上限值。
- 重排模式 `RerankMode`：`qa`（问答场景，默认）/`similar`（相似度场景）/`custom`（自定义指令）；选 `custom` 时 `RerankInstruct`（string，自定义重排指令）必填。
- 召回阈值 `RerankMinScore`：number，取值 [0.01,1.00]，默认 0.01，仅相似度超过该值的切片被召回。
- 重排模型 `RerankModelName`：官方 schema 给出 `qwen3-rerank-hybrid`/`qwen3-rerank`/`gte-rerank-hybrid`/`gte-rerank`，默认 `qwen3-rerank`。
- 向量模型 `EmbeddingModelName`：官方 schema 给出 `text-embedding-v4`/`text-embedding-v3`，默认 `text-embedding-v3`。

## 场景分类与结构化知识库

- `KnowledgeType`（官方 schema 取值 `document`/`table`/`image`/`multimedia`）与 `KnowledgeScene` 必须成对提供；`KnowledgeScene` 合法值依赖 `KnowledgeType`，具体配对官方摘要未给出。常见示例：`basic_document_qa`、`visual_document_qa`、`lite_document_qa`、`visual_perception_qa`、`basic_table_qa`、`image_qa`、`basic_multimedia_qa`，完整配对以官方定义为准。两者均省略时由系统推导默认分类，推导依据在官方摘要中截断、未给出，取值前查官方 schema 确认。
- `StructureType=structured`（数据查询或图片问答）时用 `Database`、`Table` 指定数据库名与表名，配合 `TableIds` 导入表数据；摘要未标注其条件必填性，使用前核对官方定义。

## 规格与限流

- `PipelineCommercialType`：`standard`（标准版，默认）/`enterprise`（企业版）。
- 选 `enterprise` 时 `PipelineCommercialCu`（integer，[1,200]，企业版 RCU 数）必填，直接影响成本。
- 企业版检索限流策略 `PipelineRetrieveRateLimitStrategy`：官方 schema 取值 `downgrade`，默认 `downgrade`。

## 其他开关

- `Description`：string，0–1000 字符的知识库描述。
- `EnableHeaders`：boolean，文档解析是否启用 headers，默认 false。
- `EnableRewrite`：boolean，多轮对话改写，默认 true。
- `MetaExtractColumns`：元数据抽取配置（list，结构未展开，见「数据导入与连接」）。

## 易错边界与待确认项

- 摘要截断、取值前必须查官方 schema 的项：`DenseSimilarityTopK + SparseSimilarityTopK` 之和的上限；`KnowledgeScene` 与 `KnowledgeType` 的具体配对及均省略时的默认推导细节；`MetaExtractColumns` 与各导入 ID 列表的列表项结构。
- 官方摘要未展开的嵌套不得凭 API/SDK 参数推断；无法确认时如实说明并给出官方查询入口。
