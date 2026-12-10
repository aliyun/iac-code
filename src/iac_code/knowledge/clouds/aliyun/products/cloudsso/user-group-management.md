# 管理云SSO用户与用户组

返回[云SSO产品入口](knowledge://clouds/aliyun/products/cloudsso/cloudsso.md)。本专题说明用 `ALIYUN::CloudSSO::Group` 与 `ALIYUN::CloudSSO::User` 维护用户组与用户时的目录依赖、字段约束、更新边界、条件创建与输出；完整字段定义以[Group资源schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-group)与[User资源schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-user)为准。

## 何时采用

- `ALIYUN::CloudSSO::User` 用于在目录内创建访问阿里云的登录主体；`ALIYUN::CloudSSO::Group` 用于创建组织用户与授权的集合对象。
- 目录用户可手动维护，也可通过SCIM从企业身份管理系统同步。采用ROS模板前先确认身份来源策略；SCIM作为权威来源时，避免模板重复创建同名用户或同邮箱用户。
- 两类资源只创建对象本身：不会把用户加入组，也不会配置单点登录、访问配置或多账号授权。用户组成员绑定不在本文已核实范围内，使用前查询官方ROS资源 schema。

## 目录依赖

- 两个资源都必填 `Properties.DirectoryId`。目录已存在时引用调用方提供的目录 ID参数；目录由同栈 `ALIYUN::CloudSSO::Directory` 创建时引用其 `DirectoryId` 输出。同一目录内的用户与用户组应使用同一个目录 ID来源。
- `Group` 与 `User` 的 `Properties` 互不引用，彼此没有属性级依赖，可在同一模板并列声明；可验证的共同依赖是同一个目录。
- 两类资源的属性均为 `Properties` 顶层平铺字段，无嵌套配置对象或列表项；发现需要嵌套结构时先核对官方 schema，不要自行构造层级。

## 会影响设计与排错的字段

- **用户名**：`UserName` 必填，目录内唯一，允许数字、英文字母与 `@`、`.`、`_`、`-`，长度1–64字符（`^[a-zA-Z0-9@._-]{1,64}$`）。该属性不允许更新；需要改名时按新建用户并重新维护授权设计，不要尝试通过更新原属性完成改名。
- **组名**：`GroupName` 必填，允许英文字母、数字与 `_`、`-`、`.`，长度1–128字符（`^[a-zA-Z0-9._-]{1,128}$`），允许更新。官方Group schema未标注组名唯一性范围；涉及重复组名的判断以官方资源定义为准。
- **目录归属**：两类资源的 `DirectoryId` 均必填且不允许更新。迁移到其他目录不是简单更新属性，应按产品能力重建资源并重新规划授权。
- **邮箱与登录状态**：`Email` 可选，目录内必须唯一，最长128字符；`Status` 可选，取值为 `Enabled`（启用登录，服务默认值）或 `Disabled`（禁用登录）。用户明确要求控制状态时写入；未要求时省略，不应为了补齐字段主动添加。
- **描述与展示信息**：`Description` 最长1024字符；`DisplayName` 最长256字符；`FirstName` 与 `LastName` 各最长64字符。仅在用户要求或业务需要时填写。
- **命名规则不得混用**：组名、用户名与目录名的字符集、长度和唯一性范围互不相同；排错时先确认是否套用了另一类资源的规则。

## 输出与条件创建

- 输出资源标识使用官方schema明确的 `Fn::GetAtt`：`Group` 输出 `GroupId`，`User` 输出 `UserId`。不要为输出标识臆造属性名。
- 按条件创建用户或用户组时，依赖其输出的其他资源与Outputs应挂同一或等价成立的条件，避免条件不成立时输出引用未创建资源。
- 用户或用户组依赖条件创建的 `Directory` 时，必须与目录使用同一或等价成立条件；若另一分支仍需管理身份，应改用既有目录 ID参数并按业务要求声明互斥条件。
- 条件只决定资源与输出是否创建，不改变必填项、唯一性、字符集与长度约束。条件部署通用规则见[ROS模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 容易踩的坑

- 混淆可更新与不可更新属性：`GroupName` 允许更新，`UserName` 与 `DirectoryId` 不允许更新。
- 以为并列声明 `Group` 与 `User` 就完成成员关系；实际仍需成员绑定能力，其字段未在本文核实。
- 用户名或邮箱在同一目录内重复时，资源创建会在产品侧失败；生成模板前先确认目录内既有身份。
- 条件分支中引用按条件创建的目录时，身份资源或输出未挂相应条件，造成悬空引用。
- 把本文摘要当作完整字段清单；未覆盖字段、条件必填与版本差异应查询官方ROS资源 schema。

## 官方资料

- [ALIYUN::CloudSSO::Group资源schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-group)：必填项、命名与长度约束、更新边界与 `GroupId` 输出。
- [ALIYUN::CloudSSO::User资源schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-user)：必填项、唯一性与长度约束、更新边界、`Status` 取值与 `UserId` 输出。
- [什么是云SSO](https://help.aliyun.com/zh/cloudsso/product-overview/what-is-cloudsso)：手动维护与SCIM同步两种身份来源，以及用户登录与授权能力。
