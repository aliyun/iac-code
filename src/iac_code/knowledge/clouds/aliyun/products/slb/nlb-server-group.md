# 配置 NLB 服务器组与健康检查

本文是[阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)的 NLB 服务器组专题，覆盖 `ALIYUN::NLB::ServerGroup` 的后端选择、协议匹配、调度、保留客户端地址与健康检查。

## 何时采用

- 需要为监听提供后端、隔离健康状态或独立设置调度与保留客户端地址时创建服务器组；可以先创建空组，后续绑定后端，也可以在 `Servers` 列表中按需声明后端。
- 服务器组已经存在时，通过参数传入其 ID 供监听引用；同栈创建时由监听读取 `ServerGroupId`。

## 依赖与后端选择

- `ServerGroup` 必填 `VpcId` 和 `ServerGroupName`；常规拓扑与实例使用同一 VPC，`ServerGroupType: Instance` 的后端须与服务器组位于同一 VPC，否则实例类型后端无法加入。
- `ServerGroupType` 常见取值 `Instance` 与 `Ip`：前者挂载同 VPC 实例，后者按 IP 地址配置后端，字段细节以官方资源定义为准。
- 服务器组的地址版本字段拼写为 `AddressIPVersion`，与实例的 `AddressIpVersion` 不同；如需声明，IPv4 取 `Ipv4`，未声明时不额外补齐。
- 调度算法 `Scheduler` 常见示例为 `Rr`、`Wrr`、`Sch`、`Tch`、`Qch`，其中 QUIC ID 哈希仅用于 UDP 后端；完整取值见官方定义。
- 全端口转发、保留客户端地址与会话保持分别由 `AnyPortEnabled`、`PreserveClientIpEnabled`、`PersistenceEnabled` 控制，均为布尔属性；会话保持超时 `PersistenceTimeout` 为 0–3600 秒，连接优雅中断由 `ConnectionDrainEnabled` 控制且 `ConnectionDrainTimeout` 为 10–900 秒。

## 协议匹配与保留客户端地址

- 服务器组协议与监听协议匹配：`TCP` 监听连接 `TCP` 组，`UDP` 连接 `UDP` 组；`TCPSSL` 监听终止 TLS 且后端为明文 TCP 时，服务器组选 `Protocol: TCP`，并将 `PreserveClientIpEnabled` 设为 `false`。[客户端 IP 获取](https://www.alibabacloud.com/help/en/slb/network-load-balancer/use-cases/obtain-client-ip-addresses)
- NLB API 还为 TCP/UDP 监听列出可选的 `TCP_UDP` 服务器组；ROS 回读枚举为 `TCP`、`UDP`、`TCPSSL`，使用 API 扩展协议前先核对目标 ROS schema，不要当作通用 ROS 能力。[CreateServerGroup API](https://help.aliyun.com/zh/slb/network-load-balancer/developer-reference/api-nlb-2022-04-30-createservergroup)

## 健康检查决策

- 健康检查写在 `ServerGroup.Properties.HealthCheckConfig`，不属于监听资源；`HealthCheckEnabled` 是布尔值 `true` / `false`，不要写成字符串。
- `HealthCheckType` 在 TCP 与 HTTP 检查之间选择，常见写法 `Tcp`、`Http`；完整枚举与大小写以目标官方 schema 为准。HTTP 专属字段仅在 HTTP 检查时生效，TCP 检查不要追加。
- `HealthCheckConnectPort` 为 0–65535 的整数，`0` 表示复用后端端口；`HealthCheckConnectTimeout` 为 1–300 秒；`HealthyThreshold` 与 `UnhealthyThreshold` 均为 2–10 的整数。
- HTTP 检查使用 `HealthCheckUrl`（以 `/` 开头）、`HealthCheckDomain`、`HealthCheckHttpCode`（字符串列表）和 `HttpCheckMethod`。`HttpCheckMethod` 为可选字段，ROS 文档的 HTTP 默认值是 `GET`，常见示例 `GET`、`HEAD`，完整取值见官方定义。
- `HealthCheckInterval` 的记录范围因来源而异：公开 ROS 文档为 5–50 秒（默认 10 秒），`GetResourceType` 回读为 1–50 秒，NLB API 对 TCP/HTTP 检查为 1–50 秒。任一范围都不是通用部署保证；按目标 ROS 环境选择，需同时满足三处文档时取 5–50 秒。

## 易错边界

- 健康检查字段写到监听资源、`HealthCheckEnabled` 写成字符串、TCP 检查保留 HTTP 专属字段，是常见结构错误。
- 服务器组与实例跨 VPC、后端协议与监听协议不匹配，会破坏依赖前提；`TCPSSL` 明文 TCP 后端未关闭 `PreserveClientIpEnabled`，不符合官方客户端地址获取建议。
- 混用 `AddressIPVersion` 与 `AddressIpVersion` 时，先核对所属资源，再核对取值大小写。

官方来源：[ROS ALIYUN::NLB::ServerGroup](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-nlb-servergroup) · [ROS GetResourceType API](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype) · [NLB CreateServerGroup API](https://help.aliyun.com/zh/slb/network-load-balancer/developer-reference/api-nlb-2022-04-30-createservergroup) · [NLB 获取客户端 IP](https://www.alibabacloud.com/help/en/slb/network-load-balancer/use-cases/obtain-client-ip-addresses)
