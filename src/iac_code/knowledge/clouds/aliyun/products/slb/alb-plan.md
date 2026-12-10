# ALB 部署规划与路由

返回[阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时采用与复用

ALB 面向 `HTTP`、`HTTPS`、`QUIC` 应用层流量，适合路径、Header、Cookie 等内容路由，也适合微服务入口和云原生 Ingress。需要四层转发、UDP 或极低延迟时先评估 NLB；只求简单通用的负载均衡时可评估 CLB。参见[什么是应用型负载均衡ALB](https://help.aliyun.com/zh/slb/application-load-balancer/what-is-alb)。

- 同栈创建适合让 ROS 管理完整拓扑：先创建 `ALIYUN::ALB::LoadBalancer` 与 `ALIYUN::ALB::ServerGroup`，再创建 `ALIYUN::ALB::Listener`；需要条件分流时用 `ALIYUN::ALB::Rule` 挂到监听，需要添加成员时用 `ALIYUN::ALB::BackendServerAttachment`。
- 复用已有实例、服务器组、监听、证书或网络时，直接引用其 ID，并在变更前核对地域、VPC、协议与证书状态；不要为了复用而重复创建同名资源。
- 局部变更优先落在对应资源上：增加后端改 `BackendServerAttachment`，调整路由改 `Rule`，调整入口协议或端口改 `Listener`，不要通过重建整条链路处理局部需求。
- 可用区不确定时先用 `DATASOURCE::ALB::Zones` 查询 `ZoneIds` 或 `Zones`；`RefreshOptions` 常见取值为 `Always`、`Never`。数据源只发现可用区，不创建交换机，`VSwitchId` 仍须属于目标 VPC 并位于对应可用区。参见[ALB Zones 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-alb-zones)。
- 多个服务器组需要统一健康检查参数时，可评估 `ALIYUN::ALB::HealthCheckTemplate`；差异明显或一次性配置可直接写在 `ServerGroup` 的 `HealthCheckConfig`。模板与内联配置的关联字段以目标 ROS schema 为准，不要混写。参见[HealthCheckTemplate](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-healthchecktemplate)。

## 实例与可用区

`ALIYUN::ALB::LoadBalancer` 创建 ALB 实例，是监听的前置依赖。规划时先确定 VPC、地址形态、可用区与实例能力。参见[LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-loadbalancer)。

- `VpcId` 选择实例所属 VPC。`ZoneMappings` 的每一项用 `ZoneId` 与该可用区内的 `VSwitchId` 指定部署点；常见容灾设计使用多个不同可用区，实际数量按地域能力和目标 schema 核对，不把“至少两个可用区”写成所有地域的绝对规则。
- `AddressType` 使用 `Intranet` 或 `Internet`，不要套用 CLB 的小写值。私网实例不应附加公网 EIP、`AllocationId` 或带宽包相关字段；公网计费与带宽形态另行核对。
- `LoadBalancerEdition` 常见示例为 `Basic`、`Standard`、`StandardWithWaf`，影响能力与规格；按量付费写在 `LoadBalancerBillingConfig.PayType`，常见值为 `PostPay`。`DeletionProtectionEnabled` 控制删除保护。
- `AddressIpVersion` 常见示例为 `IPv4` 与 `DualStack`；完整取值以官方定义为准。`AddressAllocatedMode` 常见示例为 `Fixed` 或 `Dynamic`，是否显式声明取决于地址稳定性需求。
- `Ref` 返回实例 ID，`DNSName` 必须通过 `Fn::GetAtt` 获取，不要写成固定字符串。不要使用 CLB 的 `LoadBalancerSpec`、`MasterZoneId`、`SlaveZoneId` 等字段。

## 服务器组与健康检查

`ALIYUN::ALB::ServerGroup` 创建后端组并承载健康检查；成员挂载由 `ALIYUN::ALB::BackendServerAttachment` 独立完成。参见[ServerGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup)。

- `ServerGroupName` 标识业务用途。`ServerGroupType` 常见示例为 `Instance`、`Ip`、`Fc`；`Instance` 与 `Ip` 类型应配置与 ALB 匹配的 `VpcId`，`Fc` 后端协议仅适用于 HTTP。
- 后端 `Protocol` 常见示例为 `HTTP`、`HTTPS`、`gRPC`、`GRPC`。协议匹配要前后端一起判断：HTTP 后端可对应 HTTP/HTTPS/QUIC 前端，HTTPS 后端对应 HTTPS 前端，gRPC 后端对应 HTTPS/QUIC 前端。
- `Scheduler` 常见示例为 `Wrr`、`Wlc`、`Sch`、`Uch`，按流量分配策略选择。会话保持在 `StickySessionConfig` 中配置，不要与 `HealthCheckConfig` 混写。
- `HealthCheckConfig.HealthCheckEnabled` 是必填布尔开关。显式开启 HTTP 检查时，常见配置包括 `HealthCheckProtocol: HTTP`、以 `/` 开头的 `HealthCheckPath`、`HealthCheckConnectPort`（`0` 表示使用后端端口）和 `HealthCheckCodes`（如 `http_2xx`）。
- 健康检查字段必须使用完整名称：`HealthCheckConnectPort` 为 0–65535，`HealthCheckInterval` 为 1–50 秒，`HealthCheckTimeout` 为 1–300 秒，`HealthyThreshold` 与 `UnhealthyThreshold` 为 2–10 次。不要缩写为 `Interval` 或 `Timeout`。
- `HealthCheckCodes` 的类别规则适用于 HTTP 场景，不推广到 TCP 或 gRPC 检查。阈值与超时应结合业务收敛速度和后端承受能力选择，本页不提供单一通用最佳值。
- `ALIYUN::ALB::HealthCheckTemplate` 用于沉淀标准化健康检查。`HealthCheckTemplateName` 为 2–128 个字符并以字母、数字或中文开头，输出 `HealthCheckTemplateId`；名称其余规则和条件必填项以官方定义为准。
- ServerGroup 不使用 CLB 的 `VServerGroupId` 或顶层 `BackendServerPort`；主要输出为 `ServerGroupId`。

## 后端成员挂载

`ALIYUN::ALB::BackendServerAttachment` 在服务器组创建后执行，用 `ServerGroupId` 指向目标组，用 `Servers` 列表添加成员。参见[BackendServerAttachment](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-backendserverattachment)。

- `Servers` 最多 40 项。每项至少给出 `ServerId` 与 `ServerType`；常见 `ServerType` 为 `Ecs`、`Eni`、`Eci`、`Ip`，分别对应 ECS 实例、弹性网卡、弹性容器实例和 IP 地址。
- `Port` 为 1–65535，`Weight` 为 0–100 且默认 100。`Description` 可选，`ServerIp` 用于 ENI 多 IP 场景；其他字段以官方 schema 为准。
- 官方 schema 将 `ServerGroupId` 标记为不可更新，而 `Servers` 可更新。变更目标服务器组时按替换或重建关联核对影响；调整成员、端口或权重优先更新 `Servers`。
- ECS、ENI、ECI 等外部资源的状态、可用性和权限由调用方在部署前核对；未要求挂载后端时保留空组。

## 监听与条件路由

`ALIYUN::ALB::Listener` 是流量入口，依赖 `LoadBalancerId`；`ALIYUN::ALB::Rule` 依赖 `ListenerId`，用于在默认转发之外做条件路由。参见[Listener](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener) 与[Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule)。

- Listener 用 `ListenerProtocol` 与 `ListenerPort` 定义入口，协议为 `HTTP`、`HTTPS` 或 `QUIC`，端口为 1–65535，不支持 TCP/UDP。HTTPS 监听需要 `Certificates[].CertificateId`；`Http2Enabled` 仅适用于 HTTPS。
- 默认转发写在 `DefaultActions`，动作类型为 `ForwardGroup`，目标组 ID 位于 `ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`。当前 ROS Listener 默认动作结构不声明 `Weight`；多目标组加权分流交给 Rule 表达。
- 健康检查属于 ServerGroup，不是 Listener 的 CLB `HealthCheck` 字段。Listener 的主要输出是 `ListenerId`。
- Rule 的 `Priority` 为 1–10000，同一监听内必须唯一，数值越小优先级越高。路径匹配常用 `RuleConditions[].Type: Path` 与 `PathConfig.Values`；请求路由的 `Direction` 常用 `Request`，响应侧动作另查完整 schema。
- Rule 转发动作常用 `Type: ForwardGroup`、`Order`（1–50000）与 `ServerGroupTuples`。公开页面示例列出 `ServerGroupId`；若目标 schema 在元组中暴露 `Weight`，多组加权时逐组显式配置 0–100 的整数，不要把该结构复制到 Listener 默认动作。
- 条件项与动作项的类型字段均为 `Type`。Rule 的主要输出是 `RuleId`。

## 易错边界

- ALB 与 CLB 字段体系不同：不要混用 `ALIYUN::SLB::*` 的 `LoadBalancerSpec`、`MasterZoneId`、`SlaveZoneId`、`VServerGroupId` 或小写地址值。
- `DNSName` 不能伪造常量；`ZoneIds` 只是可用区输入，`ZoneMappings` 还需要匹配 VPC 与可用区的 `VSwitchId`。
- 服务器组成员与流量目标是两层关系：成员挂载用 `BackendServerAttachment`，监听默认转发和条件转发分别用 Listener/Rule 的 `ServerGroupTuples`。
- `HealthCheckTemplate` 与 ServerGroup 内联 `HealthCheckConfig` 是不同入口；未核实目标 schema 前，不推断两者的关联字段。
