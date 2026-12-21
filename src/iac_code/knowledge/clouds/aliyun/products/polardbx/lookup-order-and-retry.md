# PolarDB-X 官方资料核对与未决边界

本页只在入口或专题出现字段缺口、与目标环境冲突或未决点时读取，不是前置遍读页；先按入口选资源与专题，同一缺口无新增条件不重复检索，一次失败不推断不支持。触发条件与资源行路由见[产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。依据：[PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)、[`ALIYUN::PolarDBX::Database` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardbx-database)、[`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)、[`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)、[`DATASOURCE::DRDS::DrdsInstances` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsinstances)、[`ALIYUN::DRDS::Account` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)。

## 资料与核对入口

- 当前 PolarDB-X（2.0）建库字段、`Mode`、库级授权与返回属性：[`ALIYUN::PolarDBX::Database` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardbx-database)。
- DRDS 创建资源字段、枚举、数量上限与允许更新：[`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)。
- 数据源输入、刷新策略与返回属性：[`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)。
- 数据库清单数据源的实例 ID、库名输入、刷新与名称/详情输出：[`DATASOURCE::PolarDBX::Databases` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-polardbx-databases)，操作判定见[数据库清单只读查询决策](knowledge://clouds/aliyun/products/polardbx/database-list-query.md)。
- 既有 2.0 数据库配置迁移的决策先后、不可更新项停手、可更新项归属核实与旧库保护：[2.0 既有数据库配置迁移与旧库保护](knowledge://clouds/aliyun/products/polardbx/database-existing-config-migration.md)。
- 实例清单数据源的共享/专享筛选、描述与资源组条件、刷新与 ID/详情输出：[`DATASOURCE::DRDS::DrdsInstances` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsinstances)，操作判定见[DRDS 实例清单只读查询决策](knowledge://clouds/aliyun/products/polardbx/instance-list-query.md)。
- 实例主从角色与 `DrdsInstanceId`/带限定词 ID 误用：先读[实例主从角色与 ID 选择排查](knowledge://clouds/aliyun/products/polardbx/instance-role-id-troubleshooting.md)；官方角色释义与停手条件已收录，症状未带来字段缺口、取值冲突或目标环境差异时不另行检索。
- 实例级账号字段、`DbPrivileges` 子属性、允许更新与返回属性：[`ALIYUN::DRDS::Account` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)。
- 产品/实例形态能力：[PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)。
- 目标环境 schema：实时 `GetResourceType`；与官方摘录冲突时保留差异，并以官方资源定义与目标环境结果核对。

## 核对顺序与未决处理

1. **先选资源与专题**：按产品入口资源行进入唯一命中专题；已收录并标明官方来源的字段、枚举与返回属性可直接采用。官方 URL 记录出处，不是必须先访问网络的复验步骤；与调用需求无冲突时不重复发起文档检索，也不按类型名全库检索。
2. **再核官方或目标环境**：本地未覆盖、与目标环境实际返回冲突，或需确认当前环境是否支持某字段/取值时，查官方资源定义或实时 `GetResourceType`；同一缺口无新增条件不重复查，一次失败保留未决点。出现输入参数问题时，先逐个资源核对调用方明确绑定、其余参数命名规则和下游引用，并检查是否误用另一资源输入；出现类型或输出错误时，先核对创建资源与只读查询各自支持的返回属性，再查对应官方定义。实例、数据库与账号的存在性、归属和同名冲突向控制台或管理该对象的栈核实；2.0 既有库配置迁移先按专题判定拟改项可更新性：命中不可更新项即停手，不进入归属核实或清单查询；仅剩可更新项才核实归属，也不用清单命中代替归属证据，不为归属重复检索。
3. **证据不足即保留未决点**：不改写已核实的字段、枚举、必填范围与释义，不放宽校验、不补猜默认值，也不把资料缺失或一次检索失败当作资源或 API 不受支持；待官方资料或目标环境可核对时再确认。

## 未决边界

- 官方摘录未列出的字段、条件或返回值不能推断为不存在或不受支持；保留未核实点并指向官方完整定义。
- 数据源已核实返回清单未列访问地址、端口与实例 ID：这只说明本地无已核实来源，不能推断产品不提供连接信息，也不能用 `Schema`/`InstRole` 顶替。
- `StorageType`/`SplitMode` 的官方释义已核实；返回取值集合、类型、格式与时区未由摘录给出，需查官方返回值说明。
- `DATASOURCE::PolarDBX::Databases` 的 `PolarDBXDatabaseName` 过滤、空结果、排序与分页行为，以及详情列表内字段的结构和完整语义，官方摘录未说明；需查官方定义与目标环境 schema，不据属性名推断。
- `DATASOURCE::DRDS::DrdsInstances` 的 `Description` 匹配方式、空结果/排序/分页、多项命中时的选择规则，以及 `Vips` 的内部结构，官方摘录未说明；需查官方完整定义与目标环境，不据属性名推断。
- `RefreshOptions` 官方只定义栈更新时的 `Never`/`Always` 行为；定时刷新、实时同步、栈外事件触发未由摘录给出。
- 账号 `DbPrivileges` 列表整体标“否”而子项 `Privilege` 标“是”：仅改权限取值能否经栈原地生效，官方未说明二者优先关系，需按官方原文与目标环境核对。
- 账号环境侧行为：实例与授权目标库的存在性、既有同名账号会被导入还是冲突失败、权限取值的组合与包含关系，官方资源正文未说明；失败分流与停手条件见[实例级账号常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/account-troubleshooting.md)。
- `ALIYUN::PolarDBX::Database` 的 `Accounts` 账号归属表述（“新创建的账号”还是“已有账号”）与省略 `Mode` 时的默认模式均未决，不推断；影响范围与停手条件见[建库模式与账号授权选型](knowledge://clouds/aliyun/products/polardbx/database-mode-selection.md)。
- 产品层“无损升级”不等于库配置迁移可行；迁移可行性需按数据库管理/迁移资料与目标环境核实。
- 官方资源定义未给出既有 2.0 数据库导入/接管或数据迁移结果；同名建库声明不是接管，需按[2.0 既有数据库配置迁移与旧库保护](knowledge://clouds/aliyun/products/polardbx/database-existing-config-migration.md)先判不可更新项停手、再核归属。

## 容易踩什么坑

- 把 DRDS 历史标识当独立产品目录：ROS 类型名中的 `DRDS` 对应 PolarDB-X 1.0。
- 混用两类 DrdsDB 字段：`RefreshOptions`、`DrdsDatabaseName` 是数据源输入；创建资源没有这两个属性。
- 混用实例清单的输入与返回 `Type`：输入筛选是 `"0"`/`"1"`，返回详情是 `PUBLIC`/`PRIVATE`，不能互相回填。
- 把数据源逻辑 ID、类型名或自造名当 `Fn::GetAtt` 返回属性；返回属性名以官方返回值说明为准。
- 用 API/SDK 参数或相似字段推断 ROS schema。
- 把文档示例或资料可访问当产品可行性验证。
- 把资料缺失、摘录不完整、目标环境差异或一次检索失败当作资源/API 不受支持；按上节记录未核实点，不改写已核实结论。
- 把官方 URL 当必须先联网复验；本地专题已覆盖且无冲突时直接采用，缺口或冲突才进入官方与目标环境核对。

返回 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。
