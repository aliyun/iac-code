# 微服务引擎 MSE

本页是阿里云微服务引擎 MSE 在 ROS 原生模板中的产品知识参考，页面路径 `knowledge://clouds/aliyun/products/mse/mse.md`。覆盖 `ALIYUN::MSE::Cluster`（创建 MSE 集群）与 `DATASOURCE::MSE::Clusters`（查询 MSE 集群），适用于生成或修改阿里云 ROS JSON 模板（`ROSTemplateFormatVersion` 为 `2015-09-01`）及离线静态结构校验。字段与约束依据阿里云官方 ROS 资源文档的离线摘录（GetResourceType 属性摘要）逐项核实，来源见文末；离线摘要存在截断，凡被截断的枚举、版本值、数量约束及本页未覆盖的字段结构，使用前应查询目标资源官方 schema（`ROS/GetResourceType`）或官方文档，无法确认时在交付说明中注明，不得填写猜测值。本页属性路径均指资源 `Properties` 下的字段，嵌套配置对象与列表项结构单独注明。本页仅支撑模板生成与离线静态校验，不表示云端库存、权限、部署能力或运行时健康已验证。

## 导航

- 查阅顺序与工具选择：未覆盖字段的核实途径与临时失败重试
- 通用模板规则：逻辑 ID 保留、`Ref` / `Fn::GetAtt` 引用边界、属性填写原则
- 资源关系与依赖：创建型资源与数据源资源的配合方式
- `ALIYUN::MSE::Cluster`（创建集群）：必填属性、可选属性与启用条件、输出属性
- `DATASOURCE::MSE::Clusters`（查询集群）：过滤属性、输出属性
- 易错差异、典型场景示例、必要校验、官方来源

## 查阅顺序与工具选择

1. 先读本页对应资源小节，确认必填属性、枚举与条件约束。
2. 本页未覆盖的字段、未完整给出的枚举或版本差异：查 `ROS/GetResourceType` 官方 schema 核实后再写入模板；无法确认时向用户说明，不得虚构。工具名以当前环境实际提供的工具列表为准：iac-aliyun 技能约定为 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<完整资源类型名>"})`；部分环境提供的是 `aliyun_api_doc`（同样传 `product="ros"`、`action="GetResourceType"`），按该工具实际参数约定调用；不得调用环境中不存在的工具名。
3. 用法与语义问题：用 `aliyun_doc_search` 查官方文档，ROS 文档传 `category_id=28850`。

需要核实字段时，查询对应资源类型的 `GetResourceType` 与官方资源页。

## 通用模板规则

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID；不得自行改名、添加后缀或用示例名称替代。
- 引用规则（两个运算符合法目标不同，不得合并为同一组合法目标或混用）：
  - `Ref`：可以引用已声明资源、已声明参数或支持的 ROS 伪参数。
  - `Fn::GetAtt`：只能获取已声明资源的合法输出属性；第一个元素必须是已声明资源的逻辑 ID，第二个元素必须是该资源输出属性列表中的属性名；不能把参数或伪参数作为被取属性的资源。
- 最小属性原则：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；参数与输出的元数据（如 `Description`、`Label`、`AssociationProperty`、`AssociationPropertyMetadata`，位于 `Parameters` / `Outputs` 下对应定义内）仅按用户明确指定的字段和值填写，不自行添加；常用可选能力见各资源小节，按启用条件选用。
- 用户明确指定的取值（模式、版本、规格等）必须显式写入对应 ROS 属性，即使与服务默认值相同；用户指定的命名与未授权改动部分必须保留。
- 属性层级以 ROS 资源 schema 为准：属性写在资源 `Properties` 下，嵌套配置对象与列表项按官方结构区分；不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 参数类型匹配：`InstanceCount` 对应 `Number` 参数，字符串属性对应 `String` 参数。
- 未确认字段：任务必需但本页未覆盖或摘要截断的字段，先查目标资源官方 schema（`ROS/GetResourceType`）或官方文档；仍无法确认时在交付说明中注明，不写入未经核实的参数值、产品范围或部署能力。

## 资源关系与依赖

- `ALIYUN::MSE::Cluster` 为创建型资源，创建一个 MSE 集群（引擎类型由 `ClusterType` 决定，如 ZooKeeper、Nacos-Ans）；`DATASOURCE::MSE::Clusters` 为只读数据源资源，Properties 全部可选，查询发生时检索已存在的集群，不创建集群。两者没有固有的属性级依赖。
- 查询同栈刚创建的集群时，必须建立依赖以保证查询晚于集群创建：
  - 隐式依赖：在数据源过滤属性中引用集群输出，如 `{"Fn::GetAtt": ["<集群逻辑ID>", "ClusterAliasName"]}`。
  - 显式依赖：数据源未通过属性引用集群时，在数据源上声明 `DependsOn` 指向集群资源。
- 常用精确查询模式：集群设置 `ClusterAliasName`，数据源以同一别名过滤。
- `VpcId`、`VSwitchId` 指向 VPC 与交换机；若同模板创建这些网络资源，可用 `Ref` 引用其逻辑 ID，或填写既有 ID。
- 查询结果经 `Fn::GetAtt`（`ClusterIds` / `Clusters`）供模板 `Outputs` 或其他资源引用。

## ALIYUN::MSE::Cluster（创建集群）

用途：创建 MSE 注册配置中心集群，引擎类型由 `ClusterType` 决定，版本系列由 `MseVersion` 区分。

### 必填属性（`Properties` 下）

| 属性 | 类型 | 说明与约束 |
|---|---|---|
| `ClusterSpecification` | String | 引擎规格。ROS 资源 schema 的专业版示例包括 `MSE_SC_1_2_60_c`、`MSE_SC_2_4_60_c` 和 `MSE_SC_4_8_60_c`。按所选引擎、版本系列和地域核对实际可选规格。 |
| `ClusterType` | String | 引擎类型。公开资源文档列出 `ZooKeeper`、`Nacos-Ans` 和 `Eureka`。 |
| `ClusterVersion` | String | 与所选引擎及版本系列匹配。资源 schema 给出的专业版示例包括 Nacos 的 `NACOS_2_0_0` 和 ZooKeeper 的 `ZooKeeper_3_8_0`。 |
| `InstanceCount` | Integer | 通用范围 1–9。资源 schema 说明专业版为大于等于 3 的奇数，开发版为 1，Serverless 版忽略该值。 |
| `NetType` | String | 网络类型。AllowedValues：`privatenet`（私网）、`pubnet`（公网） |

### 可选属性与启用条件（`Properties` 下）

仅在用户要求或场景需要时启用；生成业务模板时不主动补齐可选默认值。

| 属性 | 类型 | 说明与启用条件 |
|---|---|---|
| `MseVersion` | String | 资源 schema 说明通常需指定版本系列，列出 `mse_pro`（专业版）、`mse_dev`（开发版）、`mse_serverless`（Serverless）。请核对目标地域可用的版本系列。 |
| `ChargeType` | String | 计费方式：`PREPAY`（包年包月）、`POSTPAY`（按量付费）；Serverless 版忽略该属性。schema AllowedValues 完整为 `PayAsYouGo`、`PostPaid`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`、`Subscription`、`PrePaid`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE` |
| `ConnectionType` | String | 网络接入类型：`slb` 或 `single_eni`；部分地域开发版仅支持 `single_eni` |
| `PubNetworkFlow` | Integer | 公网带宽（Mbps），范围 0–5000；仅当 `ConnectionType=slb` 时有效。0 表示不创建公网 SLB，1 及以上表示固定带宽值 |
| `EipEnabled` | Boolean | 是否开启公网访问（弹性公网 IP）；仅当 `ConnectionType=single_eni` 时有效 |
| `SecurityGroupType` | String | 实例安全组类型；仅当 `ConnectionType=single_eni` 时有效 |
| `AclEntryList` | List | ACL 条目列表，资源 schema 将列表元素定义为字符串。 |
| `ClusterAliasName` | String | 集群别名，可用作 `DATASOURCE::MSE::Clusters` 的过滤条件 |
| `RequestPars` | String | JSON 格式的扩展请求参数（属性名按来源拼写为 `RequestPars`） |
| `ResourceGroupId` | String | 资源组 ID |
| `Tags` | List | 标签列表，创建时最多 20 项；`Properties.Tags` 的每个列表项含 `Key`（必填）与 `Value` |
| `VpcId` | String | 专有网络（VPC）ID |
| `VSwitchId` | String | 交换机 ID |

### 输出属性（`Fn::GetAtt` 可获取）

- 标识与 ACL：`ClusterId`、`ClusterName`、`InstanceId`、`Arn`、`AclId`、`AclEntryList`
- 网络与接入：`VpcId`、`VSwitchId`、`ConnectionType`、`NetType`、`PubNetworkFlow`、`IntranetAddress`、`IntranetDomain`、`IntranetPort`、`InternetAddress`、`InternetDomain`、`InternetPort`
- 规格与版本回显：`ClusterSpecification`、`ClusterType`、`ClusterVersion`、`InstanceCount`、`MseVersion`、`ClusterAliasName`、`AppVersion`、`Cpu`、`MemoryCapacity`、`DiskCapacity`、`DiskType`
- 状态与计费：`HealthStatus`、`PayInfo`、`ConfigAuthEnabled`、`ConfigSecretEnabled`、`MCPEnabled`

`Fn::GetAtt` 只能获取上述已核实属性，不得按 API/SDK 返回字段推断属性名。公网相关输出（`InternetAddress`、`InternetDomain`、`InternetPort`）取决于集群的公网访问配置（如 `NetType`、`PubNetworkFlow`、`EipEnabled`），引用前应确认相应能力已启用。

## DATASOURCE::MSE::Clusters（查询集群）

用途：按过滤条件查询当前地域已有的 MSE 集群列表，供模板 `Outputs` 或其他资源引用；只查询不创建，可查询既有集群，也可在同栈查询新建集群（配合依赖保证时序）。

### 属性（`Properties` 下，均可选）

| 属性 | 类型 | 说明与约束 |
|---|---|---|
| `ClusterAliasName` | String | 按集群别名过滤查询 |
| `RefreshOptions` | String | `Never`（默认）在更新栈时不刷新数据源，`Always` 在更新栈时刷新。 |

### 输出属性（`Fn::GetAtt` 可获取）

- `ClusterIds`：查询到的集群 ID 列表，可在 `Outputs` 中引用。
- `Clusters`：集群详情列表。

`Clusters` 列表项内部结构及 `Ref` 对该数据源的返回值离线摘要未给出，需要时查官方文档或 `ROS/GetResourceType`，不得凭字段名或 API/SDK 参数推断 ROS 层级。

## 易错差异

- 扩展请求参数属性名是 `RequestPars`，按来源拼写，不要臆改。
- `MseVersion` 在 schema 中为可选属性，但官方要求除特殊情况外必须填写，按条件必填显式提供。
- `EipEnabled` / `SecurityGroupType` 仅在 `ConnectionType` 为 `single_eni` 时有效，`PubNetworkFlow` 仅在 `slb` 时有效，不得混用。
- `DATASOURCE::MSE::Clusters` 只查询不创建；创建集群必须用 `ALIYUN::MSE::Cluster`。
- `ChargeType` 对 Serverless 版无效。专业版 `InstanceCount` 为 3–9 的奇数。
- 先确认引擎、版本系列和规格的组合在目标地域可用，再提交模板。

## 典型场景示例

示例用别名查询同栈创建的集群。参数值由调用方提供，并按地域与版本系列选择规格、版本和网络。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "ClusterSpecification": {
      "Type": "String"
    },
    "ClusterType": {
      "Type": "String"
    },
    "ClusterVersion": {
      "Type": "String"
    },
    "InstanceCount": {
      "Type": "Number"
    },
    "NetType": {
      "Type": "String"
    },
    "MseVersion": {
      "Type": "String"
    },
    "ClusterAliasName": {
      "Type": "String"
    }
  },
  "Resources": {
    "MseCluster": {
      "Type": "ALIYUN::MSE::Cluster",
      "Properties": {
        "ClusterSpecification": {
          "Ref": "ClusterSpecification"
        },
        "ClusterType": {
          "Ref": "ClusterType"
        },
        "ClusterVersion": {
          "Ref": "ClusterVersion"
        },
        "InstanceCount": {
          "Ref": "InstanceCount"
        },
        "NetType": {
          "Ref": "NetType"
        },
        "MseVersion": {
          "Ref": "MseVersion"
        },
        "ClusterAliasName": {
          "Ref": "ClusterAliasName"
        }
      }
    },
    "MseQuery": {
      "Type": "DATASOURCE::MSE::Clusters",
      "Properties": {
        "ClusterAliasName": {
          "Fn::GetAtt": [
            "MseCluster",
            "ClusterAliasName"
          ]
        }
      }
    }
  },
  "Outputs": {
    "ClusterIdList": {
      "Value": {
        "Fn::GetAtt": [
          "MseQuery",
          "ClusterIds"
        ]
      }
    },
    "ClusterDetails": {
      "Value": {
        "Fn::GetAtt": [
          "MseQuery",
          "Clusters"
        ]
      }
    }
  }
}
```

要点：
- 数据源 `ClusterAliasName` 通过 `Fn::GetAtt` 引用集群的 `ClusterAliasName` 输出，形成隐式依赖，保证查询晚于集群创建；不按别名过滤时，去掉该属性并在数据源上显式声明 `DependsOn` 指向集群资源。
- `MseVersion` 按官方“除特殊情况外必须填写”的要求显式给出；`ClusterAliasName` 为可选属性，此处用于精确过滤并形成隐式依赖；`RefreshOptions` 为可选，仅在需要控制栈更新时的刷新行为才设置。
- Outputs 通过 `Fn::GetAtt` 引用查询结果；若只需集群自身属性（如 `AclId`、`ClusterId`），可直接对集群资源取属性。

## 必要校验

- 模板写出后回读，做 JSON 解析与静态结构校验：含 `ROSTemplateFormatVersion`，`Resources` 每项含 `Type` 与 `Properties`，`Outputs` 每项含 `Value`。
- 逐项核对用户指定的逻辑 ID、参数名与引用表达式：`Ref` 目标必须是已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 第一个元素必须是已声明资源的逻辑 ID，且属性必须在该资源的输出属性列表内，不得以参数或伪参数作为被取属性的资源；`DependsOn` 目标必须是已声明资源。
- 按所选版本系列核对 `InstanceCount`，检查 `NetType`、`ChargeType`、`RefreshOptions` 枚举与 `PubNetworkFlow` 0–5000 范围。标签最多 20 项，每项包含 `Key`。
- 条件字段按启用条件核对搭配：`ConnectionType` 与 `EipEnabled` / `SecurityGroupType` / `PubNetworkFlow`；使用条件化资源或输出时，`Condition` 引用的条件、条件表达式（如 `Fn::Equals`）引用的参数均须已声明。
- 核对目标地域的版本与规格组合。处理 `Clusters` 列表项时，以数据源页面的返回结构为准。
- 本页只证明模板生成与离线校验层面的知识正确性，不宣称库存、权限、部署或运行时健康已验证。

## 官方来源

- `ALIYUN::MSE::Cluster`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-mse-cluster#concept-2517296
- `DATASOURCE::MSE::Clusters`：https://help.aliyun.com/zh/ros/developer-reference/datasource-mse-clusters#concept-a900189
- 以上字段依据阿里云官方 ROS 资源文档的离线摘录核实；URL 仅记录出处，未进行网络访问。字段与枚举以 `ROS/GetResourceType` 实时 schema 为最终依据，本页未完整覆盖处已标注查询时机。
