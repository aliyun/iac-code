# 数据传输服务 DTS

数据传输服务 DTS（Data Transmission Service）提供数据迁移、数据同步与变更跟踪（订阅）能力。本页面向 ROS 原生模板，整理 `ALIYUN::DTS::Instance` 资源（创建 DTS 实例）与 `DATASOURCE::DTS::MigrationJob` 数据源（按实例 ID 查询迁移作业信息）的用途、属性、依赖与校验要点。页面地址：`knowledge://clouds/aliyun/products/dts/dts.md`。

本页同时覆盖 `ALIYUN::DTS::ConsumerGroup`（为数据订阅 / 变更跟踪实例创建消费组）的参数约束、依赖接线、输出属性与完整 ROS JSON 示例，并在「模板编写通用规则」给出最小条件控制与输出引用示意。

本页同时覆盖 `DATASOURCE::DTS::JobMonitorRules`（批量查询 DTS 任务的告警 / 监控规则，只读数据源）的适用前提、输入属性、输出与列表项字段层级、完整 ROS JSON 示例与易错差异，见「数据源：DATASOURCE::DTS::JobMonitorRules」。

适用范围：`ROSTemplateFormatVersion` 为 `2015-09-01` 的 ROS 模板中的 DTS 资源编排。字段依据官方 GetResourceType 属性摘要与官方文档核对；摘要截断或未覆盖处已在正文注明，任务依赖被截断内容时按「官方来源」与「查询顺序与重试」查询确认，不得凭记忆或 API/SDK 参数推断 ROS 层级与属性名。本页仅支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 导航

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板结构、条件部署、常用函数与 Outputs 规范
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty` 等参数元数据
- [产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)
- 本页章节：资源关系与典型场景；ALIYUN::DTS::Instance 属性；DATASOURCE::DTS::MigrationJob 属性；条件约束与易错差异；模板编写通用规则；查询顺序与重试；必要校验；官方来源。
- 消费组资源：本页「资源：ALIYUN::DTS::ConsumerGroup」章节（必填属性、依赖接线、输出属性、条件控制与完整 ROS JSON 示例）；最小条件控制与输出引用示意见「模板编写通用规则」。
- 监控规则数据源：本页「数据源：DATASOURCE::DTS::JobMonitorRules」章节（只读批量查询前提、`RefreshOptions` 取值、`DtsJobIds` / `JobMonitorRules` 输出与列表项字段路径、完整 ROS JSON 示例）；与单数类型 `DATASOURCE::DTS::JobMonitorRule` 的差异见「条件约束与易错差异」。

## 资源关系与典型场景

典型场景：在 ROS 模板中创建 DTS 实例，再用 `DATASOURCE::DTS::MigrationJob` 按实例 ID 查询迁移作业信息，并在 `Outputs` 中引用相关属性。

- `ALIYUN::DTS::Instance`：创建 DTS 实例，按 `Type` 区分迁移（`MIGRATION`）、同步（`SYNC`）、订阅（`SUBSCRIBE`），是产生实际云端资源的类型。
- `DATASOURCE::DTS::MigrationJob`：只读数据源，按 `DtsInstanceId` 查询已有迁移作业信息，不创建或修改任何云端资源。
- 依赖方向：数据源的 `Properties.DtsInstanceId` 必须指向已存在的 DTS 实例。实例在本模板内创建时，用 `Fn::GetAtt` 取实例的输出属性 `InstanceId` 作为取值，ROS 通过引用自动建立隐式依赖（实例先创建，数据源后查询）；实例已存在（栈外）时，可由已声明参数经 `Ref` 传入实例 ID，此时无栈内依赖。确切属性映射与实例 `Type` 的匹配关系以官方 schema 为准（摘要将 `DtsInstanceId` 描述为同步实例 ID，跨类型使用前核对官方文档）。
- 数据源输出（如 `InstanceClass`、`SourceEndpointEngineName`、`DtsInstanceId`）可作为 `Outputs` 的取值来源。
- 两个资源的属性均为 `Properties` 下的平铺字段；摘要未展开嵌套配置对象或列表项（如端点配置），需要时查询官方 `GetResourceType` schema，不得凭字段名推断 ROS 层级。
- `ALIYUN::DTS::ConsumerGroup`：为数据订阅（变更跟踪）实例创建消费组，是产生实际云端资源的类型，属性同样为 `Properties` 下的平铺字段；`Properties.SubscriptionInstanceId` 须指向已存在的订阅实例。订阅实例在本模板内由 `ALIYUN::DTS::Instance`（`Type` 为 `SUBSCRIBE`）创建时，用 `Fn::GetAtt` 取实例输出 `InstanceId` 传入，ROS 通过引用自动建立隐式依赖（实例先创建，消费组后创建）；实例已存在（栈外）时由已声明参数经 `Ref` 传入，此时无栈内依赖。其输出属性（`ConsumerGroupID`、`ConsumerGroupName`、`SubscriptionInstanceId`）可作为 `Outputs` 取值来源，详见「资源：ALIYUN::DTS::ConsumerGroup」。
- `DATASOURCE::DTS::JobMonitorRules`：只读数据源，批量查询已存在 DTS 任务（迁移、同步或订阅）的告警 / 监控规则，不创建或修改任何云端资源。环境条件是目标账号与地域下已有配置了监控规则的任务，不要求本模板创建 `ALIYUN::DTS::Instance`；查询结果由输出 `DtsJobIds`（任务 ID 列表）与 `JobMonitorRules`（规则详情列表）返回，详见「数据源：DATASOURCE::DTS::JobMonitorRules」。
- 依赖方向：该数据源官方属性表只列出 `RefreshOptions`（刷新策略），未列出任务 ID、实例 ID 类输入属性，因此与 `ALIYUN::DTS::Instance`、`ALIYUN::DTS::ConsumerGroup` 之间没有栈内引用依赖，已有任务属栈外环境条件。需要按单个任务查询其告警规则时改用单数类型 `DATASOURCE::DTS::JobMonitorRule`（`Properties.DtsJobId` 必填），不要给复数类型补写未核实的过滤属性。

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

## 资源：ALIYUN::DTS::ConsumerGroup

用途：为数据订阅（变更跟踪 / change tracking，实例 `Type` 为 `SUBSCRIBE`）实例创建消费组，设置消费组的用户名与密码，供下游订阅消费客户端接入订阅通道。消费组归属于 `SubscriptionInstanceId` 指定的订阅实例，本资源不创建订阅实例；订阅实例可由 `ALIYUN::DTS::Instance`（`Type` 为 `SUBSCRIBE`）创建，或由调用方提供已有实例 ID。下列属性均直接位于该资源 `Properties` 下（平铺字段，摘要未展开嵌套配置对象或列表项）。

### 必填属性

四项均须显式写入 `Properties`，类型均为 string：

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `ConsumerGroupName` | string | 消费组名称 |
| `ConsumerGroupPassword` | string | 消费组密码；敏感值，经 `NoEcho: true` 的 String 参数传入，不在模板中写死明文，避免在控制台或日志中回显（`NoEcho` 是 `Parameters` 下参数定义内的元数据字段，不是资源属性） |
| `ConsumerGroupUserName` | string | 消费组用户名 |
| `SubscriptionInstanceId` | string | 订阅（变更跟踪）实例 ID，须指向已存在的订阅实例，不是迁移/同步实例 ID，也不是任务 ID `JobId` |

官方摘要未给出上述字段的枚举、范围、长度、字符集或密码复杂度约束，也未列出该资源的可选属性与其他部署模式的条件必选项；任务依赖此类校验时，按「查询顺序与重试」查官方 `GetResourceType` schema 或官方文档确认，不得凭记忆或 API/SDK 参数推断 ROS 层级与属性名。

依赖接线（`Properties.SubscriptionInstanceId`）：

- 订阅实例在本模板内创建：由 `ALIYUN::DTS::Instance`（`Type` 为 `SUBSCRIBE`）创建时，写 `{ "Fn::GetAtt": ["<订阅实例逻辑ID>", "InstanceId"] }` 引用其输出属性，ROS 通过引用自动建立隐式依赖（实例先创建，消费组后创建）。
- 订阅实例已存在（栈外）：由已声明 String 参数经 `{ "Ref": "<已声明参数名>" }` 传入实例 ID，此时无栈内依赖。

### 输出属性

`Fn::GetAtt` 可用输出：`ConsumerGroupID`、`ConsumerGroupName`、`SubscriptionInstanceId`。注意输出名为 `ConsumerGroupID`（末尾 `ID` 全大写），不存在 `ConsumerGroupId` 写法，属性名须与输出清单逐字一致。`ConsumerGroupName`、`SubscriptionInstanceId` 既是输入属性也是输出属性，作为 `Fn::GetAtt` 输出时取的是已创建资源的实际值（只读回显）。摘要未给出 `Ref` 该资源的返回值；需要消费组 ID 时使用 `Fn::GetAtt` 取 `ConsumerGroupID`。

### 条件控制与输出引用

任务要求以模式参数选择部署环境时，按「模板编写通用规则」的「条件部署」与「最小条件控制与输出引用示意」处理：声明必填 String 模式参数并按题面给定顺序设置 `AllowedValues`；按题面要求为每个环境值声明条件（即使某条件未被引用也逐项写入），`Fn::Equals` 操作数顺序按题面指定；`Condition` 写在资源定义顶层（与 `Type` / `Properties` 平级），经 `Fn::GetAtt` 引用该资源的输出设置相同 `Condition`。下方完整示例为不带条件的最小形态；任务要求条件时在其基础上仅增加 `Conditions` 与 `Condition`，不得改变题面指定的逻辑 ID、参数名、输出名与引用表达式。

### 完整 ROS JSON 示例

适用场景：为一个已存在的订阅实例创建单个消费组（订阅实例不由本模板创建，其 ID 由调用方传入）。四个输入均为 String 参数、不设 `Default`、由调用方提供；资源属性逐一 `Ref` 对应参数；唯一输出 `PrimaryResult` 经 `Fn::GetAtt` 取该资源的 `ConsumerGroupID`。本例仅使用指定的资源、属性与输出，不含条件控制：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryConsumerGroupName": { "Type": "String" },
    "PrimaryConsumerGroupPassword": { "Type": "String", "NoEcho": true },
    "PrimaryConsumerGroupUserName": { "Type": "String" },
    "PrimarySubscriptionInstanceId": { "Type": "String" }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::DTS::ConsumerGroup",
      "Properties": {
        "ConsumerGroupName": { "Ref": "PrimaryConsumerGroupName" },
        "ConsumerGroupPassword": { "Ref": "PrimaryConsumerGroupPassword" },
        "ConsumerGroupUserName": { "Ref": "PrimaryConsumerGroupUserName" },
        "SubscriptionInstanceId": { "Ref": "PrimarySubscriptionInstanceId" }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": { "Fn::GetAtt": ["Primary", "ConsumerGroupID"] }
    }
  }
}
```

输入与适用性说明：

- 参数：`PrimaryConsumerGroupName`、`PrimaryConsumerGroupUserName` 为消费组名称与用户名；`PrimaryConsumerGroupPassword` 为消费组密码，设置 `NoEcho: true`，避免密码在模板 / 栈查询中回显；`PrimarySubscriptionInstanceId` 为已有订阅实例的 ID。
- 命名：逻辑 ID `Primary`、四个参数名与输出名 `PrimaryResult` 为本例任务指定的命名，须逐字保留；其他任务以用户指定命名为准，不得套用示例名称（见「模板编写通用规则」）。
- 变体：订阅实例若在同一模板内由 `ALIYUN::DTS::Instance`（`Type` 为 `SUBSCRIBE`）创建，`SubscriptionInstanceId` 可改为 `Fn::GetAtt` 取其实例输出 `InstanceId`；本示例按指定以参数引用接线，不包含其他资源、属性或输出。

官方来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-consumergroup#concept-2044096

## 数据源：DATASOURCE::DTS::MigrationJob

用途：按 DTS 实例 ID 查询迁移作业信息（只读数据源，不创建资源）。

属性（直接位于 `Properties` 下）：

| 属性 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `DtsInstanceId` | string | 是 | 目标 DTS 实例 ID（摘要原文描述为 "The ID of the synchronization instance"）。与实例 `Type` 的匹配关系摘要未展开，跨类型使用前核对官方文档 |
| `RefreshOptions` | string | 否 | 栈更新时数据源的刷新策略；AllowedValues：`Always`、`Never`；`Never` 表示栈更新时不刷新（`Always` 的行为说明在摘要中截断） |

`Fn::GetAtt` 可用输出：`CreateTime`、`DestinationEndpointEngineName`、`DestinationSourceEndpointRegion`、`DtsInstanceId`、`InstanceClass`、`PaymentType`、`SourceEndpointEngineName`、`SourceEndpointRegion`。注意输出属性名为 `PaymentType`（非 `PayType`）；`DestinationSourceEndpointRegion` 为官方给定标识，须逐字使用；数据源没有 `InstanceId` 输出，需要实例 ID 时使用 `DtsInstanceId`。

## 数据源：DATASOURCE::DTS::JobMonitorRules

用途：批量查询 DTS 任务的告警（监控）规则。只读数据源，不创建、修改或删除任何云端资源，也不启动或停止任务；与按单个任务查询的单数类型 `DATASOURCE::DTS::JobMonitorRule` 是两个不同的资源类型。

适用前提与资源选型：

- 环境条件：目标账号 / 地域下已存在 DTS 任务（迁移、同步或订阅）且已配置监控规则；数据源只读取这些既有任务的规则，本模板无需创建 `ALIYUN::DTS::Instance`，也无需消费组。
- 与实例 / 消费组的关系：官方「语法 / 属性」表只列出 `RefreshOptions` 一个输入属性，未列出实例 ID、任务 ID 或消费组参数，因此与 `ALIYUN::DTS::Instance`、`ALIYUN::DTS::ConsumerGroup` 之间不存在栈内引用依赖；已有任务是栈外环境条件，查询结果反映查询时刻的既有配置。
- 按单个任务查询其告警规则：选用单数类型 `DATASOURCE::DTS::JobMonitorRule`，其 `Properties.DtsJobId` 为必填 string、`RefreshOptions` 可选；不要把该类型的 `DtsJobId` 写入复数类型的 `Properties`。
- 查询迁移作业的规格、端点引擎、地域等信息：用 `DATASOURCE::DTS::MigrationJob`（按 `DtsInstanceId` 查询），与本类型的告警规则查询用途不同，输入与输出属性均不可互换。

### 输入属性

官方属性表只给出一个输入属性，直接位于该资源 `Properties` 下（平铺字段，摘要与页面均未展开嵌套配置对象或列表项）：

| 属性 | 类型 | 必填 | 允许更新 | 约束 |
| --- | --- | --- | --- | --- |
| `RefreshOptions` | string | 否 | 是 | 资源栈更新时数据源资源的刷新策略；AllowedValues：`Always`、`Never`。`Never` 表示栈更新时不刷新数据源资源，`Always` 表示栈更新时刷新数据源资源（离线摘要中该取值说明截断，完整语义以官方页面为准）。该字段控制 ROS 数据源在栈更新时的刷新行为，不是 DTS 监控规则本身的配置项 |

- 可选属性按需填写：仅在用户要求或任务明确需要时写入，不主动补齐可选默认值；官方属性表未给出默认值，不要凭记忆为参数或属性填写 `Default`。
- 官方摘要与页面未列出任务 ID、实例 ID、地域、分页或过滤类输入属性。任务确需此类字段时，先按「查询顺序与重试」查 ROS `GetResourceType`（`ResourceType` 传 `DATASOURCE::DTS::JobMonitorRules`）核实属性名、类型与必填性；无法确认时在交付说明中注明，不得写入模板，也不得凭 API/SDK 参数或其他 DTS 类型的字段名推断本类型的 ROS 层级。

### 输出属性

`Fn::GetAtt` 可用输出为下列两个顶层属性，均为列表：

| 输出 | 类型 | 说明 |
| --- | --- | --- |
| `DtsJobIds` | list | 查询到告警规则的迁移、同步或订阅任务 ID 列表 |
| `JobMonitorRules` | list | 告警规则详情列表 |

- 输出名逐字使用 `DtsJobIds`（复数，末尾 `s`），不是 `DtsJobId`，也不是 `JobMonitorRule`，不要与 `DATASOURCE::DTS::MigrationJob` 的 `DtsInstanceId` 或 `ALIYUN::DTS::Instance` 的输出 `InstanceId` 混淆；`Fn::GetAtt` 只能取上表两个顶层输出，且被取属性的资源必须是已声明的该数据源资源。
- `JobMonitorRules` 列表项字段（属于输出列表的元素，既不是资源 `Properties` 输入，也不是可独立 `Fn::GetAtt` 的顶层属性）：`Type`、`JobType`、`State`、`Phone`、`Times`、`Period`、`NoticeValue`、`DelayRuleTime`、`JobId`。需要其中某个字段时，先取整个 `JobMonitorRules` 列表，再按 ROS 函数处理列表元素（通用函数用法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)）；不得写成 `Fn::GetAtt ["<逻辑ID>", "State"]` 这类把列表项字段当顶层属性的形式。
- 列表项中的 `JobId` 是规则所属任务 ID，与 `DtsJobIds` 的元素同属任务标识，但两者的逐项对应关系官方页面未展开；依赖对应关系或列表项字段的完整取值范围时查官方文档确认。
- 摘要与页面未给出 `Ref` 该数据源的返回值；需要任务 ID 列表时使用 `Fn::GetAtt` 取 `DtsJobIds`。

### 完整 ROS JSON 示例

适用场景：账号下已存在配置了监控规则的 DTS 任务，用只读数据源批量查询这些任务的告警规则，并把任务 ID 列表经模板输出返回。唯一资源逻辑 ID 为 `Primary`；唯一输入参数 `PrimaryRefreshOptions` 为 String、不设 `Default`、由调用方提供，`Properties.RefreshOptions` 经 `Ref` 引用该参数；唯一输出 `PrimaryResult` 的取值精确为 `{"Fn::GetAtt": ["Primary", "DtsJobIds"]}`。本例仅使用指定的资源、属性与输出，`Properties` 显式写出，不含条件控制，也不创建 DTS 实例：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryRefreshOptions": {
      "Type": "String",
      "AllowedValues": ["Always", "Never"]
    }
  },
  "Resources": {
    "Primary": {
      "Type": "DATASOURCE::DTS::JobMonitorRules",
      "Properties": {
        "RefreshOptions": { "Ref": "PrimaryRefreshOptions" }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": { "Fn::GetAtt": ["Primary", "DtsJobIds"] }
    }
  }
}
```

输入与适用性说明：

- 参数：`PrimaryRefreshOptions`（String，AllowedValues `Always`、`Never`）决定资源栈更新时是否重新查询数据源；取值由调用方提供，模板不写死取值，也不设 `Default`。
- 参数元数据按题面裁剪：本例在参数上写出 `AllowedValues`（`Always`、`Never`）是为了显式表达官方 schema 对 `RefreshOptions` 的取值约束，属可选元数据；题面只指定 String 参数、未指定其他元数据时，参数定义写 `{ "Type": "String" }` 即可，不主动添加 `AllowedValues`、`Default`、`AssociationProperty` / `AssociationPropertyMetadata`（与「模板编写通用规则」的「题面优先与参数元数据」一致）。无论是否写出该元数据，`Properties.RefreshOptions` 的取值都只能是官方枚举 `Always` 或 `Never`。
- 属性：`Properties` 只含官方属性表确认的 `RefreshOptions`。不要为「限定某个任务」而添加 `DtsJobId`（那是单数类型 `DATASOURCE::DTS::JobMonitorRule` 的必填输入），也不要添加 `DtsInstanceId`（属 `DATASOURCE::DTS::MigrationJob`）；此类字段未经本类型官方 schema 确认前不得写入。
- 输出：`PrimaryResult` 返回 `DtsJobIds` 列表。需要规则详情时按题面指定的输出名另取 `JobMonitorRules`，本例不额外添加资源、属性或输出。
- 条件部署变体：任务要求以条件控制是否部署时，按「模板编写通用规则」在本例基础上增加 `Conditions`，并在数据源与经 `Fn::GetAtt` 引用它的输出定义顶层设置相同 `Condition`；不得改变题面指定的逻辑 ID、参数名、输出名与引用表达式。
- 命名：逻辑 ID `Primary`、参数名 `PrimaryRefreshOptions`、输出名 `PrimaryResult` 为本例任务指定的命名，须逐字保留；其他任务以用户指定命名为准，不得套用示例名称（见「模板编写通用规则」）。
- 校验范围：本例只支撑模板生成与离线结构、引用校验；查询是否返回规则、返回哪些任务取决于云端既有任务与规则配置，本文不宣称库存、权限、部署或运行时健康已验证。

官方来源：https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-jobmonitorrules

## 条件约束与易错差异

- 地域与任务互斥：`SourceRegion`/`DestinationRegion` 与 `JobId` 二选一；指定 `JobId` 复用已有任务时不再填写地域与端点参数（完整清单以官方 schema 为准）。
- 预付费配套：`PayType` 为预付费时 `Period` 条件必填（摘要 Note 截断，完整条件查官方 schema）；`UsedTime` 为预付费时长，合法值随 `Period` 变化，其必填条件摘要未展开，任务依赖时查官方 schema。
- 规格形态区分：`MinDu`/`MaxDu` 仅 Serverless 实例支持；DTS 专属集群任务用 `Du`（1–100）；两者不可混用。
- 订阅计费：`FeeType` 仅适用于数据订阅（change tracking）实例。
- 名称差异：资源属性 `PayType` 与数据源输出 `PaymentType` 名称不同，不可互换；`JobId` 是任务 ID，不是实例 ID；串联时取实例的 `InstanceId` 传入数据源 `DtsInstanceId`。
- 规格枚举范围：`InstanceClass` 的摘要枚举针对数据迁移实例，其他 `Type` 的规格未核实，使用前查官方 schema。
- 清单外属性：`Fn::GetAtt` 只能使用上方清单或官方 schema 确认的属性；清单之外的属性名（如凭记忆想到的作业状态、作业名称类字段）必须先经 ROS `GetResourceType` 核实，无法确认时在交付中说明，不得写入模板。
- 摘要截断字段（`AutoPay` 取值与语义、`DatabaseCount` 必填条件、端点引擎完整枚举、`Period` 完整条件、`UsedTime` 的 `Year` 取值、`RefreshOptions` 的 `Always` 行为、`JobId` 互斥清单）：任务依赖时先查官方 schema，无法确认则在交付说明中注明，不引入未核实的参数值。
- 消费组依赖与接线：`ALIYUN::DTS::ConsumerGroup` 不创建订阅实例；`SubscriptionInstanceId` 须传订阅（变更跟踪，`SUBSCRIBE`）实例 ID，不要传迁移（`MIGRATION`）或同步（`SYNC`）实例 ID，也不是任务 ID `JobId`；同模板串联时取实例的 `InstanceId` 输出，勿误用 `JobId`。
- 消费组输出大小写与同名回显：输出属性为 `ConsumerGroupID`（末尾 `ID` 全大写），不是 `ConsumerGroupId`；`ConsumerGroupName`、`SubscriptionInstanceId` 既是输入属性也是输出属性，作为 `Fn::GetAtt` 输出时是只读回显。
- 消费组敏感输入与约束缺失：`ConsumerGroupPassword` 经 `NoEcho: true` 的 String 参数传入，不写死明文；`NoEcho` 写在 `Parameters` 下对应参数定义内，不是资源属性。摘要未给出消费组名称/用户名/密码的长度、字符或复杂度约束，任务依赖时查官方 schema 或文档确认，不引入未核实的限制或取值。
- 监控规则数据源选型（复数与单数）：`DATASOURCE::DTS::JobMonitorRules` 批量查询告警规则，官方属性表只有可选 `RefreshOptions`；`DATASOURCE::DTS::JobMonitorRule` 按单个任务查询，`DtsJobId` 必填。两者类型名只差末尾 `s`，输入与输出清单不同，不可互相套用；按任务过滤的需求应改用单数类型或先核实官方 schema，不要给复数类型补写未核实属性。
- 监控规则输出层级与命名：`Fn::GetAtt` 只能取 `DtsJobIds`、`JobMonitorRules` 两个顶层列表输出；`Type`、`JobType`、`State`、`Phone`、`Times`、`Period`、`NoticeValue`、`DelayRuleTime`、`JobId` 是 `JobMonitorRules` 的列表项字段，不是资源顶层输出，也不是 `Properties` 输入。输出名为复数 `DtsJobIds`，不要写成 `DtsJobId`。
- 数据源刷新策略：`RefreshOptions` 在 `DATASOURCE::DTS::JobMonitorRules` 与 `DATASOURCE::DTS::MigrationJob` 中均为可选 string，AllowedValues `Always`、`Never`，仅在题面要求时写入，不主动补默认值。它只影响资源栈更新时是否重新查询数据源，不代表部署能力或运行时健康已验证。

## 模板编写通用规则

- 命名保留：用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本文占位符不构成命名建议。
- 引用目标（两条规则独立，不得合并）：`Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数，引用资源时的返回值因资源类型而异；`Fn::GetAtt` 只能获取已声明资源的合法属性（属性名须在该资源的输出属性清单内），不能把参数或伪参数作为被取属性的资源。
- 最小属性集：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；常用可选能力及其启用条件见上文属性表。用户以文字明确指定的规格、模式或取值，即使等于服务默认值，也要显式写入对应 ROS 属性。
- 题面优先与参数元数据：题面明确指定的逻辑 ID、引用表达式、规格取值优先于知识库示例与技能通用规范，即使示例使用另一种有效写法也按题面输出并逐项回读核对。`AssociationProperty` / `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按题面明确指定的字段和值填写；题面未指定时不主动添加，不得凭记忆编造关联值（「所有参数必须添加 AssociationProperty」类通用要求不得覆盖题面明确约束）。
- 既有模板修改：保留用户指定命名与未授权改动部分；本文资源约束仅适用于涉及的 DTS 资源，不据此删除模板中的其他资源。
- 未确认字段：任务必需但本文未确认的字段，查询目标官方 schema（见「查询顺序与重试」与「官方来源」）；无法确认时明确说明。
- 条件部署：用 `Conditions` + `Fn::Equals` 控制资源是否创建；`Condition` 写在资源或输出定义的顶层（与 `Type` / `Properties` 平级），条件本身在 `Conditions` 中定义。输出引用条件资源时，输出应设置相同 `Condition`，避免引用未创建的资源（通用实践见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)）。

最小条件控制与输出引用示意（局部片段，非完整模板；占位符须替换为用户指定的参数名、条件名、逻辑 ID 与输出名，并逐字保留）：

```json
{
  "Parameters": {
    "<开关参数名>": { "Type": "String", "AllowedValues": ["<环境值A>", "<环境值B>"] }
  },
  "Conditions": {
    "<条件名B>": { "Fn::Equals": [{ "Ref": "<开关参数名>" }, "<环境值B>"] },
    "<条件名>": { "Fn::Equals": [{ "Ref": "<开关参数名>" }, "<环境值A>"] }
  },
  "Resources": {
    "<消费组逻辑ID>": {
      "Type": "ALIYUN::DTS::ConsumerGroup",
      "Condition": "<条件名>",
      "Properties": {
        "ConsumerGroupName": { "Ref": "<消费组名称参数>" },
        "ConsumerGroupPassword": { "Ref": "<消费组密码参数>" },
        "ConsumerGroupUserName": { "Ref": "<消费组用户名参数>" },
        "SubscriptionInstanceId": { "Ref": "<订阅实例ID参数>" }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": { "Fn::GetAtt": ["<消费组逻辑ID>", "ConsumerGroupID"] }
    }
  }
}
```

- 开关参数为必填 `String`（不设 `Default`），`AllowedValues` 的取值与顺序按题面给定；题面要求为每个环境值声明条件时，即使某条件未被任何资源或输出引用，也要在 `Conditions` 中逐项写入并核对。
- `Fn::Equals` 的操作数顺序与比较值按题面指定填写（如第一操作数 `{ "Ref": "<开关参数名>" }`、第二操作数对应环境值）；条件名按题面指定逐字使用。
- `Condition` 写在资源与输出定义的顶层（与 `Type` / `Properties` 平级）；输出经 `Fn::GetAtt` 引用条件资源时设置相同 `Condition`，条件为假时两者都不创建，避免引用未创建的资源。
- 片段中引用的消费组名称、密码、用户名与订阅实例 ID 参数均须先在 `Parameters` 中声明；密码等敏感值经 `NoEcho: true` 参数传入。上文「资源：ALIYUN::DTS::ConsumerGroup」的完整示例按任务指定不含 `Conditions`，条件控制按需另行组合。

## 查询顺序与重试

1. 先读本参考与随附离线官方知识，获取已核实字段，减少不必要的重复查询。
2. 字段未覆盖或存在版本差异时，查询目标官方 schema：ROS 用 `GetResourceType`，`ResourceType` 传目标类型（如 `ALIYUN::DTS::Instance`）。元数据工具以当前会话实际可用清单为准：共享 Wiki 的 `aliyun_api` 写法在部分环境不存在，此时用 `aliyun_api_doc`（`product="ros"`、`action="GetResourceType"`，入参以工具自身描述为准）。
3. 不熟悉的资源类型 / 属性或场景用法类问题 → `aliyun_doc_search`（ROS 传 `category_id=28850`）。
4. 摘要不足 → `web_fetch` 获取完整官方文档。
5. 重试与降级：当 `GetResourceType` 返回 "temporarily unavailable" 或文档搜索出现域名解析失败（name resolution）时，短等待后对同一调用重试一次；仍失败则报告临时故障，不要判定该 API 或资源类型不受支持；可回退使用本参考已核实字段，并做本地 JSON 解析与结构校验。工具本身不存在（如清单中没有 `aliyun_api`）不是临时故障，不要重试该调用，直接改用可用工具或本地校验。不要循环重试同一搜索，更不得转而凭记忆编造属性。

数据源类型（`DATASOURCE::*`）的查询顺序与资源类型相同：先用 `GetResourceType` 核对输入属性清单（确认字段属于该类型，避免把单数类型或相邻类型的字段写入本类型），再核对输出属性清单（`Fn::GetAtt` 只能取清单内的顶层属性，列表项字段不是顶层输出）；两个清单都未覆盖的字段不得凭 API/SDK 参数或字段名推断，按上述重试与降级处理并在交付说明中注明未确认项。

## 必要校验

- 模板 JSON 可解析，`ROSTemplateFormatVersion` 为 `2015-09-01`。
- 逐项核对引用目标（两条规则分别核对，不得合并）：`Ref` 指向已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 只能指向已声明资源，且属性名在该资源的输出属性清单内，不得以参数或伪参数作为被取属性的资源。
- 必填属性齐全；枚举、范围与条件约束（预付费配套、Serverless、`JobId` 互斥等）逐项满足。
- 消费组模板：四个必填属性齐全且位于 `Properties` 下；引用逐项指向已声明参数或资源；`Fn::GetAtt` 仅使用 `ConsumerGroupID`、`ConsumerGroupName`、`SubscriptionInstanceId` 且逐字匹配（`ID` 全大写）；`NoEcho` 等敏感参数元数据按题面逐项核对；条件部署时资源与输出的 `Condition` 一致且位于定义顶层。
- 监控规则数据源模板：资源类型逐字为 `DATASOURCE::DTS::JobMonitorRules`，`Properties` 显式写出且只含官方属性表确认的字段（本类型仅 `RefreshOptions`）；`RefreshOptions` 经 `Ref` 指向已声明的 String 参数，题面要求调用方提供时该参数不设 `Default`；`Fn::GetAtt` 仅使用 `DtsJobIds` / `JobMonitorRules` 且逐字匹配，输出名与取值表达式按题面逐项核对；不得把单数类型的 `DtsJobId` 或 `JobMonitorRules` 列表项字段当作本类型的输入属性或顶层输出。
- 参数元数据逐项核对：题面明确指定的参数字段（类型、`AllowedValues`、`NoEcho`、`AssociationProperty` / `AssociationPropertyMetadata` 等）逐字写入并回读；题面未指定的元数据不自行添加，题面要求由调用方提供的参数不设 `Default`。这些字段位于 `Parameters` 下对应参数定义内，不是资源 `Properties`。
- 云端 `ValidateTemplate`（共享 Wiki 经 `aliyun_api` / `ros_stack` 调用）仅在相应工具实际可用时执行；工具缺失时用 bash/python 做本地校验：JSON 可解析、版本号、必填属性、枚举与范围、`Ref` / `Fn::GetAtt` 目标逐项断言。本地校验仅证明模板可解析、结构与引用约束满足，未执行云端 `ValidateTemplate` 时不得宣称库存、权限、部署或运行时健康已验证，并在交付说明中如实注明校验范围。

## 官方来源

- `ALIYUN::DTS::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-instance
- `ALIYUN::DTS::ConsumerGroup`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-consumergroup#concept-2044096
- `DATASOURCE::DTS::MigrationJob`：https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-migrationjob
- `DATASOURCE::DTS::JobMonitorRules`：https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-jobmonitorrules
- `DATASOURCE::DTS::JobMonitorRule`（单数类型，用于对照 `DtsJobId` 必填差异）：https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-jobmonitorrule
- 字段依据编辑器离线提供的官方 GetResourceType 属性摘要（含 AllowedValues 与 Range）；摘要截断处已在正文注明，依赖被截断内容时以上述官方页面为准。
