# 消息队列RabbitMQ版（AMQP）ROS 资源参考

消息队列 RabbitMQ 版是兼容开源 RabbitMQ 协议的托管消息服务，用于应用间异步解耦、削峰填谷与可靠消息投递。ROS 原生模板（JSON/YAML）通过三类资源交付消息拓扑：`ALIYUN::AMQP::Instance` 创建实例，`ALIYUN::AMQP::VirtualHost` 在实例内创建 vhost，`ALIYUN::AMQP::Queue` 在指定实例的指定 vhost 下创建队列；配置均写在各资源的 `Properties` 下。

相关导航：

- [产品知识与专题导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)

## 核心选型结论（新建实例）

- 新购仅支持包年包月：`PayType` 写 `Subscription`（schema 亦接受 `PrePaid` 等订阅别名；枚举含后付费别名不代表产品支持新购按量付费）。订阅实例必填 `InstanceType`：`professional`（专业版）/`enterprise`（企业版）/`vip`（铂金版）。
- 存储随系列联动：专业版/企业版固定 200 GB；铂金版为 m×100 GB（m=7~28，即 700~2800 GB）。
- 队列上限 `QueueCapacity` 官方正文取值 50~6000、须为 50 的整数倍；公网 TPS `MaxEipTps` 取值 128~45000、须为 128 的整数倍。非整数倍在创建时自动上调（如 60→100、130→256），实际容量与费用按上调后的规格计。
- 开关配套：`SupportEip=true` 时配置 `MaxEipTps`；`SupportTracing=true` 时必填 `TracingStorageTime`（官方正文取值 3/5/7 天）。
- 创建后不可改：实例系列、付费类型、购买数量、预付周期与单位；名称、容量、TPS、公网与轨迹类配置允许更新。

系列联动决策、自动取整的费用影响、文档与 schema 口径差异、可更新边界与下单前核对清单见[新建包年包月实例选型与下单核对](knowledge://clouds/aliyun/products/amqp/instance-selection.md)。单个任务只使用部分资源（如仅实例、或仅引用既有实例的队列）是场景选择，不代表产品不支持其他资源或组合。

## 资源关系与依赖

- 依赖链为 Instance → VirtualHost → Queue。同栈创建时，vhost 与队列的 `InstanceId` 用 `Fn::GetAtt` 取实例输出 `InstanceId`，队列的 `VirtualHost` 取 vhost 资源的同名输出 `VirtualHost`；属性引用建立隐式依赖，需要额外声明顺序时用资源级 `DependsOn` 指向模板中已声明的资源。
- 复用已有实例时，`InstanceId` 由参数传入既有实例 ID，不再写实例购买属性；队列的 `VirtualHost` 必须是该实例下实际存在的 vhost。

队列引用同栈实例与 vhost 的最短局部写法（逻辑 ID 按实际场景调整）：

```json
"InstanceId": {"Fn::GetAtt": ["RabbitInstance", "InstanceId"]},
"VirtualHost": {"Fn::GetAtt": ["RabbitVhost", "VirtualHost"]}
```

## 实例：ALIYUN::AMQP::Instance

创建 RabbitMQ 实例，承载计费、规格与接入点，是 vhost 与队列的宿主。可用返回属性（`Fn::GetAtt` 合法目标）：`InstanceId`、`PrivateEndpoint`、`PublicEndpoint`、`ClassicEndpoint`；实例标识输出取 `InstanceId`，接入点按需取对应 Endpoint。

影响选择的条件：订阅必填 `InstanceType`；私网 TPS 峰值 `MaxTps` 为与系列联动的离散档位；`MaxEipTps` 仅在 `SupportEip` 开启时有效；`SupportTracing` 开启须配套 `TracingStorageTime`；`InstanceName` 最长 64 字符。系列联动取值、取整示例与可更新边界见[新建包年包月实例选型与下单核对](knowledge://clouds/aliyun/products/amqp/instance-selection.md)，完整属性定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-amqp-instance)。

- 官方摘要中的 `support_eip`、`instance_type` 等是 API 风格参数名，模板必须使用 ROS 属性名 `SupportEip`、`InstanceType`，不得凭 API/SDK 参数名推断 ROS 层级。
- `SupportEip`/`SupportTracing` 在 schema 中类型标注 string、AllowedValues 为布尔字面量，按 schema 原样传值。
- 将 `PayType` 等实例属性参数化时，按[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)编写 AssociationProperty、Label 与参数分组；付费类型参数常用 `AssociationProperty: ChargeType`。
- 可选能力（公网、消息轨迹等）仅在用户要求或满足启用条件时写入；条件必填的触发取值未给出时不虚构取值，保持最小模板并注明条件。

## 虚拟主机：ALIYUN::AMQP::VirtualHost

在实例内创建 vhost，隔离交换机与队列的命名空间，是队列的归属容器。必填字符串属性：`InstanceId`（所属实例，引用同栈实例输出或传入既有实例 ID）、`VirtualHost`（名称，当前 schema 最大长度 100）。可用 `Fn::GetAtt` 取同名输出 `VirtualHost` 供队列引用建立依赖。定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-amqp-virtualhost)。

## 队列：ALIYUN::AMQP::Queue

在指定实例的指定 vhost 下创建队列。可用返回属性仅 `QueueName`；`InstanceId` 是输入属性而非返回属性，不要假设存在 `QueueId` 等输出，需要其他属性时查询官方 schema。必填属性（完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-amqp-queue)）：

- `InstanceId`：所属实例 ID，引用同栈实例或传入既有实例。
- `QueueName`：长度 1–255，仅字母、数字及 `-`、`_`、`.`、`#`、`/`、`@`；修改已创建队列的名称需重建。
- `VirtualHost`：归属 vhost 名称，字符集同队列名，须属于同一实例。

会改变行为的可选能力（仅在用户要求或满足启用条件时写入）：

- `AutoDeleteState`（最后一个消费者退订后自动删除队列）、`ExclusiveState`（仅供声明它的连接使用，连接关闭即删）、`AutoExpireState`（毫秒级自动过期时间，长期未访问自动删除，需先开通该功能）都会导致队列被自动回收，持久化业务慎用。
- `MessageTTL`：消息存活时间（毫秒），非负整数且最多一天（86400000）。
- `DeadLetterExchange`/`DeadLetterRoutingKey`：死信交换机与路由键，接收被拒绝且不再重投的消息；路由键长度 1–255、字符集同队列名。
- `MaxLength` 当前版本不支持配置，不要写入。`MaximumPriority` 推荐整数 1–10，schema 标为专享实例开通后的能力而官方帮助页标为不支持，启用前核对目标实例是否已开通。

## 官方来源与核对入口

- ALIYUN::AMQP::Instance：https://help.aliyun.com/zh/ros/developer-reference/aliyun-amqp-instance#concept-0d28864
- ALIYUN::AMQP::Queue：https://help.aliyun.com/zh/ros/developer-reference/aliyun-amqp-queue#concept-590b850
- ALIYUN::AMQP::VirtualHost：https://help.aliyun.com/zh/ros/developer-reference/aliyun-amqp-virtualhost
- 核对顺序：本页与专题已覆盖的结论直接采用，不必为此再查元数据或抓取帮助页；字段未确认、摘录截断或口径冲突时才查 ROS `GetResourceType`（`aliyun_api_doc` 传 `product=ros`、`version=2019-09-10`，`ResourceType` 传完整类型名）。该 API 属于 ROS，勿用 `product=AMQP` 调用：AMQP 无默认 API 版本，会报需提供显式版本的错误。
- 元数据返回“temporarily unavailable”属临时故障：稍候对同一调用重试一次，仍失败再改按上述官方帮助页核对并注明未核实字段，不据此判定 API 不受支持。文档搜索失败时直接访问上述已知帮助页 URL，不反复重试搜索；抓取帮助页遇域名解析失败时不反复抓取同一 URL，改用本页离线结论。
- 队列上限、存储、轨迹保留时长、队列优先级等字段在帮助页与 schema 摘要间存在口径差异，明细与核对方法见[选型专题](knowledge://clouds/aliyun/products/amqp/instance-selection.md)；未确认或截断的字段查官方定义，不凭摘录推断完整枚举。
