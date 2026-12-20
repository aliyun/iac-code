# 管理 Kafka 消费组标签与变更边界

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：团队用 `ALIYUN::KAFKA::ConsumerGroup` 随栈创建消费组，并用 `Tags` 标记业务归属；或栈更新前想调整消费组标签键值，需要先判断“允许更新”覆盖的层级。本页只处理 `Tags` 的填写条件与更新边界；资源用途、实例依赖与输出见[产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。字段定义以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-consumergroup)为准。

## 标签填写条件

- `Tags` 可选；填写时数量范围为 1～20，不使用标签时省略该可选属性。
- `Key` 必填且不能为空；`Value` 可选，可以为空。
- `Key`、`Value` 均最多 128 个字符，不能以 `aliyun`、`acs:` 开头，也不能包含 `http://` 或 `https://`。

## 更新边界与复核

官方资源表将 `Tags` 标为允许更新，但子字段 `Key`、`Value` 均标为不允许更新。不要把“标签列表可更新”理解为“键值可以原地修改”，也不要据此承诺云端会自动替换、合并或删除既有标签。键值变更的具体执行方式官方资料未说明，属待核对项：先按[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-consumergroup)与 ROS 更新行为核对，再验证云端结果，不在本页推断执行方式或结果。

复核消费组标签方案时逐项列出：`Tags` 可选且允许更新、`Key` 与 `Value` 均不允许更新、填写数量 1～20、`Key` 必填非空、`Value` 可选可空、128 字符上限、`aliyun`/`acs:` 前缀限制、`http://`/`https://` 内容限制。任一项不满足时先修正模板或输入，不能把 `Tags` 的“允许更新”当作标签键值可改的通过依据。

不要把实例资源 `Tags` 的更新结论直接搬给消费组；两类资源分别按各自官方定义核对，实例标签见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)与[迁移 Kafka 实例配置并保护既有资源](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md)。跨实例迁移时，标签只按本页边界核对，总体分流与既有组保护见[跨实例迁移 Kafka 消费组并保护既有组](knowledge://clouds/aliyun/products/kafka/kafka-migrate-consumer-group.md)。
