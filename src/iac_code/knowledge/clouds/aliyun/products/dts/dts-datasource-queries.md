# 查询迁移作业与监控规则

[DTS 产品入口](knowledge://clouds/aliyun/products/dts/dts.md)

字段约束与输出以各资源的官方定义为准。

## 何时采用

- `DATASOURCE::DTS::MigrationJob`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-migrationjob)）：已知 DTS 实例 ID，需要读取该实例对应的迁移作业信息，例如创建时间、源/目的引擎、地域、规格或付费类型。它不创建或修改作业。
- `DATASOURCE::DTS::JobMonitorRule`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-jobmonitorrule)）：已知单个 DTS 任务 ID，需要查询该任务的监控告警规则。适合定点排查某个任务的延迟告警、通知状态与周期。
- `DATASOURCE::DTS::JobMonitorRules`（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-jobmonitorrules)）：没有特定任务 ID 或需要先枚举多个任务的监控规则。该资源不接收 `DtsJobId`，返回列表后再由模板逻辑筛选。
- 三个类型均为只读数据源。需要变更任务、实例或监控规则时，不能依靠 `DATASOURCE::*` 完成写操作。

## 查询依赖与接线

- `DATASOURCE::DTS::MigrationJob` 的 `DtsInstanceId` 为必填。实例在同栈创建时，可引用 `ALIYUN::DTS::Instance` 的输出 `InstanceId`；实例在栈外时，应通过参数 `Ref` 传入已存在的实例 ID。该输入是实例维度，不要与任务 ID 混用。
- `DtsInstanceId` 是实例维度输入；`DtsJobId` 是任务维度输入。实例输出 `InstanceId` 与输出 `JobId` 语义不同，不要交叉使用。
- `DATASOURCE::DTS::JobMonitorRule` 的 `DtsJobId` 为必填，用于锁定单个任务。该输入是任务 ID，不是实例 ID 或消费组 ID。
- `DATASOURCE::DTS::JobMonitorRules` 官方属性表仅列出可选 `RefreshOptions`，没有 `DtsJobId` 输入。使用前应确认账号与地域中已有配置了监控规则的任务；它不依赖同栈 `Instance` 或 `ConsumerGroup` 资源。
- `RefreshOptions` 常见取值为 `Always` 或 `Never`，只决定栈更新时是否重新查询数据源，不代表任务、实例或监控规则的状态。完整取值以官方 schema 为准。

## 输出与单复数选择

- `DATASOURCE::DTS::MigrationJob` 输出 `CreateTime`、`DestinationEndpointEngineName`、`DestinationSourceEndpointRegion`、`DtsInstanceId`、`InstanceClass`、`PaymentType`、`SourceEndpointEngineName`、`SourceEndpointRegion`。注意输出名为 `PaymentType`，与实例资源属性 `PayType` 不同。
- `DATASOURCE::DTS::JobMonitorRule` 输出 `Type`、`DtsJobId`、`Phone`、`State`、`Times`、`Period`、`DelayRuleTime`。这些字段用于展示或下游判断规则状态，不能反向修改规则。
- `DATASOURCE::DTS::JobMonitorRules` 顶层输出 `DtsJobIds` 与 `JobMonitorRules`，二者均为列表。列表项包含 `Type`、`JobType`、`State`、`Phone`、`Times`、`Period`、`NoticeValue`、`DelayRuleTime`、`JobId` 等字段。
- 列表项字段不是该数据源的顶层 `Fn::GetAtt` 目标。需要列表内字段时，应先遍历或选择列表项，再按 ROS 支持的表达式取值；不要把列表项字段直接写成顶层输出属性。
- 单数资源适合定点查询，复数资源适合枚举。二者名称只差末尾 `s`，但输入和输出不可互换；不要给复数资源补 `DtsJobId`，也不要把复数列表输出当作单个规则对象。

## 容易踩的坑

- 把 `DtsInstanceId` 当作 `DtsJobId`。迁移作业查询按实例维度输入，监控规则单数查询按任务维度输入。
- 同栈接线时引用实例输出 `JobId` 作为 `DtsInstanceId`。应使用实例输出 `InstanceId`，再由迁移作业数据源返回作业相关信息。
- 把 `PaymentType` 写成 `PayType`，或把复数输出 `DtsJobIds` 写成 `DtsJobId`。输出名与输入名的复数、大小写差异必须逐字核对。
- 将 `RefreshOptions=Never` 理解为任务或规则未启用。它只控制栈更新时的数据源刷新。
- 在无监控规则的账号/地域中使用复数数据源并期待非空列表。该资源只查询已有配置，不创建规则，也不代表任务本身健康。

## 官方来源

- `DATASOURCE::DTS::MigrationJob`：https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-migrationjob
- `DATASOURCE::DTS::JobMonitorRule`：https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-jobmonitorrule
- `DATASOURCE::DTS::JobMonitorRules`：https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-jobmonitorrules
