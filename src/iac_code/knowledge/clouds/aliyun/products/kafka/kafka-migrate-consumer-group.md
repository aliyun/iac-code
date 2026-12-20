# 跨实例迁移 Kafka 消费组并保护既有组

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：业务从源 Kafka 实例迁到目标实例，消费组已由 `ALIYUN::KAFKA::ConsumerGroup` 随栈管理；用户想直接修改既有消费组声明的 `InstanceId` 完成迁移，或担心栈更新、删除会影响源实例下的既有消费组。本页只处理消费组跨实例迁移与既有组保护；实例自身不可更新字段的迁移见[迁移 Kafka 实例配置并保护既有资源](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md)，消费组标签边界见[管理 Kafka 消费组标签与变更边界](knowledge://clouds/aliyun/products/kafka/kafka-manage-consumer-group-tags.md)。字段是否允许更新以[官方消费组资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-consumergroup)为准。

## 官方不可更新边界

[官方消费组资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-consumergroup)将 `InstanceId`、`ConsumerId`、`Remark` 均标记为不允许更新；`Tags` 仅在列表层级标记为允许更新，子字段 `Key`、`Value` 仍不允许更新。据此先固定判断：

- 把既有声明中的 `InstanceId` 改成目标实例 ID，不是消费组原地迁移或重新绑定；不要把它当作一次可执行的普通字段更新。
- `ConsumerId` 不能通过更新改名，组名在创建前定稿；`Remark` 也不能靠更新原地修改。
- 标签列表可更新不等于标签键值可改；涉及标签时按[管理 Kafka 消费组标签与变更边界](knowledge://clouds/aliyun/products/kafka/kafka-manage-consumer-group-tags.md)核对，不在迁移中顺手改键值。
- 不要为了让不可更新字段通过校验而改写其他字段、换资源逻辑 ID 或换输出引用；这些做法没有完成迁移，还会扩大差异。

## 源组与目标组分流

迁移决策先保留源组事实，再为目标实例另行规划新组，而不是把一个声明当作“先源、后目标”的开关：

1. 固定源组基线：记录既有资源逻辑 ID、原 `InstanceId` 的实际绑定（字面量、参数或实例输出）、`ConsumerId`、`Remark`、`Tags`，以及模板内 `Ref` 与 `Fn::GetAtt` 的调用方。迁移核对完成前保留源组声明和源实例绑定，不删除源声明、不改写源绑定，也不用目标声明替代源声明。
2. 单独规划目标组：在目标实例下另行声明新的 `ALIYUN::KAFKA::ConsumerGroup`，使用独立资源逻辑 ID。目标实例在栈外时显式绑定目标实例 ID；目标实例同栈创建时用 `Fn::GetAtt` 读取该实例的 `InstanceId`，保持“先目标实例、后目标消费组”依赖。
3. 目标组名按创建约束定稿：`ConsumerId` 只能包含字母、数字、短划线（-）、下划线（_），至少包含一个字母或数字，长度 3～128 字符，超过 128 字符会被自动截取；创建后不能修改。是否沿用旧组名由业务与目标实例校验决定，本页不推断跨实例同名规则。
4. 分离输出与引用：目标组输出读取新资源返回的 `ConsumerId`（Group ID）或 `Arn`；源组输出仍指向源资源。不要把源组输出、源输入参数或目标实例 ID 顶替为目标组返回值。
5. 数据与客户端切换另行验证：本页只处理 ROS 声明与既有组保护，不覆盖消息位点、客户端重新订阅、数据完整性与回退窗口；执行细节查[官方产品文档](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/)。

## 更新与删除前必须核对

官方摘录只给出字段是否允许更新，未说明既有消费组在栈更新或删除后的替换与存留行为。执行前逐项核对 ROS 实际行为，未确认前不执行、不推断旧组会自动保留或释放：

- 更新前：确认涉及 `InstanceId`、`ConsumerId`、`Remark` 等不可更新字段的修改是被拒绝、触发替换，还是产生其他行为；同时确认源组声明除明确变更项外没有差异。
- 删除前：分别确认删除消费组资源、删除整个栈，以及删除管理源实例的 `ALIYUN::KAFKA::Instance` 对云端源消费组的影响。若涉及实例删除，先核对 `DeletionForce`：取 `true` 时会先删除实例下 Topic 与消费组，默认 `false` 不强制删除；这仍不能替代消费组资源自身删除行为的核对。
- 引用影响：更新或删除前核对源组输出、下游 `Ref`/`Fn::GetAtt` 和客户端使用的组名是否仍在预期对象上；替换或删除会造成输出目标变化时，先修正调用方再执行。
- 验收口径：栈更新成功或模板校验通过只能说明声明被 ROS 接受，不能证明源组已保留、目标组已可用或迁移完成；云端实际状态须分别验证。

## 复核清单

- 源组核对项：资源逻辑 ID、原 `InstanceId` 绑定、`ConsumerId`、`Remark`、`Tags`、输出与下游引用均已记录，源绑定未被目标 ID 覆盖。
- 目标组核对项：目标实例 ID 或实例输出引用、独立资源逻辑 ID、已定稿组名、输出读取目标资源 `ConsumerId` 或 `Arn`。
- 不可更新字段清单：`InstanceId`、`ConsumerId`、`Remark`；标签仅列表级允许更新，`Key`、`Value` 不允许更新。
- 执行前行为项：不可更新字段修改的更新行为、消费组资源删除行为、整栈删除行为、实例删除时 `DeletionForce` 的影响，以及输出引用变化。

实例不可更新字段的迁移规划见[迁移 Kafka 实例配置并保护既有资源](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md)；本页的消费组分流不能替代实例迁移、Topic 查询或数据切换。
