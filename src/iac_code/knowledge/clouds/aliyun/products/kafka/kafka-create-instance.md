# 创建与选型 Kafka 实例

`ALIYUN::KAFKA::Instance` 创建即计费，删除栈会释放实例。已有实例先[查询配置](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)并[核对复用条件](knowledge://clouds/aliyun/products/kafka/kafka-reuse-instance.md)。需要新建时按[实例选型与引用](knowledge://clouds/aliyun/products/kafka/kafka.md)配置，沿用旧配置时先[核对快照](knowledge://clouds/aliyun/products/kafka/kafka-config-migration.md)。

## 创建前核对

`DeployType` 是唯一无条件必填的顶层属性。流量与分区各至少填一项。需要创建后立即部署时，配置[部署模式与交换机](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)。

“不允许更新”指栈更新时不能原地修改，须创建前规划。约束依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)，未覆盖的限制再查询目标地域的资源定义。

- 系列：`SpecType`（允许更新）常见取值 `normal` 标准版高写、`professional` 专业版高写、`professionalForHighRead` 专业版高读；schema 另含 `basic`（仅 Serverless 基础版），完整语义以[官方实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)为准。
- 付费：`PayType` 不允许更新；官方属性表列 `Hour`/`Month`，schema 另含 `PrePaid`/`PostPaid`/`Serverless`，按枚举原文填写，不自行换算计费口径。
- 网络：`DeployType`（integer）是唯一无条件必填且不允许更新；`DeployType=4` 时必填 `EipMax`（1~160，允许更新）。根据 ROS [GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype) 中 `DeployType` 的说明，Confluent 只填 `5`，购买后再按组件调整公网访问。
- 公网形态变更：`DeployType` 在栈更新中不允许修改；[升降配管理](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/user-guide/lifting-and-distribution-management)页另列升配支持将 VPC 实例变更为公网/VPC 实例（前提「服务中」），适用系列与入口以控制台为准；该变更不回写 ROS 模板，也不改变栈内不可修改的结论。
- 流量：`IoMax`/`IoMaxSpec` 均允许更新，至少填一项；同填以 `IoMaxSpec` 为准，推荐只填 `IoMaxSpec`。常见示例规格值如 `alikafka.hw.2xlarge`（官方资源文档示例取值，不是完整枚举），完整规格查[官方实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)。
- 磁盘：`DiskType` 为字符串 `"0"`（高效云盘）/`"1"`（SSD），不是整数，不允许更新；`DiskSize` 允许更新，取值 500~96000 GB；创建后容量吃紧或介质不符的分流见[排查 Kafka 实例磁盘容量不足与介质不符](knowledge://clouds/aliyun/products/kafka/kafka-disk-troubleshooting.md)。磁盘与流量/分区规格的组合对照[官方实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)。
- 分区：`PartitionNum` 与 `TopicQuota` 均允许更新，二选一；`TopicQuota` 取值 50~79，属不推荐的旧售卖字段，新建模板改用 `PartitionNum`。双填等价校验、上限联动与失败处理见[分区与 Topic 规格选择](knowledge://clouds/aliyun/products/kafka/kafka-partition-topic-quota.md)。
- Serverless（V3）创建时必传 `ServerlessConfig`，预留发送、消费容量均为必填整数，ROS 下限分别为 60、20。两项均允许通过 ROS 更新，实际可用规格仍受实例版本等限制，见[调整 Serverless 实例预留容量](knowledge://clouds/aliyun/products/kafka/kafka-serverless-capacity.md)。

## 按需启用的可选能力

仅在业务需要时写入，不必主动补齐默认值：

- `DeletionForce`（允许更新）：默认 false；true 表示删除实例前先删除该实例下所有 Topic 与消费组，属破坏性操作，需要连数据一起清理时才显式开启。
- `OpenConnector`（Boolean，可选，不允许更新）：明确需要 Connector 时写 `OpenConnector: true`，否则保持默认 `false`。漏开时先查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)与[Connector 概述](https://help.aliyun.com/zh/apsaramq-for-kafka/old-version-connector-overview)确认是否支持补开及操作入口。
- `Tags`：最多 20 项；`Key` 必填（1~128 字符），`Value` 可选（0~128 字符）；均不能以 `aliyun`、`acs:` 开头，不能包含 `http://` 或 `https://`。

## 依赖、输出与引用边界

- 启用 `DeployOption` 时依赖 VPC、交换机等网络资源先可用，系列差异见[部署专题](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)。
- 输出经 `Fn::GetAtt` 获取，属性名逐字取自所属资源的输出列表：`OrderId`（订单 ID）仅在实例资源输出中，数据源侧没有；摘要未给出本资源 `Ref` 的返回值，不能假定 `Ref` 返回订单 ID。`Arn` 仅见 GetResourceType 摘要、官方返回值表未列，依赖前以 ROS/GetResourceType 确认。完整输出列表与两类资源命名差异见[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。
- 创建入参与数据源输出是两套命名：创建用 `PayType`/`TopicQuota`，数据源输出为 `PaymentType`/`TopicNumLimit`；不要把数据源输出名写进创建属性，也不要把创建入参写进数据源 `Properties`。
- 外部输入、参数命名、`Default`/`Required`、`AllowedValues`、固定取值与类型规则见[外部输入专题](knowledge://clouds/aliyun/products/kafka/kafka-external-input-binding.md)；资源声明、启用条件与 `Fn::GetAtt` 引用须使用同一逻辑 ID，逻辑 ID 或参数名调整后同步全部下游引用。

## 属性层级与更新限制

- `VSwitchId`、`VSwitchIds`、`VpcId`、`ZoneId` 属于 `DeployOption`，不可写在实例顶层。
- 不允许更新的属性（`DeployType`、`DiskType`、`PayType`、`OpenConnector`、`DeployOption` 整体）无法原地修改，创建前规划到位；其中 `OpenConnector` 漏开不能靠栈内更新补开，见上方「按需启用的可选能力」。
- 示例规格值与部分列出的枚举不能当作完整校验白名单；未覆盖的约束查官方资源文档或 ROS/GetResourceType。
- 分区双填的等价校验与流量同填的优先级规则不同，不要把「以推荐字段为准」套到分区上，详见[分区与 Topic 规格选择](knowledge://clouds/aliyun/products/kafka/kafka-partition-topic-quota.md)。
