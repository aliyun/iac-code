# ALIYUN::EdsUser::User 模板编写与校验

返回[无影云电脑便捷账号用户管理（EdsUser）产品入口](knowledge://clouds/aliyun/products/edsuser/edsuser.md)

## 资源结构与依赖

`ALIYUN::EdsUser::User` 的 `EndUserId`、`Email`、`Phone`、`OrgId`、`OwnerType`、`Password`、`PasswordExpireDays`、`AutoLockTime`、`IsLocalAdmin`、`RealNickName`、`BusinessChannel`、`Remark` 均为 `Properties` 下的一级属性，schema 摘要未给出嵌套结构；资源必填性以官方定义为准，摘要未确认对其他 ROS 资源的强制依赖。字段细节见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user)。

字段覆盖以目标环境 schema 为准：官方中文资源定义与 GetResourceType 摘要均已列出 `PasswordExpireDays`、`AutoLockTime`、`IsLocalAdmin`、`RealNickName`、`BusinessChannel`，但部分摘录描述被截断。落地前以目标 ROS schema 或 GetResourceType 为准；不要因某一页面或摘录未列出就判定属性不存在，也不要据截断描述推断完整约束。

复用已有组织时，将已确认的 `OrgId` 作为参数或数据来源传入；同栈创建组织时，先确认官方组织资源及其输出，再把该输出接到 `OrgId`，不要把 API/SDK 参数名当作 ROS 类型名或资源层级。

## 参数声明与显式绑定

资源属性名不等于调用方参数名：属性名决定 `Properties` 下的键与取值约束，参数名决定 `Ref` 的目标，两者必须分别核对，不能互相替代。

- 调用方明确给定的名称是固定约束：调用方已指定资源逻辑 ID、参数名、输出名或条件名时，原样保留这些名称，`Ref`、`Fn::GetAtt` 与条件挂接全部指向这些既定名称；不要另行改名、虚构其他逻辑 ID，或按默认命名规则重新推导一套名称，否则参数声明、资源引用与输出引用会整体偏离调用方约定。调用方以「某名称对应本产品的 User 资源」这类句式描述目标资源时，主语给出的名称才是资源逻辑 ID，即使措辞间接也原样采用；宾语中的产品名（EdsUser）与类型短名（User）只说明资源类别，不是逻辑 ID 的替代来源。把类型短名误当逻辑 ID，会连带默认参数前缀、`Ref` 与 `Fn::GetAtt` 目标整体错位；也不要把主语名称误读为输出名或跨栈导出名，再据产品名另行推导一套逻辑 ID 与参数名。
- 显式绑定优先。调用方已明确指定某项输入由哪个参数交付时（例如上游用专用参数交付 `Email`），该属性必须直接 `Ref` 调用方指定的参数，即使参数名与属性名无关；不得再按默认命名为同一属性生成同义参数，否则会重复声明、取值来源分叉，或让模板引用一个未接线的冗余参数。
- 提到属性名不等于指定参数名。需求文字仅按属性原名要求“另传/补传”某属性时，只确定 `Properties` 下要填的键，既未给出参数名，也不构成显式绑定；该输入仍按未绑定处理，按默认命名补参，不要把属性原名直接声明为参数名，也不要因属性被单独提及就跳过默认命名。只有调用方明确给出交付取值的参数名时才是显式绑定。
- 仅对其余未显式绑定的输入，按调用方约定的默认命名补充参数（若约定为“资源逻辑 ID 拼接属性原名”，逻辑 ID 取调用方已指定的名称，且该规则只适用于这些未绑定输入），类型遵循资源定义：`EndUserId`、`Email`、`Phone`、`OwnerType`、`PasswordExpireDays` 等为 `String`，`IsLocalAdmin` 为 `Boolean`。这是模板编写约定，不是 `ALIYUN::EdsUser::User` 的产品级限制。
- 无论显式绑定还是默认命名，各参数取值都要逐项满足既有属性约束：`EndUserId` 为 3~24 位小写字母/数字/下划线；`Email` 与 `Phone` 至少一个；`OwnerType` 仅 `Normal` 或 `CreateFromManager`。调用方已绑定一种联系方式并满足“至少一个”时，不必为另一种联系方式补默认参数。调用方给定取值限制时用 `AllowedValues` 收敛参数。
- 必填输入靠“不设置 `Default`”表达：按[官方参数定义](https://help.aliyun.com/zh/ros/user-guide/parameters)，创建资源栈时未传值且模板无默认值，ROS 会报错，这就是必填语义。`Required` 是另一个可选字段，仅影响控制台前端的必填展示，不参与参数校验；不要用 `Required: true` 替代“无默认值”来表达必填，也不要为已无默认值的参数再补写 `Required`。
- 参数定义只写调用方要求的字段：调用方要求仅使用指定字段时，不要额外添加未被要求的 `Description`、`Default`、`Required` 等元数据；多余的默认值会使必填输入变成可缺省输入，多余的 `Required` 属于未要求的字段且不改变校验结果。

## 取值传递与输出

调用方提供的用户名、邮箱等环境值适合用 `String` 参数传入，避免把业务标识或敏感值固定在模板中。局部片段示例（名称均为虚构示例）：调用方指定资源逻辑 ID `AppUser`，并用专用参数 `UpstreamEmail` 交付邮箱；用户名未显式绑定，按调用方约定的默认命名补参 `AppUserEndUserId`：

```json
"Parameters": {
  "UpstreamEmail": { "Type": "String" },
  "AppUserEndUserId": { "Type": "String" }
}
```

```json
"AppUser": {
  "Type": "ALIYUN::EdsUser::User",
  "Properties": {
    "EndUserId": { "Ref": "AppUserEndUserId" },
    "Email": { "Ref": "UpstreamEmail" }
  }
}
```

`Email` 已显式绑定 `UpstreamEmail`，就不再声明 `AppUserEmail` 之类的同义默认参数；`AppUserEndUserId`、`UpstreamEmail` 均须在 `Parameters` 中实际声明并被引用。

官方确认的输出属性只有 `EndUserId`，输出应读取资源实际返回值，不要以 `Ref` 资源自身或输入参数回显代替返回值。沿用前文示例，输出声明的局部片段（输出名为虚构示例，调用方指定输出名时原样使用）：

```json
"AppUserId": { "Value": { "Fn::GetAtt": ["AppUser", "EndUserId"] } }
```

不要把 `Email`、`OrgId` 等输入属性推断为可输出属性；需要其他输出时先查询官方 schema。`Fn::GetAtt` 的目标必须是已声明的 `ALIYUN::EdsUser::User` 资源逻辑 ID（调用方指定逻辑 ID 时即用该指定名），参数和伪参数不能作为被取属性的目标，也不要指向其他类型资源的输出。该输出结论仅适用于创建型 `ALIYUN::EdsUser::User`；只读查询类资源或数据源的返回属性不同，须按其官方定义另行核对，不要套用。

## 条件创建

按环境条件控制用户创建时，资源可以挂接 ROS `Condition`。若输出取自该资源，输出必须挂接同一条件，避免条件不满足时引用未创建的资源。沿用前文虚构示例：开关参数用 `AllowedValues` 收敛到约定取值，资源与输出挂接同一条件名（名称与取值均为虚构示例）：

```json
"UserSwitch": { "Type": "String", "AllowedValues": ["off", "on"] }
```

```json
"CreateAppUser": { "Fn::Equals": [ { "Ref": "UserSwitch" }, "on" ] }
```

资源 `AppUser` 在资源声明层写入 `"Condition": "CreateAppUser"`：`Condition` 与 `Type` 同级，不写入 `Properties`；取自它的输出挂接同一条件：

```json
"AppUserId": { "Condition": "CreateAppUser", "Value": { "Fn::GetAtt": ["AppUser", "EndUserId"] } }
```

调用方约定条件名、开关取值或 `Fn::Equals` 操作数顺序（例如参数引用在前）时，逐项按约定书写，不要照搬示例顺序。条件表达式和开关取值按业务要求核对；条件创建不放宽本资源的字段约束。环境取值属于模板需求，不是 `ALIYUN::EdsUser::User` 的产品级枚举或全局限制。

## 校验要点

- `Type` 为 `ALIYUN::EdsUser::User`，上述字段位于 `Properties` 下，不混入资源级字段或参数定义。
- 逐项核对 `Parameters` 声明与 `Ref` 引用一一对应：每个声明的参数都被实际引用，每个 `Ref` 都指向已声明参数；显式绑定的输入指向调用方指定的参数名，没有重复生成的同义默认参数，没有未被引用的冗余参数，也没有误绑其他输入或其他资源的参数；未显式绑定的输入逐个确认参数名符合默认命名规则，没有把属性原名直接当作参数名声明（除非调用方明确指定该名称为参数名）。
- 资源逻辑 ID、参数名、输出名与条件名与调用方指定的一致，未被擅自改名或按默认命名重新推导；逻辑 ID 取自调用方句式中主语给出的名称，不取自产品名、类型短名或示例名；若逻辑 ID 恰为类型短名而调用方另给了名称，即属主宾误读，需连同默认参数前缀与全部下游引用一并改回；下游 `Ref`、`Fn::GetAtt` 与条件挂接均指向这些既定名称。
- 参数定义仅含调用方要求的字段，没有额外添加未被要求的 `Description`、`Default`、`Required` 等元数据；必填参数逐个确认未设置 `Default`，不依赖仅作用于前端展示的 `Required` 表达必填。
- `EndUserId` 满足 3~24 个字符且仅包含小写字母、数字、下划线；通过 `Ref` 取值时确认目标参数已声明为 `String`。
- `Email` / `Phone` 至少传入一个；国际站方案不依赖 `Phone`。
- `PasswordExpireDays` 为字符串且在 30~365 内；`IsLocalAdmin` 为布尔值；`AutoLockTime` 严格匹配 `yyyy-MM-dd HH:mm:ss`；`OwnerType` 只能取 `Normal` 或 `CreateFromManager`。
- `Fn::GetAtt` 仅使用已确认的 `EndUserId` 输出；引用目标必须是已声明的 `ALIYUN::EdsUser::User` 用户资源，属性名与该类型实际返回一致；条件创建时输出与资源挂接同一条件名，`Fn::Equals` 操作数顺序与开关取值符合调用方约定。
- 离线校验只能证明模板结构、类型和引用关系正确，不代表云端部署、权限或运行时状态已验证。

## 来源优先级与冲突处理

1. 本页与产品入口的约束已对照下方官方资源定义核对，编写模板时直接采用，无需先联网抓取官方页面；来源链接用于溯源与延伸阅读。
2. 网络不可用或域名解析失败时不要反复重试抓取，改用已核对的正文约束继续编写；正文未覆盖的字段、枚举或输出通过 GetResourceType 查询目标环境资源 schema，不要凭摘录或记忆推断。
3. 模板字段、类型、必填、枚举、范围与输出：以 ROS 资源定义或 GetResourceType 为准。
4. 激活流程、通知去向、组织前提等业务行为：以产品指南为准。
5. 两类来源对同一规则给出不同范围时（例如用户名长度、密码有效期范围），模板层按 schema、业务流程按产品指南，不要互相搬用规则；落地前以目标环境 schema 复核。

## 官方来源

- `ALIYUN::EdsUser::User` ROS 资源定义（中文）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-edsuser-user
- `ALIYUN::EdsUser::User` ROS 资源定义（英文）：https://help.aliyun.com/en/ros/developer-reference/aliyun-edsuser-user
- 无影云电脑企业版产品指南：https://help.aliyun.com/zh/wuying-workspace/
- ROS 模板参数（Parameters）定义：https://help.aliyun.com/zh/ros/user-guide/parameters
