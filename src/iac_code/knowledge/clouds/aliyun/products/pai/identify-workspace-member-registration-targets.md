# 判别 PAI 工作空间成员登记对象

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

新建 PAI 工作空间后准备登记成员、复用既有工作空间补充协作者，或定稿成员角色列表前，先用本页判别谁需要登记。本页只处理登记对象的条件判别，区分工作空间创建者与受邀协作的 RAM 用户；确定登记对象后，字段约束、输入绑定与输出集合见[排查 PAI 工作空间成员看不到 DSW 开发机](knowledge://clouds/aliyun/products/pai/troubleshoot-member-dsw-visibility.md)，既有关系改由栈维护的判别见[迁移已有 PAI 工作空间成员到资源栈](knowledge://clouds/aliyun/products/pai/migrate-existing-workspace-member-to-stack.md)。

## 官方已核实事实

- [ALIYUN::PAI::Member 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-member)说明该类型用于添加用户到工作空间；登记输入为 `Roles`、`UserId`、`WorkspaceId`，其中仅 `Roles` 允许更新。完整约束与输出集合见成员排查页。
- [创建及管理工作空间](https://help.aliyun.com/zh/pai/create-and-manage-workspaces)说明：多个 RAM 账号在同一工作空间协作时需要添加成员并配置角色权限；每个成员至少拥有一个角色；创建工作空间的阿里云账号或 RAM 用户自动成为负责人，负责人角色不能删除。
- [ALIYUN::PAI::Workspace 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-workspace)的创建输入只有 `Description`、`DisplayName`、`WorkspaceName`、`EnvTypes`，没有成员或用户输入；`Fn::GetAtt` 另返回 `Creator`（创建者的用户 ID）、`Owner`（工作区所有者 ID）、`Users`（用户列表）与 `AdminNames`（管理员账户名称列表）。
- 成员名单核对入口：工作空间控制台的成员管理，或 [ListMembers](https://help.aliyun.com/zh/pai/developer-reference/api-aiworkspace-2021-02-04-listmembers/)（以 `WorkspaceId` 为路径参数返回成员列表）。

## 两类对象的判别

判别基准是实际创建目标工作空间的账号身份，不是账号显示名称、邮箱，也不按模板编写者或部署执行者推断：

- **工作空间创建者**：创建者可以是阿里云账号或 RAM 用户，其负责人身份由创建工作空间自动产生，不是由 `ALIYUN::PAI::Member` 登记产生。不要为取得或同步负责人身份再为创建者新建成员登记，也不要在定稿 `Roles` 时把移除负责人角色当作目标——官方说明该角色不能删除。对已是负责人的创建者再建成员登记会发生什么（合并、报错、覆盖或重复关系）官方未说明，保持未知，不要推断。若确需把该既有关系改由资源栈维护，先按[迁移已有 PAI 工作空间成员到资源栈](knowledge://clouds/aliyun/products/pai/migrate-existing-workspace-member-to-stack.md)判别所有权与接管路径。
- **受邀协作的 RAM 用户**：受邀不等于已登记，不是天然成员。先按官方成员入口核对目标 `WorkspaceId` 的名单，确认该 `UserId` 是否已存在：未登记时才用 `ALIYUN::PAI::Member` 登记并提交业务预期的完整 `Roles` 列表；已存在时改按迁移专题判别所有权与角色基线，不要盲目重复登记。

## 成员名单核对方式

- 用工作空间控制台的成员管理或 `ListMembers` 查询目标 `WorkspaceId`，分页时逐页取全，返回字段与完整定义以该 API 页为准。
- 用 `UserId` 定位成员，不用显示名称、用户名或邮箱推断身份；目标用户、工作空间与角色都确认后再登记或变更。
- 同栈创建的工作空间可用 `Fn::GetAtt` 读 `ALIYUN::PAI::Workspace` 的 `Creator` 与 `Owner` 输出，识别创建者与工作区所有者对象，并与待登记 `UserId` 核对是否同一用户；官方摘录未说明 `Users` 输出如何呈现创建者与负责人，是否已在成员名单中仍以官方成员入口核对为准。

## 登记后的边界

- 成员登记成功不等于 DSW 可见或授权：登记后仍看不到开发机，按[排查 PAI 工作空间成员看不到 DSW 开发机](knowledge://clouds/aliyun/products/pai/troubleshoot-member-dsw-visibility.md)分层排查；`Accessibility` 只控制工作空间内可见范围，不改变角色或授权。
- `Roles` 的官方长度约束为 0–7，不表达权限含义；角色与具体权限的映射保持未知，不要从登记成功推断授权结果。
- `UserId` 与 `WorkspaceId` 创建后不可更新：登记前确认账号与目标工作空间；发现对象不符时不能靠原地改字段纠错。
- 重复添加行为、`Roles` 更新语义与删栈后果保持未知，见迁移专题“保持未知的服务行为”。

## 容易踩的坑

- 把创建者当成待加入成员并新建 `ALIYUN::PAI::Member`：负责人身份来自创建工作空间；再建登记的结果未知，不能当作身份补齐手段。
- 把受邀用户当成天然成员：受邀协作不等于已在成员名单中；未核对就登记无法确认是否与既有关系重复，未登记就认为其可见或已授权也不成立。
- 定稿角色时移除负责人角色：官方说明该角色不能删除，不要把它列入可清理项。
- 只提交新增角色当作完整列表：未写入角色的保留语义未知，按预期完整角色列表定稿后再变更。
- 试图通过 `ALIYUN::PAI::Workspace` 的属性直接登记成员：该资源创建输入没有成员或用户字段，成员关系用 `ALIYUN::PAI::Member` 表达。
