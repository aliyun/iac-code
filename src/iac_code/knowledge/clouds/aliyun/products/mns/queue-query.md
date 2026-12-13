# 查询已有队列与读取运行状态

官方资源定义：[DATASOURCE::MNS::Queue](https://help.aliyun.com/zh/ros/developer-reference/datasource-mns-queue)。

## 何时采用

- 复用栈外已有队列，向其他资源或输出提供其地址与配置；或需要读取消息统计、创建 / 修改时间、内网访问地址等运行态信息。
- 本资源是只读数据源，按 `Properties.QueueName`（string，必填）查询一个已存在的队列，不创建、不修改队列；新建队列见[创建队列与配置消息行为](knowledge://clouds/aliyun/products/mns/queue-create.md)。

## 依赖与写法

- **查询栈外已有队列**：`QueueName` 直接写队列名字面量，或用 `{"Ref": "<参数名>"}` 引用已声明的字符串参数，不与栈内资源形成依赖。
- **查询同栈刚创建的队列**：把 `QueueName` 设为 `{"Fn::GetAtt": ["<队列逻辑ID>", "QueueName"]}`（`QueueName` 是创建资源已核实的输出）。引用表达式建立隐式依赖，ROS 先创建队列、再解析数据源；不要把队列名硬编码为与创建资源相同的字符串，否则会丢失依赖关系。`DependsOn` 仅用于引用表达式无法表达的顺序关系，已有直接引用时隐式依赖即可保证顺序。
- 最小局部片段（仅示意数据源 `Properties`，占位符须替换为指定的逻辑 ID）：

```json
"Properties": { "QueueName": { "Fn::GetAtt": ["<队列逻辑ID>", "QueueName"] } }
```

## 栈更新时的刷新策略

`RefreshOptions`（string，可选）枚举 `Always` / `Never`（schema AllowedValues）；`Never` 表示栈更新时不刷新数据源。各取值的完整语义与默认值在摘录中未完全覆盖，不要臆断默认值；需要每次栈更新都读到队列最新状态时，先按[核对队列字段与官方定义](knowledge://clouds/aliyun/products/mns/field-verification.md)确认刷新语义再定取值。

## 输出能做什么

`Fn::GetAtt` 可用输出按用途分组（完整列表以官方定义为准）：

- 消息统计：`ActiveMessages`、`DelayMessages`、`InactiveMessages`。
- 时间：`CreateTime`、`LastModifyTime`。
- 访问地址：`QueueUrl`、`QueueInternalUrl`；两者的具体语义以官方定义为准，`QueueInternalUrl` 仅数据源提供。
- 配置回显（只读）：`QueueName`、`DelaySeconds`、`LoggingEnabled`、`MaximumMessageSize`、`MessageRetentionPeriod`、`PollingWaitSeconds`、`VisibilityTimeout`。

## 按条件切换复用与创建

按环境开关在“新建队列”与“查询已有队列”之间选择时：

- 在 `Conditions` 中用 `Fn::Equals` 比较参数引用与环境值，如 `{"Fn::Equals": [{"Ref": "<环境参数>"}, "<环境值>"]}`。
- 资源通过 `Condition` 绑定已声明的条件名；引用该资源的输出使用相同条件，避免条件不满足时引用不存在的资源。条件与函数的通用规范见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。

最短局部片段（占位符须替换，非完整模板）：

```json
"<数据源逻辑ID>": {
  "Type": "DATASOURCE::MNS::Queue",
  "Condition": "<已声明条件名>",
  "Properties": { "QueueName": { "Ref": "<队列名参数>" } }
}
```

## 易错边界与未确认项

- 创建资源的输出仅 `ARN.WithSlash`、`QueueName`、`QueueUrl`（见[创建队列与配置消息行为](knowledge://clouds/aliyun/products/mns/queue-create.md)）；消息统计、时间戳与 `QueueInternalUrl` 仅由数据源提供，`ARN.WithSlash` 仅创建资源提供。`Fn::GetAtt` 前先确认属性属于目标资源的输出列表，不得跨类型混用或取未列出的属性。
- 同名属性含义不同：数据源的 `QueueName` 输入是被查询的已有队列名，其输出 `QueueName` 才是查询结果；创建资源的 `QueueName` 输入是新队列名。
- 配置类属性在数据源上是只读回显，调整队列配置须修改创建资源的 `Properties`，不能通过数据源写入。
- 未确认项：`RefreshOptions` 各取值的完整语义与默认值、`QueueUrl` 与 `QueueInternalUrl` 的具体语义；使用前查询官方定义，仍无法确认时在交付说明中注明。
