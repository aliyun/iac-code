# 新建 RDS 实例与同栈依赖

返回[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。

## 何时采用

需要由当前 ROS 栈创建并管理实例时，使用 `ALIYUN::RDS::DBInstance`。已有实例应复用其 `DBInstanceId`；只需读取实例信息时，改用[查询并复用既有实例](knowledge://clouds/aliyun/products/rds/existing-instance.md)，不要再声明创建型资源。实例的完整属性、条件必填项、更新行为和输出以 [DBInstance 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance) 为准。

## 资源依赖怎么连接

- **地域与网络**：`VpcId`、`VSwitchId` 和 `ZoneId` 应属于同一目标部署环境。复用栈外网络时使用已核实的标识；同栈创建网络时引用对应资源输出，不混入其他地域或 VPC 的标识。
- **规格与可售组合**：跨环境复用的模板应在 `Parameters` 中声明可用区 `ZoneId`、实例规格 `DBInstanceClass` 和存储类型 `DBInstanceStorageType`，在实例属性中用 `Ref` 绑定相应参数。部署前按目标地域的库存选择参数值，避免把某次可购的组合写死。这是模板复用建议，属性是否必填仍按资源定义判断。按[查询可售资源与变配目标](knowledge://clouds/aliyun/products/rds/availability.md)核对组合；`DescribeAvailableZones` 不能单独证明具体规格可购。
- **数据库与账号**：实例、数据库、账号和授权是不同资源操作。同栈创建时传递相应引用并满足特定依赖；复用已有对象时提供真实标识。账号类型和特殊依赖见[创建账号并授权](knowledge://clouds/aliyun/products/rds/database-accounts.md)。

## 生产运行准备

- 按业务的 RPO、恢复窗口与合规要求设置自动备份和保留期。在业务低峰安排备份，并为需要抵御地域故障的数据评估跨地域备份。
- 应用使用连接池，按实际连接数和负载设置上限。开启慢查询日志后根据业务基线分析并调优，避免套用固定阈值。读多写少时，可评估用只读实例分担读负载。

## 操作决策与易错边界

- 是否开通公网及采用哪种访问控制，应按目标引擎和网络架构确认；临时公网地址不宜作为稳定依赖。资源创建成功后仍需核对路由、白名单或安全组、DNS、账号权限和客户端配置。
- 库存或变配查询只返回可选配置，不执行创建或变更。资源的条件必填项和组合限制仍以 ROS schema 与对应引擎产品文档为准。
- 示例中的引擎版本、规格代码、存储类型和付费代码都不是全地域常量。字段值不完整或文档查询失败时，应查官方定义，不猜测枚举或用相近名称代替。
