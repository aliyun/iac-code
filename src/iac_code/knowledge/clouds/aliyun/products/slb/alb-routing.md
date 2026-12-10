# ALB 监听与内容转发

返回主入口：[阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。

## 资源关系

一个 LoadBalancer 下可挂多个 Listener，一个 Listener 下可挂多条 Rule，规则只作用于所属监听。监听默认转发与 Rule 的条件转发都通过 `ForwardGroupConfig.ServerGroupTuples[].ServerGroupId` 指向 ServerGroup：同栈创建用 `Ref`/`Fn::GetAtt` 引用，复用已有组用参数传入 ID。

## 监听：ALIYUN::ALB::Listener

必填 Properties：`LoadBalancerId`、`ListenerProtocol`、`ListenerPort`（1–65535 整数）、`DefaultActions`。

- `ListenerProtocol`：`HTTP`、`HTTPS`、`QUIC`；ALB 不支持 TCP/UDP 监听，四层需求选 CLB 或 NLB。
- HTTPS 监听必须配置 `Certificates` 列表，列表项 `CertificateId` 引用数字证书管理服务（CAS）托管的证书；证书归属监听，不在 LoadBalancer 或 ServerGroup 上。证书参数可用 `AssociationProperty: ALIYUN::CAS::Certificate::CertificateId` 关联选择（[参数关联说明](https://help.aliyun.com/zh/ros/user-guide/associationproperty-and-associationpropertymetadata/)）。
- `Http2Enabled`（布尔）与 `SecurityPolicyId` 仅 HTTPS 监听支持；`SecurityPolicyId` 默认系统安全策略 `tls_cipher_policy_1_0`。
- 超时：`IdleTimeout` 1–60 秒（默认 15）；`RequestTimeout` 1–180 秒（默认 60），超时后向客户端返回 HTTP 504。按业务响应时长调整。
- 默认转发：`DefaultActions[].Type: ForwardGroup`，目标组写在 `ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`。当前 ROS 默认动作结构不声明 `Weight`，不要把 Rule 的加权结构放进默认转发。
- 输出 `ListenerId`；`Ref` 返回监听 ID。实例域名 `DNSName` 从 LoadBalancer 获取（见[实例与可用区](knowledge://clouds/aliyun/products/slb/alb-instance.md)）。

来源：[ROS Listener 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener)。

## 转发规则：ALIYUN::ALB::Rule

何时采用：仅在需要按路径等内容条件分流或多服务器组加权转发时创建；未命中任何规则条件的流量走监听 `DefaultActions`，全量转发到单一服务器组的场景无需 Rule。

- 必填 Properties：`ListenerId`、`RuleName`（2–128 字符）、`Priority`、`RuleConditions`、`RuleActions`。`ListenerId` 指向规则挂载的监听。
- `Priority`：1–10000，同一监听内必须唯一，数值越小优先级越高。
- 路径条件：`RuleConditions[].Type: Path`，匹配值在 `PathConfig.Values`（字符串列表）。通配符等路径匹配语法、其他条件类型与数量上限未在本页确证，编写前查官方定义。
- 转发动作：`RuleActions[].Type: ForwardGroup`，`Order` 为 1–50000 整数且同规则内不能重复；目标组在 `ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`。
- 权重：按 ALB 官方定义，单一目标组时 `Weight` 可缺省（默认 100），多个目标组必须逐组显式提供整数 `Weight`（0–100）。公开 ROS Rule 属性表的 `ServerGroupTuples` 仅列出 `ServerGroupId`，使用权重前用 ROS `GetResourceType` 核对目标环境 schema。
- `Direction`（`Request`/`Response`）是 `Properties` 下与 `RuleActions` 同层的可选属性，不在动作项内；省略时的默认行为未确证，以官方定义为准，仅在明确要求区分方向时写入。
- 条件项与动作项的类型字段都名为 `Type`，公开 ROS 文档与 ROS `GetResourceType` 一致。
- 输出以 `RuleId`（单数）为准，不要假设 `RuleIds` 等复数形式可用；其余输出按目标版本 attributes schema 核对。

来源：[ROS Rule 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule)。

## 易错边界

- 默认转发与 Rule 都用 `ServerGroupTuples`，但结构不可互换：加权配置只放在 Rule 动作中。
- 归属区分：证书在 Listener，健康检查在 ServerGroup（见[后端与健康检查](knowledge://clouds/aliyun/products/slb/alb-backends.md)）。
