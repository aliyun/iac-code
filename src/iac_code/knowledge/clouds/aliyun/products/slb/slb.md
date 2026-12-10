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

NLB 是面向四层（TCP/UDP/TCPSSL）的新一代负载均衡，单实例可达 1 亿并发连接，适合超高性能、极低延迟与保留客户端源 IP 的场景。[什么是 NLB](https://help.aliyun.com/zh/slb/network-load-balancer/product-overview/what-is-nlb/)

按操作选择资源，字段细节读对应专题；以下属性均位于各资源的 `Properties` 下：

- `ALIYUN::NLB::LoadBalancer`：本栈创建并管理入口实例。依赖已有 VPC 与可用区交换机，必填 `VpcId`、`AddressType`、`ZoneMappings`，决定公网/私网、地址版本与容灾范围。见[创建或复用 NLB 实例与网络规划](knowledge://clouds/aliyun/products/slb/nlb-instance-network.md)。
- `DATASOURCE::NLB::LoadBalancer`：只读查询已有实例，不创建也不修改实例，生命周期仍由创建方管理。定位特定实例时显式传入 `LoadBalancerId`（官方文档中为可选），用 `Fn::GetAtt` 读取 `VpcId`、`DNSName` 等属性供其他资源或输出使用。见[创建或复用 NLB 实例与网络规划](knowledge://clouds/aliyun/products/slb/nlb-instance-network.md)的查询一节。
- `ALIYUN::NLB::ServerGroup`：组织后端成员与健康检查。必填 `VpcId`、`ServerGroupName`，常规拓扑与实例同 VPC，`Protocol` 须与监听协议配对；健康检查写在组的 `HealthCheckConfig`，不是监听属性。见[配置 NLB 后端服务器组与健康检查](knowledge://clouds/aliyun/products/slb/nlb-backend-healthcheck.md)。
- `ALIYUN::NLB::Listener`：流量入口。依赖实例与服务器组（`LoadBalancerId`、`ServerGroupId`），转发目标直接表达，没有 ALB 的 `DefaultActions`；TCPSSL 在监听侧终止 TLS，后端配对与源 IP 保留开关有专门约束。见[配置 NLB 监听与 TLS 终止](knowledge://clouds/aliyun/products/slb/nlb-listener-tls.md)。

建模顺序：先定实例的网络与可用区，再定服务器组的协议与健康检查，最后让监听引用两者。这是减少返工的建模顺序，不是 JSON 声明顺序要求。

`Listener.IdleTimeout` 与 `HealthCheckConfig.HealthCheckInterval` 在公开 ROS 文档与 `GetResourceType` 回读中的范围不同，任一范围都不是通用部署保证；取值前先读对应专题中的来源对照与兼容区间。

精确约束以专题和官方资源文档为准。公开文档与目标环境的范围或枚举不一致、或字段地域敏感时，用目标环境 ROS `GetResourceType` 回读核对，以目标环境为准；元数据或文档搜索临时不可用时，不要凭记忆断言字段必填性或猜测属性名。模板引用与外部参数写法见 [ROS 模板](knowledge://clouds/aliyun/products/ros/ros-template.md) 和 [参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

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
