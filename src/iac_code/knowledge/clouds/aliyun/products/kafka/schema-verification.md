# Kafka ROS schema 与字段边界核对

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：产品入口与专题未覆盖某字段、资料标注截断或未给出、需要确认字段属于创建资源还是只读数据源时，按本页核对官方 schema。适用于 `ALIYUN::KAFKA::Instance`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)）与 `DATASOURCE::KAFKA::Instance`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）。

## 官方查询优先级

1. 先按[产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)的资源选择与常用判断定位对应专题；入口与专题已覆盖且无疑问的约束直接采用，不重复查询，也不触发在线核验。
2. 未覆盖、标注截断或需要精确 schema 时，用 ROS/GetResourceType 查询，Type 分别取 `ALIYUN::KAFKA::Instance`、`DATASOURCE::KAFKA::Instance`，以返回的属性定义确认必填性、枚举、类型与嵌套层级。
3. 概念、计费与规格上限问题再查官方帮助文档，如[实例版本说明](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)。
4. ROS 属性语义与层级以 ROS 资源文档为准，不凭字段名或 Kafka OpenAPI/SDK 参数推断。
5. 检索失败的处理：在线检索或文档抓取出现域名解析、网络失败时不重复同一查询，改用本页与专题已核对的官方文档链接或第 2 步的 ROS/GetResourceType；接口返回“临时不可用”时短暂等待后重试一次，仍失败则停止在线核验，如实说明临时失败并使用已覆盖结论，不据此判定 API 不受支持，也不转向其他产品或通用模板页搜索 Kafka 字段，不臆造取值、必填性或层级。

## 字段归属边界

- `ALIYUN::KAFKA::Instance` 的属性用于创建或更新实例；`DATASOURCE::KAFKA::Instance` 的 `InstanceId` 用于定位已有实例，返回值用于读取实例当前信息。两类资源的输入表与输出表不能互相搬用。
- `RefreshOptions` 只属于数据源，不是实例资源属性；常用刷新结论见[产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)，完整排查顺序与接入点、网络位置、配置类输出的拼写差异见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。

## 已知资料缺口

以下条目在现有摘录中截断或未给出，以官方完整定义为准，不据摘录推断缺失细节：

- Confluent 系列实例的额外创建限制（[实例资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)）。
- `IoMaxSpec` 完整规格取值与分区/Topic 上限完整表（[实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)）；创建专题中的规格与上限数值仅为常见示例，不是校验白名单。
- `SpecType` 的 `basic` 含义、`PayType` 取值 `Serverless` 与 `ServerlessConfig` 触发条件的对应关系（见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)）。
- 实例资源 `Ref` 的返回值与 `Arn` 的可用性：资料未完整给出，核对口径见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)的输出对照。
- 未列出的 `DeployOption`、`ServerlessConfig` 子字段以官方属性定义为准，不凭字段名推断层级；`ServerlessConfig` 成员在增量更新时的可更新语义同样以官方属性定义为准。

## 易错边界

- 摘要或示例只给出部分取值时，称为常见示例，不能当作完整枚举或校验白名单；完整定义以[实例资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)与[数据源资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)为准。
- 资料缺口未确认前，不要把猜测写成约束，也不要把官方已给出的定义继续列为缺口。
