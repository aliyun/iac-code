# 创建与选型 Kafka 实例

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：需要随栈新建实例、由 ROS 管理其生命周期时声明 `ALIYUN::KAFKA::Instance`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)）。创建即产生费用，删除栈会释放实例；只是读取已有实例的配置或接入点时不要重复创建计费资源，改用数据源，见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。入口已给出常规新建的必填、类型、枚举与双填判定，本页只补充组合边界、更新限制与可选能力。

## 选型顺序与关键约束

“不允许更新”指栈更新时不能原地修改，须创建前规划。

- 网络形态补充：Confluent 系列实例存在额外创建限制，资料截断，创建前查官方资源文档，不凭记忆补全。[升降配管理](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/user-guide/lifting-and-distribution-management)页另列升配支持将 VPC 实例变更为公网/VPC 实例（前提「服务中」），适用系列与入口以控制台为准；该变更不回写 ROS 模板，也不改变 `DeployType` 在栈更新中不允许修改的结论。
- 流量规格：`IoMax`/`IoMaxSpec` 均允许更新。常见示例规格值如 `alikafka.hw.2xlarge`（官方资源文档示例取值，不是完整枚举）；完整规格取值查官方资源文档及[实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)。
- 分区字段：`PartitionNum` 与 `TopicQuota` 均允许更新；`TopicQuota` 取值 50~79，属不推荐的旧售卖字段，新建模板改用 `PartitionNum`。
- Serverless（V3 系列）：`ServerlessConfig` 成员 `ReservedPublishCapacity`（预留发送流量规格，整数，最低 60）与 `ReservedSubscribeCapacity`（预留消费流量规格，整数，最低 20）均必填，且均不允许经 ROS 栈更新原地修改；峰谷调整走控制台升降配或定时弹性，无需重建实例。逐字段更新结论、中英文资源页标注冲突的采信规则、替换更新风险及生效条件见[调整 Serverless 实例预留容量](knowledge://clouds/aliyun/products/kafka/kafka-serverless-capacity.md)。`PayType` 取值 `Serverless` 与该条件的对应关系以官方文档为准。

## 分区数与 Topic 规格双填的边界

入口已给出常用判定与回退动作；以下是完整填写组合与边界，依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)中 `PartitionNum`、`TopicQuota` 的约束原文：

| 填写组合 | 生效结果 |
| --- | --- |
| 都不填 | 不满足“至少填一项”，创建请求失败 |
| 只填 `PartitionNum` | 按分区数购买；官方推荐写法，新建模板一律用这种 |
| 只填 `TopicQuota` | 官方允许的二选一写法，属不推荐的旧字段，取值须落在 50~79；新建模板改用 `PartitionNum` |
| 两者同填（沿用旧模板常见） | 先按老的 Topic 售卖模型校验等价：**不等价返回失败；等价才按 `PartitionNum` 购买**，`TopicQuota` 不改变购买口径 |

判定边界与失败处理：

- 等价关系由官方旧 Topic 售卖模型给出，资源定义未列出换算表；需要精确口径时查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)属性表及其指向的《计费概述》（[产品文档入口](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/)）。不要自行推导「1 个 Topic 等于 N 个分区」之类的映射或配额换算，不要把 `TopicQuota`（Topic 数量）当作分区数上限，也不要把某个规格示例的分区上限当作等价依据；无法确认等价时按入口的回退动作只保留 `PartitionNum`，不要猜一个「看起来匹配」的数值。
- 与流量优先级规则不同：`IoMax`/`IoMaxSpec` 同填以 `IoMaxSpec` 为准；分区双填必须先过等价校验，不要把「以推荐字段为准」套到分区上。
- 失败定位：双填不等价属于取值/售卖模型校验失败，不是模板语法错误。JSON 解析或模板校验通过不代表双填等价，也不代表库存、权限或部署可用；报错后改写为只填分区数，不要反复重试同一组合。
- GetResourceType 摘要在分区规则处截断时，完整判定以官方资源页属性表为准，不据截断推断约束缺失。
- 等价校验只解决「能否购买、按什么口径购买」，不放宽分区与 Topic 上限；上限随流量规格与版本变化，对照下节官方规格表。官方原文给出的是购买口径，栈更新路径是否执行同一等价校验资料未明确，更新前用[更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)预览核对。创建后可用数据源输出 `TopicNumLimit` 核对实际 Topic 配额，见[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。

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
- 输出经 `Fn::GetAtt` 获取，属性名逐字取自所属资源的输出列表：`OrderId`（订单 ID）仅在实例资源输出中，数据源侧没有；`OrderId`/`InstanceId` 的常用取法见[产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)「关键操作判断」。`Arn` 仅见于 GetResourceType 摘要，官方文档返回值表未列出，依赖前以 ROS/GetResourceType 确认。摘要未给出本资源 `Ref` 的返回值，不能假定 `Ref` 返回订单 ID。接入点与实例属性输出的完整列表及两类资源的命名差异见[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。

## 参数绑定与取值约束的表达

绑定与类型结论见入口，这里只列边界与官方口径（[官方 Parameters 语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）：

- 调用方显式绑定优先于推导命名（常用判定见[产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)）：把资源别名误读成输出名、或按类型名另造逻辑 ID，会让未命名参数带错前缀、下游 `Fn::GetAtt`/`Ref` 指向错误逻辑 ID，并多出调用方未要求的输出。要求由栈新建/配置时误选 `DATASOURCE::KAFKA::Instance` 不会创建实例；只读查询误选 `ALIYUN::KAFKA::Instance` 会新建计费资源。
- 必填的官方口径：参数无默认值且未传值时 ROS 报错；`Required`「仅在前端体现效果，并不影响参数的验证」，不要为“保险”额外补上该字段。
- `AllowedValues` 是 Parameters 语法字段（官方定义「包含参数允许取值的列表」），不是资源属性字段，适用于 `DeployType`、`PayType`、`SpecType`、`DiskType` 等枚举字段。
- 不要用字面量常量替代参数绑定：字面量无法承载 `AllowedValues`，也会丢失外部输入与属性的绑定关系。
- 「不另加元数据」含参数级字段，不只是顶层 `Metadata`；未要求的元数据会改变交付字段集合，复核逐项对照要求。
- 参数名与资源属性名是两套标识：确需改名时同步更新全部 `Ref` 与下游引用，避免把属性名当参数名，或误用另一资源的输入。

## 易错边界

- 层级陷阱：资源顶层无条件必填属性仅 `DeployType`，官方顶层属性表没有 `VSwitchId`、`VpcId`、`ZoneId` 行；`VSwitchId`/`VSwitchIds` 是 `DeployOption` 子字段，`VpcId`/`ZoneId` 见于数据源输出与 `DeployOption` 子表。数据源输出同名字段不代表可作创建输入，写属性前先确认它属于哪一层、哪类资源。
- 不允许更新的属性（`DeployType`、`DiskType`、`PayType`、`OpenConnector`、`ServerlessConfig` 预留容量成员、`DeployOption` 整体）无法原地修改，创建前规划到位；“不允许更新”不代表调整预留容量必须重建实例，在线调整路径见[调整 Serverless 实例预留容量](knowledge://clouds/aliyun/products/kafka/kafka-serverless-capacity.md)。
- 示例规格值与部分列出的枚举不能当作完整校验白名单；未覆盖的约束查官方资源文档或 ROS/GetResourceType。
