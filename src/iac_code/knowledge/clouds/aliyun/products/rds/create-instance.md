# 新建 RDS 实例与同栈依赖

## 何时采用

用 `ALIYUN::RDS::DBInstance` 在当前栈创建和管理实例。复用已有实例时传入 `DBInstanceId`，只读查询见[查询并复用既有实例](knowledge://clouds/aliyun/products/rds/existing-instance.md)。必填项、更新行为和输出见[DBInstance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)。

## 资源依赖怎么连接

- **地域与网络**。按目标环境核对 `VpcId`、`VSwitchId` 和 `ZoneId`。栈外网络使用已核实的标识，同栈创建时引用资源输出。
- **规格与库存**。跨环境复用的模板在 `Parameters` 中声明 `ZoneId`、`DBInstanceClass` 和 `DBInstanceStorageType`，用 `Ref` 绑定实例属性。部署前按[可售组合](knowledge://clouds/aliyun/products/rds/availability.md)核对参数值。`DescribeAvailableZones` 只能筛选候选组合，具体规格以购买页为准。
- **数据库与账号**。同栈创建时用引用传递实例 ID、账号名和库名，复用已有对象时核实标识。授权顺序见[创建账号并授权](knowledge://clouds/aliyun/products/rds/database-accounts.md)。

## 生产运行准备

- 按业务的 RPO、恢复窗口与合规要求设置自动备份和保留期。在业务低峰安排备份，并为需要抵御地域故障的数据评估跨地域备份。
- 应用使用连接池，按实际连接数和负载设置上限。开启慢查询日志后根据业务基线分析并调优，避免套用固定阈值。读多写少时，可评估用只读实例分担读负载。

## 部署校验与连通性

按目标引擎和网络架构决定公网访问与访问控制。临时公网地址不宜作为稳定依赖。实例创建后核对路由、白名单或安全组、DNS、账号权限和客户端配置。
库存和变配查询仅返回可选配置。创建或变更时另查 ROS 条件必填项与组合限制。
引擎版本、规格代码、存储类型和付费代码按目标地域核实，缺失的枚举值查官方定义。

## RDS MySQL 主备可用区

RDS MySQL 高可用版仅指定主区和一台交换机时，模板未显式指定备区。实际主备是否跨区须核实实例配置，应用部署区域无法决定数据库备区。[高可用系列](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/rds-high-availability-edition)

配置 `ALIYUN::RDS::DBInstance` 的主备跨区部署前，先核实规格和主备区组合可售。

- `ZoneId` 指定主区，`SlaveZoneIds` 列出不同的备区。主备跨区时，`VSwitchId` 用 `Fn::Join` 按先主后备的顺序将交换机 ID 用英文逗号拼成字符串。
- 另选 `MultiAZ: true` 时不能同时指定 `ZoneId`。[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance)

## RDS MySQL 访问来源

[IP 白名单与关联安全组](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/set-security-group) 同时生效，允许来源取并集。安全组放行的是组内 ECS 实例，组的入站规则不会收窄已放行的 IP 网段。仅走内网也不代表仅应用层可访问。

只允许指定应用 ECS 时，在 ROS DBInstance 的必填 `SecurityIPList` 中引用各实例的 `PrivateIp`。单台直接引用，多台将各自的 `Fn::GetAtt` 放入同一个列表，用一次 `Fn::Join` 以英文逗号拼接。

`SecurityGroupId` 可选，若保留则核对其全部成员。明确允许整个 VPC 时才填写对应网段。数据库登录仍需认证。

[ROS DBInstance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-dbinstance) · [PrivateIp](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecs-instance)
