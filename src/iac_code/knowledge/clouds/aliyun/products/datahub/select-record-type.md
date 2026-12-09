# 选择 DataHub 记录类型与存储配置

返回主入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。

## 何时采用

创建 `ALIYUN::DATAHUB::Topic` 前，先按上游数据形态确定必填的 `RecordType`；它决定是否必须提供 `RecordSchema`，并影响下游消费方式。存储生命周期与初始分片数属可选配置，仅在业务需要时写入。约束取自 [Topic 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)与 `GetResourceType` 属性摘要；摘要未覆盖的细节按主入口的查询入口核实，不据摘录推断。

## TUPLE 还是 BLOB

- 写入带字段结构的结构化记录选 `TUPLE`；写入非结构化字节流选 `BLOB`。完整枚举见主入口“会改变设计的关键约束”；经参数传入时可在参数层用 `AllowedValues` 收敛取值。
- 该选择直接决定 `RecordSchema` 的有无：`TUPLE` 必须指定 schema，`BLOB` 必须不传该参数。这是条件必填/禁传约束，不是可选偏好。

## RecordSchema 的写法边界

- `RecordSchema` 在 ROS 中是 string 属性，不是嵌套 JSON 对象；把 schema 写成嵌套对象是层级错误。
- 其内容格式未被现有离线摘要覆盖：写入前先查官方文档或 `GetResourceType` 确认，不得凭记忆编造 schema 语法。

## Lifecycle 与 ShardCount 的按需启用

- `Lifecycle`（integer，可选）：数据存储生命周期，最小值 1。摘要未给出单位、默认值或上限，不要推断“天”等单位，需要时查官方定义。
- `ShardCount`（integer，可选）：初始 shard 数，最小值 1。
- 两者仅在用户或业务明确要求时写入，满足不小于 1 的整数约束；不主动补默认值，也不要把可选属性当作必填。

## 易错边界

- `TUPLE` 缺 `RecordSchema`、`BLOB` 携带 `RecordSchema`，均违反资源约束，是常见的校验失败原因。
- `Lifecycle`、`ShardCount` 小于 1 或非整数会校验失败；枚举与范围约束作用于属性最终取值，参数引用传入时也不例外。
- 项目来源、命名与依赖决策见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/create-project-topic.md)，本页不重复。
