# 阿里云负载均衡 SLB 选型与操作入口

阿里云负载均衡 SLB 将公网或私网入口流量按监听和转发策略分发到多台后端服务器，用于扩展服务能力并提升可用性。产品族分为 CLB、ALB 和 NLB；先根据协议层级、路由能力、性能和既有拓扑选择产品，再决定复用已有实例还是同栈创建。

## 核心选型

| 产品 | 层级与常见协议 | 何时选择 | 关键前提 |
| --- | --- | --- | --- |
| CLB | L4/L7：TCP、UDP、HTTP、HTTPS | 通用负载均衡、成本优先或延续既有 CLB 拓扑 | VPC 部署核对 `VSwitchId`，实例规格受地域和可用区支持 |
| ALB | L7：HTTP、HTTPS、QUIC | URL/Header/Cookie 路由、重定向、微服务或 Ingress 网关 | `ZoneMappings` 至少两个可用区，交换机属于同一 VPC |
| NLB | L4：TCP、UDP、TCPSSL | 超高性能、极低延迟、UDP 或保留客户端源 IP | 实例、服务器组和监听按 VPC 与可用区统一规划 |

官方产品说明：[CLB](https://help.aliyun.com/zh/slb/classic-load-balancer/product-overview/what-is-clb/) · [ALB](https://help.aliyun.com/zh/slb/application-load-balancer/what-is-alb) · [NLB](https://help.aliyun.com/zh/slb/network-load-balancer/product-overview/what-is-nlb/)。

选择顺序可概括为：需要应用层路由、HTTP 到 HTTPS 统一入口、WAF 或 HTTP/2 时优先 ALB；只需四层且追求性能、源 IP 保留或 UDP 时优先 NLB；已有 CLB 或仅需简单通用四层/七层能力时评估 CLB。不要只按实例规格或价格选择，协议、证书终止、源地址和会话保持都会改变后端设计。

## 复用还是同栈创建

- 只读取既有 CLB/NLB 实例：分别使用 `DATASOURCE::SLB::LoadBalancer` 与 `DATASOURCE::NLB::LoadBalancer`，经参数传入实例 ID，取网络与状态输出，不重复创建实例；条件化复用时，数据源资源与引用其输出的资源、栈输出使用同一 `Condition`。
- 查询 ALB 可用区：使用 `DATASOURCE::ALB::Zones`，它只返回可用区信息，不创建 ALB；复用已有 ALB 实例、服务器组或监听时经参数传入对应 ID。
- 同栈统一管理生命周期：CLB 用 `ALIYUN::SLB::LoadBalancer`、`ALIYUN::SLB::Listener`、`ALIYUN::SLB::BackendServerAttachment`；ALB 用 `ALIYUN::ALB::LoadBalancer`、`ALIYUN::ALB::ServerGroup`、`ALIYUN::ALB::Listener`、按需 `ALIYUN::ALB::Rule` 与 `ALIYUN::ALB::HealthCheckTemplate`；NLB 用 `ALIYUN::NLB::LoadBalancer`、`ALIYUN::NLB::ServerGroup`、`ALIYUN::NLB::Listener`。同栈 ID 用 `Fn::GetAtt` 传递。
- 模板引用和参数写法见 [ROS 模板](knowledge://clouds/aliyun/products/ros/ros-template.md) 与 [参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 按需读取专题

- [CLB 实例、监听与后端挂载](knowledge://clouds/aliyun/products/slb/slb-clb-instance-and-listeners.md)：公网/私网、VPC、规格、监听、后端挂载和 `DATASOURCE::SLB::LoadBalancer` 查询。
- [ALB 实例与可用区规划](knowledge://clouds/aliyun/products/slb/alb-instance-and-zones.md)：`DATASOURCE::ALB::Zones`、`ZoneMappings`、实例版本、地址版本和输出。
- [ALB 后端与健康检查](knowledge://clouds/aliyun/products/slb/alb-health-check.md)：`ALIYUN::ALB::ServerGroup`、内联健康检查与 `ALIYUN::ALB::HealthCheckTemplate`。
- [ALB 监听与转发路由](knowledge://clouds/aliyun/products/slb/alb-listener-and-routing.md)：证书、HTTP/2、默认转发、规则优先级和权重。
- [NLB 实例与网络规划](knowledge://clouds/aliyun/products/slb/nlb-instance-and-network.md)：VPC、VSwitch、公网 EIP/带宽包、地址版本和删除保护。
- [配置 NLB 监听、后端与健康检查](knowledge://clouds/aliyun/products/slb/nlb-listener-and-backend.md)：服务器组、调度、源 IP、Proxy Protocol、TLS、健康检查和端口转发。
- [查询与复用已有 NLB 实例](knowledge://clouds/aliyun/products/slb/nlb-reuse-and-query.md)：`DATASOURCE::NLB::LoadBalancer` 的用途、刷新策略和输出。
- [核对 NLB 字段范围与 schema](knowledge://clouds/aliyun/products/slb/nlb-schema-ranges.md)：`IdleTimeout`、`HealthCheckInterval` 和来源差异的查询顺序。
- [SLB 证书、健康检查与会话保持](knowledge://clouds/aliyun/products/slb/slb-https-health-and-sessions.md)：三类产品共用的证书、HTTPS 入口、健康检查和会话决策。

## 易错速查

- 地址版本大小写不同：CLB 资源 `AddressIPVersion`，CLB 数据源输出 `AddressIpVersion`；ALB `AddressIpVersion` 取 `IPv4`/`DualStack`；NLB 实例 `AddressIpVersion` 取 `Ipv4`/`DualStack`，NLB 服务器组为 `AddressIPVersion`。
- NLB `DeletionProtectionConfig.Enabled` 是字符串 `"true"`/`"false"`，不是 JSON boolean；ALB 删除保护 `DeletionProtectionEnabled` 是布尔属性。
- NLB `TCPSSL` 须与后端 `Protocol: TCP`、`PreserveClientIpEnabled: false` 和 Proxy Protocol 决策一起评估。
- ALB 同一监听下规则 `Priority` 必须唯一；健康检查模板和服务器组内联配置不要同时维护同一策略。
- NLB 的 `IdleTimeout` 与 `HealthCheckInterval` 在公开 ROS 文档、目标环境 `GetResourceType` 回读和 NLB API 中的范围不同；全端口监听与服务器组协议枚举也有来源差异，落值前先核对专题。
