# 配置审核结果回调

返回主入口：[内容安全 Aligreen](knowledge://clouds/aliyun/products/aligreen/aligreen.md)。本页覆盖 `ALIYUN::Aligreen::Callback` 的配置决策；必填属性与枚举、长度约束见主入口关键约束摘要与[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-aligreen-callback)。

## 决定通知范围

- `CallbackTypes` 决定通知哪类审核结果：`machineScan` 为机器审核结果通知，`selfAudit` 为自助（人工）审核通知；按业务实际接入的审核方式选择。
- `CallbackSuggestions` 决定哪些审核结论触发通知：`block` 确认违规、`review` 疑似违规、`pass` 正常。按处置流程选择：只处置违规内容选 `block`，需要人工复核疑似内容再加 `review`，不要默认全选。
- 两者都是枚举字符串列表，列表项不是嵌套对象，不得混用另一属性的枚举值；长度上限见主入口约束摘要。最短局部片段：

```json
"CallbackSuggestions": ["block", "review"],
"CallbackTypes": ["machineScan"]
```

## 回调地址与来源校验

- `CallbackUrl` 是接收回调的业务服务地址，须能接收内容安全发起的回调请求。模板侧只能校验取值与类型；地址可达性与回调联调属部署后验证，离线校验不能宣称已验证。
- 可选 `CryptType`（integer）选择签名算法，用于业务服务校验回调请求确实由内容安全服务发出而非伪造；`AllowedValues` 仅 `0`、`1`，取值与签名算法的对应关系以官方资源文档或 ROS `GetResourceType` 为准，不臆造映射。仅在业务要求签名校验时启用，不主动补默认值。

## 参数承载

- `CallbackName`、`CallbackUrl` 经 `String` 参数传入。
- `CallbackSuggestions`、`CallbackTypes` 既可直接写 JSON 数组，也可经 `Ref` 引用 `Json` 类型参数整体传入；不要用 `String` 参数承载列表。

## 输出与易错边界

- `Fn::GetAtt` 可用输出：`CallbackId`、`CallbackName`、`CallbackSuggestions`、`CallbackTypes`、`CallbackUrl`、`CryptType`。
- `CallbackId` 是创建后生成的回调主键 ID，只能作为输出获取，常在 Outputs 中用 `{"Fn::GetAtt": ["<回调逻辑ID>", "CallbackId"]}` 暴露，不能写入 `Properties`。
- 本资源属性不含指向 `ALIYUN::Aligreen::BizType` 的字段，同栈声明两资源时无属性级依赖；确有创建顺序要求且用户明确要求时，才用 ROS 通用的 `DependsOn` 显式声明。
- 常见错误：空列表或超长、混用两组枚举、用 `String` 参数承载列表、把 `CallbackId` 写进输入属性、与 `BizTypeName` 命名规则互套（见[业务场景专题](knowledge://clouds/aliyun/products/aligreen/biztype-scenario.md)）。
