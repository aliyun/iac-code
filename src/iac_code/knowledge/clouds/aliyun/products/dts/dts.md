# 数据传输服务 DTS

数据传输服务 DTS（Data Transmission Service）提供数据迁移、数据同步与变更跟踪（订阅）能力。本页面向 ROS 原生模板，整理 `ALIYUN::DTS::Instance` 资源（创建 DTS 实例）与 `DATASOURCE::DTS::MigrationJob` 数据源（按实例 ID 查询迁移作业信息）的用途、属性、依赖与校验要点。页面地址：`knowledge://clouds/aliyun/products/dts/dts.md`。

适用范围：`ROSTemplateFormatVersion` 为 `2015-09-01` 的 ROS 模板中的 DTS 资源编排。字段依据官方 GetResourceType 属性摘要与官方文档核对；摘要截断或未覆盖处已在正文注明，任务依赖被截断内容时按「官方来源」与「查询顺序与重试」查询确认，不得凭记忆或 API/SDK 参数推断 ROS 层级与属性名。本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 导航

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板结构、条件部署、常用函数与 Outputs 规范
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty` 等参数元数据
- [产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)
- 本页章节：资源关系与典型场景；ALIYUN::DTS::Instance 属性；DATASOURCE::DTS::MigrationJob 属性；条件约束与易错差异；模板编写通用规则；查询顺序与重试；必要校验；官方来源。

## 资源关系与典型场景

典型场景：在 ROS 模板中创建 DTS 实例，再用 `DATASOURCE::DTS::MigrationJob` 按实例 ID 查询迁移作业信息，并在 `Outputs` 中引用相关属性。

- `ALIYUN::DTS::Instance`：创建 DTS 实例，按 `Type` 区分迁移（`MIGRATION`）、同步（`SYNC`）、订阅（`SUBSCRIBE`），是产生实际云端资源的类型。
- `DATASOURCE::DTS::MigrationJob`：只读数据源，按 `DtsInstanceId` 查询已有迁移作业信息，不创建或修改任何云端资源。
- 依赖方向：数据源的 `Properties.DtsInstanceId` 必须指向已存在的 DTS 实例。实例在本模板内创建时，用 `Fn::GetAtt` 取实例的输出属性 `InstanceId` 作为取值，ROS 通过引用自动建立隐式依赖（实例先创建，数据源后查询）；实例已存在（栈外）时，可由已声明参数经 `Ref` 传入实例 ID，此时无栈内依赖。确切属性映射与实例 `Type` 的匹配关系以官方 schema 为准（摘要将 `DtsInstanceId` 描述为同步实例 ID，跨类型使用前核对官方文档）。
- 数据源输出（如 `InstanceClass`、`SourceEndpointEngineName`、`DtsInstanceId`）可作为 `Outputs` 的取值来源。
- 两个资源的属性均为 `Properties` 下的平铺字段；摘要未展开嵌套配置对象或列表项（如端点配置），需要时查询官方 `GetResourceType` schema，不得凭字段名推断 ROS 层级。

最短局部示例（占位符仅示意结构，非完整模板；实际逻辑 ID 以用户指定为准，须逐字保留）：

```json
{
  "Resources": {
    "<实例逻辑ID>": {
      "Type": "ALIYUN::DTS::Instance",
      "Properties": {
        "Type": "MIGRATION",
        "InstanceClass": "small",
        "PayType": "PostPaid",
        "SourceRegion": "<源地域ID>",
        "DestinationRegion": "<目的地域ID>"
      }
    },
    "<迁移作业查询逻辑ID>": {
      "Type": "DATASOURCE::DTS::MigrationJob",
      "Properties": {
        "DtsInstanceId": { "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": { "Fn::GetAtt": ["<迁移作业查询逻辑ID>", "DtsInstanceId"] }
    }
  }
}
```

示例中 `SourceRegion`/`DestinationRegion` 为未指定 `JobId` 时的条件必填项；`InstanceClass`、`PayType`、`Type` 取值均来自下方已核实枚举。实例已存在时，`DtsInstanceId` 也可写 `{ "Ref": "<已声明参数名>" }`，由调用方提供实例 ID。本示例仅示意 DTS 属性接线与依赖结构，Outputs、参数元数据等通用模板规范见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md) 与 [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)；用户题面有明确指定时以题面为准。

## 资源：ALIYUN::DTS::Instance

用途：创建 DTS 实例（数据迁移、数据同步或数据订阅）。下列属性均直接位于该资源 `Properties` 下。

### 必填属性

三项均须显式写入 `Properties`：

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `Type` | string | 实例类型。AllowedValues：`MIGRATION`（数据迁移）、`SYNC`（数据同步）、`SUBSCRIBE`（变更跟踪 / 订阅） |
| `InstanceClass` | string | 实例规格。摘要给出的 AllowedValues（文档说明针对数据迁移实例）：`xxlarge`、`xlarge`、`large`、`medium`、`small`、`micro`；`SYNC`/`SUBSCRIBE` 的规格取值须查官方 schema 确认 |
| `PayType` | string | 计费方式。文档规范值：`PrePaid`（预付费 / 包年包月）、`PostPaid`（按量付费）；schema 另接受别名（见下） |

`PayType` 的完整 `AllowedValues`（官方 schema，共 15 个）：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`、`Subscription`、`PrePaid`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE`。生成模板时优先使用文档规范值 `PrePaid` / `PostPaid`，除非用户明确指定其他别名。

### 可选属性与启用条件

仅按需填写，不主动补默认值：

| 属性 | 类型 | 说明与条件 |
| --- | --- | --- |
| `AutoPay` | boolean | 按摘要原文：实例到期时是否自动续费；完整取值与语义在摘要中截断，以官方文档为准 |
| `AutoStart` | boolean | 实例购买后是否自动启动任务；`false`（默认）、`true` |
| `ComputeUnit` | integer | ETL 实例规格，单位 CU；1 CU = 1 vCPU + 4 GB 内存 |
| `DatabaseCount` | integer | PolarDB-X 实例中私有定制 RDS 实例数量；默认 `1`；必填条件在摘要中截断，任务依赖时查官方 schema |
| `DestinationEndpointEngineName` | string | 目标实例数据库引擎；摘要确认 `MySQL`（RDS MySQL 或自建 MySQL），其余枚举截断 |
| `DestinationRegion` | string | 目标实例所在地域 ID；与 `JobId` 二选一（见下） |
| `Du` | integer | DTS 专属集群上任务分配的 DU 数；范围 1–100 |
| `FeeType` | string | 数据订阅（change tracking）实例的计费类型；`ONLY_CONFIGURATION_FEE`、`CONFIGURATION_FEE_AND_DATA_FEE` |
| `InsightModule` | boolean | 是否启用洞察模块 |
| `JobId` | string | 已有任务 ID；指定后无需再指定 `SourceRegion`、`DestinationRegion` 及源/目标端点参数（摘要截断，完整互斥清单查官方 schema） |
| `MaxDu` | integer | DU 上限；仅 Serverless 实例支持；AllowedValues：2、4、8、16、32 |
| `MinDu` | integer | DU 下限；仅 Serverless 实例支持；AllowedValues：1、2、4、8、16、32 |
| `Period` | string | 预付费时长单位；`Month`、`Year`；摘要 Note 写明仅当 `PayType` 为预付费（`PrePaid` 或 `Subscription` 等别名）时须指定，即预付费下条件必填（Note 在 `PayType` 处截断，完整条件以官方 schema 为准） |
| `ResourceGroupId` | string | 资源组 ID |
| `SourceEndpointEngineName` | string | 源实例数据库引擎；摘要确认 `MySQL`，其余枚举截断 |
| `SourceRegion` | string | 源实例所在地域 ID；与 `JobId` 二选一 |
| `SyncArchitecture` | string | 同步拓扑（数据同步场景）；`oneway`（单向，默认）、`bidirectional`（双向） |
| `UsedTime` | integer | 预付费时长；`Period` 为 `Month` 时取 1–9；schema AllowedValues 为 1–9；`Period` 为 `Year` 的文档取值说明截断，需要时查官方文档确认 |

### 输出属性

`Fn::GetAtt` 可用输出：`InstanceId`、`JobId`。摘要未给出 `Ref` 该资源的返回值；需要实例 ID 时使用 `Fn::GetAtt` 取 `InstanceId`。注意输入属性 `JobId`（复用已有任务 ID）与输出属性 `JobId`（新建任务 ID）含义不同。

## 数据源：DATASOURCE::DTS::MigrationJob

用途：按 DTS 实例 ID 查询迁移作业信息（只读数据源，不创建资源）。

属性（直接位于 `Properties` 下）：

| 属性 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `DtsInstanceId` | string | 是 | 目标 DTS 实例 ID（摘要原文描述为 "The ID of the synchronization instance"）。与实例 `Type` 的匹配关系摘要未展开，跨类型使用前核对官方文档 |
| `RefreshOptions` | string | 否 | 栈更新时数据源的刷新策略；AllowedValues：`Always`、`Never`；`Never` 表示栈更新时不刷新（`Always` 的行为说明在摘要中截断） |

`Fn::GetAtt` 可用输出：`CreateTime`、`DestinationEndpointEngineName`、`DestinationSourceEndpointRegion`、`DtsInstanceId`、`InstanceClass`、`PaymentType`、`SourceEndpointEngineName`、`SourceEndpointRegion`。注意输出属性名为 `PaymentType`（非 `PayType`）；`DestinationSourceEndpointRegion` 为官方给定标识，须逐字使用；数据源没有 `InstanceId` 输出，需要实例 ID 时使用 `DtsInstanceId`。

## 条件约束与易错差异

- 地域与任务互斥：`SourceRegion`/`DestinationRegion` 与 `JobId` 二选一；指定 `JobId` 复用已有任务时不再填写地域与端点参数（完整清单以官方 schema 为准）。
- 预付费配套：`PayType` 为预付费时 `Period` 条件必填（摘要 Note 截断，完整条件查官方 schema）；`UsedTime` 为预付费时长，合法值随 `Period` 变化，其必填条件摘要未展开，任务依赖时查官方 schema。
- 规格形态区分：`MinDu`/`MaxDu` 仅 Serverless 实例支持；DTS 专属集群任务用 `Du`（1–100）；两者不可混用。
- 订阅计费：`FeeType` 仅适用于数据订阅（change tracking）实例。
- 名称差异：资源属性 `PayType` 与数据源输出 `PaymentType` 名称不同，不可互换；`JobId` 是任务 ID，不是实例 ID；串联时取实例的 `InstanceId` 传入数据源 `DtsInstanceId`。
- 规格枚举范围：`InstanceClass` 的摘要枚举针对数据迁移实例，其他 `Type` 的规格未核实，使用前查官方 schema。
- 清单外属性：`Fn::GetAtt` 只能使用上方清单或官方 schema 确认的属性；清单之外的属性名（如凭记忆想到的作业状态、作业名称类字段）必须先经 ROS `GetResourceType` 核实，无法确认时在交付中说明，不得写入模板。
- 摘要截断字段（`AutoPay` 取值与语义、`DatabaseCount` 必填条件、端点引擎完整枚举、`Period` 完整条件、`UsedTime` 的 `Year` 取值、`RefreshOptions` 的 `Always` 行为、`JobId` 互斥清单）：任务依赖时先查官方 schema，无法确认则在交付说明中注明，不引入未核实的参数值。

## 模板编写通用规则

- 命名保留：用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本文占位符不构成命名建议。
- 引用目标（两条规则独立，不得合并）：`Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数，引用资源时的返回值因资源类型而异；`Fn::GetAtt` 只能获取已声明资源的合法属性（属性名须在该资源的输出属性清单内），不能把参数或伪参数作为被取属性的资源。
- 最小属性集：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；常用可选能力及其启用条件见上文属性表。用户以文字明确指定的规格、模式或取值，即使等于服务默认值，也要显式写入对应 ROS 属性。
- 题面优先与参数元数据：题面明确指定的逻辑 ID、引用表达式、规格取值优先于知识库示例与技能通用规范，即使示例使用另一种有效写法也按题面输出并逐项回读核对。`AssociationProperty` / `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按题面明确指定的字段和值填写；题面未指定时不主动添加，不得凭记忆编造关联值（「所有参数必须添加 AssociationProperty」类通用要求不得覆盖题面明确约束）。
- 既有模板修改：保留用户指定命名与未授权改动部分；本文资源约束仅适用于涉及的 DTS 资源，不据此删除模板中的其他资源。
- 未确认字段：任务必需但本文未确认的字段，查询目标官方 schema（见「查询顺序与重试」与「官方来源」）；无法确认时明确说明。
- 条件部署：用 `Conditions` + `Fn::Equals` 控制资源是否创建；`Condition` 写在资源或输出定义的顶层（与 `Type` / `Properties` 平级），条件本身在 `Conditions` 中定义。输出引用条件资源时，输出应设置相同 `Condition`，避免引用未创建的资源（通用实践见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)）。

## 查询顺序与重试

1. 先读本参考与随附离线官方知识，获取已核实字段，减少不必要的重复查询。
2. 字段未覆盖或存在版本差异时，查询目标官方 schema：ROS 用 `GetResourceType`，`ResourceType` 传目标类型（如 `ALIYUN::DTS::Instance`）。元数据工具以当前会话实际可用清单为准：共享 Wiki 的 `aliyun_api` 写法在部分环境不存在，此时用 `aliyun_api_doc`（`product="ros"`、`action="GetResourceType"`，入参以工具自身描述为准）。
3. 不熟悉的资源类型 / 属性或场景用法类问题 → `aliyun_doc_search`（ROS 传 `category_id=28850`）。
4. 摘要不足 → `web_fetch` 获取完整官方文档。
5. 重试与降级：当 `GetResourceType` 返回 "temporarily unavailable" 或文档搜索出现域名解析失败（name resolution）时，短等待后对同一调用重试一次；仍失败则报告临时故障，不要判定该 API 或资源类型不受支持；可回退使用本参考已核实字段，并做本地 JSON 解析与结构校验。工具本身不存在（如清单中没有 `aliyun_api`）不是临时故障，不要重试该调用，直接改用可用工具或本地校验。不要循环重试同一搜索，更不得转而凭记忆编造属性。

## 必要校验

- 模板 JSON 可解析，`ROSTemplateFormatVersion` 为 `2015-09-01`。
- 逐项核对引用目标（两条规则分别核对，不得合并）：`Ref` 指向已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 只能指向已声明资源，且属性名在该资源的输出属性清单内，不得以参数或伪参数作为被取属性的资源。
- 必填属性齐全；枚举、范围与条件约束（预付费配套、Serverless、`JobId` 互斥等）逐项满足。
- 云端 `ValidateTemplate`（共享 Wiki 经 `aliyun_api` / `ros_stack` 调用）仅在相应工具实际可用时执行；工具缺失时用 bash/python 做本地校验：JSON 可解析、版本号、必填属性、枚举与范围、`Ref` / `Fn::GetAtt` 目标逐项断言。本地校验仅证明模板可解析、结构与引用约束满足，未执行云端 `ValidateTemplate` 时不得宣称库存、权限、部署或运行时健康已验证，并在交付说明中如实注明校验范围。

## 官方来源

- `ALIYUN::DTS::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-instance
- `DATASOURCE::DTS::MigrationJob`：https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-migrationjob
- 字段依据编辑器离线提供的官方 GetResourceType 属性摘要（含 AllowedValues 与 Range）；摘要截断处已在正文注明，依赖被截断内容时以上述官方页面为准。
