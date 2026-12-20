# 消息队列Kafka版（ApsaraMQ for Kafka）

消息队列Kafka版是阿里云托管的 Apache Kafka 消息队列服务，用于消息收发、日志收集、流式数据管道与异步解耦。ROS 模板先区分“创建并管理实例与消费组”与“只读查询已有实例或 Topic”。

## 资源选择

- `ALIYUN::KAFKA::Instance`：随栈创建并管理计费实例；`DeployType` 必填，不可原地更新的部署形态、磁盘类型、付费方式创建前定稿，删除栈会释放实例。见[创建实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)、[部署网络](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)、[实例迁移](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md)、[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)。
- `ALIYUN::KAFKA::ConsumerGroup`：在已确定的 Kafka 实例下随栈创建消费组；`InstanceId` 绑定实例，组名 `ConsumerId` 必填，`Remark`、`Tags` 可选，输出读取返回属性 `ConsumerId`（Group ID）或 `Arn`。常用迁移判定：实例绑定 `InstanceId`、组名 `ConsumerId`、备注 `Remark` 不可更新，不能直接改实例绑定迁移；保留源组声明与输出，目标组独立声明；`Tags` 列表允许更新但 `Key`、`Value` 不可原地改。常规创建与迁移判定只读本条；执行清单、删除影响与源目标分流按需读[消费组迁移](knowledge://clouds/aliyun/products/kafka/kafka-migrate-consumer-group.md)，标签细则见[消费组标签](knowledge://clouds/aliyun/products/kafka/kafka-manage-consumer-group-tags.md)，字段定义见[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-consumergroup)。
- `DATASOURCE::KAFKA::Instance`：只读查询单个已有实例的配置、接入点与网络信息；`InstanceId` 定位实例，不创建、不修改。见[查询实例](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)、[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)。
- `DATASOURCE::KAFKA::Topics`：只读查询指定实例中指定 Topic 的信息列表；`InstanceId`、`Topic` 必填定位，不创建 Topic、不修改分区。见[查询 Topic](knowledge://clouds/aliyun/products/kafka/kafka-query-topics.md)、[跨实例核对](knowledge://clouds/aliyun/products/kafka/kafka-migrate-topic-query.md)、[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-topics)。
- 字段归属、schema 核对与错误分流见[schema 核对](knowledge://clouds/aliyun/products/kafka/schema-verification.md)。

## 常用判断

- 同栈创建后，下游用 `Fn::GetAtt` 引用上游输出；输出字段按所属资源官方返回表读取，不把输入参数当返回值。
- 数据源 `RefreshOptions` 可选，未写默认 `Never`；仅当下游确需随栈更新重新读取时写 `Always`，刷新不等于云端配置已变更。
- 增量变更以用户原始模板为基线，只改官方标记允许更新且明确请求的字段；逐项核对 `Ref`/`Fn::GetAtt` 的目标与属性名，未请求内容保留。

## 按需查阅

基础创建、常用迁移判定或标签边界已够时不读专题；确要迁移、保护既有组、变更标签、选型部署或排查查询时按对应链接读取；字段冲突或缺口再读[schema 核对](knowledge://clouds/aliyun/products/kafka/schema-verification.md)。
