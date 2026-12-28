# 引用既有 RDS 实例并输出属性

`DATASOURCE::RDS::DBInstance` 只读查询既有 RDS 实例并把结果暴露给 `Fn::GetAtt`；不创建、修改或释放实例，也不创建 VPC、交换机等配套资源。 [DATASOURCE::RDS::DBInstance](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)

迁移时先按[查询分工](knowledge://clouds/aliyun/products/rds/migration-query-routing.md)核对实例状态和保护配置。需要库名、字符集或各库账号信息时用 `DATASOURCE::RDS::Databases` [盘点数据库](knowledge://clouds/aliyun/products/rds/database-inventory.md)。

## 数据源声明

数据源声明在 `Resources` 下，支持引用、依赖、条件和更新。ROS 原生模板没有 `DataSources` 段。按条件启用时，在 `Conditions` 定义条件并在资源上设置 `Condition`。输出或下游资源引用数据源时须处于同一有效分支。[数据源资源](https://help.aliyun.com/zh/ros/user-guide/data-source-resources) · [模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure) · [Resources](https://help.aliyun.com/zh/ros/user-guide/resources)

## 输入与刷新决策

仅支持以下两个可选 `String` 属性，均可更新。由创建型 `ALIYUN::RDS::DBInstance` 改为查询时，移除创建专用属性，按数据源定义核对输出。

- `DBInstanceId` 指定目标实例。查询确定实例时显式传入 ID。省略时按官方定义和实际结果核对。
- `RefreshOptions` 默认 `Never`，更新栈时不刷新。变更查询目标或需要重读状态时设 `Always`。刷新只影响查询结果。

`Properties` 用官方属性名，`Parameters` 和 `Ref` 按调用方指定名称绑定。必填参数省略 `Default`，`Required` 仅影响前端展示。参数化刷新策略时用 `AllowedValues` 限定为 `Always`、`Never`。[Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)

## 选择输出字段

常用输出按下游需要选择，以下为常见示例，不是完整枚举：

| 输出 | 用途与注意 |
|------|------------|
| `DBInstanceId` | 标识查询到的实例，或传给后续 RDS 资源；它是实例 ID，不是资源逻辑 ID。 |
| `Engine`、`EngineVersion` | 核对引擎与版本兼容性；取值以实例和官方文档为准。 |
| `DBInstanceClass`、`DBInstanceStorage`、`DBInstanceStorageType`、`MaxIOPS` | 核对规格、容量（GB）、存储类型与 IOPS 上限；据此区分容量不足与仅 IOPS 不足，变配分支见 [可用性查询](knowledge://clouds/aliyun/products/rds/availability.md)。 |
| `Port`、`ConnectionString`、`InstanceNetworkType`、`VpcId`、`VSwitchId` | 核对端口、连接串、网络类型、VPC 与交换机；连通性结合网络配置判断。 |
| `DBInstanceStatus`、`PayType`、`DeletionProtection` | 判断操作条件（见下方「查询成功后的条件判定」）；仅在计划释放/退订源实例时读[配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md)。 |
| `DBInstanceType`、`IncrementSourceDBInstanceId` | 辅助判断角色；官方说明未返回 `IncrementSourceDBInstanceId` 表示主实例，有值时还需结合实例类型核对。 |
| `Category`、`ServerlessConfig` | 判定既有实例的系列与形态（常规或 Serverless，结合 `PayType`）；能否人工暂停、是否依赖自动启停按[实例形态与计费选择](knowledge://clouds/aliyun/products/rds/instance-form-selection.md)判定，不从规格代码推断形态。 |

完整输出列表见 [DATASOURCE::RDS::DBInstance](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)。

## 查询成功后的条件判定

1. 确认目标实例和刷新策略，读取 `DBInstanceStatus`、`LockMode` 与 `LockReason`。状态正常且未锁定时再配置账号、数据库、授权或连接。[DescribeDBInstanceAttribute](https://help.aliyun.com/zh/rds/developer-reference/api-rds-2014-08-15-describedbinstanceattribute)
2. 异常或锁定时暂停下游操作，结合锁定原因、`PayType`、`ExpireTime` 和磁盘水位排查，恢复后重查。按 1 GB = 1024 MB 时，磁盘使用率为 `DBInstanceDiskUsed / (DBInstanceStorage × 1024)`。`DBInstanceDiskUsed` 单位为 MB，`DBInstanceStorage` 单位为 GB。另注意 `DBInstanceMemory` 为 MB、`MaxIOMBPS` 为 MB/s、`AvailabilityValue` 为百分比。
3. 下游报错时先重查状态和锁定字段，再核对属性绑定、白名单 `SecurityIPList`、网络类型、VPC 和端口。

## 输出引用边界与下游绑定

用 `Fn::GetAtt` 读取返回值，第一项是资源逻辑 ID，第二项是该类型的返回属性。输出 `Value` 引用查询结果，避免用输入参数代替。配置域时，`ALIYUN::RDS::ADInfo` 只返回 `DBInstanceId` 与 `ADDNS`，见[AD 域配置与变更排查](knowledge://clouds/aliyun/products/rds/ad-domain-config.md)和[ADInfo](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo)。

下游资源需要实例信息时直接绑定返回属性。例如给 `ALIYUN::RDS::Account`、`ALIYUN::RDS::Database`、`ALIYUN::RDS::AccountPrivilege` 或 `ALIYUN::RDS::ADInfo` 的 `DBInstanceId` 传入：

```json
{"DBInstanceId": {"Fn::GetAtt": ["ExistingDB", "DBInstanceId"]}}
```

端口、引擎版本等连接或兼容性信息同样引用对应返回属性；能从查询结果取得的值，不要再声明重复的外部参数。 [Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account) · [Database](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database)

## 查询示例

以下分别为 `Parameters`、`Resources` 和 `Outputs` 片段。

```json
{"TargetDBInstanceId": {"Type": "String"},
 "TargetRefreshOptions": {"Type": "String", "AllowedValues": ["Never", "Always"]}}
```

```json
{"ExistingDB": {"Type": "DATASOURCE::RDS::DBInstance", "Properties": {"DBInstanceId": {"Ref": "TargetDBInstanceId"}, "RefreshOptions": {"Ref": "TargetRefreshOptions"}}}}
```

```json
{"QueriedInstanceId": {"Value": {"Fn::GetAtt": ["ExistingDB", "DBInstanceId"]}}}
```

查询结果不符时核对实例 ID、`RefreshOptions`、权限和网络。引用失败时核对数据源类型、逻辑 ID 和返回属性，完整定义可用 `GetResourceType` 查询。
