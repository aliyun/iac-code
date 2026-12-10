# 云企业网 CEN

云企业网 CEN 是运行在阿里云私有全球网络上的高可用网络，通过地域内转发路由器 TR 连接 VPC、本地数据中心等网络实例，实现同地域或跨地域私网互通，并支持地域内的互通、隔离与引流策略。适用于多 VPC、多地域与混合云统一组网、集中路由的场景。见[什么是云企业网](https://help.aliyun.com/zh/cen/product-overview/what-is-cen)与[转发路由器工作原理](https://help.aliyun.com/zh/cen/product-overview/how-transit-routers-work)。

本页用于 ROS 模板的选型、依赖判断与排查，不替代部署前的账号、配额、路由和可用性检查。

## 核心选型

- 企业版 TR 适合自定义路由表、自定义路由条目、流量策略、流日志、隔离和引流；一个 CEN 在一个地域支持一个 TR。自 2022-03-31 起，除云连接网 CCN 地域外，其他地域已停售基础版 TR，新建默认为企业版。[工作原理](https://help.aliyun.com/zh/cen/product-overview/how-transit-routers-work) [升级基础版](https://help.aliyun.com/zh/cen/getting-started/upgrade-basic-edition-transit-routers)
- 基础版 TR 只有默认路由表，不支持自定义路由表；连接网络实例后自动学习并向已连接实例传播路由。仅适合基础版或无企业版 TR 的存量路径，不要把它当作企业版 VPC 连接的替代方案。
- 查询既有 CEN 时优先用 `DATASOURCE::CEN::CenInstances`；只有任务明确要求新建时才创建 `ALIYUN::CEN::CenInstance`。

## 资源用途与依赖

| ROS 类型 | 用途与关键条件 |
| --- | --- |
| [`ALIYUN::CEN::CenInstance`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-ceninstance) | 新建 CEN 实例作为网络载体；全局资源，不绑定地域或可用区；可选 `Name`、`Description`、`ProtectionLevel`；输出 `CenId`。 |
| [`DATASOURCE::CEN::CenInstances`](https://help.aliyun.com/zh/ros/developer-reference/datasource-cen-ceninstances) | 查询当前账号下已有 CEN 实例；`Filter` 可按 `CenId` 或 `Name` 过滤，多个 `Value` 为或关系；输出 `CenIds` 与 `Cens`。 |
| [`ALIYUN::CEN::TransitRouter`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouter) | 在地域内创建企业版转发路由器；必填 `CenId`；输出 `TransitRouterId` 与随实例自动创建的系统路由表 ID `SystemTransitRouterRouteTableId`。 |
| [`ALIYUN::CEN::TransitRouterVpcAttachment`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitroutervpcattachment) | 在企业版 TR 下创建 VPC 连接；必填 `VpcId` 与 `ZoneMappings`；`TransitRouterId` 与 `CenId` 可选，显式选定目标 TR 时优先 `TransitRouterId`，不要无条件补 `CenId`；输出 `TransitRouterAttachmentId`。 |
| [`ALIYUN::CEN::CenInstanceAttachment`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-ceninstanceattachment) | 把已有 VPC、VBR 或 CCN 网络实例加载进 CEN；必填 `CenId`、`ChildInstanceId`、`ChildInstanceRegionId`、`ChildInstanceType`；跨账号加载需 `ChildInstanceOwnerId`；无 `Fn::GetAtt` 输出。 |
| [`ALIYUN::CEN::TransitRouterRouteTable`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterroutetable) | 为转发路由器创建自定义路由表；必填 `TransitRouterId`；输出 `TransitRouterRouteTableId`。系统路由表与自定义路由表是不同对象，不能互相替代。 |
| [`ALIYUN::CEN::TransitRouterRouteEntry`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-transitrouterrouteentry) | 在系统或自定义路由表写入静态路由；必填 `TransitRouterRouteTableId`、目的 CIDR 与下一跳类型；`Attachment` 下一跳必须给连接 ID，`BlackHole` 不需要。 |
| [`ALIYUN::CEN::Flowlog`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-flowlog) | 采集 CEN 或 TR 连接流量并写入日志服务 SLS；必填 `CenId`；TR 级流日志不填 `TransitRouterAttachmentId`，连接级流日志填写对应连接 ID；`Interval` 取 `60` 或 `600` 秒，默认 `600`。 |

关联转发与路由传播另有 `ALIYUN::CEN::TransitRouterRouteTableAssociation` 与 `ALIYUN::CEN::TransitRouterRouteTablePropagation`，见下文路由决策。

## 操作决策

- 复用既有 CEN、TR、VPC 或交换机时，不在模板中重复声明资源；使用无默认值参数并在资源属性中以 `Ref` 引用，避免硬编码资源 ID。
- 同栈新建时按依赖链声明：`CenInstance` → `TransitRouter` → `TransitRouterVpcAttachment` / `TransitRouterRouteTable` → `TransitRouterRouteEntry`。需要非主 ID 的输出时使用 `Fn::GetAtt`，并仅取该资源类型官方声明的返回属性。
- `CenInstanceAttachment` 面向“加载既有网络实例”；`TransitRouterVpcAttachment` 面向“企业版 TR 的 VPC 连接”。两者属性、依赖和适用场景不同，不能混用。
- `TransitRouterVpcAttachment` 的 `ZoneMappings` 是列表，项内配置 `ZoneId` 与 `VSwitchId`；交换机必须属于目标 VPC 且位于对应可用区。多可用区数量按场景与地域支持确定，“两个可用区”只是常见要求，不是全局限制。
- 系统路由表随 TR 自动创建，ID 从 `SystemTransitRouterRouteTableId` 获取，不要再声明系统表资源。需要按连接分组互通、隔离或引流时才创建自定义路由表。
- 关联转发决定从连接进入的流量在哪张 TR 路由表查下一跳；路由传播决定哪张表学习该连接的路由。两者字段相同、方向相反，可分别指向不同表。
- `RouteTableAssociationEnabled` 控制关联转发关系，`RouteTablePropagationEnabled` 控制路由学习关系，`AutoCreateVpcRoute` 控制是否自动创建 VPC 侧路由条目。不要臆造 `AutoPublishRouteEnabled`；当前官方 schema 未列出该属性，向 VPC 同步路由需按路由同步能力另行核对。
- 静态路由只解决 TR 侧下一跳，不替代 VPC 路由表配置、回程路由或路由传播；端到端可达性需整体核对。
- `FlowLogName` 与 `Description` 若填写，长度分别不超过 128 与 256 字符，且不能以 `http://` 或 `https://` 开头。自定义日志格式须保留 `srcaddr`、`dstaddr`、`bytes` 必选字段；完整字段与默认格式以资源 schema 为准。
- `ProjectName` 与 `LogStoreName` 指定 SLS 投递目标；控制台支持直接新建，具体命名约束以资源 schema 为准。

## 易错边界

- `CenId`、`TransitRouterId`、`VpcId`、`TransitRouterAttachmentId`、`TransitRouterRouteTableId` 是五类不同对象的 ID，不能互相替代。
- 名称字段各资源不同：`Name`、`TransitRouterName`、`TransitRouterAttachmentName`、`TransitRouterRouteTableName`，不要跨资源套用。
- 跨账号、跨地域、VBR、VPN、CCN 和带宽包场景需按对应官方文档单独核对，不能从同账号单地域 VPC 连接场景类推。
- 可用区是否支持企业版 TR、交换机是否满足接入要求、SLS Project/Logstore 是否存在且地域一致，属于部署前检查项；离线模板校验通过不代表这些条件已验证。

## 相关入口

- VPC 与交换机对象：`knowledge://clouds/aliyun/products/vpc/vpc.md`
- 模板参数与选择器通用写法：`knowledge://clouds/aliyun/products/ros/template-parameters.md`
