# 创建与配置审计回调

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页覆盖 `ALIYUN::Aligreen::AuditCallback` 新建所需的必填项、完整枚举与数量上限、名称约束口径、输入绑定与输出（含 `NoEcho`/`Ref` 参数用法），常规新建一次读齐本页即可，无需再读核实专题、共享参数页或其他产品页面；已上线回调的逐项更新、改名与旧配置保护见[变更审计回调与既有配置保护](knowledge://clouds/aliyun/products/aligreen/auditcallback-change-migration.md)。依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback) 的「必须/允许更新/约束」列与 `GetResourceType` 结构化约束，取值与数量约束两者一致，直接采用，不必为重复确认而外查；完整字段表与可运行示例见官方页面。不要套用 `ALIYUN::Aligreen::Callback` 的命名规则、算法取值或更新能力。

## 必填项与完整枚举

五项属性全部必填，直接写在资源 `Properties` 下，无嵌套配置对象。

- `CryptType`（`String`，可更新）：完整枚举只有 `SHA256`（HMAC-SHA256）与 `SM3`（国密 SM3），结构化约束为 `AllowedValues`；供业务服务验签，确认回调请求确由内容安全服务发出。与 `ALIYUN::Aligreen::Callback` 的可选整数 `CryptType`（取值 `0`/`1`，见[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)）是两套定义，不互套。
- `CallbackTypes`（`List`，可更新）：通知哪类审计结果，完整枚举 `machineScan`（机器审计结果通知）、`selfAudit`（自助审计通知），结构化约束 `Length` 为最少 1 组、最多 2 组。
- `CallbackSuggestions`（`List`，可更新）：哪些阿里云人工审核结论触发通知，完整枚举 `block`（违规）、`review`（疑似违规）、`pass`（通过），结构化约束 `Length` 为最少 1 组、最多 3 组。
- `AuditCallbackName`（`String`，不可更新）与 `Url`（`String`，可更新）：官方约束列均为「无」；名称按下节判定，不预设长度或字符集限制；`Url`（不是 `Callback` 类型的 `CallbackUrl`）须能接收内容安全发起的回调请求，地址可达性属部署后验证。

两组列表都是枚举字符串列表，单个取值也写成 JSON 数组，空数组或超出数量上限不合法；两组枚举与数量上限各自独立，不混用另一属性的取值，只接机器审计通知时人工审核结论列表仍至少 1 组。

## 名称约束口径

- 官方属性表中 `AuditCallbackName` 为 `String`、必填、不允许更新，约束列为「无」：不能据此认定长度上限或字符集白名单，「无」也不承诺任意名称必然通过，实际校验以官方资料与服务返回为准。「不超过 20 个字符、仅限中文/英文/数字/下划线」仅见于 `GetResourceType` 摘要描述（结构化约束数组为空），未列入属性约束列，离线未核实为有效校验。
- 该冲突已判定不阻塞新建：按调用方给定的名称原样接入，不主动缩短、不替换连字符或空格等字符、不仅因超长或含特殊字符就另建回调，也不当成待办查证项——无需为确认长度或字符集而查阅其他专题、检索文档、调用 `GetResourceType` 或试探取值。官方资料或部署返回明确名称校验不通过时按实际约束调整，属确需改名，按[变更审计回调与既有配置保护](knowledge://clouds/aliyun/products/aligreen/auditcallback-change-migration.md)的新建切换执行。本类型名称规则独立，不套用 `ALIYUN::Aligreen::Callback` 的 `CallbackName` 或 `ALIYUN::Aligreen::BizType` 的 `BizTypeName` 规则。

## 输入绑定与输出

- 五项必填各由专属参数承载，类型跟随属性：`AuditCallbackName`、`Url`、`CryptType` 用 `String`，`CallbackTypes`、`CallbackSuggestions` 用 `Json` 整体传入 JSON 数组；不用 `String` 承载列表，两组列表不共用一个输入。资源属性经 `Ref` 引用对应参数，`Json` 参数的数组整体原样传入，不拆项、不降级为字符串。调用方要求隐藏输入回显时，在对应 `Json` 参数设 `NoEcho: true`；这只控制参数回显，不改变回调取值或投递。必填项参数不设 `Default`，必填由无默认值生效（未传值即报错），不追加部署方案未要求的 `Required` 等字段，参数字段以[ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)为准。
- 逐项核对调用方明确绑定的参数与下游 `Ref`/`Fn::GetAtt` 引用：不误用另一资源或另一属性的输入，不把启用、投递开关等控制用途输入绑为属性取值（开关只用于 `Condition` 判定）。调用方点名某属性用专用上游输入时，该绑定只覆盖被点名属性，其余属性仍各建专属参数并按调用方给定的命名规则取名，不改用裸属性名、共享参数或另一资源的参数名；对某属性的取值范围、排序等要求只约束参数内容，不改变命名与绑定归属。
- 取值限制的落点：`CryptType` 是标量枚举、由资源本身校验，其 `String` 参数不默认追加 `AllowedValues`；只有部署方案明确对该输入指定取值限制时，才把官方取值集合原样写入，不增删，也不主动添加方案未要求的校验字段。两组列表的结构化约束是 `Length`，`machineScan`/`selfAudit` 与 `block`/`review`/`pass` 是列表项取值、由资源校验；按[ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)，`AllowedValues` 限定参数整体取值，而 `Json` 参数的取值是整个 JSON 文档，把项级枚举写成 `Json` 参数的 `AllowedValues` 会让合法数组因不等于任何允许取值而被参数校验拒绝，因此列表参数不追加项级 `AllowedValues`。名称输入按官方 `String` 接入，不为未核实的长度/字符限制补 `MaxLength`、`AllowedPattern`。
- 输出用本类型 `Fn::GetAtt` 返回属性（`AuditCallbackName`、`Url`、`CryptType`、`CallbackTypes`、`CallbackSuggestions`，官方返回清单不含 ID）；需要名称时读取 `AuditCallbackName`，不用 `Callback` 类型的输出名，也不用输入参数取值冒充资源返回值；换绑输入不改输出表达式所属类型与返回属性。
