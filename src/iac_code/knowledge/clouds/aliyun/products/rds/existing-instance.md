# 查询并复用既有 RDS 实例

## 何时使用数据源

用 `DATASOURCE::RDS::DBInstance` 只读查询既有实例的连接、网络、引擎、版本、状态或规格。实例生命周期仍由原管理方负责。[DBInstance 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)

当前栈新建实例时直接引用 `ALIYUN::RDS::DBInstance` 输出，只有需要数据源专有属性时才增加查询。[实例资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)

## 请求、刷新与输出

- **指定目标**：`DBInstanceId` 是可选 `String`；操作目标明确时仍应显式传入调用方确认的实例 ID。未提供时的查询语义以官方定义为准，不假定必然命中目标实例或返回完整实例列表。
- **控制更新时刷新**：`RefreshOptions` 默认 `Never`，更新栈时不刷新。若每次更新都要重读，设为 `Always`。该选项不会改变实例配置。当前状态和锁定原因的核对方法见[查询实例属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。
- **只消费必要属性**：通过 `Fn::GetAtt` 读取 schema 声明的输出。常见示例包括 `DBInstanceId`、`Engine`、`EngineVersion`、`DBInstanceStatus`、`DBInstanceClass`、`ConnectionString`、`Port`、`VpcId`、`VSwitchId` 和 `ZoneId`，完整列表见[官方返回值](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-dbinstance)。输出名称不能反向当成可任意组合的输入筛选条件。

## 条件分支与资源依赖

按条件启用查询时，引用其 `Fn::GetAtt` 的资源或输出须与数据源处于同一有效分支。

配置 AD 前，可用读取结果核对引擎、版本、状态和 VPC，再进入[配置自建 AD 域](knowledge://clouds/aliyun/products/rds/ad-domain.md)；变配前则按[查询可售资源与变配目标](knowledge://clouds/aliyun/products/rds/availability.md)使用已有实例的真实 ID。

## ROS 更新栈时将附属资源换绑到另一台 RDS 实例

先沿参数引用逐项检查目标属性。即使 `DBInstanceId` 来自 `Ref`，[账号 Account](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-account)、[外网连接 Connection](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-connection) 和[白名单分组 DBInstanceSecurityIps](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstancesecurityips) 都不支持原地修改 `DBInstanceId`。同一实例只改账号描述 `AccountDescription` 则可原地更新。

[UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack) 的 `ReplacementOption` 默认为 `Disabled`，只换实例 ID 不会自动重建。替换会先删除再创建，可能中断访问。须确认资源支持、回退方案和用户明确授权后才可考虑 `Enabled`。

需要保留回退路径时，按以下顺序迁移。

1. 创建任何目标资源前，先预览变更，排查目标端同名账号、连接地址和白名单分组冲突。确认预览不会删除旧端资源。
2. 用独立的逻辑 ID 创建目标端附属资源，迁移数据并核对权限。
3. 切换应用引用，验证读写和回退路径。完成验证前保留旧实例及其配置。
4. 确认无需回退且获准清理后，再移除旧端资源。

查询失败时核对实例 ID、栈所在地域、账号、权限和服务错误。其他流程可能已变更实例时，先刷新结果。应用连接另查网络、白名单、凭据和数据库权限。
