# 新建 RDS 实例与同栈依赖

## 何时采用

需要由当前 ROS 栈创建并管理实例时，使用 `ALIYUN::RDS::DBInstance`。已有实例应复用其 `DBInstanceId`；只需读取实例信息时，改用[查询并复用既有实例](knowledge://clouds/aliyun/products/rds/existing-instance.md)，不要再声明创建型资源。实例的完整属性、条件必填项、更新行为和输出以 [DBInstance 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance) 为准。

## 资源依赖怎么连接

- **地域与网络**：`VpcId`、`VSwitchId` 和 `ZoneId` 应属于同一目标部署环境。复用栈外网络时使用已核实的标识；同栈创建网络时引用对应资源输出，不混入其他地域或 VPC 的标识。
- **规格与可售组合**：`ZoneId`、`DBInstanceClass`、`DBInstanceStorageType` 等环境相关值可由调用方提供或经查询确定，不存在一律参数化的产品要求。按[查询可售资源与变配目标](knowledge://clouds/aliyun/products/rds/availability.md)核对组合；`DescribeAvailableZones` 不能单独证明具体规格可购。
- **数据库与账号**：实例、数据库、账号和授权是不同资源操作。同栈创建时传递相应引用并满足特定依赖；复用已有对象时提供真实标识。账号类型和特殊依赖见[创建账号并授权](knowledge://clouds/aliyun/products/rds/database-accounts.md)。

## 生产运行准备

- 按业务的 RPO、恢复窗口与合规要求设置自动备份和保留期。在业务低峰安排备份，并为需要抵御地域故障的数据评估跨地域备份。
- 应用使用连接池，按实际连接数和负载设置上限。开启慢查询日志后根据业务基线分析并调优，避免套用固定阈值。读多写少时，可评估用只读实例分担读负载。

## 操作决策与易错边界

- 是否开通公网及采用哪种访问控制，应按目标引擎和网络架构确认；临时公网地址不宜作为稳定依赖。资源创建成功后仍需核对路由、白名单或安全组、DNS、账号权限和客户端配置。
- 库存或变配查询只返回可选配置，不执行创建或变更。资源的条件必填项和组合限制仍以 ROS schema 与对应引擎产品文档为准。
- 示例中的引擎版本、规格代码、存储类型和付费代码都不是全地域常量。字段值不完整或文档查询失败时，应查官方定义，不猜测枚举或用相近名称代替。

## RDS MySQL 主备可用区

RDS MySQL 高可用版只指定单个主区和一台交换机时，说明模板未显式指定备区，不能据此承诺主备跨区，也不要断言备库一定在同区。应用层跨区不决定数据库的备区。[高可用系列](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/rds-high-availability-edition)

ROS `ALIYUN::RDS::DBInstance` 指定主备跨区时，先核实规格和主备区组合可售。

- `ZoneId` 指定主区，`SlaveZoneIds` 列出不同的备区。`VSwitchId` 用 `Fn::Join` 按先主后备的顺序将对应交换机 ID 用英文逗号拼成字符串。
- 另选 `MultiAZ: true` 时不能同时指定 `ZoneId`。[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)

## RDS MySQL 访问来源

[IP 白名单与关联安全组](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/set-security-group) 同时生效，允许来源取并集。安全组放行的是组内 ECS 实例，组的入站规则不会收窄已放行的 IP 网段。仅走内网也不代表仅应用层可访问。

只允许指定应用 ECS 时，在 ROS DBInstance 的必填 `SecurityIPList` 中引用各实例的 `PrivateIp`。单台直接引用，多台将各自的 `Fn::GetAtt` 放入同一个列表，用一次 `Fn::Join` 以英文逗号拼接。

`SecurityGroupId` 可选，若保留则核对其全部成员。明确允许整个 VPC 时才填写对应网段。数据库登录仍需认证。

[ROS DBInstance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance) · [PrivateIp](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecs-instance)
