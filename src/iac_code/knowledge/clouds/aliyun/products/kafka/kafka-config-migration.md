# 迁移既有实例配置到新建栈管实例

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：复用判定为「转新建」（见[复用 Kafka 实例还是转新建](knowledge://clouds/aliyun/products/kafka/kafka-reuse-instance.md)），或应用要求实例由本栈管理生命周期，同时希望新实例尽量沿用既有实例的形态、规格与初始配置。若只是读取或引用既有实例，用[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)，不要为读取或「迁配置」而新建计费实例。

## 迁移判定：查到当前配置不等于可直接写入并接管

- 先定生命周期，再谈配置：要求删栈释放、随栈配置才新建目标实例；既有实例仍由原所有方管理时保持数据源复用，不因为「想沿用配置」而新建计费实例。
- `DATASOURCE::KAFKA::Instance` 的 `AllConfig` 等输出是「迁移前核对快照」，不是 `ALIYUN::KAFKA::Instance` 的创建输入格式：来源是数据源输出（当前配置与若干独立输出字段），目标是创建属性（顶层字段与 `DeployOption` 子对象，初始配置 `Config` 须为有效 JSON 字符串）。中间必须逐项核对键名、层级与格式，未证实项先核实；未经逐项核对不得整份写入新实例属性。
- 两个类型之间没有「接管」关系：数据源不创建、不修改、不接管原实例；实例资源按创建属性新建实例，产生新的 `InstanceId` 与接入点，[官方属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)没有「导入既有实例」或指向既有实例的输入。新建栈管实例不会让栈接管、迁移或释放原实例；不要把数据源的 `InstanceId` 写进实例资源来「接管」原实例。
- 因此本页的「迁移」＝以快照为线索，重新决定并填写新实例创建属性；不是把查询输出原样粘贴进创建模板，也不是把原实例改成新栈资源。

## 来源快照：读什么、何时读

依据[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)：

- 查询单个既有实例：`InstanceId`（String，必填，允许更新）指定对象；输出作为核对线索，如 `AllConfig`（当前配置）、`MsgRetain`、`ServiceVersion`、`AllowedList`、`DeployType`、`SpecType`、`IoMaxSpec`/`IoMax`、`DiskType`/`DiskSize`、`TopicNumLimit`、`PaymentType`、`VpcId`/`VSwitchId`/`ZoneId`；完整输出清单与命名差异见[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)「输出与命名对照」。
- 取值方式：具体字段经 `Fn::GetAtt` 取数据源逻辑 ID 与输出名；不用 `Ref` 数据源或输入参数值替代属性值。
- 快照时点：`RefreshOptions` 默认 `Never`（栈更新不刷新），两次读取之间实例侧改动不会自动进入输出；迁移前需要较新快照时，按[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)「栈更新」一节以 `Always` 发起重读，并以实际返回值核实；`Always` 是持续设置，读完是否回落按是否还需跟踪决定。快照时刻仍早于创建时刻，创建后可用数据源再读回核对。
- 官方数据源摘录只说明 `AllConfig` 为「当前配置」，未给出其键集合、键名与取值类型：不得默认它与创建 `Config` 支持的键一一对应，逐键核对前先以实际返回值与官方文档核实。

## 目标创建属性：写什么、写在哪层

依据[官方实例资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)：

- 生命周期与费用：新实例由 `ALIYUN::KAFKA::Instance` 创建并管理，创建即产生费用，删除栈释放新实例；`DeletionForce` 只作用于新实例的 Topic/消费组，属破坏性可选项（见[创建专题](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)）。
- 顶层创建属性：`DeployType`（integer，唯一无条件必填）、`SpecType`、`PayType`、`IoMaxSpec`（推荐）或 `IoMax` 至少一项、`DiskType`/`DiskSize`、`PartitionNum`（推荐）或 `TopicQuota`、公网形态的 `EipMax`、V3 的 `ServerlessConfig`、按需的 `OpenConnector`；条件必填、枚举与「不允许更新」清单见[创建专题](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)。
- 初始配置与网络：`Config` 是 `DeployOption` 内的初始配置，须写成有效 JSON 字符串；启用 `DeployOption` 时部署模式与交换机配置必填，`VpcId`/`VSwitchId`/`VSwitchIds`/`ZoneId` 是其子字段而非顶层属性。常用键（`enable.acl`、`enable.vpc_sasl_ssl`、`kafka.log.retention.hours`、`kafka.message.max.bytes`、`ServiceVersion`）与格式要求见[部署专题](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)。

## 逐项核对清单（键名 / 层级 / 格式）

来源输出与创建输入分属两类资源、两套命名与层级。逐项按「键名 → 层级 → 格式与类型 → 取值语义」核对；官方未证实的对应关系标「需核实」，不默认等价：

| 核对项 | 来源快照（数据源输出） | 目标创建属性 | 核对要点 |
| --- | --- | --- | --- |
| 生命周期 | 输出不承载栈归属 | 独立的新实例资源 | 新栈只管新实例；原实例保持只读引用，没有「接管」入参 |
| 部署形态 | `DeployType` | `DeployType`（integer） | 同名也按新实例重新决定：仅内网收发选 5，公网+VPC 选 4 并填 `EipMax`，不盲抄快照 |
| 系列 | `SpecType` | `SpecType` | 同名仍按目标重新选择；数据源不返回 `ServerlessConfig` 预留容量，目标为 V3（Serverless）时另传并规划预留容量 |
| 付费 | `PaymentType` | `PayType` | 两套命名，不做字符串直抄；枚举以官方资源定义为准，`PayType` 不允许更新 |
| 流量 | `IoMaxSpec`/`IoMax` | `IoMaxSpec`（推荐） | 字符串规格优先，`IoMax` 整数不推荐，双填以 `IoMaxSpec` 为准；快照规格是否仍可售需核实 |
| 磁盘 | `DiskType`、`DiskSize` | 同名 | 取值与等级组合按新实例规格核对（`DiskType` 为 `0`/`1` 字符串），见[创建专题](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md) |
| 分区/Topic | `TopicNumLimit` | `PartitionNum`（推荐）/`TopicQuota`（旧） | 输出是 Topic 数量上限，不是分区数、当前用量或创建字段值；换算与双填边界见[分区与Topic规格选择](knowledge://clouds/aliyun/products/kafka/kafka-partition-topic-quota.md)，不直抄数值 |
| 保留时长 | `MsgRetain` | `DeployOption.Config` 的 `kafka.log.retention.hours` | 键名、层级均不同；目标键取值 24~480 小时，实际留存受磁盘水位影响（见[部署专题](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)） |
| ACL/传输加密 | `AllConfig` 内开关 | `Config` 的 `enable.acl`、`enable.vpc_sasl_ssl` | 开启 VPC 传输加密必须同时开启 ACL；`AllConfig` 实际键名先核实 |
| 消息大小 | `AllConfig`（键名未证实） | `Config` 的 `kafka.message.max.bytes` | 快照中对应键是否存在、取值类型未证实→需核实；改值须与客户端配置匹配 |
| 版本 | `ServiceVersion` | `DeployOption` 的 `ServiceVersion` | 官方列出的 `0.10.2`、`2.2.0` 是常见示例，非完整枚举 |
| 白名单 | `AllowedList` | 实例资源摘录未见对应创建入参 | 需核实：查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)与控制台，不得发明属性 |
| 网络位置 | `VpcId`/`VSwitchId`/`ZoneId` | `DeployOption` 子字段 | 层级不同；交换机字段随系列（`VSwitchId`/`VSwitchIds`）变化，按新网络重新决定 |

## 未证实项与核实入口

- `AllConfig` 的完整键集合、键名与取值类型，及其与创建 `Config` 键的完整映射：官方摘录未给出，以实际返回值、[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)与[官方实例资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)核实后再写入。
- `AllowedList`、`ResourceGroupId`、凭据等快照有而创建摘要未见的项：先查官方资源定义与控制台是否有创建/变更入口；没有证据时不写属性，也不把它塞进 `Config`。凭据不由数据源提供，不得把查询输出当凭据来源。
- 规格可售性、分区上限与版本枚举：以[官方实例规格表](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)与实例详情核实，示例值不作白名单。
- Topic、消息数据、客户端接入点切换与双写切换：本页只覆盖实例配置字段的迁移，这些方案未在现有摘录证实，另行查[云消息队列 Kafka 版文档](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/)与控制台，不在此推断。

## 既有实例保护与切换顺序

1. 读快照：只声明数据源查原实例，`InstanceId` 由参数或既有引用传入；按[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)确认快照足够新。
2. 定归属：先按[复用专题](knowledge://clouds/aliyun/products/kafka/kafka-reuse-instance.md)确认确实要转新建（生命周期要求或硬冲突、上限或到期问题），不是因为「查询成功」或「想迁移配置」就新建计费实例。
3. 逐项核对：按上表换算键名/层级/格式；`AllConfig` 不整份粘贴为 `Config`，未证实项先核实。
4. 新建：声明独立逻辑 ID 的 `ALIYUN::KAFKA::Instance` 并填创建属性；新实例标识取其自身输出，不用原实例 `InstanceId` 冒充新资源输出。
5. 切换：新实例创建并核验后，再把下游引用改指新实例输出；切换前原实例保持数据源只读引用，删除新栈不影响原实例。
6. 收尾：原实例是否停用、释放由其归属方决定，不在新栈删除路径里；涉及数据迁移时按上节入口另行规划。

保护边界：换数据源 `InstanceId` 只是换查询对象，不是迁移；原实例的 Topic/消息数据、白名单与凭据不会因此复制到新实例。新实例就绪不等于迁移完成，ROS 资源只覆盖资源与配置声明；删除新栈释放新实例，`DeletionForce: true` 会先删除新实例下的 Topic 与消费组。

## 易错边界

- 「查到当前配置 → 可直接写入并接管」是错误链：查询是快照，写入要换算，接管不存在。
- 把 `AllConfig` 原样塞进 `Config`，或把 `PaymentType`/`TopicNumLimit` 等输出名当创建入参、把创建入参写进数据源 `Properties`；两套命名与层级见上表。
- 把 `VpcId`/`VSwitchId`/`ZoneId` 写到实例顶层：网络字段在 `DeployOption` 内。
- 混用两套实例标识：新资源创建属性按新实例重新决定，下游 `Fn::GetAtt` 引用各自资源逻辑 ID；不要让新栈指向或「认领」原实例。
- 为「接管」既有实例而新建 `ALIYUN::KAFKA::Instance`：结果是多一个新计费实例，原实例并未纳入栈管理。
- 迁移期间快照过期：默认 `Never` 不重读，实例侧改动不自动进入输出，是否重读按[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)判定。
- 迁移后客户端仍指向原接入点：新实例接入点与原实例不同，切换前核对[查询专题](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)「输出与命名对照」。
- 把查询失败当「需要新建」的信号：先核对 `InstanceId`、地域与查询权限（见[复用专题](knowledge://clouds/aliyun/products/kafka/kafka-reuse-instance.md)），错误以栈事件/返回信息为准。

选型结论与资源入口见[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。
