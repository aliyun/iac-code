# PolarDB-X 官方资料核对与未决边界

本页是入口短路判断的兜底核对页，不是前置遍读页；触发条件与资源行路由见[产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。依据：[PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)、[`ALIYUN::PolarDBX::Database` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardbx-database)、[`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)、[`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)、[`ALIYUN::DRDS::Account` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)。

## 资料与核对入口

- 当前 PolarDB-X（2.0）建库字段、`Mode`、库级授权与返回属性：[`ALIYUN::PolarDBX::Database` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-polardbx-database)。
- DRDS 创建资源字段、枚举、数量上限与允许更新：[`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)。
- 数据源输入、刷新策略与返回属性：[`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)。
- 实例级账号字段、`DbPrivileges` 子属性、允许更新与返回属性：[`ALIYUN::DRDS::Account` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)。
- 产品/实例形态能力：[PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)。
- 目标环境 schema：实时 `GetResourceType`；与官方摘录冲突时保留差异，并以官方资源定义与目标环境结果核对。

## 核对顺序与未决处理

1. **先本地**：已收录结论直接采用；未覆盖才读入口资源行指向的一个对应专题。
2. **再官方**：本地未覆盖、与目标环境实际返回冲突，或需确认当前环境是否支持某字段/取值时，查官方资源定义或实时 `GetResourceType`；实例、数据库与账号的存在性、归属和同名冲突向控制台或管理该对象的栈核实。
3. **核实不到即保留未决点**：不改写已核实的字段、枚举、必填范围与释义，不放宽校验、不补猜默认值，也不把资料不可用当作资源或 API 不受支持；待可核对官方资料或目标环境时再确认。

## 未决边界

- 官方摘录未列出的字段、条件或返回值不能推断为不存在或不受支持；保留未核实点并指向官方完整定义。
- 数据源已核实返回清单未列访问地址、端口与实例 ID：这只说明本地无已核实来源，不能推断产品不提供连接信息，也不能用 `Schema`/`InstRole` 顶替。
- `StorageType`/`SplitMode` 的官方释义已核实；返回取值集合、类型、格式与时区未由摘录给出，需查官方返回值说明。
- `RefreshOptions` 官方只定义栈更新时的 `Never`/`Always` 行为；定时刷新、实时同步、栈外事件触发未由摘录给出。
- 账号 `DbPrivileges` 列表整体标“否”而子项 `Privilege` 标“是”：仅改权限取值能否经栈原地生效，官方未说明二者优先关系，需按官方原文与目标环境核对。
- 账号环境侧行为：实例与授权目标库的存在性、既有同名账号会被导入还是冲突失败、权限取值的组合与包含关系，官方资源正文未说明；失败分流与停手条件见[实例级账号常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/account-troubleshooting.md)。
- `ALIYUN::PolarDBX::Database` 的 `Accounts` 账号归属表述（“新创建的账号”还是“已有账号”）与省略 `Mode` 时的默认模式均未决，不推断；影响范围与停手条件见[建库模式与账号授权选型](knowledge://clouds/aliyun/products/polardbx/database-mode-selection.md)。
- 产品层“无损升级”不等于库配置迁移可行；迁移可行性需按数据库管理/迁移资料与目标环境核实。

## 容易踩什么坑

- 把 DRDS 历史标识当独立产品目录：ROS 类型名中的 `DRDS` 对应 PolarDB-X 1.0。
- 混用两类 DrdsDB 字段：`RefreshOptions`、`DrdsDatabaseName` 是数据源输入；创建资源没有这两个属性。
- 用 API/SDK 参数或相似字段推断 ROS schema。
- 把在线访问成功当产品可行性验证。
- 把 API 元数据或文档服务临时不可用当作资源/API 不受支持；按上节记录未核实点，不改写已核实结论。

返回 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。
