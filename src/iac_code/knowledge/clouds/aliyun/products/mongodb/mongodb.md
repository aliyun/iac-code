# 云数据库 MongoDB 版

云数据库 MongoDB 版（ApsaraDB for MongoDB）是完全兼容 MongoDB 协议的文档数据库，基于飞天分布式系统与高可靠存储引擎，提供多节点高可用架构、弹性扩容、容灾、备份恢复与性能优化能力，适合移动应用、物联网、游戏、社交等场景中的非结构化或半结构化数据（[什么是云数据库 MongoDB 版](https://help.aliyun.com/zh/mongodb/product-overview/what-is-apsaradb-for-mongodb) · [产品指南](https://help.aliyun.com/zh/mongodb/)）。本页是在 ROS 原生模板中使用该产品资源的入口：先定新建还是复用，再按资源指引进入对应专题。

导航：[产品知识导航](knowledge://clouds/aliyun/products/index.md) · [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md) · [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)

## 核心选型

- 新建还是复用：新建实例用 `ALIYUN::MONGODB::Instance`；只读取已有实例的配置与网络信息用 `DATASOURCE::MONGODB::Instance`，不创建云资源。实例的网络与详情（`VpcId`、`VSwitchId`、`ZoneId`、`NetworkType` 等）只能从查询数据源的输出获取，创建资源本身不输出这些属性。
- 新建实例先定实例规格与存储容量（两者必填）、计费方式（按量付费或包年包月）、引擎版本与副本集节点数；取值范围、默认值与条件约束见[创建实例与配置选型](knowledge://clouds/aliyun/products/mongodb/instance-provisioning.md)。

## 资源指引

以下四类为本产品常用资源，按业务操作选择；未覆盖的 MongoDB 资源类型使用前查 ROS 资源目录与 `GetResourceType`。

- `ALIYUN::MONGODB::Instance`：创建副本集架构的实例；新建、克隆实例或从备份恢复时采用。输出 `DBInstanceId` 是同栈下游资源（查询数据源、私网 SRV 地址资源）的实例 ID 来源。必填属性、计费、可用区与克隆恢复条件见[创建实例与配置选型](knowledge://clouds/aliyun/products/mongodb/instance-provisioning.md)（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mongodb-instance#concept-48464-zh)）。
- `DATASOURCE::MONGODB::Instance`：按 `InstanceId` 只读查询一个已存在的实例，不创建或修改云资源；复用栈外已有实例、读取网络与配置详情，或按环境条件开关查询时采用。输入依赖、刷新策略与可用输出见[查询已有实例](knowledge://clouds/aliyun/products/mongodb/instance-query.md)（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-mongodb-instance)）。
- `ALIYUN::MONGODB::GlobalSecurityIPGroup`：创建全局 IP 白名单模板，集中维护一组白名单 IP；不创建或修改实例，与实例无必需依赖，可独立声明。必填属性、名单写法与绑定实例的边界见[管理全局 IP 白名单模板](knowledge://clouds/aliyun/products/mongodb/global-security-ip-group.md)（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mongodb-globalsecurityipgroup)）。
- `ALIYUN::MONGODB::PrivateSrvNetworkAddress`：为已有实例申请私网 SRV 连接地址，不创建或修改实例本身；必填输入 `DBInstanceId` 指向目标实例，实例须已存在。申请前提与引用写法见[申请私网 SRV 连接地址](knowledge://clouds/aliyun/products/mongodb/private-srv-network-address.md)（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mongodb-privatesrvnetworkaddress)）。

## 资源关系与依赖

- 典型依赖链：实例资源 `Fn::GetAtt` 输出 `DBInstanceId` → 查询数据源的 `Properties.InstanceId` 或 SRV 地址资源的 `Properties.DBInstanceId` → 在 `Outputs` 中用 `Fn::GetAtt` 取对应资源的输出。`Ref` / `Fn::GetAtt` 引用自动形成隐式依赖，无需额外 `DependsOn`。
- 白名单模板与实例、SRV 地址资源之间没有必需依赖，是否组合按业务需要与官方文档确认。
- `Fn::GetAtt` 的属性名必须逐字匹配目标资源自身的合法输出，不得跨资源取属性。

## 跨资源易错边界

- 实例 ID：`ALIYUN::MONGODB::Instance` 输出 `DBInstanceId`；`DATASOURCE::MONGODB::Instance` 输出 `InstanceId`，其输出列表不含 `DBInstanceId`；在 `ALIYUN::MONGODB::PrivateSrvNetworkAddress` 上 `DBInstanceId` 是必填输入而非输出。
- 大小写：实例输入 `DBInstanceStorage` 对应查询输出 `DbInstanceStorage`；实例输入 `TDEStatus` 对应查询输出 `TdeStatus`。
- 计费：实例输入用 `ChargeType`，查询输出用 `PaymentType`。
- 状态：`DBInstanceStatus` 只在实例输出中；查询数据源没有该输出，锁定状态用 `LockMode`。
- 白名单层级：实例级 `SecurityIPArray`（string，覆盖式更新）、模板级 `GlobalSecurityIpList`（list）、查询输出 `SecurityIps`/`SecurityIpList` 分属不同资源与层级，不可互换；`GlobalSecurityGroupId` 是白名单模板 ID，不是实例的 ECS 安全组属性 `SecurityGroupId`。
- 连接串：实例输出 `ConnectionURI`，SRV 地址资源输出 `PrivateSrvConnectionStringUri`，查询数据源输出列表不含后者，三者不可混用。

## 约束不全时的查询入口

嵌套子字段（如 `PrivateConnections`、`NetworkAddresses`）、`Ref` 返回值与本页未展开的条件，先查 ROS `GetResourceType` 获取目标资源官方 schema，再查对应官方资源文档；无法确认时如实说明，不凭字段名或 API/SDK 参数推断 ROS 层级与取值。
