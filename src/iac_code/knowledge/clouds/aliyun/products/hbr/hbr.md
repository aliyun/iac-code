# 云备份服务（HBR）

本页地址：`knowledge://clouds/aliyun/products/hbr/hbr.md`。

适用范围：阿里云资源编排服务（ROS）中云备份服务 HBR（Hybrid Backup Recovery）的模板编写与离线校验，覆盖资源 `ALIYUN::HBR::Vault`（创建备份仓库）与数据源 `DATASOURCE::HBR::Vault`（查询备份仓库），不代表 HBR 全部资源范围。字段、枚举与约束以文末官方来源为准。本页资源约束仅适用于上述 HBR 类型，修改模板时不得据此删除或改写其他既有的非目标资源；本页仅支撑模板生成与离线语法校验，不宣称云端库存、权限、部署或运行时健康已验证。

本页同时覆盖资源 `ALIYUN::HBR::RestoreJob`（基于既有备份仓库中的备份快照发起恢复任务），其约束仅适用于该资源本身；上述适用边界与离线校验边界对该资源同样成立，详见下文对应章节。

## 导航

- 资源关系与典型场景
- ALIYUN::HBR::Vault 属性与约束
- DATASOURCE::HBR::Vault 属性与约束
- 输出属性（Fn::GetAtt）
- ALIYUN::HBR::RestoreJob 属性与约束
- RestoreJob 完整示例（基于既有备份仓库发起恢复）
- 引用与命名通用规则
- 查询顺序与重试
- 必要校验
- 官方来源

相关 Wiki 页面（绝对 `knowledge://` 地址）：

- [产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：通用模板结构、条件部署与校验链路
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty`、`Label` 与参数分组等参数元数据

## 资源关系与典型场景

- `ALIYUN::HBR::Vault`：创建备份仓库，输出属性包含 `VaultId`。
- `DATASOURCE::HBR::Vault`：按 `VaultId` 查询单个已存在的备份仓库；只读数据源，不创建云端资源。数据源同样声明在 `Resources` 中，可携带 `Condition`；其 `Properties` 是查询入参，查询结果通过 `Fn::GetAtt` 获取。
- 典型场景（常见组合，非强制要求）：在同一 ROS 模板中创建备份仓库，并通过数据源查询该仓库——数据源的 `Properties.VaultId` 通过 `Fn::GetAtt` 引用仓库资源的 `VaultId` 输出，形成依赖。最短局部示例（尖括号内为占位符，实际模板必须逐字使用用户指定的逻辑 ID 与参数名；非完整模板）：

```json
{
  "Resources": {
    "<VaultLogicalId>": {
      "Type": "ALIYUN::HBR::Vault",
      "Properties": {
        "VaultName": { "Ref": "<VaultNameParameter>" },
        "VaultType": { "Ref": "<VaultTypeParameter>" }
      }
    },
    "<DatasourceLogicalId>": {
      "Type": "DATASOURCE::HBR::Vault",
      "Properties": {
        "VaultId": { "Fn::GetAtt": ["<VaultLogicalId>", "VaultId"] }
      }
    }
  }
}
```

- 仓库 ID 也可由调用方以 String 参数提供，数据源 `VaultId` 写作 `{"Ref": "<ParameterLogicalId>"}`。
- 离线官方摘要未提供 `ALIYUN::HBR::Vault` 的 `Ref` 返回值；如需以 `Ref` 直接获取仓库 ID，先核对官方文档，优先使用已核实的 `Fn::GetAtt` 取 `VaultId`。
- `ALIYUN::HBR::RestoreJob`：基于既有备份仓库（`VaultId`）中的备份快照（`SnapshotId`）发起恢复任务，把数据恢复到目标客户端或目标 ECS 实例。恢复任务不创建仓库、快照、客户端或实例：这些对象须已存在，其 ID 由调用方以参数提供；仓库 ID 也可在同模板内通过 `Fn::GetAtt` 引用 `ALIYUN::HBR::Vault` 资源的 `VaultId` 输出，形成依赖。属性约束、环境前提与完整示例见下文“ALIYUN::HBR::RestoreJob 属性与约束”。

## ALIYUN::HBR::Vault 属性与约束

以下属性均为该资源 `Properties` 下的直接属性：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `VaultName` | string | 必填 | 备份仓库名称，长度 1–64 字符 |
| `VaultType` | string | 必填 | 枚举：`STANDARD`（标准备份仓库）、`OTS_BACKUP`（Tablestore 备份仓库）；不得写入其他取值 |
| `Description` | string | 可选 | 仓库描述，长度 0–255 字符 |
| `EncryptType` | string | 可选 | 源数据加密方式，枚举：`HBR_PRIVATE`、`KMS`；仅当 `VaultType` 为 `STANDARD` 或 `OTS_BACKUP` 时有效 |
| `KmsKeyId` | string | 条件必填 | KMS 中创建的用户主密钥（CMK）ID 或密钥别名；`EncryptType` 取 `KMS` 时必填（见下方截断说明） |
| `RedundancyType` | string | 可选 | 数据冗余类型，枚举：`LRS`（本地冗余存储）、`ZRS`；`ZRS` 的完整语义在摘要中截断，以官方文档为准 |
| `ResourceGroupId` | string | 可选 | 资源组 ID |
| `Tags` | list | 可选 | 资源标签，最多 20 项；列表项结构以官方 schema 为准 |
| `VaultStorageClass` | string | 可选 | 仓库存储类型，取值仅 `STANDARD`（标准存储），不要虚构其他存储类型 |

条件规则与截断说明：

- `EncryptType` 仅在 `VaultType` 为 `STANDARD` 或 `OTS_BACKUP` 时有效（官方摘要该句截断于 `OTS_BACKU`，按已核实的 `VaultType` 枚举补全）。
- `KmsKeyId` 与 `EncryptType` 联动：取 `KMS` 时必须提供 `KmsKeyId`，`HBR_PRIVATE` 不需要。摘要中该必填条件句在 `EncryptType parameter t…` 处截断，可确认原句意为仅当 `EncryptType` 取特定值时必填；结合已核实的 `EncryptType` 枚举（`HBR_PRIVATE`、`KMS`），条件指向 `KMS`；需要精确边界时交付前核对官方页面，未确认前不写入其他触发条件。
- `Tags` 列表项结构未在摘要中提供：不得凭字段名或 API/SDK 参数推断 ROS 层级，编写前查询目标官方 schema（ROS `GetResourceType` 或官方文档）确认。
- 本页未覆盖的字段或版本差异同样先查官方 schema；无法确认时在交付说明中注明，不臆造取值、枚举或嵌套层级。

## DATASOURCE::HBR::Vault 属性与约束

以下属性均为该数据源 `Properties` 下的直接属性（查询入参）：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `VaultId` | string | 必填 | 待查询备份仓库的 ID |
| `RefreshOptions` | string | 可选 | 栈更新时数据源的刷新策略，枚举：`Always`、`Never`；摘要可确认 `Never` 为从不刷新数据源（该说明句在摘要中截断），`Always` 的说明未在摘要中给出，完整语义以官方文档为准 |

注意：`VaultId` 既是查询入参（`Properties.VaultId`）又是输出属性；发起查询填写 `Properties.VaultId`，读取结果使用 `Fn::GetAtt`，二者不可混淆。

## 输出属性（Fn::GetAtt）

按离线官方摘要，资源与数据源提供同一组输出属性（共 28 项），`Fn::GetAtt` 的属性名必须与下列拼写完全一致：

BackupPlanStatistics、BytesDone、CreateTime、Dedup、Description、IndexAvailable、IndexLevel、IndexUpdateTime、LatestReplicationTime、PaymentType、RedundancyType、Replication、ReplicationProgress、ReplicationSourceRegionId、ReplicationSourceVaultId、ResourceGroupId、Retention、SearchEnabled、SourceTypes、StorageSize、Tags、TrialInfo、UpdatedTime、VaultId、VaultName、VaultStatusMessage、VaultStorageClass、VaultType。

常用输出：`VaultId`（仓库 ID，数据源引用与模板输出的关键属性）、`VaultName`、`VaultType`、`Description`、`RedundancyType`、`ResourceGroupId`、`VaultStorageClass`、`StorageSize`、`CreateTime`、`UpdatedTime`、`VaultStatusMessage`、`Tags`。各属性的含义与类型以官方文档为准；拼写与大小写必须一致（如 `VaultId`，不是 `VaultID`）。

以上 28 项输出仅适用于 `ALIYUN::HBR::Vault` 与 `DATASOURCE::HBR::Vault`；`ALIYUN::HBR::RestoreJob` 的输出属性（`ErrorMessage`、`RestoreId`、`RestoreType`、`SourceType`、`Status`）单独见其资源章节，不得跨资源混用。

## ALIYUN::HBR::RestoreJob 属性与约束

`ALIYUN::HBR::RestoreJob` 基于既有备份仓库（`VaultId`）中的备份快照发起一次恢复任务；它不创建备份仓库，也不产生新的备份。本资源的输出属性单独列于下文。

适用环境条件（依据离线官方摘要；本页不验证云端运行时状态）：

- `VaultId` 对应的备份仓库须已存在，且其中有可恢复的备份快照；`SnapshotId` 指定要恢复的备份快照 ID。仓库可由同一模板中的 `ALIYUN::HBR::Vault` 创建（`VaultId` 用 `Fn::GetAtt` 取其 `VaultId` 输出，形成依赖），也可以是调用方以 String 参数提供的既有仓库。
- 源端由 `SourceType` 决定：取 `FILE` 时应提供源备份客户端 ID（`SourceClientId`），取 `ECS_FILE` 时应提供源 ECS 实例 ID（`SourceInstanceId`）。
- 目标端由 `RestoreType` 决定：取 `FILE` 时应提供目标客户端 ID（`TargetClientId`），取 `ECS_FILE` 时应提供目标 ECS 实例 ID（`TargetInstanceId`）；`TargetPath` 指定恢复目的地路径，且仅当 `RestoreType` 为 `ECS_FILE` 时有效。
- 上述快照、客户端与实例须已存在且可由 ID 定位；恢复任务模板不负责创建它们，本页也不验证其云端可用性与权限。

以下属性均为该资源 `Properties` 下的直接属性；离线官方摘要将全部 9 项标记为必填（string）：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `RestoreType` | string | 必填 | 恢复类型，枚举：`FILE`、`ECS_FILE`；不得写入其他取值 |
| `SnapshotId` | string | 必填 | 要恢复的备份快照 ID，应指向 `VaultId` 对应仓库中的既有备份快照 |
| `SourceClientId` | string | 必填 | 源备份客户端 ID；官方说明：`SourceType=FILE` 时应提供 |
| `SourceInstanceId` | string | 必填 | 源实例 ID；官方说明：`SourceType=ECS_FILE` 时应提供 |
| `SourceType` | string | 必填 | 源类型，枚举：`FILE`、`ECS_FILE`；不得写入其他取值 |
| `TargetClientId` | string | 必填 | 目标客户端 ID；官方说明：`RestoreType=FILE` 时应提供 |
| `TargetInstanceId` | string | 必填 | 目标实例 ID；官方说明：`RestoreType=ECS_FILE` 时应提供 |
| `TargetPath` | string | 必填 | 恢复目标路径；官方说明：仅当 `RestoreType=ECS_FILE` 时有效 |
| `VaultId` | string | 必填 | 备份所在备份仓库的 ID |

模式条件与编写规则：

- 官方 schema 将九项属性全部标为必填，官方描述同时给出按 `SourceType` / `RestoreType` 的提供与生效条件（见上表），两者须并列理解。生成模板时九项属性均须显式声明（如全部以参数引用提供），不得因某字段“仅在特定模式生效”而省略必填属性；各 ID 的实际取值须与所选模式匹配。
- 源端与目标端的条件基准不同：`SourceClientId`/`SourceInstanceId` 的适用模式看 `SourceType`，`TargetClientId`/`TargetInstanceId` 与 `TargetPath` 的适用模式看 `RestoreType`；两者枚举相同（`FILE`、`ECS_FILE`），但条件不可互相套用。`FILE` 模式下对应端以客户端 ID 定位，`ECS_FILE` 模式下以实例 ID 定位，并以 `TargetPath` 指定恢复目标路径。不要在 `RestoreType=FILE` 时假设 `TargetPath` 生效；本页不验证云端路径的存在性或权限。
- 官方摘要未覆盖的组合（如 `SourceType` 与 `RestoreType` 取值不一致时的行为）以及本资源其他部署模式的条件必选项：先查目标官方 schema（ROS `GetResourceType`）或官方文档确认；无法确认时在交付说明中注明，不臆造条件关系，也不凭 API/SDK 参数推断 ROS 层级或必填性。

输出属性（`Fn::GetAtt`）：`ErrorMessage`、`RestoreId`、`RestoreType`、`SourceType`、`Status`。常用输出为 `RestoreId`（恢复任务 ID，用于模板输出与后续查询）；`Status`、`ErrorMessage` 可用于观察任务状态与错误信息。各属性的含义与类型以官方文档为准，拼写与大小写必须完全一致。

### RestoreJob 完整示例（基于既有备份仓库发起恢复）

场景与适用性：调用方已拥有备份仓库与备份快照，通过九个 String 参数提供全部 ID 与模式取值，发起一次恢复任务。示例为完整的原生 ROS JSON 模板：仅声明一个 `ALIYUN::HBR::RestoreJob` 资源（逻辑 ID `Primary`），显式给出 `Properties`，9 个属性全部通过 `Ref` 引用调用方提供的 String 参数；参数定义不含未要求的 `Default`、`AllowedValues`、条件或额外资源。输出 `PrimaryResult` 的 `Value` 为 `{"Fn::GetAtt": ["Primary", "RestoreId"]}`；`Label` 仅为输出元数据而非新增输出（见“引用与命名通用规则”）。本例中的逻辑 ID、参数名、输出名与表达式均须逐字保留；用户命名与示例不同时，按用户命名逐字替换，不得沿用示例名称。本例仅支撑模板生成与离线语法校验，不代表恢复任务已执行或云端状态已验证。

输入说明（九个参数与资源属性一一对应，均由调用方提供）：

- `PrimaryRestoreType`、`PrimarySourceType`：恢复类型与源类型，取值在 `FILE`、`ECS_FILE` 之内。
- `PrimaryVaultId`、`PrimarySnapshotId`：既有备份仓库 ID 与其中待恢复备份的快照 ID。
- `PrimarySourceClientId`、`PrimarySourceInstanceId`：源端客户端 ID（`SourceType=FILE` 时适用）与源端实例 ID（`SourceType=ECS_FILE` 时适用）。
- `PrimaryTargetClientId`、`PrimaryTargetInstanceId`、`PrimaryTargetPath`：目标端客户端 ID（`RestoreType=FILE` 时适用）、目标端实例 ID 与恢复目的地路径（`RestoreType=ECS_FILE` 时适用，`TargetPath` 仅该模式下有效）。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryRestoreType": { "Type": "String" },
    "PrimarySnapshotId": { "Type": "String" },
    "PrimarySourceClientId": { "Type": "String" },
    "PrimarySourceInstanceId": { "Type": "String" },
    "PrimarySourceType": { "Type": "String" },
    "PrimaryTargetClientId": { "Type": "String" },
    "PrimaryTargetInstanceId": { "Type": "String" },
    "PrimaryTargetPath": { "Type": "String" },
    "PrimaryVaultId": { "Type": "String" }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::HBR::RestoreJob",
      "Properties": {
        "RestoreType": { "Ref": "PrimaryRestoreType" },
        "SnapshotId": { "Ref": "PrimarySnapshotId" },
        "SourceClientId": { "Ref": "PrimarySourceClientId" },
        "SourceInstanceId": { "Ref": "PrimarySourceInstanceId" },
        "SourceType": { "Ref": "PrimarySourceType" },
        "TargetClientId": { "Ref": "PrimaryTargetClientId" },
        "TargetInstanceId": { "Ref": "PrimaryTargetInstanceId" },
        "TargetPath": { "Ref": "PrimaryTargetPath" },
        "VaultId": { "Ref": "PrimaryVaultId" }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Label": "恢复任务 ID",
      "Value": { "Fn::GetAtt": ["Primary", "RestoreId"] }
    }
  }
}
```

## 引用与命名通用规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。
- `Ref` 与 `Fn::GetAtt` 的合法目标不同，须分别核对，不得合并为同一组合法目标：
  - `Ref`：可以引用已声明资源、已声明参数或支持的 ROS 伪参数。
  - `Fn::GetAtt`：只能获取已声明资源的合法输出属性（见上文输出属性列表）；不能把参数或伪参数作为被取属性的资源。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；本页介绍的可选能力（如 `EncryptType`、`RedundancyType`、`Tags`）只在用户需要且满足启用条件时写入。用户明确指定的取值即使等于服务默认值，也应显式写入对应属性。
- 参数定义同样只写用户或任务指定的字段：调用方提供的参数不主动添加未要求的 `Default`、`AllowedValues`、`MinLength`/`MaxLength` 等约束；上文资源属性的长度与枚举约束不自动复制为参数约束，除非用户明确要求。
- 用户指定的命名及未授权改动的部分必须保留；仅使用用户或任务指定的资源与输出，不添加未要求的资源、输出或可选属性。
- 输出的 `Label` 与 `Description` 是元数据而非新增输出：按共享 ROS 最佳实践（[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)）为每个输出定义 `Label`，不违反上一条“仅使用指定资源与输出”的约束；输出的 `Value` 表达式仍须逐字按用户要求编写。
- `AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写。
- 条件分支为通用 ROS 机制：在 `Conditions` 中用 `{"Fn::Equals": [{"Ref": "<ParameterLogicalId>"}, "<LiteralValue>"]}` 定义条件，资源与输出通过 `Condition` 字段挂接同一条件名；用户指定的条件名、参数名与取值须逐字保留。

## 查询顺序与重试

1. 先读本页及本地 `knowledge://` 知识，确认资源类型拼写、必填属性与常用输出。
2. 字段、枚举、条件或输出不确定时，用 `aliyun_api` 查询目标资源 schema：`aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`；若当前环境未暴露 `aliyun_api` 但提供 `aliyun_api_doc` 文档工具，可用其核对同一 schema。ROS 资源类型元数据是全局资源，任查一个地域结果相同，不必遍历地域。
3. 不熟悉的资源类型或使用条件用 `aliyun_doc_search`（ROS 传 `category_id=28850`）；摘要不够时用 `web_fetch` 获取完整官方文档。
4. 当前环境未暴露 `aliyun_api` / `aliyun_doc_search` 等在线工具时，仅用本页已核实的离线知识完成生成与离线核对，并在交付说明中注明未执行在线查询与云端校验；不得因工具不可用而臆造字段或宣称校验已通过。
5. 临时错误（如元数据服务暂不可用、域名解析失败）：短暂等待后对同一调用重试一次；仍失败则报告临时故障，回退到已核实的离线知识继续工作。不得把临时失败当作 API 不支持，也不得据此臆造字段。
6. 校验失败（如 `ValidateTemplate` 返回错误）不是临时错误：分析错误原因，必要时查 `GetResourceType` schema，修复模板后再重试，最多 5 轮；不得反复提交同一份未修复的模板。

## 必要校验

交付前离线核对（不宣称云端部署结果）：

1. 模板为合法 JSON，含 `ROSTemplateFormatVersion`（如 `"2015-09-01"`）。
2. 资源类型拼写与官方一致：`ALIYUN::HBR::Vault`、`DATASOURCE::HBR::Vault`。
3. 必填属性齐全：仓库的 `VaultName`、`VaultType`；数据源的 `VaultId`；条件必填（`EncryptType` 为 `KMS` 时的 `KmsKeyId`）按条件核对。
4. 枚举与范围：`VaultType`、`EncryptType`、`RedundancyType`、`VaultStorageClass`、`RefreshOptions` 取值在允许列表内；名称、描述长度与标签数量不越界。
5. 引用逐项核对：`Ref` 目标为已声明资源、已声明参数或支持的伪参数；`Fn::GetAtt` 目标为已声明资源且属性在其官方输出列表内；用户指定的逻辑 ID 逐字保留。
6. 使用条件时：`Fn::Equals` 的操作数与比较值符合用户要求，资源与输出挂接同一条件名。
7. 数据源查询同模板仓库时，确认 `VaultId` 正确引用仓库资源的 `VaultId` 输出或调用方参数。
8. 仅使用用户指定的资源与输出；参数不含未要求的 `Default`、`AllowedValues` 或长度约束，输出按共享最佳实践定义 `Label`；任务必需但未确认的字段先查官方 schema，无法确认则说明。
9. 有 `aliyun_api` 工具时调用 `aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": "<本地模板文件路径>"})` 做 ROS 语法校验；`TemplateURL` 支持传当前工作目录内的本地文件路径，工具自动读取文件内容，避免把大模板正文直接作为参数传入。工具不可用时执行上述离线 JSON 解析与结构、约束核对，并注明未执行云端校验。校验通过仅证明模板语法与结构正确；不宣称库存、权限、部署或运行时健康已验证。
10. 涉及 `ALIYUN::HBR::RestoreJob` 时另行核对：类型拼写；9 个必填属性（`RestoreType`、`SnapshotId`、`SourceClientId`、`SourceInstanceId`、`SourceType`、`TargetClientId`、`TargetInstanceId`、`TargetPath`、`VaultId`）齐全且逐项引用已声明参数或资源；`RestoreType`、`SourceType` 取值在 `FILE`、`ECS_FILE` 内；源端/目标端标识与模式的配对符合其章节的条件规则（源端看 `SourceType`、目标端看 `RestoreType`）；`Fn::GetAtt` 属性在 RestoreJob 输出列表（`ErrorMessage`、`RestoreId`、`RestoreType`、`SourceType`、`Status`）内，不得套用 Vault/数据源的 28 项列表。

## 官方来源

- `ALIYUN::HBR::Vault`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbr-vault
- `DATASOURCE::HBR::Vault`：https://help.aliyun.com/zh/ros/developer-reference/datasource-hbr-vault
- `ALIYUN::HBR::RestoreJob`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbr-restorejob#concept-1987167
