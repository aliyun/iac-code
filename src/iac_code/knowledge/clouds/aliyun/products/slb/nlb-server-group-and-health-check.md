# 配置 NLB 服务器组与健康检查

返回 [阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时创建服务器组

- `ALIYUN::NLB::ServerGroup` 组织后端成员、转发协议与健康检查，必填 `VpcId` 与 `ServerGroupName`；在 VPC 明确后、监听创建前确定。常规拓扑中与 NLB 实例使用同一 VPC，跨 VPC 或特殊组网需先核对目标能力。
- `ServerGroupType` 选 `Instance`（按实例挂载，适合稳定 ECS/ENI 后端）或 `Ip`（按 VPC 内 IP 接入，适合容器、弹性实例或临时地址）。
- 后端成员写在 `Servers` 列表，可先创建空组、后续由业务流程添加成员；空组能先完成监听与安全策略，但流量可用性仍取决于后端就绪。

## 协议、地址与调度

- `Protocol` 与监听协议配对：TCP 监听连接 `TCP` 组，UDP 监听连接 `UDP` 组；TCPSSL 终止 TLS 后的明文 TCP 后端选择见 [配置 NLB 监听、TLS 与客户端地址](knowledge://clouds/aliyun/products/slb/nlb-listener-tls-and-client-ip.md)。
- 服务器组的地址版本字段拼写为 `AddressIPVersion`，与实例的 `AddressIpVersion` 不同，不能混用；规划双栈时同步确认后端地址与安全组规则。
- `Scheduler` 常见取值包括 `Rr`、`Wrr`、`Sch`、`Tch`、`Qch`，完整取值与语义以官方资源定义为准；轮询、加权和哈希类分别适合无状态均衡、异构后端和会话相关分发等常见选择，`Qch` 仅用于 UDP 后端。
- `AnyPortEnabled`、`PreserveClientIpEnabled` 与 `PersistenceEnabled` 为可选布尔能力，分别控制全端口转发、客户端源 IP 保持与会话保持，仅按业务需要显式启用。
- NLB API 另为 TCP/UDP 监听列出 `TCP_UDP` 服务器组；回读的 ROS 服务器组枚举为 `TCP`、`UDP`、`TCPSSL`。使用 API 扩展能力前先核对目标 ROS schema，不要把 API 能力当成 ROS 必然支持。

## 健康检查

健康检查配置在 `ServerGroup.Properties.HealthCheckConfig` 嵌套对象内，不在 Listener 上，也不要套用 ALB 的 `HealthCheckProtocol`/`HealthCheckPath`/`HealthCheckMethod`：

- 启用时用 `HealthCheckEnabled: true`；`HealthCheckType` 取 `Tcp` 或 `Http`。
- HTTP 检查使用 `HealthCheckUrl`（以斜杠开头的路径）、`HealthCheckDomain`、`HealthCheckHttpCode`（字符串列表）与 `HttpCheckMethod`。`HttpCheckMethod` 为可选属性，ROS 文档的 HTTP 默认值是 `GET`，常见示例还有 `HEAD`，仅在 HTTP 检查中生效；完整取值以官方资源定义为准。
- `HealthCheckConnectPort` 为 0–65535 的整数，`0` 表示沿用后端服务器端口，是合法值而非无效值；需要独立探测端口时才显式写非零值。
- `HealthCheckConnectTimeout` 为 1–300 秒，`HealthyThreshold` 与 `UnhealthyThreshold` 为 2–10 的整数；阈值过低易抖动，过高会拖慢摘除，应结合业务超时选择。
- `HealthCheckInterval` 的记录来源不同：公开 ROS 属性表为 5–50 秒（默认 10 秒），ROS `GetResourceType` 回读为 1–50 秒，NLB API 对 TCP/HTTP 检查为 1–50 秒。分别标注来源，不要把任一范围当作通用部署保证；需同时兼容多来源时可先取交集 5–50 秒，再按目标 schema 核验。

## 易错边界

- 健康检查字段层级错误、ALB 字段名混用或 `AddressIPVersion` 拼写错误，都会导致模板或运行行为不符合预期。
- 服务器组与实例分属不同 VPC 会导致转发不可用；复用已有网络时先核对 VPC 一致性。
- 不要为了填满模板而虚构后端实例或 IP；空组、逐步挂载与会话保持都是按业务条件选择的能力。

官方参考：[ROS NLB ServerGroup](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-nlb-servergroup) · [中文版](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-servergroup) · [NLB CreateServerGroup API](https://help.aliyun.com/zh/slb/network-load-balancer/developer-reference/api-nlb-2022-04-30-createservergroup)
