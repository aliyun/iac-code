# ALB 转发规则

面向 `ALIYUN::ALB::Rule` 的监听内条件转发决策。默认转发见 [ALB 实例与监听](knowledge://clouds/aliyun/products/slb/alb-instance-listener.md)，转发目标选择见 [ALB 服务器组与健康检查](knowledge://clouds/aliyun/products/slb/alb-server-group.md)。返回 [SLB 产品入口](knowledge://clouds/aliyun/products/slb/slb.md)。

## 何时采用

- 监听 `DefaultActions` 已提供兜底转发；需要在同一监听内按路径、域名等条件分流，或做多目标加权转发时，创建 `ALIYUN::ALB::Rule`。
- 只需要所有流量进入一个后端组时，优先使用监听默认转发，避免额外规则带来的优先级规划。

## 依赖与条件

- `ALIYUN::ALB::Rule` 通过 `ListenerId` 关联监听：同栈监听用 `Ref` 引用，复用已有监听时通过参数传入 ID。[ROS ALB Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule)
- `Priority` 为 1–10000 的整数，同一监听内必须唯一，数值越小优先级越高；多规则上线前先规划优先级，避免冲突。
- `Direction` 按规则作用阶段取 `Request` 或 `Response`。
- 条件项用 `RuleConditions[].Type` 区分：`Path` 的配置对象为 `PathConfig.Values`，路径值可使用前缀或通配匹配；`Host` 的配置对象为 `HostConfig`，完整嵌套字段查询目标 schema。
- 转发动作写 `RuleActions[].Type: ForwardGroup`，目标组 ID 位于 `RuleActions[].ForwardGroupConfig.ServerGroupTuples[].ServerGroupId`；动作序号 `Order` 为 1–50000 的整数，完整定义以官方 schema 为准。

## 多目标加权

- 单一转发目标可省略 `Weight`；多个转发目标必须在每个 `ServerGroupTuples` 列表项上显式给出 0–100 的整数 `Weight`，`0` 表示该目标不接收流量。
- `Weight` 属于转发目标列表项，不要提升到动作对象或 `ForwardGroupConfig` 顶层。

## 容易踩的坑

- 公开 ROS 文档与 ROS `GetResourceType` 都以 `Type` 命名条件项与动作项的类型字段，不要改用其他同义字段名。
- `Redirect`、`Rewrite` 等动作类型存在，但完整字段未在本文依据中覆盖，使用前查询目标 schema。
- `RuleName` 的长度、必填性与完整字符集需查询目标官方 schema；使用业务给定名称，不要用示例名称替代。

## 官方来源

- [ROS ALB Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-rule)
