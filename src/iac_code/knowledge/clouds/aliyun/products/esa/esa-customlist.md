# 维护 ESA 自定义列表（CustomList）

返回主入口：[边缘安全加速 ESA](knowledge://clouds/aliyun/products/esa/esa.md)。

## 何时采用

需要集中维护可复用的主机名、IP 或 ASN 条目集合、供 ESA 边缘规则（如安全规则）引用时，用 `ALIYUN::ESA::CustomList` 创建自定义列表，列表类别由 `Kind` 限定。资源定义：[ALIYUN::ESA::CustomList](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-customlist)。

## 依赖与资源关系

- 可独立创建：可写属性仅 `Items`、`Kind`、`ListName` 与可选 `Description`，官方定义未列出站点、命名空间等前置依赖属性，不得虚构 `SiteId` 等未列出属性。
- 与 `ALIYUN::ESA::Kv`、`ALIYUN::ESA::Page` 之间无已核实的属性级依赖或固有创建顺序，不要虚构跨资源 `Ref` 依赖。
- 该列表被其他资源或规则引用的方式，官方资料未覆盖，使用前核对 ESA 产品文档。

## 关键配置判断

- `Kind`（string，必填）：列表类别，AllowedValues 为 `host`、`ip`、`asn`，不得写入其他取值；创建后不可修改（官方属性表“允许更新”为否）。类别要在创建前确定；需要换类别时按新建列表规划，不要期望原地更新。
- `Items`（list，必填，允许更新）：字符串数组，0–500 项（官方示例以 `MinLength: 0`、`MaxLength: 500` 约束条目数），空数组合法，可先建空列表再补充条目。条目内容应与所选 `Kind` 类别匹配，但 schema 未给出逐条格式约束，写入前核对 ESA 产品文档，不把它当作 schema 校验规则。这是 `Properties` 下唯一的列表字段，其余为扁平字符串字段。
- `ListName`（string，必填）：自定义列表名称。
- `Description`（string，可选）：列表描述，仅在需要时写入，不主动补齐可选值。
- 传值方式：常见做法是用 `Json` 类型参数传入 `Items` 字符串数组并以 `Ref` 引用（官方示例即此做法），`Kind`、`ListName` 用 `String` 参数；这是模板层做法，不是产品强制约束。

最短局部片段（仅属性部分，引用目标为占位符）：

```json
"Properties": {
  "Items": { "Ref": "<Json 类型条目数组参数>" },
  "Kind": { "Ref": "<列表类别参数>" },
  "ListName": { "Ref": "<列表名称参数>" }
}
```

## 输出与易错边界

- 可用输出属性（经 `Fn::GetAtt` 获取）：`Description`、`Items`、`Kind`、`ListId`、`ListName`、`UpdateTime`。`ListId` 为列表标识，常用于 `Outputs`，如 `{"Fn::GetAtt": ["<资源逻辑 ID>", "ListId"]}`；实际取值取决于云端创建结果。也可在 `Outputs` 中 `Ref` 该资源，返回值语义以官方文档为准。
- `ListId`、`UpdateTime` 只出现在输出属性列表，未列为可写属性，不得写入 `Properties`；`Description`、`Items`、`Kind`、`ListName` 既是可写属性也是输出属性，输入约束与输出语义分别按官方定义理解，不要混淆。
- 离线核对可验证必填属性齐全、字面量 `Kind` 在枚举内、`Items` 为 0–500 项字符串数组、参数类型与引用表达式合法；列表的实际创建结果与云端取值不在离线验证范围内。
