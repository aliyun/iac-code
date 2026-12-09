# ALB 监听与转发路由

监听接收流量并按默认动作或转发规则分发到服务器组。本页覆盖 `ALIYUN::ALB::Listener` 与 `ALIYUN::ALB::Rule` 的关键约束；服务器组与健康检查见[ALB 后端与健康检查](knowledge://clouds/aliyun/products/slb/alb-health-check.md)，返回[阿里云负载均衡选型指南](knowledge://clouds/aliyun/products/slb/slb.md)。

## 监听与证书

- `LoadBalancerId` 指向目标实例，`ListenerPort` 为 1–65535 的整数。
- HTTPS 监听通过 `Certificates[].CertificateId` 引用实际证书，可使用 `ALIYUN::CAS::Certificate::CertificateId` 关联已有证书。
- 默认转发用 `DefaultActions[].Type: ForwardGroup`，后端组 ID 写在 `DefaultActions[].ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`。同栈声明的后端组可通过 `Fn::GetAtt` 取 `ServerGroupId`，也可传入已有服务器组 ID。

来源：[ALIYUN::ALB::Listener schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-listener) · [证书参数关联](https://help.aliyun.com/zh/ros/cas-resources)。

## 按条件路由

`ALIYUN::ALB::Rule` 通过 `ListenerId` 关联监听：

- 同一监听下 `Priority` 须唯一，范围 1–10000，数值越小优先级越高。
- 路径匹配用 `RuleConditions[].Type: Path` 和 `RuleConditions[].PathConfig.Values`。
- 转发用 `RuleActions[].Type: ForwardGroup`、`RuleActions[].Order`（1–50000 的整数）和 `RuleActions[].ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`；组列表项可按需配置整数权重 `Weight`（0–100）。

来源：[ALIYUN::ALB::Rule schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule)。

## 资源依赖与易错边界

- 依赖链为 Rule → Listener → LoadBalancer，搭建顺序见[ALB 实例与可用区规划](knowledge://clouds/aliyun/products/slb/alb-instance-and-zones.md)；转发目标服务器组须已存在，同栈用 `Fn::GetAtt` 引用，复用则经参数传入 ID。
- 公开 ROS 文档和 ROS `GetResourceType` 都以 `Type` 命名条件项与动作项的类型字段，不要改用其他字段名。
- 布尔属性 `Http2Enabled` 仅适用于 HTTPS 监听，HTTP 监听配置它不产生预期效果。
- 同一监听下 `Priority` 冲突会导致规则创建失败；新增规则或调整优先级前整体核对既有规则。
