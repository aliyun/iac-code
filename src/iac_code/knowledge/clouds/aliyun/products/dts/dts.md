# 数据传输服务 DTS

数据传输服务 DTS（Data Transmission Service）是阿里云的数据传输与处理平台，支持数据迁移、同步、订阅（变更跟踪）、集成与加工，并提供数据校验；可在关系型数据库（RDBMS）、非关系型数据库（NoSQL）、数据多维分析（OLAP）等数据源之间构建数据传输链路（[产品概述](https://help.aliyun.com/zh/dts/product-overview/what-is-dts)）。本页是 ROS 原生 JSON 模板（`ROSTemplateFormatVersion` 为 `2015-09-01`）中编排 DTS 的产品入口，聚焦资源选型与跨资源复用判断；具体配置决策与操作边界见同目录专题。

## 资源选型与专题导航

- 创建迁移、同步或订阅实例：使用 `ALIYUN::DTS::Instance`，`Type` 取 `MIGRATION`（数据迁移）、`SYNC`（数据同步）或 `SUBSCRIBE`（数据订阅 / 变更跟踪），并显式提供 `InstanceClass` 与 `PayType`。官方资源文档建议用新版资源组合替代旧版任务资源（如旧版 `ALIYUN::DTS::MigrationJob` 用 `ALIYUN::DTS::MigrationJob2` + `ALIYUN::DTS::Instance` 替代）。规格、计费、任务来源与部署形态条件见[创建 DTS 实例](knowledge://clouds/aliyun/products/dts/dts-provision-instance.md)。
- 查询已有迁移作业：使用只读数据源 `DATASOURCE::DTS::MigrationJob`，按迁移实例 ID `DtsInstanceId` 读取作业属性，适合在 `Outputs` 暴露作业信息或供后续取值；它不创建、不修改云端资源，也不能替代实例资源。接线与可用输出见[查询迁移作业](knowledge://clouds/aliyun/products/dts/dts-query-migration-job.md)。
- 为订阅实例接入下游消费：使用 `ALIYUN::DTS::ConsumerGroup`，在运行状态正常的订阅实例上创建消费组并配置名称、账号与密码；该资源不创建订阅实例。实例前提、输入约束与消费运行边界见[管理订阅消费组](knowledge://clouds/aliyun/products/dts/dts-manage-consumer-group.md)。

## 同栈创建还是复用已有资源

- 同栈创建：先在模板内创建 `ALIYUN::DTS::Instance`，下游数据源或消费组需要实例 ID 时用 `Fn::GetAtt` 取该实例的输出属性 `InstanceId`；引用会建立隐式依赖，实例先创建，后续资源再查询或挂载。
- 复用栈外实例：实例 ID 由已声明参数经 `Ref` 传入 `DtsInstanceId` 或 `SubscriptionInstanceId`，此时无栈内创建依赖，实例存在性与运行状态由调用方确认。
- 复用已有 DTS 任务：在 `ALIYUN::DTS::Instance` 上填写输入属性 `JobId`；这与该资源创建后返回的输出属性 `JobId`（新建任务 ID）含义不同，不能混用。
- ID 语义：实例 ID 与任务 ID 不同。跨资源挂载数据源或消费组时传实例 ID，不要把任务 `JobId` 当作实例 ID 传入。

## 取值与证据边界

- 本文与专题中的枚举、范围和输出清单以官方资源定义为准；摘录只给出部分取值时按常见示例对待，不当作完整枚举或校验白名单。
- 任务必需但本文未确认的字段，先查对应资源的官方定义；仍无法确认时保持未确认状态，不凭 API/SDK 参数推断 ROS 属性层级或名称。

## 延伸阅读

- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板结构、条件部署、常用函数与 Outputs 规范
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty` 等参数元数据
- [产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)

## 官方资料

- [DTS 产品概述](https://help.aliyun.com/zh/dts/product-overview/what-is-dts)
- [`ALIYUN::DTS::Instance` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-instance)
- [`ALIYUN::DTS::ConsumerGroup` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-consumergroup)
- [`DATASOURCE::DTS::MigrationJob` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-migrationjob)
