# 创建与调整审计回调

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页覆盖 `ALIYUN::Aligreen::AuditCallback` 的产品选型、五项必填字段、验签算法、通知范围、更新边界与输出回读；完整字段定义、更新标志与官方可运行示例见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback)。

## 何时采用

- 业务需要内容安全把机器审计结果、自助审计通知或人工审核结论推送到业务服务地址，并由业务系统异步处置时，才创建本资源；只同步调用审核或审计接口取结果、没有可接收推送的地址时不需要它。接收端验签实现尚未确定时，先完成接收端选型，不要为了“补齐配置”提前创建。
- 适合接收端已实现 HMAC-SHA256 或国密 SM3 验签的场景。创建前先确认接收端实际实现的算法，再显式选择 `CryptType`，不要因合规偏好选择接收端尚未实现的算法。
- 已创建审计回调后，需要调整验签算法、通知范围或接收地址时，按「更新与名称变更边界」区分可原地更新字段与待核实路径。
- 需要的是审核业务场景，使用 `ALIYUN::Aligreen::BizType`；需要的是既有审核结果回调，使用 `ALIYUN::Aligreen::Callback`。不要用相近名称替代本资源。

## 必填字段与算法选择

依据[官方 AuditCallback 属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback)，五项属性均必填，这不是“按需选填”的资源；不能因为另一回调资源允许省略算法而省略 `CryptType`。属性直接位于 `Resources.<逻辑ID>.Properties` 下，无嵌套配置对象。

- `AuditCallbackName`：审计回调名称，字符串。官方资料给出的常见字符范围为中文、英文、下划线和数字，长度不超过 20；完整校验规则以官方 schema 为准。该属性不可更新。
- `CryptType`：验签算法，必填字符串。取值 `SHA256` 表示 HMAC-SHA256，`SM3` 表示国密 SM3；写入字符串而不是数字，也不使用 `0`、`1` 或其他回调资源的算法枚举。该属性允许更新。
- `CallbackTypes`：回调类型列表，必填，长度 1–2。官方列出的取值为 `machineScan`（机器审计结果通知）与 `selfAudit`（自助审计通知）；按实际接入的审计方式选择，空数组不合法。该属性允许更新。
- `CallbackSuggestions`：阿里云人工审核结果列表，必填，长度 1–3。官方列出的取值为 `block`（违规）、`review`（疑似违规）、`pass`（通过）；按业务处置流程选择触发通知的结论，空数组不合法。该属性允许更新。
- `Url`：检测结果回调地址，必填字符串。官方资料未给出额外格式或可达性约束，不要推断；地址可达、接收与验签属于部署后联调，模板校验通过不代表链路已验证。该属性允许更新。
- 两个列表独立表达通知范围：一个决定哪类审计触发通知，一个决定哪些人工结论触发通知，不能合并成一个参数语义，也不要默认全选。列表项是字符串，即使只有一项也保留数组形态。
- 经参数传入时，名称、算法与地址用 `String`；两个列表用 `Json` 参数整体传入或按官方示例的列表写法，不要用字符串参数承载 JSON 数组。必填性由「不写 `Default`」表达：创建栈时未传值且无默认值，ROS 会报错；不要为表达必填额外添加 `Required`，该字段只影响控制台前端显示、不参与参数校验（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- `AllowedValues` 是模板参数约束，不是资源属性约束的自动映射：只有调用方明确给定取值清单时，才把该清单写入对应参数；官方 schema 的 `SHA256`/`SM3` 枚举约束资源属性取值，调用方未给定值域时参数定义不新增限制，取值仍须满足资源属性定义。不要为了“完整性”主动补 `AllowedValues`，也不要把属性枚举、长度或必填性抄成参数 `Description`、`Label`。
- 调用方已指定参数名或绑定时，逐项保持对应属性目标：名称是 `AuditCallbackName`、地址是 `Url`，不要把 `ALIYUN::Aligreen::Callback` 的 `CallbackName`/`CallbackUrl` 参数命名和输出习惯套到本资源。
- 出现输入参数类错误时，先区分资源属性约束与模板参数约束：枚举、长度和必填性在资源属性层生效；参数层是否写 `AllowedValues`，取决于调用方是否明确给定取值清单。不要把 schema 约束自动复制到参数，也不要把参数约束当成资源属性校验。

## 更新与名称变更边界

适用于审计回调已创建并在接收通知，之后要更换接收端验签算法、增删通知类型、调整人工审核结论范围或迁移接收地址的情形。

- `CryptType`、`CallbackTypes`、`CallbackSuggestions`、`Url` 均允许更新：调整这些配置时按官方允许的原地更新设计，更新后的模板仍须保留五项必填属性，不能因“只改一项”而省略其余字段。
- 更换 `CryptType` 虽是官方允许的更新，但验签算法必须与接收端实现配套切换。变更后用 `Fn::GetAtt` 回读 `CryptType` 核对实际生效值，并在接收端验证签名；不要把模板语法通过表述为验签或送达已验证。
- `Url` 迁移按属性更新设计，不默认删除重建；新旧地址切换窗口、旧地址下线与失败重试由业务侧安排。
- `AuditCallbackName` 不可更新。名称变更不能靠修改该属性原地完成；官方只给出「不允许更新」标志，未证明变更名称会触发替换、保留原回调或自动迁移配置。该替换语义标为待核实，确需改名时先查[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback)与 ROS `GetResourceType`，资料不足时不要默认删除重建，也不要承诺自动替换。
- 通知范围或地址变更与验签算法变更尽量分开执行：先迁移地址并确认送达，再切换算法并验证签名，便于区分链路问题与验签问题。

## 条件化创建与输出回读

适用于同一模板按外部开关决定是否创建审计回调的情形。条件表达式属于 ROS 通用语法，不改变本资源的五项必填字段、属性类型与 `Fn::GetAtt` 输出集合。

- 用 `Fn::Equals` 比较参数值时，参数操作数写成 `{"Ref": "<参数名>"}`，不要把参数名本身写成字符串；官方条件示例同样用 `Ref` 引用参数（[ROS 条件语法](https://help.aliyun.com/zh/ros/user-guide/conditions)）。
- `Resources.<逻辑ID>.Condition` 只决定条件为 true 时是否创建本资源；条件为 false 时资源未创建，不能回读其输出。若输出只在创建后交付，`Outputs.<输出名>.Condition` 应与资源使用同一条件，取值仍用 `Fn::GetAtt` 读取 `AuditCallbackName` 等五项之一。
- 条件不改变必填性：资源被创建时五项属性仍须全部存在且取值合法；条件为 false 只是跳过资源，不是用空值、空列表或部分属性替代。

## 输出回读与易错边界

- `Fn::GetAtt` 可用输出为全部五项：`AuditCallbackName`、`CryptType`、`CallbackTypes`、`CallbackSuggestions`、`Url`。需要审计回调名称时读取 `AuditCallbackName`，不要借用 `ALIYUN::Aligreen::Callback` 的 `CallbackName` 或 `CallbackId`。
- 官方返回值未列出 ID 类输出；不要臆造 `AuditCallbackId`，也不要用 `Ref` 指向资源自身代替名称输出。官方资料未说明本资源 `Ref` 的返回语义，需要名称、算法或通知范围时一律按上述 `Fn::GetAtt` 属性引用。
- 出现沿用 `CryptType: 0`、以为算法不能改的判断时，先纠正为字符串 `SHA256` 或 `SM3`，再补齐五项必填清单；更新边界以本资源官方表为准，而不是 `ALIYUN::Aligreen::Callback` 的可选整数算法及其不可更新结论。
- 本类型是创建审计回调的 ROS 资源，不是只读查询类型。官方 schema 未列出 AuditCallback 的只读查询类型；栈外既有审计回调不能靠重新声明本资源来读取，确需查询时先查官方 ROS 资源目录确认类型与返回属性，不把创建类型的输出集合当作查询返回值。
- 回调未收到时，先核对两个通知列表是否覆盖该类审计与该结论，再检查 `Url` 和接收端日志；验签失败时，比对接收端实现与 `CryptType` 的算法映射。
- 本资源与 `ALIYUN::Aligreen::BizType`、`ALIYUN::Aligreen::Callback` 之间没有官方提供的绑定字段或属性级强制依赖。需要业务场景就声明 BizType，需要审核结果回调就使用 Callback；不要为了“关联场景”虚构属性，也不要把 Callback 的可选整数算法、不可更新结论或 `CallbackId` 输出套用到本资源。
- 完整属性约束、官方示例与资料更新以[官方 AuditCallback 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-auditcallback)为准；资料未覆盖的替换、迁移或查询语义不推断。
