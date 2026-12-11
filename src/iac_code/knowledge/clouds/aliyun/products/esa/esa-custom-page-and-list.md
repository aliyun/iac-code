# 自定义响应页面与自定义列表

产品入口与资源选型见 [ESA 产品入口](knowledge://clouds/aliyun/products/esa/esa.md)。本专题覆盖 `ALIYUN::ESA::Page`（自定义响应页面）与 `ALIYUN::ESA::CustomList`（自定义列表）的操作决策。

## 何时采用

- 需要边缘返回自制响应页面（如安全拦截后的提示页）：声明 `ALIYUN::ESA::Page`，可独立创建，无已核实的外部前置资源。
- 需要维护 host/IP/ASN 类别的自定义名单：声明 `ALIYUN::ESA::CustomList`，可独立创建；摘要未列出站点、命名空间等前置依赖属性，不得虚构 `SiteId` 等未列出属性。列表被其他资源或规则引用的方式摘要未覆盖，使用前核对官方文档。
- 两者相互独立，与 KV 链路（`KvNamespace`、`Kv`）也无已核实的属性级依赖或固有创建顺序，可在同一模板独立声明，不要虚构跨资源 `Ref` 依赖。

## Page 的关键配置决策

- 必填 `ContentType`、`PageName`。`ContentType` 即 HTTP 头中的 Content-Type，AllowedValues 为 `text/html`、`application/json`，不得写入其他取值。
- `Content` 可选，须为 Base64 编码字符串，不能直接写原始 HTML；官方示例 `PGh0bWw+aGVsbG8gcGFnZTwvaHRtbD4=` 解码为 `<html>hello page</html>`。`Description` 可选，仅在用户要求时写入。
- `Kind`、`PageId`、`UpdateTime` 只出现在输出属性列表，未列为可写属性，不得写入 `Properties`；如业务需要将其作为输入，先核对官方 schema。已列输出属性为 `Content`、`ContentType`、`Description`、`Kind`、`PageId`、`PageName`、`UpdateTime`，`PageId` 为页面标识，常用于 `Outputs`。

## CustomList 的关键配置决策

- 必填 `Items`、`Kind`、`ListName`。`Kind` 为列表类别，AllowedValues 为 `host`、`ip`、`asn`，不得写入其他取值。
- `Items` 为 list 类型，长度约束 0–500 个条目；摘要未给出列表项的元素类型、内部结构及条目与 `Kind` 的匹配规则，写入具体条目前核对官方 schema，不得凭字段名或 API/SDK 参数推断列表项字段。
- `Items` 经参数传入时用 `Json` 类型参数（不是 `String` 或 `CommaDelimitedList`），实参须为合法 JSON 数组；`Kind`、`ListName` 用 `String` 参数。`NoEcho` 仅按用户明确要求对指定参数设置（通用 ROS 语义为查询接口不回显该参数值），属任务层模板做法，不是产品强制约束，也不得自行给其他参数添加。
- `ListId`、`UpdateTime` 仅输出，不得写入 `Properties`；`Description`、`Items`、`Kind`、`ListName` 既是可写属性也是输出属性，输入约束与输出语义分别理解。已列输出属性为 `Description`、`Items`、`Kind`、`ListId`、`ListName`、`UpdateTime`，`ListId` 为列表标识，常用于 `Outputs`。

## 模板静态核对

- 必填属性齐全、属性名逐字；字面量 `ContentType`、`Kind` 在各自枚举内；`Items` 为字面量数组时元素数在 0–500 之间，经参数传入时核对该参数 `Type` 为 `Json`；提供的 `Content` 为合法 Base64。
- `Ref` 目标为已声明参数、资源或支持的伪参数；`Fn::GetAtt` 只取该资源自身的已列输出属性，输出实际取值取决于云端创建结果，离线校验只核对表达式合法性。
- 按环境/模式条件创建属任务级模板要求（`Conditions` 与资源/输出上的 `Condition`，通用规则见 [ROS 模板通用指南](knowledge://clouds/aliyun/products/ros/ros-template.md)），不是这两类资源的产品级前置条件。
- 离线校验不证明页面或列表的云端创建结果与运行时行为。

官方完整定义与可运行示例：[ALIYUN::ESA::Page](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-page)、[ALIYUN::ESA::CustomList](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-customlist)。
