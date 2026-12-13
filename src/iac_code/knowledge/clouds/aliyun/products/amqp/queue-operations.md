# 创建与管理队列（ALIYUN::AMQP::Queue）

本页说明通过 ROS 创建队列的必填项、命名规则与可选行为的适用条件。属性全集与校验范围以官方 schema 为准：[ALIYUN::AMQP::Queue](https://help.aliyun.com/zh/ros/developer-reference/aliyun-amqp-queue#concept-590b850)。

## 必填项与命名

三个必填属性均位于 `Properties` 下：

- `InstanceId`：队列所属实例 ID，可引用同模板实例资源，或由已声明参数传入既有实例 ID，见[复用已有资源与同栈创建](knowledge://clouds/aliyun/products/amqp/resource-dependencies.md)。
- `QueueName`：长度 1–255，仅可使用字母、数字以及 `-`、`_`、`.`、`#`、`/`、`@`，空格、中文等字符集之外的字符不合法；修改已创建队列的名称需重建资源。
- `VirtualHost`：队列归属的 vhost 名称，字符集与队列名称相同；必须是该实例下真实存在的 vhost，复用已有 vhost 时名称须与实际 vhost 完全一致。

在既有实例与既有 vhost 下创建队列的最小局部片段（参数由调用方提供）：

```json
"Properties": {
  "InstanceId": {"Ref": "<既有实例ID参数>"},
  "QueueName": {"Ref": "<队列名称参数>"},
  "VirtualHost": {"Ref": "<既有vhost名称参数>"}
}
```

## 消息流转行为

- `DeadLetterExchange` / `DeadLetterRoutingKey`：死信交换机与路由键，接收被拒绝且无法重新投递的消息；路由键长度 1–255，字符集与队列名称相同。按业务重试策略仅在需要死信链路时配置。
- `MessageTTL`：队列消息存活时间，以毫秒计，非负整数，最多一天（86400000 毫秒）；超过存活时间的消息过期。

## 生命周期行为

- `AutoDeleteState`：`true` 时最后一个消费者取消订阅后自动删除队列。
- `ExclusiveState`：`true` 时队列仅供声明它的连接使用，连接关闭后自动删除。与 `AutoDeleteState` 一样使队列生命周期绑定连接/消费者，不适合需要持久存在的业务队列。
- `AutoExpireState`：以毫秒计的自动过期时间，队列在指定时间内未被访问时删除；使用前需开通此功能。

以上均为可选行为开关，仅在用户要求时写入；临时队列、独占队列与持久业务队列的生命周期语义不同，选型时先确认消费模型。

## 需先确认的能力

- `MaxLength`：当前版本不支持配置，写入会导致校验或部署失败，不要落入模板。
- `MaximumPriority`：schema 标为专享实例开通后的能力，推荐整数 1–10；官方帮助页标为不支持。填写前确认目标实例是否已开通，不得默认启用。
- 队列的返回属性边界见[复用已有资源与同栈创建](knowledge://clouds/aliyun/products/amqp/resource-dependencies.md)；需要其他属性时查官方 schema，不得假设。
