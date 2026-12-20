# 创建 RDS 数据库与变更排查

返回：[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。本页只展开 `ALIYUN::RDS::Database` 的建库校验与栈更新变更排查；账号授权、既有库盘点与迁移查询分流不在本页重复。 [Database 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database)

`ALIYUN::RDS::Database` 用于在指定 RDS 实例下创建数据库，官方返回值仅 `DBInstanceId` 与 `DBName`。它是创建型资源，不是只读查询，也不能用同名资源「导入」实例内已有数据库。排查先分两类：首次创建未通过校验，先查目标绑定、命名、字符集与描述；栈更新要改库配置，先分清属性是否允许更新，再判断变更路径。

## 何时采用与目标绑定

- **同栈新建实例后建库**：目标实例来自本栈 `ALIYUN::RDS::DBInstance` 时，`DBInstanceId` 绑定该资源官方返回的实例 ID，不要手写资源逻辑 ID；引擎按本栈 `Engine` 决定字符集分支。同栈账号与库的授权依赖见 [为数据库账号授权](knowledge://clouds/aliyun/products/rds/account-privilege.md)。
- **在既有实例上建库**：实例 ID 用调用方明确绑定的参数或 `DATASOURCE::RDS::DBInstance` 返回的 `DBInstanceId`。创建前先核实实例指向、引擎与当前库名；实例状态、锁定与只读查询边界见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)，库名现状可按 [只读盘点既有实例的数据库清单](knowledge://clouds/aliyun/products/rds/database-inventory.md) 复核。
- **只读确认既有库**：需要核对实例下已有库名、状态、字符集或账号信息时用 `DATASOURCE::RDS::Databases`；不要用创建型资源充当查询，也不要为导入既有库补建同名资源。建库资源只依赖目标实例，只读盘点是核实手段而非建库的前置依赖：调用方已给定实例、库名与字符集且未要求核对既有库时，不必为建库额外声明只读数据源；跨实例迁移或目标可能已有同名库时仍按迁移专题先取只读证据。数据搬迁、源实例处置或账号授权按对应资源与流程决策，不用建库资源顶替。 [Databases 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-databases)
- **迁移相关按需读**：调用方给定实例、库名与字符集的常规新建或草稿改写，本页已足够；不必为「确认目标无同名库」预读迁移专题。只有任务明确跨实例迁移建库配置，或提示目标已有同名库、需判归属与既有库保护时，才读 [迁移建库配置并保护既有库](knowledge://clouds/aliyun/products/rds/database-migration.md)；任务含源实例处置、释放保护、计费、灾备或状态锁定核对时，实例级与库级查询分工见 [配置迁移前的查询分流与查阅顺序](knowledge://clouds/aliyun/products/rds/migration-query-routing.md)。

## 创建前字段核对

1. **实例与类型**：`Type` 完整为 `ALIYUN::RDS::Database` 且声明在 `Resources` 下。`DBInstanceId` 必填且不可更新，是实例 ID，不是资源逻辑 ID、输出名或库名；调用方明确给出绑定、参数名与下游引用时逐项照其核对，不挪用账号、授权或只读数据源的输入。`Properties` 键固定用官方属性名，参数名按调用方约定命名，两套命名不互相顶替；调用方给出「逻辑 ID 拼接属性原名」类规则时，逐字取官方属性原名拼接：`DBInstanceId`、`DBName` 带 `DB` 前缀而 `CharacterSetName` 不带，不得类推出 `DBCharacterSetName` 这类别名，定名后所有下游 `Ref` 用同一参数名。参数声明以 `Type` 为基础，只加调用方点名或明确规则要求的字段：说「无默认值的必填参数」时省略 `Default`，不因此添加 `Required`；`AllowedValues` 等其余字段也仅在点名或明确规则要求时写入。 [Parameters](https://help.aliyun.com/zh/ros/user-guide/overview-10)
2. **库名**：`DBName` 必填且不可更新，长度 2~64 个字符，以小写英文字母开头，以小写英文字母或数字结尾，可包含小写英文字母、数字、下划线（`_`）或短划线（`-`），且在同一实例内必须唯一。
3. **描述**：`DBDescription` 可选且允许更新，长度 2~256 个字符，以英文字母或汉字开头，不能以 `http://` 或 `https://` 开头，可包含英文字母、汉字、数字、下划线（`_`）和短划线（`-`）。库名与描述是两套规则：不要把描述长度或开头限制套到库名，也不要把库名的小写开头/结尾限制套到描述；未填描述不是建库必填缺失。
4. **字符集**：`CharacterSetName` 必填且不可更新，先核实目标实例引擎，再按下表分支取值；不能把三组合并成全局枚举或跨引擎 `AllowedValues`。引擎不明时先查实例，不在 MySQL/MariaDB、SQL Server、PostgreSQL 之间猜测。
5. **输出与条件**：输出实际库名用 `{"Fn::GetAtt": ["<Database资源逻辑ID>", "DBName"]}`，不用资源逻辑 ID、输入参数、账号授权资源或数据源条目字段顶替。按条件启用时，本资源与消费其返回值的输出须同处有效分支。

## 字符集按引擎分支

| 目标实例引擎 | 官方允许的 `CharacterSetName` |
| --- | --- |
| MySQL、MariaDB | `utf8`、`gbk`、`latin1`、`utf8mb4` |
| SQL Server | `Chinese_PRC_CI_AS`、`Chinese_PRC_CS_AS`、`SQL_Latin1_General_CP1_CI_AS`、`SQL_Latin1_General_CP1_CS_AS`、`Chinese_PRC_BIN` |
| PostgreSQL | `KOI8U`、`UTF8`、`WIN866`、`WIN874`、`WIN1250`、`WIN1251`、`WIN1252`、`WIN1253`、`WIN1254`、`WIN1255`、`WIN1256`、`WIN1257`、`WIN1258`、`EUC_CN`、`EUC_KR`、`EUC_TW`、`EUC_JP`、`EUC_JIS_2004`、`KOI8R`、`MULE_INTERNAL`、`LATIN1`、`LATIN2`、`LATIN3`、`LATIN4`、`LATIN5`、`LATIN6`、`LATIN7`、`LATIN8`、`LATIN9`、`LATIN10`、`ISO_8859_5`、`ISO_8859_6`、`ISO_8859_7`、`ISO_8859_8`、`SQL_ASCII` |

调用方限定某个分支取值时，仍先确认目标实例属于对应分支；把一个分支的取值写成所有引擎的 `AllowedValues` 会放行不匹配组合。完整最新定义见 [Database 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database)。

## 新建校验失败排查

按序分流，具体字段条件回看「创建前字段核对」：

1. **输入绑定问题**：逐个资源核对调用方的明确绑定、其余参数命名（逐字对照所喂属性的官方原名，不增删前缀）与下游 `Ref`/`Fn::GetAtt` 目标，检查是否误用账号、授权或只读数据源的输入或返回属性，并回读参数声明，删去调用方未点名的字段（如 `Required`）。`DATASOURCE::RDS::Databases` 没有 `CharacterSetName` 等建库属性，建库也不要借用其筛选属性。
2. **跨引擎字符集**：先核实 `DBInstanceId` 指向实例的实际引擎，再按上表选择；跨引擎混用取值、把某分支取值当全局白名单，或引擎不明时直接选值，都会导致校验或创建失败。
3. **库名冲突**：先确认 `DBInstanceId` 没指错实例，再按长度、开头、结尾、允许字符与实例内唯一性核对当前库名。需要只读复核时用 `DATASOURCE::RDS::Databases` 读取 `DBNames` 或 `Databases`，不要另建同名创建资源导入既有库；目标已有同名库的分流见 [迁移建库配置并保护既有库](knowledge://clouds/aliyun/products/rds/database-migration.md)。
4. **类型或输出错误**：创建型 `ALIYUN::RDS::Database` 只返回 `DBInstanceId`、`DBName`；清单查询返回 `DBNames`、`Databases`，实例级返回读 `DATASOURCE::RDS::DBInstance`。读取时先核对资源 `Type`，再核对 `Fn::GetAtt` 第二项是否为该类型官方返回属性。
5. **实例与依赖**：同栈新建实例时核对实例返回绑定与资源顺序；绑定既有实例时核实实例存在、可操作且归属正确。普通账号授权依赖另见 [为数据库账号授权](knowledge://clouds/aliyun/products/rds/account-privilege.md)。

## 栈更新变更排查

1. **先分清新资源首次创建还是既有资源更新**；首次创建回上一组排查。
2. **先列出实际变化字段**：对比更新前后模板中 `DBInstanceId`、`DBName`、`CharacterSetName`、`DBDescription` 的实际值，不只看参数名是否相同；参数或下游引用变化可能把新值传入不可更新属性。
3. **仅改描述**：`DBDescription` 允许更新，新值仍须满足长度、开头与禁止前缀规则；同时确认其他三项未随本次改动被误改。
4. **不可更新字段不能按原地修改处理**：`DBInstanceId`、`DBName`、`CharacterSetName` 均不允许更新。模板中出现这三项变化时，先核实目标实例与云上当前库状态（实例存在性与引擎分支、库名占用、当前库状态与字符集，只读核对用 `DATASOURCE::RDS::Databases`），再按 ROS 资源栈更新语义和官方变更路径确认处理方式；不推断替换、重建、回滚、数据迁移或云端结果；跨实例迁移遇同名异字符集库的处置见 [迁移建库配置并保护既有库](knowledge://clouds/aliyun/products/rds/database-migration.md)，既有库改字符集的官方入口见下节。
5. **换实例或换库名先重查现状**：确认新实例、新库名与实例内唯一性后再设计绑定；下游授权、输出或条件引用如受影响，逐项改为指向有效的调用方绑定，不沿用失效引用。
6. **不要用更新导入或改名既有库**：实例内已存在的库先用只读清单确认；本资源是创建路径，不承担改名、字符集变更或既有库接管。更新后读取库名仍用 `Fn::GetAtt` 的 `DBName`，输出值变化不等于允许原地修改资源属性。
7. **同时涉及账号授权时**，按 [为数据库账号授权](knowledge://clouds/aliyun/products/rds/account-privilege.md) 的「改权限/改绑定」分流处理，不在建库资源上改授权。

## 既有库字符集变更的官方入口

`CharacterSetName` 不可更新只约束 ROS 侧，不说明既有库能否改字符集。同名异字符集时先按 [迁移建库配置并保护既有库](knowledge://clouds/aliyun/products/rds/database-migration.md) 保留既有库，再按下述入口核实可行性与代价，不在建库资源上承诺原地改配。

- **RDS MySQL 走数据库内 SQL**：官方语法 `ALTER DATABASE <库名> CHARACTER SET <字符集名称> COLLATE <排序规则名称>`。字符集分服务器、数据库、表、字段四级，前三种是下级的默认设置，改库默认值不等于转换既有表数据；已有表需 `ALTER TABLE <表名> CONVERT TO CHARACTER SET ... COLLATE ...`，改列用 `ALTER TABLE ... MODIFY ...` 且该列所有行立即转换。`ALTER TABLE` 会加元数据锁（metadata lock），属数据变更，须先核实归属与业务影响再安排窗口。当前表、列字符集用 `SHOW CREATE TABLE`、`SHOW FULL FIELDS FROM` 核对。 [RDS for MySQL字符集相关说明](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/description-of-rds-mysql-character-set)
- **改实例参数不能对齐既有库**：控制台改 `character_set_server` 需重启实例（官方建议业务低峰期），且官方说明该参数只对修改后创建的数据库生效、对当前已有数据库无效（原文限定开启高权限账号的实例）。因此它不是把既有同名库字符集对齐到待迁配置的手段。 [RDS for MySQL字符集相关说明](https://help.aliyun.com/zh/rds/apsaradb-rds-for-mysql/description-of-rds-mysql-character-set)
- **其他引擎**：SQL Server、PostgreSQL、MariaDB 的字符集与排序规则变更路径、限制按各自官方文档或控制台核实，不套用上述 MySQL 语法与参数结论；未核实前保留既有库并记录待确认项。 [云数据库 RDS](https://help.aliyun.com/zh/rds/)
