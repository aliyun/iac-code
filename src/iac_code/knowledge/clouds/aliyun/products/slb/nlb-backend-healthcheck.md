# 配置 NLB 后端服务器组与健康检查

返回[负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。

## 服务器组的关键约束

来源：[ALIYUN::NLB::ServerGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-nlb-servergroup)。

- 必填 `VpcId` 与 `ServerGroupName`；常规同 VPC 拓扑中，实例与服务器组使用同一个 VPC。`Ref` 返回 `ServerGroupId`。
- `ServerGroupType` 支持 `Instance`（ECS 等实例后端）和 `Ip`（IP 后端）；后端成员写在服务器组的 `Servers` 嵌套列表（不是监听字段），可先创建空组，需求未要求时不要额外添加后端资源或绑定。
- `Protocol` 的 ROS 回读枚举为 `TCP`、`UDP`、`TCPSSL`。配对规则：`TCP` 监听接 `TCP` 组，`UDP` 监听接 `UDP` 组；`TCPSSL` 的后端组选择见[配置 NLB 监听与 TLS 终止](knowledge://clouds/aliyun/products/slb/nlb-listener-tls.md)。NLB API 文档另列 TCP/UDP 监听可选的 `TCP_UDP` 组，ROS 枚举未含，使用 API 扩展能力前核对目标 schema。
- 地址版本字段拼写为 `AddressIPVersion`（实例侧是 `AddressIpVersion`），两者不可互换。
- `Scheduler` 可用 `Rr`、`Wrr`、`Sch`、`Tch`、`Qch`；`Qch`（QUIC ID 哈希）仅用于 UDP 后端。
- `AnyPortEnabled`、`PreserveClientIpEnabled`、`PersistenceEnabled` 均为布尔属性，仅在需求明确时配置，不要因字段存在而默认开启；TCPSSL 终止 TLS 接明文 TCP 后端时必须关闭 `PreserveClientIpEnabled`。
- 多服务器组能力（`ServerGroupTuples`）与目标 schema 版本相关，未确认前不要与单目标 `ServerGroupId` 结构混用，也不能断言 NLB 永远只支持单服务器组。

## 健康检查分支

健康检查位于 `ServerGroup.Properties.HealthCheckConfig`，不是监听属性。

- `HealthCheckEnabled` 为布尔属性，显式开关时不要写成字符串；`HealthCheckType` 在公开 ROS 规范中取 `Tcp` 或 `Http`。
- `HealthCheckConnectPort` 为 0–65535 的整数，`0` 表示使用后端端口，是有效输入；需要固定检查端口时显式填写。
- HTTP 检查用 `HealthCheckUrl`（以斜杠开头的路径）、`HttpCheckMethod`、`HealthCheckHttpCode`（字符串列表）与 `HealthCheckDomain`（字符串）。不要混用 ALB 的 `HealthCheckProtocol`、`HealthCheckPath`、`HealthCheckMethod`。
- `HttpCheckMethod` 为可选，仅 HTTP 检查生效，常见取值如 `GET`、`HEAD`，完整定义见官方资源文档；公开 ROS 文档记录 HTTP 检查默认 `GET`。2026-12-06 经 ROS `GetResourceType` 与公开 ROS 文档共同核实为可选，旧 metadata 标为必填的说法已过时，该要求也不适用于 TCP 检查。来源：[ROS ServerGroup](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-nlb-servergroup)。
- `HealthCheckConnectTimeout` 为 1–300 秒；`HealthyThreshold` 与 `UnhealthyThreshold` 均为 2–10 的整数。

## HealthCheckInterval 的范围差异

| 来源 | 范围 |
| --- | --- |
| 公开 ROS 属性表 | 5–50 秒，默认 10 秒 |
| ROS `GetResourceType` 回读（2026-12-06 核实） | 1–50 秒 |
| NLB CreateServerGroup API（TCP/HTTP 检查） | 1–50 秒 |

两个 ROS 来源不一致，任一范围都不是通用部署保证。需要同时覆盖三处文档时取 5–50 秒；否则按目标 ROS 环境与所用协议核对后取值，可经 `GetResourceType` 查询目标环境 schema 确认。来源：[ROS ServerGroup](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-nlb-servergroup) · [CreateServerGroup API](https://help.aliyun.com/zh/slb/network-load-balancer/developer-reference/api-nlb-2022-04-30-createservergroup)。
