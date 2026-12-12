# DMS 用户录入

[返回数据管理 DMS 主入口](knowledge://clouds/aliyun/products/dms/dms.md)

## 何时采用

使用 `ALIYUN::DMS::User` 把本企业新用户录入 DMS（字段、更新能力与输出以 [官方 User 页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dms-user#concept-1957117) 为准）。适用前提是已经存在阿里云 UID：该资源把既有 UID 登记为 DMS 用户，并可配置状态、角色、用户名与联系电话；官方属性清单未提供创建阿里云账号或设置登录密码的属性。

如果目标只是查询数据库元数据或注册/录入数据库实例，不要使用 User；分别采用 [DMS 数据库查询](knowledge://clouds/aliyun/products/dms/query-database.md)，或按版本选择 [DMS 数据库实例注册](knowledge://clouds/aliyun/products/dms/register-instance.md)、[DMS 新版数据库实例录入](knowledge://clouds/aliyun/products/dms/register-instance2.md)。

建模顺序：先确认调用方已提供既有阿里云 UID；再按企业管理要求选择 `Status` 与 `RoleNames`；最后按需引用 `UserId`、`RoleIds`、`ParentUid` 等输出。

## 字段与更新决策

- 唯一必填属性：`Uid`，类型为 String，填写被录入用户的阿里云 UID。`Uid` 不允许更新；若业务可能更换用户身份，不能把它当作可在原资源上随意修改的配置。
- 可选但不可更新：`Tid`，类型为 String，表示租户 ID。官方页未给出取值或查询方式；需要租户上下文时先核对 DMS 控制台或官方文档，不要用 `DbaUid`、数据库实例 ID 或用户 ID 替代。
- 可选且可更新：`Status`、`RoleNames`、`UserName`、`Mobile`。适合用于后续调整用户激活状态、角色、显示名与联系方式。
- `Status` 为 String，取值：`NORMAL`（激活）、`DISABLE`（禁用）。
- `RoleNames` 为 List，取值：`USER`（普通用户）、`DBA`、`ADMIN`（管理员）、`SECURITY_ADMIN`（安全管理员），可设置多个用户角色。多角色以列表传入，不要拼接成单个字符串；常见列表结构示例为 `"RoleNames": ["USER", "DBA"]`，取值以官方定义为准。
- `UserName` 与 `Mobile` 均为可选 String；官方页未给出格式、唯一性或必填条件，未核实前不要添加额外校验规则。
- 官方页未说明各角色的权限边界，也未说明省略 `Status` 或 `RoleNames` 时的默认值；授权与默认状态决策需结合 DMS 权限文档或企业管理要求，不要凭角色名或字段缺失推断。

官方 User 页未声明与 `ALIYUN::DMS::Instance`、`ALIYUN::DMS::Instance2` 或 `DATASOURCE::DMS::Database` 的依赖字段或依赖要求。用户录入可与数据库注册/录入同栈或分栈；若需求指定依赖，按该约束建模，不要默认强制耦合。

## 输出引用

`Fn::GetAtt` 可引用的输出：

- `Uid`：阿里云 UID，通常用于回显输入身份。
- `UserName`：用户名。
- `RoleNames`：用户角色。
- `UserId`：用户 ID。
- `RoleIds`：用户角色 ID。
- `Mobile`：电话。
- `ParentUid`：主账号阿里云 UID。

引用用户 ID 使用：`{"Fn::GetAtt": ["<用户逻辑ID>", "UserId"]}`。需要角色 ID 或主账号 UID 时分别引用 `RoleIds`、`ParentUid`。其中 `Uid`、`UserName`、`RoleNames`、`Mobile` 既是输入属性也有同名输出：写入值放在 `Properties`，引用值使用 `Fn::GetAtt`。`UserId`、`RoleIds`、`ParentUid` 只出现在官方输出清单中，不是本资源输入属性，不能写成 `Properties` 字段。

## 易错边界

- 不要混淆 `Uid` 与 `UserId`：`Uid` 是必填输入的阿里云 UID；`UserId` 是录入后可引用的 DMS 用户 ID。
- 不要把用户的 `Uid` 与实例注册的 `DbaUid` 混用：前者是被录入用户的阿里云 UID（String），后者是实例 DBA 的阿里云 UID（integer），用途和类型都不同。
- `RoleNames` 是输入属性，`RoleIds` 是输出属性；设置角色用 `RoleNames`，引用角色 ID 用 `RoleIds`。
- `Uid` 与 `Tid` 不允许更新。更新栈时改变这两个字段不能按普通可更新属性处理；如需更换身份或租户，先核对 ROS 更新语义与服务行为，不要假设原地修改成功。
- 官方页未说明重复录入同一 UID 的行为。复用已存在用户或修复重复录入前，先用 DMS 控制台或官方接口确认实际用户状态，不要假设重复创建会自动更新。
- 状态与角色枚举要逐字区分大小写；不要把 `NORMAL`、`DISABLE`、`USER`、`DBA`、`ADMIN`、`SECURITY_ADMIN` 改写成小写或同义词。
- `Tid` 的类型按资源分别核对：User 为 String，`ALIYUN::DMS::Instance` 与 `DATASOURCE::DMS::Database` 的 `Tid` 为 integer，不要跨资源迁移类型。
- 本页只覆盖 ROS 资源建模与字段选择，不代表已验证账号权限、租户归属或云端用户存在状态。

## 官方资料

- `ALIYUN::DMS::User`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dms-user#concept-1957117
- 数据管理 DMS：https://help.aliyun.com/zh/dms/
- 返回主入口：knowledge://clouds/aliyun/products/dms/dms.md
