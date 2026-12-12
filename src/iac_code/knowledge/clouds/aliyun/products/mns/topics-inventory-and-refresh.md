# 账号级主题盘点与列表查询

返回主入口：[轻量消息队列（原 MNS）SMQ](knowledge://clouds/aliyun/products/mns/mns.md)。本页整理 `DATASOURCE::MNS::Topics`（查询主题信息，省略 `TopicName` 过滤时查询账号下全部主题）的适用条件、过滤与刷新策略、输出引用与易错边界；完整属性与示例见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-topics)。

## 何时采用

- 批量盘点或复用账号下多个栈外已有主题：需要一次性取得主题名称清单与配置及运行态统计——当前消息数、消息体上限、消息最长存活时间、日志开关、创建与最近修改时间——时，用本类型一次查询得到列表，而不是用 `DATASOURCE::MNS::Topic` 逐个按名查询。
- 按输出形态选型，而不是按过滤名个数：只查一个已知名称的主题且需要标量输出（如 `TopicUrl`、`TopicInnerUrl`、单值 `MessageCount`）时，用 `DATASOURCE::MNS::Topic`（名必填），单主题输出与地址字段见[主题详情只读查询](knowledge://clouds/aliyun/products/mns/topic-detail-query.md)。
- 需要名称清单或详情列表作输出（例如把 `TopicNames` 直接交给下游）时，即使只按一个名称过滤也用本类型：`TopicName` 只是可选过滤条件，`TopicNames` / `Topics` 仍是列表，不要因过滤名唯一而改用单主题数据源或新建主题。
- 需要创建并管理主题生命周期（含调整 `MaximumMessageSize`、`LoggingEnabled` 等可更新配置）时用 `ALIYUN::MNS::Topic`；本数据源只读，不创建、不修改主题，不能替代创建资源，创建侧约束见[主题发布订阅与消息路由](knowledge://clouds/aliyun/products/mns/topic-pubsub.md)。
- 查询依赖目标账号下已存在的主题；结果是查询时刻的快照，不是实时监控，持续观测与报警需另选相应产品能力并核对官方资料。
- 查询对象是队列或订阅时改用对应数据源：队列列表见[账号级队列盘点与列表查询](knowledge://clouds/aliyun/products/mns/queues-inventory-and-refresh.md)，单订阅详情查询须“主题名 + 订阅名”双必填，见[订阅详情只读查询](knowledge://clouds/aliyun/products/mns/subscription-detail-query.md)；订阅名未知、需一次列出主题下全部订阅时用 `DATASOURCE::MNS::Subscriptions`（主题名必填、订阅名仅可选过滤），见[主题下订阅列表查询与投递配置排查](knowledge://clouds/aliyun/products/mns/subscriptions-list-and-delivery-check.md)。

## 过滤条件与刷新策略

两个属性均可选、官方均标注允许更新：调整过滤名或刷新策略按可更新字段处理，随资源栈更新提交，不因换过滤名重建数据源。

- `TopicName`（String，可选，允许更新）：仅作过滤条件，省略时查询账号下全部主题；单主题查询 `DATASOURCE::MNS::Topic` 的主题名必填，两者输入语义不同，不要把必填约束套用到本类型。过滤名可写字面量或 `{"Ref": "<String 参数名>"}` 由调用方提供。过滤的匹配方式与空结果行为官方摘录未说明，需要时查官方定义，不推断模糊匹配。
- `RefreshOptions`（String，可选，允许更新）：资源栈更新时数据源的刷新策略，有效值 `Never`（默认）与 `Always`：
  - `Never`（默认值）：更新资源栈时从不刷新数据源，沿用此前查询结果；输出中的配置与消息数是查询时刻的快照，可能滞后于实际。
  - `Always`：每次更新资源栈都刷新数据源，重新查询最新列表与统计。
  - 决策：一次性盘点、只取名称等相对稳定信息时沿用默认 `Never`——省略该属性与显式写 `Never` 等价，不必为表达默认值而补写；希望栈更新后输出反映最新配置与消息数（如主题已在栈外调整、消息持续进出）时显式写 `Always`。用户明确要求写出某取值时，即使等于默认值也按要求显式写入。
  - 该策略只作用于栈更新时机，不是持续轮询、持续观测或报警。
  - 上述默认值与语义仅对 `DATASOURCE::MNS::Topics` 经官方文档核实；单队列 `DATASOURCE::MNS::Queue` 的默认值现有摘录未覆盖，不要跨类型套用。

## 输出引用（Fn::GetAtt）

可用输出仅 `TopicNames` 与 `Topics` 两个，均为 List，整体引用：

- `TopicNames`：主题名称列表。只需要名称清单（盘点、给下游提供选择候选）时引用该属性。
- `Topics`：主题详情列表，每项包含：
  - 标识：`TopicName`（String，主题名称，同账号同地域不重复、不超过 256 字符、以英文字母开头，可包含英文字母/数字/短划线（-））。
  - 配置回显：`MaxMessageSize`（Number，发送到该主题的消息体最大长度，1024–65,536 字节即 1–64 KB，默认 65,536）、`MessageRetentionPeriod`（Number，消息在主题中最长存活时间，单位秒，到期后不论是否推送成功均删除）、`LoggingEnabled`（Boolean，日志管理开关，`true` 启用、`false` 默认停用）。
  - 运行态统计：`MessageCount`（Number，当前主题中的消息数目）。
  - 时间：`CreateTime`（主题创建时间）、`LastModifyTime`（最近修改主题属性的时间），均为 String，官方描述为“从 1970-01-01 00:00:00 到现在的时间”；精确单位与格式以官方定义为准，不臆断秒/毫秒或写成数值 epoch。
- 与单主题数据源的输出对照：`TopicName`、`MaxMessageSize`、`MessageCount`、`MessageRetentionPeriod`、`CreateTime`、`LastModifyTime`、`LoggingEnabled` 同名同义；`TopicUrl`、`TopicInnerUrl` 为单主题数据源独有，不在本类型列表项中；`ARN.WithSlash` 仅创建资源输出。取值前对照官方文档，不跨类型混用。
- 最短局部片段（占位符示意，非完整模板，逻辑 ID 按用户指定逐字替换）：

```json
"<输出逻辑ID>": {
  "Value": { "Fn::GetAtt": ["<Topics逻辑ID>", "TopicNames"] }
}
```

- 仅输出整个 `TopicNames` 或 `Topics` 列表时，用上方整体 `Fn::GetAtt` 片段即可，无需再读通用 ROS 专题；需要从列表取单个元素或元素字段时，先对列表整体 `Fn::GetAtt`，函数写法以[通用 ROS 模板专题](knowledge://clouds/aliyun/products/ros/ros-template.md)与官方函数文档为准，不要把 `Topics[0].TopicName` 之类路径拼进 `Fn::GetAtt`，也不取输出列表之外的属性名；任务逐字给出表达式时照写。

## 依赖与条件引用

- 账号级只读查询，通常不依赖栈内创建资源，过滤名来自字面量或参数即可，不与栈内资源形成依赖。
- 查询同栈创建的主题并需保证先后顺序时：`TopicName` 可引用创建资源的 `TopicName` 输出作过滤（如 `{"Fn::GetAtt": ["<主题逻辑ID>", "TopicName"]}`），引用建立隐式依赖；省略过滤查询全部主题时与同栈创建资源没有引用关系，若要求列表反映同栈新建的主题，用 `DependsOn` 明确创建先于查询。
- 按条件启用本数据源时，引用其输出的 `Outputs` 须与资源绑定相同 `Condition`，规则见主入口“关键判断”。

## 易错边界

- 常见误选型：批量盘点却用单主题查询（名必填、一次只查一个）；用数据源替代主题创建；向 `DATASOURCE::MNS::Topic` 取 `TopicNames`（该类型无此输出）；因过滤名唯一而改用单主题查询或新建主题。
- 输出名与类型：`TopicNames` 是名称列表（List），不是单主题数据源的字符串输出 `TopicName`；`Topics` 是详情列表，不是单个详情对象；写入 `TopicName` 过滤不改变输出类型，两者仍为列表，即使只按一个名称过滤。不要把列表当单值传给下游字符串字段。
- 子字段方向：`MaxMessageSize`、`MessageCount` 等在单主题数据源上是独立 `Fn::GetAtt` 输出，在本类型上只是 `Topics` 列表项内字段，不能对本资源直接 `Fn::GetAtt` 这些名字；单个主题的统计应从列表对应元素读取，或改用单主题查询。
- `TopicName` 三处含义不同：本数据源上是可选过滤条件；`DATASOURCE::MNS::Topic` 上是必填的被查询主题名；`ALIYUN::MNS::Topic` 上是新主题名且创建后不可更新（见[主题发布订阅与消息路由](knowledge://clouds/aliyun/products/mns/topic-pubsub.md)）。
- 常见误读：以为栈更新时默认会刷新（默认 `Never` 不刷新）；把 `Never` 下的 `MessageCount` 当实时值；以为列表项含公网/内网访问地址。
- 详情中的 `MaxMessageSize`、`MessageRetentionPeriod` 等是官方对输出字段的描述，属只读回显，数据源不能修改主题配置；创建侧可写属性与更新边界见[主题发布订阅与消息路由](knowledge://clouds/aliyun/products/mns/topic-pubsub.md)。
- 未确认项（使用前查官方文档，仍无法确认时在交付说明中如实注明，不得臆造）：`TopicName` 过滤的匹配方式与空结果行为；列表元素选取的具体函数用法以通用 ROS 规范与官方资料为准。
- 本页只支撑模板生成与离线校验，不证明云端库存、权限、部署结果或运行时健康。
