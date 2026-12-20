# 消息队列Kafka版（ApsaraMQ for Kafka）

消息队列Kafka版是阿里云托管的 Apache Kafka 消息队列服务，用于消息收发、日志收集、流式数据管道与异步解耦（[官方产品文档](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/)）。ROS 模板选型先判断由栈创建并管理资源，还是只读查询已有资源：创建实例或消费组用 `ALIYUN::` 资源，读取已有实例或 Topic 用 `DATASOURCE::` 资源。

## 资源选择

- `ALIYUN::KAFKA::Instance`：随栈创建并管理计费实例；`DeployType` 必填，不可原地更新的部署形态、磁盘类型、付费方式创建前定稿，删除栈会释放实例。见[创建实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)、[部署网络](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)、[实例迁移](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md)、[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)。
- `ALIYUN::KAFKA::ConsumerGroup`：在已确定的 Kafka 实例下创建消费组，不用于只读查询；`InstanceId` 必填并绑定同栈 `ALIYUN::KAFKA::Instance` 返回的实例 ID 或栈外已有实例 ID，`ConsumerId` 必填，实例绑定、组名与备注不可原地更新，下游输出用 `Fn::GetAtt` 读取返回属性 `ConsumerId`。已确定实例并拼出业务组名时，按[创建 Kafka 消费组前的核对顺序](knowledge://clouds/aliyun/products/kafka/kafka-create-consumer-group-name.md)判定能否提交、何时确认最终名；迁移与标签边界分别见[消费组迁移](knowledge://clouds/aliyun/products/kafka/kafka-migrate-consumer-group.md)、[消费组标签](knowledge://clouds/aliyun/products/kafka/kafka-manage-consumer-group-tags.md)，字段缺口或冲突时查[官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-consumergroup)。
- `DATASOURCE::KAFKA::Instance`：只读查询单个已有实例的配置、接入点与网络信息；`InstanceId` 定位实例，不创建、不修改。见[查询实例](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)、[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)。
- `DATASOURCE::KAFKA::Topics`：只读查询指定实例中指定 Topic 的信息列表；`InstanceId`、`Topic` 必填定位，不创建 Topic、不修改分区。见[查询 Topic](knowledge://clouds/aliyun/products/kafka/kafka-query-topics.md)、[跨实例核对](knowledge://clouds/aliyun/products/kafka/kafka-migrate-topic-query.md)、[官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-topics)。

## 常用判断

- 同栈创建后，下游用 `Fn::GetAtt` 引用上游官方输出；字段名按所属资源返回表逐字读取，不用输入参数、资源逻辑 ID 或类型名顶替。
- 数据源 `RefreshOptions` 可选，未写默认 `Never`；仅当下游确需随栈更新重新读取时写 `Always`，刷新不等于云端配置已变更。
- 增量变更以用户原始模板为基线，只改官方标记允许更新且明确请求的字段；逐项核对 `Ref`/`Fn::GetAtt` 的目标与属性名，未请求内容保留。

## 查阅顺序

- 先按“资源选择”定位目标类型；入口选型结论已够时，不读专题、官方网页或文档搜索。
- 需要资源细节时，一次只读对应专题并先读完全文；确需其他页时按入口或专题链接直达，不用全目录搜索。入口或该专题已覆盖字段、绑定或输出结论时，不并行预读其他专题、[schema 核对](knowledge://clouds/aliyun/products/kafka/schema-verification.md)或官方网页，也不用跨产品示例或参数名全库检索补证。
- 入口或专题结论已标注官方来源且覆盖所需字段时，可直接采用；官方网页、文档搜索或 ROS/GetResourceType 只用于失败复核、字段缺口、冲突或云端状态核对，不是常规核对前的必查入口。
- 外部查询失败不证明资料缺口；已覆盖事实不换工具重复查找，查不到的保留待核对边界。
- 确要迁移、保护既有组、变更标签、选型部署或排查查询时，按对应链接读取。
