# 轻量消息队列（原 MNS）SMQ

轻量消息队列（原 MNS，Simple Message Queue，现称 SMQ）是阿里云的分布式消息服务，用于在分布式组件间传递数据与通知消息、构建松耦合系统；队列模型一对一消费，主题模型一对多发布订阅（[产品概述](https://help.aliyun.com/zh/mns/product-overview/what-is-mns)）。

## 核心选型

- **一对一消费 → 队列**：任务缓冲、延迟消息、长轮询；每条消息只被某一个消费者消费，多生产者多消费者并发访问，消息有效期内保障至少被成功消费一次。用 `ALIYUN::MNS::Queue` 创建。
- **一对多发布订阅 → 主题**：消息通知、事件驱动路由。消息由服务端推送到各订阅指定的接收端；订阅可按过滤标签（FilterTag）筛选消息，未指定时接收全部推送。用 `ALIYUN::MNS::Topic` 创建。
- **主题投递与可靠性 → 订阅**：为已有主题指定接收端；提升可靠性时仅死信与重试策略可原地更新，其余变更须重建迁移。用 `ALIYUN::MNS::Subscription` 创建。
- **复用已有队列 → 数据源**：只读查询不创建、不修改。按名查单个队列、要标量输出用 `DATASOURCE::MNS::Queue`（名称必填）；要名称/详情列表（盘点、批量取配置与统计）用 `DATASOURCE::MNS::Queues`（名称仅可选过滤，输出仍是列表），勿退化为逐个按名查询或新建队列。
- **复用已有订阅 → 数据源**：只回读既有订阅的投递配置，不创建、不修改，用 `DATASOURCE::MNS::Subscription`；订阅名与主题名两项必填。
- 两种模型可组合：订阅把主题消息推送到队列供消费；无回调地址的下游也可直接从队列获取（[产品概述](https://help.aliyun.com/zh/mns/product-overview/what-is-mns)）。

## 资源指引

### ALIYUN::MNS::Topic（创建主题）

创建一对多发布订阅的主题，`TopicName` 必填且创建后不可改名，`Tags` 不允许更新；主题只承担发布与路由，消息须经订阅推送到接收端才能被消费。输出 `TopicUrl`、`TopicName`、`ARN.WithSlash`。命名、消息体默认值、可更新性与 FilterTag 路由见[主题发布订阅与消息路由](knowledge://clouds/aliyun/products/mns/topic-pubsub.md)，完整属性定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-topic)。

### ALIYUN::MNS::Subscription（创建订阅）

为已有主题创建订阅，把消息推送到 `Endpoint`。`Endpoint`、`SubscriptionName`、`TopicName` 必填；仅 `DlqPolicy` 与 `NotifyStrategy` 可原地更新，其余属性变更须重建订阅并迁移。输出 `SubscriptionUrl`、`SubscriptionName`、`TopicName`。端点格式、命名、更新回读与迁移见[订阅投递可靠性与最小变更](knowledge://clouds/aliyun/products/mns/subscription-reliability-and-update.md)；完整属性见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-subscription)。

### ALIYUN::MNS::Queue（创建队列）

创建并管理一个队列，`QueueName` 必填（长度 1–256）；延迟、消息 TTL、长轮询、可见性超时、死信策略、日志与标签为可选配置。输出仅 `ARN.WithSlash`、`QueueName`、`QueueUrl`，运行态/统计类属性须经数据源获取。取值范围、依赖与易错边界见[队列创建与只读查询](knowledge://clouds/aliyun/products/mns/queue-create-and-query.md)；完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-queue#concept-188112)。

### DATASOURCE::MNS::Queue（只读查询队列）

按 `QueueName`（必填）查询一个已存在的队列，不创建、不修改；运行态/统计属性与 `QueueInternalUrl` 仅数据源提供。同栈查询用 `Fn::GetAtt` 引用创建资源的 `QueueName` 输出建立隐式依赖，勿硬编码同名字符串。依赖、刷新与输出见[队列创建与只读查询](knowledge://clouds/aliyun/products/mns/queue-create-and-query.md)；完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-queue)。

### DATASOURCE::MNS::Queues（账号级队列列表查询）

只读查询账号下全部队列，不创建、不修改。`QueueName` 仅作可选过滤（单队列查询则必填），过滤不改变输出的列表语义；`RefreshOptions` 默认 `Never`（栈更新时不刷新），可选 `Always`，两属性均允许更新。输出仅 `QueueNames` 名称列表与 `Queues` 详情列表。刷新决策与输出用法见[账号级队列盘点与列表查询](knowledge://clouds/aliyun/products/mns/queues-inventory-and-refresh.md)；完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-queues)。

### DATASOURCE::MNS::Subscription（只读查询订阅详情）

只读查询已有主题下既有订阅的详情，不创建、不修改。`SubscriptionName` 与 `TopicName` 两项必填（区别于单队列查询仅需队列名）；`RefreshOptions` 默认 `Never`，栈更新后需回读最新配置时显式选 `Always`。输出含 `SubscriptionURL`、`Endpoint`、`NotifyStrategy`、`FilterTag` 等投递配置回读项。选型与输出引用见[订阅详情只读查询](knowledge://clouds/aliyun/products/mns/subscription-detail-query.md)；完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-subscription)。

## 关键判断

- 结构化约束（Range/Length/AllowedValues）优先于截断的自然语言描述；未覆盖子字段或截断描述先查官方 schema，不凭字段名或 API/SDK 参数推断 ROS 属性层级与取值。
- 含点号的输出属性名（如 `ARN.WithSlash`）整体逐字作为 `Fn::GetAtt` 的第二个元素，不拆分层级；取值前确认属性在目标资源的输出列表内，不跨类型混用（单值 `QueueName` 与列表 `QueueNames` 分属两数据源；创建输出 `SubscriptionUrl` 与数据源输出 `SubscriptionURL` 拼写不同）。
- 按条件创建资源时，引用其输出必须与资源绑定相同的 `Condition`，否则条件不满足时输出引用不存在的资源。任务已逐字给出逻辑 ID、参数与 `Ref`/`Fn::GetAtt` 写法时，直接落实并回读，不补未要求的 Conditions、`AssociationProperty`、输出 `Label` 等元数据；用户明确约束与通用规范或示例不一致时，以用户约束为准。写法未给出或存疑时才按需读取：[ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)（条件部署、常用函数与 Outputs）、[template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)（参数规范）。
- 参数必填通过不设 `Default` 表达，取值由调用方提供；不添加规范未定义的字段（如 `Required`）。`AssociationProperty`/`AssociationPropertyMetadata` 元数据只写用户明确指定或官方可核实的取值，不凭类型名与属性名拼造。
- 本页与专题只支撑 ROS 原生 JSON 模板（`ROSTemplateFormatVersion: "2015-09-01"`）生成与离线（JSON/schema）校验，不证明云端库存、权限、部署结果或运行时健康。

## 字段核对入口

- 读取顺序：任务明确约束 → 本页资源小节 → 同产品专题（涉及时）→ 官方 schema / 产品指南 → 通用 ROS 专题（写法未给出时）。只读与本次变更相关的专题。
- 工具选择：已核实结论直接采用，不为已覆盖字段重复查 schema；仅对“未确认/查官方 schema”项或未覆盖字段用云 API 元数据工具查资源 schema（如 `aliyun_api_doc` 传 `product="ros"`、`action="GetResourceType"`、`detail="full"`，以实际签名为准，不臆造工具名或参数）；纯文档检索不能替代 schema 核对。
- 失败与重试：schema/元数据查询提示“暂时不可用”时，短候后原样重试一次；仍失败则如实报告临时失败，不据此认定 API 不受支持，改用本页与专题核实结论并注明未确认项；不反复重试、不把文档搜索当 schema。官方 URL 仅记录出处。
