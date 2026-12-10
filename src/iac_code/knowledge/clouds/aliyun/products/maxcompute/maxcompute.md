# 大数据计算服务 MaxCompute

MaxCompute（原名 ODPS）是阿里云自主研发、完全托管的云原生数据仓库，面向 TB/PB 级海量数据，提供完善的数据导入方案与多种经典分布式计算模型，以 SaaS 化服务承载大数据计算与分析，并覆盖企业级安全（[产品简介](https://help.aliyun.com/zh/maxcompute/)、[什么是 MaxCompute](https://help.aliyun.com/zh/maxcompute/user-guide/what-is-maxcompute)）。

在 ROS 模板中，MaxCompute 通过两类资源建模，可独立声明、不必成对出现：

- `ALIYUN::MaxCompute::Project`：创建项目，作为数据、计算配额与权限的管理边界（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-maxcompute-project)）。创建与配置判断见[创建与复用 MaxCompute 项目](knowledge://clouds/aliyun/products/maxcompute/project-provisioning.md)。
- `ALIYUN::MaxCompute::Role`：在指定项目内定义角色并承载授权，必须挂接已有或同栈创建的项目（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-maxcompute-role)）。选型与依赖见[为项目配置角色授权](knowledge://clouds/aliyun/products/maxcompute/role-authorization.md)。

## 核心选型

- 只交付项目本身（建项目、计费、配额、访问控制）→ 只用 Project；只在已有项目内做权限管理 → 只用 Role，不重复创建项目；项目与角色同栈交付时，先解决项目名引用与创建顺序，见[角色专题](knowledge://clouds/aliyun/products/maxcompute/role-authorization.md)。
- 新建还是复用项目：新业务、新环境需要独立的数据与权限边界时新建 Project；项目已存在时直接复用项目名。命名与创建判断见[项目专题](knowledge://clouds/aliyun/products/maxcompute/project-provisioning.md)。
- 配额付费：按量付费（`PayAsYouGo`）适合用量波动或验证期负载，包年包月（`Subscription`）适合长期稳定负载；取值别名与默认配额指定方式见项目专题。
- 角色与授权：需要授予管理相关权限选 `Admin`，面向资源操作的授权选 `Resource`；授权载体在 `Acl` 与 `Policy` 之间按授权方式选择，官方口径见角色专题。

## 关键约束与操作判断

- Role 与 Project 之间只靠项目名关联：`ProjectName` 须与目标项目 `Name` 一致，没有指向 Project 资源 ID 的属性；复用与同栈创建的引用写法、顺序保证见角色专题。
- 项目名有严格的小写命名约束，不合规是常见的创建失败原因；pattern 与参数化建议见项目专题。
- `Fn::GetAtt` 只能取资源文档列出的输出属性，各资源的输出清单见对应专题；需要其他返回值时先查官方资源定义，不臆造输出。
- map 类属性（IP 白名单、项目属性、`Acl`、`Policy`）的内部子字段未在离线资料中确认，填写前查官方 schema，不按 API/SDK 参数名推断 ROS 嵌套层级。

## 查询入口与证据边界

- 本知识库未覆盖的字段、嵌套子字段或约束，用 ROS `GetResourceType` 查询目标资源类型 schema，或查官方资源文档页（[Project](https://help.aliyun.com/zh/ros/developer-reference/aliyun-maxcompute-project)、[Role](https://help.aliyun.com/zh/ros/developer-reference/aliyun-maxcompute-role)），不臆造字段、默认值或嵌套层级。
- 官方摘录仅给出部分取值或描述时，按常见示例对待，完整定义以官方资源 schema 为准，不作为校验白名单。

## 专题导航

- [创建与复用 MaxCompute 项目](knowledge://clouds/aliyun/products/maxcompute/project-provisioning.md)：何时新建与复用、命名约束、计费与 Quota 选择、白名单与项目属性配置、schema 层级开关、输出边界。
- [为项目配置角色授权](knowledge://clouds/aliyun/products/maxcompute/role-authorization.md)：Admin/Resource 选择、`Acl` 与 `Policy` 口径、项目依赖与创建顺序、输出与条件创建边界。
