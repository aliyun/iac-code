# 开通与维护云SSO 用户

本页对应 `ALIYUN::CloudSSO::User`，字段完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-user)。

## 何时采用

- 为企业成员开通可登录阿里云的云SSO 身份、维护姓名与邮箱等身份信息，或控制其能否登录阿里云：在已存在的云SSO 目录内创建用户。
- 用户已由控制台或企业身份系统维护：复用既有用户，不要在模板中重复声明同名或同邮箱用户；离线依据只覆盖创建型资源，读取已有用户的方式需查 ROS `GetResourceType` 元数据与官方资源目录。
- 需要交付即不可登录的账号（如预置待启用、离任保留）：同栈创建并显式把 `Status` 置为 `Disabled`，而不是创建后再手工停用。

## 依赖与字段约束

- 已存在的云SSO 目录：`DirectoryId` 必填，资源不创建目录；目录前提与来源选择见[规划目录与身份来源及条件部署](knowledge://clouds/aliyun/products/cloudsso/plan-directory-and-conditional-deployment.md)。
- 命名先定稿：`UserName` 必填，目录内唯一，创建后不可更改；官方资源定义给出 `AllowedPattern` 为 `^[a-zA-Z0-9@._-]{1,64}$`（字母、数字及 `@` `.` `_` `-`，1–64 字符）。不要计划通过更新模板改名；后续调整展示名称用 `DisplayName`。与组名规则的对照见[创建与复用云SSO 用户组](knowledge://clouds/aliyun/products/cloudsso/group-management.md)。
- 邮箱查重：`Email` 可选，目录内必须唯一，最长 128 字符（`Length.Max: 128`）；填写后就成了去重键，不能多个用户共用，批量创建前先排查邮箱重复。
- 展示信息按需填写：`DisplayName` 最长 256 字符、`FirstName` / `LastName` 各最长 64 字符、`Description` 最长 1024 字符，均为可选 string，仅在业务需要时写入并满足长度上限。
- 登录开关：`Status` 可选，官方资源定义给出 `AllowedValues` 为 `Enabled`、`Disabled`：`Enabled` 允许登录，为服务默认值；`Disabled` 禁用登录。未写该属性不等于禁用；需要明确表达登录状态时，即使取值等于默认 `Enabled` 也显式写入。
- 资源属性为平铺字段，无嵌套配置对象；资源标识输出为 `UserId`，通过 `Fn::GetAtt` 从已声明的用户资源获取。

最短局部片段（`<...>` 为占位符，仅示意「交付即禁用」的写法，非完整模板）：

```json
"Properties": {
  "DirectoryId": {"Ref": "<DirectoryIdParameter>"},
  "UserName": {"Ref": "<UserNameParameter>"},
  "Status": "Disabled"
}
```

## 操作决策

- 需要换名时按「新建用户 + 处理旧用户」设计，而不是更新 `UserName`：是否触发替换、旧用户的成员关系与权限如何迁移，需结合官方资源定义与目录现状确认，这些能力不在已核实资源范围内。
- 摘录未覆盖的字段与条件必填项不在正文推断，先查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cloudsso-user)再落配置。

## 易错边界

- 目录内重名或重邮箱：控制台、身份系统同步或其他栈已创建的对象都会造成冲突；创建或更新失败时，优先排查同一目录内 `UserName` 或 `Email` 是否重复，再调整其他属性。唯一性作用域是目录，跨目录同名不冲突，辨析见[规划目录与身份来源及条件部署](knowledge://clouds/aliyun/products/cloudsso/plan-directory-and-conditional-deployment.md)。
- 按环境条件创建或跳过用户时，资源与输出须挂同一条件，否则跳过分支会引用未创建的资源，见[规划目录与身份来源及条件部署](knowledge://clouds/aliyun/products/cloudsso/plan-directory-and-conditional-deployment.md)。
