# 消息队列RocketMQ版（RocketMQ 5.x）产品入口

消息队列RocketMQ版是阿里云基于 Apache RocketMQ 的分布式消息、事件与流处理平台，用于异步解耦、事件驱动、流处理与削峰填谷（[产品概述](https://help.aliyun.com/zh/apsaramq-for-rocketmq/product-overview/what-is-apsaramq-for-rocketmq)）。本页覆盖 RocketMQ 5.x 实例的 `ALIYUN::ROCKETMQ5::Instance` 与 `DATASOURCE::ROCKETMQ5::Instance`，不覆盖 4.x 实例、Topic、Consumer Group 等其他资源类型。

## 核心选择

- **同栈创建并管理实例**：生命周期由当前 ROS 栈管理，或既有实例不满足要求时，用 `ALIYUN::ROCKETMQ5::Instance`，依赖 VPC 与交换机 ID；系列、网络与计费创建后固定，创建前定案。必填属性、参数映射与规格计费见[创建 RocketMQ 5.x 实例](knowledge://clouds/aliyun/products/rocketmq/create-instance.md)。
- **复用已有实例**：实例已存在，或作为多栈共享基础设施不应随任一栈释放时，不要为了取值重复创建；用 `DATASOURCE::ROCKETMQ5::Instance` 只读查询（依赖已有实例 ID，不接管生命周期），或由调用方传入实例 ID。输入接法、刷新策略与输出边界见[查询已有 RocketMQ 5.x 实例](knowledge://clouds/aliyun/products/rocketmq/query-instance.md)。
- **变更已投产实例**：动模板前先区分原地更新、新建实例并行迁移或调整为保留复用；用[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)预览，出现替换即停止直接更新。属性级判定、产品侧变更边界、迁移清单与既有实例保护见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/rocketmq/migrate-instance.md)。

## 查阅顺序与临时故障

- 一个任务只读对应专题：新建（含参数映射、输出与条件接法）读创建专题，复用或观测读查询专题，改已投产实例读迁移专题；确实同时涉及多类操作时才加读。专题结论已对照官方资源定义核对，可直接采用；未覆盖的嵌套字段与完整枚举再查官方资源定义（[Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rocketmq5-instance#concept-8fc6fdb)、[数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rocketmq5-instance)）或 ROS `GetResourceType`，不必为专题已覆盖的结论逐项联网复核。通用 ROS 模板页只在专题未覆盖跨产品语法时读取。
- ROS `GetResourceType`、产品 API（如 `CreateInstance`）元数据或 help.aliyun.com 临时不可用（如域名解析失败）：稍候重试同一查询一次，仍失败则报告临时不可用，改用专题已核对结论继续任务；不要据此判定资源或属性不受支持，也不要连续换用搜索、抓取工具反复重试。

## 相关导航

- [产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)（通用语法，专题未覆盖时）
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)（通用参数语法，专题未覆盖时）
