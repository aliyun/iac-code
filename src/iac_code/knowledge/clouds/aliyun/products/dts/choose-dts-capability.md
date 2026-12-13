# 选择 DTS 传输能力与实例形态

## 何时采用

在购买或改造 DTS 链路前，先确定业务能力和 ROS 资源组合。DTS 产品能力覆盖迁移、同步、订阅、集成、加工和校验（[什么是数据传输服务DTS](https://help.aliyun.com/zh/dts/product-overview/what-is-dts)），但 `ALIYUN::DTS::Instance` 的 `Type` 只给出 `MIGRATION`、`SYNC`、`SUBSCRIBE` 三种实例形态；不要因产品支持加工/校验而推断额外 `Type`（[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-instance)）。

## 新旧资源组合

官方建议用新版资源替换旧版（[ALIYUN::DTS::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-instance)）：

- `ALIYUN::DTS::MigrationJob`（旧）= `ALIYUN::DTS::MigrationJob2`（新）+ `ALIYUN::DTS::Instance`（新）
- `ALIYUN::DTS::SynchronizationJob`（旧）= `ALIYUN::DTS::SynchronizationJob2`（新）+ `ALIYUN::DTS::Instance`（新）
- `ALIYUN::DTS::SubscriptionInstance`（旧）= `ALIYUN::DTS::SubscriptionJob2`（新）+ `ALIYUN::DTS::Instance`（新）

购买实例与任务配置拆分在新版组合中；旧资源 `ALIYUN::DTS::MigrationJob` 与只读数据源 `DATASOURCE::DTS::MigrationJob` 名称相近但用途不同。

## 按形态选择规格

- **固定规格**：`InstanceClass` 必填。官方摘录针对数据迁移实例给出 `xxlarge`、`xlarge`、`large`、`medium`、`small`、`micro`，作为迁移实例常见示例；`SYNC`/`SUBSCRIBE` 的适用规格未核实，完整取值查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-instance)，不外推。
- **Serverless**：`MinDu`/`MaxDu` 仅 Serverless 实例支持；摘要给出的取值分别为 1、2、4、8、16、32 与 2、4、8、16、32。
- **专属集群**：`Du` 指定 DTS 专属集群任务分配的 DU 数，范围 1–100。与 Serverless 的 DU 上下限是不同配置路径，不混用。
- **ETL**：`ComputeUnit` 以 CU 描述规格；换算关系在摘录中截断，采用前查官方定义。

## 链路配套字段

- 同步拓扑 `SyncArchitecture`：`oneway`（单向，默认）、`bidirectional`（双向），用于数据同步场景。
- 订阅计费 `FeeType`：摘要给出 `ONLY_CONFIGURATION_FEE`、`CONFIGURATION_FEE_AND_DATA_FEE`，仅适用于订阅（change tracking）实例；取值语义描述截断，依赖时查官方定义。
- 特殊源 `DatabaseCount`：PolarDB-X 实例中私有定制 RDS 实例数量，默认 `1`；必填条件在摘录中截断，依赖时查官方定义。

## 容易踩什么坑

- 迁移实例规格示例不能当作同步/订阅或全类型白名单。
- `MinDu`/`MaxDu`、`Du`、`FeeType` 各自绑定实例形态，配套字段不要跨形态混填。
- 加工/校验是产品能力，不是 `Type` 取值。
- 旧版资源替换关系不等于只读数据源；查询作业详情走[查询 DTS 迁移作业](knowledge://clouds/aliyun/products/dts/query-dts-migration-job.md)。
