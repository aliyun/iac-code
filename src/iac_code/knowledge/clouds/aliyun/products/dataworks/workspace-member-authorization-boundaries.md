# DataWorks 工作空间成员授权能力边界

返回[大数据开发治理平台 DataWorks 产品入口](knowledge://clouds/aliyun/products/dataworks/dataworks.md)。本页承接[配置 DataWorks 工作空间成员授权](knowledge://clouds/aliyun/products/dataworks/workspace-member-authorization.md)，仅在身份边界、产品侧查询、更新/删除语义或验收入口未定时按需读取；定稿字段与判断顺序见成员授权页。

## 官方依据

- [CreateProjectMember](https://help.aliyun.com/en/dataworks/developer-reference/api-dataworks-public-2024-05-18-createprojectmember)要求 `ProjectId`、`UserId`、`RoleCodes` 全部必填：`ProjectId` 为已存在工作空间 ID，`UserId` 必须是已存在租户成员的 DataWorks 账号 ID，`RoleCodes` 为 1–10 项且取自 `ListProjectRoles` 返回的角色编码；该 API 需 DataWorks 基础版或更高版本。
- 用 ROS [GetResourceType](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype) 查询 `ALIYUN::DataWorks::ProjectMember`。`Properties.RoleCodes` 说明创建与更新时的授权规则，`Properties.UserId` 说明删除范围。可用输出为 `ProjectId`、`RoleCodes`、`UserId`。
- [什么是 DataWorks](https://help.aliyun.com/zh/dataworks/user-guide/what-is-dataworks)确认平台具备权限管控等数据安全能力；[工作空间概述](https://help.aliyun.com/zh/dataworks/user-guide/workspace-management)将工作空间作为任务开发和成员权限管理的基本单元。
- 官方[创建工作空间](https://help.aliyun.com/zh/dataworks/user-guide/create-a-workspace)的后续步骤说明：创建空间（含简单/标准模式）不自动为开发或运维人员配置成员权限，创建后需另行绑定计算资源、添加空间成员，再进入开发与调度配置。既有空间迁入或新建替代也不自动迁移成员权限，见[迁移既有 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)。
- 官方[如何添加工作空间成员和角色](https://help.aliyun.com/zh/dataworks/user-guide/add-workspace-members-and-assign-roles-to-them)说明：成员是主账号下的 RAM 用户，DataWorks 不创建或存储用户身份；添加成员须由拥有该工作空间空间管理员角色的操作者执行，主账号默认拥有其创建工作空间的空间管理员角色；控制台入口为 DataWorks 管理中心目标工作空间的“空间成员与角色”页签。
- [ListProjectRoles](https://help.aliyun.com/zh/dataworks/developer-reference/api-dataworks-public-2024-05-18-listprojectroles)响应 `ProjectRoles[].Code` 为角色编码；`role_project_guest` 与默认系统角色 `ProjectId=-1` 是官方示例，不是完整枚举。
- [ListProjectMembers](https://help.aliyun.com/zh/dataworks/developer-reference/api-dataworks-public-2024-05-18-listprojectmembers)分页查询工作空间成员的 `UserId`、`Status` 与 `Roles[].Code`，需 DataWorks 基础版及以上；[GetProjectMember](https://help.aliyun.com/zh/dataworks/developer-reference/api-dataworks-public-2024-05-18-getprojectmember)用 `ProjectId` 与 `UserId` 查询单个成员详情。二者均可作为产品侧成员现状与验收入口。

## 身份、空间与权限边界

- 本资源只管理工作空间角色，不创建空间、RAM 用户或租户身份。成员身份须先在账号与租户侧存在；`UserId` 可在管理中心“租户成员与角色”页面取得，不虚构。
- `ProjectId` 指向已存在或同栈新建的工作空间。创建 `Project` 不自动配置普通成员权限；控制台创建会设置空间管理员，但不替代开发或运维成员的显式授权。除 `Tags` 外 Project 属性不可栈更新，且可写属性不含成员或管理员字段；要加人不改空间属性，走本资源或产品侧成员管理。
- 成员授权与 `ResourceGroupRelation` 相互独立：绑定资源组不授予成员权限，成员授权不绑定资源组，也不创建空间或资源组，见[工作空间与资源组关联](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)。
- DataWorks 角色权限会映射到底层计算引擎权限（如开发角色对应已绑定 MaxCompute 项目的相应读写权限），但这是对已绑定引擎的权限映射，不等于计算引擎、数据源、调度资源组或任务已配置；`EnvTypes` 等空间输出也不是授权、引擎或调度完成的验收依据。

## 查询、更新与验收

- 产品侧验收入口三选一：DataWorks 管理中心该工作空间的“空间成员与角色”页签、[GetProjectMember](https://help.aliyun.com/zh/dataworks/developer-reference/api-dataworks-public-2024-05-18-getprojectmember)或[ListProjectMembers](https://help.aliyun.com/zh/dataworks/developer-reference/api-dataworks-public-2024-05-18-listprojectmembers)。操作者须拥有空间管理员角色；选定一个入口一次核对成员与角色，结果不明或报错再分流。
- 核对现有授权，区分本栈与外部授予的角色。更新 `RoleCodes` 时补授声明中缺失的角色，撤销从原声明移除的角色，保留外部另授的角色。仅改变顺序不影响权限。显式传 `[]` 可撤销本栈此前声明的全部角色，同时保留成员关系。
- 成员声明不是导入或接管入口。成员已存在、归属外部或归属不明时，先查产品侧现状；确需栈管理时再核对[官方资源摘要](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-listresourcetypes)与[支持偏差检测和资源导入的资源类型](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import)，未核实不承诺接管。

## 删除与保护边界

- 产品侧成员管理可在“空间成员”列表调整或移除成员，但项目所有者（通常为创建该工作空间的阿里云主账号）不支持移除；产品 API [DeleteProjectMember](https://help.aliyun.com/zh/dataworks/developer-reference/api-dataworks-public-2024-05-18-deleteprojectmember)会移除工作空间成员及其角色。
- **ROS 实际删除成员资源时，会移除该工作空间的成员关系和该成员的全部空间角色，包括外部另授的角色。** 移除声明或删栈前，先核对[资源删除策略](https://help.aliyun.com/zh/ros/user-guide/resources)与[移除资源的行为](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)，审阅更改集，确认资源会保留还是删除。

## 常见误判

- 把 `RoleCodes` 当作 `RoleCode` 或 String，或把官方示例角色当完整白名单。
- 把成员授权误当空间、RAM 用户或租户身份创建，或把 Project 创建误当普通成员授权。
- 未核实接管/导入就纳管外部成员；或只凭栈输出、事件成功、`Ref` 回显验收权限。
- 把授权成功误当引擎绑定、数据源、调度资源组或任务配置完成。
- 仅需撤销本栈授权时，误删成员资源，连带移除外部角色。
