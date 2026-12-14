# 配置审核结果回调

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页覆盖 `ALIYUN::Aligreen::Callback` 的名称规则、通知范围、数组约束、已上线回调的变更与验签排查及输入输出差别，依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)；未列出的属性以 schema 为准。

## 名称规则

`CallbackName`（string，必填）：回调名称，不超过 20 个字符，允许中文、英文、数字、下划线（`_`）。与 `BizTypeName`（不超过 32 字符、不含中文，见[业务场景专题](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)）是两组独立规则，不得互套。

## 决定通知范围

- `CallbackTypes`（list，必填）决定通知哪类审核结果：`machineScan` 为机器审核结果通知，`selfAudit` 为自助（人工）审核通知；按业务实际接入的审核方式选择。列表长度 Min 1、Max 2。
- `CallbackSuggestions`（list，必填）决定哪些审核结论触发通知：`block` 确认违规、`review` 疑似违规、`pass` 正常。按处置流程选择：只处置违规内容选 `block`，需要人工复核疑似内容再加 `review`，不要默认全选。列表长度 Min 1、Max 3。
- 两者都是枚举字符串列表，列表项不是嵌套对象；单个取值也必须写成 JSON 数组，空数组或超长不合法；两组枚举与长度上限各自独立，不得混用另一属性的取值。最短局部片段：

```json
"CallbackSuggestions": ["block", "review"],
"CallbackTypes": ["machineScan"]
```

## 回调地址与来源校验

- `CallbackUrl`（string，必填）是接收检测结果回调的业务服务地址，须能接收内容安全发起的回调请求。模板侧只能校验取值与类型；地址可达性与回调联调属部署后验证，离线校验不能宣称已验证。
- 可选 `CryptType`（integer）选择签名算法，用于业务服务校验回调请求确实由内容安全服务发出而非伪造；`AllowedValues` 仅 `0`、`1`。以 [ROS 官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback) 正文为准：`0` 为 HMAC-SHA256（带密钥的哈希消息认证码，不是不带密钥的纯 SHA256 摘要）、`1` 为国密 SM3。[Terraform alicloud_aligreen_callback 文档](https://help.aliyun.com/zh/terraform/alicloud-aligreen-callback)把 `0` 写作 SHA256，与 ROS 正文不一致；ROS 编排、业务验签实现与排查统一按 ROS schema 口径，按纯 SHA256 实现验签会校验失败（排查顺序见下文）。仅在任务明确要求配置签名算法时写入，不主动补默认值；未要求时不添加该属性，也不为它声明输入参数（见下文参数承载）。

## 参数承载

- `CallbackName`、`CallbackUrl` 经 `String` 参数传入。
- `CallbackSuggestions`、`CallbackTypes` 既可直接写 JSON 数组，也可经 `Ref` 引用 `Json` 类型参数整体传入；不要用 `String` 参数承载列表。
- `CryptType` 是本资源唯一的可选属性，仅当任务明确要求配置签名算法时写入：经 `Number` 参数承载，按指定取值限制设 `AllowedValues: [0, 1]`，不设默认值。任务只要求补齐必填属性、仅使用要求字段时，属性与输入清单就是 `CallbackName`、`CallbackUrl`、`CallbackTypes`、`CallbackSuggestions` 四项必填，不添加 `CryptType` 及其输入参数；通用参数格式条款不构成对可选属性的要求，判定口径见[核实专题](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)。
- 调整输入绑定时逐个属性核对：每个属性绑定提供该取值的专属参数（名称、地址各自的 `String` 参数，两组列表各自的 `Json` 参数），不误用另一资源或另一属性的输入，也不把启用/投递开关等控制用途参数误绑为属性取值——开关只用于 `Condition` 判定，不是名称、地址或列表的取值来源；换绑输入不改输出表达式，输出仍取原资源逻辑 ID 与官方输出列表内的属性。
- 补齐未解析的参数类型时按所承载属性的类型确定：string 用 `String`、integer 用 `Number`、list 用 `Json`。
- 参数定义默认只含类型与任务明确要求的键（如 `Json` 参数按任务要求开启 `NoEcho`、指定取值限制时设 `AllowedValues`）；`Description`、`Label` 等描述性、展示性元数据在任务未逐项明确要求时一律不添加，不要以“便于阅读”为由顺手补写参数描述，完整判定口径见[核实专题](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)。

## 已上线回调的变更与验签排查

已上线审核结果回调要调整配置，或业务侧验签失败、改配置后通知不符预期时，先按本节判定变更路径再动模板。判定依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback) 属性表的“允许更新”列：

- **可原地更新**（官方均标“是”）：`CallbackUrl` 换接收地址，新地址的接收服务须先就绪；`CallbackName` 改名，仍按上文命名规则取值；`CallbackTypes` 增减通知的审核方式；`CallbackSuggestions` 增减触发通知的审核结论。后两者改列表时仍受上文枚举与长度约束。这四项在原资源上改属性即可，不必新建回调；只改目标属性取值或参数传入值，其余既有配置逐项原样保留。
- **不可更新**（官方标“否”）：仅 `CryptType`。签名算法在 `0` 与 `1` 之间切换不能靠原地改属性生效，按下文“新建回调＋切换接收方”处理。
- 混合变更：一次变更同时含可更新属性与 `CryptType` 时，可更新部分拆开单独原地提交，算法切换走新建路径，不要整体按原地更新提交。
- 判定以属性最终取值为准：经参数承载时按部署实际传入值核对，`Ref` 换到另一参数但传入同一取值只算引用写法调整，不触发变更路径升级。
- 不要与 `ALIYUN::Aligreen::BizType` 的更新面互套：BizType 仅 `Description` 可原地更新（见[场景变更迁移专题](knowledge://clouds/aliyun/products/aligreen/biztype-change-migration.md)），两资源的允许更新判定各自独立。

### 切换签名算法（如合规要求改用国密 SM3）

沿用“先建新、后切换、再收敛”的保护顺序（同[场景变更迁移专题](knowledge://clouds/aliyun/products/aligreen/biztype-change-migration.md)），切换验证完成前旧回调与其验签实现保持可用：

1. 用新逻辑 ID 新建 `ALIYUN::Aligreen::Callback`，显式写入目标 `CryptType`，其余通知配置按业务需要并与旧回调逐项对照确定；旧回调资源、参数与输出引用原样保留，不先删旧。
2. 业务接收端按目标算法（`0`＝HMAC-SHA256、`1`＝国密 SM3）实现或切换验签逻辑，与新回调联调；验证不通过则继续走旧回调，旧回调未被改动，回退无需额外恢复动作。
3. 切换接收方及模板中指向旧回调的输出引用；切换与联调属部署后验证，离线核对不能宣称已验证。
4. 确认全部通知走新回调后，才在请求明确要求的后续变更中移除旧回调声明。

ROS 栈更新对不可更新属性的实际处置（报错拒绝、触发替换还是要求重建）离线依据未给出结论，先按[核实专题](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查证 ROS 更新资源栈（UpdateStack）官方文档再下结论，核实前不宣称云端替换或删除结果，也不要把“直接改 `CryptType` 让栈更新自动替换”当作默认路径。

### 验签失败与通知不符预期

- 验签失败先核算法口径：读该回调实际生效的 `CryptType`（模板可经 `Fn::GetAtt` 输出 `CryptType` 暴露），按 `0`＝HMAC-SHA256、`1`＝国密 SM3 核对业务验签实现与密钥配置；按纯 SHA256 实现是最常见的口径错误，须改为对应的带密钥 HMAC-SHA256 或国密 SM3 实现。口径存疑时按[核实专题](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)用 ROS `GetResourceType` 复核，不以 Terraform 文档口径覆盖 ROS 定义。
- 模板未写入 `CryptType` 时不要臆造默认算法：该属性可选，离线摘录仅确认 `AllowedValues` 为 `0`、`1`，描述被截断、未给出未显式配置时的服务默认口径；先按[核实专题](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查 `GetResourceType` 完整定义或官方文档确认，再核对业务验签实现，不默认按 `0`（HMAC-SHA256）排查。
- 签名字段位置、待签串拼接、密钥来源与编码细节离线摘录未给出，按官方文档与回调联调确认，不臆造实现细节。
- 改配置后通知不符预期：先确认改动仅涉及上述四个可原地更新属性，且栈更新确已提交并执行成功（属部署侧确认，离线核对不能宣称）；再核对新的 `CallbackTypes`/`CallbackSuggestions` 组合是否覆盖期望的通知类型与审核结论——收窄列表后对应结果不再推送属预期行为，不是故障；本次若同时改了 `CryptType`，按新建路径处理，不要假设算法已原地生效。
- 改了 `CryptType` 但验签行为不变或栈更新报错：该属性不可更新，回到新建切换路径，不要反复原地重试。
- 换了 `CallbackUrl` 后收不到通知：该属性可原地更新，先核对最终取值与参数绑定；地址可达性与回调联调属部署后验证。

## 输出与易错边界

- `Fn::GetAtt` 可用输出：`CallbackId`、`CallbackName`、`CallbackSuggestions`、`CallbackTypes`、`CallbackUrl`、`CryptType`。
- `CallbackId` 是创建后生成的回调主键 ID，只能作为输出获取，常在 Outputs 中用 `{"Fn::GetAtt": ["<回调逻辑ID>", "CallbackId"]}` 暴露，不能写入 `Properties`。
- 本资源属性不含指向 `ALIYUN::Aligreen::BizType` 的字段，同栈声明两资源时无属性级依赖；确有创建顺序要求且用户明确要求时，才用 ROS 通用的 `DependsOn` 显式声明。
- 常见错误：空列表或超长、混用两组枚举、用 `String` 参数承载列表、把 `CallbackId` 写进输入属性、与 `BizTypeName` 命名规则互套、按纯 SHA256 实现验签（ROS 定义为 HMAC-SHA256）、直接修改已上线回调的 `CryptType` 并指望原地生效、任务未要求签名算法时自行添加可选 `CryptType` 及其必填输入参数。字段截断或版本差异按[核实专题](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查询。
