# 跨实例迁移 Kafka 消费组并保护既有组

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：确要把随栈管理的 `ALIYUN::KAFKA::ConsumerGroup` 从源 Kafka 实例迁到目标实例，或需核对栈更新、删除对既有组的影响。常规创建、字段核对或只处理标签时不读本页；能否原地迁移的常用判定已在产品入口。本页补充执行细节，不重复字段表，字段能否更新以[官方消费组资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-consumergroup)为准。实例不可原地更新字段的迁移见[实例迁移](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md)，标签键值变更见[消费组标签](knowledge://clouds/aliyun/products/kafka/kafka-manage-consumer-group-tags.md)。

## 迁移与既有组保护

- 固定源组基线：保留源资源逻辑 ID、原 `InstanceId` 绑定与源组声明（含 `ConsumerId`、`Remark`、`Tags`）及输出，并核对下游 `Ref`/`Fn::GetAtt`；核对完成前不用目标声明替代。
- 单独声明目标组：在目标实例下用独立逻辑 ID 新建 `ALIYUN::KAFKA::ConsumerGroup`；栈外实例写目标实例 ID，同栈实例用 `Fn::GetAtt` 读取 `InstanceId`，保持先实例后消费组。源与目标分别绑定，不共用一个随切换变化的实例参数。
- 组名创建前定稿：常见约束为字母、数字、`-`、`_`，至少一个字母或数字，长度 3～128，多于 128 字符自动截取；完整字符集与截断规则以[官方消费组资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-consumergroup)为准。是否沿用旧名由业务与目标实例校验决定。
- 分离输出：目标组输出读取新资源的 `ConsumerId`（Group ID）或 `Arn`；源组输出仍指向源资源，不用源输出、源参数或目标实例 ID 顶替。
- 数据与客户端切换另行验证；本页只处理 ROS 声明与既有组保护，不覆盖消息位点、重新订阅、完整性与回退，执行细节查[官方产品文档](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/)。

## 执行前核对

官方资料未说明既有消费组在栈更新或删除后的替换与存留行为；执行前核对 ROS 实际行为，未确认前不推断旧组会保留或释放。

- 更新：确认不可更新字段修改是被拒绝、触发替换还是其他行为；源组声明除明确变更项外不应有差异。
- 删除：分别核对删除消费组资源、删除整栈、删除管理源实例的影响；实例 `DeletionForce` 为 `true` 会先删 Topic 与消费组，默认 `false` 不强制删除，见[官方实例定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)。
- 引用与验收：核对源输出、下游 `Ref`/`Fn::GetAtt` 和客户端组名是否仍在预期对象上；栈更新或模板校验通过不证明源组保留、目标组可用或迁移完成。

相关专题：[创建实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)、[跨实例核对](knowledge://clouds/aliyun/products/kafka/kafka-migrate-topic-query.md)。本页不能替代实例迁移、Topic 查询、标签变更或数据切换。
