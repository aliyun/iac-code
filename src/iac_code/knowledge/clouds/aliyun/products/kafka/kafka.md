# 消息队列Kafka版（ApsaraMQ for Kafka）

消息队列Kafka版是阿里云托管的 Apache Kafka 消息队列服务，用于消息收发、日志收集、流式数据管道与异步解耦。ROS 原生模板按“是否新建实例”选择资源。

## 资源选择

- `ALIYUN::KAFKA::Instance`：随栈创建并管理计费实例，必填 `DeployType`；删除栈会释放实例，`DeletionForce` 控制删除前是否清理 Topic 与消费组。创建选型见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)，网络部署见[部署实例网络与初始配置](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)，增量变更见[迁移 Kafka 实例配置并保护既有资源](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md)；[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)。
- `DATASOURCE::KAFKA::Instance`：只读查询单个已有实例的配置、接入点与网络信息，不创建、不修改、不接管生命周期。输入仅 `InstanceId`（string，必填，允许更新）与 `RefreshOptions`（可选）；`VpcId`、`DiskSize`、`IoMaxSpec` 等均为官方 `Fn::GetAtt` 返回值，可直接取用。复用栈外实例时 `InstanceId` 用 `Ref` 绑定已声明参数；同栈创建后查询用 `Fn::GetAtt` 取实例资源的 `InstanceId`，形成“先创建、后查询”依赖；输出用 `Fn::GetAtt` 取数据源返回字段。完整输出对照与刷新排查按需见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)；[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)。

## 常用判断

- 创建前规划：`DeployType`、`DiskType`、`PayType` 等不可更新；仅内网收发选 VPC，公网另配 `EipMax`；`SpecType` 影响能力与费用；V3 系列须填 `ServerlessConfig`。流量/分区优先 `IoMaxSpec`/`PartitionNum`，`DiskSize` 可更新；组合约束见创建专题。
- 栈更新后数据源输出仍旧值：未写 `RefreshOptions` 默认 `Never`，栈更新不重新查询，旧值属预期而非实例故障；需随更新读最新配置显式 `Always`（始终刷新）。完整排查顺序见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。
- 增量变更：以用户原始模板为基线，只改官方“允许更新”且明确请求的配置，保留其余资源、参数、输出、条件与引用；范围与差异复核见迁移专题。
- 输出归属：`VpcId`/`VSwitchId`/`ZoneId` 仅数据源输出；实例输入表与数据源输出表不能互搬，`Fn::GetAtt` 须逐字匹配所属资源输出（如 `Endpoint`/`EndPoint`）。对照见查询专题。
- 创建后立即部署：`DeployOption` 须填部署模式与交换机，引用的 VPC、交换机须先可用；系列差异与初始配置见部署专题。

## 查阅顺序

只读查询的必填输入、`Ref`/`Fn::GetAtt` 绑定、上文已列返回值与默认刷新结论按本页即可交付；参数与输出只写明确请求的键，未请求的 `Description` 等元数据不补。逐项陈旧输出排查或接入点拼写对照才读查询专题；已覆盖事实不为复核重复开专题或在线核验。未覆盖、标注截断或需新字段精确 schema 时，按[Kafka ROS schema 与字段边界核对](knowledge://clouds/aliyun/products/kafka/schema-verification.md)查官方定义。属性语义与层级以 ROS 资源文档为准，不凭字段名或 Kafka OpenAPI/SDK 参数推断。
