# 灵骏 EFLO ROS 产品参考

本页地址：`knowledge://clouds/aliyun/products/eflo/eflo.md`。适用于在阿里云 ROS 原生模板（本文示例为 JSON）中生成或修改灵骏 EFLO 资源，核心资源为 `ALIYUN::Eflo::Cluster`（灵骏集群）与 `ALIYUN::Eflo::Vcc`（灵骏云上连接）。字段、约束与输出依据官方 ROS 资源目录（ListResourceTypes）与 GetResourceType 属性摘要的离线快照整理（来源见文末）；快照存在截断或版本差异时，以实时官方 schema 为准。本页仅支持模板语法与资源定义一致性校验，不声称库存、权限、云端部署或运行时健康已验证。

## 导航

- [资源关系与依赖](#资源关系与依赖)
- [ALIYUN::Eflo::Cluster](#aliyuneflocluster)
- [ALIYUN::Eflo::Vcc](#aliyuneflovcc)
- [条件约束与易错差异](#条件约束与易错差异)
- [模板编写通用规则](#模板编写通用规则)
- [典型场景最短示例](#典型场景最短示例)
- [离线校验清单](#离线校验清单)
- [查询顺序与重试](#查询顺序与重试)
- [官方来源](#官方来源)

## 资源关系与依赖

- `ALIYUN::Eflo::Vcc` 将一个已存在的灵骏 VPD（`Properties.VpdId`）连接到 VPC（`Properties.VpcId`），连接使用指定可用区（`Properties.ZoneId`）下的 vSwitch（`Properties.VSwitchId`）。VPD 必须预先存在，Vcc 不创建、不拥有该 VPD。
- `ALIYUN::Eflo::Cluster` 创建空灵骏集群及其拥有的初始空节点组（`Properties.InitialNodeGroup`），不购买、不导入节点；更多节点组与节点分配由专门的节点组资源管理（确切资源类型名以官方资源目录为准，摘要此处截断）。
- 集群网络二选一：复用既有 VPD 用 `Properties.VpdId`（可配 `Properties.SubnetIds` 指定该 VPD 下既有灵骏子网），或经 `Properties.NewVpdInfo` 在 CreateCluster 时新建网络；两者互斥，不得同时填写。Cluster 使用 `VpdId` 时不创建、不删除该 VPD；删除仅调用 DeleteCluster，`NewVpdInfo` 所建网络是否随删回收在摘要中被截断，使用前以官方文档确认。
- Cluster 与 Vcc 可引用同一个既有 VPD，二者之间没有必然的创建依赖；`VpcId`、`VSwitchId`、`ZoneId` 等均为已有资源标识，需由调用方参数提供或引用模板内已声明资源。属性中用 `Ref` / `Fn::GetAtt` 引用其他资源即形成隐式依赖；仅当确有创建顺序要求且无属性引用时才显式写 `DependsOn`（值为目标资源逻辑 ID），不要凭空给相互独立的资源添加依赖。
- `Properties.ConnectionType` 为 `CENTR` 时，Vcc 依赖已有 CEN 实例（`Properties.CenId` 条件必填，跨账号场景可配 `Properties.CenOwnerId`）；为 `VPC` 时表示直连 VPC。
- 可用输出：Cluster 仅 `ClusterId`，Vcc 仅 `VccId`。`Fn::GetAtt` 不得获取未列出的属性（例如向 Cluster 取 `VpdId`）；若 Vcc 需要使用集群经 `NewVpdInfo` 新建的 VPD，先查官方 schema 确认可用输出，或改用参数/独立资源提供的已有 VPD，不得臆造引用目标。

## ALIYUN::Eflo::Cluster

创建空灵骏集群（不购买或导入节点）。以下属性均位于 `Resources.<逻辑ID>.Properties` 下。

### 必填属性

| 属性路径 | 类型 | 约束 | 说明 |
| --- | --- | --- | --- |
| `Properties.ClusterName` | string | `Length.Min = 1` | 空灵骏集群的名称 |
| `Properties.InitialNodeGroup` | map | — | 集群拥有的初始空节点组，不购买或导入节点；内部键名摘要未展开，使用前必须查官方 schema，不得凭字段名推断；可整体经 `Json` 参数 `Ref` 传入 |

### 可选属性（仅按需启用）

| 属性路径 | 类型 | 约束 | 说明 |
| --- | --- | --- | --- |
| `Properties.ClusterDescription` | string | — | 创建时赋予的集群描述 |
| `Properties.ClusterType` | string | `AllowedValues: ["Lite"]` | 灵骏集群类型，当前版本仅支持 `Lite` |
| `Properties.HpnZone` | string | `Length.Min = 1` | 随节点库存分配的灵骏物理集群标识；填写前需确认实际分配，不得臆造取值，本页不证明库存可用 |
| `Properties.IpAllocationPolicy` | list | `Length.Min = 1` | 集群 bond IP 分配策略；当前版本列表项仅支持 `BondPolicy`；子网（Subnet）取值为 CIDR 块，不是子网 ID；列表项完整结构以官方 schema 为准 |
| `Properties.NewVpdInfo` | map | — | 由 CreateCluster 新建的网络配置；与 `VpdId`、`SubnetIds` 互斥；内部键名需查官方 schema |
| `Properties.NimizVSwitches` | list | — | 既有节点 vSwitch ID 列表（官方拼写即 `NimizVSwitches`） |
| `Properties.OpenEniJumboFrame` | boolean | — | 是否为网络接口启用巨帧 |
| `Properties.ResourceGroupId` | string | `Length.Min = 1` | 资源组 ID；省略时继承资源栈的资源组；更新时若未继承到资源组则恢复初始资源组 |
| `Properties.SecurityGroupId` | string | `Length.Min = 1` | 集群使用的既有安全组 |
| `Properties.SubnetIds` | list | — | `VpdId` 所指 VPD 内的既有灵骏子网 ID 列表，与 `VpdId` 配合使用 |
| `Properties.Tags` | list | `Length.Max = 21` | 创建时最多 21 个标签；列表项含 `Key`、`Value`（路径 `Properties.Tags[*].Key`、`Properties.Tags[*].Value`） |
| `Properties.TailIpVersion` | string | — | 集群网络的 IP 版本；取值枚举摘要未给出，需查官方 schema |
| `Properties.VSwitchId` | string | `Length.Min = 1` | 集群使用的既有 vSwitch |
| `Properties.VSwitchZoneId` | string | `Length.Min = 1` | 既有 vSwitch 所在可用区 |
| `Properties.VpcId` | string | `Length.Min = 1` | 集群使用的既有 VPC |
| `Properties.VpdId` | string | `Length.Min = 1` | 既有灵骏 VPD，本资源不创建、不删除该 VPD；与 `NewVpdInfo` 互斥 |

### 输出

- 可用输出属性：`ClusterId`，通过 `Fn::GetAtt` 获取。官方目录仅列出该输出，不得臆造 `VpdId` 等返回值。

## ALIYUN::Eflo::Vcc

创建灵骏云上连接（VCC），把既有灵骏 VPD 接入 VPC。以下属性均位于 `Resources.<逻辑ID>.Properties` 下。

### 必填属性

| 属性路径 | 类型 | 约束 | 说明 |
| --- | --- | --- | --- |
| `Properties.Bandwidth` | integer | `Range: Min = 1000, Max = 400000` | 带宽，单位 Mbps；变更带宽触发资源替换，本资源不编排升配订单 |
| `Properties.BgpCidr` | string | `Length.Min = 1` | 互联网络的 CIDR 网段 |
| `Properties.ConnectionType` | string | `AllowedValues: ["VPC", "CENTR"]` | 连接类型：`VPC` 为直连 VPC，`CENTR` 为经 CEN 连接 |
| `Properties.VSwitchId` | string | `Length.Min = 1` | 连接使用的 vSwitch ID |
| `Properties.VccName` | string | `Length.Min = 1` | 灵骏连接名称 |
| `Properties.VpcId` | string | `Length.Min = 1` | 连接使用的 VPC ID |
| `Properties.VpdId` | string | `Length.Min = 1` | 要连接的既有灵骏 VPD，本资源不拥有该 VPD |
| `Properties.ZoneId` | string | `Length.Min = 1` | 灵骏连接所在可用区 |

### 条件必填属性

| 属性路径 | 类型 | 约束 | 启用条件 |
| --- | --- | --- | --- |
| `Properties.CenId` | string | `Length.Min = 1` | `ConnectionType = CENTR` 时必填，取已有 CEN 实例 ID；为 `VPC` 时不需要 |

### 可选属性（仅按需启用）

| 属性路径 | 类型 | 约束 | 说明 |
| --- | --- | --- | --- |
| `Properties.AccessCouldService` | boolean | — | 是否启用云服务访问；官方属性名即 `AccessCouldService`，不是 `AccessCloudService` |
| `Properties.BgpAsn` | integer | — | BGP 自治系统号 |
| `Properties.CenOwnerId` | string | — | CEN 实例所属账号 ID（跨账号场景） |
| `Properties.Description` | string | — | 创建时赋予的连接描述 |
| `Properties.ResourceGroupId` | string | — | 创建时分配的资源组 ID |
| `Properties.Tags` | list | `Length.Max = 20` | 创建时最多 20 个标签；列表项含 `Key`、`Value`（路径 `Properties.Tags[*].Key`、`Properties.Tags[*].Value`） |
| `Properties.VccId` | string | `Length.Min = 1` | 已购买、未配置的包年包月 VCC 实例 ID，传入则仅做配置；省略时 CreateVcc 下单新购；删除不退还已购订阅（摘要此处截断，完整语义以官方为准） |

### 输出

- 可用输出属性：`VccId`，通过 `Fn::GetAtt` 获取。注意区分：输入属性 `VccId` 用于接管既有订阅实例，输出属性 `VccId` 是创建/配置完成后返回的连接 ID，同名不同义。

## 条件约束与易错差异

- 资源类型名区分大小写，必须逐字使用官方目录写法 `ALIYUN::Eflo::Cluster`、`ALIYUN::Eflo::Vcc`；不得按产品简称改写为 `ALIYUN::EFLO::Cluster` 等大小写变体。
- 官方拼写即 `NimizVSwitches`、`AccessCouldService`，不要按直觉“纠正”拼写。
- 同名字段跨资源约束不同：`VpcId`、`VSwitchId`、`VpdId` 在 Cluster 中可选、在 Vcc 中必填；`Tags` 创建上限 Cluster 为 21、Vcc 为 20。必须按所属资源逐一核对，不得凭字段名或 API/SDK 参数推断 ROS 层级与必填性。
- 网络语义区分：`Properties.IpAllocationPolicy` 列表项中子网取值是 CIDR 块，不是子网 ID；`Properties.SubnetIds` 才是既有灵骏子网 ID 列表，二者不可混淆。
- `Bandwidth` 为替换型属性（变更触发资源替换），不要按普通可原地更新属性处理；取值必须为 1000–400000 的整数。
- Cluster 的 `ResourceGroupId` 有继承与恢复语义（见上表），不是简单可选字符串。
- 枚举现状：`ClusterType` 当前仅 `Lite`；`ConnectionType` 仅 `VPC`、`CENTR`。版本可能变化，以官方 schema 为准。
- 摘要未展开或截断处：`InitialNodeGroup`、`NewVpdInfo` 内部键名，`IpAllocationPolicy` 列表项完整结构，`TailIpVersion` 枚举，节点组资源类型名，`NewVpdInfo` 删除回收与 `VccId` 退订细节。任务必需时查 ROS `GetResourceType` 官方 schema；无法确认时在交付说明中写明，不得编造子字段或取值。

## 模板编写通用规则

1. 逻辑 ID 逐字保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的参数名、输出名与引用表达式同样逐项保留；未授权改动的内容一律原样保留。本页不固化任何场景的具体 ID，但这不意味着可以忽略当前用户的命名要求；示例占位符不是默认命名。
2. 属性填写边界：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选属性或默认值；用户文字指定的资源模式、版本、规格与取值必须落实到对应 ROS 属性，即使等于服务默认值也显式写入。可选能力（如 `AccessCouldService`、`BgpAsn`、`Tags`）可按需介绍并说明启用条件，是否写入由用户要求决定。
3. `Ref` 的合法目标：已声明的资源、已声明的参数，或支持的 ROS 伪参数（具体清单以 ROS 官方文档为准）；不得引用未声明的目标。引用参数返回参数值；引用资源的返回值语义以该资源的官方定义为准。
4. `Fn::GetAtt` 的合法目标：只能是已声明资源的合法输出属性（本产品为 Cluster 的 `ClusterId`、Vcc 的 `VccId`）；不能把参数或伪参数作为被取属性的资源。`Ref` 与 `Fn::GetAtt` 的合法目标集合不同，不得混用或合并为同一组合法目标。
5. 每个资源显式写出 `Properties`。map 类属性（如 `Properties.InitialNodeGroup`）可经 `Type` 为 `Json` 的参数整体 `Ref` 传入；`Bandwidth` 等整数属性对应 `Number` 类型参数。
6. 条件创建：需要按开关参数选择是否创建资源时，使用 `Conditions` + `Fn::Equals`（第一个操作数 `Ref` 开关参数，第二个为期望值），开关参数可用 `AllowedValues` 约束取值；资源与对应输出均绑定 `Condition`，条件为假时资源不创建、输出不产生。
7. 参数元数据：`NoEcho`、`AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写，不主动添加。
8. 适用边界：本页资源类型与约束仅适用于上述两类资源；修改既有模板时不得据此删除既有非目标资源；场景性选择（如某次只用部分资源）不能推广为产品全局限制。

## 典型场景最短示例

场景：创建灵骏集群（复用既有 VPD）并为该 VPD 配置 Vcc 云上连接（直连 VPC）。以下为占位符局部骨架，仅说明结构、引用与依赖写法，不是可直接部署的完整模板；`<...>` 均需按用户输入与官方 schema 替换，逻辑 ID 与参数名以用户指定为准，其余必填属性按上表补齐。

```json
{
  "Resources": {
    "<集群逻辑ID>": {
      "Type": "ALIYUN::Eflo::Cluster",
      "Properties": {
        "ClusterName": {"Ref": "<集群名称String参数>"},
        "InitialNodeGroup": {"Ref": "<初始节点组Json参数>"},
        "VpdId": {"Ref": "<已有VPD参数>"}
      }
    },
    "<连接逻辑ID>": {
      "Type": "ALIYUN::Eflo::Vcc",
      "Properties": {
        "VccName": {"Ref": "<连接名称String参数>"},
        "VpdId": {"Ref": "<已有VPD参数>"},
        "VpcId": {"Ref": "<已有VPC参数>"},
        "VSwitchId": {"Ref": "<已有vSwitch参数>"},
        "ZoneId": {"Ref": "<可用区String参数>"},
        "ConnectionType": "VPC",
        "Bandwidth": {"Ref": "<带宽Number参数>"},
        "BgpCidr": {"Ref": "<互联CIDRString参数>"}
      }
    }
  },
  "Outputs": {
    "<集群ID输出名>": {"Value": {"Fn::GetAtt": ["<集群逻辑ID>", "ClusterId"]}},
    "<连接ID输出名>": {"Value": {"Fn::GetAtt": ["<连接逻辑ID>", "VccId"]}}
  }
}
```

- 两个资源经 `Ref` 引用同一个既有 VPD 参数，彼此间没有属性引用，因此没有隐式依赖；如业务确需先建集群再配置连接且无属性引用，才在连接资源上显式添加指向集群逻辑 ID 的 `DependsOn`。
- 示例中 `ConnectionType` 取 `VPC` 仅为演示直连写法，不构成全局限制；取 `CENTR` 时须补条件必填的 `CenId`（跨账号再配 `CenOwnerId`）。
- 可验证输出：集群 `ClusterId`、连接 `VccId`，均经 `Fn::GetAtt` 从对应已声明资源获取；其他返回值需官方确认后再使用。离线校验只核对表达式与资源定义一致，不声称云端返回值已验证。

按开关参数条件创建时，条件定义与资源、输出的绑定写法（占位符局部示例，属性不完整，实际模板须补齐必填与条件必填属性）：

```json
{
  "Conditions": {
    "<条件名>": {"Fn::Equals": [{"Ref": "<开关参数名>"}, "<期望值>"]}
  },
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "ALIYUN::Eflo::Vcc",
      "Condition": "<条件名>",
      "Properties": {
        "VpdId": {"Ref": "<参数名>"},
        "ConnectionType": {"Ref": "<参数名>"}
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": {"Fn::GetAtt": ["<资源逻辑ID>", "VccId"]}
    }
  }
}
```

## 离线校验清单

1. JSON 可解析并回读确认；`ROSTemplateFormatVersion` 为 `2015-09-01`，顶层结构符合 ROS 原生模板规范。
2. 资源 `Type` 与官方目录逐字一致（含大小写）：`ALIYUN::Eflo::Cluster`、`ALIYUN::Eflo::Vcc`；每个资源显式写出 `Properties`。
3. 必填属性齐全；类型与取值满足 `AllowedValues`、`Range`、`Length` 约束（`Bandwidth` 为 1000–400000 的整数、字符串 `Min 1`、`Tags` 上限 Cluster 21 / Vcc 20）。
4. 条件必填与互斥规则成立：`CENTR` ⇒ `CenId`；`NewVpdInfo` 不与 `VpdId` / `SubnetIds` 同时出现。
5. 每个 `Ref` 指向已声明资源/参数/支持的伪参数；每个 `Fn::GetAtt` 指向已声明资源且属性在其输出清单内（`ClusterId` / `VccId`）。
6. 用户明确指定的逻辑 ID、参数名、输出名、属性引用与要求保留内容逐项核对，未被改名或替换；用户显式指定的取值已写入对应属性；参数元数据按用户指定填写；未授权改动的内容未被修改。
7. 仅包含用户要求的资源与输出；未主动补齐可选默认值。
8. 使用条件时，资源与输出的 `Condition` 绑定及 `Fn::Equals` 表达式与题意一致。
9. 任务必需但未确认的字段已查询目标官方 schema，无法确认时显式说明；校验范围仅限模板语法与资源定义一致性，不宣称库存、权限、部署结果或运行时健康已验证。

## 查询顺序与重试

1. 先读本页获取已核实的字段、约束与资源关系。
2. 本页未覆盖或存疑的字段（嵌套键名、枚举、输出属性、版本差异），用 ROS `GetResourceType`（API 版本 2019-09-10，参数 `ResourceType`）核对目标官方 schema：环境提供 `aliyun_api` 时经 `product="ros"`、`action="GetResourceType"` 调用；仅提供文档/元数据工具时经 `aliyun_api_doc` 查询 `ROS/GetResourceType`。不得凭字段名或 API/SDK 参数推断 ROS 属性层级。
3. 瞬时失败处置：`GetResourceType` 元数据暂不可用或文档搜索出现网络/DNS 错误时，短暂等待后对同一调用重试一次；仍失败则如实报告临时失败，不得当作“API 不支持”，也不得转而凭记忆臆造 schema。可继续使用本页离线知识，但对未确认字段须显式说明。
4. 无法确认的字段在交付说明中标注，不臆造参数值或部署能力。

## 官方来源

- 资源目录与属性摘要（本页字段约束的离线快照来源，覆盖 `ALIYUN::Eflo::Cluster`、`ALIYUN::Eflo::Vcc`）：ROS ListResourceTypes，https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-listresourcetypes
- 实时核对入口：ROS `GetResourceType` API（版本 2019-09-10）及对应官方资源文档；本页未展开的嵌套字段与截断说明以实时官方 schema 为准。
