# PolarDB-X 数据库能力与 Schema 边界

本页整理会影响 PolarDB-X 1.0（DRDS）数据库对象设计、配置或排错结论的能力与边界，覆盖 `ALIYUN::DRDS::DrdsDB` 与 `DATASOURCE::DRDS::DrdsDB`。复用、同栈创建与查询衔接见 [PolarDB-X 数据库创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。完整字段、条件与当前环境校验规则以 [`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) 与 [`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb) 为准。

## 产品能力

- 业务需要高吞吐、大存储、低延时、易扩展或超高可用的分布式数据库时，可将 PolarDB-X 作为候选（[官方产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/)）。本页只讨论数据库对象，不代表实例规格、容量、版本或高可用方案已经完成选型。
- `ALIYUN::DRDS::DrdsDB` 在已有实例上创建数据库。`DrdsInstanceId` 为必填实例 ID；`DbName` 在官方摘要中为可选，但业务需要确定库名或后续要按库名查询时应显式约定。
- `DATASOURCE::DRDS::DrdsDB` 只读查询既有数据库。`DrdsDatabaseName` 为必填库名；资源属性仅有 `DrdsDatabaseName` 与 `RefreshOptions`，没有实例 ID 属性。
- 这两个资源都不创建或管理 PolarDB-X 实例、账号、网络或底层存储实例；相关前提由既有资源或调用方满足。

## 拆分与存储输入

- `Type` 表示数据库拆分方式，官方摘要给出的允许值为 `HORIZONTAL` 与 `VERTICAL`。拆分方案是业务设计输入；某种示例组合未使用某字段，不表示该字段在所有场景均可省略。
- `DbInstType` 表示数据库使用的存储实例类型，官方摘要给出的允许值为 `RDS` 与 `POLARDB`。选择时须与实际底层存储匹配；官方描述将 `RDS` 作为 PolarDB-X 1.0 数据库的示例取值，不要把单个示例组合推广为产品限制。
- `DbInstanceIsCreating` 表示所需的 ApsaraDB RDS for MySQL 实例是否正在创建。它反映创建时序状态，不替代底层存储资源的创建、依赖或存在性判断。
- `RdsInstance` 与 `InstDbName` 均为列表，长度为 1–5。离线摘要未提供列表项结构，也未完整枚举它们与 `Type` 的条件必填关系；使用前按官方资源定义或目标环境 `GetResourceType` 核对，不要凭字段名或 API/SDK 参数推断层级。
- `Encode` 表示数据库编码方法。官方摘要未给出完整取值；需要设置时先查完整资源定义，不要把常见编码当作校验白名单。

## 账号、敏感值与查询边界

- `AccountName` 在官方描述中限定于垂直拆分场景，须为在所有相关 RDS 上对相应数据库具有访问权限的账号。账号权限由数据库侧具备，数据库资源本身不负责授权。
- `Password` 是数据库实例登录密码；安全传入方式见[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。
- `RefreshOptions` 是更新资源栈时数据源的刷新策略，官方摘要给出的允许值为 `Always` 与 `Never`。默认值与精确刷新语义未在离线摘要中给出，未确认前不宣称默认刷新或不刷新。
- 数据源已核实可用 `Fn::GetAtt` 获取的属性为 `CreateTime`、`DrdsDatabaseName`、`InstRole`、`Schema`、`SplitMode`、`StorageType`。各属性的类型与完整语义官方摘要未给出，不要根据属性名推断或直接做数值运算。
- 当前官方摘要未列出创建资源的返回属性。确需从创建资源输出属性时，先核实其返回值列表；未核实前不要沿用数据源清单。

## 容易踩坑

- `DrdsInstanceId` 是实例 ID，`DrdsDatabaseName` 是数据库名；两个资源的必填对象不同，不能互相替代。
- 不要为了“限定实例”而向 `DATASOURCE::DRDS::DrdsDB` 添加 `DrdsInstanceId` 等未核实字段。
- schema 标为可选不等于所有拆分模式都不需要；条件关系未确认时保留未确认项并查询官方定义，不主动补造字段。
- 官方摘要未列出的字段、条件或返回值不能推断为不存在或不受支持；需查官方资源定义。
- 目标环境 schema 版本与离线摘要不一致时，以实时 `GetResourceType` 结果与官方资源文档为准。
