# 配置审核结果回调

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页覆盖 `ALIYUN::Aligreen::Callback` 的名称规则、通知范围、数组约束与输入输出差别，依据[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)；未列出的属性以 schema 为准。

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
- 可选 `CryptType`（integer）选择签名算法，用于业务服务校验回调请求确实由内容安全服务发出而非伪造；`AllowedValues` 仅 `0`、`1`，官方对取值的说明为 `0`：SHA256、`1`：国密 SM3（[alicloud_aligreen_callback 官方文档](https://help.aliyun.com/zh/terraform/alicloud-aligreen-callback)，与 ROS 资源对应同一回调配置；ROS 侧字段定义见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)）。仅在业务要求签名校验时启用，不主动补默认值。

## 参数承载

- `CallbackName`、`CallbackUrl` 经 `String` 参数传入。
- `CallbackSuggestions`、`CallbackTypes` 既可直接写 JSON 数组，也可经 `Ref` 引用 `Json` 类型参数整体传入；不要用 `String` 参数承载列表。

## 输出与易错边界

- `Fn::GetAtt` 可用输出：`CallbackId`、`CallbackName`、`CallbackSuggestions`、`CallbackTypes`、`CallbackUrl`、`CryptType`。
- `CallbackId` 是创建后生成的回调主键 ID，只能作为输出获取，常在 Outputs 中用 `{"Fn::GetAtt": ["<回调逻辑ID>", "CallbackId"]}` 暴露，不能写入 `Properties`。
- 本资源属性不含指向 `ALIYUN::Aligreen::BizType` 的字段，同栈声明两资源时无属性级依赖；确有创建顺序要求且用户明确要求时，才用 ROS 通用的 `DependsOn` 显式声明。
- 常见错误：空列表或超长、混用两组枚举、用 `String` 参数承载列表、把 `CallbackId` 写进输入属性、与 `BizTypeName` 命名规则互套。字段截断或版本差异按[核实专题](knowledge://clouds/aliyun/products/aligreen/schema-verification.md)查询。
