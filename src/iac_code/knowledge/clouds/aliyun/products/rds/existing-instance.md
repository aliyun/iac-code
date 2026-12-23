# 查询并复用既有 RDS 实例

返回[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。

## 何时使用数据源

已有实例且当前栈只需读取其连接、网络、引擎、版本、状态或规格信息时，使用 `DATASOURCE::RDS::DBInstance`。它只承担查询，不创建或管理实例生命周期；后续声明配置资源也不会把数据源变成实例定义。[DBInstance 数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)

若实例由当前栈创建，应使用 `ALIYUN::RDS::DBInstance` 并直接引用其输出；只有确需数据源提供的属性时才增加查询资源。[实例资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)

## 请求、刷新与输出

- **指定目标**：`DBInstanceId` 是可选 `String`；操作目标明确时仍应显式传入调用方确认的实例 ID。未提供时的查询语义以官方定义为准，不假定必然命中目标实例或返回完整实例列表。
- **控制更新时刷新**：`RefreshOptions` 默认 `Never`，更新栈时不刷新。若每次更新都要重读，设为 `Always`。该选项不会改变实例配置。当前状态和锁定原因的核对方法见[查询实例属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。
- **只消费必要属性**：通过 `Fn::GetAtt` 读取 schema 声明的输出。常见示例包括 `DBInstanceId`、`Engine`、`EngineVersion`、`DBInstanceStatus`、`DBInstanceClass`、`ConnectionString`、`Port`、`VpcId`、`VSwitchId` 和 `ZoneId`，完整列表见[官方返回值](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)。输出名称不能反向当成可任意组合的输入筛选条件。

## 条件分支与资源依赖

若模板只在某些部署模式启用查询，消费该数据源 `Fn::GetAtt` 的资源或输出也必须处于相应有效分支；跳过查询的路径不能保留指向未启用数据源的输出。部署模式参数、条件名和资源逻辑 ID 属于模板需求，不是 RDS 产品枚举。

配置 AD 前，可用读取结果核对引擎、版本、状态和 VPC，再进入[配置自建 AD 域](knowledge://clouds/aliyun/products/rds/ad-domain.md)；变配前则按[查询可售资源与变配目标](knowledge://clouds/aliyun/products/rds/availability.md)使用已有实例的真实 ID。

## 易错边界

- 实例必须已经存在且调用方具备查询权限。查询失败时分别核对实例 ID、栈所在地域与账号、权限及服务错误，不把读取失败直接解释为实例已删除。
- 实例可能被其他流程变更时，不应从一次缓存结果推断当前状态；查询成功也不证明应用网络、白名单、凭据或数据库权限已经可用。
