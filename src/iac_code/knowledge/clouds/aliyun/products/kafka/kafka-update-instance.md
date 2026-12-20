# 迁移 Kafka 实例配置并保护既有资源

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：已有一份由 `ALIYUN::KAFKA::Instance` 托管且承载业务的模板，用户仅请求调整个别配置（如磁盘容量、流量规格、分区数），并交由栈更新执行。此页处理“增量变更与保护既有模板”；随栈新建实例的选型见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)，创建后立即部署见[部署实例网络与初始配置](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)，只读查询见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。

## 判断顺序

1. 以用户提供的原始模板为基线就地修改，逐项保留；不把“更新”理解成重写整份模板，也不按需求重新生成一份结构相似但参数名或绑定不同的模板。
2. 先查[官方实例资源属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)的“允许更新”标记，再把用户明确请求的字段列入本次修改。请求指向不可更新字段时，说明该字段不能原地修改并转入下方迁移决策；不能用改写其他字段或删除既有资源来“近似”实现。
3. 请求指向某个输入值时，先定位它在原始模板中的实际绑定（字面量、参数、资源输出或伪参数），只调整用户指定的那一处：不改属性名、不改 `Ref`/`Fn::GetAtt` 目标，也不把另一资源的相近字段当作替代品。字段通过既有参数引用取值且用户仅要求新值时，保留参数定义与模板绑定，只调整该参数输入；用户明确要求改模板声明时，才修改对应声明。
4. 未请求的 `Properties` 成员、资源、参数、输出、条件、元数据和 `Ref`/`Fn::GetAtt` 表达式一律原样保留；不顺手补默认值、删减字段、换逻辑 ID、换引用目标、改参数约束，或把原配置改写成“等价”写法。未请求时不添加或修改 `DeletionForce` 与 `Tags`，破坏性开关和标签列表的变化必须来自明确请求。
5. 参数名、资源逻辑 ID 与输出名是模板的对外接口，调用方按这些名字传参和取值：把参数名改成属性原名、去掉前缀等“规范化”改名，即使同步更新模板内全部 `Ref` 使引用仍能解析，也改变输入接口与差异集合，未请求重命名时一律保留原名。
6. 多资源模板逐个核对调用方绑定：`Properties` 按该资源官方输入 schema 归属，`Fn::GetAtt` 按被引用资源官方输出列表归属且属性名仍在该列表内；创建资源与只读数据源的字段表不可因名称相近互搬，命名差异见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。
7. 修改后先按下方差异复核清单比较，再核实既有引用影响，最后评估规格与费用；未核对差异与引用前，不凭规格或费用结论提交变更。

## 官方可更新范围

字段能否原地更新以[官方实例资源属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)为准，不凭字段名推断：

| 处理 | 属性 |
| --- | --- |
| 允许更新 | `DiskSize`、`EipMax`、`SpecType`、`IoMaxSpec`、`IoMax`、`PartitionNum`、`TopicQuota`、`Tags`、`ServerlessConfig`、`DeletionForce` |
| 不允许更新 | `DeployType`、`DiskType`、`PayType`、`DeployOption`、`OpenConnector` |

允许更新不代表可以顺手改写。与更新判断直接相关的规则：

- `DiskSize` 调整容量时，`DiskType` 不允许更新，不得随容量一起改磁盘类型。
- `IoMaxSpec` 与 `IoMax`、`PartitionNum` 与 `TopicQuota` 的组合约束，以及 `EipMax` 与部署形态的条件必填关系见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)；本次只改请求字段，未请求的另一个原样保留，不得为通过校验悄悄删改未请求字段，调整公网流量不得顺手改不可更新的 `DeployType`。
- `SpecType` 会影响能力与费用，确认请求字段与原值后再评估。
- `Tags` 最多 20 项；列表更新是合并还是覆盖未在现有摘录中给出，需要变更时查官方完整定义，不要假定自动合并。
- `ServerlessConfig` 官方属性表标记为允许更新；其子字段约束与 Serverless 触发条件见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)及官方完整定义。
- `DeletionForce` 允许更新且默认 `false`（不强制删除）；取 `true` 时删除实例前会先删除该实例下所有 Topic 与消费组，未明确请求不得开启。

## 不可更新字段的迁移决策

`DeployType`、`DiskType`、`PayType`、`DeployOption`、`OpenConnector` 属于创建前必须规划的字段。业务确需变更部署形态、磁盘类型、付费方式或部署选项时，另行规划“新建目标实例、迁移数据与切换客户端、再处理旧实例”的路径；具体迁移步骤、切换顺序与删除流程查[官方产品文档](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/)，本页不据摘录推断。若迁移对象还包括随栈管理的 `ALIYUN::KAFKA::ConsumerGroup`，不能把消费组声明的 `InstanceId` 直接改成目标实例来跟随实例迁移；源组与目标组分别声明，旧组更新/删除行为先核对，见[跨实例迁移 Kafka 消费组并保护既有组](knowledge://clouds/aliyun/products/kafka/kafka-migrate-consumer-group.md)。Topic 侧的只读源基线与目标核对见[迁移 Topic 查询基线与切换前核对](knowledge://clouds/aliyun/products/kafka/kafka-migrate-topic-query.md)，不能与实例资源迁移互相替代。旧实例删除时是否清理 Topic 与消费组由 `DeletionForce` 控制，默认不强制删除。

## 既有引用影响核实

先在模板中查找被改字段的实际引用，再按官方输出列表判断影响，不臆断接入点或云端结果：

- 复核前先在原始模板中建立引用索引：列出每个 `Ref` 的调用方与目标、每个 `Fn::GetAtt` 的资源逻辑 ID 与属性名，再对照更新后的索引；除请求路径外，目标字符串和调用方位置不变。未请求变更时，保留数据源的 `InstanceId` 绑定、网络输出引用和接入点引用。
- 配置更新后下游经数据源读取时，刷新决策、旧值判断与字段归属统一按[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)的“栈更新后的刷新决策与陈旧输出排查”与“输出与命名对照”处理，本页不重复展开。
- 实例资源输出主要是实例 ID、名称、订单和接入点类字段，不直接输出磁盘容量、流量规格等配置字段；`AllConfig` 的内容与更新后的变化核对[数据源官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)，配置更新后接入点是否变化以官方输出定义与实例状态为准，不假定稳定。

## 差异复核清单

更新前保留原始模板与参数输入，更新后按 JSON 路径逐项比较：

1. 差异集只包含用户明确请求的字段或参数输入；`Parameters` 键名集合、每个 `Ref` 的目标字符串、每个 `Fn::GetAtt` 的逻辑 ID 与属性名逐字比较，未请求路径的值、表达式和存在性不变，未涉及的 `Resources`、`Parameters`、`Outputs`、`Conditions` 保持原名称、原类型、原引用和原值。
2. 官方标记不可更新的字段没有变化，允许更新字段没有超出请求范围，字段类型与取值形式不变（如 `DeployType` 为 integer、`DiskType` 为 string）；出现超出请求或不可更新字段的差异，先修正模板。
3. 字段归属、未覆盖取值与已知缺口按[Kafka ROS schema 与字段边界核对](knowledge://clouds/aliyun/products/kafka/schema-verification.md)核对；schema 核对不代表库存、权限、部署、运行状态或费用已确认。

## 规格与费用影响

最小差异与引用影响确认后，再评估变更：磁盘容量、流量规格、分区数、公网流量和规格类型可能改变容量上限与费用，分区/Topic 上限随规格变化，对照[实例规格说明](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)与官方计费资料核实。不要把重写模板造成的无关资源差异当作本次请求的费用依据。
