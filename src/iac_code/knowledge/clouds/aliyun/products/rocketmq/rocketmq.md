# 消息队列RocketMQ版（RocketMQ 5.x）产品入口

消息队列RocketMQ版是阿里云基于 Apache RocketMQ 构建的分布式消息、事件、流处理平台，常用于微服务异步解耦、事件驱动处理、流式数据处理和流量削峰填谷；产品定位与消息模型见[官方产品概述](https://help.aliyun.com/zh/apsaramq-for-rocketmq/product-overview/what-is-apsaramq-for-rocketmq)。本页是 RocketMQ 5.x 实例的 ROS 产品入口，覆盖 `ALIYUN::ROCKETMQ5::Instance` 与 `DATASOURCE::ROCKETMQ5::Instance`；不覆盖 4.x 资源、Topic、Consumer Group 等其他资源类型。

## 核心选择

- **同栈创建并管理实例**：实例的创建、配置更新和释放需要由当前 ROS 栈管理，或既有实例的系列、规格、网络与成本不能满足要求时，使用 `ALIYUN::ROCKETMQ5::Instance`。选型、依赖、计费与变更边界见[创建 RocketMQ 5.x 实例](knowledge://clouds/aliyun/products/rocketmq/create-instance.md)。
- **复用已有实例**：实例已存在，或作为多个栈共享的基础设施不应随任一栈释放时，不要为了取值重复创建；使用 `DATASOURCE::ROCKETMQ5::Instance` 只读查询，或由调用方直接传入实例 ID。输入来源、刷新策略与输出边界见[查询已有 RocketMQ 5.x 实例](knowledge://clouds/aliyun/products/rocketmq/query-instance.md)。
- **变更已投产实例**：先逐项判定属于原地更新、需新建实例并行迁移，还是需先调整栈管理方式保留既有实例；直接修改不可更新属性可能触发实例替换，旧生产实例被释放，`InstanceId` 与接入点随之改变，客户端必须切换。判定矩阵、迁移清单与保护手段见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/rocketmq/migrate-instance.md)。
- **同栈创建后查询**：需要读取同栈刚创建实例的状态或配置时，数据源的 `InstanceId` 应引用实例资源的 `InstanceId` 输出，使查询在实例创建完成后执行。
- **网络资源选择**：实例属性接收 VPC、交换机等资源 ID，不接收完整网络对象。同栈创建网络资源时先创建网络再引用其 ID；复用既有网络时直接传入已确认的 ID。

## 关键约束

- 创建实例的必填 `Properties` 为 `InternetInfo`、`ProductInfo`、`SeriesCode`、`SubSeriesCode`、`VpcInfo`。系列、规格、公网、私网与计费的具体判断，以及属性类型对应的参数类型与绑定方式，见[创建专题](knowledge://clouds/aliyun/products/rocketmq/create-instance.md)。
- 系列、网络与计费在创建前确定：Serverless 与非 Serverless 不能互转；非 Serverless 主系列只升不降；子系列、VPC、付费类型、购买时长与自动续费创建后均不允许栈内更新。逐项变更判定与既有实例保护见[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/rocketmq/migrate-instance.md)；完整可售组合和嵌套字段以官方资源定义与实例规格页为准。
- 消息收发规格随地域与实例系列变化；突发弹性、消息保留时长、公网下行带宽和存储用量都会改变容量与费用结论，创建前应一并规划。
- 生产栈动模板前先用[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)确认每项变更是修改还是替换，出现替换即停止直接更新；产品侧升配或转包年包月后模板可能与实例现状漂移，先按[配置迁移与既有实例保护](knowledge://clouds/aliyun/products/rocketmq/migrate-instance.md)核对现状再更新。
- 两类资源输出集合不同：客户端接入点来自实例资源，状态、规格、网络与配额等查询字段来自数据源；引用前按[查询专题](knowledge://clouds/aliyun/products/rocketmq/query-instance.md)核对目标资源类型的输出清单。

## 资料查询顺序与临时故障

- 属性约束、变更判定与输出边界先读本页链接的同目录专题，其结论已对照官方资源定义核对，可直接采用；专题未覆盖的嵌套字段与完整枚举再查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rocketmq5-instance#concept-8fc6fdb)或 ROS `GetResourceType`，不必为专题已覆盖的结论逐项联网复核。
- ROS `GetResourceType`、产品 API（如 `CreateInstance`）元数据暂不可用，或 help.aliyun.com 访问失败（如域名解析失败），属于临时故障：稍候重试同一查询一次，仍失败则报告临时不可用，改用本地专题中已核对的结论继续任务；不要据此判定资源或属性不受支持，也不要连续换用搜索、抓取工具反复重试。

## 相关导航

- [配置迁移与既有实例保护](knowledge://clouds/aliyun/products/rocketmq/migrate-instance.md)
- [产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)

## 官方来源

- [产品概述：什么是云消息队列RocketMQ版](https://help.aliyun.com/zh/apsaramq-for-rocketmq/product-overview/what-is-apsaramq-for-rocketmq)
- [实例规格与选型](https://help.aliyun.com/zh/apsaramq-for-rocketmq/cloud-message-queue-rocketmq-5-x-series/product-overview/instance-specifications)
- [公网访问费用](https://help.aliyun.com/zh/apsaramq-for-rocketmq/cloud-message-queue-rocketmq-5-x-series/product-overview/internet-access-fee)
- [ALIYUN::ROCKETMQ5::Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rocketmq5-instance#concept-8fc6fdb)
- [DATASOURCE::ROCKETMQ5::Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-rocketmq5-instance)
- [使用更改集更新资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)
