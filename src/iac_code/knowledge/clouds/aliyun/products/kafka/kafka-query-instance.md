# 查询已有实例与获取接入点

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：复用栈外已有 Kafka 实例，或在创建实例后读取其属性（尤其是网络位置信息）时，声明 `DATASOURCE::KAFKA::Instance`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）。它只读查询单个实例，不创建、不修改实例，也不承担实例生命周期；随栈新建实例见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)。

## 复用已有实例与同栈创建的选择

`InstanceId`（string，必填，允许更新）按实例来源选择接法（占位符替换为实际逻辑 ID 与参数名）：

- 复用栈外实例：只声明数据源，`InstanceId` 由已声明参数传入，数据源不依赖模板内的实例资源：

  ```json
  "InstanceId": {"Ref": "<参数名>"}
  ```

- 同栈创建后查询：引用已声明 `ALIYUN::KAFKA::Instance` 的输出，ROS 据此建立“先实例、后查询”的依赖：

  ```json
  "InstanceId": {"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}
  ```

- `RefreshOptions`（string，可选，允许更新）：栈更新时数据源资源的刷新策略，默认值 `Never`。取 `Never` 时更新堆栈从不刷新数据源资源；取 `Always` 时更新堆栈始终刷新数据源资源（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）。

## 栈更新后的刷新决策与陈旧输出排查

适用于同一模板在栈更新时调整 `ALIYUN::KAFKA::Instance` 配置（如 `DiskSize` 磁盘容量、`IoMaxSpec` 流量规格），而下游资源或栈输出仍经 `DATASOURCE::KAFKA::Instance` 读取实例信息。刷新策略只决定栈更新时数据源是否重新查询，不代表实例配置变更已成功，也不用于推断接入点等其他云端结果。

- 决策：需要每次栈更新后读取实例最新信息时，在数据源属性中显式写 `RefreshOptions` 为 `Always`；不需要随栈更新刷新时保留默认 `Never`。官方定义仅给出这两个取值，不自行扩展。
- 排查“输出未随实例配置变化”时按顺序核对：
  1. 核对数据源是否显式设置 `RefreshOptions`。未写时为官方默认 `Never`，栈更新不会刷新数据源，输出停留在旧配置属于该策略下的预期现象；不要因此改 `InstanceId` 绑定，也不能把 `DiskSize`、`IoMaxSpec` 等实例配置搬进数据源 `Properties` 来“刷新”。
  2. 确认本次栈更新确实请求了实例配置变更且更新结果正常；被读取属性也须在数据源输出列表内（例如 `DiskSize`、`IoMaxSpec`；数据源没有 `PartitionNum`、`ServerlessConfig` 输出）。
  3. 下游确需读取新配置时，把 `RefreshOptions` 显式改为 `Always` 后再次执行栈更新并复核输出。
  4. 显式 `Always` 后仍不一致时，不要直接推断刷新失效；逐项核对 `Fn::GetAtt` 的逻辑 ID 与属性名是否属于数据源官方输出列表、实例更新是否成功，仍不一致时按官方定义与实例实际状态继续排查。
- 实例配置的最小变更、可更新字段与引用保护见[迁移 Kafka 实例配置并保护既有资源](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md)；本节只处理数据源刷新决策，不替代实例变更验证。

## 输出与命名对照

`Fn::GetAtt` 属性名必须与对应资源类型的输出列表逐字一致：

- 实例资源输出（官方返回值表）：`DomainEndpoint`、`Endpoint`、`InstanceId`、`Name`、`OrderId`、`SaslDomainEndpoint`、`SslDomainEndpoint`、`SslEndpoint`；GetResourceType 摘要另含 `Arn`，官方返回值表未列出，依赖前以 ROS/GetResourceType 确认。
- 数据源输出（[官方完整定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）：`AllConfig`、`AllowedList`、`CreateTime`、`DeployType`、`DiskSize`、`DiskType`、`DomainEndpoint`、`EipMax`、`EndPoint`、`ExpiredTime`、`InstanceId`、`InstanceName`、`IoMax`、`IoMaxSpec`、`MsgRetain`、`PaymentType`、`ResourceGroupId`、`SaslDomainEndpoint`、`ServiceVersion`、`SpecType`、`SslDomainEndpoint`、`SslEndPoint`、`Tags`、`TopicNumLimit`、`VSwitchId`、`VpcId`、`ZoneId`。

易错差异（取值时按对应资源字段名逐字书写）：

| 含义 | 实例资源 | 数据源 |
| --- | --- | --- |
| 默认接入点 IP | `Endpoint` | `EndPoint`（P 大写） |
| SSL 接入点 IP | `SslEndpoint` | `SslEndPoint`（P 大写） |
| 实例名称 | `Name` | `InstanceName` |
| 付费类型 | 入参 `PayType` | 输出 `PaymentType` |
| Topic 配额 | 入参 `TopicQuota` | 输出 `TopicNumLimit` |

上表是字段归属边界，不是别名映射：数据源输出用于读取，不能搬进实例资源的 `Properties` 当输入；实例资源属性用于创建或更新，不能假定数据源必返回同名输出。出现绑定或输出错误时，分别核对[实例资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)与[数据源资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)。

- 实例配置更新后，先按[迁移 Kafka 实例配置并保护既有资源](knowledge://clouds/aliyun/products/kafka/kafka-update-instance.md)核实哪些字段允许更新、哪些数据源输出会反映被改字段，再按上方刷新决策判断栈更新时是否重新查询。

- `VpcId`、`VSwitchId`、`ZoneId` 仅在数据源输出中，对实例资源取这些属性无效；把实例所在网络传给其他资源时这样取值：

  ```json
  {"Fn::GetAtt": ["<数据源逻辑ID>", "VpcId"]}
  ```

- `OrderId`（订单 ID）仅在实例资源输出中，数据源侧没有；同栈创建时取订单号直接用实例资源。

## 接入点选择

- 默认接入点：域名 `DomainEndpoint`，IP `Endpoint`/`EndPoint`。
- SASL 接入点：域名 `SaslDomainEndpoint`。
- SSL 接入点：域名 `SslDomainEndpoint`，IP `SslEndpoint`/`SslEndPoint`。
- 数据源输出 `ServiceVersion` 为已部署 Kafka 版本（文档列出 `0.10.2`、`2.2.0`）；`AllConfig` 为当前实例配置，`MsgRetain` 为消息保留时长，可用于核对[部署实例网络与初始配置](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)中的初始配置是否生效。

## 易错边界

- 接入点拼写差一个大小写就会取不到属性；先确认属性属于哪类资源的输出列表。
- 栈更新改了实例配置后，不要把数据源输出停留在旧值直接当作实例未更新；默认 `RefreshOptions` 为 `Never`，先核对刷新策略再检查实例状态。
- 数据源输出字段须可追溯到上方官方输出列表；列表外的字段查官方文档或 ROS/GetResourceType，不凭记忆杜撰，字段边界与已知缺口见[Kafka ROS schema 与字段边界核对](knowledge://clouds/aliyun/products/kafka/schema-verification.md)。
