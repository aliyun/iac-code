# 组织 TSDB 实例与用户

本文覆盖 TSDB 实例、网络资源与 InfluxDB 用户之间的复用、同栈创建、依赖和输出决策。

## 复用已有资源

- 已有 VPC、交换机或 TSDB for InfluxDB 实例时，用参数传入 ID：`HiTSDBInstance` 使用既有网络 ID，`InfluxDBUser` 使用既有实例 ID。
- 传入前确认 ID 属于同一账号和地域；网络资源还需确认交换机属于指定 VPC，实例还需确认实际引擎为 TSDB for InfluxDB。
- 复用适合沿用既有网络、账号或实例资产；缺点是生命周期不在当前栈内，删除当前栈不会清理被复用资源。

## 同栈创建

- 需要统一生命周期或环境隔离时，先创建网络，再创建 `HiTSDBInstance`，最后创建 `InfluxDBUser`。
- 同栈创建不会自动保证网络自洽；仍需显式核对 `VPCId`、`VSwitchId`、`ZoneId` 的归属与可用区匹配。
- 确认 `HiTSDBInstance` 的 `EngineType` 为目标引擎后，才把其 `InstanceId` 传给 `InfluxDBUser`；条件表达与依赖组织的通用语法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 条件化输出

- 实例或用户只在特定模式下创建时，资源和对应输出使用同一条件，避免输出引用未创建的资源。
- 条件化创建不等于跳过依赖校验；被创建的资源仍需满足网络归属、地域和引擎匹配要求。

## 易错边界

- `EngineType` 是 `HiTSDBInstance` 的返回属性，不是输入属性。
- `OrderId` 是订单 ID，`ConnectionString`、`PublicConnectionString` 是连接地址，都不能当作 `InstanceId` 传给 `InfluxDBUser`。
- 不要仅凭实例类型名称判断是否为 TSDB for InfluxDB；需确认实际引擎或实例来源。
- `admin` 用户不要再叠加 `DatabasePermissions`；普通用户按最小权限配置库级授权。

## 官方资料

- [ALIYUN::TSDB::HiTSDBInstance ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-hitsdbinstance#concept-2021499)
- [ALIYUN::TSDB::InfluxDBUser ROS 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-tsdb-influxdbuser#concept-2185ab3)
