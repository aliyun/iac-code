# 配置审核结果回调

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页覆盖 `ALIYUN::Aligreen::Callback` 创建与配置时的名称规则、通知范围与数组约束、回调地址与算法选择、参数承载及输出，依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)；已上线回调的更新判定、通知不符预期排查与验签见[排查审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-troubleshooting.md)。未列出的属性以 schema 为准。

## 名称规则

`CallbackName`（string，必填）：回调名称，不超过 20 个字符，允许中文、英文、数字、下划线（`_`）。与 `BizTypeName`（不超过 32 字符、不含中文，见[业务场景专题](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)）、`AuditCallbackName` 是三组独立规则，不得互套：审计回调名称的官方约束列为「无」，长度与字符集限制未核实，不能把这里的 20 字符与字符集规则搬过去（见[变更审计回调与既有配置保护](knowledge://clouds/aliyun/products/aligreen/auditcallback-change-migration.md)）。

## 决定通知范围

- `CallbackTypes`（list，必填）决定通知哪类审核结果：`machineScan` 为机器审核结果通知，`selfAudit` 为自助审核通知；按业务实际接入的审核方式选择。列表长度 Min 1、Max 2。
- `CallbackSuggestions`（list，必填）决定哪些审核结论触发通知：`block` 确认违规、`review` 疑似违规、`pass` 正常。按处置流程选择：只处置违规内容选 `block`，需要人工复核疑似内容再加 `review`，不要默认全选。列表长度 Min 1、Max 3。
- 两者都是枚举字符串列表，列表项不是嵌套对象；单个取值也必须写成 JSON 数组，空数组或超长不合法；两组枚举与长度上限各自独立，不得混用另一属性的取值。最短局部片段：

```json
"CallbackSuggestions": ["block", "review"],
"CallbackTypes": ["machineScan"]
```

## 回调地址与算法选择

- `CallbackUrl`（string，必填）是接收检测结果回调的业务服务地址，须能接收内容安全发起的回调请求。模板侧只能校验取值与类型；地址可达性与回调联调属部署后验证，离线校验不能宣称已验证。
- 可选 `CryptType`（integer）选择签名算法，用于业务服务校验回调请求确实由内容安全服务发出而非伪造；`AllowedValues` 仅 `0`、`1`。以 [ROS 官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback) 正文为准：`0` 为 HMAC-SHA256（带密钥的哈希消息认证码，不是不带密钥的纯 SHA256 摘要）、`1` 为国密 SM3。仅在部署方案明确要求配置签名算法时写入，不主动补默认值；未要求时不添加该属性，也不为它声明输入参数。算法切换与验签排查见[排查审核结果回调](knowledge://clouds/aliyun/products/aligreen/callback-troubleshooting.md)。

## 参数承载

- `CallbackName`、`CallbackUrl` 经 `String` 参数传入；`CallbackSuggestions`、`CallbackTypes` 既可直接写 JSON 数组，也可经 `Ref` 引用 `Json` 类型参数整体传入，不要用 `String` 参数承载列表。补齐未解析的参数类型时按所承载属性的类型确定：string 用 `String`、integer 用 `Number`、list 用 `Json`。
- 调整输入绑定时逐个属性核对：每个属性绑定提供该取值的专属参数（名称、地址各自的 `String` 参数，两组列表各自的 `Json` 参数），不误用另一资源或另一属性的输入，也不把启用/投递开关等控制用途参数误绑为属性取值——开关只用于 `Condition` 判定，不是名称、地址或列表的取值来源；换绑输入不改输出表达式，输出仍取原资源逻辑 ID 与官方输出列表内的属性。

## 输出与易错边界

- `Fn::GetAtt` 可用输出：`CallbackId`、`CallbackName`、`CallbackSuggestions`、`CallbackTypes`、`CallbackUrl`、`CryptType`。
- `CallbackId` 是创建后生成的回调主键 ID，只能作为输出获取，常在 Outputs 中用 `{"Fn::GetAtt": ["<回调逻辑ID>", "CallbackId"]}` 暴露，不能写入 `Properties`。
- 本资源属性不含指向 `ALIYUN::Aligreen::BizType` 的字段，与业务场景无属性级依赖；`DependsOn` 仅在部署方案明确要求创建顺序时使用。
- 常见错误：空列表或超长、混用两组枚举、用 `String` 参数承载列表、把 `CallbackId` 写进输入属性、与 `BizTypeName` 命名规则互套、把控制开关误绑为属性取值、方案未要求签名算法时自行添加 `CryptType` 及其输入参数。字段截断或版本差异按[核实专题](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查询。
