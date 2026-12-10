# ALB 监听与路由

返回 [阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。本页用于决定 `ALIYUN::ALB::Listener` 与 `ALIYUN::ALB::Rule` 的协议、默认转发、条件路由和引用关系；实例与网络选择见 [ALB 实例与可用区](knowledge://clouds/aliyun/products/slb/alb-instance-and-zones.md)，后端与健康检查见 [ALB 后端与健康检查](knowledge://clouds/aliyun/products/slb/alb-server-group-and-health-check.md)。

## 监听与默认转发

- `ALIYUN::ALB::Listener` 绑定 ALB 实例，必填 `LoadBalancerId`、`ListenerProtocol`、`ListenerPort` 与 `DefaultActions`。`ListenerPort` 为 1–65535 的整数。
- `ListenerProtocol` 常用 `HTTP`、`HTTPS`、`QUIC`；ALB 监听不支持 TCP 或 UDP。需要四层流量时改选 NLB 或 CLB。
- 默认转发使用 `DefaultActions[].Type: ForwardGroup`，目标组写在 `DefaultActions[].ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`。当前 Listener 默认动作结构不声明 `Weight`，不要把 Rule 的加权结构混入默认转发。字段结构见 [ROS ALB Listener](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener)。
- `Ref` 返回 `ListenerId`；实例域名 `DNSName` 属于 LoadBalancer，不属于 Listener。

## 条件路由与规则

- `ALIYUN::ALB::Rule` 用于在一个监听内追加条件路由，必填 `ListenerId`、`RuleName`、`Priority`、`RuleConditions` 与 `RuleActions`。只有唯一转发路径时使用 Listener 默认转发即可，不要为低价值路径额外创建规则。
- `Priority` 为 1–10000 的整数，同一监听内唯一，数值越小优先级越高。多个规则按业务重要性分配，便于后续插入新规则。
- 路径匹配常用 `RuleConditions[].Type: Path` 与 `RuleConditions[].PathConfig.Values`。条件字段是 `RuleConditions`，不是 `Conditions`。
- 转发动作常用 `RuleActions[].Type: ForwardGroup`、`RuleActions[].Order`（1–50000 的整数）和 `RuleActions[].ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`。动作字段是 `RuleActions`，不是 `Actions`。服务器组列表项可配置 0–100 的整数 `Weight`；多目标组流量分配需要显式写各自权重。完整条件类型与动作枚举见 [ROS ALB Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule)。
- `Direction` 常用 `Request` 或 `Response`；普通请求路由使用 `Request`。Rule 动作不限于转发，重定向、重写等能力按官方 schema 选择。`Ref` 返回 `RuleId`，其他输出属性以目标版本 attributes schema 为准。

## 证书与协议

- HTTPS 监听用 `Certificates[].CertificateId` 引用服务器证书，可结合 `ALIYUN::CAS::Certificate::CertificateId` 参数关联已有证书；证书资源选择见 [ROS 证书资源](https://help.aliyun.com/zh/ros/cas-resources)。
- `Http2Enabled` 仅适用于 HTTPS 监听。gRPC 后端需要 HTTPS 前端并确认 HTTP 2.0 能力；后端协议适配见 [ALB 后端与健康检查](knowledge://clouds/aliyun/products/slb/alb-server-group-and-health-check.md)。
- 健康检查在 ServerGroup 上，不在 Listener 或 Rule 上；不要使用 CLB 风格的监听健康检查字段。

## 依赖与复用决策

- 同栈拓扑：Listener 用 `LoadBalancerId` 引用实例；Rule 用 `ListenerId` 引用监听；默认转发或规则动作引用服务器组 ID。通过 `Ref` / `Fn::GetAtt` 建立依赖，避免只靠声明顺序。
- 复用已有监听：把 `ListenerId` 作为参数，仅创建 Rule；复用已有服务器组时同样传入 ID。
- 复用已有实例：只创建 Listener、Rule 和服务器组时，确保传入的实例 ID 与服务器组 VPC、协议兼容。

## 易错边界

- 默认动作与规则动作结构不同：Listener 默认转发不写 `Weight`，Rule 多组转发按需写权重；不要互相复制嵌套结构。
- 条件项和动作项的类型字段为 `Type`；不要使用其他别名。
- 条件与动作字段名写错（如 `Conditions`、`Actions`）会被 schema 拒绝，注意使用 `RuleConditions`、`RuleActions`。
- 未覆盖的动作类型、匹配条件或协议能力，以目标版本官方 schema 为准。

官方定义见 [ROS ALB Listener](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener) 与 [ROS ALB Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule)。
