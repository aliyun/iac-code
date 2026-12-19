# PolarDB-X 数据库能力与 Schema 边界

本页给 `ALIYUN::DRDS::DrdsDB` 与 `DATASOURCE::DRDS::DrdsDB` 的字段、类型、枚举、数量上限和返回值边界，供入口完成资源选择后按需读取。清单已逐项核对官方摘录：创建资源收录属性表全部 10 个属性，数据源收录 2 个输入与 6 个已核实返回属性；摘录标注不完整处以 [`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) 与 [`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb) 为准。未收录、冲突或需核对目标环境 schema 时查官方资源定义。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。

## 参数绑定与元数据边界

参数绑定、命名、类型与参数键的通用规则以本页为准，适用于本目录各 DRDS 资源；`ALIYUN::DRDS::Account` 的字段、必填范围与变更判定以[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)为准，账号单资源任务不必读本页字段清单，但绑定、命名与参数键仍按本节；取值与元数据只写调用方点名内容（参数键完整定义见 [ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。绑定归属或参数键未写明、出现输入/类型/输出错误时按资源分流：建库与只读查库见[DrdsDB 常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md)，实例级账号见[实例级账号常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/account-troubleshooting.md)的甲类绑定与输出行。

- **逐属性绑定**：每个资源属性的 `Ref` 指向与之一一对应的输入参数，不借用另一资源的输入；创建侧库名是 `DbName`，数据源查询条件是 `DrdsDatabaseName`，两者不能互相替代。调用方点名某参数提供某属性值时，该属性直接 `Ref` 该参数；仅当调用方明确说明该参数是含命名子键的封装对象并点名取子键时，才按点名结构取子字段，不自行插入 `Fn::Select` 等解包。业务/生命周期开关参数只用于 `Condition` 或输出条件，不作属性取值来源。
- **显式绑定优先**：调用方写明“某标识符对应某产品的某资源”时，该标识符就是资源逻辑 ID，不是输出名或跨栈导出名；逻辑 ID、由其派生的参数名与下游 `Ref`/`Fn::GetAtt` 目标都保持该显式绑定，不整体改名。模板内部引用能解析不等于符合显式绑定。
- **点名未给取值仍是外部输入**：调用方写“另传属性”而未给取值时建立一一对应参数，不因 schema 可选而省略，也不改成字面量；只有调用方给出固定取值，或官方默认值已核实且任务允许使用默认，才写字面量。该规则不改变官方可选性、默认值或刷新语义。
- **命名**：参数名按资源逻辑 ID 直接拼接属性原名，保留属性原名的拼写与大小写、不另加下划线等分隔符（逻辑 ID `<LogicalId>` 承载 `DrdsDatabaseName` 即 `<LogicalId>DrdsDatabaseName`）。命名约定已给出时，参数名由此唯一确定。
- **类型**：取所绑属性的官方类型——`DrdsDatabaseName`、`RefreshOptions` 为 String，`DbInstanceIsCreating` 为 Boolean，`InstDbName`、`RdsInstance` 为 Json（列表内容仍按官方结构逐项自查）。Json 只用于承载官方 List/对象结构，不据此把专用参数改成 Json。
- **参数键只写点名项**：除 `Type` 外的 `NoEcho`、`AllowedValues`、`Default`、`Required`、`Description` 都要能在调用方需求中找到明确依据；说明参数用途或取值含义不等于点名 `Description`。“无默认值的必填参数”由不写 `Default` 表达，不写 `Default` 即必填；官方模板语法中 `Required` 默认 `true`，仅前端显示、不影响参数验证，故“必填参数”“无默认值”仍不写 `Required`，仅点名该键时才写。`NoEcho` 只按点名写入，用于把值显示为星号，不改变类型，`Json` 参数可按点名开启（[ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）；`Confirm` 才仅 String 支持且要求 `NoEcho: true`。`InstDbName`、`RdsInstance` 被点名开启时照写，不扩散，也不追加 `Confirm`。
- **必填范围**：本页两个 DrdsDB 资源中，创建资源唯一必填字段是 `DrdsInstanceId`，数据源唯一必填输入是 `DrdsDatabaseName`，“补齐全部必填”到此即止；其余字段按调用方点名传入，未点名的可选字段不补齐。

## 绑定前核对清单

- 创建：必填 `DrdsInstanceId` 已给；`Type` 与专属字段一致、两组专属字段不混用（`HORIZONTAL` 配 `RdsInstance`，`VERTICAL` 配 `InstDbName`＋`AccountName`，后者是垂直拆分前提、不可省略）；`RdsInstance`/`InstDbName` 长度 1–5；建库资源没有 `Fn::GetAtt` 返回属性。未点名且当前拆分场景不要求的可选字段（另一场景专属字段、`Encode`、`Password`）不补齐；拆分未定或互斥冲突见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)。
- 创建后查询：查询 `DrdsDatabaseName` 与创建 `DbName` 引用同一参数或同一可核实来源，且查询显式 `DependsOn` 创建资源（或等效引用依赖）；库名相同本身不保证执行顺序。
- 只读：库名已知，必填输入只有 `DrdsDatabaseName`，无实例 ID 输入。数据源与其他 ROS 资源同构（`Resources` 下 `Type` + `Properties`），输出经 `Fn::GetAtt` 读该资源返回属性，不用输入参数回显。调用方用中文描述属性时按下方语义表对应已核实属性名（数据库名称 → `DrdsDatabaseName`）。
- 参数：按上节规则逐项核对绑定、命名、类型与参数键。

## 创建资源的输入边界

`ALIYUN::DRDS::DrdsDB` 只在已有实例上创建数据库对象，不创建实例、账号、网络或底层存储：

- **对象定位**：`DrdsInstanceId` 为 String、必填，指向已存在的 PolarDB-X/DRDS 实例；`DbName` 为 String、可选，是数据库名。业务需要库名或创建后要按库名查询时显式约定，不靠实例 ID 或底层 RDS ID 推导。
- **通用输入**：`DbInstType` 为 String，官方枚举 `RDS`、`POLARDB`，表示数据库使用的存储实例类型，不是标准版/企业版或升级状态；`DbInstanceIsCreating` 为 Boolean，表示建库所涉及的 RDS 是否正在创建中，不替代存储资源存在性判断，按同栈新建/复用已就绪分场景取 `true`/`false` 且不可经栈更新改值，见[建库时序标志取值](knowledge://clouds/aliyun/products/polardbx/database-creation-timing.md)；`Encode` 为 String，官方摘要未给出完整取值；`Password` 为 String，是数据库实例登录密码。
- **拆分输入**：`Type` 为 String，官方枚举 `HORIZONTAL`、`VERTICAL`，仅表示新库的水平/垂直拆分方式。`RdsInstance` 为 List，官方长度约束为 1–5，仅在水平拆分使用；`InstDbName` 为 List，官方长度约束为 1–5，仅在垂直拆分使用，每项必含 String 子字段 `DbInstanceId` 与 List 子字段 `ShardDbName`，单实例最多 5 个库；`AccountName` 为 String，仅在垂直拆分使用，账号须对所有相关 RDS 数据库具备访问权限。
- 官方属性表把创建资源全部 10 个属性（及 `InstDbName` 的 `ShardDbName`、`DbInstanceId` 子属性）逐项标为“允许更新：否”。既有库变更诉求见[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)，先判定并选替代路径；目标环境差异以实时 `GetResourceType` 与官方定义为准。

枚举与长度是资源层 schema 约束，由 ROS 在资源属性处校验；未被点名的参数不自动镜像为参数级 `AllowedValues`（数据源 `RefreshOptions` 同理），泛泛写取值限制而未点名参数或取值，不构成参数级限制。调用方点名某入口参数须覆盖某属性的官方完整枚举时，按本页已核实的该属性枚举逐项写入 `AllowedValues`，不增删、不改写取值；指定排列顺序（如 ASCII 升序）时按要求排列，未指定时保持官方文档顺序；参数类型仍取所绑属性的官方类型，不因写了枚举改用其他类型。拆分场景的业务判别见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)。

## 数据源输入与返回属性

`DATASOURCE::DRDS::DrdsDB` 只读查询既有数据库：

- 必填输入 `DrdsDatabaseName` 为 String，是要查询的数据库名；可选输入 `RefreshOptions` 为 String，完整枚举为 `Never`（默认值）、`Always`，决定栈更新时是否重新查询数据源。两个输入的“允许更新”均为“是”，但允许更新不等于更新会重新查询；刷新取值判定与更新后输出复核见[只读查询刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)。取值决策不改绑定：该属性被点名为外部输入而未给取值时仍建立一一对应参数，由调用方传入 `Always`/`Never`，不改成字面量，也不因此删掉该参数。
- 已核实可用 `Fn::GetAtt` 获取的属性及官方返回值说明的一句话语义：`DrdsDatabaseName` 数据库名称；`StorageType` 数据库拆分模式；`SplitMode` 数据库类型；`InstRole` 实例角色；`Schema` 系统为拆分后的数据库分配的 Schema ID；`CreateTime` 数据库创建时间。输出误绑定判定见[DrdsDB 常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md)。
- 返回属性名与直觉相反：官方把 `StorageType` 释为数据库拆分模式、`SplitMode` 释为数据库类型，不按属性名猜义，也不互换二者；迁移前基线核对见[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)。官方摘录未给出返回属性的类型与更完整语义；需类型转换、数值运算或完整语义时查[`DATASOURCE::DRDS::DrdsDB` 官方返回值说明](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)，不据属性名推断。
- 输入 `DrdsDatabaseName` 与返回属性 `DrdsDatabaseName` 同名不同义：前者是查询条件，后者是查询结果。输出库名时读取返回属性，不用输入参数替代资源返回值。

`ALIYUN::DRDS::DrdsDB` 的官方资源正文返回值一节标明 `Fn::GetAtt` 为无：建库资源不提供可引用的返回属性。需要数据库属性时，先完成创建，再按同一库名使用数据源并建立依赖；不要把数据源属性清单套用到建库资源。

## 容易踩坑

- `DrdsInstanceId`、`DrdsDatabaseName` 和底层 RDS 实例 ID 分别指向不同对象，不能互相替代。
- 不要为“限定实例”向数据源添加 `DrdsInstanceId` 等未核实字段，也不要凭 API/SDK 参数推断 ROS 属性。
- 透明分布式、默认主键拆分、标准版/企业版等产品形态词不是 DrdsDB 字段或取值；层级分界见[产品形态选择与数据库操作前置判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)。
- schema 标为可选不等于所有拆分场景均可省略；先按拆分场景核对条件字段。本页未收录的字段、条件或返回值不能推断为不存在或不受支持，需查官方资源定义。
- 仅当调用方信息与本页摘录冲突或需核对目标环境 schema 时，才用实时 `GetResourceType` 与官方资源文档复核；本页已核实的字段与释义足以完成选择、绑定与输出判断，不必为确认已收录内容联网。隔离环境域名解析失败属环境级限制，换联网方式或换同站 URL 得不到新证据，也不改写已核实结论；处理见[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)。
