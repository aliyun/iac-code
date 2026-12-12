# 订阅投递可靠性与最小变更

返回主入口：[轻量消息队列（原 MNS）SMQ](knowledge://clouds/aliyun/products/mns/mns.md)。本页整理 `ALIYUN::MNS::Subscription` 的适用条件、创建约束、依赖、输出引用与栈更新边界；完整属性、`DlqPolicy` 语法与官方示例见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-subscription)。

## 何时采用

- 主题已存在、需要把消息投递到指定终端时创建订阅：订阅描述被订阅的 `TopicName` 与接收消息的 `Endpoint`，让主题消息由服务端推送到接收端。
- 下游因网络等原因无法提供回调地址时，可把订阅指向队列，消费端直接从队列取消息（[产品概述](https://help.aliyun.com/zh/mns/product-overview/what-is-mns)）。
- 投递可靠性不足时，为推送到队列的订阅开启死信投递并指定目标队列（`DlqPolicy`），或调整推送出错后的重试策略（`NotifyStrategy`）；这两类调整可随栈更新原地完成。
- 需要按消息标签分流时指定 `FilterTag`：未指定时默认不过滤、接收全部推送；指定后仅推送标签一致的消息。
- 订阅身份、端点或路由必须变化时，不能当作可靠性微调处理，应重建订阅并迁移。
- 只需回读栈外既有订阅的投递配置、不创建不修改时，改用只读数据源 `DATASOURCE::MNS::Subscription`，见[订阅详情只读查询](knowledge://clouds/aliyun/products/mns/subscription-detail-query.md)；订阅名未知或要核对主题下全部订阅的端点、重试策略与内容格式时，用 `DATASOURCE::MNS::Subscriptions` 列表查询，见[主题下订阅列表查询与投递配置排查](knowledge://clouds/aliyun/products/mns/subscriptions-list-and-delivery-check.md)。

## 创建与路由约束

- `Endpoint` 必填，官方资源文档按接收端给出格式：HTTP 回调以 `http://` 作为前缀；队列端点为 `acs:mns:{REGION}:{AccountID}:queues/{QueueName}`；邮件为 `mail:directmail:{MailAddress}`；短信为 `sms:directsms:anonymous` 或 `sms:directsms:{Phone}`。占位符由调用方替换为实际值；英文摘录对 HTTPS 回调的描述不完整，不据此扩展规则，如需 HTTPS 以官方完整定义为准。
- `PushType` 指定终端类型，官方取值为 `http`、`queue`、`mpush`、`email`、`alisms`；端点写法须与所选推送方式匹配。
- `SubscriptionName` 与 `TopicName` 必填，长度不超过 256 个字符，以英文字母开头，可包含英文字母、数字和短划线（-）；`TopicName` 还要求同一账号同一地域内唯一。字符规则来自官方文档描述，离线 JSON/schema 校验不兜底，交付说明应提示调用方按规则取名。
- `FilterTag` 可选，不超过 16 个字符；默认不进行消息过滤，指定后只有消息标签一致才推送。
- `NotifyContentFormat` 默认 `XML`，官方取值为 `XML`、`JSON`、`SIMPLIFIED`；`NotifyStrategy` 默认 `BACKOFF_RETRY`，官方取值为 `BACKOFF_RETRY`、`EXPONENTIAL_DECAY_RETRY`。默认值不等于可更新性，详见下节。
- `DlqPolicy` 为 map 型死信策略；指定时其子字段 `Enabled`（Boolean）与 `DeadLetterTargetQueue`（String）均为必填，且均允许更新。

## 最小栈更新决策

- **可原地更新**：`DlqPolicy` 与 `NotifyStrategy`。`DlqPolicy` 是 map 型策略，子属性 `Enabled` 与 `DeadLetterTargetQueue` 在策略内必填，且均允许更新。已有订阅仅提升可靠性时，保留其他订阅属性既有取值，只修改这些可变字段。
- **不允许更新**：`Endpoint`、`SubscriptionName`、`TopicName`、`FilterTag`、`NotifyContentFormat`、`PushType`。更换接收端、改过滤标签、改推送格式或终端类型、变更订阅名/主题名，都只能重建订阅并迁移，不能指望栈更新原地生效。
- 判断不可更新字段是否变化，以变更前后解析出的取值为准，与取值来自字面量还是 `Ref` 参数无关：仅把 `Endpoint` 等字段的参数引用换成另一个参数、使解析后取值变化，同样按须重建处理，不能因“只改引用”视为原地更新。
- 更新回读时，先比对变更前后的订阅资源属性：除 `DlqPolicy` 与 `NotifyStrategy` 外，`Endpoint`、`SubscriptionName`、`TopicName`、`FilterTag`、`NotifyContentFormat`、`PushType` 的既有取值应逐项保持不变；若不可更新字段变化，应按重建处理，并同步更新输出与下游引用。
- 查证顺序：变更字段是否可更新，先以官方 `ALIYUN::MNS::Subscription` 资源 schema 为准，并对照本页；不要用通用 ROS 页面或队列、主题的属性边界推断订阅。schema 工具不可用或网络失败时，退回已提供的官方摘录，并在交付说明中注明未确认项；不要为同一不确定字段反复重试。
- 最短局部片段（占位符示意，非完整模板，仅表达可原地修改的字段）：

```json
"DlqPolicy": {
  "Enabled": true,
  "DeadLetterTargetQueue": "<已有目标队列名>"
},
"NotifyStrategy": "EXPONENTIAL_DECAY_RETRY"
```

- 必须改变不可更新字段时，采用“新建订阅 → 迁移投递或消费关系 → 移除旧订阅”的路径；不要在原资源上同时改端点与死信策略并期待端点也原地生效。
- 模板编辑与云端迁移分开判断：用户在模板任务中明确要求替换某个不可更新字段时，只完成该处指定替换，其余既有属性、条件与输出逐项保留，并如实说明该变更属重建类；“新建订阅 → 迁移投递或消费关系 → 移除旧订阅”是云端既有订阅的业务迁移路径，除非用户明确要求，不要把模板改写成新旧订阅并存或额外附加迁移资源。
- `NotifyStrategy` 只决定推送出错后的重试节奏；官方摘录未给出具体重试次数或间隔，选择时不据此推断。接收端本身不可达时应先修复回调或队列，不能指望重试策略替代可用性修复。

## 依赖与迁移

- 订阅依赖被订阅主题：`TopicName` 指向已有主题，或同栈创建的主题。同栈创建时可引用主题资源的 `TopicName` 输出建立隐式依赖；栈外主题由调用方提供名称。主题命名、消息体上限与路由语义见[主题发布订阅与消息路由](knowledge://clouds/aliyun/products/mns/topic-pubsub.md)。
- 队列端点与死信目标队列依赖目标队列存在：目标队列可栈外复用或同栈先创建。同栈创建时可引用队列资源 `QueueName` 输出作为队列名来源；`Endpoint` 仍须使用队列端点完整格式，具体组合写法见官方示例。队列命名、消息体上限与创建约束见[队列创建与只读查询](knowledge://clouds/aliyun/products/mns/queue-create-and-query.md)。
- 规划消息大小时同时核对主题与目标队列的 `MaximumMessageSize`（均为 1024–65536 字节），避免主题放行的消息超过队列上限。
- 重建迁移时，`TopicName` 仍指向原主题；下游应重新引用新创建资源的 `SubscriptionUrl` 输出，不要缓存旧输出，即使业务命名沿用也回读新资源。

## 输出与易错边界

- `Fn::GetAtt` 可用输出仅 `SubscriptionUrl`、`SubscriptionName`、`TopicName`；不得取列表外属性，也不与队列或主题输出混用。含点号属性名的传法见主入口“关键判断”。
- 按条件创建订阅时，引用该订阅的输出必须与资源绑定相同 `Condition`，规则见主入口“关键判断”。
- `Endpoint` 与 `PushType` 是一组不可更新的身份配置；改端点、改推送类型、改订阅名、改主题名或改过滤标签都意味着重建。
- `FilterTag` 未写不是“过滤空标签”，而是默认不过滤；推送缺失时先核对发布消息标签与订阅过滤标签是否匹配。
- 死信配置成对出现：`DlqPolicy.Enabled` 与 `DeadLetterTargetQueue` 按官方资源文档均为必填，只写其一不符合要求。
- 更新边界不得跨类型套用：主题的 `MaximumMessageSize` / `LoggingEnabled` 可更新、`TopicName` / `Tags` 不可更新；队列的可更新属性另见队列专题。
- 本页不覆盖云端库存、权限、部署结果或运行时健康；模板生成与离线校验结论见主入口“关键判断”。
