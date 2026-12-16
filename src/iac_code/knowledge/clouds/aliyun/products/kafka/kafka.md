# 消息队列Kafka版（ApsaraMQ for Kafka）

消息队列Kafka版是阿里云托管的 Apache Kafka 消息队列服务，用于消息收发、日志收集、流式数据管道与异步解耦。ROS 原生模板按“是否新建实例”选择资源。

## 资源与专题导航

- `ALIYUN::KAFKA::Instance`（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)）：随栈新建并管理计费实例，删除栈释放实例；`DeletionForce` 控制是否连带删除 Topic/消费组。常规新建（VPC、非 Serverless、不立即部署）的必填/类型/枚举/双填/绑定与 `OrderId` 见下文；组合/更新边界、旧 `TopicQuota`、完整规格与可选能力见[创建专题](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)；创建后立即部署见[部署专题](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)；V3 系列预留容量与升降配见[Serverless 专题](knowledge://clouds/aliyun/products/kafka/kafka-serverless-capacity.md)。
- `DATASOURCE::KAFKA::Instance`（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）：按 `InstanceId` 只读查询单个已有实例，不创建/修改/承担生命周期。输入仅 `InstanceId`（String，必填、允许更新）与可选 `RefreshOptions`；输出含部署形态、网络位置、规格配额、付费到期与接入点。栈外实例由参数传入 `InstanceId`；同栈创建引用实例资源 `InstanceId` 输出，形成先创建后查询依赖。复用判定、输出命名与接法见[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。

## 核心选型

- 网络：`DeployType` 是唯一无条件必填属性（integer，不允许更新）；`DiskSize`/`DiskType`/`IoMaxSpec`/`PartitionNum`/`PayType`/`SpecType` 官方属性表均标可选，补齐必填不含它们与未触发条件的 `EipMax`/`ServerlessConfig`/`DeployOption`。`5`=VPC 实例，`4`=公网和 VPC 实例且必须同填 `EipMax`（1~160，允许更新）。仅内网收发选 5。
- 版本与付费：`SpecType`（允许更新）取 `normal`（标准版高写）/`professional`（专业版高写）/`professionalForHighRead`（专业版高读），schema 另含 `basic`（含义未给出）；`PayType`（不允许更新）官方属性表列 `Hour`/`Month`，schema 另含 `PrePaid`/`PostPaid`/`Serverless`，按枚举原文填写，勿自行换算。
- 磁盘：`DiskType` 为字符串 `"0"`（高效云盘）/`"1"`（SSD），不是整数，不允许更新；`DiskSize`（允许更新）500~96000 GB。
- 流量：`IoMax` 与 `IoMaxSpec` 至少填一项，同填以 `IoMaxSpec` 为准，推荐只填 `IoMaxSpec`；规格值查官方[实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)。
- 分区：`PartitionNum` 与 `TopicQuota` 至少填一项，推荐只填 `PartitionNum`；双填按官方旧 Topic 售卖模型校验等价——**不等价返回失败，等价才按 `PartitionNum` 购买**（[官方约束](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)）。无法确认等价时删去 `TopicQuota`；换算口径与更新边界见[创建专题](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)。
- V3 系列（Serverless）创建必传 `ServerlessConfig`，预留容量不能经 ROS 栈更新原地修改，峰谷调整走控制台升降配/定时弹性。

## 复用既有实例还是新建

复用栈外实例前先只读查询，逐项对照应用声明的接入、规格配额与生命周期需求；字段级判定、核实入口与不可推断项见[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。

| 核对维度 | 数据源输出 | 复用前提 |
| --- | --- | --- |
| 接入与网络 | `DeployType`、`EipMax`、`VpcId`、`VSwitchId`、`ZoneId` | 接入形态满足；网络位置一致或互通已核实 |
| 规格与配额 | `SpecType`、`IoMaxSpec`/`IoMax`、`TopicNumLimit`、`DiskSize`、`MsgRetain`、`ServiceVersion` | 版本兼容；流量/Topic/磁盘/保留窗口达标 |
| 付费与到期 | `PaymentType`、`ExpiredTime`、`CreateTime` | 覆盖运行周期，续费责任明确 |
| 接入点与访问控制 | 接入点（命名见查询专题）、`AllConfig`、`AllowedList`、`ResourceGroupId`、`Tags` | 协议、ACL/白名单与归属已核实 |

硬项满足、配额达标、生命周期覆盖，且连通/鉴权/余量已另行核实→复用（只留数据源，删栈不释放栈外实例）；硬项冲突且无变更路径、上限不足且无法升配，或到期早于运行周期且无法续费→转新建 `ALIYUN::KAFKA::Instance`；需求未声明、输出未覆盖或语义不明→需额外核实后再定。查询不创建/修改实例，输出不能单独证明连通性或容量充足。

## 关键操作判断

- 资源类型不可互换：要求栈新建/配置用 `ALIYUN::KAFKA::Instance`，只读查询用 `DATASOURCE::KAFKA::Instance`。Kafka 两类资源短名同为 `Instance`，同栈并用须不同逻辑 ID；逻辑 ID 由调用方指定，不是输出名。下游 `Ref`/`Fn::GetAtt` 须指向同一逻辑 ID 与所属资源支持的属性，不能把数据源输出名当创建入参，详见[创建专题](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)与[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。
- 条件必填仅三处：`DeployType=4` 的 `EipMax`、V3 系列的 `ServerlessConfig`、启用 `DeployOption` 时的部署模式与交换机配置（字段随系列变化，见[部署专题](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)）；流量与分区各有一组“至少填一项”。`VpcId`/`VSwitchId`/`ZoneId` 不是实例顶层输入或输出，网络位置写在 `DeployOption` 内或经数据源读取。
- 外部输入经 `Ref` 绑定无默认值参数（[官方 Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）；业务限定取值写参数 `AllowedValues`，成员类型与参数类型一致。类型随属性定义：`DeployType`/`DiskSize`/`PartitionNum` 用 Number，`DiskType`/`IoMaxSpec`/`PayType`/`SpecType`/`InstanceId` 用 String，对象/列表用 Json。参数与引用边界见[创建专题](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)。
- 输出属性名逐字对照所属资源返回值表：订单 ID 用实例资源 `Fn::GetAtt` 取 `OrderId`，实例 ID 取 `InstanceId`（[官方返回值表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)），不用 `Ref` 引用资源自身替代订单 ID。接入点/网络位置等输出与两类资源命名差异见[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。

## 属性依据与核对入口

- 属性语义、层级与更新标记以 ROS 资源文档为准：常规新建的字段、类型、枚举与输出名按本页与创建/查询专题所引官方资源页落值；未覆盖的精确 schema、完整枚举或条件再查官方资源页或 ROS/GetResourceType，不凭字段名或 Kafka OpenAPI/SDK 参数推断，不把 `DeployOption` 子字段/数据源输出升格为实例顶层属性。
- Kafka OpenAPI（产品代号 alikafka）须显式指定版本 `2019-09-16`（[官方 API 门户](https://api.aliyun.com/product/alikafka)），缺省版本会报「No valid Alibaba Cloud API version」。
