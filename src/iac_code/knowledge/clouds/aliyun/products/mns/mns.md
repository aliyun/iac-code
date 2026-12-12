# 轻量消息队列（原 MNS）SMQ

轻量消息队列（原 MNS，Simple Message Queue，现称 SMQ）是阿里云分布式消息服务，在分布式组件间传递数据与通知消息、构建松耦合系统；队列模型一对一消费，主题模型一对多发布订阅（[产品概述](https://help.aliyun.com/zh/mns/product-overview/what-is-mns)）。

## 核心选型

- **一对一消费 → 队列**：任务缓冲、延迟消息、长轮询；每条消息仅被一个消费者消费，有效期内至少成功消费一次。用 `ALIYUN::MNS::Queue` 创建。
- **一对多发布订阅 → 主题**：消息通知、事件驱动路由。服务端推送到各订阅指定的接收端；订阅可按过滤标签（FilterTag）筛选，未指定时接收全部。用 `ALIYUN::MNS::Topic` 创建。
- **主题投递与可靠性 → 订阅**：为已有主题指定接收端与推送策略。用 `ALIYUN::MNS::Subscription` 创建。
- **复用/排查已有资源 → 只读数据源**（不创建、不修改）：按名查单条用 `DATASOURCE::MNS::Queue`、`DATASOURCE::MNS::Topic`（名必填）与 `DATASOURCE::MNS::Subscription`（订阅名+主题名双必填）；要名称/详情列表用 `DATASOURCE::MNS::Queues`、`DATASOURCE::MNS::Topics`（名仅可选过滤、省略查账号下全部）与 `DATASOURCE::MNS::Subscriptions`（主题名必填、订阅名仅可选过滤）。列表输出恒为列表，勿逐条查询，也勿因结果唯一改用单条查询或新建资源。
- 两种模型可组合：订阅把主题消息推送到队列供消费；无回调地址的下游也可直接从队列获取。

## 资源指引

### ALIYUN::MNS::Topic（创建主题）

创建主题：`TopicName` 必填且创建后不可改名，`Tags` 不允许更新；消息须经订阅推送才能被消费。详见[主题发布订阅与消息路由](knowledge://clouds/aliyun/products/mns/topic-pubsub.md)；完整属性见[官方文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-topic)。

### DATASOURCE::MNS::Topic（只读查询主题详情）

按必填 `TopicName` 只读查单个已有主题；换名或 `RefreshOptions`（默认 `Never` 快照，需随栈更新回读时显式 `Always`）均随栈更新、不重建，可回读 `MessageCount` 等运行态。详见[主题详情只读查询](knowledge://clouds/aliyun/products/mns/topic-detail-query.md)；完整定义见[官方文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-topic)。

### DATASOURCE::MNS::Topics（账号级主题盘点与列表查询）

只读查询账号下主题。`TopicName` 仅作可选过滤（省略查全部，区别于单主题查询的名必填）；`RefreshOptions` 默认 `Never`（快照、栈更新不刷新），需栈更新后回读最新配置与消息数时显式 `Always`，两属性均允许更新。输出 `TopicNames` 与 `Topics` 均为列表，过滤名唯一时仍是列表。详见[账号级主题盘点与列表查询](knowledge://clouds/aliyun/products/mns/topics-inventory-and-refresh.md)；完整定义见[官方文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-topics)。

### ALIYUN::MNS::Subscription（创建订阅）

为已有主题创建订阅并推送到 `Endpoint`：`Endpoint`、`SubscriptionName`、`TopicName` 必填；仅 `DlqPolicy` 与 `NotifyStrategy` 可原地更新，其余变更须重建迁移。详见[订阅投递可靠性与最小变更](knowledge://clouds/aliyun/products/mns/subscription-reliability-and-update.md)；完整属性见[官方文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-subscription)。

### ALIYUN::MNS::Queue（创建队列）

创建并管理队列：`QueueName` 必填（长度 1–256），延迟、TTL、长轮询、可见性超时、死信、日志与标签可选。运行态/统计属性须经数据源获取。详见[队列创建与只读查询](knowledge://clouds/aliyun/products/mns/queue-create-and-query.md)；完整定义见[官方文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-queue#concept-188112)。

### DATASOURCE::MNS::Queue（只读查询队列）

按必填 `QueueName` 只读查单个已有队列；运行态/统计属性与 `QueueInternalUrl` 仅数据源提供。同栈查询经 `Fn::GetAtt` 引用创建资源 `QueueName` 输出建立隐式依赖，勿硬编码同名。详见[队列创建与只读查询](knowledge://clouds/aliyun/products/mns/queue-create-and-query.md)；完整定义见[官方文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-queue)。

### DATASOURCE::MNS::Queues（账号级队列列表查询）

只读盘点账号下全部队列：`QueueName` 仅可选过滤，不改变列表语义；`RefreshOptions` 默认 `Never`（栈更新不刷新）、可选 `Always`，两属性均允许更新。输出仅 `QueueNames` 与 `Queues` 列表。详见[账号级队列盘点与列表查询](knowledge://clouds/aliyun/products/mns/queues-inventory-and-refresh.md)；完整定义见[官方文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-queues)。

### DATASOURCE::MNS::Subscription（只读查询订阅详情）

只读查已有主题下的单条订阅：`SubscriptionName` 与 `TopicName` 两项必填；`RefreshOptions` 默认 `Never`，需随栈更新回读最新配置时显式 `Always`。输出含 `SubscriptionURL`、`Endpoint`、`NotifyStrategy`、`FilterTag` 等投递配置。详见[订阅详情只读查询](knowledge://clouds/aliyun/products/mns/subscription-detail-query.md)；完整定义见[官方文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-subscription)。

### DATASOURCE::MNS::Subscriptions（主题下订阅列表查询）

只读列出主题下订阅，不创建、不修改：`TopicName` 必填、`SubscriptionName` 仅作可选过滤（省略查全部，勿套单订阅双必填）；`RefreshOptions` 仅 `Never`（默认，栈更新不刷新、为快照）/`Always`（栈更新后回读最新投递配置时显式）；三属性均可更新。输出 `SubscriptionIds` 与 `Subscriptions` 均为列表，过滤名唯一仍是列表。上述字段已核实，勿为再确认查 schema；详见[订阅列表查询与投递配置排查](knowledge://clouds/aliyun/products/mns/subscriptions-list-and-delivery-check.md)；完整定义见[官方文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-subscriptions)。

## 关键判断

- 结构化约束（Range/Length/AllowedValues）优先于截断的自然语言描述；未覆盖子字段或截断描述先查官方 schema，不凭字段名或 API/SDK 参数推断 ROS 属性层级与取值。
- 含点号的输出属性名（如 `ARN.WithSlash`）整体逐字作为 `Fn::GetAtt` 的第二个元素，不拆分层级；取值前确认属性在目标资源输出列表内，不跨类型混用（`QueueName`/`QueueNames`、`TopicName`/`TopicNames` 单值与列表分属不同数据源；`SubscriptionUrl` 与 `SubscriptionURL` 拼写不同）。
- 条件资源的输出引用须绑定相同 `Condition`，否则条件不满足时引用不存在资源。任务逐字给出逻辑 ID、参数与 `Ref`/`Fn::GetAtt` 写法时照写并回读；不补未要求的 Conditions、`AssociationProperty`、输出 `Label` 等元数据；用户明确约束优先于通用规范或示例。仅写法未给出或存疑时才读[通用 ROS 模板专题](knowledge://clouds/aliyun/products/ros/ros-template.md)与[参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 参数必填以不设 `Default` 表达，取值由调用方提供；不加规范未定义字段（如 `Required`）。`AssociationProperty`/`AssociationPropertyMetadata` 只写用户明确指定或官方可核实的取值，不凭类型名与属性名拼造。
- 本页与专题只支撑 ROS 原生 JSON 模板（`ROSTemplateFormatVersion: "2015-09-01"`）生成与离线（JSON/schema）校验，不证明云端库存、权限、部署或运行时健康。
- 字段核对顺序、schema 查询工具选择与临时失败重试见[字段核对与 schema 查询](knowledge://clouds/aliyun/products/mns/schema-field-verification.md)。
