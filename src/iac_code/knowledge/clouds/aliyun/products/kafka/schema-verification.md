# Kafka ROS schema 与字段边界核对

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：产品入口与专题未覆盖某字段、资料标注截断或未给出、需要确认字段属于创建资源还是只读数据源时，按本页核对官方 schema；本页不是基础创建核对页，入口已覆盖的必填属性与返回属性直接采用。适用于 `ALIYUN::KAFKA::Instance`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)）、`ALIYUN::KAFKA::ConsumerGroup`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-consumergroup)）、`DATASOURCE::KAFKA::Instance`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）与 `DATASOURCE::KAFKA::Topics`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-topics)）。

## 官方查询优先级

1. 先按[产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)的资源选择与常用判断定位对应专题；入口与专题已覆盖且无疑问的约束直接采用。
2. 未覆盖、标注截断或需要精确 schema 时，用 ROS/GetResourceType 查询，Type 分别取 `ALIYUN::KAFKA::Instance`、`ALIYUN::KAFKA::ConsumerGroup`、`DATASOURCE::KAFKA::Instance`、`DATASOURCE::KAFKA::Topics`，以返回的属性定义确认必填性、枚举、类型与嵌套层级。
3. 概念、计费与规格上限问题再查官方帮助文档，如[实例版本说明](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)。
4. ROS 属性语义与层级以 ROS 资源文档为准，不凭字段名或 Kafka OpenAPI/SDK 参数推断。

入口或专题已覆盖的事实，不因外部查询失败而换工具重复查找；查询失败本身不证明资料缺口。确有字段缺口、冲突或执行失败时，再按上表选择对应入口；仍查不到就保留待核对边界，不用猜测补齐。

## 字段归属边界

- `ALIYUN::KAFKA::Instance` 的属性用于创建或更新实例；`DATASOURCE::KAFKA::Instance` 的 `InstanceId` 用于定位已有实例，返回值用于读取实例当前信息。两类资源的输入表与输出表不能互相搬用。
- `ALIYUN::KAFKA::ConsumerGroup` 的 `InstanceId`、`ConsumerId`、`Tags` 是输入字段，`ConsumerId`（Group ID）与 `Arn` 是 `Fn::GetAtt` 返回属性；不要把类型名 `ConsumerGroup` 当属性名，也不要用不存在的 `ConsumerGroupId` 当输出名。标签条件及 `Key`、`Value` 不可更新边界见[管理 Kafka 消费组标签与变更边界](knowledge://clouds/aliyun/products/kafka/kafka-manage-consumer-group-tags.md)，不要与实例或数据源字段表互搬。
- `DATASOURCE::KAFKA::Topics` 的 `InstanceId` 与 `Topic` 是必填定位输入；`PartitionNum`、`LocalTopic`、`CompactTopic` 等属于 `Topics` 返回列表的信息，不是该数据源输入。Topic 查询条件、刷新与字段归属见[核对已有 Topic 分区与存储引擎](knowledge://clouds/aliyun/products/kafka/kafka-query-topics.md)。
- `RefreshOptions` 只属于数据源，不是实例资源属性；常用刷新结论见[产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)，完整排查顺序与接入点、网络位置、配置类输出的拼写差异见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。

## 错误分流

先定位错误类别，再修正与该错误对应的字段、绑定或引用：

- 输入参数、绑定或引用错误：逐个核对调用方明确给出的参数名、资源属性归属、其余参数命名和下游引用，检查是否误用另一资源的输入；字段归属按上文核对。
- 类型或输出错误：分别核对创建资源与只读查询各自官方支持的输入和返回属性；`Fn::GetAtt` 属性名逐字一致，不用输入参数或类型名替代返回值。
- 数据源输出陈旧：先核对 `RefreshOptions` 与返回字段，再按实例或 Topic 查询专题排查刷新与字段层级。
- 条件分支或启用状态错误：先核对 `Conditions` 的函数名、操作数顺序与资源、输出引用的条件名是否一致；`ALIYUN::KAFKA::ConsumerGroup` 与其输出若需同时启用，应引用同一条件，不用资源逻辑 ID、参数名或输出名替代条件名，也不要漏写资源或输出的 `Condition`。

## 参数映射与模板必填性

资源属性表中的“必填/可选”只约束资源 `Properties`，不能直接映射为模板参数的必填性、默认值或取值范围；参数元数据语义见[官方 ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。把 Kafka 属性暴露为参数时，按以下顺序逐项核对：

1. 调用方明确给出的参数名优先，并直接绑定到对应资源属性；不要按属性名派生重复参数，也不要把专用输入参数改名或复制成多个别名。
2. 参数类型按官方属性类型映射：string 映射 `String`，integer/number 映射 `Number`，object/list 映射 `Json`；不要因取值看起来像数字或布尔就改写类型。
3. 部署层的“必填参数”由省略 `Default` 表达；`Required` 是独立元数据键，仅在前端体现效果、不影响参数验证，不要为表达必填而自动补写。
4. `AllowedValues` 的取值集合须与官方枚举一致、不增删；摘录只给部分取值时按常见示例处理，不当作完整枚举或校验白名单。
5. 输出值用 `Fn::GetAtt` 读取所属资源实际返回属性；不要用输入参数替代返回值，也不要把返回列表成员写成资源的一级输出属性。

可选资源属性（如 `RefreshOptions`）暴露为参数时，属性可选不代表参数必须带 `Default`，也不要为满足资源 schema 而给参数补默认值；是否省略默认值仍按调用方要求核对。

## 已知资料缺口

以下条目在现有摘录中截断或未给出，以官方完整定义为准，不据摘录推断缺失细节：

- Confluent 系列实例的额外创建限制（[实例资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)）。
- `IoMaxSpec` 完整规格取值与分区/Topic 上限完整表（[实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)）；创建专题中的规格与上限数值仅为常见示例，不是校验白名单。
- `SpecType` 的 `basic` 含义、`PayType` 取值 `Serverless` 与 `ServerlessConfig` 触发条件的对应关系（见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)）。
- 实例资源 `Ref` 的返回值与 `Arn` 的可用性：资料未完整给出，核对口径见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)的输出对照。
- 未列出的 `DeployOption`、`ServerlessConfig` 子字段以官方属性定义为准，不凭字段名推断层级；`ServerlessConfig` 成员在增量更新时的可更新语义同样以官方属性定义为准。
- `DATASOURCE::KAFKA::Topics` 的 `CompactTopic` 完整日志清理语义、Topic 列表项取用方式，以及省略 `Topic` 或用数组、通配、空值查询多个 Topic 的能力均未在现有摘录中给出，以官方完整定义为准，不据字段名或返回值名推断。

## 易错边界

- 摘要或示例只给出部分取值时，称为常见示例，不能当作完整枚举或校验白名单；完整定义以[实例资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)、[消费组资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-consumergroup)、[实例数据源资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)与[Topic 数据源资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-topics)为准。
- 资料缺口未确认前，不要把猜测写成约束，也不要把官方已给出的定义继续列为缺口。
