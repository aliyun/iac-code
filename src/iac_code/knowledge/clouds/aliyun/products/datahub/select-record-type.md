# 选择 DataHub 记录类型与存储配置

返回主入口：[阿里云流数据处理平台 DataHub](knowledge://clouds/aliyun/products/datahub/datahub.md)。

## 何时采用

创建 `ALIYUN::DATAHUB::Topic` 前，先按上游数据形态确定必填的 `RecordType`；它决定是否必须提供 `RecordSchema`，并影响下游消费方式。存储生命周期与初始分片数属可选配置，仅在业务需要时写入。约束取自 [Topic 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)与 `GetResourceType` 属性摘要；摘要未覆盖的细节按主入口的查询入口核实，不据摘录推断。

## TUPLE 还是 BLOB

- 写入带字段结构的结构化记录选 `TUPLE`；写入非结构化字节流选 `BLOB`。完整枚举见主入口“会改变设计的关键约束”。
- 该选择直接决定 `RecordSchema` 的有无：`TUPLE` 必须指定 schema，`BLOB` 必须不传该参数。这是条件必填/禁传约束，不是可选偏好。

## RecordType 的传参与取值限制

`RecordType` 是 Topic 的必填 String 属性，产品枚举只有 `TUPLE`/`BLOB`（[Topic 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)与 `GetResourceType` 摘要）。业务取值由外部给定时按下述分层表达：

- 产品枚举是产品边界，业务把可选值收敛到子集（含只允许单一取值）是另一条取值限制，两者分层表达、不互相替代。该属性经参数传入时，参数层用 `AllowedValues` 只列业务允许的取值（单元素列表也是合法限制）；直接写定值时，定值必须是 schema 枚举成员。交付要求把取值限制交给参数层表达时，只写定值会同时丢掉输入绑定与该限制声明。
- 交付要求把外部输入逐项绑定到无默认值的必填参数时，“逐项”指每一个取自外部输入的必填属性，而不是“已经写出的参数”。`RecordType` 取值恰好固定，不是省略其输入参数与 `Ref` 绑定的理由；Topic 四个必填属性的逐项核对见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/create-project-topic.md)。
- 参数类型随属性在资源定义中的类型：`RecordType`、`RecordSchema` 为 string，用 `String`；`Lifecycle`、`ShardCount` 为 integer，用 `Number`。不要因 schema 内容形似 JSON 就改用对象/列表类参数类型。
- 参数化不改变 `RecordSchema` 的条件必填/禁传：是否必须提供仍按解析后的最终取值判定，参数的 `AllowedValues` 或默认值不能替代该判断，也不要为“可能选 TUPLE”而常备 schema。

## RecordSchema 的写法边界

- `RecordSchema` 在 ROS 中是 string 属性，不是嵌套 JSON 对象；把 schema 写成嵌套对象是层级错误。
- 其内容格式未被现有离线摘要覆盖：写入前先查官方文档或 `GetResourceType` 确认，不得凭记忆编造 schema 语法。

## Lifecycle 与 ShardCount 的按需启用

- `Lifecycle`（integer，可选）：数据存储生命周期，最小值 1。摘要未给出单位、默认值或上限，不要推断“天”等单位，需要时查官方定义。
- `ShardCount`（integer，可选）：初始 shard 数，最小值 1。
- 两者仅在用户或业务明确要求时写入，满足不小于 1 的整数约束；不主动补默认值，也不要把可选属性当作必填。

## 创建后不可更新

[Topic 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datahub-topic#concept-2478123)的属性表中，`Comment`、`RecordType`、`ProjectName`、`RecordSchema`、`TopicName`、`ShardCount`、`Lifecycle` 的“允许更新”均为否：记录类型、schema、初始分片与生命周期都按一次定值设计，创建后调整不能依赖栈更新，需评估新建主题等替代方案。具体替换行为与数据迁移方式未被现有资料覆盖，不在本页推断。

## 易错边界

- `TUPLE` 缺 `RecordSchema`、`BLOB` 携带 `RecordSchema`，均违反资源约束，是常见的校验失败原因。
- `Lifecycle`、`ShardCount` 小于 1 或非整数会校验失败；枚举与范围约束作用于属性最终取值，参数引用传入时也不例外。
- 把业务取值子集当成产品完整枚举，或把产品枚举当成业务允许范围，都会导致取值限制声明与选型判断出错；分层表达见上文。
- 记录类型只决定通道内的数据形态与消费端解析方式，不代表已配置实时计算或分发；端到端环节拆分与核实路径见[拆分 DataHub 接入、计算与分发环节](knowledge://clouds/aliyun/products/datahub/plan-stream-delivery.md)。
- 项目来源、命名与依赖决策见[创建与复用 DataHub 项目和主题](knowledge://clouds/aliyun/products/datahub/create-project-topic.md)，本页不重复。
