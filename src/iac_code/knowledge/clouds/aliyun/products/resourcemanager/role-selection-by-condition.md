# 按条件判断诉求是否需要资源管理角色

产品入口与核心选型见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)「核心选型」。本页只判断条件分支里「该不该声明角色」；确定声明后，属性、参数与输出见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)。

## 何时采用

同一模板按环境条件启用治理配置时，先看条件为真的环境要解决什么，再决定该分支声明什么。真实诉求只是把单账号内资源按业务分组并分摊成本，或把本账号指定资源交给另一账号直接使用时，不要在该条件分支声明 `ALIYUN::ResourceManager::Role`：角色定义只给出创建语义与扮演策略，分组、分账与跨账号使用都不会因角色创建而落地，还会多出一个与该诉求无关的角色。只有确需一个可被受信主体扮演的身份时，才在该条件分支声明角色；仅复用已有角色时由调用方传入专用标识，不声明本资源。

## 诉求与能力对照

按[什么是资源管理](https://help.aliyun.com/zh/resource-management/product-overview/what-is-resource-management)的官方产品正文先分流，再落 ROS 类型：

| 真实诉求 | 采用能力 | 模板落点与边界 |
| --- | --- | --- |
| 单账号内多地域、多种云资源集中分组，并按组查看账单、分摊成本 | 资源组 | 资源组用于单账号内分组与授权管理（可设置组管理员），并可按组查看账单消费数据；只读查询既有组用 `DATASOURCE::ResourceManager::ResourceGroup`，判断见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)；复用既有组以调用方提供的已核实组 ID 为准，同栈新建组查资源管理创建类资源的官方 schema，均不声明角色 |
| 把本账号的指定资源交给另一账号直接使用 | 资源共享 | 资源所有者创建共享单元、添加共享资源与资源使用者；资源使用者可直接使用共享资源，允许执行的操作因资源类型不同而不同。共享的 ROS 类型与属性摘录未给出，查 ROS `GetResourceType` 或[资源管理产品指南](https://help.aliyun.com/zh/resource-management/)，不声明角色 |
| 建立多账号组织关系并集中管控（财资、安全、审计、合规） | 资源目录 | 用 `ALIYUN::ResourceManager::ResourceDirectory` 开通目录；开通后果、空属性边界与条件开通见[按条件开通资源目录](knowledge://clouds/aliyun/products/resourcemanager/resource-directory-conditional.md)，不声明角色 |
| 确需一个可被受信主体扮演的身份 | `ALIYUN::ResourceManager::Role` | 由栈创建并管理该角色；必填属性与返回标识见[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md) |

标签是另一套云资源标识手段，可用于分类、搜索、聚合与标签分账，与资源组分组不是同一能力；本页不展开标签写法，需要时查[资源管理产品指南](https://help.aliyun.com/zh/resource-management/)。

## 角色定义的语义边界

[ALIYUN::ResourceManager::Role 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role)只给出创建语义：必填 `RoleName` 与 `AssumeRolePolicyDocument`（扮演角色的权限策略内容），可选 `Description` 与 `MaxSessionDuration`（3600–43200 秒）；`Fn::GetAtt` 返回 `RoleId`、`Arn`、`RoleName` 等标识与元数据。四项属性中没有资源组、账单、共享单元、资源夹或目标账号字段，扮演策略也不是操作权限策略。因此：

- 创建角色不产生分组、分账或共享效果。`RoleId`/`Arn` 只是角色标识，不能当作「分组已完成」「成本已分摊」或「资源已共享」的凭据；角色定义与产品概览均未给出角色标识可替代资源组或共享单元的机制。
- 扮演策略不证明操作权限。`AssumeRolePolicyDocument` 回答「谁能扮演该角色」，不回答「扮演后能做什么」；下游要操作资源时，按[核对角色授权就绪](knowledge://clouds/aliyun/products/resourcemanager/role-authorization.md)逐分支核对受信主体、操作、范围、授权来源与核实状态。

## 条件为假时

在该条件分支声明了角色时，条件为假的环境不创建该角色；已声明的角色及其 `Ref`/`Fn::GetAtt` 引用按[按条件启用角色与资源组查询](knowledge://clouds/aliyun/products/resourcemanager/conditional-deployment.md)「下游引用处置：角色」逐项同条件跳过或改用调用方提供的已核实标识，本页不重复展开。分流确认该环境不需要角色时，不保留只为占位的角色声明。

## 易错边界

- 「条件为真」只说明该环境要启用治理配置，不说明要启用角色；先按诉求选能力，再决定条件分支声明什么。
- 把「建个角色」当成资源组或资源共享的替代：分组、分账与跨账号使用都不会因角色创建而落地。
- 把 `RoleId`/`Arn` 当作资源组 ID 或共享凭据：标识语义不可互替，资源组 ID 与组元数据属 `DATASOURCE::ResourceManager::ResourceGroup`，角色标识属角色，输入输出不可互用，见[查询已有资源组](knowledge://clouds/aliyun/products/resourcemanager/query-resource-group.md)。
- 反向漏判：确需受信主体扮演的身份时仍要声明角色，资源组或共享不能替代身份；声明后按[创建资源管理角色](knowledge://clouds/aliyun/products/resourcemanager/create-role.md)补齐必填属性。

## 未核实项与查询入口

以下内容官方摘录未覆盖，统一标「未核实，需查询官方 schema/文档」，不在模板或本页推断补写：

- 跨账号扮演细节：受信主体为其他账号时的 `AssumeRolePolicyDocument` 写法、扮演链路与生效条件，查[ALIYUN::ResourceManager::Role 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role)与[资源管理产品指南](https://help.aliyun.com/zh/resource-management/)。
- 角色与资源组、资源共享的联动：角色是否以资源组为授权范围、共享资源的操作权限如何与扮演策略配合，查[资源管理产品指南](https://help.aliyun.com/zh/resource-management/)中资源组与资源共享文档。
- 资源共享中各资源类型允许执行的操作清单，以及共享是否改变资源归属或账单关系，查资源共享相关官方文档（[资源管理产品指南](https://help.aliyun.com/zh/resource-management/)）。
- 资源组、资源共享在 ROS 中的创建类资源类型与属性，查 ROS `GetResourceType` 与[资源管理产品指南](https://help.aliyun.com/zh/resource-management/)。

依据：[什么是资源管理](https://help.aliyun.com/zh/resource-management/product-overview/what-is-resource-management)（资源目录、资源组、资源共享、标签的用途）、[ALIYUN::ResourceManager::Role 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-role)（创建语义、属性与返回值）。
