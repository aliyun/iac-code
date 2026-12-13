# 消息队列Kafka版（ApsaraMQ for Kafka）

消息队列Kafka版是阿里云托管的 Apache Kafka 消息队列服务，用于消息收发、日志收集、流式数据管道与异步解耦等场景。在 ROS 原生模板中按“是否新建实例”选择资源：

- `ALIYUN::KAFKA::Instance`：创建并管理实例，属计费资源，生命周期由 ROS 管理，删除栈会释放实例，删除行为受 `DeletionForce` 控制。
- `DATASOURCE::KAFKA::Instance`：按 `InstanceId` 只读查询单个已有实例的配置、接入点与网络信息，不创建、不修改实例。

## 核心选型

- 复用还是新建：实例已由其他栈、控制台或先前部署创建时，用数据源查询，`InstanceId` 由参数传入；随栈新建时用实例资源，数据源再引用其 `InstanceId`，形成“先创建、后查询”的依赖。两种接法见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。
- 网络形态：`DeployType` 必填且不允许更新，创建前确定。仅内网收发选 VPC 实例形态，避免公网流量成本；需要公网接入选公网和 VPC 形态，此时条件必填公网流量 `EipMax`。取值枚举与流量范围见创建专题。
- 版本与付费：`SpecType` 区分标准版（高写）、专业版（高写/高读）；`PayType` 决定付费方式，不允许更新；V3 系列（Serverless）实例须另填预留收发流量设置 `ServerlessConfig`。
- 容量与磁盘：优先使用推荐字段 `IoMaxSpec`（流量规格）与 `PartitionNum`（分区数），`IoMax`、`TopicQuota` 为官方不推荐的旧字段，与推荐字段的组合约束见创建专题；`DiskType` 区分高效云盘与 SSD（字符串枚举，不允许更新），容量由 `DiskSize` 设定。
- 增量变更：以用户提供的原始模板为基线，仅按官方“允许更新”字段修改用户明确请求的配置；其余属性及未涉及的资源、参数、输出、条件与引用原样保留。不可更新字段、字段归属、引用影响与差异复核见[迁移 Kafka 实例配置并保护既有资源](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md)。

以上字段的取值、范围与条件必填规则见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)。

## 资源与专题

| ROS 类型 | 用途 | 必填输入 | 操作专题 | 官方文档 |
| --- | --- | --- | --- | --- |
| `ALIYUN::KAFKA::Instance` | 创建并管理实例 | `DeployType` | [创建与选型](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)、[部署网络与初始配置](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)、[配置迁移与资源保护](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md) | [资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048) |
| `DATASOURCE::KAFKA::Instance` | 只读查询单个已有实例 | `InstanceId` | [查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md) | [资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance) |

## 关键操作判断

- 创建后立即部署：通过 `DeployOption` 表达，部署模式与交换机配置必填，引用的 VPC、交换机须先可用；实例系列差异与初始配置见[部署实例网络与初始配置](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)。
- 网络位置信息必须经数据源取：`VpcId`、`VSwitchId`、`ZoneId` 只在数据源输出中，实例资源没有这些输出；即使实例刚由本栈创建，把网络信息传给其他资源前也要先经数据源取值。
- 栈更新后数据源不必然同步新配置：`RefreshOptions` 可选且允许更新，未写时默认 `Never`，更新堆栈时从不刷新数据源；下游或输出需要读取更新后的实例信息时，显式设为 `Always`。取值语义与陈旧输出排查见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)，随栈调整实例配置的最小变更规则见[迁移 Kafka 实例配置并保护既有资源](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md)。
- 输出拼写随资源类型不同（如接入点 `Endpoint` 与 `EndPoint`），`Fn::GetAtt` 属性名须与所属资源的输出列表逐字一致，对照表与完整输出列表见[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。

## 资料查询与核对

先读本页与对应专题，已覆盖且无疑问的约束直接采用，避免重复查询。未覆盖或标注截断字段的官方查询入口、字段归属边界与已知资料缺口，见[Kafka ROS schema 与字段边界核对](knowledge://clouds/aliyun/products/kafka/schema-verification.md)。ROS 属性语义与层级以官方资源文档为准，不凭字段名或 Kafka OpenAPI/SDK 参数推断。
