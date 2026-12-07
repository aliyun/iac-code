# 百炼（Bailian）ROS 资源参考

本页路径：`knowledge://clouds/aliyun/products/bailian/bailian.md`。适用于阿里云百炼原生 ROS 模板（`ROSTemplateFormatVersion: 2015-09-01`）的生成、修改与离线校验，覆盖 `ALIYUN::Bailian::Index`（知识库）与 `ALIYUN::Bailian::ApiKey`（API 密钥）两类资源的用途、属性、依赖与输出。字段、枚举与约束核对自官方提供的离线 GetResourceType 属性摘要（见文末「来源」）；摘要截断或未展开处已显式标注，使用前须查询官方 schema 确认。本页仅支撑模板生成与离线校验，不宣称库存、权限、部署能力或云端运行结果已验证。

## 导航

- [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)：ROS 模板通用最佳实践与函数用法。
- [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数规范（`AssociationProperty`、`Label`、分组）。
- [产品导航](knowledge://clouds/aliyun/products/index.md)：其他产品知识与专题。

## 资源概览

| 资源类型 | 用途 | 已核实输出属性 |
|---|---|---|
| ALIYUN::Bailian::Index | 在指定工作空间创建百炼知识库（索引） | Id |
| ALIYUN::Bailian::ApiKey | 创建百炼 API Key（调用服务的鉴权凭据） | ApiKeyId、Key |

两类资源无属性级相互引用，可在同一模板独立声明；组合用法见「典型场景」。

## 资源关系与前置依赖

- 工作空间前置：`ALIYUN::Bailian::Index` 必须创建在已有工作空间中，`Properties.WorkspaceId` 必填。工作空间不由本页两类资源创建，其 ID 由调用方经参数（`Ref`）或已有值传入，不在模板内硬编码。离线目录未提供百炼工作空间资源类型；确需同模板创建时，先经官方 ROS 资源目录核实类型与属性（不得虚构），再用 `Ref` 引用其逻辑 ID 形成隐式依赖。
- ApiKey 与 Index：按已核实 schema，`Index` 没有任何属性引用 `ApiKey` 的输出，两者不存在属性级依赖，默认无创建顺序要求；仅当业务确需 `Ref` 无法表达的先后顺序时，用 `DependsOn` 显式声明（如 `"DependsOn": "<前置资源逻辑ID>"`，目标必须是已声明资源），不得虚构属性级依赖。
- 数据导入前置：`SourceType` 决定导入方式；`CategoryIds`、`DocumentIds`、`TableIds` 指向数据中心已存在的类目/文件/表，对应 ID 由调用方提供。
- `SinkType=ADB` 时依赖已存在的 AnalyticDB for PostgreSQL 实例（`SinkInstanceId`、`SinkRegion`）。
- 条件创建：需要按参数选择是否创建时，在 `Conditions` 中定义条件（如 `{"Fn::Equals": [{"Ref": "<参数名>"}, "<取值>"]}`），资源与引用其输出的 `Outputs` 条目携带同一 `Condition`，避免引用未创建的资源。

## ALIYUN::Bailian::ApiKey（API 密钥）

用途：创建百炼 API 密钥，作为调用百炼服务的鉴权凭证。

`Resources.<逻辑ID>.Properties` 下已核实直属属性（均可选）：

| 属性 | 类型 | 说明 |
|---|---|---|
| `Description` | string | API 密钥的描述。 |
| `AuthSetModel` | map | 鉴权模型配置，完整路径 `Properties.AuthSetModel`。map 内部键摘要未给出，使用前查官方 schema，不得按 API/SDK 参数名推断 ROS 嵌套。 |

- 摘要未列出必填属性或其他属性；工作空间归属等未覆盖字段不得凭记忆断言属性名或必填性（如虚构 `WorkspaceId`），先经 `GetResourceType` 或官方文档核实，无法确认时如实说明。
- 已核实输出属性：`ApiKeyId`、`Key`。示例：`{"Fn::GetAtt": ["<ApiKey逻辑ID>", "ApiKeyId"]}`。`Key` 为凭据内容，按最小必要原则评估是否在 `Outputs` 暴露，避免不必要的明文泄露。

## ALIYUN::Bailian::Index（知识库）

用途：在指定工作空间创建百炼知识库；`StructureType=unstructured` 面向文档检索或音视频知识库，`structured` 面向数据查询或图片问答知识库。

以下属性均位于 `Resources.<逻辑ID>.Properties` 下。

### 必填属性

| 属性 | 类型 | 约束 |
|---|---|---|
| `Name` | string | 知识库名称，1–20 字符；支持中文、英文、数字、下划线 `_`、连字符 `-`、句点 `.`、冒号 `:` |
| `SourceType` | string | 数据来源类型，枚举：`DATA_CENTER_CATEGORY`（按类目导入文件）、`DATA_CENTER_FILE`（导入指定文件） |
| `StructureType` | string | 知识库类型，枚举（小写，区分大小写）：`unstructured`、`structured` |
| `WorkspaceId` | string | 已有工作空间 ID，知识库创建在该工作空间内，见「资源关系与前置依赖」 |

### 条件必填与联动规则

- `SourceType=DATA_CENTER_CATEGORY` → `CategoryIds`（list）必填；`SourceType=DATA_CENTER_FILE` → `DocumentIds`（list）必填。
- `ChunkMode=regex` → 必须提供 `Separator`（string）；`Separator` 仅在该模式下生效。
- `SinkType=ADB` → `SinkInstanceId`、`SinkRegion`（均 string）必填。
- `RerankMode=custom` → `RerankInstruct`（string）必填。
- `PipelineCommercialType=enterprise` → `PipelineCommercialCu`（integer，1–200）必填。
- `KnowledgeType` 与 `KnowledgeScene` 必须成对提供；`KnowledgeScene` 的合法值依赖 `KnowledgeType`（具体配对摘要未给出，见待确认项）；两者均省略时系统推导默认分类（摘要截断，提示与 `StructureType` 相关，以官方 schema 为准）。
- `OverlapSize` 必须小于 `ChunkSize`；`ChunkSize` 小于 100 时对 `OverlapSize` 另有附加约束（摘要截断，见待确认项）。
- `DenseSimilarityTopK` 与 `SparseSimilarityTopK` 之和存在联合上限约束（摘要截断，见待确认项）。

### 可选属性速查

按能力分组；仅介绍能力与启用条件，仅当用户要求或启用对应能力时写入，生成模板时不主动补齐可选默认值（见「模板生成通用规则」）。

| 分组 | 属性 | 类型 | 取值/范围与默认 |
|---|---|---|---|
| 分块 | `ChunkMode` | string | `regex`/`length`/`h1`/`h2`/`page`；缺省为智能分块 |
| 分块 | `ChunkSize` | integer | [1,6000]，默认 500，单切片最大字符数 |
| 分块 | `OverlapSize` | integer | [0,1024]，默认 100，相邻切片重叠字符数 |
| 分块 | `Separator` | string | 分块分隔符，仅 `ChunkMode=regex` 时生效 |
| 检索 | `DenseSimilarityTopK` | integer | [0,100]，默认 100，向量检索 Top K |
| 检索 | `SparseSimilarityTopK` | integer | [0,100]，默认 100，关键词检索 Top K |
| 重排 | `RerankMode` | string | `qa`（问答场景，默认）/`similar`（相似度场景）/`custom`（自定义指令） |
| 重排 | `RerankInstruct` | string | 自定义重排指令 |
| 重排 | `RerankMinScore` | number | [0.01,1.00]，默认 0.01，仅召回相似度超过该值的切片 |
| 重排 | `RerankModelName` | string | `qwen3-rerank-hybrid`/`qwen3-rerank`/`gte-rerank-hybrid`/`gte-rerank`，默认 `qwen3-rerank` |
| 模型 | `EmbeddingModelName` | string | `text-embedding-v4`/`text-embedding-v3`，默认 `text-embedding-v3` |
| 场景 | `KnowledgeType` | string | `document`/`table`/`image`/`multimedia` |
| 场景 | `KnowledgeScene` | string | `basic_document_qa`/`visual_document_qa`/`lite_document_qa`/`visual_perception_qa`/`basic_table_qa`/`image_qa`/`basic_multimedia_qa` |
| 规格 | `PipelineCommercialType` | string | `standard`（标准版，默认）/`enterprise`（企业版） |
| 规格 | `PipelineCommercialCu` | integer | [1,200]，企业版 RCU 数 |
| 规格 | `PipelineRetrieveRateLimitStrategy` | string | 仅 `downgrade`，默认 `downgrade`，企业版检索限流策略 |
| 存储 | `SinkType` | string | `BUILT_IN`（平台托管，默认）/`ADB`（AnalyticDB for PostgreSQL） |
| 存储 | `SinkInstanceId` | string | 向量存储实例 ID |
| 存储 | `SinkRegion` | string | 向量存储实例所在地域 |
| 导入 | `CategoryIds` | list | 导入的数据中心分类 ID 列表 |
| 导入 | `DocumentIds` | list | 导入的数据中心文件 ID 列表 |
| 导入 | `TableIds` | list | 导入的表 ID 列表 |
| 结构化 | `Database` | string | 结构化知识库的数据库名 |
| 结构化 | `Table` | string | 结构化知识库的表名 |
| 其他 | `Description` | string | 0–1000 字符，知识库描述 |
| 其他 | `EnableHeaders` | boolean | 默认 false，文档解析是否启用 headers |
| 其他 | `EnableRewrite` | boolean | 默认 true，多轮对话改写 |
| 其他 | `ConnectId` | string | 连接 ID，替代已废弃的 `datasourceCode` 参数 |
| 其他 | `MetaExtractColumns` | list | 元数据抽取配置 |

`CategoryIds`、`DocumentIds`、`TableIds`、`MetaExtractColumns` 为 list，官方摘要未展开列表项结构；不得凭字段名或 API/SDK 参数推断 ROS 层级，使用前查 `GetResourceType` 确认。新模板勿用已废弃的 `datasourceCode`。

### 输出（Fn::GetAtt）

- 已核实可用输出属性：`Id`。示例：`{"Fn::GetAtt": ["<Index逻辑ID>", "Id"]}`。
- 不要使用未列入官方输出清单的属性名或凭记忆猜测的别名。

## 易错差异与待确认项

- 枚举值大小写敏感（如 `StructureType` 为小写 `unstructured`/`structured`），按官方 schema 原值写入，不凭记忆扩展取值。
- `datasourceCode` 已废弃，改用 `ConnectId`。
- 摘要截断、取值前必须查官方 schema 的项：`ChunkSize` 小于 100 时 `OverlapSize` 的附加约束；`DenseSimilarityTopK + SparseSimilarityTopK` 之和的上限；`KnowledgeScene` 与 `KnowledgeType` 的具体配对及均省略时的默认推导细节。
- `AuthSetModel` 内部键与 `MetaExtractColumns` 列表项结构未在摘要中给出，不得凭 API/SDK 参数推断 ROS 嵌套。
- `ApiKey` 的工作空间归属等未覆盖字段不得凭记忆断言，须查官方 schema 确认。

## 典型场景：同一模板创建 ApiKey 与知识库 Index

前置：目标工作空间已存在，其 ID 由调用方经参数提供。要点：

1. 声明 `ALIYUN::Bailian::Index`，显式写出四个必填属性；用户未限定属性集合时，按 `SourceType` 取值补齐条件必填的 `CategoryIds` 或 `DocumentIds`，用户明确限定属性集合时以用户限定为准（见「模板生成通用规则」）。
2. 声明 `ALIYUN::Bailian::ApiKey`；无必填属性，仅在用户要求时添加 `Description`/`AuthSetModel`。
3. 依赖显式化：工作空间前置经 `WorkspaceId` 传入；两类资源间无已核实的属性级依赖，仅当业务要求先后顺序时用 `DependsOn` 声明。
4. 输出经 `Fn::GetAtt` 取已声明资源的合法属性（Index 取 `Id`；ApiKey 取 `ApiKeyId`/`Key`）。

最短局部示例（占位符，非完整模板；完整模板还需 `ROSTemplateFormatVersion`、`Parameters` 等；实际逻辑 ID 与参数名以用户指定为准，逐字保留）：

```json
{
  "Resources": {
    "<ApiKeyLogicalId>": {
      "Type": "ALIYUN::Bailian::ApiKey",
      "Properties": {
        "Description": {"Ref": "<DescriptionParam>"}
      }
    },
    "<IndexLogicalId>": {
      "Type": "ALIYUN::Bailian::Index",
      "Properties": {
        "Name": {"Ref": "<NameParam>"},
        "SourceType": {"Ref": "<SourceTypeParam>"},
        "StructureType": {"Ref": "<StructureTypeParam>"},
        "WorkspaceId": {"Ref": "<WorkspaceIdParam>"},
        "DocumentIds": ["<DocumentId>"]
      }
    }
  },
  "Outputs": {
    "<ApiKeyOutput>": {
      "Value": {"Fn::GetAtt": ["<ApiKeyLogicalId>", "ApiKeyId"]}
    },
    "<IndexOutput>": {
      "Value": {"Fn::GetAtt": ["<IndexLogicalId>", "Id"]}
    }
  }
}
```

示例说明：
- `DocumentIds` 因示例假定 `SourceType=DATA_CENTER_FILE` 而条件必填；取 `DATA_CENTER_CATEGORY` 时改用 `CategoryIds`。两者均指向数据中心已存在对象。
- `Description` 为可选属性，仅在用户要求时写入，示例展示经 `Ref` 传参的写法；用户未要求任何可选属性时，ApiKey 的 `Properties` 可为空对象 `{}`。
- 确需 Index 后于 ApiKey 创建时，在 Index 资源上加 `"DependsOn": "<ApiKeyLogicalId>"`；无顺序要求时不写，不虚构依赖。
- 条件创建时，资源与对应 `Outputs` 条目携带同一 `Condition`，条件在 `Conditions` 中定义（见「资源关系与前置依赖」）。
- `Key` 为敏感凭据，按最小必要原则评估暴露；引用目标按「模板生成通用规则」分别核对。

## 模板生成通用规则

- 命名保留：用户明确指定的资源逻辑 ID、参数名与输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页尖括号占位符仅示意结构，不构成命名建议。
- `Ref` 合法目标：已声明资源的逻辑 ID、已声明参数名，或支持的 ROS 伪参数。
- `Fn::GetAtt` 合法目标：仅已声明资源的合法输出属性（Index：`Id`；ApiKey：`ApiKeyId`、`Key`）；参数与伪参数不能作为被取属性的资源。两个运算符的合法目标集合不同，须分别适用、逐项核对，不得合并为同一组合法目标。
- 属性填写：仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；本页可选能力仅供选型，启用条件见各表。用户明确限定属性集合或要求仅使用指定资源与输出时，以用户限定为准逐字落实，不额外添加条件必填属性，未满足的条件必填项可在交付说明中提示；补齐条件必填属性仅适用于用户未限定属性集合的场景。题面文字明确指定的模式、版本或规格必须落到对应 ROS 属性，即使等于服务默认值也显式写入并保留。
- 参数元数据：`AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写，不自行添加。
- 嵌套层级：以 ROS schema 的 `Properties`、配置对象与列表项为准，写明所属资源与完整属性路径；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 保留非目标内容：本页资源约束仅适用于上述两类 Bailian 资源；修改既有模板时不得据此删除或改写其他非目标资源；用户指定的命名与未授权改动的部分必须保留。

## 查询顺序、重试与校验

1. 本页已核实的字段、枚举与条件规则直接使用，无需联网。
2. 未覆盖字段、标注「摘要截断/未展开」的约束或版本差异：先 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`；摘要不够再 `aliyun_doc_search`（ROS 传 `category_id=28850`）；仍不足再 `web_fetch` 官方文档。无法确认时在交付说明中明确标注未确认及应查询的官方目标，不写入未核实的取值、产品范围或部署能力。
3. `GetResourceType` 元数据暂时不可用或 DNS 解析失败：短暂等待后重试同一调用一次；仍失败则如实报告临时失败，不得判定 API 或资源不受支持，也不得凭记忆补全必填性、属性名或取值。可退回本页已核实字段完成模板。
4. 离线校验：写入后回读，确认 JSON 可解析（如 Python `json` 模块）；逐项核对资源类型名、属性键、枚举、条件必填与 `Ref` / `Fn::GetAtt` 表达式是否符合本页及用户约束（资源与参数已声明、属性合法、逻辑 ID 与用户指定一致）；仓库现有模板校验或测试可用时执行。环境可用时按通用流程执行 `aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <模板文件路径>})`（`TemplateURL` 支持本地文件路径）。离线校验通过不等于云端部署、库存、权限或运行时健康已验证。

## 来源

- `ALIYUN::Bailian::Index`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-bailian-index
- `ALIYUN::Bailian::ApiKey`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-bailian-apikey
- 本页字段与约束核对自上述官方资源的离线 GetResourceType 属性摘要；来源 URL 仅记录出处，标注「摘要截断/未提供」处使用前须经官方页面或 `GetResourceType` 确认。