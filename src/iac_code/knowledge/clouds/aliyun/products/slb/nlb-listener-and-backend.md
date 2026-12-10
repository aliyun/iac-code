# 配置 NLB 监听、后端与健康检查

返回 [阿里云负载均衡 SLB 选型与操作入口](knowledge://clouds/aliyun/products/slb/slb.md)。

本页覆盖 `ALIYUN::NLB::ServerGroup` 与 `ALIYUN::NLB::Listener` 的配置决策，字段位于各资源 `Properties` 下；实例、VSwitch、公网地址和删除保护见 [NLB 实例与网络规划](knowledge://clouds/aliyun/products/slb/nlb-instance-and-network.md)，只读取既有实例见 [查询与复用已有 NLB 实例](knowledge://clouds/aliyun/products/slb/nlb-reuse-and-query.md)。

## 服务器组、调度与源 IP

- `ALIYUN::NLB::ServerGroup` 必填 `VpcId` 和 `ServerGroupName`，常规拓扑中与实例同 VPC。`ServerGroupType` 常见 `Instance`（同 VPC 的 ECS 后端）与 `Ip`；后端写在 `Servers` 列表，可先创建空组再挂载。
- 服务器组的地址版本字段拼写为 `AddressIPVersion`，与实例的 `AddressIpVersion` 不同，大小写不要混用。
- `Scheduler` 常见取值 `Rr`、`Wrr`、`Sch`、`Tch`、`Qch`，其中 QUIC ID 哈希只用于 UDP 后端；完整定义见资源文档。
- 全端口转发、保留客户端源 IP、会话保持分别由布尔属性 `AnyPortEnabled`、`PreserveClientIpEnabled`、`PersistenceEnabled` 控制。
- 后端要直接看到客户端源 IP 时保留 `PreserveClientIpEnabled`。但 `TCPSSL` 监听在监听侧终止 TLS、后端接明文 TCP 时，必须选 `Protocol: TCP` 的服务器组并关闭 `PreserveClientIpEnabled`；此时如需传递源地址，改用 `ProxyProtocolEnabled`，且后端须支持 Proxy Protocol（[获取客户端 IP 地址](https://www.alibabacloud.com/help/en/slb/network-load-balancer/use-cases/obtain-client-ip-addresses)）。

来源：[ALIYUN::NLB::ServerGroup schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-servergroup)。

## 健康检查决策

- 健康检查写在 `ServerGroup.Properties.HealthCheckConfig`，用 `HealthCheckEnabled: true` 启用；`HealthCheckType` 在公开 ROS 规范中取 `Tcp` 或 `Http`，注意大小写拼写，不要照搬其他文档写法，部署前按目标 schema 核对。
- `HealthCheckConnectPort` 为 0–65535 的整数，`0` 表示使用后端端口，不是关闭检查。HTTP 检查用 `HealthCheckUrl` 填以斜杠开头的路径，`HealthCheckHttpCode` 为字符串列表，`HealthCheckDomain` 为字符串。
- `HttpCheckMethod` 在 ROS 资源文档和 `GetResourceType` 回读中都是可选属性，ROS 文档记录 HTTP 检查默认 `GET`，常见取值 `GET` 与 `HEAD`，仅在 HTTP 检查中生效；完整取值以官方定义为准。
- `HealthCheckConnectTimeout` 为 1–300 秒，`HealthyThreshold` 与 `UnhealthyThreshold` 为 2–10 的整数。检查间隔的可用范围随来源不同，落值前见 [核对 NLB 字段范围与 schema](knowledge://clouds/aliyun/products/slb/nlb-schema-ranges.md)。

## 监听、端口转发与 TLS

- `ALIYUN::NLB::Listener` 必填 `LoadBalancerId`、`ListenerProtocol` 和 `ListenerPort`。单组转发填 `ServerGroupId`，多组转发用 `ServerGroupTuples`，项内为 `ServerGroupId` 与 `Weight`。
- 同栈依赖用 `Fn::GetAtt` 取实例的 `LoadBalancerId` 和组的 `ServerGroupId`；复用已有资源时传入对应 ID。对外输出用实例 `DNSName` 与监听 `ListenerId`。
- 协议配对：`TCP` 监听接 `TCP` 组，`UDP` 监听接 `UDP` 组，`TCPSSL` 按上文源 IP 决策处理。`TCPSSL` 通过 `CertificateIds` 列表提供一个服务器证书，列表项可引用证书 ID 参数。
- 普通单端口范围为 1–65535；全端口监听的端口写法和组协议枚举在不同来源存在差异，见 [核对 NLB 字段范围与 schema](knowledge://clouds/aliyun/products/slb/nlb-schema-ranges.md)。

来源：[ALIYUN::NLB::Listener schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-listener)。

## 易错边界

- 开启 `ProxyProtocolEnabled` 前，后端应用必须能解析 Proxy Protocol，否则会把协议头当作业务数据。
- `TCPSSL` 的后端协议、源 IP 保留和证书配置是一个组合决策，不要只改其中一个字段。
- 全端口与健康检查端口不要混淆：`AnyPortEnabled` 影响转发端口范围，`HealthCheckConnectPort` 只影响健康检查目标。
- 跨产品迁移时，NLB 的 `HealthCheckType` 大小写、服务器组 `AddressIPVersion` 和实例 `AddressIpVersion` 都不能照抄 ALB/CLB 写法。
