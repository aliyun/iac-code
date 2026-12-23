# 部署实例网络与初始配置

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：希望 `ALIYUN::KAFKA::Instance` 创建后立即完成部署时，在创建属性中填写 `DeployOption`（map），此时部署模式与交换机配置必填。以既有实例 `AllConfig` 为来源写初始配置时，先按[迁移既有实例配置到新建栈管实例](knowledge://clouds/aliyun/products/kafka/kafka-config-migration.md)逐项核对键名、层级与格式。`DeployOption` 在官方属性表中标记为不允许更新，初始部署配置须创建前规划。字段定义以[官方资源定义的 DeployOption 属性](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)为准。

## 部署模式与网络依赖

- `DeployModule`（`DeployOption` 内必填）：`vpc`=VPC 实例的部署模式，`eip`=公网和 VPC 实例的部署模式，须与实例的 `DeployType` 形态对应。
- V2、V3 系列须填 `DeployOption.VSwitchIds` 列表。V3（Serverless）不支持单值 `VSwitchId`。Confluent 至少填 `VSwitchIds` 和 `VSwitchId` 之一，两者同时提供时优先采用列表。官方属性表将单值标为必填，实际应结合系列说明和目标地域 ROS [GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype) 的 `DeployOption.Schema` 核对。
- 依赖顺序：引用的交换机、VPC 须已存在，或在同一模板中声明并先于实例可用；通过 `Ref`/`Fn::GetAtt` 引用同栈网络资源即可建立依赖。
- `VpcId`、`ZoneId`（`DeployOption` 子字段）可选；`SecurityGroup` 不指定时由消息队列Kafka版自动配置安全组。
- `IsEipInner`：是否支持 EIP，默认 false，取值必须与实例类型一致——公网和 VPC 实例为 true，VPC 实例为 false。

## 跨可用区部署与磁盘加密

- `CrossZone`：是否跨可用区部署，默认 true。单可用区部署在可用区级故障时存在服务完全不可用与数据丢失风险；多可用区（3AZ）部署可避免该风险，关键业务建议多可用区，差异见[实例版本说明](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)。
- `SelectedZones`：二维数组 [主可用区候选集合, 备可用区候选集合]；同一集合内多个可用区表示任选其一、无优先级。支持自定义 code（`zone{可用区}`）与标准 code（`cn-RegionID-{可用区}`），如 `[["zoneh","zonef"],["zonek"]]`。不跨可用区时仍须传两个数组，第二个为空 `[]`，如 `[["zonek"],[]]`。
- `IsForceSelectedZones`：是否强制部署在所选可用区。
- `KMSKeyId`：传入同地域的 KMS 云盘加密密钥 ID 即开启实例磁盘加密，密钥 ID 可在密钥管理服务控制台查看或创建。加密开启后无法关闭；系统会自动检查服务关联角色 `AliyunServiceRoleForAlikafkaInstanceEncryption`，不存在时自动创建。

## 初始配置 Config、版本与账号

`Config` 为部署实例的初始配置对象，必须是有效的 JSON 字符串；常用键（完整定义见官方文档）：

- `enable.acl`：是否开启 ACL，默认 false。
- `enable.vpc_sasl_ssl`：是否开启 VPC 传输加密，默认 false；开启时必须同时开启 ACL。
- `kafka.log.retention.hours`：磁盘容量充足时消息最长保留时间，24~480 小时，默认 72；磁盘水位达到 85% 时会提前删除旧消息以保可用性——排查“消息提前丢失”先看磁盘水位。
- `kafka.message.max.bytes`：可收发消息最大值，1,048,576~10,485,760 字节，默认 1,048,576；修改前确认与生产、消费客户端相应配置匹配。
- `ServiceVersion`：部署的 Kafka 版本，数据源文档列出的取值如 `0.10.2`、`2.2.0`；完整取值以官方定义为准。
- `Username`/`Password`：仅公网和 VPC 实例支持，配合 `IsSetUserAndPassword`（默认 false）设置新用户名密码；长度均 8~40 字符，用户名可含英文字母和数字，密码须同时含大写字母、小写字母和数字。
- `Notifier`、`UserPhoneNum`：预警联系人与其手机号码（字符串），可选。

## 易错边界

- 网络位置字段层级：`VSwitchId`、`VSwitchIds`、`VpcId`、`ZoneId` 只能写在 `DeployOption` 内，把它们当实例顶层属性传入属于无效属性（误用子对象输入作为资源输入）；资源顶层必填属性仅 `DeployType`。
- 交换机字段随实例系列变化：V2/V3 系列漏填 `VSwitchIds` 会导致创建失败；Confluent 两者都填时以 `VSwitchIds` 为准，不要跨系列套用规则。
- `IsEipInner` 与 `DeployType` 不一致（如 VPC 实例设 true）属于配置错误。
- 磁盘加密开启后不可关闭；消息保留时长受磁盘水位影响，容量规划见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)。
- 未列出的 `DeployOption` 子字段以官方属性定义为准，不凭字段名推断层级。
