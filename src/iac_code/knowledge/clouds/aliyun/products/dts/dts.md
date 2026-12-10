# 数据传输服务 DTS

DTS（Data Transmission Service）是阿里云的数据传输与处理平台，用于在关系型数据库、NoSQL、OLAP 等数据源之间完成迁移、同步、订阅、集成、加工与校验（[产品概览](https://help.aliyun.com/zh/dts/product-overview/what-is-dts)）。本入口面向 ROS 原生模板，先判断应创建资源、复用已有对象还是只读查询；具体规格、字段与边界放在同目录专题。

## 相关导航

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板结构、条件部署、常用函数与 Outputs 规范
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数元数据与敏感值处理
- [产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)

## 资源选择与依赖

- `ALIYUN::DTS::Instance`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-instance)）：创建 DTS 实例，适合还没有实例或需要在同栈中交付实例的场景。`Type` 决定实例承担 `MIGRATION` 迁移、`SYNC` 同步或 `SUBSCRIBE` 订阅能力；创建时必须提供 `Type`、`InstanceClass`、`PayType`。规格、计费、Serverless 与复用任务的判断见[新建 DTS 实例](knowledge://clouds/aliyun/products/dts/dts-instance.md)。
- `ALIYUN::DTS::ConsumerGroup`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-consumergroup)）：为已有订阅实例创建消费组，适合下游应用需要独立消费身份时使用。它不创建 DTS 实例；`SubscriptionInstanceId` 必须指向 `SUBSCRIBE` 实例，不能指向迁移/同步实例或任务 ID。密码、用户名与输出约束见[为订阅实例创建消费组](knowledge://clouds/aliyun/products/dts/dts-consumer-group.md)。
- `DATASOURCE::DTS::MigrationJob`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-migrationjob)）：只读查询一个迁移作业，需要 `DtsInstanceId`。实例同栈创建时可用实例输出 `InstanceId` 接线；栈外实例应通过参数传入。输出字段、刷新行为与易混 ID 见[查询迁移作业与监控规则](knowledge://clouds/aliyun/products/dts/dts-datasource-queries.md)。
- `DATASOURCE::DTS::JobMonitorRule`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-jobmonitorrule)）：只读查询单个任务的监控告警规则，需要 `DtsJobId`。适合已知任务 ID 并要读取规则状态、通知周期等信息的场景；不要用它创建或修改规则。
- `DATASOURCE::DTS::JobMonitorRules`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-jobmonitorrules)）：只读枚举多个任务的监控规则，不接收 `DtsJobId` 输入，适合先拿到规则列表再筛选的场景。顶层输出为 `DtsJobIds` 与 `JobMonitorRules` 两个列表；单数与复数资源的输入和输出不可互换。

`DATASOURCE::*` 资源只查询信息，不创建、修改或删除云端资源。需要变更实例、消费组或任务配置时，应选择对应 `ALIYUN::DTS::*` 资源或确认当前 ROS 类型确实支持该写操作。

## 操作判断

- 新建实例、复用已有任务与只读查询是三类不同操作。需要产生云端 DTS 实例时用 `ALIYUN::DTS::Instance`；已经存在对象且只要读取信息时用 `DATASOURCE::*`；仅为消费订阅数据补充身份时用消费组资源。
- 实例 ID 与任务 ID 不能互换：实例资源输出 `InstanceId` 与 `JobId`，迁移作业查询输入 `DtsInstanceId`，监控规则单数查询输入 `DtsJobId`，复数查询输出 `DtsJobIds`。接线前先确认字段语义，再选择引用表达式。
- 消费组依赖订阅实例，而不是订阅实例依赖消费组。同栈创建时应先有 `Type=SUBSCRIBE` 实例，再让消费组引用该实例；不要把迁移/同步实例 ID 或任务 ID 传给 `SubscriptionInstanceId`。
- 监控规则单数与复数名称只差末尾 `s`，但查询对象不同。已知单个任务 ID 时选单数；需要枚举或筛选多个任务时选复数，且不要给复数资源补 `DtsJobId`。
- 字段取值、必填清单与输出属性以官方资源 schema 为准。摘录值只作为常见示例，不应被当作跨任务类型的完整枚举或校验白名单。

## 官方来源

- DTS 产品概览：https://help.aliyun.com/zh/dts/product-overview/what-is-dts
- `ALIYUN::DTS::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-instance
- `ALIYUN::DTS::ConsumerGroup`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-consumergroup
- `DATASOURCE::DTS::MigrationJob`：https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-migrationjob
- `DATASOURCE::DTS::JobMonitorRule`：https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-jobmonitorrule
- `DATASOURCE::DTS::JobMonitorRules`：https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-jobmonitorrules
