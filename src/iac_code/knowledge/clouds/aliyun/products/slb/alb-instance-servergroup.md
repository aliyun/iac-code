# 创建 ALB 实例与后端服务器组

返回 [SLB 产品入口](knowledge://clouds/aliyun/products/slb/slb.md)。

本专题覆盖 `ALIYUN::ALB::LoadBalancer`、`ALIYUN::ALB::ServerGroup` 与 `ALIYUN::ALB::BackendServerAttachment`；监听和转发规则见 [配置 ALB 监听与转发规则](knowledge://clouds/aliyun/products/slb/alb-listener-routing.md)，健康检查见 [配置 ALB 健康检查](knowledge://clouds/aliyun/products/slb/alb-health-check.md)，可用区查询见 [查询 ALB 可用区](knowledge://clouds/aliyun/products/slb/alb-zones-query.md)。

## 何时采用

- 前端流量为 `HTTP`、`HTTPS` 或 `QUIC`，需要应用层弹性、基于内容的路由或云原生入口时创建 ALB；纯 L4 转发改选 NLB/CLB。[什么是应用型负载均衡ALB](https://help.aliyun.com/zh/slb/application-load-balancer/what-is-alb)
- ALB、服务器组与后端随同一资源栈交付且生命周期一致时，同栈创建并用 `Ref` 或 `Fn::GetAtt` 建立依赖；资源跨栈共享或由外部管理时，通过参数传入已有 ID，避免重复创建。
- 多业务共享一个实例时，按业务划分服务器组，使后端归属、健康检查和调度策略可以分别管理。
- 创建实例前先确认目标地域开放给 ALB 的可用区，再决定 `ZoneMappings` 的可用区与交换机组合。

## 实例与网络

- `ALIYUN::ALB::LoadBalancer` 必填 `VpcId`、`AddressType`、`LoadBalancerEdition`、`ZoneMappings` 和 `LoadBalancerBillingConfig`。`AddressType` 取 `Intranet` 或 `Internet`，首字母大写；按量付费写 `LoadBalancerBillingConfig.PayType: PostPay`。[LoadBalancer 资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-loadbalancer)
- `ZoneMappings[]` 每项填写 `ZoneId` 与 `VSwitchId`；公开 ROS 资源要求至少指定两个可用区，每个可用区一个交换机。交换机须属于目标 VPC 且位于对应可用区。实际地域可用区清单用 [查询 ALB 可用区](knowledge://clouds/aliyun/products/slb/alb-zones-query.md) 核对。
- `LoadBalancerEdition` 常见示例为 `Basic`、`Standard`、`StandardWithWaf`，属性名不要缩写为 `Edition`。地址版本用 `AddressIpVersion`，常见示例为 `IPv4`、`DualStack`；完整枚举与版本可用性以官方资源定义为准。
- 删除保护用布尔属性 `DeletionProtectionEnabled`。实例 ID 与域名分别用 `Fn::GetAtt` 取 `LoadBalancerId` 与 `DNSName`；`DNSName` 属于实例，不属于监听。

## 服务器组与后端成员

- `ALIYUN::ALB::ServerGroup` 必填 `ServerGroupName` 与 `HealthCheckConfig`。`VpcId` 在公开 schema 中可选，但常规拓扑让 ALB、服务器组与后端同 VPC；`ServerGroupType` 常见示例为 `Instance`、`Ip`、`Fc`，完整取值以官方资源定义为准。[ServerGroup 资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup)
- 后端协议写在 `Protocol`，常见示例为 `HTTP`、`HTTPS`、`gRPC`。常见配对为 HTTP 后端承接 HTTP/HTTPS/QUIC 前端、HTTPS 后端用于 HTTPS 前端、gRPC 后端用于 HTTPS 或 QUIC 前端；完整配对表以官方服务器组与监听文档为准。
- 调度算法 `Scheduler` 常见示例为 `Wrr`、`Wlc`、`Sch`、`Uch`。会话保持在 `StickySessionConfig` 内，启用开关完整路径为 `StickySessionConfig.StickySessionEnabled`，不要提升为 `ServerGroup` 的直接属性。
- 服务器成员不写在 `ServerGroup` 属性内。用 `ALIYUN::ALB::BackendServerAttachment` 绑定成员，必填 `ServerGroupId` 与 `Servers`；成员结构、类型和数量上限以官方资源定义与产品配额为准。[BackendServerAttachment 资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-backendserverattachment)
- 服务器组输出 `ServerGroupId`，监听和规则的转发动作引用该 ID。同栈创建时用 `Fn::GetAtt` 获取；复用已有组时由参数传入 ID。

## 易错边界

- 不要把 CLB 的 `LoadBalancerSpec`、`MasterZoneId`、`SlaveZoneId` 用于 ALB，也不要在 ALB 服务器组顶层使用 `VServerGroupId` 或 `BackendServerPort`。
- VPC、交换机、可用区、证书等外部 ID 应参数化，不写入真实云资源 ID。配置 `ZoneMappings` 前先确认目标地域 ALB 实际支持的可用区。
- 本页只整理会影响创建、复用和归属判断的字段；未覆盖属性、枚举与版本差异以目标版本官方资源定义为准。实例创建成功不等于库存、配额、交换机或部署权限已满足。
