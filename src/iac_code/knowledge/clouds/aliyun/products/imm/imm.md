# 智能媒体管理（IMM）

本页是智能媒体管理（IMM）的 ROS 模板知识，覆盖 `ALIYUN::IMM::Project` 与 `ALIYUN::IMM::Project2` 两种资源类型，适用于生成与离线校验 IMM 相关原生 ROS JSON 模板。字段、类型与约束依据官方 ROS 资源文档及随任务提供的离线 `GetResourceType` 属性摘要（来源 URL 见文末，仅记录出处，不代表已联网访问）。本页约束仅适用于上述两种类型，不外推到其他产品或资源类型，也不据此删除模板中既有的非目标资源。本页仅覆盖模板生成与离线校验，不宣称云端库存、RAM 权限、部署结果或运行时健康已验证。本页 Wiki 地址：`knowledge://clouds/aliyun/products/imm/imm.md`。

## 导航

- 查阅顺序与离线处置
- 资源选型与易错差异
- ALIYUN::IMM::Project 属性与输出
- ALIYUN::IMM::Project2 属性与输出
- ALIYUN::IMM::Project2 完整模板示例
- 引用与输出规则（Ref 与 Fn::GetAtt）
- 命名与属性填写规则
- 典型场景：创建项目并导出项目标识
- 条件控制与输出引用最小片段
- 校验与验收
- 官方来源

## 查阅顺序与离线处置

1. 优先使用本页已核对字段。本页未覆盖的字段、命名细则或版本差异存疑时，查询目标官方 schema：`aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`；仍无法确认时，在交付说明中注明未确认项，不得臆测填写。
2. 官方 schema 或元数据端点临时不可用时，短暂等待后对同一调用重试一次；仍失败则如实报告临时故障，不得据此认定 API 或属性不受支持，也不得凭记忆补写未核实字段。
3. 在线文档检索或抓取因 DNS 解析失败等网络原因不可用时，不要反复重试网络搜索，改用本页与随任务提供的离线官方摘要；待复核项在交付说明中标注。
4. 不得凭 IMM OpenAPI/SDK 参数名（如 `CreateProject` 的 `ProjectName`）推断 ROS 属性名、必填性或层级；ROS 属性一律以资源文档或 `GetResourceType` 为准。
5. 查询结果异常时先自查再重试：确认 `ResourceType` 字符串拼写与大小写逐字正确（`ALIYUN::IMM::Project` 与 `ALIYUN::IMM::Project2` 是不同类型，不可互相替代），再按第 2 条重试一次；仍查不到目标字段时标注未确认，不得改用另一资源类型或凭 API/SDK 记忆补齐。
6. 模板写盘后先回读再判定：用可用的 Python/Python3 `json` 模块解析落盘文件（如 `json.load`），确认 JSON 合法且落盘内容与预期一致，再按《校验与验收》逐项核对结构、必填属性与引用闭合；写入成功的返回信息不等于模板正确。解析失败时先修复语法再复核字段，语法未通过前不对属性合法性下结论；字段本身存疑仍按第 1–2 条查询官方 schema，不靠反复重写模板试探。

## 资源选型与易错差异

IMM 项目是数据集与媒体处理的管理单元：`DatasetMax*` 属性约束项目下每个数据集的容量，`ProjectMaxDatasetCount` 约束项目内数据集总数（仅 `ALIYUN::IMM::Project2` 提供）。两种类型都用于创建 IMM 项目，但属性集与输出属性不同，不可互换：

| 对比项 | ALIYUN::IMM::Project | ALIYUN::IMM::Project2 |
| --- | --- | --- |
| 必填项目名属性 | `Project`（string） | `ProjectName`（string） |
| 可选能力 | 仅 `ServiceRole` | 数据集/项目配额、`Description`、`TemplateId`、`ServiceRole` |
| Fn::GetAtt 可用输出属性 | `Project` | `ProjectName` |

- 易错点：`ALIYUN::IMM::Project` 的必填属性是 `Project`，不是 `ProjectName`；`ProjectName` 属于 `ALIYUN::IMM::Project2`。OpenAPI `CreateProject` 的参数名恰为 `ProjectName`，极易混淆；属性逐项对照时必须按资源类型分别核对，不得把某一类型的属性名套用到另一类型。
- `ALIYUN::IMM::Project2` 的工作流模板属性名是 `TemplateId`；配额类属性（`DatasetMax*`、`ProjectMaxDatasetCount`）与 `Description`、`TemplateId` 仅属于 `ALIYUN::IMM::Project2`，不得凭 API/SDK 记忆推断或改写 ROS 属性名。
- 选用建议：用户明确指定资源类型时逐字采用，不得互相替代；维护既有模板时不改动资源类型与属性名。未指定时，若需要数据集配额、项目描述或工作流模板配置，选 `ALIYUN::IMM::Project2`，否则可用属性集更简单的 `ALIYUN::IMM::Project`。
- 两者的 `ServiceRole` 均用于授予 IMM 访问其他云资源（如 OSS）的权限；涉及 OSS 访问时需要相应 RAM 角色及授权，角色存在性与授权状态不属于本页离线校验范围。

## ALIYUN::IMM::Project 属性与输出

以下均为该资源 `Properties` 的直接子字段，完整路径为 `Resources.<逻辑ID>.Properties.<属性名>`；当前官方摘要未给出嵌套配置对象或列表项。

| 属性 | 类型 | 必填 | 说明与约束 |
| --- | --- | --- | --- |
| `Project` | string | 必填 | 项目名称。 |
| `ServiceRole` | string | 可选 | 服务角色，授予 IMM 服务访问其他云资源（如 OSS）的权限。默认值为服务默认角色，离线摘要仅可见前缀 `AliyunIMMDefaultRol`（文本被截断）；需要精确角色名时查询官方文档。 |

- `Fn::GetAtt` 可用输出属性：`Project`。
- 来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project#concept-4d9fab8

## ALIYUN::IMM::Project2 属性与输出

以下均为该资源 `Properties` 的直接子字段，完整路径为 `Resources.<逻辑ID>.Properties.<属性名>`；当前官方摘要未给出嵌套配置对象或列表项。

必填属性：

| 属性 | 类型 | 说明与约束 |
| --- | --- | --- |
| `ProjectName` | string | 项目名称。长度 1–128 个字符；允许字符包含字母、数字（完整字符集规则在离线摘要中被截断，使用前以官方文档为准）。 |

可选属性（仅在用户要求或确有配置需要时填写，不主动补齐默认值）：

| 属性 | 类型 | 取值范围 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `DatasetMaxBindCount` | integer | 1–10 | 10 | 每个数据集的最大绑定数。 |
| `DatasetMaxEntityCount` | integer | 1–10000000000 | 10000000000 | 每个数据集的最大元数据实体数。官方标注为预留（reserved）配置，生效说明在离线摘要中被截断；未经官方确认不要填写或依赖其行为。 |
| `DatasetMaxFileCount` | integer | 1–100000000 | 100000000 | 每个数据集的最大文件数。 |
| `DatasetMaxRelationCount` | integer | 1–100000000000 | 100000000000 | 每个数据集的最大元数据关系数。官方标注为预留（reserved）配置，生效说明被截断；未经官方确认不要填写或依赖其行为。 |
| `DatasetMaxTotalFileSize` | integer | 1–90000000000000000 | 摘要截断，待核实 | 每个数据集的文件总大小上限，单位字节；超过上限后无法新增索引。默认值在离线摘要中被截断（可见前缀 `90000000000`），精确默认值以官方文档为准。 |
| `Description` | string | 长度 ≤ 256 | 摘要未给出 | 项目描述。 |
| `ProjectMaxDatasetCount` | integer | 1–1000000000 | 1000000000 | 项目内最大数据集数。 |
| `ServiceRole` | string | — | 摘要未给出 | RAM 角色名称，须将该角色授予 IMM，以允许 IMM 访问其他云资源（如 OSS）；说明在摘要中被截断，细节以官方文档为准。 |
| `TemplateId` | string | — | 可为空 | 工作流模板 ID，可留空。 |

- `Fn::GetAtt` 可用输出属性：`ProjectName`。
- 来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2

### ALIYUN::IMM::Project2 完整模板示例

以下是本页唯一的完整原生 ROS JSON 模板示例。其逻辑 ID、参数名与输出名来自任务公开需求的明确指定，须逐字使用：资源逻辑 ID 为 `Primary`，参数 `PrimaryProjectName`（`Type` 为 `String`），输出 `PrimaryResult`。这组标识仅适用于该公开需求；其他任务必须改用用户实际指定的标识，不得照抄本例名称。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryProjectName": {
      "Type": "String"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::IMM::Project2",
      "Properties": {
        "ProjectName": { "Ref": "PrimaryProjectName" }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": { "Fn::GetAtt": ["Primary", "ProjectName"] }
    }
  }
}
```

输入与适用性说明：

- `PrimaryProjectName` 由调用方提供：`Type` 为 `String`，未设 `Default`，部署时必须传入取值；取值须满足 `ProjectName` 的约束（长度 1–128 个字符，允许字符集完整规则在离线摘要中被截断，使用前以官方文档为准）。
- 资源 `Primary` 显式声明 `Properties`，且仅包含必填属性 `ProjectName`，通过 `{"Ref": "PrimaryProjectName"}` 引用已声明参数；不添加未要求的可选属性或其他资源，也不添加用户未指定的 `AssociationProperty`、`AssociationPropertyMetadata` 等元数据。
- 输出 `PrimaryResult` 使用 `{"Fn::GetAtt": ["Primary", "ProjectName"]}` 获取已声明资源 `Primary` 的合法输出属性 `ProjectName`；不添加其他输出。`Ref` 与 `Fn::GetAtt` 的合法目标按上文引用规则分别核对。
- 适用场景：仅需创建一个 IMM 项目（`ALIYUN::IMM::Project2`）并导出项目名。需要数据集配额、描述、工作流模板或服务角色时，仅在用户要求下按上文可选属性表增补对应字段。本例仅覆盖模板生成与离线校验，不代表云端库存、RAM 权限、部署结果或运行时健康已验证。


## 引用与输出规则（Ref 与 Fn::GetAtt）

两个运算符的合法目标集合不同，必须分别核对，不得合并为同一组合法目标：

- `Ref` 可以引用：模板 `Resources` 中已声明的资源、`Parameters` 中已声明的参数，以及 ROS 支持的伪参数（具体清单以官方 ROS 文档为准）。
- `Fn::GetAtt` 只能获取 `Resources` 中已声明资源的合法输出属性：`ALIYUN::IMM::Project` 用 `Project`，`ALIYUN::IMM::Project2` 用 `ProjectName`。不能把参数或伪参数作为被取属性的资源，也不能获取未在官方输出属性列表中的属性。
- `Outputs` 中引用的资源必须已在模板 `Resources` 中声明，ROS 据此建立输出对资源的依赖；输出值可用 `Ref` 或 `Fn::GetAtt` 表达。
- 资源按条件创建时，引用它的输出应使用同一 `Condition`，避免条件不成立时输出引用未创建的资源。
- 每个资源须显式声明 `Properties` 对象。

## 命名与属性填写规则

- **用户明确指定的资源逻辑 ID 必须逐字保留**：`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的参数名、输出名、条件名等标识同样逐字保留；用户未授权改动的部分必须保留。用户明确指定引用表达式（`Ref` 或 `Fn::GetAtt` 及其目标）时，按用户写法逐字落实，本页示例仅为结构示意，不得以示例写法替代用户明确指定的表达式。本页示例一律使用占位符，不固化任何具体场景的 ID。
- 上一条“示例一律使用占位符”的约定适用于结构示意类局部示例；上文《ALIYUN::IMM::Project2 完整模板示例》属于例外：其 `Primary`、`PrimaryProjectName`、`PrimaryResult` 为公开需求明确指定的标识，按“用户明确指定的标识逐字保留”规则逐字写出，仅限该需求使用，不得推广到其他任务。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动为可选属性补齐默认值；用户明确指定的取值即使等于服务默认值，也要显式写入对应属性。
- 参数与输出的元数据（如 `Description`、`Label`）同样仅在用户明确指定或任务要求时填写，不主动添加；未指定的元数据字段不应出现在交付模板中。
- 可选能力（如 `ALIYUN::IMM::Project2` 的配额属性、`Description`、`ServiceRole`、`TemplateId`）仅作能力介绍并说明启用条件，不代表默认启用。
- 任务必需但本页未确认的字段（含上文标注截断的默认值、命名规则与预留配置说明），应查询目标资源的官方 ROS 文档或 `GetResourceType` schema；仍无法确认时，在交付说明中明确标注未核实。
- 属性层级以官方 ROS schema 为准：不得凭字段名或 API/SDK 参数名推断 ROS 层级；涉及嵌套字段时须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项。
- `AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，仅按用户明确指定的字段和值填写。

## 典型场景：创建项目并导出项目标识

通过 ROS 创建 IMM 项目，并在 `Outputs` 中导出项目标识，供后续媒体处理流程引用。以下为占位符最短局部示例（非完整模板），占位符须替换为用户实际指定的逻辑 ID 与参数名，不得照抄占位符：

```json
{
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "ALIYUN::IMM::Project",
      "Properties": {
        "Project": { "Ref": "<项目名参数>" }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": { "Fn::GetAtt": ["<资源逻辑ID>", "Project"] }
    }
  }
}
```

- `<项目名参数>` 须已在 `Parameters` 中声明（`Type` 为 `String`）；`<资源逻辑ID>` 与 `<输出名>` 按用户指定逐字使用。
- 若改用 `ALIYUN::IMM::Project2`，必填属性改为 `"ProjectName": { "Ref": "<项目名参数>" }`，输出改用 `"Value": { "Fn::GetAtt": ["<资源逻辑ID>", "ProjectName"] }`；两类资源的可用输出属性分别为 `Project` 与 `ProjectName`，不得混用。
- 输出值也可用 `Ref` 引用已声明资源（见上文引用规则），但 `Ref` 的返回值含义以官方资源文档为准；本示例采用离线官方摘要已核实的 `Fn::GetAtt` 输出属性。
- 需要按条件创建时，在 `Conditions` 中用 `Fn::Equals` 比较参数引用与目标值，资源与引用它的输出挂同一 `Condition`。
- 输出引用的资源必须已在模板中声明；示例仅说明结构，不构成产品全局限制。

## 条件控制与输出引用最小片段

针对“按条件创建资源并条件化输出”的常见需求，以下为最小局部片段（非完整模板，不含 `ROSTemplateFormatVersion`，并入完整模板时须补全顶层字段），全部标识为占位符，须替换为用户实际指定的名称；`Fn::Equals` 的函数与操作数顺序按用户明确指定逐项落实：

```json
{
  "Parameters": {
    "<环境参数>": { "Type": "String" },
    "<项目名参数>": { "Type": "String" }
  },
  "Conditions": {
    "<条件名>": { "Fn::Equals": [{ "Ref": "<环境参数>" }, "<目标值>"] }
  },
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "ALIYUN::IMM::Project2",
      "Condition": "<条件名>",
      "Properties": {
        "ProjectName": { "Ref": "<项目名参数>" }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": { "Fn::GetAtt": ["<资源逻辑ID>", "ProjectName"] }
    }
  }
}
```

- `<条件名>` 在 `Conditions` 中声明后，资源与引用它的输出挂同一 `Condition`：条件成立才创建资源，输出也仅在条件成立时求值，避免引用未创建的资源。
- `Condition` 写在资源定义与输出定义的顶层（与 `Type` / `Properties` / `Value` 同级），不属于 `Properties` 内的产品属性。
- `<环境参数>`、`<项目名参数>` 均须已在 `Parameters` 中声明；`<目标值>` 为用户指定的比较值，`Fn::Equals` 操作数顺序不得自行调换。
- 所有参数由调用方提供：任务未要求默认值时不设 `Default`；任务为环境参数明确指定允许取值清单时，在该参数定义内按任务给定顺序声明 `AllowedValues`，不得自行增删取值或调换顺序，条件比较的目标值须取自该清单。
- 用户要求为每个环境值声明条件时，即使某些条件暂未被资源或输出引用，也须逐项写入 `Conditions` 并核对函数与操作数顺序。
- 若资源改用 `ALIYUN::IMM::Project`，必填属性改为 `Project`，输出属性改为 `Project`（见上文对照表）；本片段仅为结构示意，不构成产品全局限制。
- `AllowedValues` 的位置与写法：位于 `Parameters.<环境参数>` 定义内、与 `Type` 同级，形如 `"AllowedValues": ["<值1>", "<值2>"]`（占位符按用户给定取值替换）；`String` 参数的允许值与 `Fn::Equals` 第二操作数都是字符串字面值，用户指定字面值时不得改写为对其他参数的引用。
- 条件名按用户给定的命名规则逐字生成（例如用户规定的“固定前缀 + 环境名”形式），不得自行改名、合并或省略；`Conditions` 条目数须与用户要求覆盖的环境值数量一致。
- 资源与输出的 `Condition` 取值必须是 `Conditions` 中已声明的条件名，拼写与大小写逐字一致；引用条件资源的输出须挂同一条件。条件只控制是否创建与是否求值，不改变属性的必填性：条件资源的 `Properties` 仍须写全必填属性（`ALIYUN::IMM::Project2` 为 `ProjectName`）。
- 输入复核（离线）：环境参数与项目名参数均已在 `Parameters` 中声明且 `Type` 为 `String`；任务未要求默认值时不出现 `Default`；项目名取值须满足 `ProjectName` 的长度约束（1–128 个字符，完整字符集规则以官方文档为准）；`Fn::GetAtt` 的目标资源已声明且属性名属于该类型的可用输出属性。


## 校验与验收

- 模板语法校验：JSON 可解析；`ROSTemplateFormatVersion` 为 `"2015-09-01"`；资源 `Type`、属性名与引用表达式逐项核对。
- 属性逐项对照官方文档：必填属性存在且类型正确（`Project` / `ProjectName` 均为 string）；填写的可选属性取值在上表范围与长度约束内；不出现文档之外的属性。
- 引用完整性：`Ref` 目标为已声明资源、已声明参数或 ROS 支持的伪参数；`Fn::GetAtt` 目标为已声明资源，且属性名属于该资源类型的可用输出属性列表；输出引用的资源已在模板中声明；条件资源与其输出使用同一条件。
- 条件化模板补充核对：`Conditions` 覆盖用户要求的全部取值，`Fn::Equals` 第一操作数为环境参数的 `Ref`、第二操作数为对应字面值；`AllowedValues` 的取值与顺序与用户给定一致；资源与输出的 `Condition` 指向已声明条件且名称逐字一致（细则见《条件控制与输出引用最小片段》）。
- 命名复核：用户指定的逻辑 ID、参数名、输出名与引用表达式逐字保留。
- 在线 `GetResourceType` 元数据或官方文档可访问时，可用其复核字段；临时不可访问时以离线官方摘要为准，并标注待复核项，不把工具临时故障当作属性不受支持的依据。
- 边界：以上仅覆盖模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 官方来源

- `ALIYUN::IMM::Project`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project#concept-4d9fab8
- `ALIYUN::IMM::Project2`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-imm-project2

URL 仅记录来源出处；本页字段依据随任务提供的离线官方 `GetResourceType` 属性摘要整理。摘要中被截断的默认值、命名规则与预留配置说明已在正文逐项标注，需要精确值时查询对应官方 schema 或文档。