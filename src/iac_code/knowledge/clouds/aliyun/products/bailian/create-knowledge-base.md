# 创建知识库：导入、存储与规格

本页整理 `ALIYUN::Bailian::Index` 创建时的配置判断，字段依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bailian-index)；必填属性与核心选型见入口。

## 导入方式与数据前置

- 按选定的 `SourceType` 提供对应 ID 列表：`DATA_CENTER_FILE` 条件必填 `DocumentIds`（list），`DATA_CENTER_CATEGORY` 条件必填 `CategoryIds`（list）。文件与类目须在创建前已存在于目标工作空间的数据中心，ID 由调用方经参数传入。
- 结构化知识库（`StructureType=structured`）可经 `TableIds`（list）导入已有表，并用 `Database`、`Table` 指定数据库名与表名。
- `CategoryIds`、`DocumentIds`、`TableIds` 的列表项结构官方摘要未展开，使用前经 `GetResourceType` 确认，不得凭字段名或 API/SDK 参数推断 ROS 嵌套。

## 场景分类

- `KnowledgeType`（`document`/`table`/`image`/`multimedia`）与 `KnowledgeScene` 必须成对提供；`KnowledgeScene` 的合法值依赖 `KnowledgeType`（如文档问答 `basic_document_qa`、表格问答 `basic_table_qa`、图片问答 `image_qa`）。
- 完整配对关系及两者均省略时的默认推导（摘要提示与 `StructureType` 相关）在官方摘要中截断，取值前查官方 schema，不凭记忆配对或扩展取值。

## 向量存储：平台托管还是自有实例

- `BUILT_IN`（默认）：向量存储由百炼平台托管，无额外资源依赖，适合快速打通检索链路。
- `ADB`：使用已有的 AnalyticDB for PostgreSQL 实例，`SinkInstanceId`、`SinkRegion` 条件必填，部署前确认实例就绪。实例是前置资源，不由本资源创建；确需同栈创建时，先经官方 ROS 资源目录核实 AnalyticDB 资源类型，再用 `Ref` 传入实例 ID 与地域形成隐式依赖。

## 规格：标准版还是企业版

- `standard`（默认）无需额外配置；`enterprise` 条件必填 `PipelineCommercialCu`（integer，1–200，企业版 RCU 数）。
- 企业版检索限流策略 `PipelineRetrieveRateLimitStrategy` 当前仅 `downgrade`（默认值）。

## 连接字段

- `ConnectId`（string）为连接 ID，替代已废弃的 `datasourceCode`；新模板不再使用 `datasourceCode`。

## 最短局部片段

仅示意 `Properties` 结构（占位符，非完整模板；逻辑 ID 与参数名以任务要求为准）：

```json
"Properties": {
  "Name": {"Ref": "<NameParam>"},
  "SourceType": {"Ref": "<SourceTypeParam>"},
  "StructureType": {"Ref": "<StructureTypeParam>"},
  "WorkspaceId": {"Ref": "<WorkspaceIdParam>"},
  "DocumentIds": {"Ref": "<DocumentIdsParam>"}
}
```

片段假定 `SourceType=DATA_CENTER_FILE`，故带 `DocumentIds`；取 `DATA_CENTER_CATEGORY` 时改用 `CategoryIds`。
