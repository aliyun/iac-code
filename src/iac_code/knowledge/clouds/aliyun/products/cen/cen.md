# 云企业网 CEN（企业版转发路由器）

本页是 CEN 产品主文档，面向 ROS 模板生成与字段核对，说明 CEN 实例、企业版转发路由器（Transit Router）、VPC 连接、转发路由表、关联转发、路由传播与静态路由的对象关系、常用字段与条件约束。适用条件：同账号、单地域的企业版 CEN 拓扑。正文知识来自随包离线官方资料（来源见文末）；未覆盖字段与版本差异以目标官方 ROS schema 为准。本页知识用于模板生成与离线校验，不代表库存、可用区能力、网段冲突、权限、配额、费用、回程路由或流量可达性已验证。

## 导航

- 本页：`knowledge://clouds/aliyun/products/cen/cen.md`
- ROS 模板参数、无默认值参数与 AssociationProperty 选择器：`knowledge://clouds/aliyun/products/ros/template-parameters.md`
- ROS 模板结构、`ROSTemplateFormatVersion` 与最佳实践：`knowledge://clouds/aliyun/products/ros/ros-template.md`
- VPC 与交换机（vSwitch）资源：`knowledge://clouds/aliyun/products/vpc/vpc.md`

## 适用范围与边界

- 跨账号、跨地域、VBR、VPN 等场景需要各自的官方文档与相应检查，不能从本页的 VPC 连接场景类推。
- 产品资源类型约束只适用于当前任务涉及的资源，不据此删除既有非目标资源；场景中的可用区数量、拓扑等选择不能推广为产品的全局限制。

## 对象关系

- 层级：CEN 实例承载网络；地域内由企业版转发路由器连接网络实例并查表转发；VPC 通过 VPC 连接（attachment）接入转发路由器；转发路由器下有系统路由表与自定义路由表；连接与路由表之间通过关联、传播建立转发关系；静态路由条目写入指定路由表。
- `CenId`、`TransitRouterId`、`VpcId`、`TransitRouterAttachmentId`、`TransitRouterRouteTableId` 是不同对象的 ID，连线时不得互相替代。
- 接入关系说明连接挂在哪台转发路由器、流量从哪张表查下一跳；路由关系说明哪张表学习哪些路由、有哪些静态条目。VPC 自身路由表、回程路由与转发路由器路由表是不同层面：静态条目与路由传播都不能替代 VPC 路由表配置和回程路由。

## 资源与关键字段

字段路径均相对所属资源的 `Properties`，列表项字段单独标注。必填/可选以随包官方知识为准；未列出的属性与必填性以目标官方 schema 核对为准。

| 资源类型 | 关键字段（Properties 下） | 可输出属性 |
| --- | --- | --- |
| `ALIYUN::CEN::CenInstance` | `Name`（名称） | `CenId` |
| `ALIYUN::CEN::TransitRouter` | 必填 `CenId`；可选 `TransitRouterName`、`TransitRouterDescription` | `TransitRouterId`、`SystemTransitRouterRouteTableId` |
| `ALIYUN::CEN::TransitRouterVpcAttachment` | `TransitRouterId`、`VpcId`、必填 `ZoneMappings`；可选 `TransitRouterAttachmentName` 与路由开关 | `TransitRouterAttachmentId` |
| `ALIYUN::CEN::TransitRouterRouteTable` | 必填 `TransitRouterId`；可选 `TransitRouterRouteTableName`、`TransitRouterRouteTableDescription` | `TransitRouterRouteTableId` |
| `ALIYUN::CEN::TransitRouterRouteTableAssociation` | `TransitRouterAttachmentId`、`TransitRouterRouteTableId` | — |
| `ALIYUN::CEN::TransitRouterRouteTablePropagation` | `TransitRouterAttachmentId`、`TransitRouterRouteTableId` | — |
| `ALIYUN::CEN::TransitRouterRouteEntry` | `TransitRouterRouteTableId`、`TransitRouterRouteEntryDestinationCidrBlock`、`TransitRouterRouteEntryNextHopType`、`TransitRouterRouteEntryNextHopId` | `TransitRouterRouteEntryId` |

### CEN 实例与转发路由器

- `ALIYUN::CEN::CenInstance` 是网络容器，名称字段为 `Properties.Name`；`Ref` 该资源返回 `CenId`。
- `ALIYUN::CEN::TransitRouter` 以必填 `Properties.CenId` 绑定所属 CEN：同栈时用 `Ref` 指向 `CenInstance` 的逻辑 ID，或引用已有 CEN 的参数。普通单地域场景随当前 ROS 栈所在地域创建，无需显式设置地域；跨地域部署需另行核对官方 schema 与相应文档。
- 输出 `TransitRouterId` 与 `SystemTransitRouterRouteTableId`；后者指向随转发路由器自动创建的系统路由表，经 `Fn::GetAtt` 获取即可，不要重复声明创建。

### VPC 连接：可用区映射与路由开关

`ALIYUN::CEN::TransitRouterVpcAttachment` 为企业版 VPC 连接：

- `Properties.TransitRouterId`、`Properties.VpcId` 选定目标转发路由器与 VPC；使用 `TransitRouterId` 显式选择现有或同栈转发路由器时，不需要再无条件添加 `CenId`。
- 必填 `Properties.ZoneMappings`（列表），每个列表项是含 `ZoneId` 与 `VSwitchId` 的配置对象，完整路径为 `Properties.ZoneMappings[*].ZoneId`、`Properties.ZoneMappings[*].VSwitchId`，表达“可用区—交换机”映射。涉及多个可用区的配置应使用目标 VPC 在不同支持可用区内的交换机；支持可用区随地域变化，须按目标地域核对官方文档与实际能力，不能把某一场景的可用区组合推广为所有地域和可用区拓扑的全局限制。最短局部示例（占位符，实际取值通常 `Ref` 对应参数；列表项数按场景确定）：

```json
"ZoneMappings": [
  { "ZoneId": { "Ref": "<可用区参数>" }, "VSwitchId": { "Ref": "<交换机参数>" } }
]
```

- 随包官方知识将 `ZoneMappings` 列为必填。不要凭 API/SDK 记忆改用扁平的 `VSwitchIds` 列表替代；该字段是否存在、能否满足可用区要求，须以目标官方 ROS schema 核对结果为准。参数选择器的联动过滤（见下文）不替代资源属性中的可用区映射。
- 可选连接名称 `Properties.TransitRouterAttachmentName`；输出 `TransitRouterAttachmentId`。
- 路由相关开关（布尔值）方向与作用不同，须按场景语义选择，勿混同；行为需要确定时显式赋值，字段是否存在与默认值以目标官方 schema 为准：
  - `Properties.RouteTableAssociationEnabled`：默认路由表关联，管理该连接进入流量的默认查表关系。
  - `Properties.RouteTablePropagationEnabled`：默认路由表传播/学习，管理默认表是否学习该连接的路由。
  - `Properties.AutoCreateVpcRoute`：VPC 侧自动添加路由。
  - `Properties.AutoPublishRouteEnabled`：涉及向 VPC 宣告路由，与转发路由器路由表学习不是同一行为。
- 显式创建自定义转发关系时，按场景关闭不应使用的默认关联/传播。不要为消除配置错误而强制删除已有路由或转发关系。
- `ALIYUN::CEN::CenInstanceAttachment` 与企业版 VPC 连接的 ROS 属性和适用场景不同，不能混用。

### 路由表、关联转发与路由传播

- 自定义转发路由表 `ALIYUN::CEN::TransitRouterRouteTable` 以必填 `Properties.TransitRouterId` 归属转发路由器；系统路由表随转发路由器创建，无需单独声明。
- 关联（Association）决定从该连接进入的流量在哪张转发路由表查找下一跳；传播（Propagation）决定目标表是否学习该连接的路由。两者可分别配置到不同表。
- `TransitRouterRouteTableAssociation` 与 `TransitRouterRouteTablePropagation` 的参数连线都使用 `Properties.TransitRouterAttachmentId` 与 `Properties.TransitRouterRouteTableId`；必须使用 attachment ID，不能用 VPC ID 代替，也不能用转发路由器 ID 直接代替路由表 ID。

### 静态路由条目

`ALIYUN::CEN::TransitRouterRouteEntry` 写入系统或自定义转发路由表：`Properties.TransitRouterRouteTableId` 指向目标表，`Properties.TransitRouterRouteEntryDestinationCidrBlock` 为目标前缀。通过 VPC 连接转发时，`Properties.TransitRouterRouteEntryNextHopType` 取 `Attachment`，`Properties.TransitRouterRouteEntryNextHopId` 指向该连接的 attachment ID；输出 `TransitRouterRouteEntryId`。静态条目不替代 VPC 路由表配置、回程路由或路由传播。

## 已有资源与新建资源

- 已有资源（现有转发路由器、VPC、交换机、可用区等）不重复声明为资源：用无默认值的 `String` 参数承接其 ID，资源属性以 `Ref` 引用这些参数。接入已有转发路由器时，不应在栈内重复创建 CEN 实例或转发路由器。
- 全新建链路：`CenInstance` → `TransitRouter`（`CenId` 引用 CEN 实例）→ `TransitRouterVpcAttachment`，同栈依赖通过 `Ref` 建立。新建 VPC/交换机参见导航中的 VPC 页面。
- 只声明任务所需资源与属性，不添加未请求的可选属性。
- 常用 ROS `AssociationProperty` 选择器（选择器名称与资源类型名是两套标识，须分别核对，不得互相拼造）：
  - `ALIYUN::CEN::Instance::CenId`
  - `ALIYUN::CEN::TransitRouter::TransitRouterId`
  - `ALIYUN::ECS::VPC::VPCId`
  - `ALIYUN::ECS::ZoneId`
  - `ALIYUN::VPC::VSwitch::VSwitchId`
- 可用 `AssociationPropertyMetadata` 以 `${参数名}`、`${ALIYUN::Region}` 字符串替换联动 `RegionId`、`VpcId`、`ZoneId` 过滤候选（如交换机按所选 VPC 与所属可用区过滤）；具体键名与取值以官方 schema 为准。这只是选择器联动，不替代资源属性中的可用区映射。

## 引用与命名规则

- 用户明确指定的资源逻辑 ID 必须逐字保留：`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的命名及未授权改动的部分必须保留。禁止在本文固化具体场景 ID，不代表可以忽略当前用户的命名要求。
- `Ref` 可以引用：已声明资源、已声明参数、支持的 ROS 伪参数（如 `ALIYUN::Region`）。
- `Fn::GetAtt` 只能获取已声明资源的合法属性，不能把参数或伪参数作为被取属性的资源；属性名以该资源类型官方输出为准（如 VPC 连接输出 `TransitRouterAttachmentId`）。
- 这两个运算符的合法目标集合不同，规则须分别表述，不得合并为同一组合法目标。

## 生成与校验纪律

- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；常用可选能力可以介绍，但须说明启用条件。
- 常用嵌套字段写明所属资源与完整属性路径，区分 `Properties`、配置对象与列表项，不得凭字段名或 API/SDK 参数推断 ROS 层级。
- 字段核对顺序：本页与随包离线官方知识 → 环境提供且用户允许的本地 ROS 资源定义或 schema 查询 → 官方资源页。用户禁止云 API 时不得调用云端接口（含元数据查询）。任务必需但未确认的字段应查询目标官方 schema；无法确认则在交付说明中明确标注，不得臆测。
- 离线环境下文档搜索工具可能因名称解析失败而报错；不要反复重试同一失败搜索，改用本页列出的官方来源与本地 schema。API 元数据查询也可能临时不可用：按工具提示短暂等待后仅重试一次，仍失败则如实报告临时故障，不得把临时故障当作该 API 不受支持；此时可改用本页与随包离线官方知识完成字段核对。
- 工具选择：读取 Wiki 用 `read_file` 的 `knowledge://` 绝对路径；离线 JSON 语法校验用环境可用的 python3 `json` 模块（如 `json.load`、`python3 -m json.tool`）确认模板可解析。本环境未安装 jq，不要调用或据此重试。语法合法只是第一步，仍须按下列清单核对字段与引用。
- 必要校验：
  - 模板为可解析的 ROS 原生 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`。
  - 资源类型、属性路径、枚举取值与官方 schema 一致；必填与条件必填属性齐全，未添加未请求的可选属性。
  - `Ref` / `Fn::GetAtt` 目标合法且分别符合上述各自规则：资源已声明、属性名正确、逻辑 ID 与用户指定逐字一致。
  - `ZoneMappings` 中交换机归属目标 VPC、可用区受支持，需官方 schema 或实际库存确认，本页不代表已核验。
  - 离线 JSON 语法校验不等于 ROS schema 校验，更不等于部署通过；不宣称库存、权限、部署或运行时健康已验证。

## 官方来源

以下官方 ROS 资源页的标识、URL 与返回属性来自冻结 iac-code 随包官方文档索引与资源值元数据（离线提供），资源属性与本地 ROS 资源类型定义交叉核对；URL 记录出处，离线引用无需网络访问：

- `ALIYUN::CEN::CenInstance`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-ceninstance#concept-xj1-ymh-hhb)
- `ALIYUN::CEN::TransitRouter`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouter#concept-ebe3f18)
- `ALIYUN::CEN::TransitRouterVpcAttachment`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitroutervpcattachment#concept-bd3b903)
- `ALIYUN::CEN::TransitRouterRouteTable`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterroutetable#concept-e28048e)
- `ALIYUN::CEN::TransitRouterRouteTableAssociation`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterroutetableassociation#concept-b32f2bd)
- `ALIYUN::CEN::TransitRouterRouteTablePropagation`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterroutetablepropagation#concept-46df033)
- `ALIYUN::CEN::TransitRouterRouteEntry`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterrouteentry#concept-94f51e4)