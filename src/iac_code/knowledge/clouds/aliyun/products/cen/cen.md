# 云企业网 CEN（企业版转发路由器）

本页整理云企业网 CEN 企业版转发路由器（Transit Router）相关的 ROS 资源关系、关键字段与条件约束，适用于同账号、单地域的企业版 CEN 拓扑模板编写。字段与返回属性来自冻结的 iac-code 随包官方文档索引与资源值元数据，并与本地 ROS 资源类型定义交叉核对；来源 URL 仅记录出处，离线使用即可。未覆盖字段或版本差异，应按「模板编写通用规则」查询目标官方 schema 确认。本页仅支撑模板生成与离线校验，不代表已核验真实库存、可用区能力、网段冲突、权限、配额、费用、回程路由或流量可达性。

## 导航

- 模板参数与选择器写法：`knowledge://clouds/aliyun/products/ros/template-parameters.md`
- VPC 与交换机对象：`knowledge://clouds/aliyun/products/vpc/vpc.md`
- 本页按能力组织：对象关系总览 → 逐资源字段与条件 → 路由开关与路由关系 → 已有/新建资源引用 → 通用规则 → 查询回退 → 必要校验与边界 → 官方来源。

## 对象关系总览

- 一个 CEN 实例承载网络；地域内由企业版转发路由器连接网络实例并进行转发查表。CEN 实例 ID、转发路由器 ID、VPC ID、VPC 连接（attachment）ID、转发路由器路由表 ID 是不同对象的 ID，不可互相替代。
- 接入关系：CEN 实例 ← 转发路由器（`CenId` 绑定）← VPC 连接（`TransitRouterId` + `VpcId` + `ZoneMappings`）。
- 路由关系：转发路由器拥有随其创建的系统路由表，可另建自定义路由表；关联转发决定从该连接进入的流量在哪张转发路由表查找下一跳，路由传播决定目标表学习该连接的路由，两者可分别配置至不同表；静态路由条目写入指定的系统或自定义表。
- 同栈依赖用 `Ref` 指向已声明资源（`Ref` 返回资源主 ID，亦可用于 `Outputs`）；获取资源其他声明输出属性用 `Fn::GetAtt`，仅限该类型官方声明的属性。两个运算符的合法目标不同，分别见「模板编写通用规则」。

资源选型总表（属性均位于 `Properties` 下，列表项单独注明）：

| 资源类型 | 关键属性 | 可用输出（`Fn::GetAtt`） |
| --- | --- | --- |
| `ALIYUN::CEN::CenInstance` | 可选 `Name` | `CenId`、`Arn` |
| `ALIYUN::CEN::TransitRouter` | 必填 `CenId`；可选 `TransitRouterName`、`TransitRouterDescription` | `TransitRouterId`、`SystemTransitRouterRouteTableId` |
| `ALIYUN::CEN::TransitRouterVpcAttachment` | `TransitRouterId`、`VpcId`、必填 `ZoneMappings`；可选 `TransitRouterAttachmentName` | `TransitRouterAttachmentId` |
| `ALIYUN::CEN::TransitRouterRouteTable` | 必填 `TransitRouterId`；可选 `TransitRouterRouteTableName`、`TransitRouterRouteTableDescription` | `TransitRouterRouteTableId` |
| `ALIYUN::CEN::TransitRouterRouteTableAssociation` | `TransitRouterAttachmentId`、`TransitRouterRouteTableId` | `TransitRouterRouteTableId`、`TransitRouterAttachmentId`、`ResourceId`、`ResourceType` |
| `ALIYUN::CEN::TransitRouterRouteTablePropagation` | `TransitRouterAttachmentId`、`TransitRouterRouteTableId` | `TransitRouterRouteTableId`、`TransitRouterAttachmentId`、`ResourceId`、`ResourceType` |
| `ALIYUN::CEN::TransitRouterRouteEntry` | 见「路由表与路由关系」 | `TransitRouterRouteEntryId` |

## CEN 实例与转发路由器

- `ALIYUN::CEN::CenInstance`：可选名称属性为 `Properties.Name`，可输出 `CenId` 和 `Arn`。
- `ALIYUN::CEN::TransitRouter`：`Properties.CenId` 必填，绑定所属 CEN；同栈新建时用 `Ref` 指向已声明 CEN 资源的逻辑 ID。名称与描述为可选 `Properties.TransitRouterName`、`Properties.TransitRouterDescription`。普通单地域场景随当前 ROS 栈地域创建，不需要显式设置地域属性。可输出 `TransitRouterId` 与 `SystemTransitRouterRouteTableId`，后者指向随转发路由器创建的系统路由表。
- 引用现有转发路由器时，用无默认值参数选择其 ID（见「已有资源与新建资源」），不在模板中重复声明该资源。
- 各资源名称字段不同（`Name`、`TransitRouterName`、`TransitRouterAttachmentName`、`TransitRouterRouteTableName`），不要跨资源混用。

最短局部示例（占位符，仅示意 `Properties` 内的绑定写法）：

```json
{
  "Properties": {
    "CenId": { "Ref": "<CEN 资源的逻辑 ID>" }
  }
}
```

## VPC 连接（TransitRouterVpcAttachment）

- 关键属性：`Properties.TransitRouterId` 选定现有或同栈转发路由器，`Properties.VpcId` 选定目标 VPC，`Properties.ZoneMappings` 必填。
- `ZoneMappings` 是 `Properties` 下的列表，列表项为配置对象，完整路径 `Properties.ZoneMappings[*].ZoneId` 与 `Properties.ZoneMappings[*].VSwitchId`；交换机必须属于目标 VPC 且位于对应可用区，可用区须受企业版转发路由器支持。
- 使用 `TransitRouterId` 显式选择现有或同栈转发路由器时，不需要再无条件添加 `CenId`。
- 可选连接名称为 `Properties.TransitRouterAttachmentName`；输出 `TransitRouterAttachmentId`。
- `ALIYUN::CEN::CenInstanceAttachment` 与企业版 VPC 连接的 ROS 属性和适用场景不同，不要混用；其字段需另查官方 schema。

`ZoneMappings` 最短局部示例（占位符，项数与顺序按场景和用户要求确定）：

```json
{
  "ZoneMappings": [
    { "ZoneId": { "Ref": "<可用区参数1>" }, "VSwitchId": { "Ref": "<交换机参数1>" } },
    { "ZoneId": { "Ref": "<可用区参数2>" }, "VSwitchId": { "Ref": "<交换机参数2>" } }
  ]
}
```

可用区条件：

- 场景要求多可用区时，各映射使用目标 VPC 在不同支持可用区内的交换机；「两个不同可用区」只是常见场景要求，不能推广为所有地域和可用区拓扑的全局限制，映射数量与可用区选择按场景和地域支持情况确定。
- 用户指定映射顺序时，按指定顺序排列列表项。
- 可用区是否支持企业版转发路由器、交换机是否满足接入要求，属于部署前检查项，离线校验不能证明。

## VPC 连接上的路由开关

以下开关均为 `ALIYUN::CEN::TransitRouterVpcAttachment` 的 `Properties` 属性，方向和作用不同：

| 字段 | 作用 |
| --- | --- |
| `RouteTableAssociationEnabled` | 默认关联转发：连接是否关联默认转发路由器路由表 |
| `RouteTablePropagationEnabled` | 默认路由传播：连接是否向默认转发路由器路由表传播（学习）路由 |
| `AutoCreateVpcRoute` | VPC 侧自动添加路由 |
| `AutoPublishRouteEnabled` | 向 VPC 宣告路由，勿与转发路由器路由表的路由学习混同 |

- 显式创建自定义转发关系（`TransitRouterRouteTableAssociation` / `TransitRouterRouteTablePropagation`）时，应按场景关闭不应生效的默认关联/传播开关；开关取值以任务要求为准，不是产品固定值。
- `AutoCreateVpcRoute` 与 `AutoPublishRouteEnabled` 方向不同，按任务语义选择对应字段。表中的开关均为布尔值，在 JSON 中用 `true` 或 `false` 表示，默认值查目标 ROS schema。
- 不要为消除配置错误而强制删除已有路由或转发关系。

## 路由表与路由关系

- 自定义转发路由表 `ALIYUN::CEN::TransitRouterRouteTable`：`Properties.TransitRouterId` 必填，归属转发路由器；可设置 `Properties.TransitRouterRouteTableName`、`Properties.TransitRouterRouteTableDescription`；输出 `TransitRouterRouteTableId`。系统路由表随转发路由器自动创建（ID 经 `SystemTransitRouterRouteTableId` 输出），与自定义表是不同对象。
- 关联转发 `ALIYUN::CEN::TransitRouterRouteTableAssociation` 与路由传播 `ALIYUN::CEN::TransitRouterRouteTablePropagation` 都接受 `Properties.TransitRouterAttachmentId` 与 `Properties.TransitRouterRouteTableId`，可分别指向不同路由表（语义区别见「对象关系总览」）。
- 连线必须使用连接（attachment）ID，不能用 VPC ID 代替，也不能用转发路由器 ID 直接代替路由表 ID。
- 静态路由条目 `ALIYUN::CEN::TransitRouterRouteEntry`：`Properties.TransitRouterRouteTableId` 指向系统或自定义表；目的前缀使用 `Properties.TransitRouterRouteEntryDestinationCidrBlock`；经 VPC 连接转发时 `Properties.TransitRouterRouteEntryNextHopType` 取 `Attachment`，且 `Properties.TransitRouterRouteEntryNextHopId` 指向该连接（attachment ID）。黑洞路由的下一跳类型为 `BlackHole`，无需填写 `TransitRouterRouteEntryNextHopId`。可输出 `TransitRouterRouteEntryId`。
- 静态条目不替代 VPC 路由表配置、回程路由或路由传播。

## 已有资源与新建资源

- 已有资源（CEN、转发路由器、VPC、交换机、可用区等）不在模板中重复声明：使用无默认值的 `String` 参数供用户选择并配置对应 `AssociationProperty`，资源属性中以 `Ref` 引用该参数；不要为已有资源写死 ID 或添加默认值。
- 新建资源：声明后用 `Ref` 引用其逻辑 ID 建立同栈依赖；`Ref` 指向已声明资源时返回该资源的主资源 ID（物理 ID），可直接用于 `Outputs` 暴露资源 ID，需要其他声明输出属性时再用 `Fn::GetAtt`。各类型 `Ref` 返回的具体主 ID 以官方 schema 为准（CEN 实例为 `CenId`、转发路由器为 `TransitRouterId`，与其主输出属性一致）。
- 常用 ROS AssociationProperty 选择器（选择器名称与资源类型名不同，须分别核对，不能由一方推断另一方）：

| 选择目标 | AssociationProperty |
| --- | --- |
| CEN 实例 | `ALIYUN::CEN::Instance::CenId` |
| 转发路由器 | `ALIYUN::CEN::TransitRouter::TransitRouterId` |
| VPC | `ALIYUN::ECS::VPC::VPCId` |
| 可用区 | `ALIYUN::ECS::ZoneId` |
| 交换机 | `ALIYUN::VPC::VSwitch::VSwitchId` |

- `AssociationPropertyMetadata` 可联动过滤候选值，例如按地域、VPC 与可用区限定交换机候选（占位符示例）：

```json
{
  "AssociationProperty": "ALIYUN::VPC::VSwitch::VSwitchId",
  "AssociationPropertyMetadata": {
    "RegionId": "${ALIYUN::Region}",
    "VpcId": "${<VPC参数名>}",
    "ZoneId": "${<可用区参数名>}"
  }
}
```

地域过滤可用 ROS 伪参数（如 `${ALIYUN::Region}`）。参数分组、标签等通用写法见 `knowledge://clouds/aliyun/products/ros/template-parameters.md`。

## 模板编写通用规则

1. 逻辑 ID 与引用写法保留：用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户明确指定的引用运算符（`Ref` / `Fn::GetAtt`）与引用目标同样优先：即使本页示例采用另一种有效写法，也按用户要求逐项落实并核对表达式。禁止固化场景 ID 不代表可以忽略当前用户的命名要求；本页示例一律使用占位符，不固化任何场景的具体 ID。
2. `Ref` 的合法目标：已声明资源、已声明参数或支持的 ROS 伪参数（如 `ALIYUN::Region`）。
3. `Fn::GetAtt` 的合法目标：仅已声明资源的合法属性（以该资源类型官方输出为准）；参数与伪参数不能作为被取属性的资源。第 2、3 条分别适用，不得合并为同一组合法目标。
4. 最小属性集：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；本页介绍的可选能力按启用条件使用，是否写入以用户要求为准。用户以文字明确指定的资源模式、版本或规格要落实到对应 ROS 属性，即使等于服务默认值也显式写入。该约束针对资源 `Properties`；参数的 `AssociationProperty`、`Label` 与 `ParameterGroups` 分组等展示元数据按 `knowledge://clouds/aliyun/products/ros/template-parameters.md` 规范执行，不算「未请求的可选资源属性」。
5. Schema 核对：任务必需但未确认的字段（必填性、类型、枚举、取值范围、嵌套层级、返回属性）应查询目标官方 schema（官方 ROS 资源页或 GetResourceType）；无法确认时在交付说明中明确标注，不得臆造。不得凭字段名或 API/SDK 参数推断 ROS 层级；嵌套字段须写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项。
6. 修改边界：产品资源类型约束只适用于本次涉及的资源；修改既有模板时不得据此删除既有非目标资源。用户指定的命名及未授权改动的部分必须保留。
7. 场景选择（可用区数量、开关取值、路由表拓扑、映射顺序等）不能推广为产品的全局限制。

## 查询顺序与离线回退

- 优先使用随包离线官方知识与本地资源类型定义（见「官方来源」）；网络受限时不要反复尝试外部检索。
- 官方 schema/元数据或文档访问出现临时失败（如域名解析失败、元数据暂不可用）时，短暂等待后重试同一调用一次；仍失败则报告临时失败并回退到随包离线资料，不得据此判定 API 或资源类型不受支持；仍无法确认的字段在交付说明中明确标注。

## 必要校验与适用边界

离线校验至少确认：

- 模板为合法 JSON，`ROSTemplateFormatVersion` 正确（ROS 原生模板为 `2015-09-01`）。
- 资源类型、属性名与嵌套层级对照官方 schema；必填与条件必填属性齐全；仅声明任务所需资源，不添加未请求的可选属性。
- `ZoneMappings` 每项的 `VSwitchId` 属于目标 VPC 且位于对应 `ZoneId`；项数与顺序满足用户要求。
- 引用现有转发路由器时 `TransitRouterId` 正确连线，且未冗余添加无条件 `CenId`。
- 关联/传播资源使用连接 ID 与路由表 ID，而非 VPC ID 或转发路由器 ID。
- 每个 `Ref` / `Fn::GetAtt` 的引用目标分别符合「模板编写通用规则」第 2、3 条：`Ref` 指向已声明资源、已声明参数或支持的 ROS 伪参数；`Fn::GetAtt` 仅指向已声明资源，所取属性来自该资源类型的官方输出列表（如 VPC 连接的 `TransitRouterAttachmentId`）。
- 参数类型、无默认值与选择器符合用户要求。

适用边界：

- 本页知识限定同账号、单地域企业版 CEN 拓扑；单地域场景转发路由器随栈地域创建。跨账号、跨地域、VBR 和 VPN 场景需要各自官方文档与相应检查，不能从 VPC 连接场景类推，也不能套用单地域结论。
- 以上均为离线校验；校验通过不代表真实库存、可用区能力、网段冲突、权限、配额、费用、回程路由或流量可达性已验证，也不构成部署通过或运行时健康的证明。

## 官方来源

下列资源标识、URL 与返回属性来自冻结的 iac-code 随包官方文档索引与资源值元数据，并与本地 ROS 资源类型定义交叉核对。URL 记录出处，离线使用即可，无需在线访问。

- `ALIYUN::CEN::CenInstance`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-ceninstance#concept-xj1-ymh-hhb)
- `ALIYUN::CEN::TransitRouter`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouter#concept-ebe3f18)
- `ALIYUN::CEN::TransitRouterVpcAttachment`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitroutervpcattachment#concept-bd3b903)
- `ALIYUN::CEN::TransitRouterRouteTable`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterroutetable#concept-e28048e)
- `ALIYUN::CEN::TransitRouterRouteTableAssociation`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterroutetableassociation#concept-b32f2bd)
- `ALIYUN::CEN::TransitRouterRouteTablePropagation`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterroutetablepropagation#concept-46df033)
- `ALIYUN::CEN::TransitRouterRouteEntry`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterrouteentry#concept-94f51e4)
