# 新建 DTS 实例

[DTS 产品入口](knowledge://clouds/aliyun/products/dts/dts.md)

字段约束与输出以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-instance)为准。

## 何时采用

- 需要新建迁移、同步或订阅实例时使用 `ALIYUN::DTS::Instance`。`Type=MIGRATION` 用于一次性或窗口期数据迁移，`Type=SYNC` 用于持续保持目标端一致，`Type=SUBSCRIBE` 用于变更跟踪并配合消费组消费增量数据。
- 如果目标只是读取已有迁移作业信息，不要创建实例，改用 `DATASOURCE::DTS::MigrationJob`。如果需要为已有订阅实例增加消费身份，使用 `ALIYUN::DTS::ConsumerGroup`，实例本身无需重建。
- 官方建议新版任务采用对应的 `*Job2` 资源与 `ALIYUN::DTS::Instance` 组合，替换旧一体化任务资源。迁移既有栈时，先确认任务类型、依赖和状态，再决定是否替换。

## 类型、规格与计费

- `Type`、`InstanceClass`、`PayType` 是创建实例的必填属性。`Type` 只能选择 `MIGRATION`、`SYNC` 或 `SUBSCRIBE`。
- `InstanceClass` 的常见示例为 `micro`、`small`、`medium`、`large`、`xlarge`、`xxlarge`。官方摘要中的规格说明主要针对迁移实例；同步或订阅实例应先查询当前 schema 与产品规格文档，再确定取值。
- `PayType` 设计时优先使用 `PrePaid`（预付费）或 `PostPaid`（按量付费）。schema 还兼容 `PayAsYouGo` 等别名；生成模板时使用规范值，避免同一栈中混用多种写法。
- 预付费需要提供 `Period`，常见取值为 `Month` 或 `Year`；`Period=Month` 时 `UsedTime` 的已核实范围为 1 至 9。年份时长未在离线摘要中完整确认，购买前以官方资源 schema 为准。
- 专属集群场景使用 `Du`，已核实范围为 1 至 100；Serverless 场景使用 `MinDu` 与 `MaxDu`，常见示例分别为 1、2、4、8、16、32 与 2、4、8、16、32。不要把 `Du` 与 `MinDu`/`MaxDu` 同时用于同一实例。
- `FeeType` 只适用于 `Type=SUBSCRIBE`，可选择 `ONLY_CONFIGURATION_FEE` 或 `CONFIGURATION_FEE_AND_DATA_FEE`。选择订阅实例时，应结合数据流量与配置费判断计费模式。
- `SyncArchitecture` 默认 `oneway`；双向同步选择 `bidirectional` 前需确认数据库与 DTS 任务支持双向链路。`AutoStart` 默认 `false`，需要创建后自动启动任务时显式设为 `true`。

## 依赖与输出

- 实例输出 `InstanceId` 与 `JobId`。`InstanceId` 用于后续以实例为对象的查询或接线；`JobId` 是作业 ID，可用于任务维度操作。
- 输入 `JobId` 与输出 `JobId` 语义不同：前者指向已有任务，后者是新作业 ID。不要把输出 `JobId` 当作 `InstanceId` 或 `DtsInstanceId` 使用。
- 同栈创建后再查询迁移作业时，数据源的 `DtsInstanceId` 可取实例输出 `InstanceId`；实例在栈外时，应通过已声明参数传入实例 ID，而不是在模板中硬编码未知 ID。
- 源/目的端点引擎属性需按实际数据库选择。离线摘要仅确认 MySQL 相关写法；其他引擎不要凭 API 字段推断 ROS 层级，先核对官方 schema。
- `DatabaseCount` 默认为 1，用于 PolarDB-X 数据库数量；需要多库时应显式配置。`ComputeUnit` 表示 ETL 处理单元，仅在确实启用数据处理时选择。

## 容易踩的坑

- 把 `InstanceClass` 的迁移实例常见值当作所有 `Type` 的完整枚举，导致同步或订阅实例规格校验失败。规格选择应结合官方 schema 与链路性能需求。
- 预付费模板缺少 `Period`，或 `PayType` 使用别名后仍按规范值推断配套字段。以当前 schema 为准，并在变更计费模式时同步复核配套属性。
- 复用任务时仍强行补齐端点参数，或新建任务时遗漏源/目的地域。先判断是否提供输入 `JobId`，再决定必填集合。
- 将 Serverless 的 `MinDu`/`MaxDu` 与专属集群的 `Du` 混配，或在非订阅实例上配置 `FeeType`。先确定实例类型与部署形态，再选择规格字段。
- 把输出 `JobId` 误当作实例 ID。实例维度接线用 `InstanceId`，任务维度操作用 `JobId`，两者不可互换。

## 官方来源

- `ALIYUN::DTS::Instance` schema 与字段说明：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-instance
- DTS 产品概览：https://help.aliyun.com/zh/dts/product-overview/what-is-dts
