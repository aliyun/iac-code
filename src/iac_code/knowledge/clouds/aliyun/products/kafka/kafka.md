# 消息队列Kafka版（ApsaraMQ for Kafka）

消息队列Kafka版是阿里云托管的 Apache Kafka 消息队列服务，用于消息收发、日志收集、流式数据管道与异步解耦（[官方产品文档](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/)）。ROS 模板先区分“创建并管理实例与消费组”与“只读查询已有实例或 Topic”。

## 资源选择

- `ALIYUN::KAFKA::Instance`：随栈创建并管理计费实例；`DeployType` 必填，不可原地更新的部署形态、磁盘类型、付费方式创建前定稿，删除栈会释放实例。见[创建实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)、[部署网络](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)、[实例迁移](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md)、[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)。
- `ALIYUN::KAFKA::ConsumerGroup`：在已确定的 Kafka 实例下随栈创建消费组；`InstanceId` 必填并绑定同栈 `ALIYUN::KAFKA::Instance` 返回的实例 ID 或栈外已有实例 ID，组名 `ConsumerId` 必填，`Remark`、`Tags` 可选，输出读取返回属性 `ConsumerId`（Group ID）或 `Arn`。首次随栈创建或用业务前缀拼接组名时，先在[创建 Kafka 消费组前定稿组名](knowledge://clouds/aliyun/products/kafka/kafka-create-consumer-group-name.md)中核对字符集、长度、超长截取与最终名确认，不把输入全名当作云端最终组名。实例绑定、组名与备注不可原地更新；迁移与标签边界分别见[消费组迁移](knowledge://clouds/aliyun/products/kafka/kafka-migrate-consumer-group.md)、[消费组标签](knowledge://clouds/aliyun/products/kafka/kafka-manage-consumer-group-tags.md)，字段定义见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-consumergroup)。
- `DATASOURCE::KAFKA::Instance`：只读查询单个已有实例的配置、接入点与网络信息；`InstanceId` 定位实例，不创建、不修改。见[查询实例](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)、[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)。
- `DATASOURCE::KAFKA::Topics`：只读查询指定实例中指定 Topic 的信息列表；`InstanceId`、`Topic` 必填定位，不创建 Topic、不修改分区。见[查询 Topic](knowledge://clouds/aliyun/products/kafka/kafka-query-topics.md)、[跨实例核对](knowledge://clouds/aliyun/products/kafka/kafka-migrate-topic-query.md)、[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-topics)。
- 字段归属、schema 核对与错误分流见[schema 核对](knowledge://clouds/aliyun/products/kafka/schema-verification.md)。

## 常用判断

- 同栈创建后，下游用 `Fn::GetAtt` 引用上游输出；输出字段按所属资源官方返回表读取，不把输入参数当返回值。
- 数据源 `RefreshOptions` 可选，未写默认 `Never`；仅当下游确需随栈更新重新读取时写 `Always`，刷新不等于云端配置已变更。
- 增量变更以用户原始模板为基线，只改官方标记允许更新且明确请求的字段；逐项核对 `Ref`/`Fn::GetAtt` 的目标与属性名，未请求内容保留。

## 查找顺序

- 先按“资源选择”定位目标类型；常规创建且入口选型结论已够时，不读专题。
- 首次随栈创建消费组或用业务前缀拼接组名时，先读[创建 Kafka 消费组前定稿组名](knowledge://clouds/aliyun/products/kafka/kafka-create-consumer-group-name.md)逐项判定组名；确要迁移、保护既有组、变更标签、选型部署或排查查询时，按对应链接读取。
- 字段冲突或缺口再读[schema 核对](knowledge://clouds/aliyun/products/kafka/schema-verification.md)。
