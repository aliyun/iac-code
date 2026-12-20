# 消息队列Kafka版（ApsaraMQ for Kafka）

消息队列Kafka版是阿里云托管的 Apache Kafka 消息队列服务，用于消息收发、日志收集、流式数据管道与异步解耦。ROS 模板先区分“创建并管理实例与消费组”与“只读查询已有实例或 Topic”，再按操作目标选择资源；不要把查询入口当作配置写入入口。

## 资源选择

- `ALIYUN::KAFKA::Instance`：随栈创建并管理计费实例，适合需要 ROS 接管实例生命周期的场景；必填 `DeployType`，删除栈会释放实例，`DeletionForce` 只控制删除前是否清理 Topic 与消费组。创建选型见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)，网络部署见[部署实例网络与初始配置](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)，增量变更见[迁移 Kafka 实例配置并保护既有资源](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md)；[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)。
- `ALIYUN::KAFKA::ConsumerGroup`：在已确定的 Kafka 实例下随栈创建消费组，把一组消费客户端归入同一个消费组，适合需要由 ROS 创建并纳管消费组的场景；它不是只读查询入口。`InstanceId` 与 `ConsumerId` 必填：复用已有实例时绑定既有实例 ID，同栈创建实例时用 `Fn::GetAtt` 读取实例 `InstanceId` 输出，形成“先实例、后消费组”依赖。`ConsumerId` 创建后不能修改，组名创建前定稿；输出经 `Fn::GetAtt` 读取本资源返回的 `ConsumerId`（Group ID）或 `Arn`。跨实例迁移或担心更新、删除动到既有组时，先按[跨实例迁移 Kafka 消费组并保护既有组](knowledge://clouds/aliyun/products/kafka/kafka-migrate-consumer-group.md)分流，不要把直接改 `InstanceId` 当作原地迁移；源组与目标组分别声明，旧组在更新/删除后的行为先核对。填写标签时先分流核对：`Tags` 可选且允许更新，但 `Key`、`Value` 均不允许更新，不能据此承诺键值原地修改；条件与更新边界见[管理 Kafka 消费组标签与变更边界](knowledge://clouds/aliyun/products/kafka/kafka-manage-consumer-group-tags.md)；[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-consumergroup)。
- `DATASOURCE::KAFKA::Instance`：只读查询单个已有实例的配置、接入点与网络信息，不创建、不修改、不接管生命周期。复用栈外实例时用参数绑定 `InstanceId`；同栈创建后查询用实例资源输出建立依赖，输出取数据源返回字段。定位、输出对照与刷新排查见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)；[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)。
- `DATASOURCE::KAFKA::Topics`：只读查询指定实例中指定 Topic 的信息列表，用于调整消费并行度前核对分区数与存储引擎；官方要求 `InstanceId` 与 `Topic` 同时作为必填且允许更新的定位输入，`PartitionNum`、`LocalTopic` 等属于返回信息，该类型不是创建 Topic、修改分区或写入云端配置的入口。必填组合、返回字段归属与刷新条件见[核对已有 Topic 分区与存储引擎](knowledge://clouds/aliyun/products/kafka/kafka-query-topics.md)；跨实例迁移核对见[迁移 Topic 查询基线与切换前核对](knowledge://clouds/aliyun/products/kafka/kafka-migrate-topic-query.md)；[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-topics)。
- 字段归属与官方 schema 核对入口见[Kafka ROS schema 与字段边界核对](knowledge://clouds/aliyun/products/kafka/schema-verification.md)。

## 常用判断

- 创建前规划：部署形态、磁盘类型、付费方式等不可原地更新的字段创建前定稿；流量、分区、磁盘与版本规格的组合及费用影响见创建专题。`DeployOption` 需要部署模式与交换机，并依赖 VPC、交换机先可用，系列差异见部署专题。
- 复用与查询：只要读取已有实例或 Topic，就选对应 `DATASOURCE` 类型，不重复创建计费资源；同栈创建后查询时用 `Fn::GetAtt` 引用上游资源输出，形成“先创建、后查询”依赖。输出用 `Fn::GetAtt` 读取所属资源实际返回属性，不把输入参数当返回值，也不把列表成员写成一级输出。
- 数据源刷新：`RefreshOptions`（可选）未写默认 `Never`，栈更新不重新查询；仅当下游确需随栈更新读取最新信息才显式 `Always`，使栈更新时重新查询。刷新只改变重新读取行为，不证明云端配置已经变更；陈旧输出按对应查询专题区分绑定、字段层级与刷新条件。
- Topic 查询分流：核对已有 Topic 的分区数、存储引擎或状态用 `DATASOURCE::KAFKA::Topics`，输出读取其 `Topics` 列表；创建 Topic、修改分区或调整日志清理策略须另走官方支持的变更方式，不能用查询资源替代。跨实例迁移比较源与目标时，保留源只读绑定、目标单独绑定，切换前核对分区数、存储引擎与服务状态；更新查询定位或刷新不等于迁移 Topic 配置，见[迁移 Topic 查询基线与切换前核对](knowledge://clouds/aliyun/products/kafka/kafka-migrate-topic-query.md)。
- 增量变更：以用户原始模板为基线，只修改官方标记允许更新且明确请求的字段，保留其余资源、参数、输出、条件与引用；接口名和引用目标未请求不得重命名或替换。
- 参数映射：调用方明确给出的参数名优先并直接绑定对应 Kafka 属性；类型按官方 schema 映射。创建属性、只读查询输入与返回字段不能互相顶替，部署必填用省略 `Default` 表达，不自动补无关元数据。

## 查阅顺序

1. 资源选择、核心约束与操作分流按本页执行。
2. 需要具体字段约束、输出拼写、刷新排查、创建组合、消费组标签、消费组跨实例迁移或增量变更边界时，读对应专题，避免把多个专题的字段表互相搬用。
3. 未覆盖、标注截断、来源冲突或需要精确 schema 时，按 schema 核对专题查官方定义；不要凭字段名或 Kafka OpenAPI/SDK 参数推断取值、必填性或层级。
