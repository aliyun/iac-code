# 消息队列Kafka版（ApsaraMQ for Kafka）

消息队列Kafka版是阿里云托管的 Apache Kafka 消息队列服务，用于消息收发、日志收集、流式数据管道与异步解耦。模板设计按决策先后：先区分只读查询、复用核对、配置迁移与随栈新建；确认新建后，再依次落定系列与付费、网络与公网、流量/磁盘/分区、是否创建即部署。

## 资源选择

- [ALIYUN::KAFKA::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048) 随栈新建计费实例。删除栈释放实例，`DeletionForce` 控制是否先删除 Topic 和消费组。需要 Connector 时创建即设 `OpenConnector: true`，未声明时保持默认。
- [DATASOURCE::KAFKA::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance) 按 `InstanceId`（String，必填，可更新）只读查询单个实例。`RefreshOptions` 默认 `Never`，栈更新不刷新。改 ID 后仍用 `Never` 时须核实输出是否切换。
- 网络位置（`VpcId`、`VSwitchId`、`ZoneId`）、`AllConfig` 和磁盘配置（`DiskSize`、`DiskType`）仅由数据源返回。迁移前逐项核对键名、层级与格式。
- 磁盘容量不足时只更新 `DiskSize`。`DiskType` 不允许更新，换介质须另行核实方案。
- 按 ROS 定义核对属性层级与更新限制。网络字段写在 `DeployOption` 内。

## 实例选型

| 步骤 | 条件与结论 | 配置说明 |
| --- | --- | --- |
| 1 实例归属 | 只读查询用数据源，随栈创建、配置或释放用实例资源。现有实例存在不可解决的硬冲突、配额不足且无法升配，或提前到期且无法续费时评估新建。缺少信息时先核实 | [查询](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md) · [复用](knowledge://clouds/aliyun/products/kafka/kafka-reuse-instance.md) · [新建](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md) · [迁移配置](knowledge://clouds/aliyun/products/kafka/kafka-config-migration.md) |
| 2 系列与付费 | 先定 `SpecType`，再定 `PayType`；V3（Serverless）必传 `ServerlessConfig` 并规划预留容量；Confluent 限制查官方资源定义 | [创建专题](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)；V3 预留容量：[Serverless 专题](knowledge://clouds/aliyun/products/kafka/kafka-serverless-capacity.md) |
| 3 网络与公网 | Confluent 只选 `DeployType=5`。其他系列仅内网选 `5`，需要公网选 `4` 并填 `EipMax` | [创建专题](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md) |
| 4 流量、磁盘与分区 | 流量与分区各至少填一项，推荐 `IoMaxSpec` 与 `PartitionNum`，磁盘按 `DiskType`/`DiskSize`；双填、旧字段与上限另读专题 | [创建专题](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)；双填/旧字段/上限：[分区规格专题](knowledge://clouds/aliyun/products/kafka/kafka-partition-topic-quota.md)；磁盘容量/介质：[磁盘排查专题](knowledge://clouds/aliyun/products/kafka/kafka-disk-troubleshooting.md)；完整规格：[官方实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions) |
| 5 创建即部署 | 不立即部署不填 `DeployOption`；创建即部署必填部署模式与交换机配置 | [部署专题](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md) |

## 模板引用与输出

- `Resources` 的 `Type` 须保留官方大小写，逻辑 ID 按调用方指定值填写。
- 同栈新建并查询时使用两个独立逻辑 ID。数据源通过 `Fn::GetAtt` 引用实例 ID 建立依赖。保留调用方指定的逻辑 ID 和输出名，仅在明确要求时添加 `Description` 等输出元数据。
- 当前官方顶层无条件必填仅 `DeployType`；条件必填仅三处：`DeployType=4` 的 `EipMax`、V3 系列的 `ServerlessConfig`、启用 `DeployOption` 时的部署模式与交换机；流量与分区各有一组「至少填一项」。不能把数据源输出名当创建入参，两类资源的输出命名差异见[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。
- 外部输入经 `Ref` 绑定无默认值参数；命名、`Required`、`AllowedValues`、固定取值与类型映射见[外部输入专题](knowledge://clouds/aliyun/products/kafka/kafka-external-input-binding.md)。
- 输出属性名逐字对照所属资源返回值表：订单 ID 用实例资源 `Fn::GetAtt` 取 `OrderId`，实例 ID 取 `InstanceId`（[官方返回值表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)），不用 `Ref` 引用资源自身替代订单 ID；数据源输出用其自身输出名（如 `VpcId`），同样经 `Fn::GetAtt` 读取，不用 `Ref` 数据源或输入参数值替代属性值。接入点与网络位置输出的命名差异及取值边界见[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。
