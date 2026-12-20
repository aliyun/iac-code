# 配置 DataWorks 工作空间成员授权

返回[大数据开发治理平台 DataWorks 产品入口](knowledge://clouds/aliyun/products/dataworks/dataworks.md)。本页处理 `ALIYUN::DataWorks::ProjectMember` 的选型与适用场景：本栈新建工作空间后为开发或运维人员开通成员权限、既有成员入栈或调整角色、归属判定、字段承载、输出与验收。空间创建与模式见[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)与[选择 DataWorks 工作空间模式](knowledge://clouds/aliyun/products/dataworks/workspace-mode.md)，既有空间见[迁移既有 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)，资源组绑定见[工作空间与资源组关联](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)。

**取页条件**：涉及既有成员、归属不明、角色取值未定或成员字段/参数/输出报错时读本页对应小节；调用方明确由栈配置成员授权、成员与角色输入已给定且不涉既有成员纳管时，按“必填字段与参数承载”直接成稿，不必通读。

## 官方依据

- [CreateProjectMember](https://help.aliyun.com/en/dataworks/developer-reference/api-dataworks-public-2024-05-18-createprojectmember)要求 `ProjectId`、`UserId`、`RoleCodes` 全部必填：`ProjectId` 为已存在工作空间 ID，`UserId` 必须是已存在租户成员的 DataWorks 账号 ID（官方说明可在管理中心的“租户成员与角色”页面取得该 ID），本资源不创建 RAM 用户或租户身份；`RoleCodes` 为 1–10 项且取自 `ListProjectRoles` 返回的角色编码；该 API 需 DataWorks 基础版或更高版本。
- [官方 ROS 成员资源属性摘要](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-listresourcetypes)给出可用输出 `ProjectId`、`RoleCodes`、`UserId`，并说明更新补授声明中缺失的角色编码、回收已从声明移除的角色编码；摘要对外部另行添加角色的处理与 ROS 删除语义截断，未核实前不推断。
- [什么是 DataWorks](https://help.aliyun.com/zh/dataworks/user-guide/what-is-dataworks)确认平台具备权限管控等数据安全能力，成员授权是真实产品场景；[工作空间概述](https://help.aliyun.com/zh/dataworks/user-guide/workspace-management)将工作空间作为任务开发和成员权限管理的基本单元。
- 官方[创建工作空间](https://help.aliyun.com/zh/dataworks/user-guide/create-a-workspace)的后续步骤与[模式专题](knowledge://clouds/aliyun/products/dataworks/workspace-mode.md)一致：创建空间（含简单/标准模式）不自动为开发或运维人员配置成员权限，创建后需另行绑定计算资源、添加空间成员，再进入开发与调度配置；[迁移专题](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)同样明确空间创建不自动迁移成员权限。
- 官方[如何添加工作空间成员和角色](https://help.aliyun.com/zh/dataworks/user-guide/add-workspace-members-and-assign-roles-to-them)说明：成员是主账号下的 RAM 用户，DataWorks 不创建或存储用户身份；添加成员须由拥有该工作空间空间管理员角色的操作者执行，主账号默认拥有其创建工作空间的空间管理员角色；控制台入口为 DataWorks 管理中心目标工作空间的“空间成员与角色”页签，可在“空间成员”列表查看与调整成员角色。
- [ListProjectRoles](https://help.aliyun.com/en/dataworks/developer-reference/api-dataworks-public-2024-05-18-listprojectroles)响应 `ProjectRoles[].Code` 为角色编码；`role_project_guest` 与默认系统角色 `ProjectId=-1` 是官方示例，不是完整枚举。
- [ListProjectMembers](https://help.aliyun.com/en/dataworks/developer-reference/api-dataworks-public-2024-05-18-listprojectmembers)分页查询工作空间成员的 `UserId`、`Status` 与 `Roles[].Code`，需 DataWorks 基础版及以上；[GetProjectMember](https://help.aliyun.com/en/dataworks/developer-reference/api-dataworks-public-2024-05-18-getprojectmember)用 `ProjectId` 与 `UserId` 查询单个成员详情。二者均可作为产品侧成员现状与验收入口。

## 成员授权一次决策

按“成员是否已存在 → 授权归本栈还是外部 → 所需角色是否明确”一次判定，命中即停：

1. **空间本栈新建、成员身份已存在、所需角色明确**：声明 `ALIYUN::DataWorks::ProjectMember`。`ProjectId` 用同栈 `ALIYUN::DataWorks::Project` 的 ID 输出（`Fn::GetAtt` 引用已形成顺序依赖，不必另加显式依赖），空间为外部既有空间时用已确认的整数 ID；`UserId` 用已确认的租户成员账号 ID；`RoleCodes` 写入经 `ListProjectRoles` 核对的角色编码列表。
2. **成员与角色已存在且已属本栈**：不新增第二个声明；按期望完整角色集更新既有声明的 `RoleCodes`（更新补授缺失、回收移除）。先取产品侧成员现值确认期望角色集，角色诉求不明先核对再改，不盲改。
3. **成员已存在、归属外部或归属不明**：先用产品侧成员查询（控制台、`GetProjectMember` 或 `ListProjectMembers`）确认成员与角色现状；成员声明不是导入或接管入口，声明不等于纳管外部成员。未核实接管/导入能力前转产品侧处理（由空间管理方在成员管理入口配置）或仅引用已确认标识；确需栈管理时先查[官方资源摘要](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-listresourcetypes)与[支持偏差检测和资源导入的资源类型](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import)。
4. **成员身份不存在**：本资源不创建 RAM 用户或租户身份；先在账号与租户侧准备成员，并在管理中心“租户成员与角色”页面取得 DataWorks 账号 ID，再声明授权，不虚构 `UserId`。
5. **所需角色不明确或取值未知**：先查 `ListProjectRoles` 返回值；摘要未提供完整枚举，常见示例不是白名单，不凭印象写角色编码。

## 必填字段与参数承载

- 三项均必填：`ProjectId` 为 Integer（参数 `Number`），`UserId` 为 String（参数 `String`），`RoleCodes` 为 1–10 项的 List（参数 `Json`，用 JSON 数组承载）。外部必填输入用不设 `Default` 表达，不写 `Required` 字段。
- **`RoleCodes` 是复数列表属性**：不要按印象改为单数 `RoleCode`，也不要把对应参数写成 String。参数名按调用方规则与属性原名拼接，逐个资源核对调用方明确绑定、其余参数命名与下游引用，检查是否误用另一资源（如 Project、Route、ResourceGroupRelation）的输入。
- 列表参数的 `NoEcho`、`AllowedValues` 等元数据仅在调用方明确要求时添加；取值校验须与官方约束一致，避免收窄允许输入。
- 同栈引用时空间 ID 读 `Project` 的 `Id`，不把 `ProjectIdentifier`、显示名、资源组标识或成员授权输出当空间 ID 来源；Project 可写属性不含成员字段，不虚构成员类属性。
- 交付的整份 JSON 是 ROS 模板：顶层版本键为必选的 `ROSTemplateFormatVersion`，当前取值 `2015-09-01`；不要换成其他编排服务（如 OOS）的模板格式键，否则整份文档不再是 ROS 模板。结构写法见[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)。

## 输出与验收

- `Fn::GetAtt` 可读 `ProjectId`、`RoleCodes`、`UserId`；输出属性名以本资源返回清单为准，代表用户 ID 的返回属性是 `UserId`，不直接引用资源逻辑 ID，也不用输入参数回显替代资源返回值。`RoleCodes` 返回值反映当前授权结果，不是角色枚举白名单。
- 验收先确认产品侧成员查询入口：DataWorks 管理中心该工作空间的“空间成员与角色”页签（在“空间成员”列表核对成员与角色，操作者须拥有空间管理员角色）、[GetProjectMember](https://help.aliyun.com/en/dataworks/developer-reference/api-dataworks-public-2024-05-18-getprojectmember)或[ListProjectMembers](https://help.aliyun.com/en/dataworks/developer-reference/api-dataworks-public-2024-05-18-listprojectmembers)；再以成员现状核对 `UserId` 与角色集。栈事件与栈输出不是产品侧成员权限的唯一证据。
- 成员授权不等于引擎绑定或调度就绪：官方说明 DataWorks 角色权限会映射到底层计算引擎权限（如开发角色对应已绑定 MaxCompute 项目的相应读写权限），但这是对已绑定引擎的权限映射，不等于计算引擎、数据源、调度资源组或任务已配置；授权后仍需完成绑定与调度配置。`EnvTypes` 等空间输出也不是授权、引擎或调度完成的验收依据。

## 与空间创建和资源组绑定的边界

- 创建 `Project` 不自动配置普通成员权限：官方创建流程的后续步骤要求创建后另行添加空间成员，自建工作空间为邀请制，成员须由空间管理员添加后才能访问；产品侧创建会设置空间管理员（控制台默认当前登录账号，主账号默认拥有其创建工作空间的空间管理员角色），但不替代开发或运维成员的显式授权。除 `Tags` 外 Project 属性不可栈更新，且可写属性不含成员或管理员字段。要加人不要改空间属性（会因不可更新或字段不存在失败），走本资源或产品侧成员管理。
- 本资源 `ProjectId` 指向已存在的工作空间：空间须已存在或同栈先建；成员授权与 `ResourceGroupRelation` 相互独立，绑定资源组不授予成员权限，成员授权不绑定资源组，也不创建空间或资源组。
- 产品侧成员管理在“空间成员”列表的角色列改角色、操作列移除成员，但项目所有者（通常为创建该工作空间的阿里云主账号）不支持移除。产品 API [DeleteProjectMember](https://help.aliyun.com/en/dataworks/developer-reference/api-dataworks-public-2024-05-18-deleteprojectmember)会移除工作空间成员及其角色；但这不等于 ROS 资源删除或 `DeletionPolicy` 语义。删除成员资源或删栈后的成员权限语义未核实；确需移除时先核对[资源与 `DeletionPolicy` 说明](https://help.aliyun.com/zh/ros/user-guide/resources)与[从资源栈移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)并审阅更改集，不用删除动作验证语义，也不把删栈当移除成员的手段。

## 易错边界

- 把 `RoleCodes` 写成单数 `RoleCode` 或把列表参数当 String，导致资源属性与输入参数同时出错；以官方属性表的属性名与类型为准。
- 未经核实把成员声明当作接管外部已有成员，或假设外部另行添加的角色会被自动回收或保留。
- 试图用更新 Project 属性加人、换模式或授权，忽略除 `Tags` 外不可更新且无成员字段。
- 凭印象写角色编码，或把 `RoleCodes` 的 1–10 项数量约束当作唯一取值约束（取值仍须来自 `ListProjectRoles`）。
- 类型或输出错误时，核对本资源创建与只读查询各自支持的返回属性；不把 Project、Route 的输出名搬到本类型，不把 `Ref` 回显当成员现状。
- 只凭栈输出或事件成功验收，未先确认产品侧成员查询入口并核对成员现状；或把授权成功当作引擎绑定、调度或资源组绑定完成。
