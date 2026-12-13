# 云数据库 MongoDB 版

云数据库 MongoDB 版（ApsaraDB for MongoDB）是阿里云基于飞天分布式系统和高可靠存储引擎研发的文档数据库，完全兼容 MongoDB 协议，面向非结构化与半结构化数据，提供多节点高可用架构、弹性扩容、备份恢复与容灾能力，常见于移动应用、物联网、游戏和社交场景（[什么是云数据库MongoDB版](https://help.aliyun.com/zh/mongodb/product-overview/what-is-apsaradb-for-mongodb)、[产品文档](https://help.aliyun.com/zh/mongodb/)）。在 ROS 原生模板中，本产品有两类用法：新建实例 `ALIYUN::MONGODB::Instance`，以及只读查询已有实例 `DATASOURCE::MONGODB::Instance`。

## 先决定复用还是新建

- 实例已由其他栈、控制台或历史交付管理，模板只需要它的网络、规格或备份信息：只声明 `DATASOURCE::MONGODB::Instance`，用 `InstanceId` 定位实例，不创建也不修改云资源。判断目标与输出取法见 [复用已有实例：查询与输出引用](knowledge://clouds/aliyun/products/mongodb/reuse-existing-instance.md)。
- 需要随栈交付一套新环境：用 `ALIYUN::MONGODB::Instance` 创建，再按需接一个查询资源读取网络与详情。形态、规格、版本、存储与付费方式的选择见 [新建实例：形态、规格与存储](knowledge://clouds/aliyun/products/mongodb/create-instance.md)。
- 要从备份集或时间点复制一套实例：走克隆与恢复的条件必填字段组，见 [克隆与恢复实例](knowledge://clouds/aliyun/products/mongodb/clone-and-restore.md)。
- 两类用法可以组合：创建资源的 `Fn::GetAtt` 输出 `DBInstanceId` 传给查询资源的 `Properties.InstanceId`，引用本身形成隐式依赖，无需额外 `DependsOn`。
- 实例要落在指定网络、可用区，或需要控制访问来源与加密时，先读 [网络接入与访问控制](knowledge://clouds/aliyun/products/mongodb/network-and-access.md)，再决定创建资源的属性。
- 付费方式在按量付费（默认）与包年包月之间选择，包年包月需配套时长与续费设置；时长取值与续费边界见 [新建实例](knowledge://clouds/aliyun/products/mongodb/create-instance.md)。

## 影响设计的关键约束

- 创建实例必须给出 `DBInstanceClass` 与 `DBInstanceStorage`，存储空间有范围与步长限制，规格与存储的取值边界见 [新建实例](knowledge://clouds/aliyun/products/mongodb/create-instance.md)（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mongodb-instance#concept-48464-zh)）。
- 需要网络、可用区或实例详情时，必须补一个 `DATASOURCE::MONGODB::Instance`：创建资源的输出列表里没有这些属性。
- 创建资源与查询资源的字段名并不一一对应，存储、TDE、计费、白名单和实例 ID 都有差异，跨资源取属性前对照 [复用已有实例](knowledge://clouds/aliyun/products/mongodb/reuse-existing-instance.md) 的命名边界。
- 这里覆盖的创建用法以副本集形态为准；分片集群（mongos/shard）的字段与查询语义先核对官方资源定义，不据字段名推断。

## 约束核对顺序

本页与专题给出的是离线官方摘要结论。摘要截断或未覆盖的字段（嵌套子字段、`Ref` 返回值、版本差异等）按固定顺序核实：先查本页与相关专题，再调用 `ROS/GetResourceType` 获取目标资源的官方 schema，仍不足时查对应官方文档页。无法确认时如实说明缺失与查询入口，不写入未经核实的取值，也不在正文推断缺失细节。

相关入口：[产品知识导航](knowledge://clouds/aliyun/products/index.md) · [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md) · [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
