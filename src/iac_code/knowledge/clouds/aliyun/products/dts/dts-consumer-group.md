# 为订阅实例创建消费组

[DTS 产品入口](knowledge://clouds/aliyun/products/dts/dts.md)

字段约束与输出以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-consumergroup)为准。

## 何时采用

- 已有 `SUBSCRIBE` 类型的 DTS 实例，且需要为下游应用提供独立的消费身份时，使用 `ALIYUN::DTS::ConsumerGroup` 创建消费组。
- 该资源只创建消费组，不创建订阅实例。如果订阅实例尚不存在，应先创建或引入 `ALIYUN::DTS::Instance`，确认实例为 `Type=SUBSCRIBE` 后再创建消费组。
- 迁移、同步实例没有变更跟踪消费语义，不应为了消费增量数据而把其 ID 传给消费组资源。

## 依赖与字段

- 官方属性表将 `ConsumerGroupPassword`、`ConsumerGroupUserName`、`ConsumerGroupName`、`SubscriptionInstanceId` 均标为必填。
- `SubscriptionInstanceId` 必须指向已有订阅实例。不要传 `MIGRATION`/`SYNC` 实例 ID，也不要传 DTS 任务 `JobId`。
- `ConsumerGroupPassword` 长度为 8 至 32 位，并包含英文字母、数字、特殊字符中的至少两类。密码属于敏感值，建议定义为 ROS 参数并设置 `NoEcho: true`，由部署方传入；不要把密码写入模板或输出。
- `ConsumerGroupUserName` 不超过 16 位，可由英文字母、数字、下划线组成；`ConsumerGroupName` 不超过 128 位。生成模板时应显式提供稳定识别消费身份的名称与用户名。
- 输出为 `ConsumerGroupID`、`ConsumerGroupName`、`SubscriptionInstanceId`。注意 `ConsumerGroupID` 中的 `ID` 为大写，输出引用必须逐字使用该属性名。

## 容易踩的坑

- 把消费组当作 DTS 实例的前置资源。实际依赖方向相反：先有订阅实例，再创建消费组；同栈编排时应让消费组引用订阅实例的 `InstanceId`。
- 把 `SubscriptionInstanceId` 换成任务 ID 或迁移/同步实例 ID。该字段要求订阅实例 ID，错误类型会导致创建失败或指向不可用链路。
- 忽略密码复杂度或把密码直接写进模板。生成参数时应保留敏感值隐藏，并避免在 `Outputs` 中返回密码。
- 将输出 `ConsumerGroupID` 写成 `ConsumerGroupId`。ROS 属性名区分大小写，引用前应回读官方输出清单。
- 复用既有消费组时仍创建新资源。若只需要引用已存在的消费组，不要通过再次创建资源来表示“引用”；是否有可用只读类型以当前 ROS 资源清单为准。

## 官方来源

- `ALIYUN::DTS::ConsumerGroup` schema 与字段说明：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-consumergroup
- DTS 产品概览：https://help.aliyun.com/zh/dts/product-overview/what-is-dts
