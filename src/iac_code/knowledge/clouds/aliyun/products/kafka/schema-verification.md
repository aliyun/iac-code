# Kafka ROS schema 与字段边界核对

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：产品入口与专题未覆盖某字段、资料标注截断或未给出、需要确认字段属于创建资源还是只读数据源时，按本页核对官方 schema。适用于 `ALIYUN::KAFKA::Instance`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)）与 `DATASOURCE::KAFKA::Instance`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）。

## 官方查询优先级

1. 先读[产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)与对应专题（[创建与选型](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)、[部署网络](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)、[查询与接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)、[配置迁移](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md)）；已覆盖且无疑问的约束直接采用。
2. 未覆盖、标注截断或需要精确 schema 时，用 ROS/GetResourceType 查询，Type 分别取 `ALIYUN::KAFKA::Instance`、`DATASOURCE::KAFKA::Instance`，以返回的属性定义确认必填性、枚举、类型与嵌套层级。
3. 概念、计费与规格上限问题再查官方帮助文档，如[实例版本说明](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)。
4. ROS 属性语义与层级以 ROS 资源文档为准，不凭字段名或 Kafka OpenAPI/SDK 参数推断。

## 字段归属边界

- `ALIYUN::KAFKA::Instance` 的属性用于创建或更新实例；`DATASOURCE::KAFKA::Instance` 的 `InstanceId` 用于定位已有实例，返回值用于读取实例当前信息。两类资源的输入表与输出表不能互相搬用。
- `RefreshOptions` 属于数据源属性，不是实例资源属性；取值语义与陈旧输出排查见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。
- 接入点、网络位置与配置类输出的拼写差异见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)；创建与更新的字段约束见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)与[迁移 Kafka 实例配置并保护既有资源](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md)。

## 已知资料缺口

以下条目在现有摘录中截断或未给出，以官方完整定义为准，不据摘录推断缺失细节：

- Confluent 系列实例的额外创建限制（[实例资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)）。
- `IoMaxSpec` 完整规格取值与分区/Topic 上限完整表（[实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)）；创建专题中的规格与上限数值仅为常见示例，不是校验白名单。
- `SpecType` 的 `basic` 含义、`PayType` 取值 `Serverless` 与 `ServerlessConfig` 触发条件的对应关系（见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)）。
- 实例资源 `Ref` 的返回值；`Arn` 仅见于 GetResourceType 摘要，官方返回值表未列出，依赖前经 ROS/GetResourceType 确认（见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)）。
- 未列出的 `DeployOption`、`ServerlessConfig` 子字段以官方属性定义为准，不凭字段名推断层级；`ServerlessConfig` 成员在增量更新时的可更新语义同样以官方属性定义为准。

## 易错边界

- 摘要或示例只给出部分取值时，称为常见示例，不能当作完整枚举或校验白名单；完整定义以[实例资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)与[数据源资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)为准。
- 字段名相近不代表字段归属相同；创建资源、只读数据源、入参与输出须分别核对官方定义。
- 资料缺口未确认前，不要把猜测写成约束，也不要把官方已给出的定义继续列为缺口。
