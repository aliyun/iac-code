# 消息队列RocketMQ版（RocketMQ 5.x）产品入口

消息队列RocketMQ版是阿里云基于 Apache RocketMQ 构建的分布式消息、事件、流处理平台，常用于微服务异步解耦、事件驱动处理、流式数据处理和流量削峰填谷；产品定位与消息模型见[官方产品概述](https://help.aliyun.com/zh/apsaramq-for-rocketmq/product-overview/what-is-apsaramq-for-rocketmq)。本页是 RocketMQ 5.x 实例的 ROS 产品入口，覆盖 `ALIYUN::ROCKETMQ5::Instance` 与 `DATASOURCE::ROCKETMQ5::Instance`；不覆盖 4.x 资源、Topic、Consumer Group 等其他资源类型。

## 核心选择

- **同栈创建并管理实例**：实例的创建、配置更新和释放需要由当前 ROS 栈管理，或既有实例的系列、规格、网络与成本不能满足要求时，使用 `ALIYUN::ROCKETMQ5::Instance`。选型、依赖、计费与变更边界见[创建 RocketMQ 5.x 实例](knowledge://clouds/aliyun/products/rocketmq/create-instance.md)。
- **复用已有实例**：实例已存在，或作为多个栈共享的基础设施不应随任一栈释放时，不要为了取值重复创建；使用 `DATASOURCE::ROCKETMQ5::Instance` 只读查询，或由调用方直接传入实例 ID。输入来源、刷新策略与输出边界见[查询已有 RocketMQ 5.x 实例](knowledge://clouds/aliyun/products/rocketmq/query-instance.md)。
- **同栈创建后查询**：需要读取同栈刚创建实例的状态或配置时，数据源的 `InstanceId` 应引用实例资源的 `InstanceId` 输出，使查询在实例创建完成后执行。
- **网络资源选择**：实例属性接收 VPC、交换机等资源 ID，不接收完整网络对象。同栈创建网络资源时先创建网络再引用其 ID；复用既有网络时直接传入已确认的 ID。

## 关键约束

- 创建实例的必填 `Properties` 为 `InternetInfo`、`ProductInfo`、`SeriesCode`、`SubSeriesCode`、`VpcInfo`。系列、规格、公网、私网与计费的具体判断见创建专题。
- 系列与网络在创建前确定：Serverless 与非 Serverless 不能互转；非 Serverless 主系列只支持单向升级；子系列与 VPC、交换机规划不能当作普通参数更新。完整可售组合和嵌套字段以官方资源定义与实例规格页为准。
- 消息收发规格随地域与实例系列变化；突发弹性、消息保留时长、公网下行带宽和存储用量都会改变容量与费用结论，创建前应一并规划。
- 两类资源输出集合不同：客户端接入点来自实例资源，状态、规格、网络与配额等查询字段来自数据源；引用前按[查询专题](knowledge://clouds/aliyun/products/rocketmq/query-instance.md)核对目标资源类型的输出清单。

## 相关导航

- [产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)

## 官方来源

- [产品概述：什么是云消息队列RocketMQ版](https://help.aliyun.com/zh/apsaramq-for-rocketmq/product-overview/what-is-apsaramq-for-rocketmq)
- [实例规格与选型](https://help.aliyun.com/zh/apsaramq-for-rocketmq/cloud-message-queue-rocketmq-5-x-series/product-overview/instance-specifications)
- [公网访问费用](https://help.aliyun.com/zh/apsaramq-for-rocketmq/cloud-message-queue-rocketmq-5-x-series/product-overview/internet-access-fee)
- [ALIYUN::ROCKETMQ5::Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rocketmq5-instance#concept-8fc6fdb)
- [DATASOURCE::ROCKETMQ5::Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-rocketmq5-instance)
