# 创建与选型 Kafka 实例

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：需要随栈新建实例、由 ROS 管理其生命周期时声明 `ALIYUN::KAFKA::Instance`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)）。创建即产生费用，删除栈会释放实例；只是读取已有实例的配置或接入点时不要重复创建计费资源，改用数据源，见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。

## 选型顺序与关键约束

以下约束已对照官方资源文档与 GetResourceType 属性摘要核实；“不允许更新”指栈更新时不能原地修改，须创建前规划：

- 顶层必填仅 `DeployType`：官方顶层属性表没有 `VSwitchId`、`VpcId`、`ZoneId` 行。网络配置属 `DeployOption` 子对象（启用创建后立即部署时才条件必填，见[部署专题](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)）；数据源输出同名字段不代表可作创建输入，不要把它们补成顶层必填。
- 网络形态 `DeployType`（integer，必填，不允许更新）：`4`=公网和 VPC 实例，`5`=VPC 实例（AllowedValues [4, 5]）。取 `4` 时必须同时指定 `EipMax`（公网流量，取值 1~160，允许更新）；取 `5` 不需要公网流量。Confluent 系列实例存在额外创建限制，资料截断，创建前查官方资源文档，不凭记忆补全。「不允许更新」指 ROS 栈更新路径；[升降配管理](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/user-guide/lifting-and-distribution-management)页另列升配支持将 VPC 实例变更为公网/VPC 实例（前提「服务中」），适用系列与入口以控制台为准，该变更不回写 ROS 模板。
- 版本 `SpecType`（允许更新）：`normal`=标准版（高写版）、`professional`=专业版（高写版）、`professionalForHighRead`=专业版（高读版）；schema 枚举另含 `basic`，其含义未在资料中给出，使用前以官方定义为准。
- 付费 `PayType`（不允许更新）：schema AllowedValues 为 `Hour`、`Month`、`PrePaid`、`PostPaid`、`Serverless`，两套命名写法并存（官方示例用 `Hour`），按枚举原文填写，不要自行换算或改写。
- 磁盘：`DiskType` 为字符串枚举 `"0"`（高效云盘）、`"1"`（SSD），不是整数，且不允许更新；`DiskSize` 取值 500~96,000，单位 GB，允许更新。
- 流量：`IoMax`（流量峰值，不推荐）与 `IoMaxSpec`（流量规格，推荐）至少指定其一，两者均允许更新；同时指定时以 `IoMaxSpec` 为准，建议只填 `IoMaxSpec`。常见示例规格值如 `alikafka.hw.2xlarge`（官方资源文档示例取值，不是完整枚举）；完整规格取值查官方资源文档及[实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)。
- 分区：`PartitionNum`（推荐，允许更新）与 `TopicQuota`（不推荐，取值 50~79，允许更新）必须选填其一，建议只填分区数；两者同填时按旧 Topic 售卖模型校验是否等价，不等价则创建失败，等价则按分区数购买。
- Serverless（V3 系列）：创建 V3 系列实例时 `ServerlessConfig` 必传；成员 `ReservedPublishCapacity`（预留发送流量规格，整数，最低 60）与 `ReservedSubscribeCapacity`（预留消费流量规格，整数，最低 20）均必填，且均不允许经 ROS 栈更新原地修改；峰谷调整走控制台升降配或定时弹性，无需重建实例。逐字段更新结论、中英文资源页标注冲突的采信规则、替换更新风险及生效条件见[调整 Serverless 实例预留容量](knowledge://clouds/aliyun/products/kafka/kafka-serverless-capacity.md)。`PayType` 取值 `Serverless` 与该条件的对应关系以官方文档为准。

## 规格与分区/Topic 上限的联动

分区与 Topic 上限随流量规格和版本变化，选型时对照[官方实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)。常见示例（非完整表）：`alikafka.hw.2xlarge` 在标准版（高写）规格表中分区数上限为 1000。完整上限与计费口径以官方规格表为准，不要把示例数值当作校验白名单。

## 按需启用的可选能力

仅在业务需要时写入，不必主动补齐默认值：

- `DeletionForce`（允许更新）：默认 false；true 表示删除实例前先删除该实例下所有 Topic 与消费组，属破坏性操作，需要连数据一起清理时才显式开启。
- `OpenConnector`：是否开启 Kafka Connector，默认 false，不允许更新。
- `Tags`：最多 20 项；`Key` 必填（1~128 字符），`Value` 可选（0~128 字符）；均不能以 `aliyun`、`acs:` 开头，不能包含 `http://` 或 `https://`。
- 创建后立即部署与初始配置见[部署实例网络与初始配置](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)。

## 资源依赖与输出

- 启用 `DeployOption` 时依赖 VPC、交换机等网络资源先可用，系列差异见[部署专题](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)。
- 输出经 `Fn::GetAtt` 获取：`OrderId`（订单 ID）仅在实例资源输出列表中；`Arn` 仅见于 GetResourceType 摘要，官方文档返回值表未列出，依赖前以 ROS/GetResourceType 确认。摘要未给出本资源 `Ref` 的返回值，依赖前同样经官方 schema 确认；需要订单 ID 时用 `Fn::GetAtt` 取 `OrderId`，不要用 `Ref` 引用资源自身替代——不能假定 `Ref` 返回订单 ID。接入点与实例属性输出的完整列表及两类资源的命名差异见[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。

## 参数绑定与取值约束的表达

把实例属性交给调用方传入时，约束写在参数上而不是资源属性里（[官方 Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）：

- 外部输入逐项绑定无默认值的参数：ROS 参数必填由「不设置 `Default`」保证（无默认值且未传值时 ROS 报错）；`Required` 仅影响控制台前端显示、不参与参数校验，不要靠 `Required: true` 表达必填或据此推断校验行为。
- `AllowedValues` 是 Parameters 语法字段（官方定义「包含参数允许取值的列表」），不是资源属性字段。调用方把枚举属性限定为业务取值子集时——即使只剩单一允许值——限制写入对应参数的 `AllowedValues`，资源属性经 `Ref` 引用该参数；不要改用字面量常量替代参数绑定，字面量无法承载 `AllowedValues`，也会丢失外部输入与属性的绑定关系。适用于 `DeployType`、`PayType`、`SpecType`、`DiskType` 等枚举字段。
- 参数类型跟随资源属性定义，不凭字段名或取值外观猜测：`DeployType`、`DiskSize`、`PartitionNum` 为整数，用 Number；`DiskType`、`IoMaxSpec`、`PayType`、`SpecType` 为字符串，用 String（`DiskType` 是字符串枚举 "0"/"1"，勿用 Number）。`AllowedValues` 成员的类型与参数类型一致（integer 属性用数值，string 属性用带引号的字符串）。

## 易错边界

- 类型陷阱：`DeployType` 是 integer（4/5），`DiskType` 是 string（"0"/"1"），勿混淆类型与取值形式。
- 层级陷阱：`VSwitchId`/`VSwitchIds` 是 `DeployOption` 子字段，`VpcId`/`ZoneId` 见于数据源输出与 `DeployOption` 子表，均不是实例资源顶层属性；写属性前先确认它属于哪一层、哪类资源。
- 不允许更新的属性（`DeployType`、`DiskType`、`PayType`、`OpenConnector`、`ServerlessConfig` 预留容量成员、`DeployOption` 整体）无法原地修改，创建前规划到位；“不允许更新”不代表调整预留容量必须重建实例，在线调整路径见[调整 Serverless 实例预留容量](knowledge://clouds/aliyun/products/kafka/kafka-serverless-capacity.md)。
- 示例规格值与部分列出的枚举不能当作完整校验白名单；未覆盖的约束查官方资源文档或 ROS/GetResourceType。
