# 配置审核结果回调

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页覆盖 `ALIYUN::Aligreen::Callback` 的名称约束来源口径差异与查证路径、参数承载禁忌、验签算法落地、配置迁移与既有回调保护、输出回读与排障；名称与地址的核心判断、必填清单、两个列表的枚举与上限、`CryptType` 取值与可用输出、参数化与参数字段取舍见主入口「Callback 常用判断」，完整字段定义与官方可运行示例见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)。本页不适用于 `ALIYUN::Aligreen::AuditCallback`，其选型与更新边界见主入口及[创建与调整审计回调](knowledge://clouds/aliyun/products/aligreen/audit-callback.md)。

## 名称与地址的证据边界

适用于回调名称想用中文或超过 20 字符、担心必须改名，或要判断地址格式限制的情形。

- 改名按原地更新既有回调处理：不改变通知范围，不为改名新建或删除回调，更新后 `CallbackName` 仍须保留；名称必填、允许更新与「约束」列为「无」、不据此要求改名的核心判断见主入口「Callback 常用判断」。
- 资源目录与 `GetResourceType` 的英文描述另提到名称「不超过 20 个字符，可含中文、英文、下划线、数字」，但同一摘要的约束数组为空 `[]`，与正文的「无」一致，未给出强制校验；该 20 字符说法只是描述性文字，属待核实的来源口径差异：按调用方给定的名称原样承载，不把未证实限制当作必须改名的依据，也不写成校验白名单。
- 确需确认校验规则时查[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)与 ROS `GetResourceType`；两处仍不一致就如实说明证据边界，把实际校验交给部署结果，不在正文推断缺失细节。
- 地址同样只标注「无」约束：模板只能校验取值与类型，可达性、送达与验签属部署后联调，不要把离线模板校验通过表述为链路或验签已验证。

## 参数承载与算法落地

- 属性位置、必填清单、参数类型与承载写法见主入口「Callback 常用判断」。常见承载错误：用字符串参数承载 JSON 数组、用 `String` 承载 `CryptType` 数字、把列表的 `Json` 写法套到整数属性；`CryptType` 的取值与 `AllowedValues` 写数字字面量 `0`、`1`。
- 验签只在需要确认请求确由内容安全服务发出而非伪造时启用，不要因合规偏好选择接收端尚未实现的算法。省略 `CryptType` 不能推定服务端不验签；缺省行为官方未列，确需确认时查官方资源 schema 或 ROS `GetResourceType`，不在正文推断。
- 调用方已指定参数名或绑定时逐项对应本资源属性：名称接 `CallbackName`、地址接 `CallbackUrl`，两个列表分别绑定各自的参数，不要互换，也不要套用 `ALIYUN::Aligreen::BizType` 的参数命名与取值规则。

## 迁移回调配置与保护既有回调

适用于回调已创建并在接收审核结果，之后要迁移接收地址、改名、调整通知范围或更换接收端验签算法，且需保护既有回调的情形。先逐项核对本次变更涉及的属性，再决定路径；依据[官方 Callback 属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)的「允许更新」列，不要把「改配置」一律设计成删除重建：

- 四项必填字段的允许更新标志见主入口；迁移地址、改名、增删机器/自助审核通知或人工审核结论都按原地更新既有回调设计，不因此删除重建。更新后四项仍须全部保留，新取值仍须满足主入口给出的枚举与数量上限。不要把资源从模板移除再新建，也不要为改地址另建一个并列的 Callback——那会新增一份回调配置，不是迁移。新地址可达性、切换窗口与旧地址下线由业务侧安排。
- `CryptType` 的可选性与不可更新标志见主入口；算法在创建回调时一次确定，不能指望后续栈更新原地改值，也不要直接改值期待生效。先核实官方给出的替换或重建路径（官方资源 schema 与 ROS `GetResourceType`），确认后再调整模板，并把接收端验签实现切换与回调侧变更配套安排；资料未覆盖时标为待核实，不默认删除重建。
- 证据边界：官方属性表只标注是否允许更新，未证明不可更新字段变更会触发替换（重建）、未证明更新或重建后 `CallbackId` 保留、也未证明旧配置自动迁移，因此不能承诺删除重建后下游引用不变。下游用 `Fn::GetAtt` 读取 `CallbackId` 或其他输出的，变更前逐项核对引用目标与实际返回值；引用切换与旧回调处置需自行安排，不是产品自动行为。若查询结果仍只给出输入/输出属性与「允许更新」标志，没有替换或迁移语义，仍按待核实处理；不要把 `CryptType` 的「不可更新」标志解释成 ROS 已承诺自动替换。
- 调用方为某一属性指定新的取值来源时，只改该属性的 `Ref` 目标；其余属性沿用既有参数名、类型与绑定，不改名、不合并；调用方要求保留的参数声明照原样保留，即使暂不再被属性引用。改绑时逐项对应本资源的属性类型，不要把名称输入接到地址或列表属性。
- 接收端地址切换与验签算法切换尽量分两次变更：先完成允许更新字段的迁移并联调送达，再单独处理算法变更，便于区分通知范围问题与验签问题。变更后按下节回读实际生效值。

## 输出回读与排障

适用于创建或更新完成后核实配置是否按预期生效，或同栈下游资源、模板 `Outputs` 与跨栈传值需要引用回调信息。可用输出以[官方 Callback 返回值](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)为准，六项清单见主入口。

- 按变更项选择回读目标：只调整通知范围时同时回读两个列表，形如 `{"Fn::GetAtt": ["<Callback逻辑ID>", "CallbackTypes"]}`，另一项同理读 `CallbackSuggestions`；仅迁移接收地址读 `CallbackUrl`，仅改名读 `CallbackName`，核实验签算法读 `CryptType`，需要回调标识读 `CallbackId`，不要选择未列属性。
- 回读只核实栈内配置是否按预期生效，不证明消息已送达或验签已通过；回读不符时先回查属性绑定与参数取值，不要改输出表达式掩盖。同栈下游与模板 `Outputs` 用 `Fn::GetAtt`；跨栈先在创建栈 `Outputs` 导出，再由消费栈参数接收。
- 官方资料未给出 Callback 的只读查询类型：栈内已声明的回调可用本资源的 `Fn::GetAtt` 输出回读，栈外既有回调不能靠本资源输出读取，也不要为取输出重复声明本资源（它是创建类型，会新建回调）。确需查询类型时先查官方 ROS 资源目录确认其类型与返回属性，不要把创建类型的输出集合当作查询类型的返回值。
- 回调未收到时，先核对 `CallbackTypes`、`CallbackSuggestions` 是否覆盖该类审核与该结论：缺机器审核或自助审核通知查前者，缺某类人工结论通知查后者；两列表不可互相替代，把缺失项写进另一列表既超出取值约束也补不上通知，只改缺失来源对应的列表、保留另一列表的业务选择，不默认全选。再检查 `CallbackUrl` 与接收端日志；配置与回读均符合仍缺失时停止模板侧排查，转接收端联调，不要仅凭模板语法通过或输出回读判定链路可用。
- 验签失败时，先比对接收端实现的算法与 `CryptType` 取值（`0`/`1` 映射见主入口）；算法不可更新，变更路径见「迁移回调配置与保护既有回调」，不要直接改值指望原地生效。
- 输入参数或绑定报错：逐个资源核对调用方明确的 `Ref` 目标、其余参数的既有命名与类型、下游 `Fn::GetAtt` 指向，查是否误用另一资源的输入，再查参数定义是否多出调用方未要求的字段。类型或输出报错：先核目标是否在六项输出内，再分清创建与只读查询各自支持的返回属性，不要借用 `ALIYUN::Aligreen::BizType` 的命名、枚举或输出；跨资源依赖边界见主入口。
- 完整字段定义、被截断摘录或资料冲突以官方资源 schema 与 ROS `GetResourceType` 为准；资料未覆盖的约束不推断。


## 补充说明

- `CallbackTypes`（list，必填）决定通知哪类审核结果：`machineScan` 为机器审核结果通知，`selfAudit` 为自助审核通知；按业务实际接入的审核方式选择。列表长度 Min 1、Max 2。

- `CallbackSuggestions`（list，必填）决定哪些审核结论触发通知：`block` 确认违规、`review` 疑似违规、`pass` 正常。按处置流程选择：只处置违规内容选 `block`，需要人工复核疑似内容再加 `review`，不要默认全选。列表长度 Min 1、Max 3。

- 可选 `CryptType`（integer）选择签名算法，用于业务服务校验回调请求确实由内容安全服务发出而非伪造；`AllowedValues` 仅 `0`、`1`。以 [ROS 官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback) 正文为准：`0` 为 HMAC-SHA256（带密钥的哈希消息认证码，不是不带密钥的纯 SHA256 摘要）、`1` 为国密 SM3。仅在部署方案明确要求配置签名算法时写入，不主动补默认值；未要求时不添加该属性，也不为它声明输入参数。算法切换与验签排查见[排查审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-troubleshooting.md)。

- `CallbackName`、`CallbackUrl` 经 `String` 参数传入；`CallbackSuggestions`、`CallbackTypes` 既可直接写 JSON 数组，也可经 `Ref` 引用 `Json` 类型参数整体传入，不要用 `String` 参数承载列表。补齐未解析的参数类型时按所承载属性的类型确定：string 用 `String`、integer 用 `Number`、list 用 `Json`。

- 调整输入绑定时逐个属性核对：每个属性绑定提供该取值的专属参数（名称、地址各自的 `String` 参数，两组列表各自的 `Json` 参数），不误用另一资源或另一属性的输入，也不把启用/投递开关等控制用途参数误绑为属性取值——开关只用于 `Condition` 判定，不是名称、地址或列表的取值来源；换绑输入不改输出表达式，输出仍取原资源逻辑 ID 与官方输出列表内的属性。

- `Fn::GetAtt` 可用输出：`CallbackId`、`CallbackName`、`CallbackSuggestions`、`CallbackTypes`、`CallbackUrl`、`CryptType`。

- 本资源属性不含指向 `ALIYUN::Aligreen::BizType` 的字段，与业务场景无属性级依赖；`DependsOn` 仅在部署方案明确要求创建顺序时使用（通用边界见主入口）。


- [业务场景专题](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)
- [核实专题](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)
