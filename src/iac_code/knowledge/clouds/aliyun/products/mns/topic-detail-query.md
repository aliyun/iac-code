# 主题详情只读查询

返回主入口：[轻量消息队列（原 MNS）SMQ](knowledge://clouds/aliyun/products/mns/mns.md)。本页整理 `DATASOURCE::MNS::Topic`（获取单个主题的详情信息）的适用条件、输入与依赖、刷新策略与输出引用；完整属性与示例见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-topic)。

## 何时采用

- 复用栈外已有主题，需要回读配置与运行态统计——消息最长存活时间、消息体最大长度、当前消息数、日志开关、公网/内网访问地址、创建与最近修改时间——而不创建、不修改主题时，用本数据源。
- 主题就在同栈创建、所需输出创建资源已提供（`TopicUrl`、`TopicName`、`ARN.WithSlash`）时，直接对 `ALIYUN::MNS::Topic` 的输出 `Fn::GetAtt` 取值，不为回读另加查询；创建资源不提供消息数等运行态统计与 `TopicInnerUrl`，确需这些输出才引入本数据源（创建侧约束见[主题发布订阅与消息路由](knowledge://clouds/aliyun/products/mns/topic-pubsub.md)）。
- 需要新建主题或调整其可更新配置（如 `MaximumMessageSize`、`LoggingEnabled`）时用 `ALIYUN::MNS::Topic`；本数据源只读，不能替代创建，也不能借它修改主题。
- 只读对象是队列或订阅时改用对应数据源：队列见[队列创建与只读查询](knowledge://clouds/aliyun/products/mns/queue-create-and-query.md)与[账号级队列盘点与列表查询](knowledge://clouds/aliyun/products/mns/queues-inventory-and-refresh.md)，单订阅详情查询须“主题名 + 订阅名”双必填，见[订阅详情只读查询](knowledge://clouds/aliyun/products/mns/subscription-detail-query.md)，订阅名未知、需列出主题下全部订阅时用 `DATASOURCE::MNS::Subscriptions`（主题名必填、订阅名仅可选过滤），见[主题下订阅列表查询与投递配置排查](knowledge://clouds/aliyun/products/mns/subscriptions-list-and-delivery-check.md)；需要账号级主题名称/详情列表（盘点多个主题）时改用 `DATASOURCE::MNS::Topics`，见[账号级主题盘点与列表查询](knowledge://clouds/aliyun/products/mns/topics-inventory-and-refresh.md)。
- 结果是查询时刻的快照，不是实时监控；栈更新时是否重新查询由 `RefreshOptions` 决定（见下）。

## 输入与依赖

- `TopicName`（String，必填，允许更新）是唯一定位输入：按名称查询单个已有主题，无需其他必填字段；这是与订阅查询双必填（主题名 + 订阅名）的关键差别。主题须已存在，本数据源不创建。
- 栈外复用时 `TopicName` 写名称字面量，或 `{"Ref": "<String 参数名>"}` 由调用方提供（参数不设 `Default` 表达必填），不与栈内资源形成依赖。
- `TopicName` 允许更新：换查询主题随资源栈更新提交，不涉及数据源重建。这与创建资源 `TopicName` 不可更新（改名须新建主题并迁移订阅）方向相反，勿互相套用。
- 查询同栈刚创建的主题时，`TopicName` 写 `{"Fn::GetAtt": ["<主题逻辑ID>", "TopicName"]}`（创建资源已核实的输出）建立隐式依赖，先创建后查询；不要硬编码同名字符串丢失顺序。仅确需创建资源不提供的输出时才这样做。
- 按条件启用本数据源时，引用其输出的 `Outputs` 须与资源绑定相同 `Condition`，规则见主入口“关键判断”。

## 刷新策略（RefreshOptions）

- 可选、允许更新；有效值 `Never`（默认）与 `Always`：`Never` 在资源栈更新时从不刷新数据源，输出沿用此前查询的快照，可能滞后于主题实际配置与消息数；`Always` 在每次栈更新时重新查询最新详情。
- 决策：一次性回读、取值相对稳定（地址、创建时间、配置上限）时沿用默认 `Never`——省略该属性与显式写 `Never` 等价，不必为表达默认值而补写；希望栈更新后输出反映最新消息数、日志开关或最近修改时间（如主题配置已在栈外调整、消息持续进出）时显式写 `Always`。用户明确要求写出某取值时，即使等于默认值也按要求显式写入。
- 该策略只作用于栈更新时机，不是持续轮询、持续观测或报警；需另选相应产品能力并核对官方资料。`Never` 下的 `MessageCount` 等运行态是查询时刻快照，交付说明应注明时效，不当实时监控用。
- 上述默认值与语义对本类型经官方文档核实，`DATASOURCE::MNS::Queues`、`DATASOURCE::MNS::Topics` 与 `DATASOURCE::MNS::Subscription` 亦同（分别见[账号级队列盘点与列表查询](knowledge://clouds/aliyun/products/mns/queues-inventory-and-refresh.md)、[账号级主题盘点与列表查询](knowledge://clouds/aliyun/products/mns/topics-inventory-and-refresh.md)、[订阅详情只读查询](knowledge://clouds/aliyun/products/mns/subscription-detail-query.md)）；单队列 `DATASOURCE::MNS::Queue` 的默认值现有摘录未覆盖，不要跨类型套用。

## 输出引用（Fn::GetAtt）

官方可用输出：`MessageRetentionPeriod`、`CreateTime`、`TopicUrl`、`MaxMessageSize`、`LastModifyTime`、`MessageCount`、`TopicInnerUrl`、`LoggingEnabled`、`TopicName`。按用途取用，不得取列表外属性：

- 配置回读：`MessageRetentionPeriod`（消息在主题中最长存活时间）、`MaxMessageSize`（发送到该主题的消息体最大长度）、`LoggingEnabled`（是否开启日志管理功能）。均为只读回显，数据源不能修改配置；创建侧可写属性与更新边界见[主题发布订阅与消息路由](knowledge://clouds/aliyun/products/mns/topic-pubsub.md)。
- 运行态统计：`MessageCount`（当前该主题中消息数目）。创建资源无此输出，是引入本数据源的典型理由；注意快照时效（见刷新策略）。
- 地址与标识：`TopicUrl`（主题的公网访问地址）、`TopicInnerUrl`（主题的内网访问地址）、`TopicName`。公网/内网按访问来源选用；`ARN.WithSlash` 仅创建资源提供，本数据源不输出。
- 时间：`CreateTime`（主题的创建时间）、`LastModifyTime`（修改主题属性信息的最近时间）。精确格式官方摘录未给出，以官方定义为准，不臆断秒/毫秒。
- 最短局部片段（占位符示意，非完整模板，逻辑 ID 与参数名按用户指定逐字替换）：

```json
"Properties": {
  "TopicName": { "Ref": "<主题名参数>" }
}
```

```json
"<输出逻辑ID>": {
  "Value": { "Fn::GetAtt": ["<数据源逻辑ID>", "MessageCount"] }
}
```

## 易错边界

- 只读复核：此类任务的模板应只含本数据源资源及所需参数、条件与输出，不应出现 `ALIYUN::MNS::Topic` 创建资源；交付前回读确认 `TopicName` 已提供、没有新建或改动主题，且输出逐项取自上面的返回值列表（元数据取舍见主入口“关键判断”）。
- 输出名逐字核对：本数据源输出是 `MaxMessageSize`，创建资源输入是 `MaximumMessageSize`，两者不同名，跨资源复制表达式前先核对目标资源的可用输出/属性列表；`LoggingEnabled` 两边同名但方向不同（创建为可写输入、数据源为只读输出）。
- `TopicUrl` 在创建与数据源两侧同名可用，但 `TopicInnerUrl`、`MessageCount` 等仅数据源提供，`ARN.WithSlash` 仅创建提供；不跨类型取值。
- 常见误选型：需回读统计却新建主题；同栈创建主题后仍为其 `TopicName`、`TopicUrl` 另加数据源；把官方描述的“单个主题详情”当账号级列表枚举（需名称/详情列表改用 `DATASOURCE::MNS::Topics`，见[账号级主题盘点与列表查询](knowledge://clouds/aliyun/products/mns/topics-inventory-and-refresh.md)）；把默认 `Never` 当作“栈更新会刷新”，或把 `MessageCount` 当实时值。
- 未确认项（使用前查官方文档，仍无法确认时在交付说明中如实注明，不得臆造）：主题不存在或名称不匹配时的行为；时间字段的精确格式。
- 本页只支撑模板生成与离线校验，不证明云端库存、权限、部署结果或运行时健康。
