# PolarDB-X 官方资料核对与未决边界

本页是本产品专题的资料核对、冲突处理与重试边界：本地未覆盖、与调用方信息冲突、需确认目标环境 schema，或外部资料临时不可用时才读。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。依据：[PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)、[`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)、[`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)、[`ALIYUN::DRDS::Account` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)。

## 直达分支索引

| 问题 | 先读 |
| --- | --- |
| 产品/实例形态、升级或资源选择未定 | [产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md) |
| 建库字段、数据源输入、返回属性、参数绑定 | [能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md) |
| 新库水平/垂直拆分与数量上限 | [拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md) |
| 栈外既有库配置迁移、接管判定与旧库保护（先入口行定分支，再读该页四步速查） | [既有库配置迁移决策顺序与旧库保护](knowledge://clouds/aliyun/products/polardbx/database-existing-migration.md) |
| 只读基线与 `StorageType`/`SplitMode` 释义冲突 | [迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md) |
| 既有垂直拆分库权限与清单 | [垂直拆分迁入前核对](knowledge://clouds/aliyun/products/polardbx/vertical-db-migration-readiness.md) |
| 既有库属性变更可行性 | [变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md) |
| 实例级账号创建、变更或既有账号迁入 | [账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md) / [既有账号配置迁移与旧账号保护](knowledge://clouds/aliyun/products/polardbx/account-existing-migration.md) |
| 账号栈操作失败、更新不生效，判重试还是停手（先判来源与阶段，再按现象直达单行） | [实例级账号常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/account-troubleshooting.md) |
| 建库/查库的输出误绑定、输入参数或类型/输出错误 | [DrdsDB 常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md) |
| 账号侧误用另一资源输入、类型或输出错误 | [实例级账号常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/account-troubleshooting.md)的甲类绑定与输出行；字段与返回清单见[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md) |
| 创建后查询与依赖 | [创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md) |

命中后先读对应专题并直接采用已核实结论；本页不是前置遍读页，不为确认已收录内容重复读取专题或联网。

## 何时采用

- 本地专题未覆盖某字段、条件、返回值或默认值。
- 本地结论与目标环境实际返回值或 schema 冲突。
- 需要确认当前环境是否支持某字段、枚举或返回值。
- 官方资料或 API 元数据出现临时不可用，需要决定是否重试。

## 资料与核对入口

- 创建资源字段、枚举、数量上限与允许更新：[`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)。
- 数据源输入、刷新策略与返回属性：[`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)。
- 实例级账号字段、`DbPrivileges` 子属性、允许更新与返回属性：[`ALIYUN::DRDS::Account` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)。
- 产品/实例形态能力：[PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)。
- 目标环境 schema：实时 `GetResourceType`；与官方摘录冲突时保留差异，并以官方资源定义与目标环境结果核对。
- 通用 ROS 参数键与模板结构：[ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。

## 核对顺序与联网边界

1. **先本地**：先按产品入口命中行与关键约束，未覆盖才按“直达分支索引”读一个对应专题；已收录结论直接采用，不重复读取同一专题，也不为已收录结论联网。
2. **再外部**：只有本地未覆盖、与调用方信息冲突，或需确认目标环境是否支持某字段/取值时，才查官方资源定义或实时 `GetResourceType`。
3. **解析失败即止**：域名解析失败（如 `Errno -3`、name resolution）说明当前环境无法解析外网域名，属环境级限制。换联网方式、换同站 URL 或换关键词不构成新证据，直接回到已核实结论。
4. **临时不可用只重试一次**：API 元数据或文档服务返回非解析失败的临时错误时，短暂等待后对同一调用重试一次；仍失败则记录未核实点并回到本地已核实结论。不连续重试、不换 URL 或换工具寻找同一证据，也不把临时失败当资源/API 不受支持。
5. **失败不改结论**：联网或元数据失败不改写已核实的字段、枚举、必填范围与释义，不放宽校验、不补猜默认值；待可访问官方资料或目标环境时再核对。
6. **通用模板风格页不是产品证据**：跨产品 ROS 模板写作约定不改变本产品 schema，也不构成新增参数键依据。`Required` 默认、`NoEcho` 支持类型、List 对应 Json、点名枚举与排列顺序已在[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)核实。
7. **本目录索引完整**：建库、只读查库与实例级账号专题以[产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)索引为准，不必全库检索同名资源页或模板骨架，也不用 `grep`/`list_files` 扫 `knowledge://` 枚举或确认页面存在（只返回入口已索引的路径）；入口索引即专题全集，专题按完整 `knowledge://` 路径用 `read_file` 直读；`knowledge://` 不是文件系统路径，用 shell `ls`/`find`/`grep` 定位知识库目录或在工作区外检索资源页会越界失败，直接改用入口索引与 `read_file`，不换关键词重试同一检索。

## 未决边界

- 官方摘录未列出的字段、条件或返回值不能推断为不存在或不受支持；保留未核实点并指向官方完整定义。
- 数据源已核实返回清单未列访问地址、端口与实例 ID：这只说明本地无已核实来源，不能推断产品不提供连接信息，也不能用 `Schema`/`InstRole` 顶替。
- `StorageType`/`SplitMode` 的官方释义已核实；返回取值集合、类型、格式与时区未由摘录给出，需查官方返回值说明。
- `RefreshOptions` 官方只定义栈更新时的 `Never`/`Always` 行为；定时刷新、实时同步、栈外事件触发未由摘录给出。
- 账号 `DbPrivileges` 列表整体标“否”而子项 `Privilege` 标“是”：仅改权限取值能否经栈原地生效，官方未说明二者优先关系，需按官方原文与目标环境核对。
- 账号环境侧行为：实例与授权目标库的存在性、既有同名账号会被导入还是冲突失败、权限取值的组合与包含关系，官方资源正文未说明；失败分流与停手条件见[实例级账号常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/account-troubleshooting.md)。
- 产品层“无损升级”不等于库配置迁移可行；迁移可行性需按数据库管理/迁移资料与目标环境核实。

## 容易踩什么坑

- 把 DRDS 历史标识当独立产品目录：ROS 类型名中的 `DRDS` 对应 PolarDB-X 1.0。
- 混用两类 DrdsDB 字段：`RefreshOptions`、`DrdsDatabaseName` 是数据源输入；创建资源没有这两个属性。
- 用 API/SDK 参数或相似字段推断 ROS schema。
- 把在线访问成功当产品可行性验证。
- 把 `knowledge://` 当本地路径用 shell 查找，或为已收录结论反复抓取官方页。
- 把 API 元数据或文档服务临时不可用当作资源/API 不受支持；按上节记录未核实点，不改写已核实结论。

返回 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。
