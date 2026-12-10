# 配置报警联系人与规则通知目标

[返回云监控产品入口](knowledge://clouds/aliyun/products/cms/cms.md)。报警联系人（`ALIYUN::CMS::Contact`）定义「谁接收报警」；规则通知目标（`ALIYUN::CMS::MetricRuleTargets`）定义「某条报警规则推送到哪些目标」。两者相互独立，均不创建报警规则，也与指标命名空间资源相互独立。

## 何时采用、依赖什么

- 需要人接收报警通知：创建联系人，至少配置一种通知渠道。
- 需要把已有规则的报警推送到消息队列等目标：为该规则绑定通知目标，`RuleId` 必须指向实际存在的报警规则（云上已有的真实 ID，或引用同栈中创建该规则的资源）。
- 报警规则本身的创建资源、联系人分组资源未在本页核实：需要时用 `GetResourceType` 或官方文档查询目标 schema，不凭字段名推断。

## 报警联系人：ALIYUN::CMS::Contact

（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cms-contact#concept-2517124)）

- 三个必填属性：`Channels`（map）、`ContactName`、`Describe`。易错差异：本资源描述字段名为 `Describe` 且必填；`ALIYUN::CMS::Namespace` 的描述字段名为 `Description` 且可选，不得混用字段名或类推必填性。
- `Channels`：报警联系渠道，至少配置 SMS、Mail、DingWebHook、AliIM 中的一种；子键为 `Mail`（邮箱）、`AliIM`（旺旺）、`DingWebHook`（钉钉机器人）、`SMS`（手机号）。Mail 与 SMS 须按官方文档完成激活才生效，只配置不激活收不到通知。
- `ContactName`：长度 2–40 字符，须以中文或英文字母开头，可含中英文字母、数字、点（.）、下划线（_）；官方标注不允许更新。不要把命名空间的名称模式套用到联系人名称。
- `Channels`、`Describe` 可更新。
- `Fn::GetAtt` 输出属性仅 `ContactName`；文档未给出 `Ref` 返回值语义，需要联系人名称时用 `Fn::GetAtt`。
- 参数承载：`Channels` 为 map，经参数传入时用 `"Type": "Json"` 的参数并以 `Ref` 引用，不要用 String 参数承载 JSON 映射。

最短局部片段（尖括号为占位符，须替换为已声明参数）：

```json
"<联系人ID>": {
  "Type": "ALIYUN::CMS::Contact",
  "Properties": {
    "Channels": { "Ref": "<渠道Json参数>" },
    "ContactName": { "Ref": "<名称参数>" },
    "Describe": { "Ref": "<描述参数>" }
  }
}
```

## 规则通知目标：ALIYUN::CMS::MetricRuleTargets

（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cms-metricruletargets#concept-1936923)）

- `RuleId`（string，必填）：报警规则 ID，指向实际存在的规则；官方标注不允许更新。schema 未给出字符模式，不要套用其他资源的命名约束；经参数传入时用 `String` 参数并以 `Ref` 引用。
- `Targets`（list，必填）：报警通知目标列表，1–5 项（资源 schema `Length: {"Min": 1, "Max": 5}`）。该约束作用于列表项数量，不是字符串长度。官方标注不允许更新，调整目标需评估资源替换影响。
- 列表项路径为 `Resources.<逻辑ID>.Properties.Targets[i]`，项内字段属于列表项自身，不是 `Properties` 下的平铺属性：`Id` 必填且同一规则内唯一；`Arn` 必填，常见示例 `acs:mns:<region>:<account>:/queues/<queue>/message`（推送到 MNS 队列），完整 ARN 规则以官方文档为准；`Level` 可选，指定该目标接收的报警等级，常见示例 `WARN`，完整取值以官方文档为准，不得写成完整枚举。
- `Fn::GetAtt` 输出属性：`Arns`、`Ids`。需要目标标识用 `Ids`，需要目标 ARN 用 `Arns`；文档未给出 `Ref` 返回值语义。
- 参数承载：list 用 `"Type": "Json"` 的参数并以 `Ref` 引用；1–5 的项数约束在参数化时由调用方取值保证。

## 敏感配置与参数元数据

- 渠道配置、通知目标可能含敏感信息；要求取值不回显时，在承载参数的定义内写 `"NoEcho": true`（与 `Type` 同级）。`NoEcho` 是 `Parameters` 下对应参数的元数据，不是资源属性，不得写入 `Properties`；设为 true 后该参数值在查询接口中不回显。
- 按环境条件控制创建与导出见[按环境条件选择资源与输出](knowledge://clouds/aliyun/products/cms/conditional-deployment.md)；条件不豁免上述必填属性。
