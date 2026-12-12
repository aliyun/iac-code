# 主题下订阅列表查询与投递配置排查

返回主入口：[轻量消息队列（原 MNS）SMQ](knowledge://clouds/aliyun/products/mns/mns.md)。本页整理 `DATASOURCE::MNS::Subscriptions`（查询指定主题下的订阅信息）的适用条件、必填与可选输入、刷新决策、列表输出与投递排查核对点；完整属性与示例见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-subscriptions)。本页必填/可选、默认值与两个列表输出已按该文档核实，可直接采用，不必为已覆盖字段重复查 schema；仅标注的未确认项需另查官方定义，核对顺序与查询临时失败处理见[字段核对与 schema 查询](knowledge://clouds/aliyun/products/mns/schema-field-verification.md)。

## 何时采用

- 排查主题消息未按预期送达下游：不清楚该主题下有哪些订阅、无法逐个给出订阅名时，用本类型一次性列出该主题全部订阅，再逐项核对各订阅的终端地址格式、重试策略与消息内容格式，定位配置问题；不要按名逐条查询，也不要为排查而误新建订阅。只读查询，不创建、不修改订阅。
- 已同时知道“主题名 + 订阅名”、只需回读那一条订阅的标量输出（含 `FilterTag`、`SubscriptionURL`）时，用 `DATASOURCE::MNS::Subscription`（两项名称必填），见[订阅详情只读查询](knowledge://clouds/aliyun/products/mns/subscription-detail-query.md)；勿把那页的双必填约束套到本列表查询。
- 按输出形态选型，而不是按结果条数：本类型输出 `SubscriptionIds` 与 `Subscriptions` 恒为列表，即使 `SubscriptionName` 过滤后只剩一条仍是列表；不要因结果唯一改用单订阅查询，也不要把列表当单值传给下游字符串字段。
- 需要新建订阅、更换端点或调整投递可靠性时用 `ALIYUN::MNS::Subscription`；本数据源不能改端点、重试策略或消息格式，可更新边界与重建迁移见[订阅投递可靠性与最小变更](knowledge://clouds/aliyun/products/mns/subscription-reliability-and-update.md)。
- 查询范围是**一个主题下的订阅**，不是账号级全量：`TopicName` 必填。要跨主题盘点订阅，先用 `DATASOURCE::MNS::Topics` 取主题清单（见[账号级主题盘点与列表查询](knowledge://clouds/aliyun/products/mns/topics-inventory-and-refresh.md)），再按主题分别查询。
- 查询依赖目标主题已存在；结果是查询时刻的快照，不是实时监控，持续观测与报警需另选相应产品能力。

## 输入与依赖

三个属性官方均标注允许更新：改查询主题、过滤名或刷新策略随资源栈更新提交，不重建数据源。

- `TopicName`（String，必填，允许更新）：被查询的主题，本数据源不创建主题。栈外复用时写字面量或 `{"Ref": "<String 参数名>"}` 由调用方提供；查询同栈创建的主题时引用 `{"Fn::GetAtt": ["<主题逻辑ID>", "TopicName"]}` 建立隐式依赖，勿硬编码同名而丢失创建先于查询的顺序。
- `SubscriptionName`（String，可选，允许更新）：仅作过滤条件，省略时查询该主题下全部订阅。这是与单订阅详情查询（订阅名与主题名双必填）的关键差别：勿把双必填约束套到列表查询，也不要因单订阅查询必填订阅名就以为列表查询必须给名。过滤的匹配方式（精确/前缀/模糊）与无匹配时的空结果行为官方摘录未说明，需要时查官方定义，不推断模糊匹配、不臆造空列表或报错行为。
- 按条件启用本数据源时，引用其输出的 `Outputs` 须与资源绑定相同 `Condition`，规则见主入口“关键判断”。
- 引用主题输出只保证主题先于查询，不保证订阅先于查询；若要求列表覆盖同栈新建的订阅，用 `DependsOn` 明确订阅创建先于本查询（与[账号级主题盘点与列表查询](knowledge://clouds/aliyun/products/mns/topics-inventory-and-refresh.md)的同栈顺序处理一致）。

## 刷新策略（RefreshOptions）

- 可选、允许更新；有效值 `Never`（默认）与 `Always`：`Never` 在资源栈更新时从不刷新数据源，输出沿用此前查询的快照，可能滞后于订阅的实际配置；`Always` 在每次栈更新时重新查询最新列表与详情。
- 决策：一次性排查、取值相对稳定时沿用默认 `Never`——省略该属性与显式写 `Never` 等价，不必为表达默认值而补写；订阅配置可能已在栈外被调整、需栈更新后回读最新终端地址/重试策略/内容格式时显式写 `Always`。用户明确要求写出某取值时，即使等于默认值也按要求显式写入。
- 该策略只作用于栈更新时机，不是持续轮询、监控或报警；`Never` 下的输出不能当作实时投递状态。上述默认值与语义对本类型经官方文档核实，不跨类型套用（单队列 `DATASOURCE::MNS::Queue` 的默认值现有摘录未覆盖）。

## 输出引用（Fn::GetAtt）

可用输出仅 `SubscriptionIds` 与 `Subscriptions`，均为 List，整体引用：

- `SubscriptionIds`：订阅 ID 列表。只需要订阅清单（盘点、确认订阅是否存在、交给下游）时引用它。ID 的构造方式及其与订阅名、订阅 URL 的对应关系官方摘录未给出，不要假设等于名称或 URL。
- `Subscriptions`：订阅详情列表，官方摘录给出的列表项字段：`SubscriptionName`（不超过 256 个字符，必须以英文字母开头，可包含英文字母、数字和短划线（-））、`SubscriptionURL`、`Endpoint`、`TopicName`、`TopicOwner`（被订阅主题的拥有者，可核对是否跨账号订阅）、`NotifyStrategy`、`NotifyContentFormat`、`CreateTime`、`LastModifyTime`（可判断配置是否近期被改动；精确单位与格式摘录未给出，以官方定义为准，不臆断秒/毫秒数值）。
- 没有 `SubscriptionNames` 之类输出：订阅名从 `Subscriptions` 列表项的 `SubscriptionName` 读取，不臆造输出名。
- 官方摘录的列表项字段未列出 `FilterTag`、`DlqPolicy`、`PushType`，不推断它们在列表项中，也不据摘录断言完整定义缺失；需要核对过滤标签时用单订阅查询回读 `FilterTag`（其输出含该字段），见[订阅详情只读查询](knowledge://clouds/aliyun/products/mns/subscription-detail-query.md)。
- 大小写易错：列表项与单订阅数据源用 `SubscriptionURL`（URL 全大写），创建资源 `ALIYUN::MNS::Subscription` 的输出是 `SubscriptionUrl`，`Fn::GetAtt` 逐字区分，不跨类型混用。
- 详情字段只是 `Subscriptions` 列表项内字段，不能对本资源直接 `Fn::GetAtt` `Endpoint`、`NotifyStrategy` 等名字；需要单条订阅的标量配置时用单订阅查询。
- 最短局部片段（占位符示意，非完整模板，逻辑 ID 与参数名按用户指定逐字替换）：

```json
"Properties": {
  "TopicName": { "Ref": "<主题名参数>" }
}
```

```json
"<输出逻辑ID>": {
  "Value": { "Fn::GetAtt": ["<Subscriptions逻辑ID>", "SubscriptionIds"] }
}
```

- 只输出整个列表时上面的片段已足够；需要取列表元素或元素字段时先对列表整体 `Fn::GetAtt`，函数写法以[通用 ROS 模板专题](knowledge://clouds/aliyun/products/ros/ros-template.md)与官方函数文档为准，不要把 `Subscriptions[0].Endpoint` 之类路径拼进 `Fn::GetAtt`，也不取输出列表之外的属性名；任务逐字给出表达式时照写。

## 投递配置排查核对点

常用排查顺序（按下列字段语义归纳，逐项排除）：预期下游不在列表 → 先核对订阅是否建在预期主题、归属是否预期账号；订阅在列表但消息全部收不到 → 核对 `Endpoint` 格式与指向；仅部分消息收不到 → 核对过滤标签匹配；已推送但下游处理失败 → 核对 `NotifyContentFormat`；投递时断时续 → 核对 `NotifyStrategy` 与接收端可用性。配置疑似滞后时先按上节确认刷新策略，再下结论。

逐项对照 `Subscriptions` 列表项（字段含义与格式来自官方资源文档）：

- `Endpoint`（接收消息的终端地址）是投递异常的第一核对点，官方摘录列出四种端点格式：`HttpEndpoint` 必须以 `http://` 为前缀；`QueueEndpoint` 为 `acs:mns:{REGION}:{AccountID}:queues/{QueueName}`，核对地域、账号与队列名是否指向预期下游队列、该队列是否存在（队列侧约束见[队列创建与只读查询](knowledge://clouds/aliyun/products/mns/queue-create-and-query.md)；占位符须替换为实际值）；`MailEndpoint` 为 `mail:directmail:{MailAddress}`；`SmsEndpoint` 为 `sms:directsms:anonymous` 或 `sms:directsms:{Phone}`。端点格式与实际下游类型不匹配即配置问题；四类之外的端点形态与 HTTPS 等写法摘录未完整覆盖，以官方完整定义为准，不据此扩展规则。
- 队列端点分清“已入队”与“已消费”：推送成功仅指消息进入目标队列，下游仍须自行消费；`DelaySeconds` 延迟未到、`VisibilityTimeout` 不可见期或 TTL 到期删除都会表现为“收不到”，先经 `DATASOURCE::MNS::Queue` 的 `ActiveMessages`/`DelayMessages`/`InactiveMessages` 统计判断消息是否在队，勿直接判定订阅投递失败（语义见[队列创建与只读查询](knowledge://clouds/aliyun/products/mns/queue-create-and-query.md)）。
- `NotifyStrategy`（向 Endpoint 推送消息出错时的重试策略）：取值 `BACKOFF_RETRY`（默认）与 `EXPONENTIAL_DECAY_RETRY`。核对重试策略是否符合下游可用性预期；它只决定重试节奏，接收端本身不可达时先修复回调或队列。具体重试次数与间隔摘录未给出，不推断。
- `NotifyContentFormat`（推送的消息内容格式）：取值 `XML`（默认）、`JSON`、`SIMPLIFIED`。下游按 JSON 解析而订阅仍是默认 `XML` 时，消息虽被推送、下游仍可能解析失败；排查“已投递但处理失败”时核对该字段与下游解析方式是否一致。
- 订阅是否存在与归属：某下游不在列表中时，先确认订阅是否建在预期主题、`TopicOwner` 是否为预期账号（跨账号订阅），再考虑创建订阅；本数据源不能补建订阅。
- 过滤标签：标签不匹配表现为“部分消息收不到”，核对走单订阅查询的 `FilterTag` 与主题路由语义，见[主题发布订阅与消息路由](knowledge://clouds/aliyun/products/mns/topic-pubsub.md)。
- 查到配置不符后如何改：仅 `DlqPolicy` 与 `NotifyStrategy` 可原地更新，改端点或消息格式须重建迁移，字段划分与迁移路径见[订阅投递可靠性与最小变更](knowledge://clouds/aliyun/products/mns/subscription-reliability-and-update.md)，本页不重复；数据源本身不能修改这些配置。

## 易错边界

- 常见误选型：订阅名未知却按名逐条查询或误新建订阅；把单订阅查询的“订阅名 + 主题名双必填”套到列表查询；或反过来省略 `TopicName` 期待账号级全量订阅（本类型主题名必填）。
- 因过滤结果只有一条就改用单订阅查询或新建订阅；把列表当单值传给下游字符串字段。
- 刷新误读：以为栈更新默认会刷新（默认 `Never` 不刷新）；把 `Never` 下的投递配置当实时值；把 `Always` 当持续监控。
- 同名属性方向不同：`SubscriptionName` 在本类型上是可选过滤条件，在 `DATASOURCE::MNS::Subscription` 上是必填的被查询订阅名；`TopicName` 在两个数据源上均必填且允许更新，在创建资源 `ALIYUN::MNS::Subscription` 上必填且不可更新。
- 未确认项（使用前查官方文档，仍无法确认时在交付说明中如实注明，不得臆造）：`SubscriptionName` 过滤的匹配方式与空结果行为；`SubscriptionIds` 元素的构造；列表项字段是否完整（如 `FilterTag`）；时间字段格式；四类之外的端点形态。
- 本页只支撑 ROS 原生 JSON 模板生成与离线校验，不证明云端库存、权限、部署结果或运行时健康。
