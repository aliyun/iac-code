# 创建 DTS 实例

用 `ALIYUN::DTS::Instance` 创建 DTS 实例，承载数据迁移、数据同步或数据订阅（变更跟踪）任务；属性均为资源 `Properties` 下的平铺字段。官方资源文档建议用新版资源组合替代旧版任务资源：旧版 `ALIYUN::DTS::MigrationJob` 对应 `ALIYUN::DTS::MigrationJob2` + `ALIYUN::DTS::Instance`，旧版 `ALIYUN::DTS::SynchronizationJob` 对应 `ALIYUN::DTS::SynchronizationJob2` + `ALIYUN::DTS::Instance`，旧版 `ALIYUN::DTS::SubscriptionInstance` 对应 `ALIYUN::DTS::SubscriptionJob2` + `ALIYUN::DTS::Instance`（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-instance)）。返回[数据传输服务 DTS 主入口](knowledge://clouds/aliyun/products/dts/dts.md)。

## 何时采用与基础选择

- 需要在栈内新增迁移、同步或订阅实例，并让实例生命周期由资源栈管理；或需要为同栈的 `DATASOURCE::DTS::MigrationJob`、`ALIYUN::DTS::ConsumerGroup` 提供实例 ID。复用已有任务见下文「新建任务还是复用已有任务」。
- `Type`（必填）决定实例用途：`MIGRATION`（数据迁移）、`SYNC`（数据同步）、`SUBSCRIBE`（数据订阅 / 变更跟踪）。
- `InstanceClass`（必填）为实例规格：官方 schema 的 `AllowedValues` 为 `xxlarge`、`xlarge`、`large`、`medium`、`small`、`micro`；同一页说明按类型区分，迁移实例使用 `xxlarge`、`xlarge`、`large`、`medium`、`small`，同步实例使用 `large`、`medium`、`small`、`micro`。`SUBSCRIBE` 的规格说明未展开，使用前查[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-instance)。
- `PayType`（必填）为计费方式：文档规范值为 `PrePaid`（包年包月）与 `PostPaid`（按量付费）；schema 还接受 `PayAsYouGo`、`Postpaid`、`Subscription`、`Prepaid` 等别名。生成模板时优先写规范值，除非调用方明确指定别名。

## 计费与时长条件

- `PayType` 为 `PrePaid` 时，`Period` 与 `UsedTime` 均为条件必填并生效；schema 另接受 `Subscription` 等预付费别名，别名下的条件以资源定义为准。`Period` 取 `Month` 或 `Year`；`UsedTime` 在 `Month` 下为 1–9，在 `Year` 下官方说明为 1、2、3、5。
- `AutoPay` 控制预付费实例到期后是否自动续费，取 `true` / `false`，默认 `false`；`AutoStart` 控制实例创建后是否自动启动任务，取 `true` / `false`，默认 `false`。

## 新建任务还是复用已有任务

- 复用已有任务：填写 `JobId`（已有任务 ID）。官方说明此时无需再指定 `SourceRegion`、`DestinationRegion`、`SourceEndpointEngineName`、`DestinationEndpointEngineName`，且 `JobId` 优先。
- 新建任务：不填 `JobId` 时，上述字段按各自条件补齐；`SourceRegion` / `DestinationRegion` 分别填写源、目的地域 ID，源 / 目标引擎字段按实际数据库选择。
- `SourceEndpointEngineName` 与 `DestinationEndpointEngineName` 的官方完整清单覆盖 MySQL、PolarDB、Redis、DRDS、PostgreSQL、MaxCompute、Oracle、MongoDB、TiDB、AnalyticDB、SQL Server、Kafka、DataHub、Db2、AS/400、Tablestore 等常见数据源；本文只列常见示例，选型前查[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-instance)。

## 部署形态与场景专属条件

- Serverless 实例：`MinDu`（DU 下限，取 1、2、4、8、16、32）与 `MaxDu`（DU 上限，取 2、4、8、16、32）描述弹性区间，仅 Serverless 实例支持。
- DTS 专属集群任务：`Du` 指定分配的 DU 数，范围 1–100，且不得超过专属集群可用 DU；与 `MinDu`/`MaxDu` 属不同部署形态，不可混用。
- ETL 场景：`ComputeUnit` 指定 ETL 实例规格，单位 CU，1 CU 等于 1 vCPU 与 4 GB 内存，须为不小于 2 的整数。
- 同步场景：`SyncArchitecture` 选择拓扑，`oneway`（单向，默认）或 `bidirectional`（双向）。
- 订阅场景：`FeeType` 选择计费类型，`ONLY_CONFIGURATION_FEE`（仅配置费）或 `CONFIGURATION_FEE_AND_DATA_FEE`（配置费加数据费），仅适用于数据订阅（change tracking）实例。
- 按需项：`DatabaseCount`（PolarDB-X 实例中私有定制 RDS 实例数量，默认 `1`；官方说明仅在 `SourceEndpointEngineName` 为 `drds` 时必填）、`InsightModule`（是否启用洞察模块）、`ResourceGroupId`（资源组 ID）。仅在业务明确需要时填写，不为「完整模板」主动补默认值。

## 输出与后续引用

- `Fn::GetAtt` 可取 `InstanceId`（实例 ID）与 `JobId`（任务 ID）。
- 输入属性 `JobId` 用于复用已有任务，输出属性 `JobId` 为本次新建任务的任务 ID，两者含义不同；挂载数据源或消费组时取 `InstanceId`。
- 摘录未给出该资源 `Ref` 的返回值；需要实例 ID 时用 `Fn::GetAtt` 取 `InstanceId`，不要用 `Ref` 猜测返回值。

## 容易踩的坑

- 把任务 `JobId` 当实例 ID 传给 `DATASOURCE::DTS::MigrationJob` 的 `DtsInstanceId` 或 `ALIYUN::DTS::ConsumerGroup` 的 `SubscriptionInstanceId`。
- 预付费漏配 `Period` / `UsedTime`，或把 `Period` 为 `Year` 的时长按 `Month` 范围填写。
- Serverless 的 `MinDu`/`MaxDu` 与专属集群的 `Du` 混用；`FeeType` 用在非订阅实例上，或 `ComputeUnit` 小于 2。
- 把迁移实例的规格示例当作所有 `Type` 的白名单，或未经资源定义核实就使用摘录截断的取值。

## 相关专题与来源

- [查询迁移作业](knowledge://clouds/aliyun/products/dts/dts-query-migration-job.md)
- [管理订阅消费组](knowledge://clouds/aliyun/products/dts/dts-manage-consumer-group.md)
- [`ALIYUN::DTS::Instance` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-instance)
- [DTS 产品概述](https://help.aliyun.com/zh/dts/product-overview/what-is-dts)
