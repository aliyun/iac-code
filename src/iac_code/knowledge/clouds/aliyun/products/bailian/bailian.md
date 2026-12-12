# 百炼（Bailian）ROS 资源参考

百炼是阿里云的大模型服务平台。在原生 ROS 模板中，`ALIYUN::Bailian::Index` 在已有工作空间中创建知识库，承载文档检索、音视频、数据查询与图片问答等场景；`ALIYUN::Bailian::ApiKey` 创建调用百炼服务的 API 密钥（鉴权凭据）。两类资源无属性级相互引用，可在同一模板独立声明。完整属性定义以官方资源 schema 为准；标注「摘要截断/未展开」处使用前经官方资源定义或 `GetResourceType` 核对，不凭记忆补全必填性、枚举或嵌套。

通用写法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)、[参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)与[产品导航](knowledge://clouds/aliyun/products/index.md)。

## 核心选型与关键约束

- 知识库形态 `StructureType`（必填）：`unstructured` 面向文档检索或音视频知识库；`structured` 面向数据查询或图片问答知识库。枚举区分大小写，按官方原值（小写）写入，不凭记忆扩展取值。
- 数据来源 `SourceType`（必填）：`DATA_CENTER_FILE` 导入指定文件，`DocumentIds` 条件必填；`DATA_CENTER_CATEGORY` 导入指定类目中的文件，`CategoryIds` 条件必填。两类 ID 均指向百炼数据中心已存在的对象，由调用方经参数传入，不在模板内硬编码。
- 向量存储 `SinkType`：默认 `BUILT_IN` 由百炼平台托管，无额外实例依赖；`ADB` 复用已有 AnalyticDB for PostgreSQL 实例（本资源不创建实例），须同时提供 `SinkInstanceId`、`SinkRegion`。
- 可选属性仅在用户要求或启用对应能力时写入，不主动补齐可选默认值。查阅顺序：必填属性、数据来源与向量存储的条件必填项、资源依赖与输出引用本页已给出，只用这些内容时无需展开专题；需要切片参数或检索、重排、规格等可选能力（含其条件必填项）时，再按 Index 资源说明中的链接读取对应专题。

## 资源依赖与条件创建

- 工作空间前置：Index 必须创建在已有工作空间中，`WorkspaceId` 必填，经参数（`Ref`）或已有值传入。本页两类资源都不创建工作空间；确需同栈创建时，先经官方 ROS 资源目录核实类型与属性（不得虚构），再用 `Ref` 引用其逻辑 ID 形成隐式依赖。
- ApiKey 与 Index：已核实 schema 中 Index 没有任何属性引用 ApiKey 的输出，默认无创建顺序要求；仅当业务确需 `Ref` 无法表达的先后顺序时，用 `DependsOn` 显式声明（目标必须是已声明资源），不虚构属性级依赖。
- 条件创建：按参数选择是否创建时，在 `Conditions` 中定义条件（如 `{"Fn::Equals": [{"Ref": "<参数名>"}, "<取值>"]}`），资源与引用其输出的 `Outputs` 条目携带同一 `Condition`，避免引用未创建的资源。

## ALIYUN::Bailian::ApiKey（API 密钥）

创建调用百炼服务的鉴权凭据。官方定义：[ALIYUN::Bailian::ApiKey](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bailian-apikey)。

- 无必填属性；已核实可选直属属性仅 `Description`（string，密钥描述）与 `AuthSetModel`（map，鉴权模型配置）。用户未要求可选属性时，`Properties` 可为空对象 `{}`。
- `AuthSetModel` 内部键官方摘要未给出，不得按 API/SDK 参数名推断 ROS 嵌套；工作空间归属等未覆盖字段不得凭记忆断言属性名或必填性（如虚构 `WorkspaceId`），使用前经 `GetResourceType` 或官方资源定义核实，无法确认时如实说明。
- 输出引用：已核实输出属性 `ApiKeyId`、`Key`，如 `{"Fn::GetAtt": ["<ApiKey逻辑ID>", "ApiKeyId"]}`。`Key` 为凭据内容，按最小必要原则评估是否在 `Outputs` 暴露，避免不必要的明文泄露。

## ALIYUN::Bailian::Index（知识库）

在指定工作空间创建知识库。官方定义：[ALIYUN::Bailian::Index](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bailian-index)。

- 必填属性（均位于 `Resources.<逻辑ID>.Properties` 下）：`Name`（1–20 字符，支持中文、英文、数字、下划线 `_`、连字符 `-`、句点 `.`、冒号 `:`）、`SourceType`、`StructureType`、`WorkspaceId`；取值与条件必填补齐见「核心选型与关键约束」「资源依赖与条件创建」。
- 切片策略：未指定 `ChunkMode` 时默认智能分块，五种取值互斥，`ChunkSize`、`OverlapSize`、`Separator` 的必填、生效与忽略规则随模式不同（`regex` 必须配 `Separator`），各模式对照与自检问答见[为知识库选择切片策略](knowledge://clouds/aliyun/products/bailian/index-chunking.md)。
- 检索与重排、向量模型、数据连接、知识场景、结构化配置与企业版规格等可选能力的启用条件与取值边界见[知识库检索、存储与规格配置决策](knowledge://clouds/aliyun/products/bailian/index-capabilities.md)。
- 输出引用：已核实输出属性仅 `Id`，用 `{"Fn::GetAtt": ["<Index逻辑ID>", "Id"]}` 获取；不使用未列入官方输出清单的属性名或凭记忆猜测的别名。

## 易错边界

- 枚举值大小写敏感（如 `StructureType` 为小写 `unstructured`/`structured`），按官方 schema 原值写入，不凭记忆扩展取值。
- `CategoryIds`、`DocumentIds`、`TableIds`、`MetaExtractColumns` 为 list，官方摘要未展开列表项结构，使用前经 `GetResourceType` 或官方页面确认，不凭字段名或 API/SDK 参数推断 ROS 层级。
- 官方摘要截断的约束（检索 TopK 联合上限、`KnowledgeScene` 与 `KnowledgeType` 配对、`OverlapSize` 的上限比较规则等）在对应专题中标注了查询入口，取值前须确认，不在本页推断。
