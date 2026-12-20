# 查询已有实例与获取接入点

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：复用栈外已有 Kafka 实例，或在创建实例后读取其属性（尤其是网络位置信息）时，声明 `DATASOURCE::KAFKA::Instance` 作只读查询（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）；随栈新建实例见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)。查询指定 Topic 的分区数与存储引擎见[核对已有 Topic 分区与存储引擎](knowledge://clouds/aliyun/products/kafka/kafka-query-topics.md)。

## 复用已有实例与同栈创建的选择

`InstanceId`（string，必填，允许更新）须绑定实例 ID 的来源参数或实例资源输出，不要用无关参数顶替；实例配置字段不是数据源输入。数据源模板只写定位实例的输入与读取返回值的输出。占位符替换为实际逻辑 ID 与参数名：

- 复用栈外实例：只声明数据源，不依赖模板内的实例资源：

  ```json
  "InstanceId": {"Ref": "<参数名>"}
  ```

- 同栈创建后查询：引用已声明 `ALIYUN::KAFKA::Instance` 的输出，ROS 据此建立“先实例、后查询”的依赖：

  ```json
  "InstanceId": {"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}
  ```

## 栈更新后的刷新决策与陈旧输出排查

适用于栈更新调整 `ALIYUN::KAFKA::Instance` 配置（如 `DiskSize`、`IoMaxSpec`）后，下游资源或栈输出经 `DATASOURCE::KAFKA::Instance` 读取仍旧值。`RefreshOptions`（string，可选，允许更新）取值仅 `Never`/`Always`，只决定是否重新查询，不验证实例配置变更或接入点等云端结果；完整定义见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)。按顺序核对：

1. 未写 `RefreshOptions` 或取 `Never`：栈更新不重新查询，旧值属预期而非实例故障；不要因此改 `InstanceId` 绑定，也不能把 `DiskSize`、`IoMaxSpec` 等实例配置搬进数据源 `Properties` 来“刷新”。
2. 确认本次栈更新确实请求了实例配置变更且结果正常，被读取属性须在下方输出列表内；数据源旧值不代表实例未更新。
3. 下游确需随栈更新读取最新配置时显式设为 `Always`，再次执行栈更新并复核输出；不需要刷新时保留默认。
4. 显式 `Always` 后仍不一致：不推断刷新失效，逐项核对 `Fn::GetAtt` 的逻辑 ID 与属性名是否属于数据源官方输出列表，再按官方定义与实例实际状态排查。

实例配置的最小变更、可更新字段与引用保护见[迁移 Kafka 实例配置并保护既有资源](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md)；本节只处理数据源刷新决策，不替代实例变更验证。

## 输出与命名对照

`Fn::GetAtt` 属性名必须与对应资源类型的输出列表逐字一致：

- 实例资源输出（官方返回值表）：`DomainEndpoint`、`Endpoint`、`InstanceId`、`Name`、`OrderId`、`SaslDomainEndpoint`、`SslDomainEndpoint`、`SslEndpoint`；`Arn` 仅见于 GetResourceType 摘要、官方返回值表未列出，本资源 `Ref` 的返回值资料也未给出，依赖前经 ROS/GetResourceType 确认。
- 数据源输出（[官方完整定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）：`AllConfig`、`AllowedList`、`CreateTime`、`DeployType`、`DiskSize`、`DiskType`、`DomainEndpoint`、`EipMax`、`EndPoint`、`ExpiredTime`、`InstanceId`、`InstanceName`、`IoMax`、`IoMaxSpec`、`MsgRetain`、`PaymentType`、`ResourceGroupId`、`SaslDomainEndpoint`、`ServiceVersion`、`SpecType`、`SslDomainEndpoint`、`SslEndPoint`、`Tags`、`TopicNumLimit`、`VSwitchId`、`VpcId`、`ZoneId`。

易错差异（取值时按对应资源字段名逐字书写）：

| 含义 | 实例资源 | 数据源 |
| --- | --- | --- |
| 默认接入点 IP | `Endpoint` | `EndPoint`（P 大写） |
| SSL 接入点 IP | `SslEndpoint` | `SslEndPoint`（P 大写） |
| 实例名称 | `Name` | `InstanceName` |
| 付费类型 | 入参 `PayType` | 输出 `PaymentType` |
| Topic 配额 | 入参 `TopicQuota` | 输出 `TopicNumLimit` |

上表是归属边界，不是别名映射：数据源输出不能搬进实例 `Properties` 当输入，实例属性也不能假定数据源必返回同名输出。绑定或输出错误时分别核对[实例资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)与[数据源资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)。

- `VpcId`、`VSwitchId`、`ZoneId` 仅在数据源输出中，对实例资源取这些属性无效；把实例所在网络传给其他资源时这样取值：

  ```json
  {"Fn::GetAtt": ["<数据源逻辑ID>", "VpcId"]}
  ```

- `OrderId`（订单 ID）仅在实例资源输出中，数据源侧没有；同栈创建时取订单号直接用实例资源。
- 数据源没有 `PartitionNum`、`ServerlessConfig` 输出；`TopicNumLimit` 是 Topic 数量上限而非分区数。核对 Topic 级分区数与存储引擎改用 `DATASOURCE::KAFKA::Topics`，见[核对已有 Topic 分区与存储引擎](knowledge://clouds/aliyun/products/kafka/kafka-query-topics.md)。

## 接入点选择

- 按接入方式取属性：默认接入点用域名 `DomainEndpoint`，SASL 用 `SaslDomainEndpoint`，SSL 用域名 `SslDomainEndpoint`；需要 IP 接入点时按上表拼写取值。
- 数据源输出 `ServiceVersion` 为已部署 Kafka 版本（文档列出 `0.10.2`、`2.2.0`）；`AllConfig` 为当前实例配置，`MsgRetain` 为消息保留时长，可用于核对[部署实例网络与初始配置](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)中的初始配置是否生效。

## 易错边界

接入点大小写差异见上表；输出字段须与上方官方列表逐字一致，列表内字段直接采用。仅列表外字段按[Kafka ROS schema 与字段边界核对](knowledge://clouds/aliyun/products/kafka/schema-verification.md)查官方文档或 ROS/GetResourceType，不凭记忆杜撰。
