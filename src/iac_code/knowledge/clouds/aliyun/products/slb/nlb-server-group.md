# 配置 NLB 服务器组与健康检查

返回 [NLB 配置要点](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时采用

- 需要为 NLB 定义后端池、后端协议、调度或健康检查时，使用 `ALIYUN::NLB::ServerGroup`。
- 后端实例尚未就绪时，可先创建未绑定成员的空组，后续再通过 `Servers` 挂载成员；是否直接声明后端取决于后端资源是否由同一模板管理。
- 需要主动剔除不健康后端时配置健康检查；健康检查属于服务器组，不是监听属性。

## 依赖与后端选择

- 必填 `VpcId` 与 `ServerGroupName`。常规拓扑中，服务器组与 NLB 实例使用同一 VPC，并引用同一个 VPC 参数或已核实同 VPC 的资源。
- `ServerGroupType` 常见取值为 `Instance` 与 `Ip`：按 ECS 等实例挂载时选 `Instance`，以 IP 指定后端时选 `Ip`；后端成员配置在 `Servers` 列表。
- 后端协议写在 `Protocol`，常见取值包括 `TCP`、`UDP`、`TCPSSL`，必须与监听协议和后端接收协议匹配；`TCPSSL` 终止 TLS 时的具体配对见[配置 NLB 监听与协议配对](knowledge://clouds/aliyun/products/slb/nlb-listener.md)。完整枚举与条件以目标 ROS schema 为准，不要把 OpenAPI/SDK 的扩展取值直接套到 ROS 模板。
- 服务器组地址版本字段拼写为 `AddressIPVersion`，与实例的 `AddressIpVersion` 不同。`Ref` 返回服务器组 ID，`Fn::GetAtt` 可取 `ServerGroupId`。

## 调度与运行能力

- 调度算法 `Scheduler` 常见取值包括 `Rr`、`Wrr`、`Sch`、`Tch`、`Qch`，其中 QUIC ID 哈希仅用于 UDP 后端；无明确调度需求时不主动配置。
- `AnyPortEnabled`、`PreserveClientIpEnabled` 与 `PersistenceEnabled` 分别控制全端口转发、保留客户端源 IP 和会话保持。它们是能力开关，是否启用取决于监听形态和后端对源地址的接收方式。

## 健康检查

健康检查配置在 `ServerGroup.Properties.HealthCheckConfig`，与 CLB 的监听级 `HealthCheck` 和 ALB 的健康检查字段名不同。显式启用时写 `HealthCheckEnabled: true`。

- `HealthCheckType` 常见取值为 `Tcp` 或 `Http`；大小写与服务器组 `Protocol` 的 `TCP`、`UDP` 不同，不能混用。
- HTTP 检查用 `HealthCheckUrl` 指定以 `/` 开头的路径，可按需配置 `HealthCheckDomain` 与 `HealthCheckHttpCode`，具体取值以官方定义为准；字段名与 ALB 的 `HealthCheckProtocol`、`HealthCheckPath`、`HealthCheckMethod` 不同。
- `HttpCheckMethod` 是可选属性，ROS 文档的 HTTP 检查默认值为 `GET`；本页仅将 `GET` 作为常见示例，完整取值以官方定义为准。该方法仅适用于 HTTP 检查，不扩展为 TCP 检查必填项。
- `HealthCheckConnectPort` 为 0–65535；`0` 表示沿用后端服务器端口，不是无效值。需要专用检查端口时显式填写非零端口。
- `HealthCheckConnectTimeout` 为 1–300 秒；`HealthyThreshold` 与 `UnhealthyThreshold` 为 2–10 的整数。
- `HealthCheckInterval` 的范围分来源标注：公开 ROS 资源文档为 5–50 秒且默认 10 秒；2026-12-06 ROS `GetResourceType` 元数据回读为 1–50 秒。若需兼容两处记录，5–50 秒是保守候选；仍须按目标 schema 核对，不写成通用部署保证。

## 易错边界

- 把健康检查写在 Listener 上，或照搬 ALB 的健康检查字段名。
- 将 `Tcp`、`Http` 与服务器组 `Protocol` 的协议枚举大小写混用。
- 只配置监听协议而让服务器组依赖隐含默认协议，造成前后端协议不一致。
- 在源地址敏感场景未核对监听形态与后端接收方式就开启 `PreserveClientIpEnabled`。

## 官方入口

- [ROS ALIYUN::NLB::ServerGroup](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-nlb-servergroup)
