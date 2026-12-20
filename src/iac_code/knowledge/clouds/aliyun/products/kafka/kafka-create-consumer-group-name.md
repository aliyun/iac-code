# 创建 Kafka 消费组前定稿组名

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：第一次用 `ALIYUN::KAFKA::ConsumerGroup` 随栈创建消费组，或把业务前缀、环境名、参数输入拼接为 `ConsumerId` 后，需要判断该输入能否作为最终组名。本页只处理组名定稿与生效条件，不展开迁移执行、标签配置或实例选型；相关边界分别见[消费组迁移](knowledge://clouds/aliyun/products/kafka/kafka-migrate-consumer-group.md)、[消费组标签](knowledge://clouds/aliyun/products/kafka/kafka-manage-consumer-group-tags.md)与[schema 核对](knowledge://clouds/aliyun/products/kafka/schema-verification.md)。

## 依赖与生效条件

- `ALIYUN::KAFKA::ConsumerGroup` 依赖已确定的 Kafka 实例：同栈创建实例时用 `Fn::GetAtt` 读取实例资源返回的 `InstanceId` 建立先后依赖，栈外已有实例直接写实例 ID；先确定实例再创建消费组。
- `InstanceId` 与组名 `ConsumerId` 必填，`Remark`、`Tags` 可选。组名约束在创建时生效；官方资源定义将 `ConsumerId` 标注为不可更新，且 Group 名称创建后不能修改，创建后发现名称不合适不能原地改名，需另行规划新组与客户端切换。
- 下游输出用 `Fn::GetAtt` 读取本资源返回属性 `ConsumerId`（Group ID）或 `Arn`；不要把资源逻辑 ID、输入参数或不存在的 `ConsumerGroupId` 当返回属性。

## 创建前逐项判定

[官方消费组资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-consumergroup)将 `ConsumerId` 标为必填且不可更新，并给出组名规则：只能包含字母、数字、短划线（-）、下划线（_），至少包含一个字母或数字，长度为 3～128 字符；多于 128 字符会被自动截取，创建后不能修改。提交栈前对拟用全名逐项检查；模板解析或参数校验通过不替代对业务拼接结果的组名核对：

- 过短：字符数少于 3，含空值，不满足长度下限；先补足合规字符。
- 纯符号：为空，或仅由 `-`、`_` 组成而没有任何字母或数字，不满足“至少包含一个字母或数字”。
- 非法字符：出现字母、数字、`-`、`_` 之外的字符，如空格、中文、句点或斜杠，即不合规；创建前替换或删除，不要把其他资源或部署模式的字符集搬到本资源。
- 超长：字符数大于 128 时，不要把输入全名当作最终组名；先压缩业务前缀、环境名或后缀，定稿一个仍满足字符集与长度规则的名称。

## 超长输入与未证实边界

- 创建前主动定稿一个不超过 128 个字符的合规名，不依赖自动截取兜底，也不在模板中自行模拟官方截取。
- 创建后在模板侧读取返回属性 `ConsumerId`（Group ID）确认最终名；客户端订阅、下游引用与验收以该返回值为准，需要资源标识时可用 `Arn`。
- 模板校验或创建报错时，先按“创建前逐项判定”定位组名问题，再核对 `InstanceId` 是否指向目标实例、同栈实例是否已可用；仍无法解释时按[schema 核对](knowledge://clouds/aliyun/products/kafka/schema-verification.md)分流输入、类型或输出错误，并用官方查询入口核对云端结果；未确认前不把截取、重名或云端替换行为写成结论。
- 官方资料未说明截取方向（保留前缀还是后缀）、截取后与其他组重名的处理、重名时云端创建结果或报错，也未说明云端展示结果。这些未获证据，不作承诺；若必须确认云端最终名，用[云消息队列 Kafka 版文档](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/)给出的查询入口或控制台核对，不用截取规则反推。
