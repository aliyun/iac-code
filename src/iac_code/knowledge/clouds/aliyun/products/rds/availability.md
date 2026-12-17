# 查询可售资源与变配目标

返回：[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。新建实例使用 `ALIYUN::RDS::DBInstance`，用途与依赖见其「新建实例与规格、存储、IO 选型」一节。

## 引擎与系列选择

先固定应用兼容的引擎与版本，再选系列（`Category`）；系列决定可用性架构，也影响 Serverless 等形态的支持范围，形态判定见[实例形态与计费选择](knowledge://clouds/aliyun/products/rds/instance-form-selection.md)。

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

该接口不是具体规格、价格和最终购买结果的统一目录。得到候选组合后，还需结合[RDS 产品选型](https://help.aliyun.com/zh/rds/product-overview/purchase-guide)、对应引擎规格文档和实际购买页确认 `DBInstanceClass`。RDS PostgreSQL 的对应 API 页面另提示，购买页实际售卖策略和部分参数取值可能不同，应以购买页为准。[PostgreSQL 限制](https://help.aliyun.com/zh/rds/apsaradb-rds-for-postgresql/api-rds-2014-08-15-describeavailablezones-postgresql)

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

存储类型与性能等级（PL）的起步选择并入下方瓶颈分支，按「容量不足」与「仅 IOPS 不足」分别判定；波动或峰值 IO 负载与既有实例 IO 触顶不据常见示例直接升 PL。

## 容量与 IOPS 瓶颈：扩容、弹性 IO 与升配分支

扩容或升配前先分清「容量不足」与「容量已够、仅 IOPS 不足」，避免把 IO 瓶颈误判为必须扩存储或升更高存储性能等级（PL）：

1. **判定现状**：读目标实例的 `DBInstanceStorage`（GB）、`DBInstanceDiskUsed`（MB）、`DBInstanceStorageType`、`MaxIOPS`、`MaxIOMBPS`（MB/s）等返回属性，磁盘水位先换算到同一单位再比较（见[引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)），结合业务 IO 表现区分瓶颈类型。[DBInstance 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)
2. **容量不足**：按上文 `DescribeAvailableClasses` 返回的存储范围与步长扩存储，必要时同步评估规格；扩容后复核是否仍有 IO 瓶颈。新建时按容量起步的常见示例：生产 ESSD PL1，高并发写入评估 PL2/PL3，开发/测试可用更低价 SSD；这是常见示例而非可售白名单，各 PL 的性能与可售以购买页和对应存储类型文档为准，仅 IOPS 不足时不据此升 PL。
3. **仅 IOPS 不足、容量已够**：先核实目标组合（引擎、版本、系列、地域、存储类型）是否支持高性能云盘弹性 IO。官方简介明确：弹性 IO 支持高性能云盘，存储空间不变也可自动提升和降低 IOPS 上限，无需为提升 IOPS 而升级存储。[云数据库RDS简介](https://help.aliyun.com/zh/rds/product-overview/what-is-apsaradb-rds-what-is-apsaradb-rds)
   - 组合支持且业务接受 IOPS 上限自动升降：优先评估弹性 IO，保持存储不变，避免资源与成本浪费。
   - 组合不支持，或业务不接受自动调整：再按上文 `DescribeAvailableClasses` 的可售范围与步长评估存储类型升级（如更高 ESSD PL）或规格升配，并以购买页确认。

弹性 IO 只调整 IOPS 上限，不等同于容量或计算规格自动扩缩。

**支持核实入口与已核实范围**：官方简介的「弹性 IO」在高性能云盘文档中对应「IO 性能突发」：高 IO 负载时自动提升 IO 上限，负载回落后自动恢复。MySQL 见[什么是高性能云盘](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/premium-essd/)与[IO性能突发](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/i-o-performance-burst)，PostgreSQL 见[IO性能突发](https://help.aliyun.com/zh/rds/apsaradb-rds-for-postgresql/io-performance-burst)，SQL Server 见[IO性能突发](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/i-o-performance-burst-for-premium-essds)。其他引擎、版本、地域与存储类型按对应文档、购买页和变配页核实，不从宣传或单引擎结论外推全支持；存储性能等级与 IOPS 的对应关系同样以官方文档核实，不据常见示例推断。

- **系列与付费方式**：MySQL 高性能云盘适用高可用系列与集群系列；非 Serverless 付费方式支持高性能云盘，Serverless 付费方式当前仅支持其 IO 性能突发功能。PostgreSQL 以存储类型是高性能云盘为前提。SQL Server 开启 IO 性能突发须为高性能云盘且包年包月或按量付费，不支持 Serverless。
- **变更方向**：MySQL 高性能云盘容量范围 10 GB~64,000 GB，不支持变更为其他存储类型，ESSD 云盘可变更为高性能云盘；评估时先确认后续不再需要换回其他存储类型。其他引擎按对应文档核实。
- **成本与连带影响**：MySQL/PostgreSQL 文档说明，未开启 IO 性能突发时存储费用与 ESSD PL1 相同；开启后仅对超出免费额度的突发量计费，限时费用减免不写入长期成本假设。开启后 IOPS 上限和吞吐量上限均会提升；MySQL 文档提示二者互相影响。MySQL 主节点开启后备节点同时开启，只读实例须单独开启。已核实的 MySQL/PostgreSQL 在实例详情页「存储类型 > 高性能云盘开关设置」开启或关闭；相关 API 与 ROS 属性按对应引擎文档和[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)核对，不臆造属性名。
- **开关操作影响（MySQL）**：开启或关闭 IO 性能突发无闪断、一般情况下对业务无影响，需数分钟完成（与读写流量有关），少数情况 IOPS 会有波动，建议业务低峰期操作。[IO性能突发](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/i-o-performance-burst)

## 查询顺序与易错边界

1. 固定应用兼容的引擎与版本、合规地域、容灾目标和网络边界，不为获得非空结果而放弃不可妥协的条件。负载波动或间歇时，先按[实例形态与计费选择](knowledge://clouds/aliyun/products/rds/instance-form-selection.md)定 Serverless 或常规实例，再查可售组合。
2. 新建查 `DescribeAvailableZones`，既有实例变配查 `DescribeAvailableClasses`；需要当前实例属性时，先走[引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)或对应实例详情 API。
3. 确认候选组合后再映射到部署值：`ZoneId`（可用区）、`DBInstanceClass`（实例规格）、`DBInstanceStorageType`（存储类型），并核对创建或变更资源的当前 schema。
4. 空结果不等于参数非法或全网无库存。先检查地域和筛选条件是否过窄，再仅调整业务上可变更的条件；一次查询结果不能外推到其他地域、可用区或实例。
5. 若已经发起规格变更，后续查询失败不能证明变更未执行，应先读取实例和任务状态，避免重复操作。

控制台产品名称与 API 的 `Category` 代码、可用区名称与可用区 ID、引擎显示名称与 API 代码不能直接混用。`MySQL`、`8.0`、`cloud_essd`、`HighAvailability`、`bards` 等只能作为官方文档中的常见示例，不能组成完整白名单。云 API 与 ROS 元数据回答不同问题：动态可售或变配信息查产品 API，资源输入、条件约束和输出查对应 ROS schema。
