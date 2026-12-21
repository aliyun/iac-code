# 查询并复用既有 RDS 实例

## 何时使用数据源

已有实例且当前栈只需读取其连接、网络、引擎、版本、状态或规格信息时，使用 `DATASOURCE::RDS::DBInstance`。它只承担查询，不创建或管理实例生命周期；后续声明配置资源也不会把数据源变成实例定义。[DBInstance 数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)

若实例由当前栈创建，应使用 `ALIYUN::RDS::DBInstance` 并直接引用其输出；只有确需数据源提供的属性时才增加查询资源。[实例资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)

## 请求、刷新与输出

- **指定目标**：`DBInstanceId` 是可选 `String`；操作目标明确时仍应显式传入调用方确认的实例 ID。未提供时的查询语义以官方定义为准，不假定必然命中目标实例或返回完整实例列表。
- **控制更新时刷新**：可选 `RefreshOptions` 的当前允许值为 `Always`、`Never`。按是否需要重新读取选择，不自行推断未确认的默认行为或具体刷新时机。它不改变实例配置，也不能替代实时监控；需要当前状态时核对实例详情或产品 API。
- **只消费必要属性**：通过 `Fn::GetAtt` 读取 schema 声明的输出。常见示例包括 `DBInstanceId`、`Engine`、`EngineVersion`、`DBInstanceStatus`、`DBInstanceClass`、`ConnectionString`、`Port`、`VpcId`、`VSwitchId` 和 `ZoneId`，完整列表见[官方返回值](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)。输出名称不能反向当成可任意组合的输入筛选条件。

## 条件分支与资源依赖

若模板只在某些部署模式启用查询，消费该数据源 `Fn::GetAtt` 的资源或输出也必须处于相应有效分支；跳过查询的路径不能保留指向未启用数据源的输出。部署模式参数、条件名和资源逻辑 ID 属于模板需求，不是 RDS 产品枚举。

配置 AD 前，可用读取结果核对引擎、版本、状态和 VPC，再进入[配置自建 AD 域](knowledge://clouds/aliyun/products/rds/ad-domain.md)；变配前则按[查询可售资源与变配目标](knowledge://clouds/aliyun/products/rds/availability.md)使用已有实例的真实 ID。

## ROS 更新栈时将附属资源换绑到另一台 RDS 实例

先沿参数引用逐项检查目标属性。即使 `DBInstanceId` 来自 `Ref`，[账号 Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account)、[外网连接 Connection](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-connection) 和[白名单分组 DBInstanceSecurityIps](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstancesecurityips) 都不支持原地修改 `DBInstanceId`。同一实例只改账号描述 `AccountDescription` 则可原地更新。

[UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack) 的 `ReplacementOption` 默认为 `Disabled`，只换实例 ID 不会自动重建。替换会先删除再创建，可能中断访问。须确认资源支持、回退方案和用户明确授权后才可考虑 `Enabled`。

需要保留回退路径时，按以下顺序迁移。

1. 创建任何目标资源前，先预览变更，排查目标端同名账号、连接地址和白名单分组冲突。确认预览不会删除旧端资源。
2. 用独立的逻辑 ID 创建目标端附属资源，迁移数据并核对权限。
3. 切换应用引用，验证读写和回退路径。完成验证前保留旧实例及其配置。
4. 确认无需回退且获准清理后，再移除旧端资源。

## 易错边界

- 实例必须已经存在且调用方具备查询权限。查询失败时分别核对实例 ID、栈所在地域与账号、权限及服务错误，不把读取失败直接解释为实例已删除。
- 实例可能被其他流程变更时，不应从一次缓存结果推断当前状态；查询成功也不证明应用网络、白名单、凭据或数据库权限已经可用。
