# ALB ROS 资源参考

[返回主入口](knowledge://clouds/aliyun/products/slb/slb.md)

ALB 面向 HTTP、HTTPS 和 QUIC 等应用层流量，适合内容路由、重写、重定向、证书卸载和云原生 Ingress。本页只保留会改变设计、配置或排查结论的字段；完整枚举、默认值和版本差异以目标版本 ROS schema 为准。同栈创建、复用与参数关联见 [ALB 同栈创建与复用](knowledge://clouds/aliyun/products/slb/alb-ros-reuse-and-query.md)。

## 资源选择与依赖

- 创建实例：`ALIYUN::ALB::LoadBalancer`，依赖 VPC、可用区与交换机；地址、版本和计费字段决定实例形态。
- 维护后端逻辑组：`ALIYUN::ALB::ServerGroup`，承载后端类型、协议、调度、会话保持与健康检查；`Instance` / `Ip` 组常与实例同 VPC。
- 绑定具体成员：`ALIYUN::ALB::BackendServerAttachment`，依赖 `ServerGroupId`；需要 ECS、ENI、ECI 或 IP 后端时创建。
- 提供前端入口：`ALIYUN::ALB::Listener`，依赖 `LoadBalancerId`，决定协议、端口、证书与默认转发。
- 条件路由：`ALIYUN::ALB::Rule`，依赖 `ListenerId`；需要路径、Header、Cookie 等条件时才在默认转发外创建。
- 复用健康检查配置：`ALIYUN::ALB::HealthCheckTemplate`，独立创建模板；与 `ServerGroup` 内联 `HealthCheckConfig` 的关联方式需按目标 schema 或 API 核对。
- 查询可用区：`DATASOURCE::ALB::Zones`，只提供查询结果，不创建交换机，也不证明账号配额或部署成功。

## LoadBalancer

`ALIYUN::ALB::LoadBalancer` 用于创建实例，常用必填字段为 `VpcId`、`AddressType`、`LoadBalancerEdition`、`ZoneMappings` 与 `LoadBalancerBillingConfig`（[ROS 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-loadbalancer)）。

- `ZoneMappings` 每项成对填写 `ZoneId` 与该可用区内的 `VSwitchId`，并逐项核对地域、VPC 与交换机归属。多数地域至少两个不同可用区；少数本地地域有例外，以目标地域能力为准。
- `AddressType` 常见取值为 `Internet` / `Intranet`；私网实例不要附加公网 EIP、`AllocationId` 或带宽包。
- `LoadBalancerEdition` 常见示例为 `Basic`、`Standard`、`StandardWithWaf`，是否需要 WAF 能力是版本选择核心；`LoadBalancerBillingConfig.PayType` 常见示例为 `PostPay`。
- `AddressIpVersion` 常见示例为 `IPv4`、`Ipv4`、`DualStack`；`AddressAllocatedMode` 常见示例为 `Fixed` / `Dynamic`；`DeletionProtectionEnabled` 为布尔属性。
- `Ref` 返回实例 ID；`Fn::GetAtt` 可取 `LoadBalancerId` 与 `DNSName`，`DNSName` 属于实例而不是监听。

## ServerGroup 与健康检查

`ALIYUN::ALB::ServerGroup` 用于维护后端逻辑组，必填 `ServerGroupName` 与 `HealthCheckConfig`，其中 `HealthCheckConfig.HealthCheckEnabled` 为布尔必填（[ROS 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup)）。

- `VpcId` 用于 `Instance` / `Ip` 后端场景，并与 ALB 同 VPC；`ServerGroupType` 常见示例为 `Instance`、`Ip`、`Fc`，其中 `Fc` 后端仅支持 HTTP 协议。
- `Protocol` 常见示例为 `HTTP`、`HTTPS`、`gRPC`、`GRPC`；`Scheduler` 常见示例为 `Wrr`、`Wlc`、`Sch`、`Uch`。`StickySessionConfig` 可选，与 `HealthCheckConfig` 并列。
- 前后端协议需兼容：HTTP 后端可对应 HTTP、HTTPS 或 QUIC 前端；HTTPS 后端对应 HTTPS 前端；gRPC 后端对应 HTTPS 或 QUIC 前端。不要把某一组合写成 ALB 全部能力边界。
- 内联健康检查写在 `ServerGroup.Properties.HealthCheckConfig`：`HealthCheckProtocol` 常见示例为 `HTTP`、`HTTPS`、`TCP`、`gRPC`、`GRPC`；HTTP 检查的 `HealthCheckPath` 必须以 `/` 开头。
- `HealthCheckConnectPort` 取 0–65535，默认 `0` 表示使用后端成员端口，不是禁用检查，也不是监听端口；`HealthCheckCodes` 按检查协议选择：HTTP 常见示例为 `http_2xx` 等类别，gRPC 使用专用状态码或区间，不混用。
- `HealthCheckInterval` 为 1–50 秒，`HealthCheckTimeout` 为 1–300 秒，`HealthyThreshold` 与 `UnhealthyThreshold` 为 2–10；必须使用完整字段名，`Interval` / `Timeout` 不是别名。
- `Ref` 返回服务器组 ID；`Fn::GetAtt` 可取 `ServerGroupId`。

## HealthCheckTemplate

`ALIYUN::ALB::HealthCheckTemplate` 用于沉淀可复用的健康检查参数，必填 `HealthCheckTemplateName`（2–128 字符，摘录显示须以英文字母、数字或中文字符开头），输出 `HealthCheckTemplateId`（[ROS 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-healthchecktemplate#concept-ae1dcb3)）。

- 常见可选字段包括 `HealthCheckProtocol`（`HTTP`、`TCP`、`gRPC`）、`HealthCheckPath`（1–80 字符且以 `/` 开头）、`HealthCheckConnectPort`（0–65535，默认 0 表示使用后端端口）、`HealthCheckInterval`（1–50 秒，默认 2 秒）、`HealthCheckTimeout`、`HealthyThreshold`、`UnhealthyThreshold` 与 `HealthCheckCodes`（列表最多 20 项；HTTP 常见示例为 `http_2xx` 等类别）。
- `HealthCheckTimeout`、健康/不健康阈值及其他未列完整取值的字段，条件适用关系与范围以官方 schema 为准。
- `HealthCheckHttpVersion` 常见示例为 `HTTP1.0`、`HTTP1.1`；`HealthCheckMethod` 常见示例为 `HEAD`、`GET`、`POST`。条件适用关系以官方 schema 为准。
- 官方 `ServerGroup` 语法未列出模板 ID 字段；把模板应用到已有组前，先核对目标版本 schema 或相应 API，不要把模板字段搬进 Listener 或 `StickySessionConfig`。

## BackendServerAttachment

`ALIYUN::ALB::BackendServerAttachment` 用于向服务器组添加具体成员，必填 `ServerGroupId` 与 `Servers`（[ROS 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-backendserverattachment)）。

- `Servers` 最多 40 项，每项必填 `ServerType` 与 `ServerId`；常见 `ServerType` 为 `Ecs`、`Eni`、`Eci`、`Ip`。
- `Port` 指定 1–65535 的后端服务端口；`Weight` 指定 0–100 的权重，缺省 100。`Fn::GetAtt` 可取 `ServerGroupId`。
- 前端端口在 `Listener.ListenerPort`，健康检查端口在 `ServerGroup.HealthCheckConfig`，后端成员端口在本资源中，三者不要混写。

## Listener

`ALIYUN::ALB::Listener` 用于创建 HTTP、HTTPS 或 QUIC 监听，必填 `LoadBalancerId`、`ListenerProtocol`、`ListenerPort` 与 `DefaultActions`（[ROS 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener)）。

- 前端协议为 `HTTP`、`HTTPS` 或 `QUIC`，不是 TCP/UDP；`ListenerPort` 取 1–65535，只表示前端端口。
- HTTPS 监听在 `Certificates[].CertificateId` 引用服务器证书；证书 ID 应参数化。`Http2Enabled` 仅适用于 HTTPS 监听。
- QUIC 与 HTTPS 的升级或证书联动条件未在本文证据内核实时，先查目标 Listener schema；不要把未核对的联动字段写入默认动作。
- 默认转发用 `DefaultActions[].Type: ForwardGroup`，目标组写在 `ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`；当前 Listener 默认动作不声明 `Weight`，不要复制 Rule 的多目标权重结构。
- `Ref` 返回监听 ID；`Fn::GetAtt` 可取 `ListenerId`。健康检查在 ServerGroup，不是 Listener 的 CLB `HealthCheck` 字段。

## Rule

`ALIYUN::ALB::Rule` 用于在监听内创建条件转发规则，必填 `ListenerId`、`RuleName`、`Priority`、`RuleConditions` 与 `RuleActions`（[ROS 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule)）。

- `Priority` 取 1–10000，同一监听内唯一，数值越小优先级越高；`Direction` 可选，常见取值为 `Request` / `Response`。
- 路径条件用 `RuleConditions[].Type: Path` 与 `PathConfig.Values`；转发动作用 `RuleActions[].Type: ForwardGroup`、`Order`（1–50000）和 `ForwardGroupConfig.ServerGroupTuples`。
- 转发目标支持 `Weight`：单目标可缺省（缺省 100）或显式取 0–100；多目标须为每个转发组显式提供权重。不要把多目标结构用于单目标，也不要复制到 Listener 默认动作。
- `Ref` 返回规则 ID；`Fn::GetAtt` 可取 `RuleId`；`RuleIds` 是否可用取决于目标版本 attributes schema，不要默认宣称。

## 易错边界

- ALB 与 CLB/SLB 字段不同：不要把 `ALIYUN::SLB` 的 `LoadBalancerSpec`、`MasterZoneId`、`SlaveZoneId`、`VServerGroupId`、`BackendServerPort` 或 CLB Listener 健康检查字段套用到 ALB。
- 字段归属：`AddressIpVersion`、`AddressAllocatedMode`、`DeletionProtectionEnabled` 属于实例；`ServerGroupType`、`Protocol`、`HealthCheckConfig`、`StickySessionConfig` 属于服务器组；`ListenerProtocol`、`ListenerPort`、`Certificates`、`Http2Enabled`、`DefaultActions` 属于监听。
- 默认流量用 Listener 的 `DefaultActions`；只有需要路径、Header、Cookie 等条件匹配时才创建 `Rule`。
- 摘录中的枚举是常见示例，不是完整校验白名单；未列字段不要为“完整性”臆造，需完整取值时查官方 schema。

## 来源

- [什么是应用型负载均衡ALB](https://help.aliyun.com/zh/slb/application-load-balancer/what-is-alb)
- [ROS ALB LoadBalancer](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-loadbalancer)
- [ROS ALB ServerGroup](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-servergroup)
- [ROS ALB BackendServerAttachment](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-backendserverattachment)
- [ROS ALB Listener](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener)
- [ROS ALB Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule)
- [ROS ALB HealthCheckTemplate](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-healthchecktemplate#concept-ae1dcb3)
- [ROS ALB Zones 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-alb-zones)
