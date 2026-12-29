# 创建 RAM 角色并配置授权

本专题面向已决定使用 `ALIYUN::RAM::Role` 的创建、授权与生命周期决策，说明何时采用、依赖什么以及容易踩什么坑。

## 何时采用

- 需要为云账号、云服务等可信实体提供一个可扮演的身份，并让模板管理角色生命周期时，创建 `ALIYUN::RAM::Role`。可信实体类型与信任策略语句结构以 [RAM 产品文档](https://help.aliyun.com/zh/ram/)和 [`ALIYUN::RAM::Role` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role#concept-48369-zh)为准。
- 只需要读取既有角色属性时，改用 [查询并复用已有 RAM 角色](knowledge://clouds/aliyun/products/ram/query-ram-role.md)。数据源不会创建或修改角色。
- 账号中已有同名角色且本次不需要重建时，优先查询既有角色；`IgnoreExisting` 为 `false` 时，ROS 会执行同名唯一性检查，同名角色已存在会报错。该属性默认值与取 `true` 时的完整行为未在官方摘录中展开，采用前核对 [官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role#concept-48369-zh)。

## 创建前提

- `RoleName` 必填，最长 64 字符，并受自定义约束 `ram.role.name` 校验；具体命名规则以 [官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role#concept-48369-zh)为准。
- `AssumeRolePolicyDocument` 必填且为 map 类型的 JSON 对象，声明允许扮演该角色的一个或多个可信实体。它可以直接内联，也可以由调用方作为 `Json` 参数传入。常见最小片段如下，占位符由实际模板命名替换：

```json
{
  "RoleName": {"Ref": "<角色名参数>"},
  "AssumeRolePolicyDocument": {"Ref": "<信任策略参数>"}
}
```

- 信任策略只回答“谁能扮演角色”，不授予资源操作权限；不要把它写成字符串，也不要用权限策略替代。
- `Description` 可选，最长 1024 字符；仅在备注会影响治理、审计或角色识别时写入（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role#concept-48369-zh)）。

## 授权与运行决策

- `Policies` 与 `PolicyAttachments` 决定“角色能做什么”。`Policies` 是 list，适合描述允许对哪些资源执行哪些操作；`PolicyAttachments` 是 map，用于按名称附加系统策略与自定义策略。二者类型和用途不同，不能互相替代；嵌套结构以 [官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role#concept-48369-zh)为准。
- `MaxSessionDuration` 可选，取值 3600–43200 秒，官方默认 3600 秒；仅在临时凭证有效期需要不同于默认值时写入，不要为所有角色主动添加（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role#concept-48369-zh)）。
- `Tags` 创建时最多 20 项，每项包含 `Key` 与 `Value`，其中 `Key` 必填；标签用于成本、归属或治理分组，不应替代角色唯一性判断（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role#concept-48369-zh)）。
- `DeletionForce` 可选，默认 `false`，控制删除角色时是否强制解绑已附加策略；只有明确接受删除时连带解绑策略的后果才启用，完整删除行为以官方定义为准（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role#concept-48369-zh)）。

### 核对内联策略的授权动作

- 写 `Policies` 时，逐个查目标 API 文档的授权信息，按表填写 `Action` 和 `Resource`。调用产品代码不一定等于 RAM 动作前缀。调用方查询成功也不能证明实例角色已获授权。
- 例如 ECS 通过实例 RAM 角色发送短信，调用短信 API 用产品代码 `Dysmsapi`。仅发送时只授予 `dysms:SendSms`，还要查询发送详情才加 `dysms:QuerySendDetails`。这两项的 `Resource` 均为 `*`。
- 无需给发送角色附加签名或模板管理权限。其他接口分别核对权限表，不要整批替换前缀或放宽为全部动作。

参考 [发送短信](https://help.aliyun.com/zh/sms/developer-reference/api-dysmsapi-2017-05-25-sendsms)、[查询发送详情](https://help.aliyun.com/zh/sms/developer-reference/api-dysmsapi-2017-05-25-querysenddetails)。

### 按名称附加已有权限策略

- RAM 角色附加已有策略时，按类型和精确名称调用 `GetPolicy`。`PolicyAttachments.System` 填系统策略名列表，`PolicyAttachments.Custom` 填自定义策略名列表，后者需在每个目标账号核实。
- 用 `PolicyType` 和 `PolicyName` 逐一查证互相冲突的策略名称，对照默认版本的授权内容。不要按命名习惯增删前缀。
- 模板结构校验无法证明策略存在。批量部署前核对模板默认值、提交参数和成员账号覆盖值。默认值有误也要修正，避免省略参数时再次引用无效名称。
- `EntityNotExist.Policy` 表示该类型和名称的策略在查询范围内不存在。无权查询时存在性仍未知，需授权方核实。未确认前暂停相关部署，不静默换用权限更大的策略。

参考 [GetPolicy 查询权限策略](https://help.aliyun.com/zh/ram/developer-reference/api-ram-2015-05-01-getpolicy)。

### 给已有 ECS 实例绑定角色

- 给已有 ECS 绑定实例角色时，无论新建还是复用，建议将操作者所需的权限分成两条语句。第一条 `ecs:AttachInstanceRamRole` 的 `Resource` 数组必须同时列出目标实例 ARN 和目标角色 ARN，漏掉任一项都不完整。第二条 `ram:PassRole` 的 `Resource` 只填同一个目标角色 ARN，不能用 `*`。按此写法核对，角色 ARN 应出现两次，实例 ARN 只出现一次。
- 分清三方权限。绑定权限和传递权限给操作者。实例角色的信任策略允许 `ecs.aliyuncs.com` 扮演，业务权限只覆盖应用所需的动作和资源，例如读取指定 OSS 对象只授予该对象的 `oss:GetObject`。
- 只查询绑定关系用 `ecs:DescribeInstanceRamRole`，无需绑定或传递角色。排查拒绝时核对失败的 API，创建角色失败不能说明绑定权限不足。

参考 [ECS 绑定角色的资源范围与依赖](https://help.aliyun.com/zh/ecs/developer-reference/api-ecs-2014-05-26-ram/)和[授予实例 RAM 角色](https://help.aliyun.com/zh/ecs/user-guide/attach-an-instance-ram-role-to-an-ecs-instance)。

## 易错边界

- 只给角色名、不给信任策略：创建资源的两个必填属性缺一不可。
- 把 `AssumeRolePolicyDocument` 写成字符串，或把控制台/API 参数直接臆造为 ROS 嵌套属性。
- 角色名超过 64 字符或不符合 `ram.role.name`，导致创建前校验失败。
- 同名角色已存在仍创建，且 `IgnoreExisting` 为 `false`；应改为查询或先核对存在性。
- 混淆“谁能扮演”和“能访问什么”，导致只配置信任策略却误以为已完成授权。
- 直接 `Ref` 角色资源时的返回值未在已核对摘要中给出；需要输出时优先使用官方输出属性 `Arn`、`RoleId`、`RoleName`。

## 官方资料

- [`ALIYUN::RAM::Role` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role#concept-48369-zh)
- [访问控制 RAM 产品文档](https://help.aliyun.com/zh/ram/)
- [`DATASOURCE::RAM::Role` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-ram-role)
