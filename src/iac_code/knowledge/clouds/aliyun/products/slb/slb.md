# 阿里云负载均衡选型指南

## 产品对比

| 产品 | 层级 | 协议 | 适用场景 |
|------|------|------|----------|
| CLB（传统型） | L4/L7 | TCP/UDP/HTTP/HTTPS | 通用场景，成本低 |
| ALB（应用型） | L7 | HTTP/HTTPS/QUIC | 高级路由、微服务网关 |
| NLB（网络型） | L4 | TCP/UDP/TCPSSL | 超高性能、极低延迟 |

### 选型决策树

```
需要 L7 路由（URL/Header/Cookie 转发）？
├── 是 → ALB（应用型负载均衡）
│         - 基于内容的路由
│         - 重写/重定向
│         - WAF 集成
│         - WebSocket/HTTP2
└── 否 → 需要超高性能（百万 QPS / 极低延迟）？
          ├── 是 → NLB（网络型负载均衡）
          │         - 保持客户端源 IP
          │         - UDP 支持
          └── 否 → CLB（传统型负载均衡）
                    - 成本最低
                    - 配置简单
                    - TCP/HTTP 均支持
```

## CLB 配置要点

涉及 3 个资源类型：
- `ALIYUN::SLB::LoadBalancer`：创建实例，关键属性 `AddressType`（internet/intranet）、`LoadBalancerSpec`
- `ALIYUN::SLB::Listener`：配置监听，关键属性 `Protocol`、`ListenerPort`、`BackendServerPort`、`HealthCheck`
- `ALIYUN::SLB::BackendServerAttachment`：绑定后端服务器

## ALB 配置要点

涉及 3 个资源类型：
- `ALIYUN::ALB::LoadBalancer`：创建实例，需配置 `ZoneMappings`（至少 2 个可用区）
- `ALIYUN::ALB::ServerGroup`：配置服务器组和健康检查
- `ALIYUN::ALB::Listener`：配置监听，通过 `DefaultActions` 的 `ForwardGroup` 关联 ServerGroup

## ALB ROS 资源参考

- `ALIYUN::ALB::LoadBalancer` 用 `VpcId` 选择专有网络，每个 `ZoneMappings` 项用 `ZoneId` 与对应可用区的 `VSwitchId`，至少指定两个可用区。实例版本用 `LoadBalancerEdition`（`Basic`、`Standard`、`StandardWithWaf`），地址用 `AddressType`（`Intranet` 或 `Internet`）和 `AddressIpVersion`（`IPv4` 或 `DualStack`）。按量计费用 `LoadBalancerBillingConfig.PayType: PostPay`，删除保护用布尔属性 `DeletionProtectionEnabled`。使用 `Fn::GetAtt` 取 `DNSName` 可获得实例域名。 [LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-loadbalancer)
- `ALIYUN::ALB::ServerGroup` 用 `VpcId` 选择所属 VPC。同 VPC 的 ECS 后端可用 `ServerGroupType: Instance`，HTTP 后端用 `Protocol: HTTP`。显式开启 HTTP 健康检查时，在 `HealthCheckConfig` 内填写 `HealthCheckEnabled: true`、`HealthCheckProtocol: HTTP`，按需配置 `HealthCheckPath`、`HealthCheckConnectPort` 和 `HealthCheckCodes`，如 `["http_2xx"]`。 [ServerGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup)
- `ALIYUN::ALB::Listener` 的 `LoadBalancerId` 指向目标实例，`ListenerPort` 为 1–65535 的整数。HTTPS 监听通过 `Certificates[].CertificateId` 引用实际证书，可使用 `ALIYUN::CAS::Certificate::CertificateId` 关联已有证书。布尔属性 `Http2Enabled` 仅适用于 HTTPS 监听。默认转发用 `DefaultActions[].Type: ForwardGroup`，后端组 ID 写在 `DefaultActions[].ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`。同栈声明的后端组可通过 `Fn::GetAtt` 取 `ServerGroupId`，也可传入已有服务器组 ID。 [Listener](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener) · [证书参数关联](https://help.aliyun.com/zh/ros/cas-resources)
- 使用 `ALIYUN::ALB::Rule` 按条件路由时，通过 `ListenerId` 关联监听。同一监听下 `Priority` 须唯一，范围 1–10000，数值越小优先级越高。路径匹配用 `RuleConditions[].Type: Path` 和 `RuleConditions[].PathConfig.Values`；转发用 `RuleActions[].Type: ForwardGroup`、`RuleActions[].Order`（1–50000 的整数）和 `RuleActions[].ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`。可按需在组列表项中配置整数权重 `Weight`（0–100）。公开 ROS 文档和 ROS `GetResourceType` 都以 `Type` 命名条件项与动作项的类型字段。 [Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule)

## NLB 配置要点

网络型负载均衡（NLB）面向四层转发，支持 `TCP`、`UDP`、`TCPSSL`，适合超高性能、自动弹性和保留客户端源 IP 的场景；官方产品概述称单实例可达 1 亿并发连接。需要 HTTP/HTTPS 内容路由、重写或重定向时选择 ALB。[什么是 NLB](https://help.aliyun.com/zh/slb/network-load-balancer/product-overview/what-is-nlb/)

同栈编排先创建实例和服务器组，再由监听关联两者，字段位于各资源 `Properties` 下。模板引用与外部参数写法见 [ROS 模板](knowledge://clouds/aliyun/products/ros/ros-template.md) 和 [参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：

- `ALIYUN::NLB::LoadBalancer`：创建实例并决定 VPC、公网/私网地址、可用区与交换机映射、计费和删除保护；复用已有实例改用 `DATASOURCE::NLB::LoadBalancer`，按 `LoadBalancerId` 查询并以 `Fn::GetAtt` 读取 `VpcId`、`DNSName` 等属性。地址、网络与复用决策见 [规划 NLB 实例与网络](knowledge://clouds/aliyun/products/slb/nlb-instance.md)。
- `ALIYUN::NLB::ServerGroup`：组织后端、协议、调度、保留客户端地址和健康检查；常规拓扑与实例使用同一 VPC，健康检查配置在 `HealthCheckConfig`，不属于监听。后端与健康检查选择见 [配置 NLB 服务器组与健康检查](knowledge://clouds/aliyun/products/slb/nlb-server-group.md)。
- `ALIYUN::NLB::Listener`：把实例端口接入一个服务器组；协议决定证书与后端协议，除 `TCP`、`UDP`、`TCPSSL` 外没有 HTTP/HTTPS 监听。端口、证书与转发决策见 [配置 NLB 监听、协议与证书](knowledge://clouds/aliyun/products/slb/nlb-listener.md)。

跨资源关键判断：

- 一个监听只关联一个服务器组；NLB 没有 ROS `Rule` 资源，不支持路径或域名分流，也不要把 ALB 的多服务器组加权转发写法套用到 NLB。
- `TCP` 监听连接 `TCP` 服务器组，`UDP` 连接 `UDP` 组；`TCPSSL` 监听终止 TLS 且后端为明文 TCP 时，服务器组选 `Protocol: TCP` 并关闭 `PreserveClientIpEnabled`。[客户端 IP 获取](https://www.alibabacloud.com/help/en/slb/network-load-balancer/use-cases/obtain-client-ip-addresses)
- `Listener.IdleTimeout` 与 `ServerGroup.HealthCheckConfig.HealthCheckInterval` 在公开 ROS 文档和 `GetResourceType` 回读中的范围不同，任一范围都不是通用部署保证；取值按目标 ROS 环境选择，来源对照见对应专题。

- [ROS ALIYUN::NLB::LoadBalancer](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-nlb-loadbalancer)
- [ROS ALIYUN::NLB::ServerGroup](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-nlb-servergroup)
- [ROS ALIYUN::NLB::Listener](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-nlb-listener)
- [ROS DATASOURCE::NLB::LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/datasource-nlb-loadbalancer)

## HTTPS 配置建议

- 证书上传到阿里云证书管理服务（SSL Certificates Service）
- SLB/ALB 监听器配置 HTTPS，引用证书 ID
- HTTP → HTTPS 重定向：ALB 支持配置监听器重定向规则

## 健康检查最佳实践

- 配置专用健康检查接口（如 `/health`），返回 200 即视为健康
- 阈值设置：健康阈值 3 次，不健康阈值 3 次，间隔 5 秒
- 避免用业务接口做健康检查（防止误判）

## 会话保持

- CLB：支持基于 Cookie 的会话保持
- ALB：支持基于 Cookie 和源 IP 的会话保持
- 无状态应用：不需要会话保持，水平扩展更灵活
