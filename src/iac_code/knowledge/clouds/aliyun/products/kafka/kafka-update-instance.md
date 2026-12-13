# 迁移 Kafka 实例配置并保护既有资源

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：已有一份由 `ALIYUN::KAFKA::Instance` 托管且承载业务的模板，用户仅请求调整个别配置（如磁盘容量、流量规格、分区数），并交由栈更新执行。此页处理“增量变更与保护既有模板”；随栈新建实例的选型见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)，创建后立即部署见[部署实例网络与初始配置](knowledge://clouds/aliyun/products/kafka/kafka-deploy-network.md)，只读查询见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。

## 判断顺序

1. 以用户提供的原始模板为基线就地修改，逐项保留；不把“更新”理解成重写整份模板，也不按需求重新生成一份结构相似但参数名或绑定不同的模板。
2. 先查[官方实例资源属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)的“允许更新”标记，再把用户明确请求的字段列入本次修改。
3. 只修改请求字段；若字段通过既有参数引用取值，用户仅要求新值时保留参数定义与模板绑定，只调整该参数输入。用户明确要求改模板声明时，才修改对应声明。
4. 请求指向某个输入值时，先定位它在原始模板中的实际绑定（字面量、参数、资源输出或伪参数）；只调整用户指定的那一处，不改属性名、不改 `Ref`/`Fn::GetAtt` 目标，也不把另一资源的相近字段当作替代品。
5. 修改后按 JSON 路径比较原模板与结果：差异集合必须等于请求集合；官方标记不可更新的字段出现任何差异，先修正模板。
6. 核实既有引用后，再评估规格与费用；口径对照[官方实例规格说明](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)。

## 官方可更新范围

字段能否原地更新以[官方实例资源属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-kafka-instance#concept-2019048)为准，不凭字段名推断：

| 处理 | 属性 |
| --- | --- |
| 允许更新 | `DiskSize`、`EipMax`、`SpecType`、`IoMaxSpec`、`IoMax`、`PartitionNum`、`TopicQuota`、`Tags`、`ServerlessConfig`、`DeletionForce` |
| 不允许更新 | `DeployType`、`DiskType`、`PayType`、`DeployOption`、`OpenConnector` |

允许更新不代表可以顺手改写。与更新判断直接相关的规则：

- `DiskSize` 调整容量时，`DiskType` 不允许更新，不得随容量一起改磁盘类型。
- `IoMaxSpec` 与 `IoMax` 的组合约束见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)；本次只改请求字段，未请求的另一个原样保留。
- `PartitionNum` 与 `TopicQuota` 的组合约束见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)；不得为通过校验悄悄删改未请求字段。
- `EipMax` 与部署形态的条件必填关系见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)；调整公网流量不得顺手改不可更新的 `DeployType`。
- `SpecType` 会影响能力与费用，确认请求字段与原值后再评估。
- `Tags` 最多 20 项；列表更新是合并还是覆盖未在现有摘录中给出，需要变更时查官方完整定义。
- `ServerlessConfig` 官方属性表标记为允许更新；其子字段约束与 Serverless 触发条件见[创建与选型 Kafka 实例](knowledge://clouds/aliyun/products/kafka/kafka-create-instance.md)及官方完整定义。
- `DeletionForce` 允许更新且默认 `false`（不强制删除）；取 `true` 时删除实例前会先删除该实例下所有 Topic 与消费组，未明确请求不得开启。

## 最小变更与模板保护

- 只修改用户明确请求的字段或参数输入；未请求的 `Properties` 成员、资源、参数、输出、条件、元数据和 `Ref`/`Fn::GetAtt` 表达式一律原样保留。
- 不得顺手补默认值、删减字段、换逻辑 ID、换引用目标、改参数约束，或把原配置改写成“等价”写法。
- 参数名、资源逻辑 ID 与输出名是模板的对外接口，调用方按这些名字传参和取值：把参数名改成属性原名、去掉前缀等“规范化”改名，即使同步更新模板内全部 `Ref` 使引用仍能解析，也改变输入接口与差异集合，未请求重命名时一律保留原名。
- 多资源模板中逐个资源核对调用方绑定：`Properties` 成员按该资源类型的官方输入 schema 归属，`Fn::GetAtt` 属性按被引用资源类型的官方输出列表归属；创建资源与只读数据源的字段表不是同一张表，不能因名称相近互相搬用。字段命名差异见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。
- 未请求时不添加或修改 `DeletionForce` 与 `Tags`；破坏性开关和标签列表的变化必须来自明确请求。
- 请求修改不可更新字段时，不能用改写其他字段或删除既有资源来“近似”实现；应明确说明该字段不能原地修改，并转入下方迁移决策。
- 更新后复核调用方绑定：`Ref` 仍指向原参数或原资源；`Fn::GetAtt` 的资源逻辑 ID 与属性名不变，且属性仍属于该资源类型的官方输出列表。

## 不可更新字段的迁移决策

`DeployType`、`DiskType`、`PayType`、`DeployOption`、`OpenConnector` 属于创建前必须规划的字段。业务确需变更部署形态、磁盘类型、付费方式或部署选项时，另行规划“新建目标实例、迁移数据与切换客户端、再处理旧实例”的路径；具体迁移步骤、切换顺序与删除流程查[官方产品文档](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/)，本页不据摘录推断。旧实例删除时是否清理 Topic 与消费组由 `DeletionForce` 控制，默认不强制删除。

## 既有引用影响核实

先在模板中查找被改字段的实际引用，再按官方输出列表判断影响，不臆断接入点或云端结果：

- 复核前先在原始模板中建立引用索引：列出每个 `Ref` 的调用方与目标、每个 `Fn::GetAtt` 的资源逻辑 ID 与属性名，再对照更新后的索引；除请求路径外，目标字符串和调用方位置不变。
- `DATASOURCE::KAFKA::Instance` 的官方输出包含 `AllConfig`、`DiskSize`、`EipMax`、`IoMax`、`IoMaxSpec`、`SpecType`、`Tags`、`TopicNumLimit` 等配置类字段；更新 `DiskSize`、`EipMax`、`IoMaxSpec`、`SpecType` 等字段后，先检查下游是否读取同名或相关输出。完整列表见[数据源官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)。
- 数据源没有同名 `PartitionNum` 或 `ServerlessConfig` 输出；`TopicNumLimit` 是 Topic 数量类输出，不能当作分区数，`AllConfig` 的内容与更新后的变化须核对官方定义。
- 实例资源输出主要是实例 ID、名称、订单和接入点类字段，不直接输出上述容量配置；配置更新后接入点是否变化，以官方输出定义与实例状态为准，不假定稳定。
- 数据源在栈更新时是否重新查询由 `RefreshOptions` 决定：未写时默认 `Never`，更新堆栈时从不刷新数据源资源；取 `Always` 时始终刷新（[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-instance)）。更新后输出仍是旧配置时，先按[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)的刷新排查顺序核对，再判断是否需要显式设为 `Always`。
- 未请求变更时，保留数据源的 `InstanceId` 绑定、网络输出引用和接入点引用；实例与数据源的输出拼写差异见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。

## 差异复核清单

更新前保留原始模板与参数输入，更新后按 JSON 路径逐项比较：

1. 差异集只包含用户明确请求的字段或参数输入；未请求路径的值、表达式和存在性不变。
2. 未涉及的 `Resources`、`Parameters`、`Outputs`、`Conditions` 及启用条件保持原名称、原类型、原引用和原值；`Parameters` 的键名集合与每个 `Ref` 的目标字符串须逐字比较，改名后引用“内部自洽”不算无差异。
3. 官方标记不可更新的字段没有变化；允许更新字段没有超出请求范围。
4. 字段类型与取值形式不变（如 `DeployType` 为 integer、`DiskType` 为 string）。
5. 字段归属、未覆盖取值与已知缺口按[Kafka ROS schema 与字段边界核对](knowledge://clouds/aliyun/products/kafka/schema-verification.md)核对；schema 核对不代表库存、权限、部署、运行状态或费用已确认。

## 规格与费用影响

最小差异与引用影响确认后，再评估变更：磁盘容量、流量规格、分区数、公网流量和规格类型可能改变容量上限与费用，分区/Topic 上限随规格变化，对照[实例规格说明](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/product-overview/instance-editions)与官方计费资料核实。不要把重写模板造成的无关资源差异当作本次请求的费用依据。

## 易错边界

- 把“更新”当作重写整份模板，导致未请求的资源、参数、输出或条件被删除、改名或改绑定。
- 认为同步更新 `Ref` 后的参数改名是“等价”写法；参数名是对外传参接口，复核时按原始模板的参数名逐字对照。
- 出现输入绑定或输出取值错误时，先按资源类型分别核对官方输入表与输出表；不要把数据源输出搬成实例资源属性，也不要把实例资源属性假定成数据源输出。
- 把不可更新字段混入增量变更，或为绕过限制删除原字段、原资源。
- 假定 `Tags` 列表自动合并、数据源自动刷新、接入点一定不变或一定变化。
- 未核对差异与引用前，仅凭规格或费用结论提交变更。
