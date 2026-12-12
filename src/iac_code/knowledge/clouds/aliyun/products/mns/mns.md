# 轻量消息队列（原 MNS）SMQ

轻量消息队列（原 MNS，Simple Message Queue，现称 SMQ）是阿里云的分布式消息服务，用于在分布式组件间传递数据与通知消息、构建松耦合系统；队列模型一对一消费，主题模型一对多发布订阅（[产品概述](https://help.aliyun.com/zh/mns/product-overview/what-is-mns)）。

## 核心选型

- **一对一消费 → 队列**：任务缓冲、延迟消息、长轮询；每条消息只被某一个消费者消费，多生产者多消费者并发，消息有效期内至少成功消费一次。用 `ALIYUN::MNS::Queue` 创建。
- **一对多发布订阅 → 主题**：消息通知、事件驱动路由。服务端把消息推送到各订阅指定的接收端；订阅可按过滤标签（FilterTag）筛选，未指定时接收全部。用 `ALIYUN::MNS::Topic` 创建。
- **主题投递与可靠性 → 订阅**：为已有主题指定接收端；提升可靠性时仅死信与重试策略可原地更新，其余变更须重建迁移。用 `ALIYUN::MNS::Subscription` 创建。
- **复用已有队列 → 数据源**：只读查询不创建、不修改。按名查单个队列、要标量输出用 `DATASOURCE::MNS::Queue`（名称必填）；要名称/详情列表（盘点、批量取配置与统计）用 `DATASOURCE::MNS::Queues`（名称仅可选过滤，输出仍是列表），勿逐个按名查询或新建队列。
- **复用已有订阅 → 数据源**：只回读既有订阅的投递配置，不创建、不修改，用 `DATASOURCE::MNS::Subscription`；订阅名与主题名两项必填。
- **复用已有主题 → 数据源**：只读查单个已有主题（仅 `TopicName` 必填），不创建、不修改；需回读消息最长存活时间、消息体上限、当前消息数、日志开关及公网/内网地址等配置与运行态统计时用 `DATASOURCE::MNS::Topic`；同栈新建主题且所需输出已由创建资源提供时直接取值，不为回读另加查询。
- 两种模型可组合：订阅把主题消息推送到队列供消费；无回调地址的下游也可直接从队列获取（[产品概述](https://help.aliyun.com/zh/mns/product-overview/what-is-mns)）。

## 资源指引

### ALIYUN::MNS::Topic（创建主题）

创建一对多发布订阅的主题，`TopicName` 必填且创建后不可改名，`Tags` 不允许更新；主题只承担发布与路由，消息须经订阅推送到接收端才能被消费。输出 `TopicUrl`、`TopicName`、`ARN.WithSlash`。命名、默认值、可更新性与 FilterTag 见[主题发布订阅与消息路由](knowledge://clouds/aliyun/products/mns/topic-pubsub.md)，完整属性定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-topic)。

### DATASOURCE::MNS::Topic（只读查询主题详情）

按必填且可更新的 `TopicName` 查单个已有主题，不创建、不修改；换查询目标随栈更新提交，不重建数据源。`RefreshOptions` 可选、可更新，默认 `Never`（栈更新不刷新，输出为查询时刻快照），需随栈更新回读最新状态时显式 `Always`。可回读 `MessageCount` 等创建资源不提供的运行态与配置。选型与输出见[主题详情只读查询](knowledge://clouds/aliyun/products/mns/topic-detail-query.md)；完整定义见[官方文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-topic)。

### ALIYUN::MNS::Subscription（创建订阅）

为已有主题创建订阅，把消息推送到 `Endpoint`。`Endpoint`、`SubscriptionName`、`TopicName` 必填；仅 `DlqPolicy` 与 `NotifyStrategy` 可原地更新，其余变更须重建订阅迁移。输出 `SubscriptionUrl`、`SubscriptionName`、`TopicName`。端点格式、命名、更新与迁移见[订阅投递可靠性与最小变更](knowledge://clouds/aliyun/products/mns/subscription-reliability-and-update.md)；完整属性见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-subscription)。

### ALIYUN::MNS::Queue（创建队列）

创建并管理一个队列，`QueueName` 必填（长度 1–256）；延迟、消息 TTL、长轮询、可见性超时、死信、日志与标签可选。输出仅 `ARN.WithSlash`、`QueueName`、`QueueUrl`，运行态/统计类属性须经数据源获取。取值范围、依赖与易错边界见[队列创建与只读查询](knowledge://clouds/aliyun/products/mns/queue-create-and-query.md)；完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-queue#concept-188112)。

### DATASOURCE::MNS::Queue（只读查询队列）

按 `QueueName`（必填）查询一个已存在的队列，不创建、不修改；运行态/统计属性与 `QueueInternalUrl` 仅数据源提供。同栈查询用 `Fn::GetAtt` 引用创建资源的 `QueueName` 输出建立隐式依赖，勿硬编码同名。依赖、刷新与输出见[队列创建与只读查询](knowledge://clouds/aliyun/products/mns/queue-create-and-query.md)；完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-queue)。

### DATASOURCE::MNS::Queues（账号级队列列表查询）

只读查询账号下全部队列，不创建、不修改。`QueueName` 仅作可选过滤，不改变输出的列表语义；`RefreshOptions` 默认 `Never`（栈更新不刷新）、可选 `Always`，两属性均允许更新。输出仅 `QueueNames` 名称列表与 `Queues` 详情列表。刷新决策与输出用法见[账号级队列盘点与列表查询](knowledge://clouds/aliyun/products/mns/queues-inventory-and-refresh.md)；完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-queues)。

### DATASOURCE::MNS::Subscription（只读查询订阅详情）

只读查询已有主题下既有订阅的详情，不创建、不修改。`SubscriptionName` 与 `TopicName` 两项必填；`RefreshOptions` 默认 `Never`，需随栈更新回读最新配置时显式 `Always`。输出含 `SubscriptionURL`、`Endpoint`、`NotifyStrategy`、`FilterTag` 等投递配置回读项。选型与输出引用见[订阅详情只读查询](knowledge://clouds/aliyun/products/mns/subscription-detail-query.md)；完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-subscription)。

## 关键判断

- 结构化约束（Range/Length/AllowedValues）优先于截断的自然语言描述；未覆盖子字段或截断描述先查官方 schema，不凭字段名或 API/SDK 参数推断 ROS 属性层级与取值。
- 含点号的输出属性名（如 `ARN.WithSlash`）整体逐字作为 `Fn::GetAtt` 的第二个元素，不拆分层级；取值前确认属性在目标资源的输出列表内，不跨类型混用（`QueueName` 单值与 `QueueNames` 列表分属两数据源；`SubscriptionUrl` 与 `SubscriptionURL` 拼写不同）。
- 按条件创建资源时，引用其输出必须绑定相同 `Condition`，否则条件不满足时输出引用不存在的资源。任务逐字给出逻辑 ID、参数与 `Ref`/`Fn::GetAtt` 写法时照写并回读，不补未要求的 Conditions、`AssociationProperty`、输出 `Label` 等元数据；用户明确约束与通用规范或示例冲突时以用户约束为准。写法未给出或存疑时才读[通用 ROS 模板专题](knowledge://clouds/aliyun/products/ros/ros-template.md)与[参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 参数必填通过不设 `Default` 表达，取值由调用方提供；不添加规范未定义的字段（如 `Required`）。`AssociationProperty`/`AssociationPropertyMetadata` 只写用户明确指定或官方可核实的取值，不凭类型名与属性名拼造。
- 本页与专题只支撑 ROS 原生 JSON 模板（`ROSTemplateFormatVersion: "2015-09-01"`）生成与离线（JSON/schema）校验，不证明云端库存、权限、部署结果或运行时健康。
- 字段核对顺序、schema 查询工具选择与临时失败重试见[字段核对与 schema 查询](knowledge://clouds/aliyun/products/mns/schema-field-verification.md)。
