# 数据管理 DMS

数据管理 DMS 是支撑数据全生命周期的数据管理平台，集数据管理、结构管理、用户授权、安全审计、数据趋势、数据追踪、BI 图表、性能与优化和服务器管理于一体，并覆盖数据资产管理、数据治理、数据集成与灾备（[DMS 产品概述](https://help.aliyun.com/zh/dms/product-overview/what-is-dms)）。本入口只覆盖 ROS 原生资源 `ALIYUN::DMS::Instance` 与 `DATASOURCE::DMS::Database`：前者把已有数据库实例注册进 DMS，后者查询已注册数据库的元数据；两者都不创建数据库实例本身。

## 核心选型

- 需要把一个已存在的数据库实例纳入 DMS 统一管理、授权、审计或后续数据研发流程时，选择 `ALIYUN::DMS::Instance`。它建立 DMS 与数据库之间的注册关系，不是创建数据库的入口；字段与条件约束见[注册数据库实例到 DMS](knowledge://clouds/aliyun/products/dms/register-dms-instance.md)。
- 数据库已注册，仅需在栈内获取其元数据时，选择 `DATASOURCE::DMS::Database`。该资源只读，不注册、不修改资源；定位字段与输出属性见[查询已注册数据库信息](knowledge://clouds/aliyun/products/dms/query-dms-database.md)。
- 数据库已在其他栈或控制台注册时，不要为了查询而重复创建注册资源；直接查询存量数据库，但先确认目标仍处于已注册状态。
- 数据库尚未注册且需要同一栈完成“注册后查询”时，先创建注册资源，再创建数据源，并保证依赖顺序；取舍与写法见[组合注册与查询](knowledge://clouds/aliyun/products/dms/dms-operational-decisions.md)。
- 仅创建数据库实例本身不属于本入口范围；应选择对应数据库产品或实例资源，再决定是否注册到 DMS。

## 关键约束与操作判断

- `ALIYUN::DMS::Instance` 只注册已有实例；注册必填项、来源与引擎相关条件、账号身份和敏感信息边界见[注册数据库实例到 DMS](knowledge://clouds/aliyun/products/dms/register-dms-instance.md)。
- `DATASOURCE::DMS::Database` 只读查询，没有 `InstanceId` 输入；按连接信息定位已注册数据库，字段范围、刷新策略与输出属性见[查询已注册数据库信息](knowledge://clouds/aliyun/products/dms/query-dms-database.md)。
- 同栈“先注册后查询”必须保证创建顺序；复用存量注册与同栈创建的选择、`Fn::GetAtt` 与 `DependsOn` 的适用边界见[组合注册与查询](knowledge://clouds/aliyun/products/dms/dms-operational-decisions.md)。
- DMS 的产品能力多于这两个 ROS 资源；ROS 只覆盖注册与元数据查询，能力边界见[DMS 产品能力与边界](knowledge://clouds/aliyun/products/dms/dms-capabilities.md)。
- 本入口知识用于 ROS 模板设计与配置判断，不证明云端库存、权限或运行状态已验证；字段取值与约束以官方资源定义为准，不要凭 API/SDK 参数推断 ROS 层级或约束。

## 官方来源

- [DMS 产品概述](https://help.aliyun.com/zh/dms/product-overview/what-is-dms)
- [DMS 产品介绍](https://help.aliyun.com/zh/dms/)
- [ALIYUN::DMS::Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dms-instance)
- [DATASOURCE::DMS::Database 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-dms-database)
