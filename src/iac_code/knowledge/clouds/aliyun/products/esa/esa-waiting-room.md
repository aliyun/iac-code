# 等候室排队规则（WaitingRoomRule）

产品入口与资源选型见 [ESA 产品入口](knowledge://clouds/aliyun/products/esa/esa.md)。本专题覆盖 `ALIYUN::ESA::WaitingRoomRule`（为已有等候室配置边缘排队规则）的操作决策。

## 何时采用

- 大促、抢票等高并发入口场景：站点已接入 ESA、入口流量可能超出源站承载能力、需要在边缘侧排队放行时，声明 `ALIYUN::ESA::WaitingRoomRule` 为已有等候室配置规则。
- 本专题只给出模板选型与静态校验判断；排队容量、放行速率等参数与云端实际排队效果不在核实范围，不写入未经核实的参数取值、产品范围、部署能力或云端结果。

## 依赖与引用关系

- `SiteId`（integer，必填）：已接入 ESA 的站点 ID，官方说明可经 `ListSites` 接口获取；模板侧由 `Number` 参数传入，不是 `String`。
- `WaitingRoomId`（string，必填）：标识一个已存在的等候室。官方摘要提示经等候室列表接口获取，但接口名摘录被截断，准确接口名以官方资源文档为准；等候室的 ROS 资源类型与创建接口摘要未列出，不得虚构等候室资源及其引用，默认由调用方经参数提供，确需同栈创建先查官方 ROS 资源目录。
- 规则必须同时指向站点与等候室，两处引用缺一不可；与 `Kv`、`KvNamespace`、`Page`、`CustomList`、`UrlObservation` 无已核实的属性级依赖。

## 会改变结论的属性判断

- 必填属性（按官方 ROS 属性摘要的冻结结果）：`Rule`、`RuleEnable`、`RuleName`、`SiteId`、`WaitingRoomId`。
- `Rule`：规则内容，即实施的策略或条件表达式；表达式语法摘要未给出，写字面量前核对官方资源文档，模板层只校验其为非空字符串或已声明引用、结构完整。
- `RuleEnable`：规则开关，AllowedValues 为 `on`（开启）、`off`（关闭）。摘要描述称“添加全局配置时无需设置”，与必填标记存在张力；按冻结摘要的必填标记处理，全局配置场景先核对官方 schema。
- `RuleName`：规则名称，用于按等候室 bypass 规则名查询。摘要描述含“optional”字样，与必填标记存在张力；同样按冻结摘要处理，必填性以官方 schema 为最终依据。
- 已列输出属性：`Rule`、`RuleEnable`、`RuleName`、`WaitingRoomRuleId`。`WaitingRoomRuleId` 为规则标识，常用于 `Outputs`（如 `{"Fn::GetAtt": ["<规则资源逻辑 ID>", "WaitingRoomRuleId"]}`）；仅输出属性不得写入 `Properties`。

## 最短局部片段（仅 Properties 体）

```json
{
  "Rule": { "Ref": "RuleContent" },
  "RuleEnable": { "Ref": "RuleSwitch" },
  "RuleName": { "Ref": "RuleName" },
  "SiteId": { "Ref": "SiteId" },
  "WaitingRoomId": { "Ref": "WaitingRoomId" }
}
```

片段中 `RuleContent`、`RuleSwitch`、`RuleName`、`WaitingRoomId` 为 `String` 参数、`SiteId` 为 `Number` 参数，均由调用方提供；参数名仅为占位符，不是命名建议。片段不是完整部署模板，完整属性定义与可运行示例见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-waitingroomrule)。

## 模板静态核对

- 模板 JSON 可解析，资源 `Type` 逐字为 `ALIYUN::ESA::WaitingRoomRule`；五个必填属性齐全、属性名逐字。
- 规则与站点、等候室的引用关系完整：`SiteId`、`WaitingRoomId` 非空且来源合法（已声明参数，或经官方核实的资源输出）；各 `Ref` 目标已声明且类型匹配（`SiteId` 配 `Number`，其余配 `String`）。
- 匹配条件结构完整：`Rule` 为非空字符串或已声明引用，表达式语法以官方文档为准；字面量 `RuleEnable` 在 `on`/`off` 内。
- `Fn::GetAtt` 只取该资源自身的已列输出（`Rule`/`RuleEnable`/`RuleName`/`WaitingRoomRuleId`），`WaitingRoomRuleId` 不得写入 `Properties`。
- 以上均为静态可验证项，不表示已验证云端排队行为、站点或等候室存在性与部署结果。

## 易错边界

- 官方对 `RuleName` 的描述是按“等候室 bypass 规则名”查询，提示该规则服务于等候室的绕过/放行判断；该类型只引用已有等候室（`WaitingRoomId`），官方属性摘要未列出创建等候室、排队容量或放行速率类属性，不得把它当作等候室本身或容量配置使用。命中规则后是放行还是继续排队、`RuleEnable` 开关的作用范围，摘要均未给出，不要凭字段名推断排队行为；据此设计放行策略前核对[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-waitingroomrule)。

官方完整定义与可运行示例：[ALIYUN::ESA::WaitingRoomRule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-waitingroomrule)。
