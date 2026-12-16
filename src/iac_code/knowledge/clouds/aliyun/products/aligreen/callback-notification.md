# 配置审核结果回调

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页覆盖 `ALIYUN::Aligreen::Callback` 的产品选型、必填字段、签名算法与排障边界；完整字段、更新能力与官方示例见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)。

## 何时采用

- 业务需要内容安全主动推送机器审核或自助审核结论，并由业务系统处置时，才创建 Callback；只同步调用审核接口取结果的场景无需本资源。
- `CallbackUrl` 是接收回调的业务服务地址，须能接收内容安全发起的请求。模板只能校验取值与类型；地址可达性、送达与验签属于部署后联调。

## 通知范围与必填字段

- `CallbackTypes` 决定通知哪类审核结果：`machineScan` 为机器审核结果通知，`selfAudit` 为自助审核通知；长度 1–2，按业务实际接入的审核方式选择。
- `CallbackSuggestions` 决定哪些阿里云人工审核结论触发通知：`block` 为确认违规，`review` 为疑似违规，`pass` 为正常；长度 1–3。按处置流程选择，不要默认全选。
- 两个列表属性的枚举互相独立，列表项是字符串而非嵌套对象；即使只有一项也写成 JSON 数组，空数组或超长不合法。
- `CallbackName` 必填，为不超过 20 个字符的名称，可包含中文、英文、数字和下划线；`CallbackUrl` 必填，为字符串。
- 属性直接位于 `Resources.<逻辑ID>.Properties` 下，无嵌套配置对象。经参数传入时，名称与地址用 `String`；列表属性可直接写字面量数组，或用 `Json` 参数整体传入，不要用字符串参数承载 JSON 数组。
- 官方属性表将四个必填字段标为允许更新；`CryptType` 标为不可更新，算法在创建回调时一次确定。

## 回调地址与来源校验

- 接收端不需要校验回调来源时，可省略签名配置；业务服务需要确认请求确由内容安全服务发出而非伪造时，再选择 `CryptType`。
- 模板侧不能验证回调链路；不要把离线模板校验通过表述为已验证送达或验签。

## 签名算法选型（CryptType）

适用于首次接入审核结果回调且接收端需要验签的场景。依据[官方 Callback 属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)：

- 先确认接收端已实现的验签算法，再显式选值：`CryptType: 0` 使用 HMAC-SHA256 加密算法，`CryptType: 1` 使用国密 SM3 加密算法。属性为 integer，允许值为 0 和 1，写入数字而不是字符串；不要因合规偏好选择接收端尚未实现的算法。
- `CryptType` 可选且不可更新：不能指望后续栈更新原地修改算法；接收端更换验签实现时，先查官方文档确认重建或替换路径，再调整模板。
- 官方属性表未列缺省算法：省略 `CryptType` 不能推断为默认 HMAC-SHA256，也不能据此推定服务端不验签。业务未要求验签或算法未确认时不主动补值；确需确认缺省行为时，查[官方 Callback 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)或 ROS `GetResourceType`，不在正文推断。
- `CryptType` 同时是 `Fn::GetAtt` 可用输出，可在创建后回读实际生效的算法。

## 输出与排障

- `Fn::GetAtt` 可用输出：`CallbackId`、`CallbackName`、`CallbackSuggestions`、`CallbackTypes`、`CallbackUrl`、`CryptType`。
- `CallbackId` 是创建后生成的回调 ID，只能作为输出获取，不能写入 `Properties`；需要暴露资源实际返回值时使用 `Fn::GetAtt`。
- 回调未收到时，先核对 `CallbackTypes`、`CallbackSuggestions` 是否覆盖该类审核与该结论，再检查 `CallbackUrl` 与接收端日志；不要仅凭模板语法通过判定链路可用。
- 验签失败时，先比对接收端实现的算法与 `CryptType` 映射；因该属性不可更新，调整前先查官方文档确认允许的变更路径。
- 出现字段或引用错误时，逐项对照官方 schema 的输入属性与输出集合，不要借用 `ALIYUN::Aligreen::BizType` 的命名、枚举或输出；跨资源依赖边界见主入口。
- 完整字段定义、被截断摘录或资料冲突以[官方 Callback 资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)与 ROS `GetResourceType` 为准；资料未覆盖的约束不推断。
