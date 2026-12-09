# ALIYUN::EdsUser::User 模板编写与校验

返回[无影云电脑便捷账号用户管理（EdsUser）产品入口](knowledge://clouds/aliyun/products/edsuser/edsuser.md)

## 资源结构与依赖

`ALIYUN::EdsUser::User` 的 `EndUserId`、`Email`、`Phone`、`OrgId`、`OwnerType`、`Password`、`PasswordExpireDays`、`AutoLockTime`、`IsLocalAdmin`、`RealNickName`、`BusinessChannel`、`Remark` 均为 `Properties` 下的一级属性，schema 摘要未给出嵌套结构；资源必填性以官方定义为准，摘要未确认对其他 ROS 资源的强制依赖。字段细节见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user)。

官方语言页存在覆盖差异：中文页未列出 `PasswordExpireDays`、`AutoLockTime`、`IsLocalAdmin`、`RealNickName`、`BusinessChannel`，英文页与 GetResourceType 摘要包含它们。落地前以目标 ROS schema 或 GetResourceType 为准，不要因某一语言页未列出就判定属性不存在。

复用已有组织时，将已确认的 `OrgId` 作为参数或数据来源传入；同栈创建组织时，先确认官方组织资源及其输出，再把该输出接到 `OrgId`，不要把 API/SDK 参数名当作 ROS 类型名或资源层级。

## 取值传递与输出

调用方提供的用户名、邮箱等环境值适合用 `String` 参数传入，避免把业务标识或敏感值固定在模板中。局部片段示例：

```json
"Properties": {
  "EndUserId": { "Ref": "EndUserIdParameter" },
  "Email": { "Ref": "UserEmailParameter" }
}
```

官方确认的输出属性只有 `EndUserId`，可按以下局部片段引用：

```json
"Value": { "Fn::GetAtt": ["EdsUserResource", "EndUserId"] }
```

不要把 `Email`、`OrgId` 等输入属性推断为可输出属性；需要其他输出时先查询官方 schema。`Fn::GetAtt` 的目标必须是已声明资源，参数和伪参数不能作为被取属性的目标。

## 条件创建

按环境条件控制用户创建时，资源可以挂接 ROS `Condition`。若输出取自该资源，输出也应挂接同一条件，避免条件不满足时引用未创建的资源。局部片段示例：

```json
"CreateUser": { "Fn::Equals": [ { "Ref": "CreateUserSwitch" }, "true" ] }
```

条件表达式和开关取值按业务要求核对；条件创建不放宽本资源的字段约束。环境取值属于模板需求，不是 `ALIYUN::EdsUser::User` 的产品级枚举或全局限制。

## 校验要点

- `Type` 为 `ALIYUN::EdsUser::User`，上述字段位于 `Properties` 下，不混入资源级字段或参数定义。
- `EndUserId` 满足 3~24 个字符且仅包含小写字母、数字、下划线；通过 `Ref` 取值时确认目标参数已声明为 `String`。
- `Email` / `Phone` 至少传入一个；国际站方案不依赖 `Phone`。
- `PasswordExpireDays` 为字符串且在 30~365 内；`IsLocalAdmin` 为布尔值；`AutoLockTime` 严格匹配 `yyyy-MM-dd HH:mm:ss`；`OwnerType` 只能取 `Normal` 或 `CreateFromManager`。
- `Fn::GetAtt` 仅使用已确认的 `EndUserId` 输出；引用目标必须是已声明资源。
- 离线校验只能证明模板结构、类型和引用关系正确，不代表云端部署、权限或运行时状态已验证。

## 来源优先级与冲突处理

1. 模板字段、类型、必填、枚举、范围与输出：以 ROS 资源定义或 GetResourceType 为准。
2. 激活流程、通知去向、组织前提等业务行为：以产品指南为准。
3. 两类来源对同一规则给出不同范围时（例如用户名长度、密码有效期范围），模板层按 schema、业务流程按产品指南，不要互相搬用规则；落地前以目标环境 schema 复核。

## 官方来源

- `ALIYUN::EdsUser::User` ROS 资源定义（中文）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user
- `ALIYUN::EdsUser::User` ROS 资源定义（英文）：https://help.aliyun.com/en/ros/developer-reference/aliyun-edsuser-user
- 无影云电脑企业版产品指南：https://help.aliyun.com/zh/wuying-workspace/
