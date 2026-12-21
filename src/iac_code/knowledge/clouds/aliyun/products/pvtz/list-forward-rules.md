# 查询转发规则列表（DATASOURCE::PVTZ::Rules）

返回[云解析 PrivateZone 入口](knowledge://clouds/aliyun/products/pvtz/pvtz.md)。

## 何时采用

`DATASOURCE::PVTZ::Rules` 用于获取转发规则列表（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rules)）。适用同一模板按环境条件决定是否只读盘点某出站终端节点下已有转发规则，并把规则 ID 清单（`RuleIds`）或详情列表（`Rules`）交给 `Outputs`、下游资源或后续流程的场景。规则本身可由栈外流程、原栈或本栈先行维护；本数据源只读取当前结果，不创建、不修改、不接管规则生命周期。

- **与单条查询分工**：已确定具体规则 ID、只读这一条规则的详情属性，用 `DATASOURCE::PVTZ::Rule`（[单条查询专题](knowledge://clouds/aliyun/products/pvtz/query-forward-rule.md)）；不知道规则 ID、要按出站终端节点取清单或详情列表才用本资源。两者不能互相替代：本资源没有 `RuleId` 输入，单条数据源没有 `EndpointId` 输入。
- **与创建资源分工**：随栈创建、更新转发配置用 `ALIYUN::PVTZ::Rule`（[创建专题](knowledge://clouds/aliyun/products/pvtz/create-forward-rule.md)）。本资源只读；`RefreshOptions: Always` 只重读，不改变规则本身，也不补设生效范围。
- **与栈外 API 分工**：在资源栈之外核对现网规则现状，用只读 API [DescribeResolverRules](https://help.aliyun.com/zh/dns/api-pvtz-2018-01-01-describeresolverrules)；其请求与返回字段名和 ROS 不通用。栈内引用与输出仍用本数据源。

## 依赖与输入

官方定义的可写输入只有两项，均为 String、可选、允许更新：

- `EndpointId`：出站终端节点 ID，不是规则 ID、域名、业务开关或转发目标。拿到明确端点 ID 时显式传入，把查询范围收敛到该端点下的转发规则；来源可为外部参数，或同栈 `ALIYUN::PVTZ::Rule` 的 `Fn::GetAtt` 输出（创建顺序见创建专题）。经参数传入时端点存在性由调用方保证；绑定错端点可能得到错误范围的清单。**官方定义未说明省略该输入后的查询范围**，不能默认全量、全库或当前账号；确需省略时，先用官方资源定义或产品查询入口核对实际范围。
- `RefreshOptions`：取值 `Never`（默认值）、`Always`。省略或 `Never` 时资源栈更新不刷新数据源，栈外新增、删除或修改规则不会进入既有输出的列表；`Always` 才在每次资源栈更新时重读列表现状。官方把作用范围限定为“当资源栈更新时”，`Never` 不等于新增数据源不查询；首次输出以实际读到的结果为准。
- 外部输入经参数传入时不写 `Default` 即必填；`Required`、`AllowedValues`、`NoEcho` 仅按调用方明确点名写入，“必填参数”本身不等于点名 `Required`。
- **同名与混用边界**：`EndpointId` 与创建资源属性同名，但这里只是可选过滤输入，不创建端点、不维护规则；`RuleId`（单条数据源输入）与创建资源的 `ForwardIp`、`RuleName`、`Type`、`ZoneName` 都不是本资源的可写属性，写入会被判为不支持的属性；也不要把业务开关参数当 `EndpointId` 用。
- 修改 `EndpointId` 只是修改查询条件，不是迁移或接管规则。官方定义未单独说明改绑查询条件与 `Never` 组合时的重读行为；需要让输出反映新范围时设为 `Always` 并更新资源栈，再回读输出。

## 条件挂载与输出引用

- 单分支条件启用（如按环境决定是否盘点）时，数据源与直接引用它的 `Outputs` 或下游属性挂同一个已声明 `Condition`：条件命中才查询；条件不命中时本栈不查询、也不产生列表输出。输出无条件硬引用条件化数据源，或资源与输出挂不同条件，都会在未命中时因引用未创建资源而失败。
- 条件只决定是否查询，不改变查询对象、返回结构与刷新策略；条件翻假或移除数据源只是本栈不再查询，不删除现网规则（[数据源资源](https://help.aliyun.com/zh/ros/user-guide/data-source-resources)）。
- 直接引用列表输出的局部片段（逻辑 ID、条件名与输出名均为示意）：

  ```json
  "RuleIdList": {"Condition": "InventoryRules",
    "Value": {"Fn::GetAtt": ["RuleInventory", "RuleIds"]}}
  ```

- 不需要条件开关时，数据源与输出照常无条件声明并引用。双分支“随栈新建/只读复用单条规则”的 `Fn::If` 属性合并只适用单条八项属性，不适用于本资源的列表输出；若同一模板同时存在单条查询与列表查询，`Fn::If` 两侧必须类型、属性名与层级一致，不能把单条八项属性与 `RuleIds`/`Rules` 直接互换（条件编排见[条件化选型专题](knowledge://clouds/aliyun/products/pvtz/conditional-rule-selection.md)）。

## 返回结构与下游消费

`Fn::GetAtt` 只返回两个列表（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rules)）：

- `RuleIds`：转发规则 ID 列表。
- `Rules`：转发规则详情列表。官方返回说明列出的常见子字段包括 `RuleId`、`RuleName`、`Type`、`ForwardIp`（转发目标 IP 地址列表）、`Vpcs`（关联的 VPC 列表）、`ZoneName`、`EndpointId`、`EndpointName`、`CreateTime`；完整字段与嵌套层级以官方定义为准，官方定义未给出 `ForwardIp`、`Vpcs` 子项结构，引用子字段前查官方 schema。

- **按列表消费**：`RuleIds` 是 ID 列表、`Rules` 是对象列表；输出与下游按列表语义处理，不得把整个列表当标量填进只接受 String 的属性。需要取单项时先明确选择依据；官方未说明返回顺序，不要按“第 N 项即目标规则”写死索引。
- **不得套用单条属性名**：本资源没有单条数据源与创建资源那组八项顶层 `Fn::GetAtt` 输出（`CreateTime` 等只是 `Rules` 列表内子字段），也没有名为 `RuleId` 的顶层输出；对单条或创建资源取 `RuleIds`/`Rules` 同样不在其返回值列表内。引用前按各自官方返回值核对。
- **空结果与排序未核实**：官方定义未说明无匹配规则时返回空列表还是报错，也未说明列表排序；不要据此设计重试、分支或转发优先级，先按实际返回或栈外查询确认。

## 刷新与易错边界

- `Always` 的作用点是一次资源栈更新：更新时重新读取列表，直接引用该数据源的输出和下游资源拿到重读后的结果。`Never` 是默认值；栈外新增、删除或修改规则后，未重读的下游会继续使用旧清单。
- `RefreshOptions` 不是持续监听，也不会触发栈外规则自动更新。需要在每次栈更新得到当前清单时用 `Always`；只做一次性输出且不接受栈更新重读时可保持默认。
- 出现输入或输出错误时按顺序核对：先确认 `EndpointId` 是否真是目标出站终端节点 ID；再确认没有把 `RuleId`、创建资源属性或业务开关写成列表输入；然后确认输出属性是 `RuleIds` 或 `Rules`；最后核对下游是否按列表消费以及本次更新是否应刷新。
- 下游拿到旧列表时，先按 `RefreshOptions` 判断本次栈更新是否重读，再核对查询范围与端点，不要据旧输出改规则配置。数据源只读、不接管规则；`Always` 刷新也不改变规则本身。

## 官方来源

- [DATASOURCE::PVTZ::Rules 资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rules)：用途、`EndpointId`/`RefreshOptions` 输入与可更新性、`RuleIds`/`Rules` 返回值及子字段。
- [数据源资源](https://help.aliyun.com/zh/ros/user-guide/data-source-resources)：数据源与普通资源作用不同，引用、依赖、更新功能相同。
- [ROS Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)：条件为真才创建资源，条件与输出挂载的判断依据。
- [DATASOURCE::PVTZ::Rule](https://help.aliyun.com/zh/ros/developer-reference/datasource-pvtz-rule)、[ALIYUN::PVTZ::Rule](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pvtz-rule#concept-3180cf4)：单条查询与创建的输入输出契约。
- [内网域名解析转发管理](https://help.aliyun.com/zh/dns/pvtz-forwarding-management)：出站终端节点与转发规则的产品概念。
