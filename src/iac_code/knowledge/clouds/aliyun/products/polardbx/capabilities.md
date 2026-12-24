# PolarDB-X 数据库能力与 Schema 边界

本页给 `ALIYUN::DRDS::DrdsDB` 与 `DATASOURCE::DRDS::DrdsDB` 的字段、类型、枚举、数量上限和返回值边界，供入口完成资源选择后按需读取。清单已逐项核对官方摘录：创建资源收录属性表全部 10 个属性，数据源收录 2 个输入与 6 个已核实返回属性；摘录标注不完整处以 [`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) 与 [`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb) 为准。未收录、冲突或需核对目标环境 schema 时查官方资源定义。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。

## 字段类型与必填范围

- **必填范围**：创建资源 `ALIYUN::DRDS::DrdsDB` 唯一必填字段是 `DrdsInstanceId`；数据源 `DATASOURCE::DRDS::DrdsDB` 唯一必填输入是 `DrdsDatabaseName`。其余字段按业务需要与拆分条件写入，schema 可选不等于所有拆分场景都可省略。
- **类型**：`DrdsInstanceId`、`DbName`、`DrdsDatabaseName`、`RefreshOptions` 为 String，`DbInstanceIsCreating` 为 Boolean，`InstDbName`、`RdsInstance` 为 List，列表内容按官方结构逐项核对。
- **逐属性绑定**：每个属性的取值来自与之一一对应的输入，不借用另一资源的输入；创建侧库名是 `DbName`，数据源查询条件是 `DrdsDatabaseName`，两者不能互相替代。业务/生命周期开关只作 `Condition` 或输出条件，不作属性取值来源。
- **账号资源另有边界**：`ALIYUN::DRDS::Account` 的字段、必填范围与变更判定以[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)为准，不套用本页两个 DrdsDB 资源的“唯一必填字段”结论。
- **报错分流**：建库与只读查库的输入、类型或输出错误见[DrdsDB 常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md)；实例级账号见[实例级账号常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/account-troubleshooting.md)的甲类绑定与输出行。

## 绑定前核对清单

- 创建：必填 `DrdsInstanceId` 已给；`Type` 与专属字段一致、两组专属字段不混用（`HORIZONTAL` 配 `RdsInstance`，`VERTICAL` 配 `InstDbName`＋`AccountName`，后者是垂直拆分前提、不可省略）；`RdsInstance`/`InstDbName` 长度 1–5；建库资源没有 `Fn::GetAtt` 返回属性。未点名且当前拆分场景不要求的可选字段（另一场景专属字段、`Encode`、`Password`）不补齐；拆分未定或互斥冲突见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)。
- 创建后查询：查询 `DrdsDatabaseName` 与创建 `DbName` 引用同一参数或同一可核实来源，且查询显式 `DependsOn` 创建资源（或等效引用依赖）；库名相同本身不保证执行顺序。
- 只读：库名已知，必填输入只有 `DrdsDatabaseName`，无实例 ID 输入。数据源与其他 ROS 资源同构（`Resources` 下 `Type` + `Properties`），输出经 `Fn::GetAtt` 读该资源返回属性，不用输入参数回显。调用方用中文描述属性时按下方语义表对应已核实属性名（数据库名称 → `DrdsDatabaseName`）。

## 创建资源的输入边界

`ALIYUN::DRDS::DrdsDB` 只在已有实例上创建数据库对象，不创建实例、账号、网络或底层存储：

- **对象定位**：`DrdsInstanceId` 为 String、必填，指向已存在的 PolarDB-X/DRDS 实例；`DbName` 为 String、可选，是数据库名。业务需要库名或创建后要按库名查询时显式约定，不靠实例 ID 或底层 RDS ID 推导。
- **通用输入**：`DbInstType` 为 String，官方枚举 `RDS`、`POLARDB`，表示数据库使用的存储实例类型，不是标准版/企业版或升级状态；`DbInstanceIsCreating` 为 Boolean，表示建库所涉及的 RDS 是否正在创建中，不替代存储资源存在性判断，按同栈新建/复用已就绪分场景取 `true`/`false` 且不可经栈更新改值，见[建库时序标志取值](knowledge://clouds/aliyun/products/polardbx/database-creation-timing.md)；`Encode` 为 String，官方摘要未给出完整取值；`Password` 为 String，是数据库实例登录密码。
- **拆分输入**：`Type` 为 String，官方枚举 `HORIZONTAL`、`VERTICAL`，仅表示新库的水平/垂直拆分方式。`RdsInstance` 为 List，官方长度约束为 1–5，仅在水平拆分使用；`InstDbName` 为 List，官方长度约束为 1–5，仅在垂直拆分使用，每项必含 String 子字段 `DbInstanceId` 与 List 子字段 `ShardDbName`，单实例最多 5 个库；`AccountName` 为 String，仅在垂直拆分使用，账号须对所有相关 RDS 数据库具备访问权限。
- 官方属性表把创建资源全部 10 个属性（及 `InstDbName` 的 `ShardDbName`、`DbInstanceId` 子属性）逐项标为“允许更新：否”。既有库变更诉求见[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)，先判定并选替代路径；目标环境差异以实时 `GetResourceType` 与官方定义为准。

枚举与长度是资源层 schema 约束，由 ROS 在资源属性处校验（数据源 `RefreshOptions` 同理）；在输入侧再限制取值不改变资源层约束，也不放宽官方枚举。拆分场景的业务判别见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)。

## 数据源输入与返回属性

`DATASOURCE::DRDS::DrdsDB` 只读查询既有数据库：

- 必填输入 `DrdsDatabaseName` 为 String，是要查询的数据库名；可选输入 `RefreshOptions` 为 String，完整枚举为 `Never`（默认值）、`Always`，决定栈更新时是否重新查询数据源。两个输入的“允许更新”均为“是”，但允许更新不等于更新会重新查询；刷新取值判定与更新后输出复核见[只读查询刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)。取值可由外部输入传入 `Always`/`Never`，参数化不改变刷新语义。
- 已核实可用 `Fn::GetAtt` 获取的属性及官方返回值说明的一句话语义：`DrdsDatabaseName` 数据库名称；`StorageType` 数据库拆分模式；`SplitMode` 数据库类型；`InstRole` 实例角色；`Schema` 系统为拆分后的数据库分配的 Schema ID；`CreateTime` 数据库创建时间。输出误绑定判定见[DrdsDB 常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md)。
- 返回属性名与直觉相反：官方把 `StorageType` 释为数据库拆分模式、`SplitMode` 释为数据库类型，不按属性名猜义，也不互换二者；迁移前基线核对见[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)。官方摘录未给出返回属性的类型与更完整语义；需类型转换、数值运算或完整语义时查[`DATASOURCE::DRDS::DrdsDB` 官方返回值说明](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)，不据属性名推断。
- 输入 `DrdsDatabaseName` 与返回属性 `DrdsDatabaseName` 同名不同义：前者是查询条件，后者是查询结果。输出库名时读取返回属性，不用输入参数替代资源返回值。

`ALIYUN::DRDS::DrdsDB` 的官方资源正文返回值一节标明 `Fn::GetAtt` 为无：建库资源不提供可引用的返回属性。需要数据库属性时，先完成创建，再按同一库名使用数据源并建立依赖；不要把数据源属性清单套用到建库资源。

## 容易踩坑

- `DrdsInstanceId`、`DrdsDatabaseName` 和底层 RDS 实例 ID 分别指向不同对象，不能互相替代。
- 不要为“限定实例”向数据源添加 `DrdsInstanceId` 等未核实字段，也不要凭 API/SDK 参数推断 ROS 属性。
- 透明分布式、默认主键拆分、标准版/企业版等产品形态词不是 DrdsDB 字段或取值；层级分界见[产品形态选择与数据库操作前置判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)。
- schema 标为可选不等于所有拆分场景均可省略；先按拆分场景核对条件字段。本页未收录的字段、条件或返回值不能推断为不存在或不受支持，需查官方资源定义。
- 与本页摘录冲突或需核对目标环境 schema 时，用实时 `GetResourceType` 与官方资源文档复核；已核实的字段与释义足以完成选择、绑定与输出判断。核实不到时保留未决点，不改写已核实结论，见[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)。
