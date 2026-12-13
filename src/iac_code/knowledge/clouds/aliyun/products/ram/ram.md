# 访问控制 RAM

访问控制 RAM（Resource Access Management）是阿里云提供的用户身份与资源访问权限管理服务，用于集中控制“谁可以访问哪些云资源”（[官方产品说明](https://help.aliyun.com/zh/ram/product-overview/what-is-ram)）。本入口仅覆盖 ROS 编排中的 `ALIYUN::RAM::Role` 与 `DATASOURCE::RAM::Role`；其他 RAM 能力与资源以对应官方定义为准。

## 核心选型

- 需要新的可扮演角色并让模板管理其生命周期时，使用 `ALIYUN::RAM::Role`。创建前必须确定角色名称与信任策略；权限策略、会话时长、标签和删除行为仅在业务需要时配置，详见 [创建 RAM 角色并配置授权](knowledge://clouds/aliyun/products/ram/create-ram-role.md)。
- 角色已经存在且本次只需要读取或向下游传递其标识时，使用 `DATASOURCE::RAM::Role`，不要为查询而重复创建同名角色，详见 [查询并复用已有 RAM 角色](knowledge://clouds/aliyun/products/ram/query-ram-role.md)。
- 同一模板中先创建角色再查询时，查询必须等待角色创建完成；角色在栈外已存在时，直接按名称查询。依赖方式、刷新语义和输出选择见查询专题。
- 同栈创建后只需要 `Arn`、`RoleId` 或 `RoleName` 时，可直接引用角色资源输出；需要 `Description`、`CreateDate`、`MaxSessionDuration` 或 `UpdateDate` 时才引入数据源。

## 关键约束

- `ALIYUN::RAM::Role` 的 `RoleName` 与 `AssumeRolePolicyDocument` 必填；`RoleName` 最长 64 字符并受自定义约束 `ram.role.name` 校验（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role#concept-48369-zh)）。
- `AssumeRolePolicyDocument` 是 map 类型的 JSON 信任策略对象，不是字符串；可信实体完整语法和嵌套结构以官方资源定义与 RAM 产品文档为准，不要从 API/SDK 字段名推断。
- `DATASOURCE::RAM::Role` 是只读查询；`RoleName` 可选，未指定时官方定义为使用当前 RAM 角色，因此查询指定角色时应显式提供（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-ram-role)）。
- 两类资源的 `Fn::GetAtt` 输出集合不同。需要 `RoleId`、`Arn` 或 `RoleName` 时按用途选择；其他输出与跨资源边界见查询专题。
- 本入口未展开的属性、嵌套键或版本差异，先核对官方资源定义；摘录只给出部分取值时，不能当作完整枚举或校验白名单。

## 官方资料

- [什么是访问控制](https://help.aliyun.com/zh/ram/product-overview/what-is-ram)
- [`ALIYUN::RAM::Role` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role#concept-48369-zh)
- [`DATASOURCE::RAM::Role` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-ram-role)
