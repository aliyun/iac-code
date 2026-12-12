# 队列创建与只读查询

返回主入口：[轻量消息队列（原 MNS）SMQ](knowledge://clouds/aliyun/products/mns/mns.md)。本页整理 `ALIYUN::MNS::Queue`（创建/管理队列）与 `DATASOURCE::MNS::Queue`（只读查询已有队列）的操作决策、依赖与易错边界。

## 何时采用

- 新建队列：`ALIYUN::MNS::Queue` 创建并管理一个队列，承载一对一消费模型（一条消息只被某一个消费者消费），支持普通队列与延迟队列（[产品概述](https://help.aliyun.com/zh/mns/product-overview/what-is-mns)）。
- 复用已有队列：`DATASOURCE::MNS::Queue` 按名称只读查询一个已存在的队列，不创建、不修改；适合栈外已有队列，或需要读取运行态统计的场景。
- 批量盘点账号下全部队列或复用多个栈外已有队列：改用 `DATASOURCE::MNS::Queues`（队列名仅可选过滤，输出 `QueueNames` / `Queues` 列表），见[账号级队列盘点与列表查询](knowledge://clouds/aliyun/products/mns/queues-inventory-and-refresh.md)。
- 同栈“先创建、后查询输出属性”是典型组合：创建资源负责生命周期，数据源负责回读配置与统计。

## 创建队列的配置判断（ALIYUN::MNS::Queue）

只列会改变设计或校验结论的约束，完整属性定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-queue#concept-188112)。

- 命名：`QueueName` 必填，长度 1–256。
- 消息时效与消费行为（整数范围互不相同，不得互相套用）：
  - `DelaySeconds` 0–604800 秒（最长 7 天）：消息发送后需经过该延迟才可消费；离线描述对可消费时机含混，精确语义查官方定义。
  - `MessageRetentionPeriod` 60–604800 秒：消息最长存活时间（TTL），到期后无论是否已被消费均删除。
  - `VisibilityTimeout` 1–43200 秒：消息被消费后保持 Inactive 状态的时长（官方描述文本截断，以结构化 Range 为准）。
  - `PollingWaitSeconds` 0–30 秒：队列无消息时 `ReceiveMessage` 的最长等待时间（长轮询）。
- 消息体：`MaximumMessageSize` 1024–65536 字节；默认值在离线摘要中被截断，需要时核对官方文档，不要套用主题侧的默认值结论。
- 日志与标签：`LoggingEnabled` 布尔，`true` 启用 / `false` 关闭；`Tags` 创建时最多 20 项，列表项 `Key` 必填、`Value` 可选，完整路径为 `Properties.Tags[].Key`、`Properties.Tags[].Value`。
- 死信：`DlqPolicy` 为 map 型配置对象，子字段名与层级未在离线摘要给出，启用前查官方 schema，不得凭字段名推断。
- `Fn::GetAtt` 可用输出仅 `ARN.WithSlash`、`QueueName`、`QueueUrl`；`Ref` 的返回内容离线来源未覆盖，使用前核对官方文档。

## 只读查询（DATASOURCE::MNS::Queue）

完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-queue)。

- `QueueName` 必填：待查询的已有队列名称；可接创建资源的 `QueueName` 输出。
- `RefreshOptions`：栈更新时数据源的刷新策略，枚举 `Always` / `Never`（`Never` 表示栈更新时不刷新）；各取值完整语义与默认值未完全覆盖，需要时查官方 schema。
- `Fn::GetAtt` 可用输出按用途分组：消息统计 `ActiveMessages` / `DelayMessages` / `InactiveMessages`；时间 `CreateTime` / `LastModifyTime`；访问地址 `QueueUrl` / `QueueInternalUrl`；其余为配置回显 `DelaySeconds` / `LoggingEnabled` / `MaximumMessageSize` / `MessageRetentionPeriod` / `PollingWaitSeconds` / `QueueName` / `VisibilityTimeout`。

## 依赖写法

- 查询同栈刚创建的队列：数据源 `Properties.QueueName` 写 `{"Fn::GetAtt": ["<队列逻辑ID>", "QueueName"]}`（`QueueName` 是创建资源已核实的输出）。引用建立隐式依赖，ROS 先创建队列、再解析数据源；不要把队列名硬编码为与创建资源相同的字符串，否则丢失依赖关系。
- `DependsOn` 只用于引用表达式无法表达的顺序关系；已有直接引用时隐式依赖即可保证顺序。
- 查询栈外已有队列：`QueueName` 直接写队列名，或 `{"Ref": "<参数名>"}` 引用已声明的字符串参数，不与栈内资源形成依赖。
- 输出创建结果直接对创建资源 `Fn::GetAtt`；运行态/统计类属性必须经数据源获取。

## 易错边界

- 输出方向：运行态/统计属性（`ActiveMessages`、`DelayMessages`、`InactiveMessages`、`CreateTime`、`LastModifyTime`）与 `QueueInternalUrl` 仅数据源提供；`ARN.WithSlash` 仅创建资源提供。`Fn::GetAtt` 前确认属性属于目标资源的输出列表，不取未列出的属性（点号属性名的传法见主入口“关键判断”）。
- 同名属性方向不同：`DelaySeconds`、`LoggingEnabled`、`MaximumMessageSize`、`MessageRetentionPeriod`、`PollingWaitSeconds`、`VisibilityTimeout` 在创建资源上是可写输入、在数据源上是只读输出，不要混用。
- `QueueName` 含义不同：创建资源的输入是新队列名（长度 1–256）；数据源的输入是被查询的已有队列名，其输出 `QueueName` 才是查询结果。
- 列表输出 `QueueNames` / `Queues` 属于 `DATASOURCE::MNS::Queues`，本类型不提供；其已核实的 `RefreshOptions` 默认值也不要套用到本类型，本类型默认值仍查官方 schema。
- 未确认项（使用前查官方 schema，仍无法确认时在交付说明中如实注明，不得臆造）：`DlqPolicy` 子字段；队列 `MaximumMessageSize` 默认值；`RefreshOptions` 各取值完整语义与默认值；`DelaySeconds` 的可消费时机语义；`ALIYUN::MNS::Queue` 的 `Ref` 返回内容。
