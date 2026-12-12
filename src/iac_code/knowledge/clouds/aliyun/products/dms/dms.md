# 数据管理 DMS

数据管理 DMS（Data Management）是一款支撑数据全生命周期的数据管理平台，可用于全域数据资产管理、数据治理、数据库设计开发、数据集成、数据开发和数据消费，并内置数据灾备的备份恢复能力，同时覆盖用户授权与安全审计等场景。本页是 DMS 产品入口：先判断操作目标，再进入对应专题读取字段决策与易错边界；不要把本页当作完整属性表或部署模板。

## 能力选择与依赖

| 业务目标 | ROS 类型 | 关键判断 |
|---|---|---|
| 已有阿里云 UID，需要把用户录入本企业 DMS，并设置状态或角色 | `ALIYUN::DMS::User` | 只登记既有阿里云 UID，不用于创建阿里云账号；`Uid` 是唯一必填属性，`Uid` 与 `Tid` 不允许更新。状态、角色与输出引用见 [DMS 用户录入](knowledge://clouds/aliyun/products/dms/enroll-user.md)。 |
| 已有数据库实例，需要纳入 DMS 管理 | `ALIYUN::DMS::Instance` | 只建立 DMS 注册关系，不创建数据库、ECS、RDS 或 VPC。详见 [DMS 数据库实例注册](knowledge://clouds/aliyun/products/dms/register-instance.md)。 |
| 查询已注册到 DMS 的数据库元数据 | `DATASOURCE::DMS::Database` | 只读查询，目标必须已经注册；不能用它创建或注册实例。详见 [DMS 数据库查询](knowledge://clouds/aliyun/products/dms/query-database.md)。 |

组合判断：

- 先注册后查询：同一模板内 `DATASOURCE::DMS::Database` 必须在 `ALIYUN::DMS::Instance` 注册成功后解析。优先把数据源的 `Host`、`Port` 通过 `Fn::GetAtt` 指向实例输出以形成隐式依赖；若数据源属性均来自参数，则用 `DependsOn` 显式依赖实例。
- 复用存量：数据库已在 DMS 注册时，可只使用 `DATASOURCE::DMS::Database` 查询，不强制在模板中重复注册；跨栈使用前需确认注册状态。
- 用户录入与数据库资源解耦：官方 `ALIYUN::DMS::User` 页未声明依赖字段或依赖要求；是否同栈取决于业务与调用方约束，不要为了录入用户而强行创建数据库资源。
- 底层资源选型：需要创建或变更数据库、ECS、RDS、VPC 时，先用对应云产品资源；DMS 资源负责录入用户、注册实例或查询已存在资源。

## 资料核对边界

官方摘录只给出部分取值或触发条件的字段（如 `InstanceSource` 与 `EnvType` 的完整枚举、部分条件必填触发值）已在对应专题标注。约束证据不全时以官方资源页或 ROS schema 为准，不在正文推断完整枚举、范围或部署结论。本页及专题只覆盖资源建模与字段选择，不代表已验证云端库存、账号权限、部署或运行时健康。

## 官方资料

- 数据管理 DMS 产品概述：https://help.aliyun.com/zh/dms/product-overview/what-is-dms
- `ALIYUN::DMS::User`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dms-user#concept-1957117
- `ALIYUN::DMS::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dms-instance#concept-1930538
- `DATASOURCE::DMS::Database`：https://help.aliyun.com/zh/ros/developer-reference/datasource-dms-database
