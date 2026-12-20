# 核对已有 Topic 分区与存储引擎

返回[消息队列Kafka版产品入口](knowledge://clouds/aliyun/products/kafka/kafka.md)。

何时采用：已经知道实例 ID 与 Topic 名称，需要在调整消费并行度等决策前核对某个已有 Topic 的分区数、存储引擎或状态时，声明 `DATASOURCE::KAFKA::Topics` 作只读查询（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-topics)）。该类型只读取信息，不创建 Topic、不修改分区数、不接管 Topic 生命周期；实例级配置、接入点与网络位置查询用 `DATASOURCE::KAFKA::Instance`，见[查询已有实例与获取接入点](knowledge://clouds/aliyun/products/kafka/kafka-query-instance.md)。

## 必填定位条件与依赖

官方属性表要求同时提供两个定位输入，缺一不可；两者均为 string、必填、允许更新：

- `InstanceId`：Topic 所属实例 ID。复用栈外实例时用 `Ref` 绑定实例 ID 参数；同栈创建实例后查询时用 `Fn::GetAtt` 取 `ALIYUN::KAFKA::Instance` 的 `InstanceId`，让 ROS 建立“先实例、后 Topic 查询”的依赖。
- `Topic`：要查询的 Topic 名称。它是查询条件，不是要写入的新名称；漏掉它不满足官方属性定义，不能靠猜测 Topic 名、复用实例查询参数或数据源返回值补齐。属性名是 `Topic`，不是 `TopicName`；官方未给出省略该字段列出全部 Topic 的方式，不要因资源名是复数而臆造列表、数组或通配取值。

复用栈外实例时，两个定位条件都绑定明确的输入来源，例如最短属性片段：

```json
"InstanceId": {"Ref": "<实例参数名>"},
"Topic": {"Ref": "<Topic参数名>"}
```

同栈创建实例后查询 Topic 时，实例 ID 可取实例资源输出，Topic 名称仍须来自明确的输入或既知值，不能从实例资源输出推断：

```json
"InstanceId": {"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}
```

官方属性表仅列出 `InstanceId`、`Topic` 与 `RefreshOptions`，不要把返回字段搬进 `Properties` 当输入。“允许更新”只表示查询条件在栈更新时可以更新，不表示这些字段会修改云端 Topic。

## 刷新条件与结果解读

`RefreshOptions`（string，可选，允许更新）取值仅 `Never`/`Always`：未写时默认 `Never`，栈更新不重新查询；仅当下游确需随栈更新读取最新 Topic 信息时才显式设为 `Always`，使栈更新时重新查询。刷新只改变数据源重新读取的行为，不证明 Topic 分区数、存储引擎或任何云端配置已被修改；配置是否变化须另行按官方操作文档与实例/Topic 实际状态核对。

“可选”描述的是资源属性本身；把该字段暴露为模板参数时，参数的必填性、默认值与取值范围仍须分别核对，不要用另一资源或返回字段的同名/近似字段推断。字段归属与参数映射复核见[Kafka ROS schema 与字段边界核对](knowledge://clouds/aliyun/products/kafka/schema-verification.md)。

## 返回字段归属

输出经 `Fn::GetAtt` 读取本资源的 `Topics`（Topic 信息列表），字段明细在列表项中：

- 消费并行度核对常用：`Topic`（Topic 名称）、`PartitionNum`（分区数量，Number）、`StatusName`（服务状态名称）、`LocalTopic`（Topic 的存储引擎）。
- 其他返回字段：`InstanceId`、`Tags`、`Remark`、`CompactTopic`、`CreateTime`（毫秒时间戳）、`QuotaData`。
- `CompactTopic` 官方仅说明为 `LocalTopic` 配置为 true 时会配置日志清理策略；其完整日志清理语义、取值与变更方式未在现有摘录中给出，以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-kafka-topics)与[产品文档](https://help.aliyun.com/zh/apsaramq-for-kafka/cloud-message-queue-for-kafka/)为准，不要据字段名推断。

上述字段均为返回信息，不是查询输入，也不要把列表成员写成该资源的一级输出属性。模板输出读取资源实际返回的 `Topics`，例如最短片段：`{"Fn::GetAtt": ["<数据源逻辑ID>", "Topics"]}`；列表项内字段的具体取用方式以 ROS 返回结构与官方示例为准。

## 查询与变更的边界

- 创建、修改分区或日志清理策略不是本资源能力：资料未提供用该数据源写入配置的路径，不能把查询模板改造成“创建/改分区”模板；实例资源的 `PartitionNum` 是实例分区数购买/更新属性，与本资源返回的 Topic 分区数不是同一字段，不能互相顶替。确需变更时先用本查询确认现状，再使用官方支持的创建或修改方式，并单独验证变更结果。
- 输出仍旧值时，先区分三件事：是否漏了必填 `Topic`、是否读取了错误的返回层级或字段、是否未设 `Always` 导致栈更新没有重新查询；确认后再核对云端实际状态，不把刷新成功当作配置变更成功。
- `DATASOURCE::KAFKA::Instance` 与本资源用途不同：前者查实例配置和接入点，不返回上述 Topic 列表；后者必填 Topic 名称并返回 Topic 信息。
- 未覆盖字段、取值或嵌套层级按[Kafka ROS schema 与字段边界核对](knowledge://clouds/aliyun/products/kafka/schema-verification.md)查官方定义，不凭 Kafka OpenAPI/SDK 参数推断，也不把部分描述当成完整枚举或校验白名单。
- 源实例迁往新实例时，不要把本资源的源绑定直接改成目标；保留源基线、单独绑定目标并按切换前清单核对，见[迁移 Topic 查询基线与切换前核对](knowledge://clouds/aliyun/products/kafka/kafka-migrate-topic-query.md)。
