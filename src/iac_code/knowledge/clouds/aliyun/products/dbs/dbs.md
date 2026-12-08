# DBS（数据灾备DDR）ROS 资源参考

本页覆盖数据灾备DDR（DBS）两类 ROS 资源：`ALIYUN::DBS::Download`（备份下载任务资源）与 `DATASOURCE::DBS::BackupPlan`（备份计划查询数据源），适用于查询已有备份计划、创建备份下载任务的 ROS 原生模板编写。字段依据离线官方 ROS 资源目录与 GetResourceType 属性摘要整理（来源见文末），摘要中被截断的约束条款已在正文逐条标注，使用前应查询官方 schema 确认。本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 导航

- 本页路径：`knowledge://clouds/aliyun/products/dbs/dbs.md`
- 产品知识与专题导航：[knowledge://clouds/aliyun/products/index.md](knowledge://clouds/aliyun/products/index.md)
- ROS 原生模板最佳实践（通用语法、条件与函数）：[knowledge://clouds/aliyun/products/ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)

## 资源关系与依赖

| 类型 | 种类 | 用途 |
|---|---|---|
| `DATASOURCE::DBS::BackupPlan` | 数据源（只读） | 按 `BackupPlanId` 查询**已有**备份计划的详细信息，不创建或修改云端资源 |
| `ALIYUN::DBS::Download` | 资源 | 为已有备份集创建下载任务（下载为 URL 或下载到 OSS），不创建备份计划或备份集，前提是源实例与备份数据已存在 |

- `ALIYUN::DBS::Download` 的属性列表中**没有** `BackupPlanId`，不得虚构对备份计划的直接引用属性。依赖链条为：已有备份计划 → 源实例 → 备份集 → 下载任务。
- 数据源输出 `SourceEndpointInstanceId` 为备份计划源端实例 ID；当下载对象即该源实例（两者指向同一源实例）时，可作为 Download `Properties.InstanceName`（实例 ID）的取值来源，实际对应关系以官方 schema 和真实实例为准。
- 备份集信息不在数据源输出中：具体备份集由 `BakSetId` 标识，需由调用方提供或经 DBS `DescribeBackups` API 查询，不能从该数据源 `Fn::GetAtt` 获取备份集 ID 列表。
- 典型顺序：先用 `DATASOURCE::DBS::BackupPlan` 查询备份计划，再基于查询结果创建 `ALIYUN::DBS::Download`。模板中用 `Fn::GetAtt` 引用数据源输出即自动建立隐式依赖，保证先查询后创建；只有顺序无法用引用表达时才另加 `DependsOn`。该组合不会在栈内新建备份计划或备份集。

## 资源 ALIYUN::DBS::Download

### 属性（Properties）

以下属性均为 `Properties` 下的一级平铺标量字段，离线摘要未给出嵌套配置对象或列表项。

| 属性 | 类型 | 必填 | 说明与约束 |
|---|---|---|---|
| FormatType | string | 必填 | 下载数据的目标格式。枚举：`CSV`、`SQL`、`Parquet`、`Bson`、`qp.xb`。官方摘要对 `Bson` 格式另有适用性说明（原文截断），使用前核对官方文档。 |
| InstanceName | string | 必填 | 实例 ID；可引用数据源输出 `SourceEndpointInstanceId`（见资源关系）。 |
| BakSetId | string | 条件必填 | 备份集 ID，可调用 `DescribeBackups` 查询。摘要标注可选但注明条件必填（原文 "required if the Ba…" 截断），完整触发条件必须经官方 schema 核实，不得猜测，也不得默认其始终可选。 |
| BakSetSize | string | 可选 | 全量备份集大小，单位字节；注意类型为 string。可调用 `DescribeBackups` 查询。 |
| BakSetType | string | 可选 | 下载任务类型。枚举：`full`（下载全量备份集）、`pitr`（下载指定时间点备份集），小写。 |
| DeleteBackupSetInOss | boolean | 可选 | 删除栈时是否删除 OSS 中的备份集。取值 `true`/`false`，默认 `true`。默认行为会随删栈清理备份数据，需提示风险；需要保留时显式设为 `false`。属可选默认值，生成业务模板时不主动写入，除非用户要求。 |
| DownloadAddressDuration | integer | 可选 | 下载目标为 URL 时的链接有效期，单位秒。范围 300–86400，默认 7200。仅在需要自定义链接有效期时设置。 |
| DownloadPointInTime | string | 可选（适用条件截断） | 备份集下载时间点，UNIX 毫秒时间戳；注意类型为 string。完整语义与适用条件在摘要中截断，使用前核实官方 schema。 |
| TargetType | string | 可选 | 下载目标类型。枚举：`OSS`、`URL`，大写。 |
| TargetBucket | string | 条件必填 | 存储备份集的 OSS Bucket 名称；`TargetType=OSS` 时必填。官方摘要尾部附加说明截断（"Make …"），使用前核实。 |
| TargetOssRegion | string | 条件必填 | OSS Bucket 所在地域；`TargetType=OSS` 时必填。 |
| TargetPath | string | 条件必填 | 备份集下载的目的路径；`TargetType=OSS` 时必填。 |

### 条件约束汇总

- `TargetType=OSS`：`TargetBucket`、`TargetOssRegion`、`TargetPath` 三者均必填。
- `TargetType=URL`：`DownloadAddressDuration` 生效，取值须落在 300–86400 秒（默认 7200）。
- 时间点下载（`BakSetType=pitr`）与 `DownloadPointInTime`（UNIX 毫秒时间戳，string）指定时间点的语义对应；该字段是否条件必填及完整适用条件在摘要中截断，使用前经官方 schema 核实，不得臆断触发条件。
- `BakSetId`：条件必填，触发条件在离线摘要中截断，须核对官方文档，不得凭字段名推断。

### 输出（Fn::GetAtt 的合法目标）

可用输出：`BakSetId`、`DownloadAddressInfo`、`InstanceName`、`TaskId`。

- `TaskId`：下载任务 ID，常用于栈 Outputs 或后续任务查询。
- `DownloadAddressInfo`：下载地址信息；内部结构未在离线摘要中给出，需要其子字段时查询官方 schema，不得凭字段名推断嵌套层级。
- `BakSetId`、`InstanceName`：任务对应的备份集与实例。

## 数据源 DATASOURCE::DBS::BackupPlan

### 属性（Properties）

以下属性均为 `Properties` 下的一级字段，离线摘要未给出嵌套配置对象。

| 属性 | 类型 | 必填 | 说明与约束 |
|---|---|---|---|
| BackupPlanId | string | 必填 | 待查询备份计划的 ID，必须指向已有备份计划。 |
| RefreshOptions | string | 可选 | 栈更新时数据源的刷新策略。枚举：`Always`、`Never`；`Never` 表示栈更新时从不刷新该数据源（原文截断）。完整语义与默认值以官方 schema 为准。 |

### 输出（Fn::GetAtt 的合法目标）

- 计划标识与基础信息：`BackupPlanId`、`BackupPlanName`、`BackupGatewayId`、`DatabaseType`、`InstanceClass`、`PaymentType`、`ResourceGroupId`、`CreateTime`
- 备份策略：`BackupMethod`、`BackupObjects`、`BackupPeriod`、`BackupRetentionPeriod`、`BackupStartTime`、`BackupStorageType`、`EnableBackupLog`、`DuplicationArchivePeriod`、`DuplicationInfrequentAccessPeriod`
- 源端信息：`SourceEndpointDatabaseName`、`SourceEndpointInstanceId`、`SourceEndpointInstanceType`、`SourceEndpointRegion`、`SourceEndpointSid`、`SourceEndpointUserName`
- 跨账号备份：`CrossAliyunId`、`CrossRoleName`
- 存储：`OssBucketName`

仅以上属性可作为该数据源 `Fn::GetAtt` 的合法目标；不得引用未列出的输出（如 `BakSetId`、`TaskId` 或备份集 ID 列表）。常用输出：

- `SourceEndpointInstanceId`：源端实例 ID，在「同一源实例」条件下可作为 `ALIYUN::DBS::Download` 的 `Properties.InstanceName` 取值来源。
- `BackupPlanId`、`BackupPlanName`：备份计划标识与名称，常用于栈 Outputs 回显查询目标。

其余输出字段的语义以官方文档为准。

## 典型场景示例（占位符）

先查询已有备份计划，再基于查询结果创建备份下载任务。`<...>` 均为占位符，不构成命名建议；实际生成时替换为用户指定的逻辑 ID 与参数名并逐字保留。`<BackupPlanIdParam>`、`<FormatTypeParam>` 为调用方声明的 String 参数。示例仅写入必填属性：

```json
{
  "Resources": {
    "<PlanQueryLogicalID>": {
      "Type": "DATASOURCE::DBS::BackupPlan",
      "Properties": {
        "BackupPlanId": { "Ref": "<BackupPlanIdParam>" }
      }
    },
    "<DownloadTaskLogicalID>": {
      "Type": "ALIYUN::DBS::Download",
      "Properties": {
        "FormatType": { "Ref": "<FormatTypeParam>" },
        "InstanceName": { "Fn::GetAtt": ["<PlanQueryLogicalID>", "SourceEndpointInstanceId"] }
      }
    }
  },
  "Outputs": {
    "<TaskIdOutputLogicalID>": {
      "Value": { "Fn::GetAtt": ["<DownloadTaskLogicalID>", "TaskId"] }
    }
  }
}
```

示例说明：

- 下载目标为 OSS 时显式设置 `TargetType=OSS`，并同时补充条件必填的 `TargetBucket`、`TargetOssRegion`、`TargetPath`；URL 下载可用 `DownloadAddressDuration` 控制链接有效期。
- 需要指定具体备份集时另行提供 `BakSetId`（调用方参数或事先经 `DescribeBackups` 获取），其条件必填规则以官方 schema 核实结果为准；不主动添加其他可选默认值。
- `InstanceName` 取数据源输出 `SourceEndpointInstanceId` 仅适用于「下载对象即计划源端实例」的场景，该场景选择不是产品的全局限制。`InstanceName` 也可直接 `Ref` 调用方提供的 String 参数（实例 ID 由调用方给出）；两种写法均有效，以用户明确指定的引用方式为准。
- 示例仅说明模板结构与引用关系，不表示已验证部署、库存、权限或云端运行结果；实际取值由调用方按真实环境提供。

## 通用模板编写规则

- **用户指定命名与引用逐字保留**：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用本页示例名称替代。用户明确指定的引用表达式（`Ref` / `Fn::GetAtt` 及其目标参数、资源与属性）必须逐项照写；本页示例的引用写法只是一种有效模式，不得覆盖用户指定的引用方式。禁止固化测试题 ID 不代表可以忽略当前用户的命名要求。
- **Ref 与 Fn::GetAtt 合法目标不同，不得混同**：`Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数（如 `ALIYUN::StackId`）；`Fn::GetAtt` 只能获取已声明资源（含数据源资源）的合法输出属性，属性须在该资源的输出列表内，不能把参数或伪参数作为被取属性的资源。
- **仅补充必要属性**：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 `DeleteBackupSetInOss`、`DownloadAddressDuration` 的默认值）；用户以文字明确指定的取值（含资源模式、版本或规格）必须落实到对应 ROS 属性，即使等于服务默认值也显式写入。可选能力可介绍并说明启用条件，仅在用户要求或场景需要时引入。
- **显式 Properties**：每个资源显式声明 `Properties` 对象。
- **保留未授权改动部分**：用户指定的命名及未授权改动的部分必须保留。本页资源约束仅适用于上述两个类型，不得据此删除模板中既有的其他非目标资源。
- **未确认字段先查证**：任务必需但本页未覆盖或标注截断的字段，生成时查询目标官方 schema（ROS `GetResourceType`，`ResourceType` 取 `ALIYUN::DBS::Download` 或 `DATASOURCE::DBS::BackupPlan`）或官方文档；仍无法确认时在交付说明中写明，不得虚构取值、约束或依赖。

## 易错差异

- ROS 属性名以官方 schema 为准，不得从 DBS OpenAPI/SDK 参数名推断：备份集字段是 `BakSetId`，不是 `BackupSetId`。
- `FormatType` 枚举不含 `JSON`；合法值仅为 `CSV`、`SQL`、`Parquet`、`Bson`、`qp.xb`。
- 离线官方摘要未列出 `BackupSetJobId`、`DownloadTaskName`、`TargetPathType` 等属性，未经 schema 核实不得凭记忆添加。
- 枚举大小写敏感：`BakSetType` 为小写 `full`/`pitr`；`TargetType` 为大写 `OSS`/`URL`；`RefreshOptions` 为 `Always`/`Never`。
- 本页两个资源的属性均为平铺字段；遇到未列出的嵌套字段时查询官方 schema，并写明所属资源与完整属性路径，区分 Properties、配置对象与列表项，不得凭字段名或 API/SDK 参数推断 ROS 层级。

## 离线校验要点

1. 模板可解析为 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`。
2. 所有 `Ref` / `Fn::GetAtt` 目标均已声明；`Fn::GetAtt` 属性在本页对应资源的输出列表内。
3. 必填属性齐全：`ALIYUN::DBS::Download` 的 `FormatType`、`InstanceName`；`DATASOURCE::DBS::BackupPlan` 的 `BackupPlanId`。
4. 条件组合完整：`TargetType=OSS` 时 `TargetBucket`、`TargetOssRegion`、`TargetPath` 三者齐备；`BakSetId` 按核实后的条件必填规则提供。
5. 枚举字段取值在枚举范围内；`DownloadAddressDuration` 如填写，为 300–86400 的整数。

## 查证顺序与重试

1. 先读本页面与共享 Wiki 导航，获取已核实的字段与约束；通用模板语法查 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
2. 属性、枚举或条件必填不确定时 → 查询 ROS `GetResourceType` 元数据：`aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`；环境仅提供 `aliyun_api_doc` 时可尝试 `aliyun_api_doc(product="ROS", action="GetResourceType", detail="full")`，工具可用性视环境而定。
3. 仍不足时 → `aliyun_doc_search`（ROS 传 category_id=28850）→ `web_fetch` 官方文档。
4. 先区分失败类型再决定是否重试：工具未注册于环境可用工具列表时，属环境能力边界而非临时故障，不做重试，直接走离线回退；工具已提供但调用报「临时不可用」、超时或名称解析失败时，短暂等待后对同一调用原样重试一次，仍失败则报告临时故障并回退。回退后以本页离线知识与任务明确给出的约束继续交付，并按「离线校验要点」完成离线校验。不得把临时故障当作 API 不支持，更不得凭记忆虚构 schema；回退后仍未确认的字段按「未确认字段先查证」规则处理。
5. 离线摘要中截断的条款（`Bson` 适用性、`BakSetId` 条件必填触发条件、`DownloadPointInTime` 适用条件、`TargetBucket` 尾部说明、`RefreshOptions` 完整语义与默认值、`DownloadAddressInfo` 内部结构）使用前以官方 schema 核实；无法确认时明确说明。

## 官方来源

- ALIYUN::DBS::Download：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dbs-download
- DATASOURCE::DBS::BackupPlan：https://help.aliyun.com/zh/ros/developer-reference/datasource-dbs-backupplan
- 字段约束来自离线官方产品摘要（ROS 资源目录与 GetResourceType 属性摘要），URL 仅记录出处；截断处已在正文标注，未覆盖字段与版本差异应在生成时查询官方 schema。
