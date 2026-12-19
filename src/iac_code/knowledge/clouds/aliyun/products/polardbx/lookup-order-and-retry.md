# PolarDB-X 官方资料核对与未决边界

本页说明本产品知识结论的资料来源、目标环境 schema 核对入口，以及官方摘录未覆盖时的处理方式。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。依据：[PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)、[`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)、[`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)、[`ALIYUN::DRDS::Account` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)。

## 何时采用

- 本地专题未覆盖某字段、条件、返回值或默认值。
- 本地结论与目标环境实际返回值或 schema 冲突。
- 需要确认当前环境是否支持某字段、枚举或返回值。

## 资料与核对入口

- 创建资源字段、枚举、数量上限与允许更新：[`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)。
- 数据源输入、刷新策略与返回属性：[`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)。
- 实例级账号字段、`DbPrivileges` 子属性、允许更新与返回属性：[`ALIYUN::DRDS::Account` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)。
- 产品/实例形态能力：[PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)。
- 目标环境 schema：实时 `GetResourceType`；与官方摘录冲突时保留差异，并以官方资源定义与目标环境结果核对。
- 通用 ROS 参数键与模板结构：[ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。
- **离线或隔离环境**：专题已核实的字段、枚举与返回属性释义足以完成资源选择、绑定与输出判断，不必为确认已收录内容联网。核对顺序与联网边界见下节。

## 核对顺序与联网边界

1. **先本地**：入口选定资源后读对应专题——字段、枚举、必填输入与返回属性释义查[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)，迁移前基线与语义冲突查[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)，垂直拆分库迁入前的权限与清单核对查[既有垂直拆分库迁入前核对](knowledge://clouds/aliyun/products/polardbx/vertical-db-migration-readiness.md)，实例级账号创建前提、绑定与变更逐项判定查[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)，输出误绑定与常见故障排查查[DrdsDB 常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md)。已收录结论直接采用。
2. **再外部**：只有本地未覆盖、与调用方给的信息冲突，或需确认目标环境是否支持某字段/取值时，才查官方资源定义或实时 `GetResourceType`。
3. **解析失败即止**：域名解析失败（`Errno -3`、name resolution）说明当前环境无法解析外网域名，属环境级限制，不是某个 URL 或某种抓取方式的问题。换一种联网方式（文档搜索、网页抓取）、换同站其他 URL 或换关键词，都不构成新的证据来源，直接回到已核实结论。
4. **临时不可用只重试一次**：API 元数据或文档服务返回的非解析失败类临时错误（如 `GetResourceType` 元数据临时不可用），可在短暂等待后对同一调用重试一次；仍失败则按临时失败记录未核实点并回到本地已核实结论，不把资源/API 当作不受支持，也不连续重试、换 URL 或换工具寻找同一证据。
5. **失败不改结论**：联网失败不改写已核实的字段、枚举、必填范围与释义，也不据此放宽取值判断或补猜默认值；把未核实点记下来，待可访问官方资料或目标环境时再核对。
6. **不需要的核对**：为已收录的类型名、必填输入、返回属性名与释义联网“再确认一遍”，或为寻找默认值、相似写法转读其他产品页面，都不会产生新证据。先读本地，再按第 2 步决定是否需要外部核对。
7. **通用模板风格页不是产品证据**：跨产品的 ROS 模板写作约定页给的是风格要求，既不改变本产品 schema，也不构成新增参数键的依据。`Required` 默认与“必填/无默认值”的表达、`NoEcho` 的官方支持类型、List 对应 Json、点名枚举与排列顺序，已在[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)按官方语法核实，离线即可定稿，不必转读风格页复核同一结论；调用方逐项点名参数键时以点名要求与官方 schema 为准，未点名的风格约定不写入。
8. **本目录索引已完整**：建库、只读查库与实例级账号的专题以[产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)的索引为准，不必全库检索同名资源页或模板骨架；模板结构与参数键的完整定义查 [ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。省去重复查阅不等于省去校验，模板自身的解析与逐项约束回读照常执行。

## 未决边界

- 官方摘录未列出的字段、条件或返回值不能推断为不存在或不受支持；保留未核实点并指向官方完整定义。
- 数据源已核实返回清单未列访问地址、端口与实例 ID：这只说明本地无已核实来源，不能推断产品不提供连接信息，也不能用 `Schema`/`InstRole` 顶替；判定步骤与可核实来源见[DrdsDB 常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md)。
- `StorageType`/`SplitMode` 的官方释义已在[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)与[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)核实；返回取值集合、类型、格式与时区未由摘录给出，需查官方返回值说明。
- `RefreshOptions` 官方只定义栈更新时的 `Never`/`Always` 行为；定时刷新、实时同步、栈外事件触发未由摘录给出。
- 账号 `DbPrivileges` 列表整体标“否”而子项 `Privilege` 标“是”：仅改权限取值能否经栈原地生效，官方未说明二者优先关系，需按官方原文与目标环境核对，见[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)。
- 产品层“无损升级”不等于库配置迁移可行；迁移可行性需按数据库管理/迁移资料与目标环境核实。

## 容易踩什么坑

- 把 DRDS 历史标识当独立产品目录：ROS 类型名中的 `DRDS` 对应 PolarDB-X 1.0。
- 混用两类资源字段：`RefreshOptions`、`DrdsDatabaseName` 是数据源输入；创建资源没有这两个属性。
- 用 API/SDK 参数或相似字段推断 ROS schema。
- 把在线访问成功当产品可行性验证。
- 把 API 元数据或文档服务的临时不可用当作资源/API 不受支持：临时失败只说明本次未取到证据，官方资源定义仍是可核对依据；按上节记录未核实点，不改写已核实结论。
