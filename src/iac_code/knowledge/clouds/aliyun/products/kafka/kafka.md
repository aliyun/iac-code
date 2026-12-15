# 消息队列Kafka版（ApsaraMQ for Kafka）

消息队列Kafka版是阿里云托管的 Apache Kafka 消息队列服务，用于消息收发、日志收集、流式数据管道与异步解耦。ROS 原生模板按“是否新建实例”选择资源。

## 资源与专题导航

- `ALIYUN::KAFKA::Instance`（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)）：随栈新建并管理计费实例，删除栈释放实例；`DeletionForce` 控制是否连带删除 Topic/消费组。常规新建（VPC、非 Serverless、不立即部署）所需的必填、类型、枚举、双填判定、参数绑定与 `OrderId` 输出本页已列全，直接据此写模板，不必先读专题或联网抓 schema。按需展开：组合/更新边界、旧 `TopicQuota` 取值、完整规格与上限、可选能力读[创建专题](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)；创建后立即部署读[部署专题](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)；V3 系列预留容量与升降配读[Serverless 专题](knowledge://clouds/aliyun/products/kafka/kafka-serverless-capacity.md)。
- `DATASOURCE::KAFKA::Instance`（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）：按必填 `InstanceId` 只读查询已有实例的配置、接入点与网络位置，不创建/修改/承担生命周期。栈外实例由参数传入 `InstanceId`，同栈创建则引用实例资源的 `InstanceId` 输出，形成先创建后查询依赖；接法与输出命名见[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。

## 核心选型

- 网络：`DeployType` 唯一无条件必填（integer），不允许更新；`5`=VPC 实例，`4`=公网和 VPC 实例且必须同填 `EipMax`（1~160，允许更新）。仅内网收发选 5，无需公网流量。
- 版本与付费：`SpecType`（允许更新）取 `normal`（标准版高写）/`professional`（专业版高写）/`professionalForHighRead`（专业版高读），schema 另含 `basic`（含义未给出）；`PayType`（不允许更新）官方属性表列 `Hour`/`Month`，schema 另含 `PrePaid`/`PostPaid`/`Serverless`，两套命名并存，按枚举原文填写，勿自行换算改写。
- 磁盘：`DiskType` 为字符串 `"0"`（高效云盘）/`"1"`（SSD），不是整数，不允许更新；`DiskSize`（允许更新）500~96000 GB。
- 流量：`IoMax` 与 `IoMaxSpec` 至少填一项，同填以 `IoMaxSpec` 为准，推荐只填 `IoMaxSpec`；具体规格值查官方[实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)。
- 分区（沿用旧模板双填的判定）：`PartitionNum` 与 `TopicQuota` 至少填一项，推荐只填 `PartitionNum`；双填按官方旧 Topic 售卖模型校验等价——**不等价返回失败，等价才按 `PartitionNum` 购买**（[官方约束](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)）。无法确认等价时删去 `TopicQuota` 只留 `PartitionNum`；等价换算口径、与流量优先级的区别及其余组合/更新边界见[创建专题](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)。
- V3 系列（Serverless）创建必传 `ServerlessConfig`，预留容量不能经 ROS 栈更新原地修改，峰谷调整走控制台升降配/定时弹性。

## 关键操作判断

- 调用方明确绑定优先于推导命名：调用方为资源指定业务别名并要求由栈新建/配置（非只查询）时，该别名即资源逻辑 ID——新建用 `ALIYUN::KAFKA::Instance`、只读用 `DATASOURCE::KAFKA::Instance`——不要把别名改读成输出名或按类型名另造逻辑 ID。未单独指定的参数按「该逻辑 ID＋属性原名」命名，已显式命名的参数沿用原名，下游 `Ref`/`Fn::GetAtt` 引用同一逻辑 ID，不额外声明调用方未要求的输出。
- 条件必填仅三处：`DeployType=4` 时的 `EipMax`、V3 系列的 `ServerlessConfig`、启用 `DeployOption` 时的部署模式与交换机配置（交换机字段随系列变化，见[部署专题](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)）；流量与分区另各有一组“至少填一项”（见核心选型）。`VpcId`/`VSwitchId`/`ZoneId` 不是实例资源顶层输入或输出，网络位置写在 `DeployOption` 内或经数据源读取。
- 外部输入逐项绑定无默认值参数（[官方 Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）：必填靠不设置 `Default`，`Required` 只影响前端显示、不参与校验；业务限定取值（即使单一允许值）写参数 `AllowedValues`，成员类型与参数类型一致，属性经 `Ref` 引用、不硬编码。类型随属性定义：`DeployType`/`DiskSize`/`PartitionNum` 用 Number，`DiskType`/`IoMaxSpec`/`PayType`/`SpecType` 用 String，对象/列表用 Json。`Ref` 目标是参数名，属性名逐字取自 schema。`Description`/`AssociationProperty`/`AssociationPropertyMetadata` 只按调用方明确要求写入。
- 输出属性名逐字对照所属资源的返回值表：订单 ID 用实例资源 `Fn::GetAtt` 取 `OrderId`，实例 ID 取 `InstanceId`（[官方返回值表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)已列两者），不用 `Ref` 引用资源自身替代订单 ID。接入点/网络位置等其他输出与两类资源命名差异见[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。

## 资料查询与核对

- 已覆盖约束直接采用，不为复核它们联网抓取或检索文档，官方链接只作出处；专题按需只读相关篇。逻辑 ID/参数名/条件名逐项来自调用方约定，调用方显式给出的资源别名、专用参数名与条件名不得改写或重新解释。精确 schema、完整枚举或未覆盖条件查 ROS/GetResourceType 或官方资源页；属性语义与层级以 ROS 资源文档为准，不凭字段名或 Kafka OpenAPI/SDK 参数推断，不把 `DeployOption` 子字段/数据源输出升格为实例顶层属性。官方文档联网失败时据已覆盖约束作答并说明未联网核实，不据此判定字段或 API 不存在。
- Kafka OpenAPI（产品代号 alikafka）须显式指定版本 `2019-09-16`（[官方 API 门户](https://api.aliyun.com/product/alikafka)），缺省版本会报「No valid Alibaba Cloud API version」。
