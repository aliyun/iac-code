# 查询已有实例与获取接入点

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：需要用 `DATASOURCE::KAFKA::Instance` 读取栈外或同栈实例的属性、网络位置与接入点（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）。若只需资源类型、必填 `InstanceId` 与 `VpcId` 输出，入口资源条目已给，可直接落值；判断已有实例是否适合复用见[复用专题](knowledge://clouds/aliyun/products/kafka/kafka-reuse-instance.md)。

## 数据源输入与来源

`InstanceId`（string，必填，允许更新）按实例来源选择接法（占位符替换为实际逻辑 ID 与参数名）：

- 复用栈外实例：只声明数据源，`InstanceId` 由无默认值 String 参数传入（绑定与类型见[外部输入专题](knowledge://clouds/aliyun/products/kafka/kafka-external-input-binding.md)），不依赖模板内的实例资源：

  ```json
  "InstanceId": {"Ref": "<参数名>"}
  ```

- 同栈创建后查询：引用 `ALIYUN::KAFKA::Instance` 的输出，ROS 据此建立“先实例、后查询”的依赖：

  ```json
  "InstanceId": {"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}
  ```

- `RefreshOptions`（可选，允许更新）：栈更新时是否重新读取，[官方属性表](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)列 `Never`（默认值，从不刷新）/`Always`（始终刷新），与 schema AllowedValues 一致；只决定是否重新读取，不修改实例。

## 输出与命名对照

`Fn::GetAtt` 属性名须与所属资源类型的输出列表逐字一致：

- 实例资源输出（[官方返回值表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)）：`DomainEndpoint`、`Endpoint`、`InstanceId`、`Name`、`OrderId`、`SaslDomainEndpoint`、`SslDomainEndpoint`、`SslEndpoint`；`Arn` 仅见 GetResourceType 摘要，依赖前以 ROS/GetResourceType 确认。
- 数据源输出（[官方完整定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）：`AllConfig`、`AllowedList`、`CreateTime`、`DeployType`、`DiskSize`、`DiskType`、`DomainEndpoint`、`EipMax`、`EndPoint`、`ExpiredTime`、`InstanceId`、`InstanceName`、`IoMax`、`IoMaxSpec`、`MsgRetain`、`PaymentType`、`ResourceGroupId`、`SaslDomainEndpoint`、`ServiceVersion`、`SpecType`、`SslDomainEndpoint`、`SslEndPoint`、`Tags`、`TopicNumLimit`、`VSwitchId`、`VpcId`、`ZoneId`。

接入点与易错命名差异（按对应资源字段名逐字书写）：

| 含义 | 实例资源 | 数据源 |
| --- | --- | --- |
| 默认接入点 IP | `Endpoint` | `EndPoint`（P 大写） |
| SSL 接入点 IP | `SslEndpoint` | `SslEndPoint`（P 大写） |
| 实例名称 | `Name` | `InstanceName` |
| 付费类型 | 入参 `PayType` | 输出 `PaymentType` |
| Topic 配额 | 入参 `TopicQuota` | 输出 `TopicNumLimit` |

- 域名接入点两类资源同名：默认 `DomainEndpoint`、SASL `SaslDomainEndpoint`、SSL `SslDomainEndpoint`。SASL 的 IP 接入点与 VPC 网络 SASL 接入点不在数据源输出列表内（alikafka GetInstanceList 有 `SaslEndPoint`、`VpcSaslDomainEndpoint`/`VpcSaslEndPoint`），需要时经 API 或控制台读取，不要对数据源取这些属性。
- `ServiceVersion` 为已部署 Kafka 版本，官方返回值说明列 `0.10.2`、`2.2.0`（非完整枚举）；`AllConfig` 为当前实例配置、`MsgRetain` 为消息保留时长（单位小时，见 GetInstanceList），用于核对[部署实例网络与初始配置](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)的初始配置是否生效；控制台升降配或定时弹性后也用 `AllConfig` 核对实际预留容量，见[调整 Serverless 实例预留容量](knowledge://clouds/aliyun/products/kafka/kafka-serverless-capacity.md)。
- `VpcId`/`VSwitchId`/`ZoneId` 仅在数据源输出中，对实例资源取这些属性无效，也不是实例顶层创建输入（网络配置在 `DeployOption` 子对象内，见部署专题）。把实例所在网络传给其他资源时这样取值：

  ```json
  {"Fn::GetAtt": ["<数据源逻辑ID>", "VpcId"]}
  ```

- `OrderId`（订单 ID）仅在实例资源输出中，数据源侧没有。

## 易错边界

- 接入点拼写差一个大小写就取不到属性；输出字段须可追溯到上方官方输出列表，先确认属于哪类资源，列表外字段（含 GetInstanceList 的 API 字段）查官方文档或 ROS/GetResourceType，不凭记忆杜撰。
- 数据源输入只有 `InstanceId` 与 `RefreshOptions`：把 `DeployType`、`DiskType`、`PayType` 等实例创建属性写进数据源 `Properties` 属于误用另一资源的输入，不会生效；输入边界见上。
