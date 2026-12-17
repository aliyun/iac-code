# 创建与选型 Kafka 实例

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：需要随栈新建实例、由 ROS 管理其生命周期时声明 `ALIYUN::KAFKA::Instance`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)）。创建即产生费用，删除栈会释放实例；只是读取已有实例的配置或接入点时不要重复创建计费资源，改用数据源，见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)，复用判定见[复用 Kafka 实例还是转新建](knowledge://clouds/aliyun/products/kafka/kafka-reuse-instance.md)，从既有实例迁入配置的快照核对见[迁移既有实例配置到新建栈管实例](knowledge://clouds/aliyun/products/kafka/kafka-config-migration.md)。类型与引用规则见[产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)「关键操作判断」，参数键名与固定取值见[外部输入专题](knowledge://clouds/aliyun/products/kafka/kafka-external-input-binding.md)。

## 选型查阅路径（按决策先后）

每一步先确认条件，再进入下一步：

| 步骤 | 判定条件与结论 | 唯一查阅位置 |
| --- | --- | --- |
| 1 是否复用已有实例 | 实例已存在且应用不要求栈管理生命周期→`DATASOURCE::KAFKA::Instance`；需随栈新建/配置或删栈释放→`ALIYUN::KAFKA::Instance` | 查询：[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)；复用判定：[复用专题](knowledge://clouds/aliyun/products/kafka/kafka-reuse-instance.md)；需新建时本页继续 |
| 2 系列与付费形态 | 先定 `SpecType`，再定 `PayType`；V3（Serverless）必传 `ServerlessConfig` | 本页下方；V3 预留容量：[Serverless 专题](knowledge://clouds/aliyun/products/kafka/kafka-serverless-capacity.md)；Confluent 限制：[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048) |
| 3 是否开启 Connector | 需求已明确要使用 Connector→创建时显式 `OpenConnector: true`（默认 `false`，不允许更新）；未声明→保持默认，不擅自开启 | 本页「按需启用的可选能力」 |
| 4 网络形态与是否需公网 | 仅内网收发选 `DeployType=5`；需公网选 `4` 并填 `EipMax` | 本页下方；部署网络层级：[部署专题](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md) |
| 5 流量、磁盘与分区规格 | 流量与分区各至少填一项，推荐 `IoMaxSpec`/`PartitionNum`，磁盘按 `DiskType`/`DiskSize` | 本页下方；仅双填、改用 `TopicQuota` 或核对上限时：[分区规格专题](knowledge://clouds/aliyun/products/kafka/kafka-partition-topic-quota.md) |
| 6 是否创建即部署 | 不立即部署不填 `DeployOption`；创建即部署必填部署模式与交换机配置 | [部署专题](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md) |

## 关键约束（创建前规划）

“不允许更新”指栈更新时不能原地修改，须创建前规划。官方顶层属性表仅 `DeployType` 无条件必填，其余为条件必填或可选；约束依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)，资料截断项（如 Confluent 创建限制）仍查官方资源页。

- 系列：`SpecType`（允许更新）常见取值 `normal` 标准版高写、`professional` 专业版高写、`professionalForHighRead` 专业版高读；schema 另含 `basic`（含义未给出），完整语义以[官方实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)为准。
- 付费：`PayType` 不允许更新；官方属性表列 `Hour`/`Month`，schema 另含 `PrePaid`/`PostPaid`/`Serverless`，按枚举原文填写，不自行换算计费口径。
- 网络：`DeployType`（integer）是唯一无条件必填且不允许更新；`DeployType=4` 时必填 `EipMax`（1~160，允许更新）。Confluent 系列存在额外创建限制，资料截断，创建前查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)，不凭记忆补全。
- 公网形态变更：`DeployType` 在栈更新中不允许修改；[升降配管理](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/user-guide/lifting-and-distribution-management)页另列升配支持将 VPC 实例变更为公网/VPC 实例（前提「服务中」），适用系列与入口以控制台为准；该变更不回写 ROS 模板，也不改变栈内不可修改的结论。
- 流量：`IoMax`/`IoMaxSpec` 均允许更新，至少填一项；同填以 `IoMaxSpec` 为准，推荐只填 `IoMaxSpec`。常见示例规格值如 `alikafka.hw.2xlarge`（官方资源文档示例取值，不是完整枚举），完整规格查[官方实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)。
- 磁盘：`DiskType` 为字符串 `"0"`（高效云盘）/`"1"`（SSD），不是整数，不允许更新；`DiskSize` 允许更新，取值 500~96000 GB；创建后容量吃紧或介质不符的分流见[排查 Kafka 实例磁盘容量不足与介质不符](knowledge://clouds/aliyun/products/kafka/kafka-disk-troubleshooting.md)。磁盘与流量/分区规格的组合对照[官方实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)。
- 分区：`PartitionNum` 与 `TopicQuota` 均允许更新，二选一；`TopicQuota` 取值 50~79，属不推荐的旧售卖字段，新建模板改用 `PartitionNum`。双填等价校验、上限联动与失败处理见[分区与Topic规格选择](knowledge://clouds/aliyun/products/kafka/kafka-partition-topic-quota.md)。
- Serverless（V3）：创建必传 `ServerlessConfig`；两个预留容量成员必填、整数且最低值为发送 60、消费 20，均不允许经 ROS 栈更新原地修改。峰谷调整、更新冲突采信规则与替换风险见[调整 Serverless 实例预留容量](knowledge://clouds/aliyun/products/kafka/kafka-serverless-capacity.md)，无需重建实例。

## 按需启用的可选能力

仅在业务需要时写入，不必主动补齐默认值：

- `DeletionForce`（允许更新）：默认 false；true 表示删除实例前先删除该实例下所有 Topic 与消费组，属破坏性操作，需要连数据一起清理时才显式开启。
- `OpenConnector`（Boolean，可选，不允许更新）：官方取值 `true` 为开启、`false` 为关闭且是默认值（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)）。需求已明确要使用 Connector 时，在创建属性中显式写 `OpenConnector: true`，不能依赖默认；需求未声明时保持默认 `false`，不要为「以后可能用到」擅自开启。漏填 `true` 后，不能把栈内原地更新当作补开路径；实例创建后能否补开、经什么入口变更，本页未核实，先核对[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)与[Connector概述](https://help.aliyun.com/zh/apsaramq-for-kafka/old-version-connector-overview)再决定变更方式。本条只判断开关落值，不扩展 Connector 能力或开启后的云端结果。
- `Tags`：最多 20 项；`Key` 必填（1~128 字符），`Value` 可选（0~128 字符）；均不能以 `aliyun`、`acs:` 开头，不能包含 `http://` 或 `https://`。

## 依赖、输出与引用边界

- 启用 `DeployOption` 时依赖 VPC、交换机等网络资源先可用，系列差异见[部署专题](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)。
- 输出经 `Fn::GetAtt` 获取，属性名逐字取自所属资源的输出列表：`OrderId`（订单 ID）仅在实例资源输出中，数据源侧没有；摘要未给出本资源 `Ref` 的返回值，不能假定 `Ref` 返回订单 ID。`Arn` 仅见 GetResourceType 摘要、官方返回值表未列，依赖前以 ROS/GetResourceType 确认。完整输出列表与两类资源命名差异见[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。
- 创建入参与数据源输出是两套命名：创建用 `PayType`/`TopicQuota`，数据源输出为 `PaymentType`/`TopicNumLimit`；不要把数据源输出名写进创建属性，也不要把创建入参写进数据源 `Properties`。
- 外部输入、参数命名、`Default`/`Required`、`AllowedValues`、固定取值与类型规则见[外部输入专题](knowledge://clouds/aliyun/products/kafka/kafka-external-input-binding.md)；资源声明、启用条件与 `Fn::GetAtt` 引用须使用同一逻辑 ID，逻辑 ID 或参数名调整后同步全部下游引用。

## 易错边界

- 层级陷阱：官方顶层属性表把 `DiskSize`/`DiskType`/`IoMaxSpec`/`PartitionNum`/`PayType`/`SpecType` 均标可选，未触发条件的 `EipMax`/`ServerlessConfig`/`DeployOption` 也不必填，顶层无条件必填仅 `DeployType`；官方顶层属性表没有 `VSwitchId`、`VpcId`、`ZoneId` 行，`VSwitchId`/`VSwitchIds` 是 `DeployOption` 子字段，`VpcId`/`ZoneId` 见于数据源输出与 `DeployOption` 子表。数据源输出同名字段不代表可作创建输入，写属性前先确认它属于哪一层、哪类资源。
- 不允许更新的属性（`DeployType`、`DiskType`、`PayType`、`OpenConnector`、`ServerlessConfig` 预留容量成员、`DeployOption` 整体）无法原地修改，创建前规划到位；其中 `OpenConnector` 漏开不能靠栈内更新补开，见上方「按需启用的可选能力」。“不允许更新”不代表调整预留容量必须重建实例，在线调整路径见[Serverless 专题](knowledge://clouds/aliyun/products/kafka/kafka-serverless-capacity.md)。
- 示例规格值与部分列出的枚举不能当作完整校验白名单；未覆盖的约束查官方资源文档或 ROS/GetResourceType。
- 分区双填的等价校验与流量同填的优先级规则不同，不要把「以推荐字段为准」套到分区上，详见[分区与Topic规格选择](knowledge://clouds/aliyun/products/kafka/kafka-partition-topic-quota.md)。
