# 网络访问面、备份与性能基线

返回：[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。适用于实例形态与规格已定之后，配置访问面、备份保留与连接、慢查询基线；规格、存储容量与 IO 瓶颈的取舍见 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md)。

## 网络访问面

- 生产只开放内网访问，禁止公网直连；开发/测试可临时开放公网，访问来源用安全组或 IP 白名单严格限制。
- 白名单在 `ALIYUN::RDS::DBInstance` 上用 `SecurityIPList` 表达（半角逗号分隔，不可重复）；既有实例的网络类型、端口、VPC 与交换机用数据源返回属性核对，见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。 [DBInstance 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)
- 下游连不上时先核对白名单、网络类型与端口，再改模板结构。

## 备份与恢复

- 常见基线：开启自动备份，保留 7 天以上；备份时间放业务低峰期（如凌晨 2-4 点）。关键数据开启跨地域备份，防地域级灾难。RDS 提供备份恢复能力，具体保留期与跨地域支持按目标引擎文档核实。[云数据库RDS简介](https://help.aliyun.com/zh/rds/product-overview/what-is-apsaradb-rds-what-is-apsaradb-rds)
- 实例暂停期间的备份计费与备份有效性限制见 [实例形态与计费选择](knowledge://clouds/aliyun/products/rds/instance-form-selection.md)；释放源实例前的备份与保护核对见 [配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md)。

## 连接与性能

- 应用层用 HikariCP、pgBouncer 等连接池避免连接数暴涨；Serverless 自动启停时保活连接会阻止暂停，按形态取舍。
- 开启慢查询日志（常见阈值 1 秒），按业务调整 `innodb_buffer_pool_size` 等参数。
- 读多写少场景添加只读实例分担压力；集群系列备库可读可提高实例利用率。[云数据库RDS简介](https://help.aliyun.com/zh/rds/product-overview/what-is-apsaradb-rds-what-is-apsaradb-rds)
- 连接数与 IO 上限随规格、存储类型变化，先分清容量与 IOPS 瓶颈再决定升配，见 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md)。

## 易错边界

- 为调试方便给生产实例开公网，或把白名单放开到全网。
- 备份保留期短于恢复窗口要求，关键数据只留本地域。
- 用连接池保活却期望 Serverless 空闲自动暂停。
- 把 IO 触顶当连接数问题盲目升规格。
