# 查询 ROS schema 与校验模板

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：产品入口与专题未覆盖某字段、资料标注截断/未给出、需要精确 schema 才能确定取值与层级，或模板交付前需要校验时，按本页顺序查询与核对。适用于 `ALIYUN::KAFKA::Instance`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)）与 `DATASOURCE::KAFKA::Instance`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）。

## 查询顺序

1. 先读[产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)与对应专题（[创建与选型](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)、[部署网络](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)、[查询与接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)、[配置迁移](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md)）；已覆盖且无疑问的约束直接采用，避免重复 API 查询。
2. 未覆盖、标注截断或需要精确 schema 时，用 `aliyun_api_doc` 查询 ROS/GetResourceType，Type 分别取 `ALIYUN::KAFKA::Instance`、`DATASOURCE::KAFKA::Instance`，以返回的属性定义确认必填性、枚举、类型与嵌套层级。
3. 概念、计费与规格上限问题再查官方帮助文档，如[实例版本说明](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)。
4. ROS 属性语义与层级以 ROS 资源文档为准，不凭字段名或 Kafka OpenAPI/SDK 参数推断；schema 不可用时不得凭记忆杜撰字段语义。

## 瞬时故障的重试与降级

- 工具瞬时错误（如元数据 temporarily unavailable、DNS 解析失败）：短暂等待后原样重试同一调用一次。
- 仍失败则如实报告临时故障，降级为本地官方资料核对（产品入口、专题与已核实的官方摘要）；不得把临时不可用改判为 API 不支持，也不得据此删改字段。
- 降级不豁免确认义务：下方“已知资料缺口”中的条目依赖前仍必须完成官方确认，无法确认时在交付中明确说明未确认，不假定取值。

## ValidateTemplate 与本地兜底

- 云端校验可用时：用 ROS/ValidateTemplate 做模板语法校验，用 ROS/GetResourceType 核对目标资源 schema；瞬时不可用时按上节重试与降级，并明确说明未做云端校验。
- 本地兜底核对顺序：
  1. JSON 可解析；
  2. `ROSTemplateFormatVersion` 为 `"2015-09-01"`；
  3. 必填/条件必填、枚举、类型与嵌套路径逐项对照官方 schema 及入口、专题已核实的约束（如 `DeployType` 为 integer、`DiskType` 为 string，见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)）；
  4. `Ref` 目标逐项核对：只能是已声明资源、已声明参数或支持的 ROS 伪参数；
  5. `Fn::GetAtt` 目标逐项核对：形如 `["<资源逻辑ID>", "<属性名>"]`，资源须已声明，属性须在该资源类型的输出列表内；参数与伪参数不能作为被取属性的目标。两类引用的合法目标集合不同，须分别核对；
  6. 输出属性名与所属资源输出列表逐字一致（实例与数据源的拼写差异见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)）。
  7. 增量更新类模板另按[迁移 Kafka 实例配置并保护既有资源](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md)核对：对照原始模板仅请求字段变化，未请求的资源、参数、输出与官方标注不允许更新的字段原样保留。
- 此类核对只覆盖模板与字段层面，不代表库存、权限、部署或运行时健康已验证。

## 已知资料缺口（依赖前必查）

以下条目在现有摘录中截断或未给出，以官方完整定义为准，不据摘录推断缺失细节：

- Confluent 系列实例的额外创建限制（[实例资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)）。
- `IoMaxSpec` 完整规格取值与分区/Topic 上限完整表（[实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)）；创建专题中的规格与上限数值仅为常见示例，不是校验白名单。
- `SpecType` 的 `basic` 含义、`PayType` 取值 `Serverless` 与 `ServerlessConfig` 触发条件的对应关系（见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)）。
- `RefreshOptions` 各取值完整语义与默认值（[数据源资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）。
- 实例资源 `Ref` 的返回值；`Arn` 仅见于 GetResourceType 摘要，官方返回值表未列出，依赖前经 ROS/GetResourceType 确认（见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)）。
- 未列出的 `DeployOption`、`ServerlessConfig` 子字段以官方属性定义为准，不凭字段名推断层级；`ServerlessConfig` 成员在增量更新时的可更新语义同样以官方属性定义为准。

## 易错边界

- 把查询工具临时不可用当作“API 不支持”，或据此杜撰、删改字段，属于误判；应如实报告并降级。
- 摘要或示例只给出部分取值时，称为常见示例，不能当作完整枚举或校验白名单；完整定义以[实例资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)与[数据源资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)为准。
