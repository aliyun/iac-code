# 消息队列Kafka版（ApsaraMQ for Kafka）

消息队列Kafka版是阿里云托管的 Apache Kafka 消息队列服务，用于消息收发、日志收集、流式数据管道与异步解耦。模板设计按决策先后：先区分只读查询、复用核对与随栈新建；确认新建后，再依次落定系列与付费、网络与公网、流量/磁盘/分区、是否创建即部署。

## 工具选择

- `ALIYUN::KAFKA::Instance`（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)）：随栈新建并管理计费实例，删除栈释放实例；`DeletionForce` 控制是否连带删除 Topic/消费组。创建路径、字段组合与更新边界见[创建专题](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)；分区/Topic 二选一、双填与上限见[分区规格专题](knowledge://clouds/aliyun/products/kafka/kafka-partition-topic-quota.md)；创建即部署见[部署专题](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)；V3 预留容量与升降配见[Serverless 专题](knowledge://clouds/aliyun/products/kafka/kafka-serverless-capacity.md)。
- `DATASOURCE::KAFKA::Instance`（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）：按 `InstanceId`（String，必填）只读查询单个已有实例，不创建、修改或接管生命周期；另一个输入仅可选 `RefreshOptions`。常用输出包括 `VpcId`、`VSwitchId`、`ZoneId`、`DeployType`、`SpecType`、`IoMaxSpec`、`TopicNumLimit`、`PaymentType`、`ExpiredTime` 与接入点，可供复用核对；读取 VPC 位置用 `{"Fn::GetAtt":["<数据源逻辑ID>","VpcId"]}`。完整输出与命名差异见[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)；是否适合复用见[复用专题](knowledge://clouds/aliyun/products/kafka/kafka-reuse-instance.md)。
- 本页与专题未覆盖的精确 schema、完整枚举或冲突，以官方资源页或 ROS/GetResourceType 为准。
- 属性语义、层级与更新标记以 ROS 资源文档为准，不凭字段名或 Kafka OpenAPI/SDK 参数推断，不把 `DeployOption` 子字段/数据源输出升格为实例顶层属性。

## 核心选型（按决策先后）

| 步骤 | 条件与结论 | 唯一查阅位置 |
| --- | --- | --- |
| 1 只读查询、复用或新建 | 只读查询已有实例且不接管生命周期→`DATASOURCE::KAFKA::Instance`；要求随栈新建/配置或删栈释放→`ALIYUN::KAFKA::Instance`；复用前硬冲突且无变更路径、上限不足且无法升配、到期早于运行周期且无法续费→转新建；需求未声明或输出未覆盖→先核实 | 只读：本页；复用核对：[复用专题](knowledge://clouds/aliyun/products/kafka/kafka-reuse-instance.md)；新建：[创建专题](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md) |
| 2 系列与付费 | 先定 `SpecType`，再定 `PayType`；V3（Serverless）必传 `ServerlessConfig` 并规划预留容量；Confluent 限制查官方资源定义 | [创建专题](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)；V3 预留容量：[Serverless 专题](knowledge://clouds/aliyun/products/kafka/kafka-serverless-capacity.md) |
| 3 网络与公网 | 仅内网收发选 `DeployType=5`；需公网选 `4` 并填 `EipMax` | [创建专题](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md) |
| 4 流量、磁盘与分区 | 流量与分区各至少填一项，推荐 `IoMaxSpec` 与 `PartitionNum`，磁盘按 `DiskType`/`DiskSize`；双填、旧字段与上限另读专题 | [创建专题](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)；双填/旧字段/上限：[分区规格专题](knowledge://clouds/aliyun/products/kafka/kafka-partition-topic-quota.md)；完整规格：[官方实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions) |
| 5 创建即部署 | 不立即部署不填 `DeployOption`；创建即部署必填部署模式与交换机配置 | [部署专题](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md) |

## 关键操作判断

- 类型名逐字照抄：`Resources` 的 `Type` 使用官方类型名与大小写——随栈新建写 `ALIYUN::KAFKA::Instance`，只读查询写 `DATASOURCE::KAFKA::Instance`（官方定义见上方资源条目）；不要把短名 `Instance` 改写成全大写或其他变体，也不要凭产品名改拼类型段。
- 资源逻辑 ID 判读：绑定句「A 对应 Kafka 的 Instance」或「A 对应 KAFKA 产品的 Instance」中，`对应`前的 `A` 是资源逻辑 ID，即使形似导出、输出、结果也不改判；`Instance` 只是类型短名。`Resources` 键、参数前缀、`Ref`/`Fn::GetAtt` 与条件目标都跟随 `A`，`Outputs` 键另取调用方指定的输出名；`Export`/`Description` 等输出元数据仅在调用方明确要求时写入；同栈两类 `Instance` 须不同逻辑 ID。
- 当前官方顶层无条件必填仅 `DeployType`；条件必填仅三处：`DeployType=4` 的 `EipMax`、V3 系列的 `ServerlessConfig`、启用 `DeployOption` 时的部署模式与交换机；流量与分区各有一组「至少填一项」。不能把数据源输出名当创建入参，两类资源的输出命名差异见[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。
- 外部输入经 `Ref` 绑定无默认值参数（[官方 Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。调用方列出属性名或要求「另传」只指定资源属性，不等于已为参数命名；只有明确写出「参数 X」或「参数名为 X」时，`X` 才是独立参数名。未被明确命名的属性参数按「资源逻辑 ID+属性原名」无分隔符拼接，下游 `Ref` 同名使用；参数名恰与属性名相同，通常是漏了逻辑 ID 前缀。示例：逻辑 ID `A`、属性 `Foo` 未给参数名→`AFoo`；调用方明确写「参数 `Bar` 传入 `Foo`」→`Bar`。`Required` 仅影响控制台前端必填标识，不参与模板参数校验，调用方未要求时不额外写该元数据。业务限定取值写参数 `AllowedValues`，成员类型与参数类型一致。类型随属性定义：`DeployType`/`DiskSize`/`PartitionNum` 用 Number，`DiskType`/`IoMaxSpec`/`PayType`/`SpecType`/`InstanceId` 用 String，对象/列表用 Json。
- 输出属性名逐字对照所属资源返回值表：订单 ID 用实例资源 `Fn::GetAtt` 取 `OrderId`，实例 ID 取 `InstanceId`（[官方返回值表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)），不用 `Ref` 引用资源自身替代订单 ID；数据源输出用其自身输出名（如 `VpcId`）。接入点与网络位置输出的命名差异见[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。
