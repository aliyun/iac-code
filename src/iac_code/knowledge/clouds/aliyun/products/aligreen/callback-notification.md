# 配置审核结果回调

`ALIYUN::Aligreen::Callback` 的必填项、列表枚举、参数类型和输出见[回调配置](knowledge://clouds/aliyun/products/aligreen/aligreen.md)及[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)。审计通知见[创建与调整审计回调](knowledge://clouds/aliyun/products/aligreen/audit-callback.md)。

## 名称与地址的证据边界

- `CallbackName` 必填，允许原地改名。保留原通知范围。
- 资源目录与 `GetResourceType` 的英文描述另提到名称「不超过 20 个字符，可含中文、英文、下划线、数字」，但同一摘要的约束数组为空 `[]`，与正文的「无」一致，未给出强制校验；该 20 字符说法只是描述性文字，属待核实的来源口径差异：按调用方给定的名称原样承载，不把未证实限制当作必须改名的依据，也不写成校验白名单。
- 确需确认校验规则时查[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)与 ROS `GetResourceType`；两处仍不一致就如实说明证据边界，把实际校验交给部署结果，不在正文推断缺失细节。
- 地址同样只标注「无」约束：模板只能校验取值与类型，可达性、送达与验签属部署后联调，不要把离线模板校验通过表述为链路或验签已验证。

## 参数承载与算法落地

- 属性位置、必填清单、参数类型与承载写法见主入口「Callback 常用判断」。常见承载错误：用字符串参数承载 JSON 数组、用 `String` 承载 `CryptType` 数字、把列表的 `Json` 写法套到整数属性；`CryptType` 的取值与 `AllowedValues` 写数字字面量 `0`、`1`。
- 验签只在需要确认请求确由内容安全服务发出而非伪造时启用，不要因合规偏好选择接收端尚未实现的算法。省略 `CryptType` 不能推定服务端不验签；缺省行为官方未列，确需确认时查官方资源 schema 或 ROS `GetResourceType`，不在正文推断。
- 调用方已指定参数名或绑定时逐项对应本资源属性：名称接 `CallbackName`、地址接 `CallbackUrl`，两个列表分别绑定各自的参数，不要互换，也不要套用 `ALIYUN::Aligreen::BizType` 的参数命名与取值规则。

## 迁移回调配置与保护既有回调

按[官方 Callback 属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)核对更新范围。

- 地址、名称与两个通知列表可原地更新。保留四项必填属性并核对列表范围和数量。业务侧安排新地址联调、切换窗口与旧地址下线。
- `CryptType` 不可原地更新，先查官方 schema 和 ROS `GetResourceType` 确认变更路径，再配套切换接收端验签实现。
- 更新标记无法确认自动替换、`CallbackId` 保留或配置迁移。变更前核对 `Fn::GetAtt` 引用和实际返回值，安排下游切换与旧回调处置。
- 调用方为某一属性指定新的取值来源时，只改该属性的 `Ref` 目标；其余属性沿用既有参数名、类型与绑定，不改名、不合并；调用方要求保留的参数声明照原样保留，即使暂不再被属性引用。改绑时逐项对应本资源的属性类型，不要把名称输入接到地址或列表属性。
- 接收端地址切换与验签算法切换尽量分两次变更：先完成允许更新字段的迁移并联调送达，再单独处理算法变更，便于区分通知范围问题与验签问题。变更后按下节回读实际生效值。

## 输出回读与排障

按[官方 Callback 返回值](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)回读栈内配置。

- 按变更项选择回读目标：只调整通知范围时同时回读两个列表，形如 `{"Fn::GetAtt": ["<Callback逻辑ID>", "CallbackTypes"]}`，另一项同理读 `CallbackSuggestions`；仅迁移接收地址读 `CallbackUrl`，仅改名读 `CallbackName`，核实验签算法读 `CryptType`，需要回调标识读 `CallbackId`，不要选择未列属性。
- 回读只核实栈内配置是否按预期生效，不证明消息已送达或验签已通过；回读不符时先回查属性绑定与参数取值，不要改输出表达式掩盖。同栈下游与模板 `Outputs` 用 `Fn::GetAtt`；跨栈先在创建栈 `Outputs` 导出，再由消费栈参数接收。
- 官方资料未给出 Callback 的只读查询类型：栈内已声明的回调可用本资源的 `Fn::GetAtt` 输出回读，栈外既有回调不能靠本资源输出读取，也不要为取输出重复声明本资源（它是创建类型，会新建回调）。确需查询类型时先查官方 ROS 资源目录确认其类型与返回属性，不要把创建类型的输出集合当作查询类型的返回值。
- 缺机器或自助审核通知时核对 `CallbackTypes`，缺人工结论通知时核对 `CallbackSuggestions`。只调整缺失项对应的列表，保留另一列表。两者均符合时检查地址和接收日志。
- 验签失败时，先比对接收端实现的算法与 `CryptType` 取值（`0`/`1` 映射见主入口）；算法不可更新，变更路径见「迁移回调配置与保护既有回调」，不要直接改值指望原地生效。
- 绑定报错时核对 `Ref` 目标、参数名和类型、下游 `Fn::GetAtt` 及多余字段。输出报错时区分创建与只读资源，避免混用 BizType 属性。
- 完整字段定义、被截断摘录或资料冲突以官方资源 schema 与 ROS `GetResourceType` 为准；资料未覆盖的约束不推断。

## 通知范围与验签示例

- `CallbackTypes`（list，必填）决定通知哪类审核结果：`machineScan` 为机器审核结果通知，`selfAudit` 为自助审核通知；按业务实际接入的审核方式选择。列表长度 Min 1、Max 2。

- `CallbackSuggestions`（list，必填）决定哪些审核结论触发通知：`block` 确认违规、`review` 疑似违规、`pass` 正常。按处置流程选择：只处置违规内容选 `block`，需要人工复核疑似内容再加 `review`，不要默认全选。列表长度 Min 1、Max 3。

- 可选 `CryptType`（integer）选择签名算法，用于业务服务校验回调请求确实由内容安全服务发出而非伪造；`AllowedValues` 仅 `0`、`1`。以 [ROS 官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback) 正文为准：`0` 为 HMAC-SHA256（带密钥的哈希消息认证码，不是不带密钥的纯 SHA256 摘要）、`1` 为国密 SM3。仅在部署方案明确要求配置签名算法时写入，不主动补默认值；未要求时不添加该属性，也不为它声明输入参数。算法切换与验签排查见[排查审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-troubleshooting.md)。

- `CallbackName`、`CallbackUrl` 经 `String` 参数传入；`CallbackSuggestions`、`CallbackTypes` 既可直接写 JSON 数组，也可经 `Ref` 引用 `Json` 类型参数整体传入，不要用 `String` 参数承载列表。补齐未解析的参数类型时按所承载属性的类型确定：string 用 `String`、integer 用 `Number`、list 用 `Json`。

- 调整输入绑定时逐个属性核对：每个属性绑定提供该取值的专属参数（名称、地址各自的 `String` 参数，两组列表各自的 `Json` 参数），不误用另一资源或另一属性的输入，也不把启用/投递开关等控制用途参数误绑为属性取值——开关只用于 `Condition` 判定，不是名称、地址或列表的取值来源；换绑输入不改输出表达式，输出仍取原资源逻辑 ID 与官方输出列表内的属性。

- 本资源属性不含指向 `ALIYUN::Aligreen::BizType` 的字段，与业务场景无属性级依赖；`DependsOn` 仅在部署方案明确要求创建顺序时使用（通用边界见主入口）。

- [业务场景专题](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)
- [核实专题](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)
