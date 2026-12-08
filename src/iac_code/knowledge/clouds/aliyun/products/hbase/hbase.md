# 云数据库 HBase ROS 资源参考

本页读取路径：`knowledge://clouds/aliyun/products/hbase/hbase.md`。

适用产品：云数据库 HBase（ApsaraDB for HBase）。本页覆盖 ROS 资源 `ALIYUN::HBase::Cluster`（单可用区集群）与 `ALIYUN::HBase::MultiZoneCluster`（多可用区集群）的用途、必填与关键可选属性、条件约束、资源依赖与返回值，用于指导模板生成与离线校验。字段与约束依据官方 ROS 资源文档及随附 `GetResourceType` 属性摘要逐一核对（来源见文末）。本页仅证明模板生成与离线校验层面的知识，不宣称库存、权限、部署或运行时健康已验证；规格与可用区组合的实际可用性以查询 API 或控制台为准。

导航：模板参数与 Metadata 的通用规范见 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 资源选型

| 场景 | 资源类型 | 关键限制 |
| --- | --- | --- |
| 单可用区集群 | `ALIYUN::HBase::Cluster` | 必填 `ZoneId`；引擎可选 `hbase`、`hbaseue`（增强版）、`bds` |
| 主/备/仲裁多可用区集群 | `ALIYUN::HBase::MultiZoneCluster` | 仅支持 `hbaseue` 引擎；`EngineVersion` 与 `ArchVersion` 均固定 `2.0` |

- 用户未要求多可用区容灾时用 `Cluster`；要求多可用区、主备或仲裁部署时用 `MultiZoneCluster`。
- 引擎与版本必须匹配（见各资源约束）。单个场景的选择（某种计费方式、引擎或规格）不能推广为产品的全局限制。

## 共同属性（两类资源均适用）

以下属性均为各自资源 `Properties` 的直接子字段；提供的官方摘要未包含嵌套配置对象或列表项。遇到未覆盖的嵌套字段，必须查询目标资源的官方 schema 确认完整属性路径，区分 Properties、配置对象与列表项，不得凭字段名或 API/SDK 参数推断 ROS 层级。

| 属性 | 类型 | 必填性 | 约束与启用条件 |
| --- | --- | --- | --- |
| `PayType` | string | 必填 | 语义取值 `Prepaid`（包年包月）、`Postpaid`（按量付费）。schema `AllowedValues` 还接受别名：`PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`、`Subscription`、`PrePaid`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE`。别名不改变计费语义；用户指定写法时逐字保留，不擅自改写 |
| `PeriodUnit` | string | 条件必填 | 仅包年包月（Prepaid）实例需要；`AllowedValues`：`Month`、`Year`、`month`、`year` |
| `Period` | integer | 条件必填 | 包年包月购买时长；`PeriodUnit=year` 时取值 1–3；`PeriodUnit=month` 时范围摘要截断，以官方文档为准 |
| `AutoRenewPeriod` | integer | 可选 | 自动续费周期，单位月；默认 0 表示关闭自动续费；其余启用条件摘要截断，以官方文档为准 |
| `ClusterName` | string | 可选 | schema `AllowedPattern`：`^[a-zA-Z0-9_-]{2,30}$`。官方文字描述（2–128 字符、字母开头）与该正则不一致，离线校验以更严格的 schema 正则为准；稳妥命名取交集：2–30 位、字母开头、仅字母/数字/下划线/连字符 |
| `DeletionProtection` | boolean | 可选 | 集群释放（删除）保护，默认 `false` |
| `MasterInstanceType` | string | 可选 | master 节点规格；可调用 `DescribeAvailableResource` 查询可用值 |
| `ResourceGroupId` | string | 可选 | 资源组 ID，可在资源组控制台查询；留空时的归属行为摘要截断，以官方文档为准 |
| `SecurityIPList` | string | 可选 | 白名单 IP，多个用英文逗号分隔；设置为 `127.0.0.1` 会禁止所有地址访问实例 |
| `VpcId` | string | 可选 | VPC ID；官方描述称其与 `VSwitchId` 均留空时使用经典网络（仅 `Cluster` 有 `VSwitchId` 属性；`MultiZoneCluster` 的交换机由三个可用区专属必填字段指定） |

## ALIYUN::HBase::Cluster（单可用区）

用途：创建单可用区 HBase 集群。必填属性（`Properties` 直接子字段）：

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `CoreInstanceType` | string | 核心节点规格；可调用 `DescribeAvailableResource` 查询可用值 |
| `Engine` | string | `AllowedValues`：`hbase`、`hbaseue`、`bds` |
| `EngineVersion` | string | 与引擎联动：`hbase`→`1.1`/`2.0`；`hbaseue`→`2.0`；`bds`→`1.0`。schema `AllowedValues`：`1.0`、`1.1`、`2.0`，合法组合按引擎核对 |
| `NodeCount` | integer | 核心节点数；单节点实例固定为 1，其余取值范围摘要截断，生成前查官方 schema |
| `PayType` | string | 见共同属性节 |
| `ZoneId` | string | 可用区 ID |

专属可选属性：

| 属性 | 类型 | 约束与启用条件 |
| --- | --- | --- |
| `VSwitchId` | string | 交换机 ID；与 `VpcId` 配合使用，两者均留空时使用经典网络；使用专有网络时通常 `Ref` 引用模板中已声明的交换机资源或调用方参数 |
| `DiskType` | string | `AllowedValues`：`cloud_efficiency`、`cloud_essd_pl1`、`cloud_ssd`、`local_hdd_pro`、`local_ssd_pro` |
| `DiskSize` | integer | 节点磁盘容量，单位 GB；单节点模式 20–500 GB，步长及其他模式范围摘要截断，以官方文档为准 |
| `ColdStorageSize` | integer | 冷存储容量，单位 GB；0 表示关闭；启用时自 800 GB 起，上限摘要截断，查官方 schema |
| `EncryptionKey` | string | 云盘加密密钥 ID；未启用加密时为空。摘要提示加密开启后不可关闭（文本截断，启用前以官方文档核实） |

## ALIYUN::HBase::MultiZoneCluster（多可用区）

用途：创建主、备、仲裁三可用区部署的 HBase 增强版集群，当前仅支持 `hbaseue`。全部 19 个必填属性（`Properties` 直接子字段）：

| 属性 | 类型 | 约束 |
| --- | --- | --- |
| `ArchVersion` | string | 部署架构版本；`AllowedValues`：`2.0`（当前仅支持） |
| `Engine` | string | `AllowedValues`：`hbaseue` |
| `EngineVersion` | string | `AllowedValues`：`2.0` |
| `MultiZoneCombination` | string | 可用区组合；支持的组合在购买页或调用 `DescribeMultiZoneAvailableRegions` 查询 |
| `PrimaryZoneId` | string | 主可用区 ID |
| `PrimaryVSwitchId` | string | 主可用区交换机 ID，必须位于 `PrimaryZoneId` 对应可用区 |
| `StandbyZoneId` | string | 备可用区 ID |
| `StandbyVSwitchId` | string | 备可用区交换机 ID，必须位于 `StandbyZoneId` 对应可用区 |
| `ArbiterZoneId` | string | 仲裁可用区 ID |
| `ArbiterVSwitchId` | string | 仲裁可用区交换机 ID，必须位于 `ArbiterZoneId` 对应可用区 |
| `CoreInstanceType` | string | 核心节点规格；可调用 `DescribeAvailableResource` 查询 |
| `CoreNodeCount` | integer | 核心节点数 2–20，且为 2 的倍数 |
| `CoreDiskType` | string | 核心节点磁盘类型；取值 `cloud_efficiency`、`cloud_ssd`、`local_hdd_pro`、`local_ssd_pro`（不含 `cloud_essd_pl1`） |
| `CoreDiskSize` | integer | 核心节点磁盘 400–64000 GB，步长 40 GB |
| `LogInstanceType` | string | 日志节点规格；文档提示可调用 `DescribeInstanceType` 查询（接口链接截断，使用前核实） |
| `LogNodeCount` | integer | 日志节点数 4–400，且为 4 的倍数 |
| `LogDiskType` | string | 日志节点磁盘类型；取值同 `CoreDiskType` |
| `LogDiskSize` | integer | 日志节点磁盘 400–64000 GB，步长 40 GB |
| `PayType` | string | 见共同属性节 |

可用区配置要求：三个 `*ZoneId` 与对应 `*VSwitchId` 必须逐一配对（交换机位于对应可用区），且整体满足 `MultiZoneCombination` 指定的组合；组合与交换机归属无法离线确认时，以查询 API 或调用方输入为准。

可选属性仅为共同属性节所列（`AutoRenewPeriod`、`ClusterName`、`DeletionProtection`、`MasterInstanceType`、`Period`、`PeriodUnit`、`ResourceGroupId`、`SecurityIPList`、`VpcId`），约束与 `Cluster` 同名属性一致。本资源没有 `ZoneId`、`NodeCount`、`VSwitchId`、`DiskSize`、`DiskType`、`ColdStorageSize`、`EncryptionKey` 属性，不得套用。

## 资源关系与创建依赖

- 网络（Cluster）：`VpcId`、`VSwitchId` 填写已有 VPC 与交换机 ID，可 `Ref` 引用模板中已声明的网络资源或调用方参数；两者均留空时使用经典网络。
- 网络（MultiZoneCluster）：三组可用区/交换机为必填前置依赖，每个交换机必须位于其对应可用区；交换机 ID 可 `Ref` 引用模板中已声明的网络资源，也可引用调用方提供的已有交换机参数，不强制在模板内新建网络资源；如需在模板内声明，具体网络资源类型与属性以 ROS 官方资源目录为准，不虚构。`VpcId` 可选。
- 创建前校验：每个交换机属于其对应可用区，且 `MultiZoneCombination` 与三个可用区的组合匹配。
- 规格与组合查询：`CoreInstanceType`、`MasterInstanceType` 用 `DescribeAvailableResource`；`LogInstanceType` 用 `DescribeInstanceType`；`MultiZoneCombination` 用购买页或 `DescribeMultiZoneAvailableRegions`。这些属运行时/库存查询，离线模板生成阶段无法核实。

## 返回值（Fn::GetAtt 可用属性）

两资源可用输出属性相同：`ClusterId`、`ServiceConnAddrs`、`SlbConnAddrs`、`ThriftConn`、`UiProxyConnAddrInfo`、`ZkConnAddrs`。

- `ClusterId` 为集群 ID；输出集群 ID 的最短结构：`{"Fn::GetAtt": ["<已声明资源逻辑ID>", "ClusterId"]}`。
- `ServiceConnAddrs` 等为复合结构，内部字段未在离线材料中给出；引用子字段前查询官方 schema，不得凭字段名推断层级。

## 易错差异

- 引擎枚举：`Cluster.Engine` 允许 `hbase`/`hbaseue`/`bds`；`MultiZoneCluster.Engine` 仅 `hbaseue`，且 `EngineVersion`、`ArchVersion` 均固定 `2.0`，不得填写 hbase/bds，不要套用 `Cluster` 的三引擎选择。
- 磁盘类型：`Cluster.DiskType` 含 `cloud_essd_pl1`；`MultiZoneCluster.CoreDiskType`/`LogDiskType` 的取值列表不含 `cloud_essd_pl1`，且为必填，勿跨资源混用枚举。
- 节点与磁盘字段：`Cluster` 用 `NodeCount` 加 `DiskSize`/`DiskType`；`MultiZoneCluster` 拆分为 Core/Log 两组节点数与磁盘字段（`CoreNodeCount` 2–20、2 的倍数；`LogNodeCount` 4–400、4 的倍数），字段名与范围均不同，不可互换。
- 网络字段：`Cluster` 用 `ZoneId` 加可选 `VpcId`/`VSwitchId`；`MultiZoneCluster` 用三组 `*ZoneId`/`*VSwitchId`（全部必填）加 `MultiZoneCombination`，没有单独的 `VSwitchId` 属性。
- 属性集差异：`ZoneId`、`NodeCount`、`VSwitchId`、`DiskSize`、`DiskType`、`ColdStorageSize`、`EncryptionKey` 仅存在于 `Cluster`，不得写入 `MultiZoneCluster`。
- `ClusterName`：正文 2–128 字符与 `AllowedPattern` `^[a-zA-Z0-9_-]{2,30}$` 冲突，离线校验以 `AllowedPattern` 为准，稳妥命名取交集（见共同属性节）。
- `PayType`：正文规范值 `Prepaid`/`Postpaid` 与 `AllowedValues` 大小写变体并存，按用户指定写法逐字填写。

## 引用与命名通用规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` 与 `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。禁止固化测试题 ID 不代表可以忽略当前用户的命名要求。
- `Ref` 的合法目标：已声明资源、已声明参数，或支持的 ROS 伪参数（如 `ALIYUN::Region`）。
- `Fn::GetAtt` 的合法目标：仅限已声明资源的合法属性（如本页资源的 `ClusterId`）；不能把参数或伪参数当作被取属性的资源。以上两条分别适用，不得合并为同一组合法目标。

## 模板编写规则

- 最小属性集：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；常用可选能力见上文，按启用条件选用。
- 用户指定值必须落实：用户明确指定的模式、版本、规格与命名必须落实到对应 ROS 属性并逐字保留，即使等于服务默认值也显式写入；未授权改动的部分必须保留。
- 条件开关：用 `Conditions` 加 `Fn::Equals` 基于字符串参数切换环境时，最短结构为 `{"Fn::Equals": [{"Ref": "<String参数名>"}, "<允许取值>"]}`；受条件控制的资源，其相关输出应挂相同 `Condition`，避免引用未创建的资源。
- 参数类型映射：integer 属性（如 `NodeCount`、`CoreDiskSize`、`CoreNodeCount`、`LogDiskSize`、`LogNodeCount`、`Period`）对应 `Number` 参数；string 属性对应 `String` 参数。
- `AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写，不自行添加。
- 编辑既有模板时只调整目标资源；产品资源类型约束只适用于本次涉及的资源，不据此删除既有非目标资源。
- 任务必需但本页未确认的字段，查询目标资源官方 schema（ROS `GetResourceType`）或官方文档；无法确认时在交付说明中注明，不引入未核实的取值或部署能力描述。

## 典型场景示例（局部结构，占位符）

通过 ROS 模板创建单可用区 HBase 集群并输出集群 ID 的最短局部结构，不是完整模板。`<...>` 均为占位符：逻辑 ID 与参数名以用户指定为准并逐字保留，参数需在 `Parameters` 中声明（`String`/`Number`），由调用方提供；未列出的可选属性不主动添加：

```json
{
  "Resources": {
    "<用户指定的集群逻辑ID>": {
      "Type": "ALIYUN::HBase::Cluster",
      "Properties": {
        "CoreInstanceType": { "Ref": "<规格参数名>" },
        "Engine": { "Ref": "<引擎参数名>" },
        "EngineVersion": { "Ref": "<引擎版本参数名>" },
        "NodeCount": { "Ref": "<节点数参数名>" },
        "PayType": { "Ref": "<计费参数名>" },
        "ZoneId": { "Ref": "<可用区参数名>" }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": { "Fn::GetAtt": ["<用户指定的集群逻辑ID>", "ClusterId"] }
    }
  }
}
```

`Engine` 与 `EngineVersion` 取值必须匹配。如需专有网络，可在模板内声明 VPC 与交换机资源并在 `VpcId`/`VSwitchId` 中 `Ref` 引用，或直接引用调用方提供的已有网络 ID 参数；多可用区场景改用 `MultiZoneCluster` 并按上表补齐全部必填属性。

## 离线校验清单

- 模板 JSON 可解析，资源类型拼写正确。
- 必填属性齐全；条件必填满足（`Prepaid` 时 `PeriodUnit`/`Period`）。
- 枚举与联动：`Cluster` 的 `Engine` 与 `EngineVersion` 匹配；`MultiZoneCluster` 的 `Engine`/`EngineVersion`/`ArchVersion` 符合仅 hbaseue/2.0 的约束；`PayType`、`DiskType`/`CoreDiskType`/`LogDiskType`、`PeriodUnit` 在各自 `AllowedValues` 内；`ClusterName` 满足 `AllowedPattern`。
- 数值约束：`MultiZoneCluster` 的 `CoreNodeCount` 为 2–20 且为 2 的倍数，`LogNodeCount` 为 4–400 且为 4 的倍数，`CoreDiskSize`/`LogDiskSize` 为 400–64000 GB 且步长 40 GB。
- 网络依赖：三组 `*VSwitchId` 位于对应 `*ZoneId`；`MultiZoneCombination` 为地域支持的组合；`Cluster` 的 `VpcId`/`VSwitchId` 均留空时按经典网络理解。
- 引用合法：`Ref`/`Fn::GetAtt` 目标符合上文规则且两运算符分别核对；逻辑 ID 与用户指定逐字一致；输出属性在可用列表内；条件资源与相关输出的 `Condition` 一致。
- 本清单仅覆盖模板生成与离线校验；规格库存、权限、部署与运行时健康未验证。

## 查询顺序、重试与待核实项

1. 字段与约束确认顺序：本参考与随附离线官方知识 → ROS `GetResourceType`（目标资源 schema）→ 官方文档页（文末 URL）→ 取值查询 API（`DescribeAvailableResource`、`DescribeInstanceType`、`DescribeMultiZoneAvailableRegions`）。编辑环境提供离线官方知识时优先使用；来源 URL 仅记录出处，不需要网络访问。
2. 元数据或文档查询遇到临时故障（如服务暂时不可用、网络解析失败）时：短暂等待后原样重试同一调用一次，或改用离线官方知识与已核实 URL；仍失败则如实报告临时失败，不得据此判定 API 不受支持或产品/资源不存在，也不得改用猜测值。
3. 官方摘要截断处，任务涉及时必须查官方 schema 或文档核实，不得猜测补全；无法确认时在交付中说明。待核实项：
   - Cluster：`NodeCount` 非单节点场景取值；`DiskSize` 步长与非单节点范围；`ColdStorageSize` 上限（800 GB 起）；`Period` 在 Month 单位下的范围；`EncryptionKey` 加密关闭限制细节；`ResourceGroupId` 留空时的归属行为。
   - 两资源：`AutoRenewPeriod` 启用条件。
   - MultiZoneCluster：`MultiZoneCombination` 的具体组合取值；`LogInstanceType` 查询接口（文档写作 `DescribeInstanceType`，链接截断）。
   - 连接地址类输出（`ServiceConnAddrs` 等）的内部结构。

## 官方来源

- `ALIYUN::HBase::Cluster`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-cluster
- `ALIYUN::HBase::MultiZoneCluster`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-hbase-multizonecluster
- 字段类型、枚举、`AllowedValues`/`AllowedPattern` 与输出属性依据随任务提供的官方 `GetResourceType` 属性摘要核对；摘要截断处以官方文档为准。
