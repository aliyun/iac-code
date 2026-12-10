# 配置报警联系人

返回产品入口：[云监控（CloudMonitor）](knowledge://clouds/aliyun/products/cms/cms.md)。

## 何时采用

需要为云监控报警通知配置接收对象时，声明 `ALIYUN::CMS::Contact`（创建型）。它与命名空间资源相互独立，可单独出现在模板中；联系人分组等其他资源类型本页未核实，需要时查官方 ROS 资源目录。

官方资源定义：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cms-contact#concept-2517124

## 必填属性与渠道配置

三个属性均直接位于 `Properties` 下，且全部必填，缺一即不满足约束：

- `Channels`（Map，允许更新）：联系方式对象。官方语法定义的子键为 `Mail`（邮箱地址）、`SMS`（手机号码）、`DingWebHook`（钉钉机器人 Webhook）、`AliIM`（旺旺），各子键单独可选、允许更新，取值均为字符串，但至少配置一种联系方式。官方示例同时给出四个子键，那是常见示例而非必须全部提供。
- `ContactName`（String，不允许更新）：联系人名称，长度 2–40 个字符，以中文字符或英文字母开头，可包含中文字符、英文字母、数字、英文句点（.）和下划线（_）。改名不能靠栈内更新完成，需按更换资源评估。命名规则与命名空间的 `^[-a-z0-9]+$` 完全不同，不得互相套用。
- `Describe`（String，允许更新）：描述详情。易错差异：本资源描述字段名为 `Describe` 且必填；`ALIYUN::CMS::Namespace` 的描述字段名为 `Description` 且可选，不得混用字段名或类推必填性。

激活机制：新增或修改 `Mail`、`SMS` 时，接收方会收到激活链接，完成激活后对应联系方式才会加到联系人中。只写模板不激活，报警不会送达——这是排查「配了联系人却收不到通知」的第一检查点；模板校验通过不代表通知可用。

## 参数传入与敏感信息

- `Channels` 由调用方提供时，声明 `"Type": "Json"` 的参数并以 `{"Ref": "<参数名>"}` 引用，不要把渠道对象当作 String 参数传递或拼成字符串属性。
- 渠道值（邮箱、手机号、Webhook）可能敏感：需要取值不回显时，在承载它的参数定义内写 `"NoEcho": true`（与 `Type` 同级）。`NoEcho` 是 `Parameters` 下对应参数的元数据，不是资源属性，不得写入 `Properties`；设为 true 后，创建或查看栈时该参数值显示为星号。

最短局部片段（尖括号为占位符，须替换为实际已声明的参数与用户指定的命名，非完整模板）：

```json
"<渠道参数>": { "Type": "Json", "NoEcho": true }
```

```json
"Properties": {
  "Channels": { "Ref": "<渠道参数>" },
  "ContactName": { "Ref": "<名称参数>" },
  "Describe": { "Ref": "<描述参数>" }
}
```

## 输出与引用

`Fn::GetAtt` 已核实的输出属性仅 `ContactName`，不得对该资源使用其他未经核实的输出属性名。需要联系人名称且未指定引用写法时，使用已核实的 `{"Fn::GetAtt": ["<联系人逻辑ID>", "ContactName"]}`，可作为 Outputs 的 Value 导出。

## 条件部署

按条件启用联系人时，条件定义与资源、输出的挂法见[创建与复用指标仓库](knowledge://clouds/aliyun/products/cms/namespace-lifecycle.md)的「按条件启用创建或查询」一节。注意：挂 `Condition` 不豁免必填属性，`Channels`、`ContactName`、`Describe` 仍须全部提供；引用该资源的输出须挂同一条件，且只使用已核实的 `ContactName` 输出属性。

## 易错边界

- 三个必填属性缺一（尤其漏写 `Describe`），或 `Channels` 未配置任何渠道。
- 用 String 参数而非 `Json` 参数承载 `Channels`。
- 混用 `Describe` 与 `Description`，或按命名空间类推 `Describe` 可选。
- 把 `NoEcho` 写进 `Properties`：不会生效且引入非法属性。
- 试图通过栈更新修改 `ContactName`：官方属性表标注不允许更新。
- 以为渠道写入即可接收通知，忽略邮箱、手机号的激活链接。
