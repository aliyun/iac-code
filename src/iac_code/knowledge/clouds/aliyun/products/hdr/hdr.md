# 混合云容灾 HDR（Hybrid Disaster Recovery）

本页路径：`knowledge://clouds/aliyun/products/hdr/hdr.md`。适用于生成或修改包含 `ALIYUN::HDR::SitePair` 的阿里云 ROS 原生模板，核对资源依赖、输入约束、输出与引用写法。当前仅核实核心资源 `ALIYUN::HDR::SitePair`；其他 HDR 资源类型未被离线摘要覆盖，需要时应查询官方 ROS 资源目录与 `GetResourceType`，不得套用本页约束。本页只支撑模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。

## 导航

- 产品导航：[index.md](knowledge://clouds/aliyun/products/index.md)
- ROS 模板最佳实践（资源选型、写法与校验）：[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 模板参数规范（AssociationProperty、Label 等）：[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)

## 产品与资源关系

- 混合云容灾 HDR 通过站点配对（SitePair）将主站点（Primary Site）与备站点（Secondary Site）结为一对，建立容灾关系；`ALIYUN::HDR::SitePair` 的属性成对描述主/备站点的名称、地域、类型与所属 VPC，每侧各四个字符串属性，缺一无法构成有效站点配对。
- VPC 属于输入依赖：`PrimarySiteVpcId` / `SecondarySiteVpcId` 需要有效的 VPC ID，VPC 须已存在，或由同一模板中声明的 VPC 资源提供（经参数传入或 `Ref` 该资源的逻辑 ID）；SitePair 属性中不含创建 VPC 的字段，如需新建 VPC 应另行声明对应 VPC 资源再引用。`Ref` 引用会建立隐式依赖，无需重复声明 `DependsOn`；`DependsOn` 仅用于引用关系无法表达的顺序。
- `PrimarySiteRegionId` / `SecondarySiteRegionId` 为两站点所在地域 ID，由调用方提供；`PrimarySiteZoneId` / `SecondarySiteZoneId` 为可用区 ID，仅在跨可用区容灾时有效（见属性约束）。
- 站点配对 ID 与两站点 ID 通过资源输出属性暴露，供模板内其他资源或 `Outputs` 引用。

## 属性约束（ALIYUN::HDR::SitePair）

以下属性均直接位于资源 `Properties` 下，完整路径为 `Properties.<属性名>`，类型均为 string，无嵌套配置对象或列表项。

| 属性 | 必填 | 说明与条件 |
|------|------|-----------|
| `PrimarySiteName` | 是 | 主站点名称 |
| `PrimarySiteRegionId` | 是 | 主站点地域 ID |
| `PrimarySiteType` | 是 | 主站点类型 |
| `PrimarySiteVpcId` | 是 | 主站点所属 VPC ID |
| `SecondarySiteName` | 是 | 备站点名称 |
| `SecondarySiteRegionId` | 是 | 备站点地域 ID |
| `SecondarySiteType` | 是 | 备站点类型 |
| `SecondarySiteVpcId` | 是 | 备站点所属 VPC ID |
| `PrimarySiteZoneId` | 否 | 主站点可用区 ID；仅当站点配对类型为跨可用区容灾时有效 |
| `SecondarySiteZoneId` | 否 | 备站点可用区 ID；仅当站点配对类型为跨可用区容灾时有效 |
| `SitePairType` | 否 | 站点配对类型 |

条件规则：`PrimarySiteZoneId` / `SecondarySiteZoneId` 只在跨可用区容灾的站点配对类型下生效；非跨可用区场景不应写入这两个属性。

易错区分：`PrimarySiteType` / `SecondarySiteType` 是主/备站点自身的类型（必填），`SitePairType` 是站点配对的类型（可选），三者不得混用。类型类属性的合法枚举未在离线摘要中列出，不得臆造取值，查询时机见「未覆盖字段与查询时机」。

## 输出属性（Fn::GetAtt）

`ALIYUN::HDR::SitePair` 已核实的可用输出属性：

| 属性 | 含义 |
|------|------|
| `SitePairId` | 站点配对 ID |
| `PrimarySiteId` | 主站点 ID |
| `SecondarySiteId` | 备站点 ID |

写法示例：`{"Fn::GetAtt": ["<资源逻辑ID>", "SitePairId"]}` 返回站点配对 ID。其他属性名未经核实，不得作为 `Fn::GetAtt` 目标写入模板。

## 引用与命名规则（通用）

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用本页示例名称替代。用户明确指定的参数名、输出名同样逐字保留；未授权改动的既有内容一律保留。本页示例中的名称均为占位符。
- `Ref` 的合法目标：已声明的资源、已声明的参数，或支持的 ROS 伪参数（以 ROS 官方文档为准）；参数引用写法为 `{"Ref": "<参数名>"}`。
- `Fn::GetAtt` 只能获取已声明资源的合法属性，写法为 `{"Fn::GetAtt": ["<资源逻辑ID>", "<属性名>"]}`；参数与伪参数不能作为被取属性的资源。两个运算符的合法目标集合不同，须分别核对，不得合并或混用。
- 用户以文字明确指定的资源模式、版本、规格与属性取值必须落实到对应 ROS 属性，即使等于服务默认值也显式写入，不得以“默认即如此”为由省略。
- 某资源类型的字段约束只适用于本次涉及的该类型资源，不据此删除或改写既有非目标资源。

## 模板编写约束

- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（如跨可用区容灾的 ZoneId 字段）可以介绍，但须写明启用条件，在满足条件且用户需要时写入。
- `AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户明确指定的字段和值填写，不自行扩展。
- 常用嵌套字段须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项；字段层级以官方 ROS schema 为准，不凭字段名或 API/SDK 参数推断 ROS 层级。
- 任务必需但本页未确认的字段，查询目标官方 schema（ROS `GetResourceType` 或官方资源文档）；无法确认时明确说明，不写入猜测值。
- 仅按用户要求增删资源与输出，不擅自添加非目标资源。

## 典型场景：通过 ROS 模板创建站点配对（占位示例）

典型用法：将主、备站点的名称、地域、类型、VPC ID 声明为 `String` 参数并由调用方提供取值，资源属性逐项 `Ref` 对应参数，输出用 `Fn::GetAtt` 返回站点配对 ID，以支撑混合云容灾。最短局部示例（逻辑 ID、参数名与输出名均为占位符，实际以用户指定为准）：

```json
{
  "Resources": {
    "<用户指定的逻辑ID>": {
      "Type": "ALIYUN::HDR::SitePair",
      "Properties": {
        "PrimarySiteName": { "Ref": "<主站点名称参数>" },
        "PrimarySiteRegionId": { "Ref": "<主站点地域参数>" },
        "PrimarySiteType": { "Ref": "<主站点类型参数>" },
        "PrimarySiteVpcId": { "Ref": "<主站点VPC参数>" },
        "SecondarySiteName": { "Ref": "<备站点名称参数>" },
        "SecondarySiteRegionId": { "Ref": "<备站点地域参数>" },
        "SecondarySiteType": { "Ref": "<备站点类型参数>" },
        "SecondarySiteVpcId": { "Ref": "<备站点VPC参数>" }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": { "Fn::GetAtt": ["<用户指定的逻辑ID>", "SitePairId"] }
    }
  }
}
```

- 示例中的占位参数须在 `Parameters` 中声明为 `String` 类型；示例未包含完整模板头与参数段，不是可直接套用的完整答案。
- 如需按条件创建，可为资源与输出绑定同一 `Condition`，条件表达式（如 `Fn::Equals`）引用已声明参数；这是通用 ROS 写法，不是 SitePair 的产品限制，条件名与取值由用户任务决定。
- 跨可用区容灾场景下，按属性约束的条件规则补充 `SitePairType` 与 `PrimarySiteZoneId` / `SecondarySiteZoneId`。

## 查询顺序与临时失败重试

1. 先查本页与随附的离线官方摘要；离线环境下这是主要依据。
2. 需要枚举值、未覆盖字段或版本差异时，查官方资源文档（见下方来源 URL）或 ROS `GetResourceType`（product `ROS`，version `2019-09-10`）元数据。工具选择按运行环境实际可用的工具：提供 `aliyun_api` 时，资源 schema 用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`（iac-aliyun skill 指引写法）；未提供 `aliyun_api` 时，改用环境实际可用的 API 文档/元数据工具（如 `aliyun_api_doc`）查询，仍不可得则用离线摘要并说明局限，不得因工具缺失判定 API 不受支持。产品/资源说明用 `aliyun_doc_search`（ROS 传 `category_id=28850`）。
3. `GetResourceType` 等元数据接口可能返回临时不可用：短暂等待后原样重试同一调用一次；仍失败则如实报告临时故障，不得据此判定 API 不受支持或资源不存在。
4. 文档搜索出现名称解析失败等网络错误属于环境问题，不代表文档不存在；不要反复重试消耗预算，改用离线知识并说明局限。

## 未覆盖字段与查询时机

- 类型类属性（`PrimarySiteType` / `SecondarySiteType` / `SitePairType`）的合法枚举、各字符串属性的长度与格式约束未在离线摘要中给出；任务必需时查询目标版本官方 schema（ROS `GetResourceType` 或官方资源文档），无法确认则向用户如实说明，不写入未核实的值。
- 本页未覆盖其他 HDR 资源类型与 HDR 的服务端行为（如容灾演练、故障切换）；涉及时以官方产品文档为准。
- 官方文档与本页不一致时，以目标版本官方 schema 为准，并更新本页。

## 交付前校验清单

- 模板为合法 JSON，`ROSTemplateFormatVersion` 为 `"2015-09-01"`。
- 8 个必填属性齐全且位于 `Properties` 下，类型与引用表达式正确。
- 每个 `Ref` 目标均为已声明资源、已声明参数或支持的伪参数。
- 每个 `Fn::GetAtt` 的第一项为已声明资源；目标为 `ALIYUN::HDR::SitePair` 时，第二项属于 `SitePairId` / `PrimarySiteId` / `SecondarySiteId`，其他资源的属性名以其官方 schema 为准。
- 用户明确指定的逻辑 ID、参数名、输出名与引用表达式逐项一致、逐字保留。
- ZoneId 类条件字段仅在跨可用区容灾场景写入；未确认的枚举值不臆造；未主动添加可选默认值。
- 仅使用用户指定的资源与输出，未擅自增删非目标资源。
- 如使用条件：条件表达式引用的参数均已声明，资源与输出绑定的条件一致。
- 离线校验通过仅证明模板结构与引用合法，不代表云端库存、权限、部署结果或运行时健康已验证。

## 来源

- 官方资源文档（属性、必填性、条件约束与输出属性的依据，URL 仅记录出处，离线环境无需访问）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-hdr-sitepair
- 随附离线官方摘要：ROS 资源目录与 `GetResourceType` 属性摘要（`ALIYUN::HDR::SitePair` 部分）。
- 在线 schema 核对入口：ROS `GetResourceType`（product `ROS`，version `2019-09-10`）；字段未覆盖或涉及版本差异时，以官方文档与该接口为准。
- ROS 模板最佳实践（资源引用与 `DependsOn` 用法）：[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)