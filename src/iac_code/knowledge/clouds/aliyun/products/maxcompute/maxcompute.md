# 大数据计算服务 MaxCompute 产品指引

MaxCompute（原 ODPS）是阿里云自研的全托管 Serverless 云数据仓库，面向 TB/PB 级海量数据做离线与近实时分析，存算分离、弹性按量付费，支持湖仓一体开放架构，并通过 SDK/API/JDBC 与 DataWorks、PAI 等上层产品集成（[什么是 MaxCompute](https://help.aliyun.com/zh/maxcompute/user-guide/what-is-maxcompute)）。项目（Project）是计算配额、存储与安全的治理边界。在 ROS 模板中，`ALIYUN::MaxCompute::Project` 负责创建项目，`ALIYUN::MaxCompute::Role` 在项目内定义角色并承载授权，两者配合完成「建项目—定权限」的交付。

## 核心选型与关键约束

- **新建还是复用项目**：项目已存在、不在本栈管理时，Role 的 `ProjectName` 直接传项目名；项目与角色同栈创建时，用 `{"Fn::GetAtt": ["<项目逻辑ID>", "Name"]}` 绑定，既保证名称一致，又建立先建项目、后建角色的依赖。共用同一个项目名参数只保证取值一致，不建立创建顺序。两种组建方式的核对要点见[项目与角色的组建和引用](knowledge://clouds/aliyun/products/maxcompute/project-role-setup.md)。
- **多数项目配置在创建时锁定**：官方 Project 资源文档逐项标注「允许更新」，仅 `IpWhiteList` 为是，其余属性（含整个项目属性对象）均为否。计费方式、默认配额、数据类型版本、存储加密等必须在创建项目前定稿，建成后改模板更新栈不能切换这些配置。逐项对照结论、创建前核对清单与参数接线细则见[项目配置的创建前定稿与更新边界](knowledge://clouds/aliyun/products/maxcompute/project-config-lifecycle.md)。
- **角色类型与授权方式**：Role 的 `Type` 必填，取 `Admin`（管理员角色，可授予管理相关权限）或 `Resource`（资源角色）；授权内容按所选方式填写 `Acl` 或 `Policy`，官方口径是「用其一可不填另一」，不是互斥，也不是必填其一。

## 资源用途、依赖与影响选型的条件

### ALIYUN::MaxCompute::Project

创建 MaxCompute 项目，由资源栈负责新建与配置，不是对既有项目的只读查询。唯一必填属性 `Name`，须以小写字母开头、仅含小写字母/数字/下划线（pattern 与长度见[组建专题](knowledge://clouds/aliyun/products/maxcompute/project-role-setup.md)），命名不合规是常见的创建失败原因。付费类型、默认配额、项目属性等可选配置影响成本与 SQL 行为，定稿前读[配置专题](knowledge://clouds/aliyun/products/maxcompute/project-config-lifecycle.md)。文档明确的输出属性仅 `Name`；离线官方资料未给出对项目资源使用 `Ref` 的返回语义，不要假设 `Ref` 项目资源即返回项目名，取项目名用 `Fn::GetAtt` 的 `Name`。资源定义见[官方 Project 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-maxcompute-project)。

### ALIYUN::MaxCompute::Role

在指定 MaxCompute 项目内创建角色并定义授权。`ProjectName`、`RoleName`、`Type` 必填；`ProjectName` 须与目标项目的 `Name` 一致。Role 没有直接指向 Project 资源 ID 的属性，仅通过项目名关联项目：复用已有项目时须自行确认项目名正确、项目已存在；同栈创建时用上述 `Fn::GetAtt` 绑定建立依赖。输出属性为 `ProjectName`、`RoleName`，没有 `Name` 输出，`Fn::GetAtt` 不得获取文档未列出的属性。命名与取值约束、授权方式选择与最短局部示例见[项目与角色的组建和引用](knowledge://clouds/aliyun/products/maxcompute/project-role-setup.md)，资源定义见[官方 Role 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-maxcompute-role)。

## 引用与核对要点

- `Ref` 只能指向已声明的资源、参数与支持的伪参数；`Fn::GetAtt` 只能取资源文档列出的输出属性，两者合法目标集合不同，不得混用。输出属性清单与引用核对见[项目与角色的组建和引用](knowledge://clouds/aliyun/products/maxcompute/project-role-setup.md)。
- 必填参数由「省略 `Default`」实现；`Required` 仅前端表单展示、不参与校验。参数类型、`AllowedValues`、`NoEcho` 与外部输入接线细则见[配置专题](knowledge://clouds/aliyun/products/maxcompute/project-config-lifecycle.md)。
- 条件创建的资源：引用其属性的输出应挂与该资源相同的 `Condition`；`Fn::Equals` 比较参数取值时操作数必须写 `{"Ref": "<参数名>"}`，裸参数名字符串只是字面量。写法与核对见[配置专题](knowledge://clouds/aliyun/products/maxcompute/project-config-lifecycle.md)。
- 属性类型、必填、允许更新与输出属性以 ROS 资源定义为准。随附离线官方摘录已给出的事实直接采用，不为同一事实发起在线查询；仅摘录未覆盖或明确标注截断的细节（如 `RoleName` 的命名 pattern、`Acl`/`Policy` 子字段、`IpWhiteList` 更新的生效口径）才查在线官方资源文档或 ROS `GetResourceType` 的资源 schema。产品 OpenAPI（如 `CreateProject`）元数据是另一套接口口径，不能替代资源 schema，也不用于推断 map 子字段。
- map 属性（`IpWhiteList`、名为 `Properties` 的属性、`Encryption`、`Acl`、`Policy`）的嵌套子字段以官方资源 schema 为准，不凭字段名或 API/SDK 参数推断 ROS 嵌套层级；无法确认时如实说明，不推断缺失细节。

## 专题导航

- [项目配置的创建前定稿与更新边界](knowledge://clouds/aliyun/products/maxcompute/project-config-lifecycle.md)：各属性创建后能否更新的对照结论、仅 IP 白名单可后续调整的边界、创建前核对清单、外部输入接线与变更规划易错点。
- [项目与角色的组建和引用](knowledge://clouds/aliyun/products/maxcompute/project-role-setup.md)：复用与同栈两种组建方式、命名约束、角色类型与授权方式、引用与输出核对、最短局部示例。
