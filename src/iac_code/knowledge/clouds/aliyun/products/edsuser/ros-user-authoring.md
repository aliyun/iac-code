# `ALIYUN::EdsUser::User` 模板编写与输出

返回[无影云电脑便捷账号用户管理（EdsUser）产品入口](knowledge://clouds/aliyun/products/edsuser/edsuser.md)

## 何时使用与前置判断

在 ROS 模板中需要创建一个无影便捷账号终端用户时，声明 `ALIYUN::EdsUser::User`。本页聚焦字段结构、用户名与联系方式、输出引用和条件创建；产品路线、组织归属和激活策略见[便捷账号开通与账号策略](knowledge://clouds/aliyun/products/edsuser/user-account-operations.md)。`EndUserId` 是 schema 必填属性，产品开通还需要可接收通知的联系方式。

## 字段结构与用户名

`EndUserId`、`Email`、`Phone`、`OrgId`、`OwnerType`、`Password`、`PasswordExpireDays`、`AutoLockTime`、`IsLocalAdmin`、`RealNickName`、`BusinessChannel`、`Remark` 均为 `Properties` 下的一级属性；完整字段类型、必填性和版本差异以[中文资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user)与[英文资源定义](https://help.aliyun.com/en/ros/developer-reference/aliyun-edsuser-user)为准。不要因某一语言页面未列出某字段就判定字段不存在；落地前以目标环境 schema 或 `GetResourceType` 复核。

- `EndUserId` 必填：3~24 个字符，仅允许小写字母、数字和下划线（`_`）。大写字母、短划线或其他字符不符合 ROS schema。
- 控制台用户名规则（3~25 个字符、必须以小写字母或数字开头、可含短划线、不能仅含数字、不能用操作系统预留账号名）与 ROS schema 不同。面向 ROS 模板按 `EndUserId` 的 3~24 位小写字母/数字/下划线校验，不要互相搬用。
- 通过 `Ref` 传入用户名时，确认目标参数已声明为 `String`，并按上述规则校验实际取值。

## 联系方式与取值传递

`Email` / `Phone` 至少传入一个，用于接收云电脑分配信息、登录信息、初始密码或重置密码等通知，开通要求见[便捷账号创建指南](https://help.aliyun.com/zh/wuying-workspace/user-guide/create-a-convenience-user)；激活通知路径见[便捷账号开通与账号策略](knowledge://clouds/aliyun/products/edsuser/user-account-operations.md)。国际站不支持 `Phone`，面向国际站的模板优先提供可接收邮件的 `Email`。

用户名、邮箱等环境值适合用 `String` 参数传入，避免把业务标识或敏感值固定在模板中。局部片段示例（逻辑 ID 与参数名仅为常见示例）：

```json
"Properties": {
  "EndUserId": { "Ref": "DesktopUserEndUserId" },
  "Email": { "Ref": "DesktopUserEmail" }
}
```

`Description`、`AssociationProperty` 等是参数的可选说明性或关联元数据，不改变资源行为，按业务需要取舍。用户名格式、`Email`/`Phone` 二选一等产品约束由属性取值与校验承载；参数说明文字不能替代属性校验。

参数的“必填”语义由不设置 `Default` 表达，不是靠 `Required` 键。按[官方 Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)：创建资源栈时未传入参数值且未定义 `Default`，ROS 会直接报错，这就是必填语义的来源；`Required` 虽是 ROS 参数的可选属性，但只影响控制台表单是否把参数显示为必填，不参与参数验证。需要无默认值的必填参数时，写成仅含 `Type`（及其他确有需要字段）、不带 `Default` 的参数即可；`Required: true` 不能替代该语义，也不是参数校验的必需项。

## 输出与条件创建

官方确认的输出属性只有 `EndUserId`，可按以下局部片段引用：

```json
"Value": { "Fn::GetAtt": ["DesktopUser", "EndUserId"] }
```

不要把 `Email`、`Phone`、`OrgId` 等输入属性推断为输出属性；需要其他输出时先查询官方 schema。`Fn::GetAtt` 的目标必须是已声明资源，参数和伪参数不能作为被取属性的目标。参数命名不影响输出表达式：无论输入参数如何命名，`Fn::GetAtt` 的目标仍是已声明的资源逻辑 ID，属性仍是官方确认的 `EndUserId`；不要用输入参数的 `Ref` 替代资源返回值，也不要把参数名当作输出属性名。

输入属性 `EndUserId` 与唯一输出属性同名，官方确认的返回值只有 `Fn::GetAtt` 的 `EndUserId`。该资源是创建型资源，不是既有账号的只读查询入口；需要只读查询既有便捷账号时，先查官方 ROS 资源目录确认对应数据源类型及其各自支持的返回属性，不要按本资源的输出推断查询资源的返回值。

按环境条件控制用户创建时，资源可以挂接 ROS `Condition`。若输出取自该资源，输出也应挂接同一条件，避免条件不满足时引用未创建的资源。条件表达式和开关取值按业务要求核对；环境取值属于模板需求，不是 `ALIYUN::EdsUser::User` 的产品级枚举或全局限制。

## 校验要点

- `Type` 为 `ALIYUN::EdsUser::User`，上述字段位于 `Properties` 下，不混入资源级字段或参数定义。
- `EndUserId` 满足 3~24 个字符且仅包含小写字母、数字、下划线；通过 `Ref` 取值时确认目标参数已声明为 `String`。
- `Email` / `Phone` 至少传入一个；国际站方案不依赖 `Phone`。
- `Fn::GetAtt` 仅使用已确认的 `EndUserId` 输出，引用目标必须是已声明资源。
- 参数必填性用“无 `Default`”表达；`Required` 只影响控制台表单显示，不参与校验。逐资源核对 `Ref` 绑定与下游引用，确认没有把其他资源的输入参数误接到本资源属性。
- 资源与取自该资源的输出使用同一 `Condition`。
- 离线校验只能证明模板结构、类型和引用关系正确，不代表云电脑分配、权限或运行状态已经验证。

## 来源优先级与冲突处理

1. 模板字段、类型、必填性、枚举、范围与输出：以 ROS 资源定义或 `GetResourceType` 为准。参数级语法（`Default`、`Required`、`NoEcho` 等）查[官方 Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)，不在资源定义页找。
2. 激活流程、通知去向、组织前提等业务行为：以无影产品指南为准。
3. 两类来源对同一规则给出不同范围时（例如用户名长度、密码有效期范围），模板取值按 schema、业务流程按产品指南，不要互相搬用；落地前用目标环境 schema 复核。
4. 官方页面抓取失败（如域名解析临时失败）或 API 元数据查询返回“临时不可用”，只说明本次资料获取失败，不能据此判定 `ALIYUN::EdsUser::User`、某个属性或对应 API 不存在。改按另一语言的资源定义、目标环境 schema 或 `GetResourceType` 复核同一事实。仍无法核实时按未知处理并给出查询入口，不要凭印象补字段约束。

## 官方来源

- [`ALIYUN::EdsUser::User` ROS 资源定义（中文）](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user)
- [`ALIYUN::EdsUser::User` ROS 资源定义（英文）](https://help.aliyun.com/en/ros/developer-reference/aliyun-edsuser-user)
- [ROS 模板 Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)（参数属性表、`Default` 与必填语义、`Required` 仅前端展示）
- [无影云电脑企业版产品指南](https://help.aliyun.com/zh/wuying-workspace/)
