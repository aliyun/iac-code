# 创建 Kafka 消费组前的核对顺序

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：已确定目标 Kafka 实例，并已把业务前缀、环境名或参数输入拼成拟用 `ConsumerId`，需要判断能否提交 `ALIYUN::KAFKA::ConsumerGroup` 创建、何时确认最终组名。本页只处理创建前后的核对顺序与生效条件；实例选型、只读查询、标签与迁移见文末“相关专题”。

## 顺序总览

按创建先后一次定位。第 1 步完成实例绑定，第 2 步拼接全名合规且不超 128 个字符，或第 3 步已定稿合规名，即可提交创建；第 4 步用返回 `ConsumerId` 确认最终名。常规成功路径只读本页：实例绑定、必填属性、字段类型、组名规则与返回属性已在第 1、2、4 步覆盖，本页结论已标注官方来源，先读完全文即可判断；未出现失败、字段缺口或冲突前，不预读[schema 核对](knowledge://clouds/aliyun/products/kafka/schema-verification.md)，也不访问官方网页、文档搜索或 ROS/GetResourceType 复核：

1. 先确认实例前置与依赖。
2. 再校验拼接的完整组名。
3. 超长时先主动定稿合规名。
4. 创建后用返回属性确认最终名。
5. 只有失败或需进一步核对时，才转字段核对与官方资料。

本页已列明的必填 `String` 属性做基础外部输入映射时，按 `String` 参数逐项绑定到对应属性；参数命名、默认值与元数据以调用方明确要求为准。仅当命名、默认值、元数据、取值范围或嵌套结构仍有歧义，才转[schema 核对](knowledge://clouds/aliyun/products/kafka/schema-verification.md)的“参数映射与模板必填性”一节；仅暴露属性本身不触发该查阅，该节已覆盖时不再访问官方网页或元数据查询。

## 1. 确认实例前置与依赖

- `ALIYUN::KAFKA::ConsumerGroup` 在已确定的 Kafka 实例下创建：同栈实例用 `Fn::GetAtt` 读取 `ALIYUN::KAFKA::Instance` 返回的 `InstanceId`，让消费组排在实例之后；栈外已有实例直接绑定实例 ID。
- [官方消费组定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-consumergroup)将 `InstanceId`、`ConsumerId` 标为 String、必填且不可更新，`Remark` 为可选 String 且不可更新，`Tags` 为可选 List 且列表允许更新；标签键值填写与更新边界见[管理 Kafka 消费组标签与变更边界](knowledge://clouds/aliyun/products/kafka/kafka-manage-consumer-group-tags.md)。
- 绑定错误时先修正目标实例，不用占位实例或无关参数继续提交；同栈实例尚未可用时，让 ROS 依引用建立依赖，不在消费组侧自行模拟实例就绪。
- 若尚未确定实例，先回[产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)选择创建或只读查询，不进入组名判定。

## 2. 校验拟用组名

[官方消费组资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-consumergroup)将 `ConsumerId` 标为必填且不可更新，并给出组名规则：只能包含字母、数字、短划线（-）、下划线（_），至少包含一个字母或数字，长度为 3～128 字符；多于 128 字符会被自动截取，创建后不能修改。提交前对拼接全名逐项判定，不以模板解析或参数校验替代：

- 长度：少于 3 个字符或空值不满足下限，先补足合规字符。
- 字符集：出现字母、数字、`-`、`_` 之外的字符（如空格、中文、句点或斜杠）即不合规，创建前替换或删除，不搬用其他资源或部署模式的字符集。
- 有效内容：为空，或仅由 `-`、`_` 组成而没有字母或数字，不满足“至少包含一个字母或数字”。

## 3. 超长时先主动定稿

- 拟用全名大于 128 个字符时，先压缩业务前缀、环境名或后缀，定稿一个仍满足上述规则的完整名；不要把输入全名当作最终组名。
- 不依赖自动截取兜底，也不在模板中自行模拟官方截取。
- 若业务前缀必须保留，创建前重新设计名称；创建后名称不合适不能原地改名。

## 4. 创建后确认最终名

- 官方 `Fn::GetAtt` 返回属性为 `ConsumerId`（Group ID）与 `Arn`；下游输出用 `Fn::GetAtt` 读取返回值，客户端订阅、下游引用与验收以返回值为准，需要资源标识时用 `Arn`。
- 输入属性与返回属性同名 `ConsumerId`，但用途不同：输入提交拟用组名，返回读取云端实际 Group ID；下游引用不要把二者混用。
- 不要把资源逻辑 ID、输入参数或不存在的 `ConsumerGroupId` 当返回属性。
- 若返回名不满足业务预期，不能原地改名；另行规划新组并切换客户端。

## 5. 失败或需进一步核对时

- 创建、校验或输出失败时，先回到第 1、2 步核对目标实例 ID、同栈实例依赖与完整组名。
- 错误指向字段归属、类型或输出时，先转[schema 核对](knowledge://clouds/aliyun/products/kafka/schema-verification.md)；该页仍不覆盖或冲突时，再对照[官方消费组资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-consumergroup)，不把网页或文档搜索当作第一入口。
- 官方查询暂时失败时，先完成本页可静态核对的实例绑定与组名判定；查询失败本身不新增产品结论，也不换工具重复查找已覆盖事实；确有字段缺口、冲突或云端状态疑问时再换入口补查。
- 仍需确认云端状态或既有组时，用[云消息队列 Kafka 版文档](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/)给出的查询入口或控制台核对，不用截取规则反推。

## 未证实边界

官方资料未说明截取方向（保留前缀还是后缀）、截取后与其他组重名的处理、重名时云端创建结果或报错，也未说明云端展示结果。这些未获证据，不作承诺；必须确认云端最终名时，按上一节查询入口核对，模板侧仍以返回 `ConsumerId` 为准。

## 相关专题

- [创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)
- [查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)
- [管理 Kafka 消费组标签与变更边界](knowledge://clouds/aliyun/products/kafka/kafka-manage-consumer-group-tags.md)
- [跨实例迁移 Kafka 消费组并保护既有组](knowledge://clouds/aliyun/products/kafka/kafka-migrate-consumer-group.md)
