# 查询可售资源与变配目标

新建实例查 `DescribeAvailableZones`，变配既有实例查 `DescribeAvailableClasses`。先确定引擎、版本、合规地域、容灾目标和网络要求。负载波动大时先选[实例形态](knowledge://clouds/aliyun/products/rds/instance-form-selection.md)。

## 引擎与系列选择

系列（`Category`）决定可用性架构，也影响 Serverless 支持范围。

| 引擎 | 推荐场景 | 说明 |
|------|----------|------|
| MySQL | Web 应用、电商、SaaS | 生态最广，开源友好 |
| PostgreSQL | 复杂查询、GIS、分析 | 功能最全，支持 JSON、扩展 |
| SQL Server | .NET 应用、企业系统 | Windows 生态，需授权费 |
| MariaDB | MySQL 替代 | 兼容 MySQL，开源 |

**推荐选择**：优先 MySQL 8.0（长期支持）或 PostgreSQL 15/16；SQL Server 常用 2019 Enterprise/Standard。

| 系列 | 适用 | 说明 |
|------|------|------|
| 基础系列（`Basic`） | 开发/测试 | 单节点无主备，成本低，不建议生产用 |
| 高可用系列（`HighAvailability`） | 生产 | 主备架构，自动切换，推荐 |
| 集群系列（`cluster`，SQL Server 为 `AlwaysOn`） | 读多写少、需弹性节点 | 一主多备、备节点可读，MGR 可保障 RPO=0 |
| 三节点企业系列（`Finance`） | 金融/关键系统 | 三节点强一致复制 |

系列代码取值见 [CreateDBInstance](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-createdbinstance)，集群系列说明见 [RDS MySQL集群系列](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/rds-cluster-edition)。

## 新建前查询可售组合

确定地域、引擎与版本等业务约束后，使用 `DescribeAvailableZones` 查询 RDS 可用区资源。先明确 `RegionId`、`Engine`，再按目标引擎文档使用 `ZoneId`、`EngineVersion`、`Category` 等条件缩小范围。返回的 `AvailableZones` 按可用区组织支持的引擎、版本、系列和存储类型，可用于排除当前地域不可用的组合。[API 说明](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-describeavailablezones)

查询结果用于筛选候选组合。结合[RDS 产品选型](https://help.aliyun.com/zh/rds/product-overview/purchase-guide)、引擎规格文档和购买页确认 `DBInstanceClass` 与价格。PostgreSQL 的实际售卖策略和部分参数取值以购买页为准。[PostgreSQL 限制](https://help.aliyun.com/zh/rds/apsaradb-rds-for-postgresql/api-rds-2014-08-15-describeavailablezones-postgresql)

新建 `ALIYUN::RDS::DBInstance` 若使用参数查询功能，`ZoneId`、`DBInstanceStorageType`、`Category` 建议必填，否则校验不完全；完整必填与条件必选项以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)为准。

## 变更既有实例规格与存储

`DescribeAvailableClasses` 用于查询 RDS 实例可变更的规格及存储空间等信息，适合既有实例变配前确认目标，不能替代新建前的可用区资源查询。[API 说明](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-describeavailableclasses)

当前官方请求参数表将 `RegionId`、`ZoneId`、`InstanceChargeType`、`Engine`、`EngineVersion`、`DBInstanceStorageType`、`Category` 标为必填，应使用目标实例的实际上下文。`DBInstanceId` 虽标为可选，操作目标明确时应提供；查询只读实例时必须传入 `CommodityCode`。实例属性返回多可用区时，`ZoneId` 不能原样沿用多可用区标识，应按 API 说明转换为单一可用区 ID。

返回的 `DBInstanceClasses` 包含 `DBInstanceClass` 和 `DBInstanceStorageRange`；存储范围可包含 `MinValue`、`MaxValue`、`Step`。目标规格须出现在本次结果中，目标存储须处于返回范围并符合步长，同时仍要核对实例的其他变配限制和业务影响。

## 规格与存储估算

确定可售组合后按业务量级估算规格与容量。下表为常见示例，不是可售白名单；实际规格、存储上下限与步长以本次查询结果和购买页为准。

| 场景 | 常见规格示例 | 存储 |
|------|----------|------|
| 开发/测试 | rds.mysql.s1.small (1c2g) | 20 GB |
| 小型应用 | mysql.n2.medium.1 (2c4g) | 100 GB |
| 中型应用 | mysql.n4.large.1 (4c8g) | 200 GB |
| 高并发/大数据 | mysql.n8.xlarge.1 (8c32g) | 500+ GB |

新建实例的常见起点为生产 ESSD PL1，高并发写入评估 PL2/PL3，开发/测试可用更低价 SSD。按购买页和存储文档核对可售范围与性能。

## 容量与 IOPS 瓶颈：扩容、弹性 IO 与升配分支

1. 查询 `DBInstanceStorage`（GB）、`DBInstanceDiskUsed`（MB）、`DBInstanceStorageType`、`MaxIOPS` 和 `MaxIOMBPS`（MB/s）。统一容量单位后比较磁盘水位，再结合实际 IO 负载定位瓶颈。[实例属性查询](knowledge://clouds/aliyun/products/rds/existing-instance-query.md) · [DBInstance 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)
2. **容量不足**。按 `DescribeAvailableClasses` 返回范围与步长扩容，必要时评估规格，扩容后复核 IO。
3. **容量足够，仅 IOPS 不足**。按引擎、版本、系列、地域和存储类型核实弹性 IO。支持且业务接受上限自动调整时，优先评估弹性 IO，保持容量和计算规格不变。否则按可售范围与步长评估存储类型升级（如更高 ESSD PL）或规格升配。[云数据库RDS简介](https://help.aliyun.com/zh/rds/product-overview/what-is-apsaradb-rds-what-is-apsaradb-rds)

## 高性能云盘的 IO 性能突发

高负载时自动提升 IO 上限，负载回落后恢复。按引擎核对支持范围。[MySQL 高性能云盘](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/premium-essd/) · [MySQL IO 性能突发](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/i-o-performance-burst) · [PostgreSQL IO 性能突发](https://help.aliyun.com/zh/rds/apsaradb-rds-for-postgresql/io-performance-burst) · [SQL Server IO 性能突发](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/i-o-performance-burst-for-premium-essds)

- **系列与付费方式**：MySQL 高性能云盘适用高可用系列与集群系列；非 Serverless 付费方式支持高性能云盘，Serverless 付费方式当前仅支持其 IO 性能突发功能。PostgreSQL 以存储类型是高性能云盘为前提。SQL Server 开启 IO 性能突发须为高性能云盘且包年包月或按量付费，不支持 Serverless。
- **变更方向**：MySQL 高性能云盘容量范围 10 GB~64,000 GB，不支持变更为其他存储类型，ESSD 云盘可变更为高性能云盘；评估时先确认后续不再需要换回其他存储类型。其他引擎按对应文档核实。
- **成本与开关**。MySQL 和 PostgreSQL 未开启时存储费用与 ESSD PL1 相同，开启后对超出免费额度的突发量计费。长期估算排除限时减免。实例详情页「存储类型 > 高性能云盘开关设置」可开启或关闭，API 和 ROS 属性按引擎文档与[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)核对。
- **性能影响**。开启后 IOPS 和吞吐量上限均提升。MySQL 两者互相影响，主节点开启时备节点同时开启，只读实例须单独开启。
- **开关操作影响（MySQL）**：开启或关闭 IO 性能突发无闪断、一般情况下对业务无影响，需数分钟完成（与读写流量有关），少数情况 IOPS 会有波动，建议业务低峰期操作。[IO性能突发](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/i-o-performance-burst)

## 查询与变配复核

- 区分控制台名称与 API 代码。按本次结果填 `ZoneId`、`DBInstanceClass` 和 `DBInstanceStorageType`，再核对 ROS 属性约束。示例值如 `MySQL`、`8.0`、`cloud_essd`、`HighAvailability`、`bards` 仅供参考。
- 空结果时先查地域和筛选条件，仅调整业务允许变更的条件。不同地域、可用区和实例须分别查询。
- 已发起变配后查询失败时，先核对实例和任务状态，避免重复提交。
