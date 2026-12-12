# 账号级队列盘点与列表查询

返回主入口：[轻量消息队列（原 MNS）SMQ](knowledge://clouds/aliyun/products/mns/mns.md)。本页整理 `DATASOURCE::MNS::Queues`（只读查询指定阿里云账号下的全部队列）的适用条件、依赖、刷新策略与输出引用；完整属性与示例见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-queues)。

## 何时采用

- 批量盘点或复用账号下多个栈外已有队列：需要一次性取得队列名称、配置与运行态统计（如三类消息计数）时，用本类型一次查询得到列表，而不是用 `DATASOURCE::MNS::Queue` 逐个按名查询。
- 按输出形态选型，而不是按过滤名个数：只查一个已知名称的队列且需要标量输出（如 `ActiveMessages`、`QueueInternalUrl`）时，用 `DATASOURCE::MNS::Queue`（名必填），创建约束与单队列输出见[队列创建与只读查询](knowledge://clouds/aliyun/products/mns/queue-create-and-query.md)。
- 需要名称清单或详情列表作输出（例如把 `QueueNames` 直接交给下游）时，即使只按一个名称过滤也用本类型：`QueueName` 只是过滤条件，`QueueNames` / `Queues` 仍是列表，不要因过滤名唯一而改用单队列数据源或新建队列。
- 需要创建并管理队列生命周期时用 `ALIYUN::MNS::Queue`；本数据源只读，不创建、不修改队列，不能替代创建资源。
- 查询依赖目标账号下已存在的队列；结果是查询时刻的快照，不是实时监控，持续观测与报警走云监控（[产品概述](https://help.aliyun.com/zh/mns/product-overview/what-is-mns)）。

## 过滤条件与刷新策略

两个属性均可选、官方均标注允许更新：调整过滤名或刷新策略按可更新字段处理，随资源栈更新提交。

- `QueueName`（String，可选，允许更新）：仅作过滤条件，省略时查询账号下全部队列；单队列查询 `DATASOURCE::MNS::Queue` 的队列名必填，两者输入语义不同，不要把必填约束套用到本类型。过滤名可写字面量或 `{"Ref": "<String 参数名>"}` 由调用方提供。名称匹配方式（精确/前缀等）与空结果行为官方摘录未说明，需要时查官方定义，不推断模糊匹配。
- `RefreshOptions`（String，可选，允许更新）：资源栈更新时数据源的刷新策略，有效值 `Never`（默认）与 `Always`：
  - `Never`（默认值）：更新资源栈时从不刷新数据源，沿用此前查询结果；输出中的配置与消息计数是查询时刻的快照，可能滞后于实际。
  - `Always`：每次更新资源栈都刷新数据源，重新查询最新列表与统计。
  - 决策：一次性盘点、只取名称/地址等相对稳定信息时沿用默认 `Never`——省略该属性与显式写 `Never` 等价，不必为表达默认值而补写；希望栈更新后输出反映最新状态（如消息积压计数、最近修改时间）时显式写 `Always`。
  - 该策略只作用于栈更新时机，不是持续轮询。
  - 上述默认值与语义仅对 `DATASOURCE::MNS::Queues` 经官方文档核实；单队列 `DATASOURCE::MNS::Queue` 侧 `RefreshOptions` 的默认值与完整语义现有摘录未覆盖，使用前查其官方 schema，不要跨类型套用。

## 输出引用（Fn::GetAtt）

可用输出仅 `QueueNames` 与 `Queues` 两个，均为 List，整体引用：

- `QueueNames`：队列名称列表。只需要名称清单（盘点、给下游提供选择候选）时引用该属性。
- `Queues`：队列详情列表，每项包含：
  - 标识与地址：`QueueName`、`QueueUrl`（外网 URL）、`QueueInternalUrl`（内网 URL），按访问来源选用内外网地址。
  - 时间：`CreateTime`（创建时间）、`LastModifyTime`（最近修改队列属性的时间），均为 String，官方描述为“从 1970-01-01 00:00:00 到现在的时间”；精确单位与格式以官方定义为准，不要臆断为秒/毫秒或写成数值 epoch。
  - 配置回显：`DelaySeconds`（消息延迟秒数，延迟期满后才能被消费）、`MaximumMessageSize`（消息体上限，Byte）、`MessageRetentionPeriod`（消息最长存活秒数，到期后无论是否被取出过均删除）、`VisibilityTimeout`（消息被接收后的隐藏时长，1–43200 秒即 12 小时）、`PollingWaitSeconds`（`ReceiveMessage` 长轮询最长等待，0–30 秒）、`LoggingEnabled`（Boolean，日志管理开关，True 启用 / False 停用）。
  - 消息计数：`ActiveMessages` / `InactiveMessages` / `DelayMessages`，分别为 Active / Inactive / Delayed 状态的消息总数。
- 最短局部片段（占位符示意，非完整模板，逻辑 ID 按用户指定逐字替换）：

```json
"<输出逻辑ID>": {
  "Value": { "Fn::GetAtt": ["<Queues逻辑ID>", "QueueNames"] }
}
```

- 需要从列表取单个元素或元素字段时，先对列表整体 `Fn::GetAtt`，函数写法以[通用 ROS 模板专题](knowledge://clouds/aliyun/products/ros/ros-template.md)与官方函数文档为准，不要把 `Queues[0].QueueName` 之类路径拼进 `Fn::GetAtt`，也不取输出列表之外的属性名；任务逐字给出表达式时照写。

## 依赖与条件引用

- 账号级只读查询，通常不依赖栈内创建资源，过滤名来自字面量或参数即可，不与栈内资源形成依赖。
- 查询同栈创建的队列并需保证先后顺序时：`QueueName` 可引用创建资源的 `QueueName` 输出作过滤（如 `{"Fn::GetAtt": ["<队列逻辑ID>", "QueueName"]}`），引用建立隐式依赖；省略过滤查询全部队列时与同栈创建资源没有引用关系，若要求列表反映同栈新建的队列，用 `DependsOn` 明确创建先于查询。单队列场景的依赖写法见[队列创建与只读查询](knowledge://clouds/aliyun/products/mns/queue-create-and-query.md)。
- 按条件启用本数据源时，引用其输出的 `Outputs` 须与资源绑定相同 `Condition`，规则见主入口“关键判断”。

## 易错边界

- 常见误选型：批量盘点却用单队列查询（名必填、一次只能查一个）；用数据源替代队列创建；向 `DATASOURCE::MNS::Queue` 取 `QueueNames`（该类型无此输出）。
- 输出名与类型：`QueueNames` 是名称列表（List），不是单队列数据源的字符串输出 `QueueName`；`Queues` 是详情列表，不是单个详情对象；写入 `QueueName` 过滤也不改变输出类型，两者仍为列表。不要把列表当单值传给下游字符串字段。
- 子字段方向：`ActiveMessages`、`QueueInternalUrl` 等在单队列数据源上是独立 `Fn::GetAtt` 输出，在本类型上只是 `Queues` 列表项内字段，不能对本资源直接 `Fn::GetAtt` 这些名字；单个队列的统计应从列表对应元素读取，或改用单队列查询。
- `QueueName` 三处含义不同：本数据源上是可选过滤条件；`DATASOURCE::MNS::Queue` 上是必填的被查询队列名；`ALIYUN::MNS::Queue` 上是新队列名（长度 1–256）。
- 常见误读：以为栈更新时默认会刷新（默认 `Never` 不刷新）；把 `Never` 下的消息计数当实时值。
- 详情中的 `VisibilityTimeout` / `PollingWaitSeconds` 等范围是官方对输出字段的描述，属只读回显，不能通过数据源修改队列配置；创建侧输入的校验约束以结构化 Range 为准（见队列专题），不要把输出描述当作创建输入的唯一依据。
- 未确认项（使用前查官方文档，仍无法确认时在交付说明中如实注明，不得臆造）：`QueueName` 过滤的匹配方式与空结果行为；列表元素选取的具体函数用法以通用 ROS 规范与官方资料为准。
- 本页只支撑模板生成与离线校验，不证明云端库存、权限、部署结果或运行时健康。
