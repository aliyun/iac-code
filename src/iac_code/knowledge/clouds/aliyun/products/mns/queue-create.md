# 创建队列与配置消息行为

官方资源定义：[ALIYUN::MNS::Queue](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-queue#concept-188112)。

## 何时采用

- 业务需要新队列，且延迟、保留、消费等配置随栈声明与变更时用本资源创建并管理；创建不依赖其他前置资源。
- 队列已存在、只需引用或读取运行态数据时改用[查询已有队列与读取运行状态](knowledge://clouds/aliyun/products/mns/queue-query.md)，不要重复创建。
- `Properties.QueueName`（string，必填）长度 1–256（结构化 Length 约束）；队列名由调用方提供时，用 `{"Ref": "<参数名>"}` 引用已声明的字符串参数。
- 其余属性均为可选能力，按业务需要启用并满足下列约束，不必为凑齐配置而写入未要求的取值。

## 会改变设计的配置判断

- **延迟投递**：`DelaySeconds`（integer，秒）结构化 Range 为 0–604800（最长 7 天）；官方描述文本含“0 到 60”且被截断，与结构化约束不一致时以 Range 为准。消息何时可消费的精确语义在摘录中含混，依赖该语义前先按[核对队列字段与官方定义](knowledge://clouds/aliyun/products/mns/field-verification.md)查询。
- **消息生命周期**：`MessageRetentionPeriod`（integer，秒）取值 60–604800，是消息最长存活时间（TTL），到期后无论是否已被消费均删除。
- **消费保护**：`VisibilityTimeout`（integer，秒）取值 1–43200，是消息被消费后保持 Inactive 状态的时长，按业务处理耗时设定；与 TTL 含义不同，范围不得互相套用。
- **长轮询**：`PollingWaitSeconds`（integer，秒）取值 0–30，是队列无消息时 `ReceiveMessage` 请求的最长等待时间。
- **消息体上限**：`MaximumMessageSize`（integer，字节）取值 1024–65536；默认值在官方摘录中被截断，需要时核对官方定义。
- **日志管理**：`LoggingEnabled`（boolean），`true` 启用、`false` 关闭。
- **死信策略**：`DlqPolicy`（map）为配置对象；子字段名与层级未在离线摘要中给出，启用前查询官方 schema，不得凭字段名推断嵌套层级。
- **标签**：`Tags`（list）创建时最多 20 项；每项含 `Key`（必填）与 `Value`（可选），完整路径为 `Properties.Tags[].Key`、`Properties.Tags[].Value`。

上述整数范围互不相同，不得互相套用（例如把 TTL 的下限 60 当成 `DelaySeconds` 的下限，`DelaySeconds` 实际允许 0）。

最小局部片段（仅示意 `Properties`，占位符须替换为已声明的参数名）：

```json
"Properties": { "QueueName": { "Ref": "<队列名参数>" } }
```

## 输出与依赖

- `Fn::GetAtt` 可用输出仅 `ARN.WithSlash`、`QueueName`、`QueueUrl`。
- 含点号的属性名整体作为 `Fn::GetAtt` 的第二个元素逐字传入，不拆分为嵌套层级：

```json
{ "Fn::GetAtt": ["<队列逻辑ID>", "ARN.WithSlash"] }
```

- 以 `Ref` 直接获取本资源的返回内容：离线摘要未覆盖，使用前先核对官方文档，不得假定其返回队列名。
- 同栈创建后立即查询：把数据源的 `QueueName` 指向本资源的 `QueueName` 输出以建立隐式依赖，写法见[查询已有队列与读取运行状态](knowledge://clouds/aliyun/products/mns/queue-query.md)。

## 易错边界与未确认项

- 运行态统计（如 `ActiveMessages`）、时间戳与 `QueueInternalUrl` 不在本资源输出列表内，须经数据源获取。
- 未确认项（使用前查询官方 schema，仍无法确认时在交付说明中注明，不得臆造）：`DlqPolicy` 子字段、`MaximumMessageSize` 默认值、`DelaySeconds` 消息可消费时机语义、`Ref` 返回内容。查询入口见[核对队列字段与官方定义](knowledge://clouds/aliyun/products/mns/field-verification.md)。
