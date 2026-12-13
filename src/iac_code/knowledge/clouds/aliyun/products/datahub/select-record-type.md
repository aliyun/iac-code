# 选择 DataHub Topic 记录类型与存储配置

返回主入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。Topic 的必填字段、项目归属、命名与输出引用见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/create-project-topic.md)。本页依据 [Topic 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)、[名词解释](https://help.aliyun.com/zh/datahub/product-overview/terms)与 `GetResourceType` 摘要；资料未覆盖的细节不推断。

## 何时采用

创建 `ALIYUN::DATAHUB::Topic` 时，先根据上游数据形态选择必填的 `RecordType`；该选择决定是否提供 `RecordSchema`，并影响下游消费方式。`Lifecycle` 与 `ShardCount` 是可选容量和存储决策，仅在用户或业务明确要求时写入。本页只覆盖创建时选型；建成后修改 `RecordType`、`RecordSchema` 等属性均被官方标注不允许更新，决策路径见[DataHub 主题配置变更与扩容排查](knowledge://clouds/aliyun/products/datahub/topic-config-change.md)。

## TUPLE 还是 BLOB

- 写入带字段结构的结构化记录选 `TUPLE`；写入非结构化字节流选 `BLOB`。官方 schema 的 `AllowedValues` 完整枚举就是 `TUPLE`、`BLOB` 这两个值。
- `TUPLE` 必须提供 `RecordSchema`；`BLOB` 不传 `RecordSchema`。这是条件必填/禁传约束，不是可选偏好。
- 经参数传入 `RecordType` 时，可在参数层用 `AllowedValues` 收敛取值，但属性最终取值仍须落在官方枚举内。

## RecordSchema 写法边界

- `RecordSchema` 在 ROS 资源 schema 中是 string，不是嵌套对象；把 schema 写成嵌套 JSON 是层级错误。
- 其字符串内容格式未被现有摘要覆盖。写入前查官方 Topic 定义或 `GetResourceType`，不要凭 DataHub SDK/API 的记忆值编造 ROS 层语法；无法确认时如实标注。

## Lifecycle 与 ShardCount

- `Lifecycle`：可选 integer，表示数据存储生命周期，最小值 1。官方[名词解释](https://help.aliyun.com/zh/datahub/product-overview/terms)将 Topic Lifecycle 描述为以天为单位、最小值 1、最大值 7（以当前页面为准）；ROS 资源定义与摘要未写明单位与上限，不要把名词解释的上限写成 ROS 校验上限。建成后服务侧修改生命周期的渠道见[DataHub 主题配置变更与扩容排查](knowledge://clouds/aliyun/products/datahub/topic-config-change.md)。
- `ShardCount`：可选 integer，初始 shard 数，最小值 1。仅在业务明确要求初始规模时写入。计划用 kafka 方式消费或 Shard 水平扩展时注意：水平扩展模式在创建 Topic 时开启，ROS Topic 属性未提供该开关，前提与待核实项见下方链接的主题变更排查专题。
- 两者取值必须为不小于 1 的整数；用户没有要求时不主动补默认值，也不要把它们提升为必填属性。
- 以上仅适用于创建时选型。主题建成后再调 `Lifecycle` 或 `ShardCount` 不是原地更新（官方全部 Topic 属性均不允许更新），服务侧伸缩与模板更新的分流见[DataHub 主题配置变更与扩容排查](knowledge://clouds/aliyun/products/datahub/topic-config-change.md)。

## 易错边界

- `TUPLE` 缺 `RecordSchema`、`BLOB` 携带 `RecordSchema`，以及 `RecordType` 取枚举外值，都会导致校验失败。
- `Lifecycle`、`ShardCount` 小于 1 或非整数会校验失败；参数引用传入时同样生效。
- 存储配置不能替代项目归属校验；Topic 必须先满足创建与复用专题中的项目名与命名约束。
