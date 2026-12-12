# 新建网关实例

返回[API 网关产品入口](knowledge://clouds/aliyun/products/apigateway/apigateway.md)。

`ALIYUN::ApiGateway::Instance` 用于创建专享实例（官方定义），在 ROS 栈中创建并管理专享网关实例：需要新的环境入口、独立规格或计费单元时创建；只是读取已有实例信息时不要创建资源，改用 `DATASOURCE::ApiGateway::Instance`（见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)）。本页按创建实例的决策顺序组织：先定安全策略、规格与可用区，再定计费与生命周期，最后核对返回值边界。属性完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)。

## 创建前必须确定的四件事

`HttpsPolicy`、`InstanceName`、`InstanceSpec`、`ZoneId` 均为必填，缺一项模板即不合法；值通常引用调用方提供的 String 参数，`<...>` 是占位符，不是固定标识：

```json
"Properties": {
  "HttpsPolicy": { "Ref": "<HttpsPolicy参数>" },
  "InstanceName": { "Ref": "<InstanceName参数>" },
  "InstanceSpec": { "Ref": "<InstanceSpec参数>" },
  "ZoneId": { "Ref": "<ZoneId参数>" }
}
```

- **HTTPS 安全策略（`HttpsPolicy`）**：只接受 `HTTPS2_TLS1_0`、`HTTPS2_TLS1_2`、`HTTPS1_1_TLS1_0` 三个枚举，按客户端 TLS 兼容与合规要求选择；不要写 `TLS1.2` 这类口语化值或自造组合。
- **实例名称（`InstanceName`）**：长度 1~50 个字符，可包含汉字、英文字母、数字和特殊字符 `-/._`（官方约束原文，见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)）。按企业命名规范拟名时先核对长度与字符集，官方未列出的特殊字符不要使用，也不要臆造额外限制。
- **实例规格（`InstanceSpec`）**：官方示例 `api.s1.small`；规格决定容量与价格，完整规格清单与可售情况以官方文档为准，示例不是穷尽枚举，不要凭记忆补规格名。
- **可用区（`ZoneId`）**：官方示例 `cn-beijing-MAZ2(f,g)` 为多可用区写法。受支持可用区必须经 `DescribeZones` 查询；该接口参数与 ROS 属性层级无对应关系，不得把 API 返回结构直接搬入模板。

## 计费与续费决策

- `ChargeType` 默认 `PostPaid`（按量付费），包年包月写 `PrePaid`，生成时统一使用规范写法 `PrePaid` / `PostPaid`。schema `AllowedValues` 还接受历史别名 `PayAsYouGo`、`PayOnDemand`、`Postpaid`、`PostPay`、`Postpay`、`POSTPAY`、`POST`、`Subscription`、`Prepaid`、`PrePay`、`Prepay`、`PREPAY`、`PRE`；完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)，不要为了“兼容”自行新增别名。
- `ChargeType` 官方描述文本提及 router interface，属文案复制残留，与本资源无关；有效值与默认值以 schema 为准。
- 选包年包月 `PrePaid` 时 **`PricingCycle` 条件必填**，合法值为 `Month`（默认值）、`Year`；官方描述文本中的小写 year/month 不是枚举值。
- `Duration` 与 `PricingCycle` 联动：`Month` 时取值 1~9，`Year` 时取值 1~3，两个分支均由[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)明确。schema 的平面 `AllowedValues` 为 1~9，不能据此放宽按年上限；按年包周期按 1~3 核对，`Year` 周期下大于 3 的时长不合法，不要套用按月的 1~9。
- `AutoPay` 官方描述为**到期是否自动续费**，Boolean，取值 `true`（默认值）、`false`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)），即默认开启到期自动续费，不要以为默认关闭；不希望自动续费时显式写 `false`。schema 英文摘要提及自动支付的账户前提但被截断，不据此推断余额前提，需要确切前提时查官方文档。
- 可选属性只在确实需要对应能力或条件必填时写入，不要为了“补全”而添加默认值；例如未选择包年包月时不主动写 `ChargeType=PostPaid`，正常删除场景不主动写 `DeletionForce=false`。

## 生命周期与标签

- `DeletionForce` 表示**是否强制删除实例**，默认 `false`（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)）。英文 schema 摘要说明即使实例处于 `START_FAILED` 状态也可强制删除；异常实例需要强制清理时才设 `true`，正常实例不要开启，删除失败排查时先核对该开关。官方摘录未展开其余强制删除语义，不作推断，完整语义以官方文档为准。
- `Tags` 创建时最多 20 个标签（`Length.Max=20`）；列表项为对象，路径形如 `Properties.Tags[i].Key` 与 `Properties.Tags[i].Value`，不要按 API/SDK 标签参数推断 ROS 层级。子字段约束（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)）：
  - `Key`：必填 String，长度 1~128 个字符。
  - `Value`：可选 String，长度 0~128 个字符（允许空字符串）。
  - 键与值均不得以 `aliyun` 或 `acs:` 开头，不得包含 `http://` 或 `https://`。批量套用企业标签规范前逐项核对长度、保留前缀与 URL 片段，使用了这些前缀或 URL 的标签须先调整。
  - 官方属性表标注 `Tags` 列表允许更新，`Key`、`Value` 子字段不允许更新。

## 返回值边界（Fn::GetAtt）

实例资源可输出：`Arn`、`EgressIpv6Enable`、`InstanceId`、`InstanceType`、`InternetEgressAddress`、`SupportIpv6`、`VpcEgressAddress`、`VpcIntranetEnable`、`VpcSlbIntranetEnable`。

- `InstanceId` 最常用，最短写法为 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}`，可用于栈输出或作为数据源查询条件；同栈创建后读取实例配置时，把数据源 `InstanceId` 指向该返回值，形成先创建后查询的隐式依赖（见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)）。
- `Arn` 只有实例资源返回，数据源没有。
- 实例资源不返回 `InstanceName`、`HttpsPolicy`、`ZoneId`、`InstanceSpec`、`AclId` 等；这些要么是写入的输入属性，要么经数据源读取。`InstanceType` 是只读输出属性，不能当输入写入。

## 核对与易错边界

- 四项必填属性齐全；`HttpsPolicy`、`ChargeType`、`PricingCycle` 取值在官方枚举或 `AllowedValues` 内；`PrePaid` 已配置 `PricingCycle`；`InstanceName` 的长度与字符、`Duration` 与计费周期的匹配、`Tags` 的数量与键值约束按上文逐项核对。
- `Fn::GetAtt` 的第二元素必须属于实例资源返回值列表；取 `AclId` 等数据源独有字段会失败，归属对比见[查询已有网关实例](knowledge://clouds/aliyun/products/apigateway/query-instance.md)。
- 命名约束、`Duration` 两个周期分支、`Tags` 子字段、`AutoPay` 与 `DeletionForce` 的含义和默认值已按官方资源正文核实；仍被截断的英文 schema 描述（如 `AutoPay` 的账户前提）使用前查[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991)或 `GetResourceType`，不得虚构取值。
- 本页是已核实摘要，不是完整 schema；未列出的字段不代表不存在，追加属性前先查官方 schema。

## 官方来源

- `ALIYUN::ApiGateway::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apigateway-instance#concept-2020991
