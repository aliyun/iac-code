# 变更审计回调与既有配置保护

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页覆盖 `ALIYUN::Aligreen::AuditCallback` 创建时的配置约束与完整枚举、名称约束判定、逐项变更判定、原地更新、新建切换与输入/输出边界；不要套用 `ALIYUN::Aligreen::Callback` 的更新能力、命名规则或算法取值。依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback) 的“必须/允许更新/约束”列与 `GetResourceType` 结构化约束；完整字段表和可运行示例见官方页面。

## 创建配置与完整枚举

新建（含迁移中的新建目标）时五项属性全部必填，直接位于 `Resources.<逻辑ID>.Properties`，无嵌套配置对象。下列取值与数量约束以[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback) 正文为准，并与 `GetResourceType` 结构化约束一致；无版本或口径冲突时直接采用，不必为重复确认而外查。

- 算法 `CryptType`（`String`，可更新）：完整枚举只有 `SHA256`（HMAC-SHA256）与 `SM3`（国密 SM3），结构化约束为 `AllowedValues`；供业务服务验签，确认回调请求确由内容安全服务发出。与 `ALIYUN::Aligreen::Callback` 的 `CryptType`（integer，取值 `0`/`1`）是两套定义，不互套。
- 通知范围 `CallbackTypes`（`List`，可更新）：完整枚举 `machineScan`（机器审计结果通知）、`selfAudit`（自助审计通知），结构化约束 `Length` 为最少 1 组、最多 2 组。
- 处置结论 `CallbackSuggestions`（`List`，可更新）：完整枚举 `block`（违规）、`review`（疑似违规）、`pass`（通过），结构化约束 `Length` 为最少 1 组、最多 3 组。
- 名称 `AuditCallbackName`（`String`，不可更新）与地址 `Url`（`String`，可更新）：官方约束列均为「无」；名称按下一节判定，不预设长度或字符集限制；`Url` 须能接收内容安全发起的回调请求，地址可达性属部署后验证。

两组列表都是枚举字符串列表，单个取值也写成 JSON 数组，空数组或超出数量上限不合法；两组枚举与数量上限各自独立，不混用另一属性的取值。

## 名称约束判定

- 官方属性表中 `AuditCallbackName` 为 `String`、必填、不允许更新，约束列为「无」（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback)）；据此不能认定存在长度上限或字符集白名单。「无」只表示该摘录未列出约束，也不承诺任意名称必然通过，具体校验以官方资料与服务实际返回为准。
- 「不超过 20 个字符、仅限中文/英文/数字/下划线」的说法仅见于 `GetResourceType` 摘要的描述文字（其结构化约束数组为空），未列入属性约束列，离线未核实为有效校验；不得据此要求缩短名称、替换连字符或空格等字符，或仅因名称超长、含特殊字符就判定必须新建切换。
- 名称想加入连字符、空格或超过 20 字符时不预设限制，也不把这条口径冲突当成待办查证项：它不改变新建接入结论，无需为确认长度或字符集而检索文档、调用 `GetResourceType` 或试探取值。何时才需查证见[资源 schema 核实与版本差异](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)，不在正文推断缺失限制。
- 未确证前按调用方给定的名称原样接入，不主动缩短、替换字符或另建回调；官方资料或部署返回明确给出名称校验不通过时，以该实际约束为准调整名称，此时属确需改名，按下文「新建切换与旧配置保护」执行，不在旧回调上原地改名。
- 区分「无依据限制」与「改名不可更新」：长度/字符集限制未核实，但不可更新是已核实的更新能力约束，撤销长度限制不等于改名可原地更新。业务确需改名（无论新名称形态）仍按下文「新建切换与旧配置保护」处理。
- 本类型名称规则独立，不套用 `ALIYUN::Aligreen::Callback` 的 `CallbackName` 或 `ALIYUN::Aligreen::BizType` 的 `BizTypeName` 命名规则。

## 逐项判定

- 先列出本次要改动的全部属性并逐项对照五项清单；任一属性不可更新，整次变更按新建切换处理，不提交为原地更新。
- 混合请求先拆分：改名部分走新建切换；可原地更新部分可随新回调一次写齐，也可在旧资源上单独提交，不顺带改写未请求配置。
- 判定以属性最终取值为准；`Ref` 换绑到另一输入但传入同一取值，只是引用写法调整，不触发迁移路径。

## 原地更新执行

- 只改目标取值，其余既有配置逐项保留；换 `Url` 前接收服务先就绪，`CryptType` 切换后业务验签实现同步匹配。
- 调整 `CallbackTypes` 或 `CallbackSuggestions` 时，只改请求变化的通知范围；收窄任一列表后对应结果不再推送属预期，不是接收或验签故障。
- 地址可达、通知联调与验签属部署后验证，离线核对不覆盖这些结果。

## 新建切换与旧配置保护

按“先建新、后切换、再收敛”处理：

1. 用新逻辑 ID 新建目标 `ALIYUN::Aligreen::AuditCallback`，五项必填按上文「创建配置与完整枚举」一次写齐；未请求变化项按旧回调实际取值复制，不臆造默认值，也不拆成“先新建、再原地改地址”。
2. 切换调用方与模板中旧回调的引用和输出；切换与部署后验证完成前，不删除、不改名旧回调，也不改未请求配置。验证不通过继续走旧回调，回退无需额外恢复；确认全部通知走新回调后，才在请求明确要求的后续变更中移除旧回调声明。
3. 不宣称栈自动替换或删除旧回调；栈更新对不可更新属性的处置未核实前，按[资源 schema 核实与版本差异](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查询官方口径。

## 输入绑定与输出

- 五项必填各由专属输入承载，参数类型跟随属性类型：`AuditCallbackName`、`Url`、`CryptType` 用 `String` 参数，`CallbackTypes`、`CallbackSuggestions` 用 `Json` 参数整体传入 JSON 数组，不用 `String` 参数承载列表，也不让两组列表共用一个输入。逐项核对调用方明确绑定的参数与下游 `Ref`/`Fn::GetAtt` 引用，不误用另一资源或另一属性的输入，也不把启用、投递开关等控制用途输入绑为属性取值——开关只用于 `Condition` 判定。
- 调用方点名某属性使用专用上游输入时，该绑定只覆盖被点名的属性；其余属性仍各自建立专属参数，按调用方给定的命名规则取名，不改用裸属性名、共享参数或另一资源的参数名。对某属性提出的取值范围、排序等要求只约束承载它的参数内容，不改变该参数的命名与绑定归属。
- 输入口径与 `ALIYUN::Aligreen::Callback` 逐项区分：本资源地址属性是 `Url`（不是 `CallbackUrl`）；`CryptType` 是必填 `String`、取值 `SHA256`/`SM3`（不是 Callback 的可选整数 `0`/`1`）；名称规则各自独立，见上文与[配置审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-notification.md)。
- 取值限制的落点分开核对：`CryptType` 是标量枚举，官方枚举由资源本身校验，承载它的 `String` 参数不默认重复追加 `AllowedValues`；只有部署方案明确对该输入指定取值限制时，才把官方取值集合原样写入该参数的 `AllowedValues`，不增删，不主动添加方案未要求的校验字段。`CallbackTypes`、`CallbackSuggestions` 的官方结构化约束是 `Length`，`machineScan`/`selfAudit` 与 `block`/`review`/`pass` 是列表项取值、由资源本身校验；按[ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)，`AllowedValues` 限定参数整体取值，而 `Json` 参数的取值是整个 JSON 文档，把项级枚举写成 `Json` 参数的 `AllowedValues` 会让合法数组因不等于任何允许取值而被参数校验拒绝，因此列表参数不追加项级 `AllowedValues`。名称输入按官方 `String` 接入，也不为未核实的长度/字符限制补 `MaxLength`、`AllowedPattern` 等校验字段。
- 五项必填属性经外部参数承载时，对应参数不设置 `Default`，必填由无默认值生效（未传值即报错）；不要为表达必填而追加部署方案未要求的 `Required` 等字段，参数字段以[ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)为准。
- 输出用本类型 `Fn::GetAtt` 返回属性（`AuditCallbackName`、`Url`、`CryptType`、`CallbackTypes`、`CallbackSuggestions`，官方返回清单不含 ID）；需要名称时读取 `AuditCallbackName`，不用 `Callback` 类型的输出名，也不用输入参数取值冒充资源返回值；换绑输入不改输出表达式所属类型与返回属性。
