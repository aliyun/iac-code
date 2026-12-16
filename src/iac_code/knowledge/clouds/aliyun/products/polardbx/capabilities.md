# PolarDB-X 数据库能力与 Schema 边界

本页给 `ALIYUN::DRDS::DrdsDB` 与 `DATASOURCE::DRDS::DrdsDB` 的字段、类型、枚举、数量上限和返回值边界，供入口完成资源选择后按需读取。入口完成资源选择后，若本页已列出所需必填字段、枚举或返回属性，可直接用于模板绑定与输出引用；只有结论缺失、冲突或目标环境 schema 差异时再查官方资源定义或 `GetResourceType`。字段名、必填性和类型清单已与官方资源定义摘录逐项核对：创建资源收录其属性表的全部 10 个属性，数据源收录 2 个输入与 6 个已核实返回属性；摘录中标注不完整的描述、枚举或语义，以 [`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) 与 [`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb) 为准。构造或复核模板时，按本页清单与调用方列出的属性逐项绑定即可。调用方要求“按资源定义补齐必填并另传属性”时，先对照本页与调用方清单：创建资源唯一必填字段是 `DrdsInstanceId`，清单内其余字段按调用方要求传入；本页已收录字段名、类型和枚举时，除冲突或需核对目标环境 schema 外，不要再为寻找额外必填访问官方链接或 `GetResourceType` 重复确认。产品形态与数据库对象操作的层级判断见 [PolarDB-X 产品形态选择与数据库操作前置判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)；水平/垂直业务选型与误配检查见 [PolarDB-X 数据库拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)；复用、创建、查询与参数表达见 [PolarDB-X 数据库创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)；建库后变更可行性见[PolarDB-X DrdsDB 数据库配置变更可行性与提交前排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。

## 创建资源的输入边界

`ALIYUN::DRDS::DrdsDB` 只在已有实例上创建数据库对象，不创建实例、账号、网络或底层存储：

- **对象定位**：`DrdsInstanceId` 为 String、必填，指向已存在的 PolarDB-X/DRDS 实例；`DbName` 为 String、可选，是数据库名。业务需要确定库名或创建后要按库名查询时，应显式约定，不靠实例 ID 或底层 RDS ID 推导。
- **通用输入**：`DbInstType` 为 String，官方枚举 `RDS`、`POLARDB`，表示数据库使用的存储实例类型，不是标准版/企业版或升级状态；`DbInstanceIsCreating` 为 Boolean，表示所需 ApsaraDB RDS for MySQL 实例是否正在创建，不替代存储资源存在性判断；`Encode` 为 String，官方摘要未给出完整取值；`Password` 为 String，是数据库实例登录密码。
- **拆分输入**：`Type` 为 String，官方枚举 `HORIZONTAL`、`VERTICAL`，仅表示新库的水平/垂直拆分方式。`RdsInstance` 为 List，官方长度约束为 1–5，仅在水平拆分使用；`InstDbName` 为 List，官方长度约束为 1–5，仅在垂直拆分使用，每项必含 String 子字段 `DbInstanceId` 与 List 子字段 `ShardDbName`，单实例最多 5 个库；`AccountName` 为 String，仅在垂直拆分使用，账号须对所有相关 RDS 数据库具备访问权限。
- 官方属性表把创建资源全部 10 个属性（及 `InstDbName` 的 `ShardDbName`、`DbInstanceId` 子属性）逐项标为“允许更新：否”。建库后想改拆分方式、挂载实例、存储类型、库名、编码、账号或密码时，先按[PolarDB-X DrdsDB 数据库配置变更可行性与提交前排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)判定并选替代路径；目标环境差异仍以实时 `GetResourceType` 与官方定义为准。

这些枚举与长度是资源层 schema 约束，由 ROS 在资源属性处校验；是否镜像到模板参数级 `AllowedValues` 是另一层输入契约，见[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。拆分场景的业务判别见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)，本页不重复。

## 数据源输入与返回属性

`DATASOURCE::DRDS::DrdsDB` 只读查询既有数据库：

- 必填输入 `DrdsDatabaseName` 为 String，是要查询的数据库名；可选输入 `RefreshOptions` 为 String，官方资源 schema 已核实允许值为 `Always`、`Never`。默认值与精确刷新语义未在离线摘要中核实，未确认前不宣称默认刷新或不刷新。
- 已核实可用 `Fn::GetAtt` 获取的属性为 `CreateTime`、`DrdsDatabaseName`、`InstRole`、`Schema`、`SplitMode`、`StorageType`。各属性类型与完整语义官方摘要未给出，不要根据属性名推断或直接做数值运算。
- 输入 `DrdsDatabaseName` 与返回属性 `DrdsDatabaseName` 同名不同义：前者是查询条件，后者是查询结果。输出库名时读取返回属性，不用输入参数替代资源返回值。

`ALIYUN::DRDS::DrdsDB` 的官方资源正文返回值一节标明 `Fn::GetAtt` 为无：创建资源不提供可引用的返回属性。需要数据库属性时，先完成创建，再按同一库名使用数据源并建立依赖；不要把数据源属性清单套用到创建资源。

## 容易踩坑

- `DrdsInstanceId`、`DrdsDatabaseName` 和底层 RDS 实例 ID 分别指向不同对象，不能互相替代。
- 不要为“限定实例”向数据源添加 `DrdsInstanceId` 等未核实字段，也不要凭 API/SDK 参数推断 ROS 属性。
- 透明分布式、默认主键拆分、标准版/企业版等产品形态词不是 DrdsDB 字段或取值；层级分界见[产品形态选择与数据库操作前置判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)。
- schema 标为可选不等于所有拆分场景均可省略；先按拆分场景核对条件字段。本页未收录的字段、条件或返回值不能推断为不存在或不受支持；调用方要求本页未出现的字段时先查官方资源定义，不为已收录字段重复在线核对。
- 仅当调用方信息与本页摘录冲突或需核对目标环境 schema 版本时，才用实时 `GetResourceType` 结果与官方资源文档复核。
