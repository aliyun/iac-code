# 主题发布订阅与消息路由

返回主入口：[轻量消息队列（原 MNS）SMQ](knowledge://clouds/aliyun/products/mns/mns.md)。本页整理 `ALIYUN::MNS::Topic` 的适用条件、配置约束、资源依赖与输出引用；完整属性与示例见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-topic)。

## 何时采用

- 一对多扇出与通知推送：一条消息需要通知多个下游时，主题上有多个订阅，每个订阅对应不同的队列，消息发布后被分别推送到这些队列；服务端主动推送可减少消费端轮询与资源消耗（[产品概述](https://help.aliyun.com/zh/mns/product-overview/what-is-mns)）。
- 无法提供回调地址的下游：因网络等原因无法接收回调时，可让消息推送到队列，下游直接从队列获取（同上产品概述）。
- 精细路由：订阅可指定过滤标签（FilterTag）。按业务域划分多主题多订阅、用 FilterTag 分流是事件驱动架构的常见做法（官方资源文档示例场景 3）。
- 每条消息只需被一个消费者消费时，改用队列模型即可，不必引入主题，见[队列创建与只读查询](knowledge://clouds/aliyun/products/mns/queue-create-and-query.md)。

## 创建主题的配置判断

只列会改变设计或校验结论的约束，完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mns-topic)。

- 命名一次到位：`TopicName` 必填；同一账号同一地域下主题名称不能重复；长度不超过 256 个字符（结构化 Length 为 1–256）；以英文字母开头，可包含英文字母、数字和短划线（-）。该属性**不允许更新**——创建后不能通过更新栈改名，调整名称只能新建主题并迁移订阅；环境/业务前缀须在创建时确定。
- 消息体上限：`MaximumMessageSize` 取值 1024–65536 字节（1 KB–64 KB），默认 65536（64 KB），允许更新；可先按默认值上线，再随业务载荷变化调整。订阅目标队列自身的 `MaximumMessageSize` 也在 1024–65536 字节内配置（见队列专题），规划消息大小时两端一并核对，避免主题放行的大消息超出目标队列上限。
- 日志：`LoggingEnabled` 默认 `false`（停用），允许更新；需要排查消息生命周期时创建后再开启即可，无需重建主题。
- 标签：`Tags` 创建时最多 20 项，列表项 `Key` 必填、`Value` 可选，完整路径为 `Properties.Tags[].Key`、`Properties.Tags[].Value`；**不允许更新**，标签方案须在创建时确定，不能指望栈更新补挂或改标签。
- 主题名由调用方提供：`Properties.TopicName` 可写 `{"Ref": "<String 参数名>"}`，参数不设 `Default`（必填表达与元数据防拼造原则见主入口“关键判断”）。离线官方资料未给出 SMQ 名称类参数的 `AssociationProperty` 关联取值，不要把 `ALIYUN::MNS::Topic` 与属性名拼接成取值；用户明确限定仅使用指定资源、属性和输出时，参数只保留要求的字段，不额外补元数据，其余情况按[参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)处理，与用户明确约束冲突时以用户约束为准。
- 字符规则不由结构化 schema 兜底：`TopicName` 的结构化约束只有 Length 1–256，“以英文字母开头、可含字母数字短划线”来自官方文档描述。离线 JSON / schema 校验不会拦截违反字符规则的名称，交付说明中应提示调用方按该规则取名。

## 依赖与组合

- 主题可独立创建，但只承担发布与路由；仅创建主题、不建立订阅关系时，消费端收不到消息。实现发布订阅还需订阅与目标队列：官方示例场景 2 在同一模板中创建主题、订阅队列并建立订阅关系；场景 3 创建多主题多订阅并用 FilterTag 精细路由。订阅所用资源类型与属性（含 FilterTag 的层级）以该资源文档中的示例为准，本页不推断。
- 过滤语义：未指定过滤标签的订阅，无论消息是否带标签都接收推送；已指定过滤标签的订阅，只接收消息标签匹配的推送。路由不符预期时，先核对订阅过滤标签与发布消息的标签是否匹配。
- 同栈组合：下游资源或输出通过 `Fn::GetAtt` 引用主题输出（如 `TopicName`、`TopicUrl`）即建立隐式依赖，ROS 按引用顺序创建；对主题用 `Ref` 的返回内容现有来源未覆盖，使用前核对官方文档。
- 主题名在同一账号同一地域内唯一：多栈、多环境创建前先规划命名前缀，避免重名冲突。

## 输出与条件引用

- `Fn::GetAtt` 可用输出：`TopicUrl`（所创建主题的 URL）、`TopicName`（主题名称）、`ARN.WithSlash`（主题的 ARN）；不得取列表之外的属性。含点号属性名的传法见主入口“关键判断”。
- 按条件创建主题时，输出与资源绑定相同 `Condition` 的规则见主入口“关键判断”；条件部署通用规范见 [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 最短局部片段（占位符示意，非完整模板，逻辑 ID 与条件名按用户指定逐字替换）：

```json
"<输出逻辑ID>": {
  "Condition": "<与主题资源相同的条件名>",
  "Value": { "Fn::GetAtt": ["<主题逻辑ID>", "TopicUrl"] }
}
```

## 易错边界

- 属性集不同：官方资源文档为 Topic 列出的属性是 `TopicName`、`LoggingEnabled`、`MaximumMessageSize`、`Tags`，不要把队列的延迟、TTL、长轮询、可见性超时等属性套用到主题上。
- 命名规则不得互相套用：主题名有“英文字母开头、可含字母数字短划线”的字符规则；队列的离线摘要仅给出长度 1–256，字符规则未覆盖。
- 可更新性不同：`TopicName` 与 `Tags` 创建后不可更新；`MaximumMessageSize` 与 `LoggingEnabled` 可更新。改名或改标签不能指望栈更新生效。
- 输出名不同：主题输出 `TopicUrl` / `TopicName` / `ARN.WithSlash`，队列输出 `QueueUrl` / `QueueName` / `ARN.WithSlash`，不跨类型混用；主题创建资源不提供消费位点、消息统计类输出，队列侧统计见[队列创建与只读查询](knowledge://clouds/aliyun/products/mns/queue-create-and-query.md)，主题当前消息数等详情可经 `DATASOURCE::MNS::Topic` 只读查询（见[主题详情只读查询](knowledge://clouds/aliyun/products/mns/topic-detail-query.md)）。
