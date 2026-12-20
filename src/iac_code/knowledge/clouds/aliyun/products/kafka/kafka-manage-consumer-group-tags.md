# 管理 Kafka 消费组标签与变更边界

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：用 `ALIYUN::KAFKA::ConsumerGroup` 随栈创建消费组并配置 `Tags`，或栈更新前需判断标签键值能否原地修改；常规创建不带 `Tags` 时不需要读本页。资源用途与实例依赖见[产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)，字段定义以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-consumergroup)为准。

## 标签填写条件

- `Tags` 可选；填写时数量范围为 1～20，不使用标签时省略该可选属性。
- `Key` 必填且不能为空；`Value` 可选，可以为空。
- `Key`、`Value` 均最多 128 个字符，不能以 `aliyun`、`acs:` 开头，也不能包含 `http://` 或 `https://`。

## 更新边界与复核

官方资源表将 `Tags` 标为允许更新，但子字段 `Key`、`Value` 均标为不允许更新。不要把“标签列表可更新”理解为“键值可以原地修改”，也不要据此承诺云端会自动替换、合并或删除既有标签。键值变更的具体执行方式官方资料未说明，属待核对项：先按官方资源定义与 ROS 更新行为核对，再验证云端结果，不在本页推断执行方式或结果。

不要把实例资源 `Tags` 的更新结论直接搬给消费组；两类资源分别按各自官方定义核对，实例标签见[创建实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)与[实例迁移](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md)。跨实例迁移的总体分流与既有组保护见[消费组迁移](knowledge://clouds/aliyun/products/kafka/kafka-migrate-consumer-group.md)。
