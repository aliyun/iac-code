# 订阅详情只读查询

返回主入口：[轻量消息队列（原 MNS）SMQ](knowledge://clouds/aliyun/products/mns/mns.md)。本页整理 `DATASOURCE::MNS::Subscription`（获取某个订阅的信息详情）的适用条件、双必填输入、依赖、刷新策略与输出引用；完整属性与示例见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-subscription)。

## 何时采用

- 复用栈外已有主题下的既有订阅，只需回读其投递配置（终端地址、重试策略、消息内容格式、过滤标签、主题所有者、创建与最近修改时间）或订阅 URL 时，用本数据源；只读查询，不创建、不修改订阅。
- 订阅名未知、或要一次列出该主题下全部订阅来排查投递（核对各订阅终端地址、重试策略、内容格式）时，改用 `DATASOURCE::MNS::Subscriptions`（主题名必填、订阅名仅可选过滤，输出为列表），见[主题下订阅列表查询与投递配置排查](knowledge://clouds/aliyun/products/mns/subscriptions-list-and-delivery-check.md)；本页的双必填约束只适用单订阅详情查询，不要套到列表查询。
- 需要新建订阅、调整投递可靠性或变更端点时，用 `ALIYUN::MNS::Subscription`，可更新边界与重建迁移见[订阅投递可靠性与最小变更](knowledge://clouds/aliyun/products/mns/subscription-reliability-and-update.md)；本数据源不能替代创建资源，也不能借它修改订阅配置。
- 只读对象是队列而非订阅时，改用 `DATASOURCE::MNS::Queue`（仅需队列名）或 `DATASOURCE::MNS::Queues`（列表），见[队列创建与只读查询](knowledge://clouds/aliyun/products/mns/queue-create-and-query.md)。
- 订阅就在同栈创建、所需输出创建资源已提供（如 `SubscriptionUrl`）时，直接对创建资源 `Fn::GetAtt` 取值即可，不必为回读再加数据源。
- 结果是查询时刻的快照，不是实时监控；栈更新时是否重新查询由 `RefreshOptions` 决定（见下）。

## 双必填输入与依赖

- `SubscriptionName`（String，必填，允许更新）与 `TopicName`（String，必填，允许更新）须同时提供：订阅按“主题名 + 订阅名”共同定位，缺任一项都不符合资源定义。这是与单队列只读查询（`DATASOURCE::MNS::Queue` 仅 `QueueName` 必填）的关键差别，不要按队列查询经验只传订阅名、省略主题名。
- 两项名称须对应同一条订阅：订阅名须指向该主题下的订阅；名称与所属主题不匹配时先核对取值来源。
- 两项输入均允许更新：改查询目标（换订阅名或主题名）可随栈更新提交，不涉及重建；这与创建订阅的改名须重建不同。
- 主题与订阅须已存在，本数据源不创建它们。栈外复用时两项直接写名称字面量，或各自 `{"Ref": "<String 参数名>"}` 由调用方提供，不与栈内资源形成依赖。
- 查询同栈刚创建的订阅时，两项分别引用创建资源的输出建立隐式依赖：`{"Fn::GetAtt": ["<订阅逻辑ID>", "SubscriptionName"]}` 与 `{"Fn::GetAtt": ["<订阅逻辑ID>", "TopicName"]}`（两者均为 `ALIYUN::MNS::Subscription` 已核实的输出）；不要硬编码同名字符串而丢失创建先于查询的顺序。
- 按条件启用本数据源时，引用其输出的 `Outputs` 须与资源绑定相同 `Condition`，规则见主入口“关键判断”。

## 刷新策略（RefreshOptions）

- 可选、允许更新；有效值 `Never`（默认）与 `Always`：`Never` 在资源栈更新时从不刷新数据源，输出沿用此前查询的快照，可能滞后于订阅的实际配置；`Always` 在每次栈更新时重新查询最新详情。
- 决策：一次性回读、取值相对稳定时沿用默认 `Never`，省略该属性与显式写 `Never` 等价，不必为表达默认值而补写；希望栈更新后回读最新的终端地址、重试策略、过滤标签等配置（如订阅配置已在栈外被调整）时显式写 `Always`。用户明确要求写出某取值时，即使等于默认值也按要求显式写入。
- 该策略只作用于栈更新时机，不是持续轮询。上述默认值与语义对本类型经官方文档核实，`DATASOURCE::MNS::Queues` 亦同（见[账号级队列盘点与列表查询](knowledge://clouds/aliyun/products/mns/queues-inventory-and-refresh.md)）；单队列 `DATASOURCE::MNS::Queue` 的 `RefreshOptions` 默认值现有摘录未覆盖，不要跨类型套用。

## 输出引用（Fn::GetAtt）

官方可用输出：`SubscriptionURL`、`TopicOwner`、`Endpoint`、`CreateTime`、`NotifyStrategy`、`NotifyContentFormat`、`FilterTag`、`SubscriptionName`、`LastModifyTime`、`TopicName`。按用途取用，不得取列表外属性：

- 地址与归属：`SubscriptionURL`（订阅信息的 URL）、`Endpoint`（订阅的终端地址）、`TopicOwner`（被订阅主题所有者的 AccountId，可用于核对是否跨账号订阅）。
- 投递配置回读：`NotifyStrategy`（向 Endpoint 推送消息出错时的重试策略）、`NotifyContentFormat`（推送的消息内容格式）、`FilterTag`（消息过滤标签）。均为只读回显，变更须走创建资源的更新边界（见下“易错边界”）。
- 标识与时间：`SubscriptionName`、`TopicName`、`CreateTime`（订阅创建时间）、`LastModifyTime`（最近一次修改订阅属性的时间）。时间字段的精确单位与格式官方摘录未给出，以官方定义为准，不臆断为秒/毫秒数值。
- 大小写易错点：本数据源输出是 `SubscriptionURL`（URL 全大写），创建资源 `ALIYUN::MNS::Subscription` 的输出是 `SubscriptionUrl`；`Fn::GetAtt` 逐字区分，跨资源复制表达式前先核对目标资源的可用输出列表。
- 最短局部片段（占位符示意，非完整模板，逻辑 ID 与参数名按用户指定逐字替换）：

```json
"Properties": {
  "SubscriptionName": { "Ref": "<订阅名参数>" },
  "TopicName": { "Ref": "<主题名参数>" }
}
```

```json
"<输出逻辑ID>": {
  "Value": { "Fn::GetAtt": ["<数据源逻辑ID>", "SubscriptionURL"] }
}
```

- 输出字段最小化：任务已逐字给定输出逻辑 ID 与取值表达式、并限定仅使用指定资源、属性和输出时，`Outputs` 只写要求的 `Condition` 与 `Value`，不补未要求的 `Label`、`Description`，也不加模板级 `Description`。[通用 ROS 模板专题](knowledge://clouds/aliyun/products/ros/ros-template.md)的「所有输出变量必须定义 Label」是默认最佳实践，与任务明确约束冲突时以任务约束为准（见主入口「关键判断」），不要以「补上无害」为由添加；任务未作此限定时按通用规范处理。

## 易错边界

- 只读复核：此类任务的模板应只含本数据源资源及所需参数、条件与输出，不应出现 `ALIYUN::MNS::Subscription` 创建资源；交付前回读确认两项必填输入齐备、没有新建或改动订阅，且输出逐项取自上面的返回值列表、只含任务要求的字段（元数据取舍见上「输出引用」）。
- 同名属性方向不同：`NotifyStrategy`、`NotifyContentFormat`、`FilterTag` 等在创建资源上是可写输入、在本数据源上是只读输出；回读它们不代表能经数据源修改。需要调整时按[订阅投递可靠性与最小变更](knowledge://clouds/aliyun/products/mns/subscription-reliability-and-update.md)的可更新边界处理（仅 `DlqPolicy` 与 `NotifyStrategy` 可原地更新，其余重建迁移）。
- 不取官方返回值列表之外的属性名（如 `PushType`、`DlqPolicy` 不在其中）；需要其他信息时先查官方 schema，不凭创建资源的属性名推断数据源输出。
- 订阅未指定 `FilterTag` 时不过滤、接收全部推送（[产品概述](https://help.aliyun.com/zh/mns/product-overview/what-is-mns)）；回读值为空的具体表现形式官方摘录未给出，不臆断。
- 本页只支撑模板生成与离线校验，不证明云端库存、权限、部署结果或运行时健康。
