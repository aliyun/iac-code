# PolarDB-X 数据库能力与 Schema 边界

本页给 `ALIYUN::DRDS::DrdsDB` 与 `DATASOURCE::DRDS::DrdsDB` 的字段、类型、枚举、数量上限和返回值边界，供入口完成资源选择后按需读取。清单已逐项核对官方摘录：创建资源收录属性表全部 10 个属性，数据源收录 2 个输入与 6 个已核实返回属性；摘录标注不完整处以 [`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) 与 [`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb) 为准。本页已列出的字段、枚举与返回属性直接用于绑定与输出引用，不再为寻找额外必填或“再确认”访问官方链接或 `GetResourceType`；仅结论缺失、冲突或需核对目标环境 schema 时在线核对。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。

**对象层已明确时本页即终点**：按下方清单核对创建时条件字段与依赖，一致即写模板并回读，不转读产品形态、拆分、刷新或操作专题。完整枚举覆盖与取值排序是字段事实，不是刷新策略问题；调用方写出的命名规则（如按逻辑 ID 拼接属性原名）、参数键、取值限制与绑定本身即执行依据，不是操作专题缺口；模板骨架、`Fn::GetAtt` 形式与返回属性名对应本页已给，不是待核实缺口。本知识库不收录完整部署模板示例，不为找样例或确认骨架检索、抓取，在线失败后也不改用 grep 兜底。仅出现既有库变更诉求时才读[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)；仅出现刷新行为诉求（栈更新后是否重查、默认与显式刷新取舍、更新后输出仍旧值）时才读[只读查询刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)。

## 单页写模板的参数纪律

本节即完整规则，对象层已明确时据此直接写模板并回读；仅绑定归属、命名或参数键未写明，或出现输入/类型/输出错误时才查[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)排错。不为通用 ROS 参数语法（如 Json 参数访问、`Fn::GetAtt` 能否用于参数）在线检索或读其他产品页；参数键完整定义见 [ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。

- 每个资源属性 `Ref` 指向一一对应的输入参数，不借用另一资源的输入；业务/生命周期开关参数只用于 `Condition`。
- 调用方要求“无默认值的必填参数”时，必填性由不写 `Default` 表达，“必填”本身不是另加 `Required` 键的依据；只写调用方点名的参数键，不另加 `Required`、`Description` 等未点名键。
- 调用方点名专用参数承载某属性时，参数类型取所绑属性的官方类型（`DrdsDatabaseName`、`RefreshOptions` 均为 String）；通用的 Json/`NoEcho` 规则只作用于实际为该类型的参数，不据此把专用参数改成 Json。`NoEcho` 官方仅 String 参数支持，只按调用方点名且实际为该类型写入。
- 调用方要求“按资源定义补齐必填并另传属性”时：创建资源唯一必填字段是 `DrdsInstanceId`，其余字段按调用方要求传入；仅点名未给取值的另传属性仍是外部输入，建立一一对应参数，参数名按资源逻辑 ID 直接拼接属性原名（保留属性原名的拼写与大小写，不另加下划线等分隔符；如逻辑 ID `<LogicalId>` 承载 `DrdsDatabaseName` 即 `<LogicalId>DrdsDatabaseName`），类型按资源定义，要求无默认值时不加 `Default`。调用方已给出“按逻辑 ID 拼接属性原名”这类命名约定时，参数名即由此唯一确定，大小写或分隔符不是待确认缺口，不为确认它转读操作专题或检索示例；命名与参数键以调用方清单为准。

## 绑定前核对清单（对象层已明确请求到此终止）

触发前提：调用方已写明建库或只读查询与字段绑定，资源选择已定。停止点：下列各项一致即写模板、用真实文件路径一次回读校验并结束，不转读其他专题。逐项核对，字段细节见下方两节：

- 创建：必填 `DrdsInstanceId` 已给；`Type` 与专属字段一致；`RdsInstance`/`InstDbName` 长度 1–5；创建资源没有 `Fn::GetAtt` 返回属性。
- 创建配置约束：`Type=HORIZONTAL` 只配 `RdsInstance`，`Type=VERTICAL` 只配 `InstDbName`＋`AccountName`，两组专属字段不混用；传入专属字段时须有匹配的 `Type`，垂直拆分的 `AccountName` 是场景前提、不可省略。该对应关系本页已给出，不为此转读拆分专题。调用方未点名、当前拆分场景也不要求的可选字段（如另一场景的专属字段、`Encode`、`Password`）不补齐，也不为确认可选性或默认值转读拆分/操作专题；仅拆分方式未定或专属字段互斥冲突时才读[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)。
- 创建后查询：查询 `DrdsDatabaseName` 与创建 `DbName` 引用同一参数或同一可核实来源，且查询显式 `DependsOn` 创建资源（或等效引用依赖）；库名相同本身不保证执行顺序。
- 只读：库名已知；必填输入只有 `DrdsDatabaseName`，无实例 ID 输入，“补齐全部必填”到此即止。数据源与其他 ROS 资源同构（`Resources` 下 `Type` + `Properties`），输出经 `Fn::GetAtt` 读该资源返回属性，不用输入参数回显。调用方用中文描述属性（如“数据库名称”）时按下方语义表直接对应已核实属性名（数据库名称 → `DrdsDatabaseName`），不为确认属性名在线核对。
- 参数表达：点名未给取值的属性按上方参数纪律建立一一对应参数，参数键与元数据只写调用方点名项。

## 创建资源的输入边界

`ALIYUN::DRDS::DrdsDB` 只在已有实例上创建数据库对象，不创建实例、账号、网络或底层存储：

- **对象定位**：`DrdsInstanceId` 为 String、必填，指向已存在的 PolarDB-X/DRDS 实例；`DbName` 为 String、可选，是数据库名。业务需要确定库名或创建后要按库名查询时，应显式约定，不靠实例 ID 或底层 RDS ID 推导。
- **通用输入**：`DbInstType` 为 String，官方枚举 `RDS`、`POLARDB`，表示数据库使用的存储实例类型，不是标准版/企业版或升级状态；`DbInstanceIsCreating` 为 Boolean，表示所需 ApsaraDB RDS for MySQL 实例是否正在创建，不替代存储资源存在性判断；`Encode` 为 String，官方摘要未给出完整取值；`Password` 为 String，是数据库实例登录密码。
- **拆分输入**：`Type` 为 String，官方枚举 `HORIZONTAL`、`VERTICAL`，仅表示新库的水平/垂直拆分方式。`RdsInstance` 为 List，官方长度约束为 1–5，仅在水平拆分使用；`InstDbName` 为 List，官方长度约束为 1–5，仅在垂直拆分使用，每项必含 String 子字段 `DbInstanceId` 与 List 子字段 `ShardDbName`，单实例最多 5 个库；`AccountName` 为 String，仅在垂直拆分使用，账号须对所有相关 RDS 数据库具备访问权限。
- 官方属性表把创建资源全部 10 个属性（及 `InstDbName` 的 `ShardDbName`、`DbInstanceId` 子属性）逐项标为“允许更新：否”。建库后想改拆分方式、挂载实例、存储类型、库名、编码、账号或密码时，先按[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)判定并选替代路径；目标环境差异仍以实时 `GetResourceType` 与官方定义为准。

这些枚举与长度是资源层 schema 约束，由 ROS 在资源属性处校验；未被点名的参数不自动镜像为参数级 `AllowedValues`（数据源 `RefreshOptions` 同理），泛泛写“指定的取值限制使用 `AllowedValues`”而未点名参数或取值，不构成参数级限制。调用方点名某入口参数须覆盖某属性的官方完整枚举时，这就是该参数的显式取值限制，本结论本页已完整：按已核实的该属性枚举逐项写入 `AllowedValues`，不增删、不改写取值；调用方指定排列顺序（如 ASCII 升序）时按其要求排列，未指定时保持官方文档顺序；参数类型仍取所绑属性的官方类型（如 `RefreshOptions` 为 String），不因写了枚举改用其他类型。不为确认这条规则、命名或默认值转读操作专题；仅当调用方未写明参数键、命名或绑定归属时才查[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。拆分场景的业务判别见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)，本页不重复。

## 数据源输入与返回属性

`DATASOURCE::DRDS::DrdsDB` 只读查询既有数据库：

- 必填输入 `DrdsDatabaseName` 为 String，是要查询的数据库名；可选输入 `RefreshOptions` 为 String，完整枚举为 `Never`（默认值）、`Always`，决定栈更新时是否重新查询数据源。两个输入的“允许更新”均为“是”，但允许更新不等于更新会重新查询；仅策略未定、默认与显式刷新取舍或更新后输出仍旧值时才读[只读查询刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)；调用方已写明取值与绑定时按指定值写入，仅点名未给取值且无刷新行为诉求时按上述外部输入规则参数化，两种情况都不读该页。
- 已核实可用 `Fn::GetAtt` 获取的属性及官方返回值说明的一句话语义：`DrdsDatabaseName` 数据库名称；`StorageType` 数据库拆分模式；`SplitMode` 数据库类型；`InstRole` 实例角色；`Schema` 系统为拆分后的数据库分配的 Schema ID；`CreateTime` 数据库创建时间。
- 返回属性名与直觉相反：官方把 `StorageType` 释为数据库拆分模式、`SplitMode` 释为数据库类型，不要按属性名猜成存储介质或拆分方式，也不要互换二者。官方摘录未给出各返回属性的类型与更完整语义；需要类型转换、数值运算或完整语义时查[`DATASOURCE::DRDS::DrdsDB` 官方返回值说明](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)，不据属性名推断。
- 输入 `DrdsDatabaseName` 与返回属性 `DrdsDatabaseName` 同名不同义：前者是查询条件，后者是查询结果。输出库名时读取返回属性，不用输入参数替代资源返回值。

`ALIYUN::DRDS::DrdsDB` 的官方资源正文返回值一节标明 `Fn::GetAtt` 为无：创建资源不提供可引用的返回属性。需要数据库属性时，先完成创建，再按同一库名使用数据源并建立依赖；不要把数据源属性清单套用到创建资源。

## 容易踩坑

- `DrdsInstanceId`、`DrdsDatabaseName` 和底层 RDS 实例 ID 分别指向不同对象，不能互相替代。
- 不要为“限定实例”向数据源添加 `DrdsInstanceId` 等未核实字段，也不要凭 API/SDK 参数推断 ROS 属性。
- 透明分布式、默认主键拆分、标准版/企业版等产品形态词不是 DrdsDB 字段或取值；层级分界见[产品形态选择与数据库操作前置判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)（仅形态或资源选择未定时读取，对象层已明确时不转读）。
- schema 标为可选不等于所有拆分场景均可省略；先按拆分场景核对条件字段。本页未收录的字段、条件或返回值不能推断为不存在或不受支持；调用方要求本页未出现的字段时先查官方资源定义，不为已收录字段重复在线核对。
- 仅当调用方信息与本页摘录冲突或需核对目标环境 schema 版本时，才用实时 `GetResourceType` 结果与官方资源文档复核。
