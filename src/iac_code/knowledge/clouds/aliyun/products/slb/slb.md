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

NLB（网络型负载均衡）面向 TCP、UDP 和 TCPSSL 的四层转发，适合高性能、自动弹性、低时延和大规模连接入口；官方产品概述标称单实例可达 1 亿并发连接，实际容量仍受地域、规格和后端影响（[产品概述](https://help.aliyun.com/zh/slb/network-load-balancer/product-overview/what-is-nlb/)）。需要 URL/Header/Cookie 等 L7 路由、重写或重定向时选 ALB；能力满足且成本优先时可评估 CLB。以下资源属性均位于各资源的 `Properties` 下，模板整体写法见 [ROS 模板](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数规范见 [参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

- `ALIYUN::NLB::LoadBalancer` 用于新建并管理 NLB 实例，依赖 VPC、可用区和交换机；公网或私网、IPv4 或双栈、计费、删除保护与跨可用区分发会改变地址、成本和容灾设计，实例输出 `LoadBalancerId` 与 `DNSName` 供下游引用。规划判断见 [规划 NLB 实例与网络](knowledge://clouds/aliyun/products/slb/nlb-instance-planning.md)。
- `ALIYUN::NLB::ServerGroup` 用于组织后端实例或 IP，常规拓扑中与实例同 VPC，并在监听创建前确定后端形态、协议配对、调度、健康检查与源地址策略。详见 [配置 NLB 服务器组与健康检查](knowledge://clouds/aliyun/products/slb/nlb-server-group-and-health-check.md)。
- `ALIYUN::NLB::Listener` 用于把实例的协议、端口、TLS 证书和转发目标组合为监听，依赖实例 ID 与服务器组 ID；单组转发用 `ServerGroupId`，多组能力按目标 schema 使用 `ServerGroupTuples`。详见 [配置 NLB 监听、TLS 与客户端地址](knowledge://clouds/aliyun/products/slb/nlb-listener-tls-and-client-ip.md)。
- `DATASOURCE::NLB::LoadBalancer` 用于按 `LoadBalancerId` 只读查询已有实例的属性（如 `VpcId`、`DNSName` 和状态输出），不创建或修改实例；查询结果不证明实例健康、权限或后端可用。复用细节见 [复用已有 NLB 与查询](knowledge://clouds/aliyun/products/slb/nlb-reuse-and-datasource-lookup.md)。

### 操作入口

- 新建完整拓扑按“实例 → 服务器组 → 监听”确定依赖；仅复用已有实例时用数据源查询属性，并把查询到的 `LoadBalancerId` 传给监听。复用 VPC、交换机、EIP 或证书时用调用方提供的必填字符串参数接收 ID，不硬编码真实云资源 ID。
- 本入口和专题未覆盖的字段、枚举或范围，按目标地域与版本核对官方 NLB schema；不要用 ALB/CLB 字段名、API 能力或历史模板推断 ROS 属性层级。公开 ROS 文档与 `GetResourceType` 元数据对个别范围记录不同，取值前先确认目标环境。

官方参考：[ROS NLB LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-loadbalancer) · [ROS NLB ServerGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-servergroup) · [ROS NLB Listener](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-listener) · [ROS DATASOURCE NLB LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/datasource-nlb-loadbalancer)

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
