# CLB 实例、监听与后端挂载

返回 [阿里云负载均衡 SLB 选型与操作入口](knowledge://clouds/aliyun/products/slb/slb.md)。

CLB 用于通用四层/七层负载均衡，将流量分发到后端多台云服务器，扩展服务能力并提升可用性。适合保留既有 CLB 拓扑、同时需要 TCP/UDP/HTTP/HTTPS 且没有 ALB 高级路由或 NLB 超高性能要求的场景（[什么是传统型负载均衡 CLB](https://help.aliyun.com/zh/slb/classic-load-balancer/product-overview/what-is-clb/)）。

## 何时采用与依赖顺序

- 同栈交付：先创建 `ALIYUN::SLB::LoadBalancer`，再创建 `ALIYUN::SLB::Listener`，最后用 `ALIYUN::SLB::BackendServerAttachment` 挂载后端。监听和挂载都依赖目标实例；同栈实例用 `Fn::GetAtt` 取 `LoadBalancerId`，复用实例则经参数传入 ID。
- 只读取既有实例：用 `DATASOURCE::SLB::LoadBalancer` 查询网络、监听和后端摘要，不要重复创建实例，也不要通过数据源修改实例。条件化复用时，数据源资源与引用其输出的资源、栈输出使用同一 `Condition`。
- 后端服务器由 ECS 等其他资源负责创建；本目录只说明负载均衡侧的挂载关系。

## 实例与网络

`ALIYUN::SLB::LoadBalancer` 创建 CLB 实例。会影响部署结论的属性：

- `AddressType` 取 `internet`（默认，公网）或 `intranet`（私网）。公网与私网选择先确认入口来源、计费和网络安全边界；VPC 内访问才使用私网入口。
- VPC 部署使用 `VpcId` 与 `VSwitchId`。`VpcId` 仅适用于 VPC 网络；`VSwitchId` 在 VPC 部署中是必填项，且须属于目标 VPC 和可用区。
- `MasterZoneId` 与 `SlaveZoneId` 按目标地域的可用区支持选择。`LoadBalancerSpec` 的常见示例包括 `slb.s1.small`、`slb.s2.small`、`slb.s2.medium`、`slb.s3.small`、`slb.s3.medium` 等；完整规格、地域和可用区支持以官方 schema 核对，公网示例明确依赖所选地域和可用区支持 `slb.s1.small`。
- `AddressIPVersion` 取 `ipv4` 或 `ipv6`；资源属性与创建资源输出使用 `AddressIPVersion`，数据源输出使用 `AddressIpVersion`，大小写不要混用。
- `Bandwidth` 最小值为 1，默认值为 1。`InternetChargeType` 的允许值为 `paybytraffic`（默认）、`PayByTraffic`、`paybybandwidth`、`PayByBandwidth`；大小写并存，按目标 schema 精确填写。
- `InstanceChargeType` 允许 `PayBySpec` 与 `PayByCLCU`，计费口径会影响实例成本和规格选择。`LoadBalancerName` 为 1–80 个字符，完整字符规则以官方定义为准。
- `DeletionProtection` 为布尔属性，用于删除保护；`ModificationProtectionStatus` 取 `NonProtection` 或 `ConsoleProtection`，开启配置只读时可配套 `ModificationProtectionReason`（摘录显示 1–80 个字符）。
- `Tags` 最多 5 项，每项的 `Key` 必填；`ResourceGroupId` 可指定资源组。

可引用输出包括 `AddressIPVersion`、`AddressType`、`Bandwidth`、`IpAddress`、`LoadBalancerId`、`LoadBalancerName`、`LoadBalancerSpec`、`MasterZoneId`、`NetworkType`、`OrderId`、`PayType`、`ResourceGroupId`、`SlaveZoneId`、`VSwitchId`、`VpcId`；其余输出见官方 schema。

来源：[ALIYUN::SLB::LoadBalancer schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-slb-loadbalancer)。

## 监听与后端挂载

- `ALIYUN::SLB::Listener` 在目标实例上定义入口协议、端口和后端端口，必填 `LoadBalancerId`、`Protocol` 和 `ListenerPort`；`ListenerPort` 与 `BackendServerPort` 均为 1–65535 的整数。监听必须在实例存在后创建，同栈用 `Fn::GetAtt` 引用实例 `LoadBalancerId`。
- 健康检查写在 `HealthCheck` 映射：`Port` 为 0–65535，`0` 表示使用后端端口；`Interval` 为 1–5 秒，`Timeout` 为 1–50 秒，且 `Timeout` 小于 `Interval` 时超时设置无效、实际取间隔值；`HealthyThreshold` 与 `UnhealthyThreshold` 为 1–10 次。`Switch` 仅 HTTP/HTTPS 生效，未设置时默认关闭，但配置检查项会自动开启。
- HTTP/HTTPS 检查用 `URI`（1–80 字符、以 `/` 开头）、`Domain`、`HttpCode`（逗号分隔的响应码）与 `HealthCheckMethod`；UDP 监听可用 `Req`/`Exp` 做请求响应校验（仅字母数字，最多 64 字符）。完整字段枚举以官方 schema 为准。
- `ALIYUN::SLB::BackendServerAttachment` 将后端服务器挂载到实例：`LoadBalancerId` 指向实例；`BackendServers` 列表每项填 `ServerId`、`Weight`、`Type` 等。ECS 后端须处于运行中才能添加。
- 批量挂载可用 `BackendServerList` 配合 `BackendServerWeightList`，未指定的默认权重为 100；`BackendServers` 存在时该批量写法被忽略。同栈后端与实例用 `Fn::GetAtt` 关联，复用已有实例或后端时经参数传入 ID。
- 跨产品迁移时不要照搬 ALB/NLB 的监听字段结构。CLB 的监听与挂载字段以本页链接的官方资源定义为准。

来源：[ALIYUN::SLB::Listener schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-slb-listener) · [ALIYUN::SLB::BackendServerAttachment schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-slb-backendserverattachment)。

## 查询与复用既有实例

`DATASOURCE::SLB::LoadBalancer` 只读查询既有 CLB：

- `LoadBalancerId` 为必填 string，由调用方传入目标实例 ID；`RefreshOptions` 取 `Always` 或 `Never`，完整语义与默认值以官方资源定义核对。
- 可引用输出包括 `Address`、`AddressIpVersion`、`AddressType`、`AutoReleaseTime`、`BackendServers`、`Bandwidth`、`CreateTime`、`CreateTimeStamp`、`DeleteProtection`、`EndTime`、`EndTimeStamp`、`InstanceChargeType`、`InternetChargeType`、`ListenerPortsAndProtocal`、`ListenerPortsAndProtocol`、`LoadBalancerId`、`LoadBalancerName`、`LoadBalancerSpec`、`MasterZoneId`、`ModificationProtectionReason`、`ModificationProtectionStatus`、`NetworkType`、`PaymentType`、`RegionIdAlias`、`RenewalCycUnit`、`RenewalDuration`、`RenewalStatus`、`ResourceGroupId`、`SlaveZoneId`、`Tags`、`VSwitchId`、`VpcId`。
- 数据源不能修改计费、删除保护、监听或后端配置。查询不到实例时先核对实例 ID、账号与地域，不要改用创建实例兜底。

来源：[DATASOURCE::SLB::LoadBalancer schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-slb-loadbalancer)。

## 易错边界

- 规格不是全局可用：先核对地域与可用区，再写 `LoadBalancerSpec` 和 `MasterZoneId`/`SlaveZoneId`。
- VPC 中的 `VSwitchId` 归属错误会在实例创建阶段暴露；不要只校验 VPC ID。
- `HealthCheck.Timeout` 小于 `Interval` 时超时无效；排查超时先核对两者关系。健康检查字段与监听协议相关，照搬其他产品字段名或协议组合会创建失败。
- 数据源输出反映查询时刻状态，实例后续变更不会自动回写到已完成的栈；跨栈复用先确认变更与删除顺序。
- 字段大小写是可复用约束：资源侧 `AddressIPVersion` 与数据源侧 `AddressIpVersion` 不同，监听输出的 `ListenerPortsAndProtocal` 与 `ListenerPortsAndProtocol` 也同时存在于官方输出列表中。
