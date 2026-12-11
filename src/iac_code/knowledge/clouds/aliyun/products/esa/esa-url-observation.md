# 页面 URL 观测

产品入口与资源选型见 [ESA 产品入口](knowledge://clouds/aliyun/products/esa/esa.md)。本专题覆盖 `ALIYUN::ESA::UrlObservation`（为站点下待监测页面 URL 创建观测配置）的操作决策。

## 何时采用

- 需要监测已接入 ESA 站点的页面 URL 时独立声明，面向“已确定的 ESA 站点 + 待监测页面 URL”，必填 `SdkType`、`SiteId`、`Url` 三项齐全即可。
- `SdkType` 为 SDK 接入方式，AllowedValues 为 `automatic`（自动接入）、`manual`（手动接入），不得写入其他取值或大小写变体。两种模式的具体行为差异与配套步骤摘要未给出，不得据此推断部署能力或云端结果，涉及模式差异时核对官方文档。
- `automatic` 与 `manual` 是否各自附带额外必填字段，以及观测频率、告警等配置项，摘要均未列出，不得推断或类比同类监控产品补齐；任务必需时用 `GetResourceType` 查询 `ALIYUN::ESA::UrlObservation` 官方 schema，无法确认则不写入并说明。

## 依赖与取值边界

- `SiteId` 为 ESA 站点标识（integer），模板侧由 `Number` 参数传入，不是 `String`，不得因实参形似数字字符串而改声明为 `String`。站点须先存在，但站点的 ROS 资源类型、创建接口或存在性校验方式摘要未给出，不得凭产品名或 API 名虚构站点资源及其 `Ref` / `Fn::GetAtt` 引用；默认由调用方提供站点 ID，确需同栈创建站点时先查官方 ROS 资源目录确认类型与可用输出。
- `Url` 为待监测页面 URL，摘要未给出长度、协议、格式或是否须属于该站点的约束，实参由调用方按官方 schema 提供，不得自行补全协议、路径或查询串。
- 与 `Kv`、`KvNamespace`、`Page`、`CustomList` 无已核实的属性级依赖或固有创建顺序，可独立声明。同一站点下多个页面 URL 的观测可声明多个资源，各自写自己的 `SiteId`、`Url`、`SdkType`，输出按资源归属分别取各自的 `ConfigId`；同一 URL 重复观测的冲突、去重或覆盖行为摘要未给出，不得推断。

## 易错点

- 可写属性仅 `SdkType`、`SiteId`、`Url` 三项，属性名逐字（`SiteId` 不是 `SiteID`）；不得写入 `ConfigId`、`SdkMode`、`MonitorUrl` 等未列出属性，也不得凭记忆或 API/SDK 入参名推断替代写法，schema 查询失败时不得猜测属性名。
- 已列输出属性为 `ConfigId`、`SdkType`、`Url`。`ConfigId` 为观测配置标识，仅输出，不得写入 `Properties`；`SdkType`、`Url` 既是可写属性也是输出属性，输入约束与输出语义分别理解。
- `Fn::GetAtt` 不得跨资源取 `ConfigId`，也不得把参数或伪参数当作被取属性的资源；`Ref` 该资源返回值语义摘要未给出，以官方文档为准。

## 在既有模板中最小化新增观测

- 只增不改：仅新增观测资源条目及其所需参数与输出；既有资源的 `Type`、`Properties`、`Condition`、`DependsOn`、字面量取值与既有参数、输出、条件定义逐字保留，不顺手改名、补可选默认值、重排或删除未被要求触及的内容。
- 新增参数按字段类型声明：`SdkType`、`Url` 对应 `String`，`SiteId` 对应 `Number`；未指定命名时选用不与既有参数冲突的新名，不擅自复用既有参数。
- 引用切换的最小改动：用户要求把既有属性改为引用另一已声明参数时，只替换该处引用表达式，目标参数须已声明且类型匹配（string 属性配 `String`、integer 属性配 `Number`）；被替换下来的原参数保留声明与既有元数据，除非用户明确要求删除；不因此新增参数、输出或条件。
- 条件解耦：既有资源已带 `Condition` 时保持原样；新增资源是否携带 `Condition` 按用户要求决定，需要新增条件时在 `Conditions` 中追加，不改写既有条件的名称、函数与操作数顺序。

## 模板静态核对

- 必填三项齐全且只写这三个可写属性；字面量 `SdkType` 在 `automatic`/`manual` 内；`SiteId` 为整数字面量或 `Ref` 已声明的 `Number` 参数，指向调用方提供的站点 ID 或经官方核实的站点资源输出。
- `Fn::GetAtt` 只取 `ConfigId`、`SdkType`、`Url`，且被取属性的资源是该观测资源自身的逻辑 ID；新增输出不改动既有输出。
- 离线校验只覆盖语法与结构，不证明站点存在性、URL 可观测性、配额、权限与云端创建结果。

官方完整定义与可运行示例：[ALIYUN::ESA::UrlObservation](https://help.aliyun.com/zh/ros/developer-reference/aliyun-esa-urlobservation)。
