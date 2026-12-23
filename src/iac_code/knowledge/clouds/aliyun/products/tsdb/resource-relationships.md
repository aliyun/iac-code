# 组织 TSDB 实例、数据库与用户

本文覆盖 TSDB 实例、网络资源与 InfluxDB 数据库、用户之间的复用、同栈创建、依赖和输出决策。返回 [时间序列数据库 TSDB 产品入口](knowledge://clouds/aliyun/products/tsdb/tsdb.md)。

## 复用已有资源

- 已有 VPC、交换机或 TSDB for InfluxDB 实例时，用参数传入 ID：`ALIYUN::TSDB::HiTSDBInstance` 使用既有网络 ID，`InfluxDBDatabase` 和 `InfluxDBUser` 使用既有实例 ID。已有满足需求的数据库则复用其库名，不要重复声明建库资源。
- 传入前确认 ID 属于同一账号和地域；网络资源还需确认交换机属于指定 VPC，实例还需确认实际引擎为 TSDB for InfluxDB。
- 复用适合沿用既有网络、数据库、账号或实例资产；缺点是生命周期不在当前栈内，删除当前栈不会清理被复用资源。
- 复用传入的既有实例不由本栈更新其配置；需要改别名、白名单或网络、规格时，在实例的实际管理方按[存量 TSDB 实例配置变更与迁移核对](knowledge://clouds/aliyun/products/tsdb/instance-config-migration.md)分流。

## 同栈创建

- 同栈新建 `ALIYUN::TSDB::HiTSDBInstance` 前，先按[实例选型与创建边界](knowledge://clouds/aliyun/products/tsdb/instance-provisioning.md)核对停售提示与目标账号、地域的可创建安排；未确认前不要把新建实例当作默认路径。
- 需要统一生命周期或环境隔离时，可在同栈组织网络、实例、数据库和用户。普通账号需要访问同栈新建数据库时，按网络、实例、数据库、用户授权规划明确的先后依赖，不要让授权代替建库。
- 同栈创建不会自动保证网络自洽；仍需显式核对 `VPCId`、`VSwitchId`、`ZoneId` 的归属与可用区匹配。
- 确认 `ALIYUN::TSDB::HiTSDBInstance` 的 `EngineType` 为目标引擎后，才把其 `InstanceId` 传给 `InfluxDBDatabase` 或 `InfluxDBUser`。
- 建库输入、命名与不可更新边界见[创建与变更 TSDB for InfluxDB 数据库](knowledge://clouds/aliyun/products/tsdb/influxdb-database-management.md)；账号类型和授权条件见[管理 TSDB for InfluxDB 用户](knowledge://clouds/aliyun/products/tsdb/influxdb-user-management.md)。

## 条件化输出

- 实例、数据库或用户只在特定模式下创建时，资源、引用它的下游资源和对应输出使用一致的条件，避免输出引用未创建的资源。
- 条件化创建不等于跳过依赖校验；被创建的资源仍需满足网络归属、地域、实例引擎及建库与授权顺序要求。
- TSDB 模板中，`Resources` 的键是资源逻辑 ID，`Type` 才是 `ALIYUN::TSDB::...` 资源类型，`Outputs` 的键是输出名。调用方指定资源逻辑 ID 时，`Resources` 的键与 `Ref`、`Fn::GetAtt` 的目标保持同一逻辑 ID；不要把类型名或输出名当资源目标，也不要为导出语义在输出项内新增官方 Outputs 语法未定义的字段（[Resources 语法](https://help.aliyun.com/zh/ros/user-guide/resources)、[Outputs 语法](https://help.aliyun.com/zh/ros/user-guide/outputs)）。
- 需要输出实例 ID、库名或用户属性时，读取对应 TSDB 资源的返回属性，例如 `ALIYUN::TSDB::InfluxDBDatabase` 的 `InstanceId`、`DBName`；不要用输入参数、资源逻辑 ID 或输出名替代返回属性（[Fn::GetAtt 语法](https://help.aliyun.com/zh/ros/user-guide/function-getatt)）。

## 易错边界

- `EngineType` 是 `ALIYUN::TSDB::HiTSDBInstance` 的返回属性，不是输入属性。
- `InstanceId` 对 `ALIYUN::TSDB::HiTSDBInstance` 同样是返回属性而非输入属性，却是 `ALIYUN::TSDB::InfluxDBDatabase` 与 `ALIYUN::TSDB::InfluxDBUser` 的必填输入：引用方向是实例输出流向下游输入，不能把下游资源的输入反向接到实例上。各资源只绑定自身属性表中的名称，不跨资源借用；逐项绑定、参数类型与返回属性见[实例选型与创建边界](knowledge://clouds/aliyun/products/tsdb/instance-provisioning.md)、[建库专题](knowledge://clouds/aliyun/products/tsdb/influxdb-database-management.md)与[用户专题](knowledge://clouds/aliyun/products/tsdb/influxdb-user-management.md)。
- `OrderId` 是订单 ID，`ConnectionString`、`PublicConnectionString` 是连接地址，都不能当作 `InstanceId` 传给 `InfluxDBDatabase` 或 `InfluxDBUser`。
- 不要仅凭实例类型名称判断是否为 TSDB for InfluxDB；需确认实际引擎或实例来源。
- `InfluxDBUser` 的授权项不是数据库已创建的证据；`admin` 用户不要再叠加 `DatabasePermissions`，普通用户按最小权限配置库级授权。

## 官方资料

- [ALIYUN::TSDB::HiTSDBInstance ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-hitsdbinstance#concept-2021499)
- [ROS Resources 语法](https://help.aliyun.com/zh/ros/user-guide/resources)
- [ROS Outputs 语法](https://help.aliyun.com/zh/ros/user-guide/outputs)
- [ROS Fn::GetAtt 语法](https://help.aliyun.com/zh/ros/user-guide/function-getatt)
- [ALIYUN::TSDB::InfluxDBDatabase ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbdatabase#concept-c89a11a)
- [ALIYUN::TSDB::InfluxDBUser ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)
