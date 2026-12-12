# 轻量消息队列（原 MNS）SMQ

轻量消息队列（原 MNS，Simple Message Queue，现称 SMQ）是阿里云的分布式消息服务，用于在应用的分布式组件之间传递数据与通知消息、构建松耦合系统。队列模型提供一对一消费，主题模型提供一对多发布订阅（[产品概述](https://help.aliyun.com/zh/mns/product-overview/what-is-mns)）。

本页是 SMQ 生成与离线校验 ROS 原生 JSON 模板（`ROSTemplateFormatVersion: "2015-09-01"`）的产品入口。

## 核心选型

- **一对一消费 → 队列**：任务缓冲、延迟消息、长轮询等队列行为，每条消息只被某一个消费者消费；多生产者多消费者并发访问，消息有效期内保障至少被成功消费一次。用 `ALIYUN::MNS::Queue` 创建。
- **一对多发布订阅 → 主题**：消息通知、按业务域划分的事件驱动路由。消息由服务端分别推送到各订阅指定的队列；订阅可按过滤标签（FilterTag）筛选匹配的消息，未指定时接收全部推送。用 `ALIYUN::MNS::Topic` 创建。
- **主题投递与可靠性 → 订阅**：为已有主题指定接收端；提升投递可靠性时仅死信策略与重试策略可原地更新，其余变更须重建迁移。用 `ALIYUN::MNS::Subscription` 创建。
- **复用已有队列 → 数据源**：只读查询不创建、不修改队列。按名查单个队列、要标量输出用 `DATASOURCE::MNS::Queue`（名称必填）；要名称/详情列表（盘点账号下队列、批量取配置与运行态统计）用 `DATASOURCE::MNS::Queues`（名称仅可选过滤，过滤后输出仍是列表），勿退化为逐个按名查询或新建队列。
- 两种模型可组合：订阅把主题消息推送到队列，消费者从队列取消息；无法提供回调地址的下游也可直接从队列获取（见[产品概述](https://help.aliyun.com/zh/mns/product-overview/what-is-mns)）。

## 资源指引

### ALIYUN::MNS::Topic（创建主题）

创建一对多发布订阅的主题，`Properties.TopicName` 必填且创建后不可改名，`Tags` 同样不允许更新。主题只承担发布与路由，消息须经订阅推送到接收端（如队列）才能被消费。`Fn::GetAtt` 输出 `TopicUrl`、`TopicName`、`ARN.WithSlash`。命名与唯一性细则、消息体默认值、可更新性、订阅依赖与 FilterTag 路由按需读取[主题发布订阅与消息路由](knowledge://clouds/aliyun/products/mns/topic-pubsub.md)，完整属性定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-topic)。

### ALIYUN::MNS::Subscription（创建订阅）

为已有主题创建订阅，把消息推送到 `Endpoint`。`Endpoint`、`SubscriptionName`、`TopicName` 必填；仅 `DlqPolicy`（含 `Enabled`、`DeadLetterTargetQueue`）与 `NotifyStrategy` 可原地更新，其余属性不可更新，取值变化即须重建订阅并迁移。`Fn::GetAtt` 输出 `SubscriptionUrl`、`SubscriptionName`、`TopicName`。端点格式、命名、更新回读与迁移见[订阅投递可靠性与最小变更](knowledge://clouds/aliyun/products/mns/subscription-reliability-and-update.md)；完整属性见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-subscription)。

### ALIYUN::MNS::Queue（创建队列）

创建并管理一个队列，`QueueName` 必填（长度 1–256）；延迟、消息 TTL、长轮询、可见性超时、死信策略、日志与标签为可选配置。`Fn::GetAtt` 输出仅 `ARN.WithSlash`、`QueueName`、`QueueUrl`；运行态/统计类属性必须经数据源获取。取值范围、同栈查询依赖与易错边界见[队列创建与只读查询](knowledge://clouds/aliyun/products/mns/queue-create-and-query.md)；完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-queue#concept-188112)。

### DATASOURCE::MNS::Queue（只读查询队列）

按 `Properties.QueueName`（必填）查询一个已存在的队列，不创建、不修改。查询同栈刚创建的队列时，用 `Fn::GetAtt` 引用创建资源的 `QueueName` 输出建立隐式依赖，不要硬编码同名字符串；栈外队列直接写名或 `Ref` 字符串参数。运行态/统计类属性与 `QueueInternalUrl` 仅能由数据源获取。刷新策略与输出分组见[队列创建与只读查询](knowledge://clouds/aliyun/products/mns/queue-create-and-query.md)；完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-queue)。

### DATASOURCE::MNS::Queues（账号级队列列表查询）

只读查询指定账号下全部队列，不创建、不修改队列。`QueueName` 仅作可选过滤（单队列查询则必填），过滤不改变输出的列表语义；`RefreshOptions` 默认 `Never`（栈更新时不刷新数据源），可选 `Always`（每次栈更新都刷新），两属性均允许更新。`Fn::GetAtt` 仅返回 `QueueNames` 名称列表与 `Queues` 详情列表。刷新决策与列表输出用法见[账号级队列盘点与列表查询](knowledge://clouds/aliyun/products/mns/queues-inventory-and-refresh.md)；完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-queues)。

## 关键判断

- 结构化约束（Range/Length/AllowedValues）优先于被截断的自然语言描述；未覆盖的子字段或截断描述先查官方 schema，不凭字段名或 API/SDK 参数推断 ROS 属性层级与取值。
- 含点号的输出属性名（如 `ARN.WithSlash`）整体逐字作为 `Fn::GetAtt` 的第二个元素，不拆分嵌套层级；`Fn::GetAtt` 前确认属性在目标资源的可用输出列表内，不跨类型混用（单值 `QueueName` 与列表 `QueueNames` 分属两个数据源类型）。
- 按条件创建资源时，引用该资源的输出必须与资源绑定相同的 `Condition`，否则条件不满足时输出会引用不存在的资源。任务已逐字给出逻辑 ID、参数与 `Ref`/`Fn::GetAtt` 写法且未要求 Conditions 或参数元数据时，直接落实并回读，不补 `AssociationProperty`、输出 `Label` 等未要求的元数据，也不必为此展开参数专题；写法未给出或存疑时才按需读取：条件部署、常用函数与 Outputs 见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数规范（`AssociationProperty`、`Label` 等）见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。用户明确约束与通用规范或本页示例不一致时，以用户约束为准。
- 参数必填通过不设 `Default` 表达，取值由调用方提供；不添加参数规范未定义的字段（如 `Required`）。`AssociationProperty`/`AssociationPropertyMetadata` 等元数据只写用户明确指定或官方可核实的取值，不凭资源类型名与属性名拼造。
- 本页与专题只支撑模板生成与离线（JSON / schema）校验，不证明云端库存、权限、部署结果或运行时健康。

## 字段核对入口

- 读取顺序：任务明确约束 → 本页对应资源小节 → 同产品专题（涉及时）→ 官方资源 schema / 产品指南 → 通用 ROS 专题（写法未给出时）。只读与本次变更相关的专题，不因无关字段展开其他专题。
- 工具选择：本页与专题已核实的字段结论直接采用，不为已覆盖字段重复查询 schema；仅对标注“未确认/查官方 schema”的项或未覆盖字段，用云 API 元数据工具查资源 schema（如 `aliyun_api_doc` 传 `product="ros"`、`action="GetResourceType"`、`detail="full"`），以工具实际签名为准，不臆造工具名或参数；纯文档检索不能替代未确认项的 schema 核对。
- 失败与重试：schema/元数据查询提示“暂时不可用”时，短候后原样重试一次；仍失败则如实报告临时失败，不据此认定 API 不受支持，改用本页与专题的核实结论并在交付说明注明未确认项；不反复重试、不把文档搜索当 schema。官方 URL 仅记录出处。
