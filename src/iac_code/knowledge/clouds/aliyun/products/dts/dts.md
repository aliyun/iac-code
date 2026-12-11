# 数据传输服务 DTS

数据传输服务 DTS（Data Transmission Service）是阿里云的实时数据流服务，支持关系型数据库（RDBMS）、NoSQL、OLAP 等数据源之间的数据交互，提供数据迁移、同步、订阅（变更跟踪）、集成、加工与校验能力（[什么是数据传输服务DTS](https://help.aliyun.com/zh/dts/product-overview/what-is-dts)、[产品文档](https://help.aliyun.com/zh/dts/)）。

## 核心选型

- **先选传输能力**：迁移、同步、订阅对应 `ALIYUN::DTS::Instance` 的实例形态；加工、校验是产品能力，不是额外实例 `Type`。新旧资源组合与规格形态见[选择 DTS 传输能力与实例形态](knowledge://clouds/aliyun/products/dts/choose-dts-capability.md)。
- **新建还是复用**：需要栈内购买承载实例时用 `ALIYUN::DTS::Instance`；已有任务只需接管或补配实例时按 `JobId` 路径核对；实例已存在且只要作业信息时，用只读数据源查询，不重复购买。创建与复用判断见[创建或复用 DTS 实例](knowledge://clouds/aliyun/products/dts/provision-dts-instance.md)。
- **计费与规格**：先区分按量付费与包年包月，再区分固定规格、Serverless 与专属集群；不同形态的时长、DU 与订阅计费字段不可混用。配置边界见上述两个专题。
- **只读查询**：`DATASOURCE::DTS::MigrationJob` 按迁移实例 ID 查询作业详情，不创建或修改 DTS 实例。接线、刷新与输出命名见[查询 DTS 迁移作业](knowledge://clouds/aliyun/products/dts/query-dts-migration-job.md)。

## 关键约束与操作判断

- `ALIYUN::DTS::Instance` 必填 `Type`、`InstanceClass`、`PayType`；购买实例不等于完成全部任务配置，新版任务资源与实例的组合关系见能力专题（[资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dts-instance)）。
- `JobId` 与地域字段存在条件互斥；预付费时长、Serverless DU、专属集群 DU、订阅 `FeeType` 各自绑定适用形态。完整条件与截断字段以官方资源定义为准，不凭 API/SDK 参数推断 ROS 属性名或层级。
- 数据源入口是迁移实例 ID，不是任务 `JobId`；实例输出 `InstanceId` 与数据源输出 `DtsInstanceId`、实例输入 `PayType` 与数据源输出 `PaymentType` 不可混用（[数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-dts-migrationjob)）。
- 字段未覆盖或摘录截断时，用 ROS `GetResourceType`（`ResourceType` 传目标类型）或上述官方页面核对；`Fn::GetAtt` 只取官方输出清单内属性。本地 JSON/结构校验不等同于云端 `ValidateTemplate`，也不证明库存、权限或运行时健康。

## 专题与通用规范

- [选择 DTS 传输能力与实例形态](knowledge://clouds/aliyun/products/dts/choose-dts-capability.md)
- [创建或复用 DTS 实例](knowledge://clouds/aliyun/products/dts/provision-dts-instance.md)
- [查询 DTS 迁移作业](knowledge://clouds/aliyun/products/dts/query-dts-migration-job.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：模板结构、条件部署、常用函数与 Outputs 通用规范。
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数元数据。
- [产品知识导航](knowledge://clouds/aliyun/products/index.md)。
