# 配置审核结果回调

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页覆盖 `ALIYUN::Aligreen::Callback` 的产品选型、必填字段、签名算法、配置迁移与既有回调保护、创建或更新后的输出回读与回调标识引用、排障边界；完整字段、更新能力与官方示例见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)。本页不适用于 `ALIYUN::Aligreen::AuditCallback`：审计回调五项属性必填，`CryptType` 为字符串 `SHA256`/`SM3` 且允许更新，边界见[创建与调整审计回调](knowledge://clouds/aliyun/products/aligreen/audit-callback.md)。

## 何时采用

- 业务需要内容安全主动推送机器审核或自助审核结论，并由业务系统处置时，才创建 Callback；只同步调用审核接口取结果的场景无需本资源。
- `CallbackUrl` 是接收回调的业务服务地址，须能接收内容安全发起的请求。模板只能校验取值与类型；地址可达性、送达与验签属于部署后联调。
- 回调已接入并在使用，本次只迁移接收地址、改名、调整通知范围或更换验签算法：见「迁移回调配置与保护既有回调」，先逐项区分允许更新字段与不可更新算法，再决定变更路径。

## 通知范围与必填字段

- `CallbackTypes`（必填，List）决定通知哪类审核结果：`machineScan` 为机器审核结果通知，`selfAudit` 为自助审核通知；长度 1–2，按业务实际接入的审核方式选择。
- `CallbackSuggestions`（必填，List）决定哪些阿里云人工审核结论触发通知：`block` 为确认违规，`review` 为疑似违规，`pass` 为正常；长度 1–3。按处置流程选择，不要默认全选。
- 两个列表属性的枚举互相独立，列表项是字符串而非嵌套对象；即使只有一项也写成 JSON 数组，空数组或超长不合法。
- `CallbackName`（必填，String）为不超过 20 个字符的名称，可包含中文、英文、数字和下划线；`CallbackUrl`（必填，String）为回调地址字符串。
- 属性直接位于 `Resources.<逻辑ID>.Properties` 下，无嵌套配置对象。经参数传入时，名称与地址用 `String`；列表属性可直接写字面量数组，或用 `Json` 参数整体传入，不要用字符串参数承载 JSON 数组。
- 四个必填字段经参数传入时，必填性由「不写 `Default`」表达：未传值且无默认值时 ROS 会报错；不要为表达必填额外添加 `Required`，该字段只影响控制台前端显示、不参与参数校验（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 四类必填字段与 `CryptType` 的更新能力不同，逐项标志与由此决定的迁移路径见「迁移回调配置与保护既有回调」。

## 回调地址与来源校验

- 业务未要求验签时，可不主动设置 `CryptType`；需要确认请求确由内容安全服务发出而非伪造时，再按接收端已实现的算法显式选值。
- 模板侧不能验证回调链路；不要把离线模板校验通过表述为已验证送达或验签。

## 签名算法选型（CryptType）

适用于首次接入审核结果回调且接收端需要验签的场景。依据[官方 Callback 属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)：

- 先确认接收端已实现的验签算法，再显式选值：`CryptType: 0` 使用 HMAC-SHA256 加密算法，`CryptType: 1` 使用国密 SM3 加密算法。属性为 integer，允许值为 0 和 1，写入数字而不是字符串；不要因合规偏好选择接收端尚未实现的算法。
- 经参数传入时，`CryptType` 用 `Number` 参数承载整数取值，`AllowedValues` 与取值都写数字字面量 `0`、`1`；不要用 `String` 参数承载数字，也不要把列表属性的 `Json` 写法套用到整数属性上。
- `CryptType` 可选且不可更新：算法在创建回调时一次确定，不能指望后续栈更新原地改值；接收端更换验签实现的迁移路径见「迁移回调配置与保护既有回调」。
- 官方属性表未列缺省算法：省略 `CryptType` 不能推断为默认 HMAC-SHA256，也不能据此推定服务端不验签。业务未要求验签或算法未确认时不主动补值；确需确认缺省行为时，查[官方 Callback 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)或 ROS `GetResourceType`，不在正文推断。
- `CryptType` 同时是 `Fn::GetAtt` 可用输出，可在创建后回读实际生效的算法。

## 迁移回调配置与保护既有回调

适用于回调已创建并在接收审核结果，之后要迁移接收地址、改名、调整通知范围，或更换接收端验签算法，且需保护既有回调的情形。先逐项核对本次变更涉及的属性，再决定路径；依据[官方 Callback 属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)的「允许更新」列，不要把「改配置」一律设计成删除重建：

- `CallbackUrl`（回调地址）：必填、允许更新。迁移接收地址直接更新既有回调的该属性，不因此删除重建；新地址可达性、切换窗口与旧地址下线由业务侧安排，送达与验签仍属部署后联调。
- `CallbackName`（回调名称）：必填、允许更新。改名按原地更新处理，不删除重建，也不需要新建回调替代；改名不改变通知范围。
- `CallbackTypes`（通知类型列表）：必填、允许更新。增删机器审核或自助审核通知按原地更新处理，不删除重建。
- `CallbackSuggestions`（人工审核结论列表）：必填、允许更新。增删触发通知的阿里云人工审核结论按原地更新处理，不删除重建。
- 以上四项均为必填字段，更新后仍须全部保留，新取值仍须满足「通知范围与必填字段」的长度、枚举与字符约束。仅涉及这些字段时，按原地更新既有回调设计，不要把资源从模板移除再新建，也不要为改地址另建一个并列的 Callback——那会新增一份回调配置，不是迁移。
- `CryptType`（验签算法）：可选、不可更新。算法迁移不能承诺栈更新原地生效，也不要直接改值期待生效；先核实官方给出的替换或重建路径（[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback) 与 ROS `GetResourceType`），确认后再调整模板，并把接收端验签实现切换与回调侧变更配套安排；资料未覆盖时标为待核实，不默认删除重建。

证据边界：官方属性表只标注是否允许更新，未证明不可更新字段变更会触发替换（重建）、未证明更新或重建后 `CallbackId` 保留、也未证明旧配置自动迁移，因此不能承诺删除重建后下游引用不变。下游用 `Fn::GetAtt` 读取 `CallbackId` 或其他输出的，变更前逐项核对引用目标与实际返回值；引用切换与旧回调处置需自行安排，不是产品自动行为。替换语义、ID 保留与自动迁移属资料缺口，确需确认时查[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)与 ROS `GetResourceType`，资料不足则标为待核实，不在正文推断。若查询结果仍只给出输入/输出属性与「允许更新」标志，没有替换或迁移语义，仍按待核实处理；不要把 `CryptType` 的「不可更新」标志解释成 ROS 已承诺自动替换。变更后按「创建或更新后的输出回读与排障」选择对应输出确认实际生效值；模板校验通过不代表链路或验签已验证。

迁移时的绑定与既有配置保护：

- 调用方为某一属性指定新的取值来源时，只改该属性的 `Ref` 目标；其余属性沿用既有参数名、类型与绑定，不改名、不合并；调用方要求保留的参数声明照原样保留，即使暂不再被属性引用。
- 改绑时逐项对应本资源的属性类型（对应关系见「通知范围与必填字段」），不要把名称输入接到地址或列表属性，也不要套用 `ALIYUN::Aligreen::BizType` 的参数命名与取值规则。
- 接收端地址切换与验签算法切换尽量分两次变更：先完成允许更新字段的迁移并联调送达，再单独处理算法变更，便于区分通知范围问题与验签问题。

## 创建或更新后的输出回读与排障

适用于 Callback 创建或更新完成后核实配置是否按预期生效，或同栈下游资源、模板 `Outputs` 与跨栈传值需要引用回调信息。依据[官方 Callback 返回值](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)，`Fn::GetAtt` 可用输出仅六项：`CallbackUrl`（回调地址）、`CryptType`（加密算法方式）、`CallbackId`（回调ID）、`CallbackName`（回调名称）、`CallbackTypes`（回调类型列表）、`CallbackSuggestions`（人工审核结果列表）。

- 按变更项选择回读目标：只调整通知范围时，同时回读两个列表，用 `{"Fn::GetAtt": ["<Callback逻辑ID>", "CallbackTypes"]}` 与 `{"Fn::GetAtt": ["<Callback逻辑ID>", "CallbackSuggestions"]}`。这两个表达式核实栈内配置是否按预期生效，不证明消息已送达或验签已通过；回读不符时先回查属性绑定与参数取值。
- 仅迁移接收地址读 `CallbackUrl`，仅改名读 `CallbackName`，核实验签算法读 `CryptType`。需要回调标识时读 `CallbackId`，不要选择未列属性；同栈下游与模板 `Outputs` 用 `Fn::GetAtt`，跨栈先在创建栈 `Outputs` 导出，再由消费栈参数接收。
- `CallbackId` 是创建后生成的回调 ID，只能作为输出获取，不能写入 `Properties`；官方资料未说明本资源 `Ref` 的返回语义，不要用 `Ref` 指向资源自身代替 `CallbackId` 输出。
- 官方资料未给出 Callback 的只读查询类型；栈内已声明的回调可用本资源的 `Fn::GetAtt` 输出回读，栈外既有回调不能靠本资源输出读取。确需查询类型时先查官方 ROS 资源目录确认其类型与返回属性，不要把创建类型的输出集合当作查询类型的返回值。
- 回调未收到时，先核对 `CallbackTypes`、`CallbackSuggestions` 是否覆盖该类审核与该结论，再检查 `CallbackUrl` 与接收端日志；不要仅凭模板语法通过或输出回读判定链路可用。
- 验签失败时，先比对接收端实现的算法与 `CryptType` 映射；算法不可更新，变更路径见「迁移回调配置与保护既有回调」，不要直接改值指望原地生效。
- 出现字段或引用错误时，逐项对照官方 schema 的输入属性与输出集合，不要借用 `ALIYUN::Aligreen::BizType` 的命名、枚举或输出；跨资源依赖边界见主入口。
- 完整字段定义、被截断摘录或资料冲突以[官方 Callback 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)与 ROS `GetResourceType` 为准；资料未覆盖的约束不推断。
