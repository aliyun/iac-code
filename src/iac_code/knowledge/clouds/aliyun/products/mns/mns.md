# 轻量消息队列（原 MNS）SMQ

轻量消息队列（原 MNS，Simple Message Queue，现称 SMQ）是阿里云的分布式消息服务，用于在应用的分布式组件之间传递数据与通知消息、构建松耦合系统。队列模型提供一对一消费，每条消息只能被某一个消费者消费；主题模型提供一对多发布订阅，消息发布到主题后由服务端分别推送到多个订阅指定的队列（[产品概述](https://help.aliyun.com/zh/mns/product-overview/what-is-mns)）。

本页是为 SMQ 生成与离线校验 ROS 原生 JSON 模板（`ROSTemplateFormatVersion: "2015-09-01"`）的产品入口，覆盖 `ALIYUN::MNS::Queue`、`ALIYUN::MNS::Topic`、`ALIYUN::MNS::Subscription` 与 `DATASOURCE::MNS::Queue`。

## 核心选型

- **一对一消费 → 队列**：任务缓冲、延迟消息、长轮询等队列行为；支持普通/延迟队列、多生产者多消费者并发访问，消息有效期内保障至少被成功消费一次。用 `ALIYUN::MNS::Queue` 创建。
- **一对多发布订阅 → 主题**：消息通知、按业务域划分的事件驱动路由。消息发布到主题后，由服务端分别推送到多个订阅各自指定的队列；订阅可按过滤标签（FilterTag）筛选——未指定过滤标签的订阅接收全部消息，已指定的只接收消息标签匹配的推送。用 `ALIYUN::MNS::Topic` 创建。
- **主题投递与可靠性 → 订阅**：为已有主题指定接收端；提升投递可靠性时仅死信策略与重试策略可原地更新，其余变更须重建迁移。用 `ALIYUN::MNS::Subscription` 创建。
- **复用已有队列 → 数据源**：只读取已有队列的配置或运行态统计时，用 `DATASOURCE::MNS::Queue` 按名只读查询，不创建、不修改队列。
- 两种模型可组合：订阅把主题消息推送到队列，消费者仍从队列取消息；下游因网络等原因无法提供回调地址时，也可让订阅指向队列、直接从队列获取消息（见[产品概述](https://help.aliyun.com/zh/mns/product-overview/what-is-mns)）。

## 资源指引

### ALIYUN::MNS::Topic（创建主题）

创建一对多发布订阅的主题，`Properties.TopicName` 必填：同一账号同一地域下唯一，创建后不允许更新（不可改名）；`Tags` 同样不允许更新，命名与标签须在创建前定稿。消息体上限 `MaximumMessageSize` 默认 65536 字节（64 KB）。主题只承担发布与路由，仅创建主题不构成投递链路，消息须经订阅推送到接收端（如队列）才能被消费。`Fn::GetAtt` 输出 `TopicUrl`、`TopicName`、`ARN.WithSlash`。仅创建主题并引用这些输出时，本节与“关键判断”已足够；命名字符与长度细则、消息体/日志/标签的可更新性、订阅依赖与 FilterTag 路由按需读取[主题发布订阅与消息路由](knowledge://clouds/aliyun/products/mns/topic-pubsub.md)，完整属性定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-topic)。

### ALIYUN::MNS::Subscription（创建订阅）

为已有主题创建订阅，把消息推送到 `Endpoint`。`Endpoint`、`SubscriptionName`、`TopicName` 必填；仅 `DlqPolicy`（含 `Enabled`、`DeadLetterTargetQueue`）与 `NotifyStrategy` 可原地更新；`Endpoint`、`SubscriptionName`、`TopicName`、`FilterTag`、`NotifyContentFormat`、`PushType` 不可更新，取值变化即须重建订阅并迁移。`Fn::GetAtt` 输出 `SubscriptionUrl`、`SubscriptionName`、`TopicName`。端点格式、命名、依赖、更新回读与迁移见[订阅投递可靠性与最小变更](knowledge://clouds/aliyun/products/mns/subscription-reliability-and-update.md)；完整属性见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-subscription)。

### ALIYUN::MNS::Queue（创建队列）

创建并管理一个队列，`QueueName` 必填（长度 1–256）；延迟、消息 TTL、长轮询、可见性超时、死信策略、日志与标签为可选配置。`Fn::GetAtt` 输出仅 `ARN.WithSlash`、`QueueName`、`QueueUrl`；运行态/统计类属性必须经 `DATASOURCE::MNS::Queue` 获取。取值范围、同栈查询依赖与易错边界见[队列创建与只读查询](knowledge://clouds/aliyun/products/mns/queue-create-and-query.md)；完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-queue#concept-188112)。

### DATASOURCE::MNS::Queue（只读查询队列）

按 `Properties.QueueName`（必填）查询一个已存在的队列，不创建、不修改。查询同栈刚创建的队列时，用 `{"Fn::GetAtt": ["<队列逻辑ID>", "QueueName"]}` 引用创建资源输出建立隐式依赖，不要把队列名硬编码为相同字符串；查询栈外已有队列时直接写队列名或 `Ref` 已声明的字符串参数。运行态/统计类属性与 `QueueInternalUrl` 仅能由数据源获取。刷新策略与输出分组见[队列创建与只读查询](knowledge://clouds/aliyun/products/mns/queue-create-and-query.md)；完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-queue)。

## 关键判断

- 结构化约束（Range / Length / AllowedValues）与被截断的自然语言描述不一致时，以结构化约束为准；未覆盖的子字段或截断描述先查对应资源的官方 schema，不得凭字段名或 API/SDK 参数推断 ROS 属性层级与取值。
- 含点号的输出属性名（如 `ARN.WithSlash`）整体逐字作为 `Fn::GetAtt` 的第二个元素传入，不拆分为嵌套层级；`Fn::GetAtt` 前确认属性在目标资源的可用输出列表内，不跨类型混用。
- 按条件创建资源时，引用该资源的输出必须与资源绑定相同的 `Condition`，否则条件不满足时输出会引用不存在的资源。任务已逐字给出资源逻辑 ID、参数类型、`Ref` / `Fn::GetAtt` 表达式与输出且未要求 Conditions 或参数元数据时，直接落实并回读；任务未给出写法或写法存疑时才按需读取：条件部署、常用函数与 Outputs 通用规范见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数规范（`AssociationProperty`、`Label` 等）见 [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)。用户明确约束与通用规范或本页示例不一致时，以用户明确约束为准。
- 参数必填通过不设 `Default` 表达，取值由调用方提供；参数字段以官方参数规范为准，不添加规范未定义的字段（如 `Required`）。`AssociationProperty` / `AssociationPropertyMetadata` 等元数据只写用户明确指定或官方可核实的取值，不凭资源类型名与属性名拼造；主题名参数的具体取舍见[主题发布订阅与消息路由](knowledge://clouds/aliyun/products/mns/topic-pubsub.md)。
- 本页与专题只支撑模板生成与离线（JSON / schema）校验，不证明云端库存、权限、部署结果或运行时健康。

## 字段核对入口

- 读取顺序：任务明确约束 → 本页对应资源小节 → 同产品专题（仅涉及该资源或其依赖时）→ 官方资源 schema / 产品指南 → 通用 ROS 专题（仅模板写法未给出时）。只改订阅可靠性时先读订阅专题，不因无关字段展开队列或主题专题；涉及目标队列、主题依赖时再读对应专题。
- 工具选择：需要精确核对字段层级、枚举、默认值或可更新性时，用云 API 执行工具查资源 schema（如 `aliyun_api` 传 `product="ros"`、`action="GetResourceType"`、`params={"ResourceType": "<资源类型>"}`）；`aliyun_api_doc` 只查 API 文档，`aliyun_doc_search` 只检索官方文档，不能替代 schema。
- 失败与不确定项：无对应工具或调用返回网络类错误时，改用已提供的离线官方资料，并在交付说明中注明未确认项；不要反复重试网络、猜测工具签名，或把文档搜索结果当作 schema。官方 URL 仅记录出处；离线资料已覆盖的字段直接采用，不发起在线检索。
