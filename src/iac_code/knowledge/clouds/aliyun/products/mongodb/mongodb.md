# 云数据库 MongoDB 版 ROS 资源参考

本页地址：`knowledge://clouds/aliyun/products/mongodb/mongodb.md`。适用于在阿里云 ROS 原生模板（`ROSTemplateFormatVersion: 2015-09-01`）中创建云数据库 MongoDB 版实例（`ALIYUN::MONGODB::Instance`）与只读查询已有实例（`DATASOURCE::MONGODB::Instance`），覆盖资源依赖、输入约束、可用输出与常见易错点。字段、类型、必填性、枚举与输出列表依据随任务提供的离线官方摘要（ROS 资源目录 / GetResourceType 属性摘要）及官方资源文档整理（来源见文末）；摘要截断处已就地标注，依赖其细节前应查询目标官方 schema 或官方文档。本页不覆盖其他 MongoDB 资源类型；本页知识仅支撑模板生成与离线校验，不代表规格库存、账号权限、部署结果或运行时健康已验证。

覆盖补充：本页同时覆盖 `ALIYUN::MONGODB::GlobalSecurityIPGroup`（全局 IP 白名单模板），属性约束、输出与完整示例见下文专节；上文“不覆盖其他 MongoDB 资源类型”指除 `ALIYUN::MONGODB::Instance`、`DATASOURCE::MONGODB::Instance` 与 `ALIYUN::MONGODB::GlobalSecurityIPGroup` 之外的类型。各资源的字段、必填性与约束仅适用于其自身类型，不得跨类型套用，也不据此删除或改写既有非目标资源。该资源的字段与输出同样依据随任务提供的离线官方摘要及官方资源文档整理（来源见文末）。

覆盖补充（私网 SRV 地址）：本页同时覆盖 `ALIYUN::MONGODB::PrivateSrvNetworkAddress`（为已有实例申请私网 SRV 连接地址），属性约束、输出与完整示例见下文专节；上文“不覆盖其他 MongoDB 资源类型”的范围相应指除 `ALIYUN::MONGODB::Instance`、`DATASOURCE::MONGODB::Instance`、`ALIYUN::MONGODB::GlobalSecurityIPGroup` 与 `ALIYUN::MONGODB::PrivateSrvNetworkAddress` 之外的类型。该资源的字段与输出同样依据随任务提供的离线官方摘要及官方资源文档整理（来源见文末）；摘要仅给出 `DBInstanceId` 属性与 `PrivateSrvConnectionStringUri` 输出，其余字段与申请前提以目标官方 schema 为准。

导航：[产品知识导航](knowledge://clouds/aliyun/products/index.md) · [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md) · [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)

## 资源关系与典型场景

- `ALIYUN::MONGODB::Instance`：创建 MongoDB 实例（副本集形态，节点数由 `ReplicationFactor` 等属性控制）。
- `DATASOURCE::MONGODB::Instance`：按 `InstanceId` 查询一个已存在实例的信息，只读，不创建或修改云资源。
- `ALIYUN::MONGODB::GlobalSecurityIPGroup`：创建全局 IP 白名单模板（模板名称 `GlobalIgName` + IP 名单 `GlobalSecurityIpList`），不创建实例；必填属性不含实例引用，可独立声明。输出 `GlobalSecurityGroupId`（白名单模板 ID）供 `Outputs` 或其他资源引用。它与实例级白名单 `SecurityIPArray` 是不同层级、不同机制的配置（见下文专节与易错差异）；离线摘要未给出把该模板绑定到实例的 ROS 属性，绑定方式使用前核对官方文档，不得凭 API/SDK 参数推断。
- `ALIYUN::MONGODB::PrivateSrvNetworkAddress`：为已有实例申请私网 SRV 连接地址（必填属性 `DBInstanceId` 指向目标实例），不创建实例。输出 `PrivateSrvConnectionStringUri`（私网 SRV 连接地址）供 `Outputs` 或其他资源引用。典型依赖链：实例资源的 `Fn::GetAtt` 输出 `DBInstanceId` → 该资源的 `Properties.DBInstanceId` → 在 `Outputs` 中用 `Fn::GetAtt` 取 `PrivateSrvConnectionStringUri`；实例不在同栈时，实例 ID 由已声明 String 参数传入。引用自动形成隐式依赖，确保实例创建完成后再申请地址。属性约束、环境条件与完整示例见下文专节。
- 典型依赖链：实例资源的 `Fn::GetAtt` 输出 `DBInstanceId` → DATASOURCE 资源的 `Properties.InstanceId` → 在 `Outputs` 中用 `Fn::GetAtt` 引用 DATASOURCE 的输出属性。`Ref` / `Fn::GetAtt` 引用会自动形成资源间隐式依赖，无需额外 `DependsOn`。
- 网络与详情信息（`VpcId`、`VSwitchId`、`ZoneId`、`NetworkType` 等）只能从 DATASOURCE 的输出获取；`ALIYUN::MONGODB::Instance` 的 `Fn::GetAtt` 列表不含这些属性。
- 仅查询已有实例（不创建）时，只声明 DATASOURCE 资源即可，`InstanceId` 由已声明参数或调用方提供的实例 ID 传入。
- 最短局部结构示例（占位符仅示意结构与依赖方向，不是完整模板；实际逻辑 ID、参数名、输出名以用户指定为准并逐字保留，参数需在 `Parameters` 中声明）：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Resources": {
    "<实例逻辑ID>": {
      "Type": "ALIYUN::MONGODB::Instance",
      "Properties": {
        "DBInstanceClass": {"Ref": "<规格参数名>"},
        "DBInstanceStorage": {"Ref": "<存储参数名>"}
      }
    },
    "<查询逻辑ID>": {
      "Type": "DATASOURCE::MONGODB::Instance",
      "Properties": {
        "InstanceId": {"Fn::GetAtt": ["<实例逻辑ID>", "DBInstanceId"]}
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": {"Fn::GetAtt": ["<查询逻辑ID>", "VpcId"]}
    }
  }
}
```

- `<规格参数名>` 为 String 参数、`<存储参数名>` 为 Number 参数；参数由调用方提供时不写 `Default`。`DBInstanceStorage` 须为 [5, 3000] 内按 10 GB 递增的整数，规格取值须经官方文档核实。`Outputs` 可引用 DATASOURCE 的任一合法输出（如 `VpcId`、`DBInstanceClass`），字段名以下文清单为准（例如存储输出为 `DbInstanceStorage`）。

## 通用模板规则

1. 命名保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代；用户指定的参数名、输出名等命名同样保留。本页示例占位符与知识库示例命名不覆盖当前用户的命名要求。
2. 最小属性集：生成或修改业务模板时，仅补充用户明确要求、必填或条件必填的属性，不主动补齐可选默认值；用户以文字明确指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入。下文可选能力仅说明启用条件，是否写入以用户要求为准；单个场景的选择不构成产品全局限制。
3. 引用规则（两者合法目标不同，不得合并为同一组）：
   - `Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数（具体清单以 ROS 官方文档为准）。
   - `Fn::GetAtt` 只能获取已声明资源的合法输出属性，不能把参数或伪参数作为被取属性的资源目标。
4. 条件开关：按参数开关资源与输出时，在 `Conditions` 中用 `Fn::Equals` 定义条件（第一操作数为 `{"Ref": "<参数名>"}`，第二操作数为对应字面值）；资源与 `Outputs` 通过 `Condition` 字段引用条件名。参数 `AllowedValues` 的取值与顺序按用户要求逐字落实。

   最小条件控制与输出引用片段（占位符仅示意语法，不是完整模板；条件名、参数名、资源逻辑 ID、输出名以用户指定为准并逐字保留，参数需在 `Parameters` 中声明）：

   ```json
   {
     "Conditions": {
       "<条件名>": {"Fn::Equals": [{"Ref": "<已声明参数名>"}, "<比较字面值>"]}
     },
     "Outputs": {
       "<输出名>": {
         "Condition": "<条件名>",
         "Value": {"Fn::GetAtt": ["<已声明资源逻辑ID>", "<该资源的合法输出属性>"]}
       }
     }
   }
   ```

   条件为真时才创建挂接该条件的资源或输出该项；按条件开关资源时，在对应资源定义内与 `Type` / `Properties` 同级加 `"Condition": "<条件名>"`。资源带 `Condition` 时，引用其输出的 `Outputs` 项应带相同（或逻辑上相容）的条件，避免在条件为假时引用未创建的资源。`Fn::Equals` 两个操作数的内容与顺序按用户要求逐字落实；用户要求为多个环境值声明条件时，即使部分条件未被资源或输出引用，也逐项写入。`Fn::GetAtt` 的目标仍须是已声明资源及其合法输出属性，条件名与参数名不能作为被取属性的目标。

   在上一片段基础上，把同一条件同时挂到资源与输出的最小片段（占位符仅示意语法，不是完整模板；条件名、参数名、资源逻辑 ID、输出名以用户指定为准并逐字保留，参数需在 `Parameters` 中声明）：

   ```json
   {
     "Conditions": {
       "<条件名>": {"Fn::Equals": [{"Ref": "<已声明参数名>"}, "<比较字面值>"]}
     },
     "Resources": {
       "<资源逻辑ID>": {
         "Type": "ALIYUN::MONGODB::GlobalSecurityIPGroup",
         "Condition": "<条件名>",
         "Properties": {
           "GlobalIgName": {"Ref": "<名称参数名>"},
           "GlobalSecurityIpList": {"Ref": "<名单参数名>"}
         }
       }
     },
     "Outputs": {
       "<输出名>": {
         "Condition": "<条件名>",
         "Value": {"Fn::GetAtt": ["<资源逻辑ID>", "GlobalSecurityGroupId"]}
       }
     }
   }
   ```

   `<名称参数名>` 为 String 参数、`<名单参数名>` 为 Json 参数（名单属敏感配置时设 `NoEcho: true`），均由调用方提供，不写 `Default`。资源与输出挂接同一条件：条件为假时资源不创建、该输出项不生效，避免 `Fn::GetAtt` 引用未创建的资源；`GlobalSecurityGroupId` 是该资源的合法输出属性（见下文专节），`Condition` 只能引用 `Conditions` 中已定义的条件名。是否启用条件开关以用户要求为准，本片段仅示意条件与引用语法，不构成产品全局限制，也不替代下文完整公开示例的固定命名。
5. 参数元数据：`AssociationProperty` / `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写。
   - 参数必填性：调用方是否必须传值由 `Default` 决定——创建资源栈时未传入取值且模板未定义 `Default`，ROS 会报错；因此“所有参数由调用方提供”落实为不声明 `Default`，不靠其他元数据表达必传。
   - `Required` 是 `Parameters` 下对应参数定义内的可选属性，仅影响控制台表单的前端必填展示，不参与后端参数校验，不能替代“不写 `Default`”表达必传；是否写入及其取值只按用户明确指定的元数据落实（见第 2 条最小属性集），不主动补齐。依据 ROS 官方《Parameters 参数语法》属性表（来源见文末）。
6. 未确认字段与查询顺序：任务必需但本页未覆盖或标注截断的字段（嵌套子字段、`Ref` 返回值、版本差异等），按固定顺序查询：先用本页离线知识，再调用 `ROS/GetResourceType` 获取目标资源的官方 schema，仍不足时查对应官方文档页；仍无法确认时在交付说明中如实说明，不写入未经核实的参数取值或产品范围。
7. 修改边界：本页资源约束仅适用于上述两个类型，不据此删除或改写既有非目标资源；用户指定保留的内容与未授权改动的部分必须原样保留。
   - 覆盖说明：本页适用的资源类型现还包括 `ALIYUN::MONGODB::GlobalSecurityIPGroup`；各类型的输入约束与输出列表仅适用于其自身，同名或近似字段不得跨资源混用，不据此删除或改写既有非目标资源。
   - 覆盖说明（私网 SRV 地址）：本页适用的资源类型现还包括 `ALIYUN::MONGODB::PrivateSrvNetworkAddress`；其输入约束与输出列表仅适用于其自身，同名或近似字段不得跨资源混用（见下文专节与易错差异），不据此删除或改写既有非目标资源。
8. 临时故障重试：元数据接口（如 `ROS/GetResourceType`、`ROS/ValidateTemplate`）或文档搜索临时不可用（含名称解析失败）时，短暂等待后原样重试同一调用一次；仍失败则如实报告临时故障，不得当作接口不支持，不得反复重试网络搜索，改用本页离线知识，也不得改用未经核实的替代取值。

## ALIYUN::MONGODB::Instance（创建实例）

创建 MongoDB 实例（副本集架构）。来源：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-mongodb-instance#concept-48464-zh>

### 必填属性（Properties）

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `DBInstanceClass` | string | 实例规格，取值须为该实例支持的有效规格；不得写入未经核实的规格取值 |
| `DBInstanceStorage` | integer | 存储空间，单位 GB；范围 [5, 3000]，按 10 GB 递增 |

### 常用可选属性与条件约束（Properties）

计费：

| 属性 | 类型 | 约束与启用条件 |
| --- | --- | --- |
| `ChargeType` | string | 付费方式：`PostPaid`（按量付费，默认）/ `PrePaid`（包年包月）。schema AllowedValues 完整列表：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`、`Subscription`、`PrePaid`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE`；建议写 `PostPaid` / `PrePaid` |
| `Period` | integer | 包年包月（订阅）时长，单位月，与 `ChargeType` 配套使用；官方描述提示存在必填条件但原文截断，完整条件使用前核对官方文档。AllowedValues：1–9、12、24、36；描述另提及 60，但不在 AllowedValues 中，显式填写前以目标官方 schema 核对 |
| `AutoRenew` | boolean | 是否自动续费：true / false（包年包月场景） |
| `CouponNo` | string | 优惠券选项：`default` 或空（默认）表示使用优惠券；`youhuiquan_promotion_option_id_for_blank` 的语义摘要截断，使用前核对官方文档 |

引擎与存储：

| 属性 | 类型 | 约束与启用条件 |
| --- | --- | --- |
| `EngineVersion` | string | 数据库版本：8.0 / 7.0 / 6.0 / 5.0 / 4.4 / 4.2 / 4.0；克隆场景另有版本条件（摘要截断，见官方文档） |
| `StorageEngine` | string | 存储引擎：`WiredTiger` / `RocksDB` / `TerarkDB` |
| `StorageType` | string | 存储类型；MongoDB 4.4 及以上仅支持云盘，未指定时默认 `cloud_essd1`（摘要截断，使用前核对）；其他可选取值摘要未给出，需要时查询官方 schema。该默认值属可选默认，非用户要求不主动写入 |
| `Encrypted` | boolean | 是否启用云盘加密 |
| `EncryptionKey` | string | 自定义密钥 ID（云盘加密场景） |
| `ProvisionedIops` | integer | 预配置 IOPS，范围 0–50000 |

拓扑与可用区：

| 属性 | 类型 | 约束与启用条件 |
| --- | --- | --- |
| `ReplicationFactor` | integer | 副本集节点数，AllowedValues [3, 5, 7]，默认 3 |
| `ReadonlyReplicas` | integer | 只读节点数；描述为 0–5、默认 0，但 AllowedValues 为 [1, 2, 3, 4, 5]，两处不一致，显式写 0 可能被校验拒绝；显式填写前以目标官方 schema 核对 |
| `VpcId` / `VSwitchId` | string | 创建实例所用 VPC 与交换机 ID |
| `ZoneId` | string | 可用区；指定 `VpcId` 与 `VSwitchId` 时必填，且交换机须与实例同可用区 |
| `HiddenZoneId` / `SecondaryZoneId` | string | 多可用区部署时 hidden / secondary 节点所在可用区；存在 `EngineVersion` 版本条件（摘要截断，使用前查官方文档） |

网络与安全：

| 属性 | 类型 | 约束与启用条件 |
| --- | --- | --- |
| `AccountPassword` | string | root 账号密码，至少包含三类字符（具体字符类别与长度摘要截断，以官方文档为准） |
| `SecurityGroupId` | string | ECS 安全组 ID；每个实例最多加入 10 个安全组 |
| `SecurityIPArray` | string | IP 白名单；更新该属性会整体覆盖当前白名单，不是增量追加，修改前先确认完整名单 |
| `VpcPasswordFree` | boolean | VPC 内免密访问开关 |
| `DBInstanceReleaseProtection` | boolean | 实例释放保护：true / false |
| `TDEStatus` | boolean | 透明数据加密（TDE），默认 false；启用后的附加限制摘要截断，启用前查官方文档 |

管理与标签：

| 属性 | 类型 | 约束与启用条件 |
| --- | --- | --- |
| `Tags` | list | 标签列表，最多 20 项；每项为含 `Key`（必填）与 `Value` 的对象，完整路径 `Properties.Tags[*].Key` / `Properties.Tags[*].Value` |
| `DBInstanceDescription` | string | 实例名称，须以中文或字母开头；schema 带 CustomConstraint `ecs.description`，完整规则见官方文档 |
| `ResourceGroupId` | string | 资源组 ID |
| `ClusterId` | string | 专属集群 ID |
| `BusinessInfo` | string | 附加业务信息参数 |
| `PrivateConnections` / `SSLOptions` / `AuditPolicyOptions` / `BackupPolicyOptions` | map | 私网连接 / SSL / 审计策略 / 备份策略配置对象，均为 `Properties` 下的 map；内部子字段未随摘要给出，不得凭字段名或 API/SDK 参数推断 ROS 层级，需要时查询目标官方 schema（GetResourceType）确认完整属性路径后再填写 |

### 克隆与恢复（条件必填组，Properties）

- `SrcDBInstanceId`（string）：源实例 ID；克隆实例时必填，且须同时指定 `RestoreType`。
- `RestoreType`（integer）：恢复方式，AllowedValues [0, 1, 2, 3]；0 表示按指定备份集恢复，1、2、3 的完整语义摘要截断，使用前核对官方文档。
- `BackupId`（string）：备份点 ID，可通过 `DescribeBackups` 查询；须与 `SrcDBInstanceId` 一起指定。
- `RestoreTime`（string）：恢复时间点，格式 `yyyy-MM-ddTHH:mm:ssZ`；仅在对应克隆/恢复方式下可指定（适用条件摘要截断，以官方文档为准）。
- `SrcRegion`（string）：源实例地域；`RestoreType` 为 2 或 3 时必填。
- `DatabaseNames`（string）：克隆时可指定要克隆的数据库；不指定时的行为摘要截断，见官方文档。

### 输出（Fn::GetAtt）

可用输出属性：`Arn`、`ConnectionURI`、`DBInstanceId`、`DBInstanceStatus`、`OrderId`、`ReplicaSetName`。

- `DBInstanceId` 是实例 ID，常用于传给 `DATASOURCE::MONGODB::Instance` 或其他资源；`OrderId` 是订单 ID，二者不可混用；连接串用 `ConnectionURI`。
- 离线摘要未明示该资源 `Ref` 的返回值；需要以 `Ref` 获取实例标识时先核对官方文档或 GetResourceType，稳妥写法是用 `Fn::GetAtt` 取 `DBInstanceId`。

## DATASOURCE::MONGODB::Instance（查询实例）

查询一个已存在的 MongoDB 实例，只读，不创建云资源。来源：<https://help.aliyun.com/zh/ros/developer-reference/datasource-mongodb-instance>

### 查询条件（Properties）

| 属性 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `InstanceId` | string | 必填 | 待查询 MongoDB 实例的 ID；官方摘要描述提及 mongos（原文截断），分片集群（mongos/shard）的查询语义使用前核对官方文档 |
| `RefreshOptions` | string | 可选 | 栈更新时数据源刷新策略，AllowedValues [`Always`, `Never`]；`Never` 表示栈更新时从不刷新该数据源资源 |

查询同栈新建的实例时，`InstanceId` 用 `{"Fn::GetAtt": ["<实例逻辑ID>", "DBInstanceId"]}` 引用创建资源，形成隐式依赖，确保实例创建完成后再查询。

### 输出字段（Fn::GetAtt）

按能力分组的可用输出属性（名称逐字保留）：

- 标识与规格：`InstanceId`、`DBInstanceDescription`、`DBInstanceType`、`KindCode`、`Engine`、`EngineVersion`、`DBInstanceClass`、`DbInstanceStorage`、`StorageEngine`、`ReplicationFactor`、`ReadonlyReplicas`、`LockMode`、`DBInstanceReleaseProtection`
- 计费与时间：`PaymentType`、`AutoRenew`、`AutoRenewDuration`、`CreateTime`、`ExpireTime`、`LastDowngradeTime`、`MaintainStartTime`、`MaintainEndTime`
- 网络与可用区：`NetworkType`、`ProtocolType`、`VpcId`、`VSwitchId`、`ZoneId`、`SecondaryZoneId`、`HiddenZoneId`、`VpcAuthMode`、`NetworkAddresses`、`ReplicaSetsConnections`、`MongosList`、`ShardList`
- 安全与账号：`AccountName`、`AccountDescription`、`SecurityGroupId`、`SecurityIps`、`SecurityIpList`、`SslStatus`、`SslExpiredTime`、`TdeStatus`
- 备份：`BackupInterval`、`BackupRetentionPeriod`、`EnableBackupLog`、`LogBackupRetentionPeriod`、`PreferredBackupPeriod`、`PreferredBackupTime`、`SnapshotBackupType`
- 其他：`Parameters`、`ResourceGroupId`、`Tags`

`MongosList`、`ShardList`、`NetworkAddresses`、`ReplicaSetsConnections`、`Parameters`、`Tags` 为结构化输出，其子字段路径未随摘要给出；引用其内部字段前查询目标官方 schema，不得凭字段名推断层级。该资源 `Ref` 返回值未在离线摘要中列出，使用前核对官方文档或 GetResourceType。

## ALIYUN::MONGODB::GlobalSecurityIPGroup（全局 IP 白名单模板）

创建全局 IP 白名单模板：以模板名称与 IP 名单定义一组白名单配置，统一管理白名单 IP；不创建或修改实例，与 `ALIYUN::MONGODB::Instance` 无必需依赖，可单独声明。来源：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-mongodb-globalsecurityipgroup>

### 必填属性（Properties）

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `GlobalIgName` | string | 必填；IP 白名单模板的名称。命名规则细节未随摘要给出，需要时核对目标官方 schema 或官方文档 |
| `GlobalSecurityIpList` | list | 必填；白名单模板中的 IP 地址列表；schema `Length` 约束为 Min 1 / Max 1000（即 1–1000 项）。单个 IP/网段的具体格式与列表项写法未随摘要展开，填写前以目标官方 schema（GetResourceType）或官方文档为准 |

- 两个属性均直接位于 `Properties` 下；离线摘要未给出该资源的其他可选属性或条件必选项。任务必需但未确认的字段按通用模板规则查询目标官方 schema（GetResourceType），不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 资源属性 `GlobalSecurityIpList` 的类型是 list；调用方以 JSON 数组整体提供名单时，可用 `Json` 类型参数承接并以 `Ref` 传入（下文完整示例即此写法）。参数类型（Json）与属性类型（list）分属不同层级，不得以参数类型推断属性结构。名单属敏感配置时，参数设 `NoEcho: true`，按 ROS 参数语义在查询返回中遮罩该参数值。
- 输入必填性核对：承接上述两个必填属性的调用方参数不写 `Default`（创建时未传值即报错）；`Required` 只影响控制台前端展示、不影响后端校验，两者边界见通用模板规则第 5 条。
- 条件控制适用性：该资源可独立声明，也可按用户要求挂接条件开关——在资源定义内与 `Type` / `Properties` 同级写 `"Condition": "<条件名>"`，条件名须先在 `Conditions` 中定义（按参数开关的场景用 `Fn::Equals`，见通用模板规则第 4 条）；条件为假时不创建该白名单模板，引用其输出的 `Outputs` 项须挂相同或逻辑相容的条件，避免取未创建资源的属性。最小条件控制与输出引用片段见通用模板规则第 4 条（其中第二段即本资源类型的“资源 + 输出同条件”写法）；是否启用条件开关以用户要求为准，不是该资源的固有约束。

### 输出（Fn::GetAtt）

可用输出属性：`GlobalIgName`、`GlobalSecurityGroupId`、`GlobalSecurityIpList`。

- `GlobalSecurityGroupId` 是白名单模板的 ID，常用于 `Outputs` 输出或传给需要白名单模板 ID 的其他资源；不要与实例属性 `SecurityGroupId`（ECS 安全组 ID）混淆。
- 离线摘要未明示该资源 `Ref` 的返回值；需要模板标识时用 `Fn::GetAtt` 取 `GlobalSecurityGroupId`，以 `Ref` 取标识前先核对官方文档或 GetResourceType。
- `GlobalIgName` 与 `GlobalSecurityIpList` 同样是合法输出属性，可回显模板名称与名单；仅在用户要求时输出，名单属敏感配置时优先只输出 `GlobalSecurityGroupId`。`NoEcho` 是参数级遮罩（作用于参数值），离线摘要未给出栈输出的遮罩规则；需要确认输出是否遮罩时查 ROS 官方参数与输出文档，不据此推断产品行为。

### 完整公开示例（仅创建白名单模板）

适用条件：只创建一个全局 IP 白名单模板、不创建实例的场景。所有参数由调用方提供，不写 `Default`。`PrimaryGlobalIgName`（String）提供模板名称，经 `Ref` 传入 `Properties.GlobalIgName`；`PrimaryGlobalSecurityIpList`（Json，`NoEcho: true`）整体提供白名单 IP 列表（调用方传入 JSON 数组，1–1000 项），经 `Ref` 传入 list 属性 `GlobalSecurityIpList`，并在查询返回中遮罩该参数值。输出 `PrimaryResult` 用 `{"Fn::GetAtt": ["Primary", "GlobalSecurityGroupId"]}` 返回模板标识。本例的逻辑 ID、参数名与输出名为该公开示例的固定写法，仅在本例中逐字使用；其他任务以用户指定命名为准并逐字保留，不得套用本例名称（见通用模板规则第 1 条）。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryGlobalIgName": {
      "Type": "String"
    },
    "PrimaryGlobalSecurityIpList": {
      "Type": "Json",
      "NoEcho": true
    }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::MONGODB::GlobalSecurityIPGroup",
      "Properties": {
        "GlobalIgName": {"Ref": "PrimaryGlobalIgName"},
        "GlobalSecurityIpList": {"Ref": "PrimaryGlobalSecurityIpList"}
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {"Fn::GetAtt": ["Primary", "GlobalSecurityGroupId"]}
    }
  }
}
```

说明：本例只声明指定资源、属性与输出，每个资源显式给出 `Properties`，未添加可选默认值、条件或额外元数据；`Fn::GetAtt` 目标为已声明资源 `Primary` 的合法输出属性。本例仅支撑模板生成与离线校验，不代表规格库存、账号权限、部署结果或运行时健康已验证。

## ALIYUN::MONGODB::PrivateSrvNetworkAddress（申请私网 SRV 连接地址）

为已有的云数据库 MongoDB 版实例申请私网 SRV 连接地址：该资源不创建或修改实例本身，`DBInstanceId` 指向目标实例，申请结果通过输出属性获取。来源：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-mongodb-privatesrvnetworkaddress>

### 必填属性（Properties）

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `DBInstanceId` | string | 必填；目标 MongoDB 实例的 ID。离线摘要未给出长度或格式约束，需要时以目标官方 schema 核对 |

- 离线摘要仅给出上述属性与输出 `PrivateSrvConnectionStringUri`；其他可选属性或其他部署模式的条件必选项未随摘要给出，任务必需时按通用模板规则查询目标官方 schema（GetResourceType）核对，不得凭字段名或 API/SDK 参数推断 ROS 层级。

### 适用条件与环境条件

- 目标实例须已存在。`DBInstanceId` 的两种引用写法：为同栈新建实例申请时，用 `{"Fn::GetAtt": ["<实例逻辑ID>", "DBInstanceId"]}` 引用 `ALIYUN::MONGODB::Instance` 的输出，自动形成隐式依赖，确保实例创建完成后再申请地址；为栈外已有实例申请时，声明 String 参数（不写 `Default`）并以 `{"Ref": "<参数名>"}` 传入实例 ID（下文完整示例即此写法）。实例逻辑 ID 以用户指定为准并逐字保留（见通用模板规则第 1 条）。
- 申请所需的环境条件（如实例的网络类型、部署形态（副本集/分片集群）是否支持私网 SRV 地址、引擎版本与实例状态要求）未随离线摘要给出；生成模板前按通用模板规则的查询顺序核对目标官方 schema（GetResourceType）与官方文档，无法确认时在交付说明中如实说明，不写入未经核实的前提条件，也不得把某次场景选择推广为产品的全局限制。
- 该资源与 `ALIYUN::MONGODB::GlobalSecurityIPGroup` 无必需依赖：白名单模板与私网 SRV 地址申请是不同层面的配置，是否组合按用户要求与官方文档确认。

### 输出（Fn::GetAtt）

可用输出属性：`PrivateSrvConnectionStringUri`（申请到的私网 SRV 连接地址，URI）。

- 在 `Outputs` 中输出连接地址时写 `{"Fn::GetAtt": ["<本资源逻辑ID>", "PrivateSrvConnectionStringUri"]}`；属性名须逐字匹配本资源的输出列表。它不是 `ALIYUN::MONGODB::Instance` 的 `ConnectionURI`，也不在 `DATASOURCE::MONGODB::Instance` 的输出列表中，不得混用或跨资源取该属性。
- 离线摘要未明示该资源 `Ref` 的返回值；下文完整公开示例按公开需求以 `{"Ref": "Primary"}` 输出资源返回值，该写法仅在该例中按其要求使用。需要明确的私网 SRV 连接串时用 `Fn::GetAtt` 取 `PrivateSrvConnectionStringUri`；以 `Ref` 获取具体标识或地址前先核对官方文档或 GetResourceType。

### 完整公开示例（为已有实例申请私网 SRV 地址）

适用条件：实例已存在、其 ID 由调用方提供，仅申请私网 SRV 连接地址、不创建实例的场景。所有参数由调用方提供，不写 `Default`。`PrimaryDBInstanceId`（String）提供目标实例 ID，经 `Ref` 传入 `Properties.DBInstanceId`；输出 `PrimaryResult` 按公开需求使用 `{"Ref": "Primary"}` 返回资源返回值。如需在输出中直接给出连接地址，可改用 `{"Fn::GetAtt": ["Primary", "PrivateSrvConnectionStringUri"]}`（本例按公开需求保持 `Ref` 写法）。本例的逻辑 ID、参数名与输出名为该公开示例的固定写法，仅在本例中逐字使用；其他任务以用户指定命名为准并逐字保留，不得套用本例名称（见通用模板规则第 1 条）。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryDBInstanceId": {
      "Type": "String"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::MONGODB::PrivateSrvNetworkAddress",
      "Properties": {
        "DBInstanceId": {"Ref": "PrimaryDBInstanceId"}
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {"Ref": "Primary"}
    }
  }
}
```

说明：本例只声明指定资源、属性与输出，每个资源显式给出 `Properties`，未添加可选默认值、条件或额外元数据；两处 `Ref` 目标分别为已声明参数 `PrimaryDBInstanceId` 与已声明资源 `Primary`，符合通用模板规则第 3 条。本例仅支撑模板生成与离线校验，不代表规格库存、账号权限、部署结果或运行时健康已验证。

## 易错差异

- 大小写差异：实例输入属性为 `DBInstanceStorage`，DATASOURCE 输出为 `DbInstanceStorage`；实例输入属性为 `TDEStatus`，DATASOURCE 输出为 `TdeStatus`。`Fn::GetAtt` 的属性名必须逐字匹配被取属性资源自身的合法输出，不得跨资源混用。
- 实例 ID 属性名：`ALIYUN::MONGODB::Instance` 输出 `DBInstanceId`；`DATASOURCE::MONGODB::Instance` 输出 `InstanceId`，其输出列表不含 `DBInstanceId`。
- 计费字段：实例输入用 `ChargeType`，DATASOURCE 输出用 `PaymentType`。
- 实例状态：`ALIYUN::MONGODB::Instance` 输出含 `DBInstanceStatus`；DATASOURCE 输出列表中没有 `DBInstanceStatus`，不得对该数据源取此属性；锁定状态可用 `LockMode`。
- 网络属性归属：`VpcId`、`VSwitchId`、`ZoneId`、`NetworkType` 仅出现在 DATASOURCE 输出中，不要对 `ALIYUN::MONGODB::Instance` 取这些属性。
- 白名单：实例输入为 `SecurityIPArray`（覆盖式更新），DATASOURCE 输出为 `SecurityIps` / `SecurityIpList`，名称不同，不可互换。
- 白名单层级：`ALIYUN::MONGODB::GlobalSecurityIPGroup` 的 `GlobalSecurityIpList` 是全局白名单模板内的 list 属性（1–1000 项），实例的 `SecurityIPArray` 是实例级 string 属性（覆盖式更新），DATASOURCE 输出为 `SecurityIps` / `SecurityIpList`；分属不同资源、类型与层级不同，不可互换，也不可跨资源 `Fn::GetAtt`。`GlobalSecurityGroupId` 是白名单模板 ID，不是实例的 ECS 安全组属性 `SecurityGroupId`。
- 连接串归属：`ALIYUN::MONGODB::Instance` 输出 `ConnectionURI`，`ALIYUN::MONGODB::PrivateSrvNetworkAddress` 输出 `PrivateSrvConnectionStringUri`，`DATASOURCE::MONGODB::Instance` 的输出列表不含 `PrivateSrvConnectionStringUri`；三者分属不同资源，名称与语义不同，属性名不可互换，不得跨资源 `Fn::GetAtt`，也不得把私网 SRV 地址与实例的 `ConnectionURI` 混用。
- `DBInstanceId` 的方向：在 `ALIYUN::MONGODB::Instance` 上是输出属性，在 `ALIYUN::MONGODB::PrivateSrvNetworkAddress` 上是必填输入属性（`Properties.DBInstanceId`），不是后者的输出；不得对后者 `Fn::GetAtt` 取 `DBInstanceId`。
- 描述与 AllowedValues 不一致：`Period`（描述含 60，AllowedValues 不含）、`ReadonlyReplicas`（描述含 0，AllowedValues 不含）；显式取值前以目标官方 schema 核对。

## 必要校验

1. 模板为合法 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`；每个资源显式给出 `Properties`。
2. 以官方文档逐项核对参数名、必填性、类型、`AllowedValues` 取值与顺序、条件表达式及资源/输出的 `Condition` 引用、Properties 必填项与枚举范围、`Ref` 与 `Fn::GetAtt` 的目标及属性名、`Outputs` 与用户要求一致：`Ref` 目标必须是已声明资源、已声明参数或支持的伪参数；`Fn::GetAtt` 目标必须是已声明资源及其合法输出属性（两者合法目标不同，见通用模板规则）。
3. `Fn::GetAtt` 属性必须存在于对应资源的上述输出列表；不在列表内的字段先查官方 schema，无法确认则说明，不得臆造。
4. 可用时调用 `ROS/ValidateTemplate` 或等效离线校验做语法校验；接口临时不可用则按通用模板规则的重试指引处理并如实报告。离线校验通过不代表云端校验通过，规格库存、账号权限、配额等需实际部署验证。
5. 未覆盖字段、版本差异与摘要截断处，以目标官方 schema / 官方文档为准；无法确认时说明，不写入未经核实的取值。

## 来源

- ALIYUN::MONGODB::Instance：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-mongodb-instance#concept-48464-zh>
- DATASOURCE::MONGODB::Instance：<https://help.aliyun.com/zh/ros/developer-reference/datasource-mongodb-instance>
- ALIYUN::MONGODB::GlobalSecurityIPGroup：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-mongodb-globalsecurityipgroup>
- ALIYUN::MONGODB::PrivateSrvNetworkAddress：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-mongodb-privatesrvnetworkaddress>
- 字段类型、必填性、AllowedValues、CustomConstraint 与输出列表取自随任务提供的离线官方摘要（ROS 资源目录 / GetResourceType 属性摘要）；来源 URL 仅记录出处。标注“摘要截断”的细节以对应官方文档为准。
- ROS 模板参数语法（Parameters 属性表：`Required` 仅影响前端展示、不参与后端校验；未传值且无 `Default` 时报错）：<https://help.aliyun.com/zh/ros/user-guide/overview-10>（英文对照：<https://help.aliyun.com/en/ros/user-guide/parameters/>）
