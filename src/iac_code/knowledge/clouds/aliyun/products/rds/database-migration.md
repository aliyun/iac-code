# 迁移建库配置并保护既有库

返回：[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。本页只写跨实例迁移的同名碰撞处置与既有库保护；建库必填属性、库名与描述规则、字符集分支取值与新建/栈更新排查见 [创建 RDS 数据库与变更排查](knowledge://clouds/aliyun/products/rds/database-creation-change.md)，只读盘点的输入、返回与刷新见 [只读盘点既有实例的数据库清单](knowledge://clouds/aliyun/products/rds/database-inventory.md)，本页不重复。 [Database 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database)

## 何时采用与前提

- **适用**：源 RDS 实例的建库配置（库名、字符集、描述）要迁到另一个实例，目标实例可能已有同名库（可能由控制台或其他栈维护）。只在目标侧新建库或做常规新建校验与栈更新排查时读创建专题。
- **不适用**：仅改写或交付模板草稿不是建库配置迁移，按主入口「在实例下创建数据库」完成。
- **源与目标分开绑定**：源实例 ID 与目标实例 ID 是两个独立绑定，各自用调用方明确给出的参数或对应只读查询的返回值，不共用参数、输出或逻辑 ID；源端查询返回只用于确定迁移范围与核对，`ALIYUN::RDS::Database` 的 `DBInstanceId` 绑目标实例。
- **目标实例先可操作**：目标实例存在、引擎明确、状态与锁定允许建库，实例级核对见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。含源实例处置、释放保护、计费、灾备或状态锁定任一项时，先按 [配置迁移前的查询分流与查阅顺序](knowledge://clouds/aliyun/products/rds/migration-query-routing.md) 决定是否加实例级查询。
- **声明不等于导入或对齐**：`ALIYUN::RDS::Database` 是创建路径，不能把实例内既有库「导入」本栈，也不能靠同名声明把既有库字符集「对齐」成待迁配置；库名在实例内唯一，重复走创建路径会冲突。`DBInstanceId`、`DBName`、`CharacterSetName` 均不可更新，为消冲突改绑任一项都是换绑定对象，不是原地改既有库。 [Database 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-database)
- **范围**：账号授权迁移见 [迁移授权配置并保护既有授权](knowledge://clouds/aliyun/products/rds/privilege-migration.md)，数据搬迁、业务切换与源实例处置按官方流程与 [配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md) 决策。

## 先核实归属、状态与字符集

先取目标侧只读证据，再按**归属 → 状态 → 字符集**逐项核实，三项都清楚后才进入分流：

1. **取目标现状**：`DATASOURCE::RDS::Databases` 绑定目标实例 ID，与源端数据源分开声明；读 `Databases` 条目的 `DBName`、`DBStatus`、`CharacterSetName`、`DBDescription`。`DBNames` 只有库名，判状态与字符集必须读 `Databases`。需要最新值时设 `RefreshOptions: Always` 并更新栈重查，不沿用默认 `Never` 的旧结果。 [Databases 数据源](https://help.aliyun.com/zh/ros/developer-reference/datasource-rds-databases)
2. **归属**：该库是否由本栈 `ALIYUN::RDS::Database` 资源管理，对照本栈模板与栈资源清单的对应资源及绑定值判定；库名相同不能证明归本栈管理。只读数据源不说明归属；归属不明先暂停建库并核实维护方，按栈外既有库保持不动，不默认可接管。
3. **状态**：`DBStatus` 官方取值为 `Creating`、`Running`、`Deleting`；创建中或删除中是瞬时状态，先复查再决策，不当作最终可迁移或可覆盖的配置。
4. **字符集**：先按目标实例引擎分支确定待迁字符集，再与同一条目的 `CharacterSetName` 逐字比对。`utf8` 与 `utf8mb4` 是 MySQL/MariaDB 分支并列的不同取值，PostgreSQL 写作 `UTF8`，不同取值不得默认等价，存疑先核实再分流。源端取值可能不在目标分支（如 `utf8mb4` 不在 PostgreSQL 分支），按目标分支与业务确认重选，不照抄源端、不推断跨引擎映射；引擎不明先查实例。分支取值见创建专题。
5. **源端基线**：源实例同样只读盘点，记录库名、字符集、状态、描述与账号权限线索；迁移核对期间不在源端建库或改配置。

清单为空、未命中或目标现状取不到时，先按盘点专题区分查询被条件跳过、`DBName`/`DBStatus` 筛选过窄与旧结果未刷新，必要时经控制台复核，再下「缺失」结论；只读证据仍取不到（含核对通道不可用）就归入「归属或状态不明」暂停，不默认缺失、不先声明建库。

## 同名碰撞分流

| 目标侧现状 | 判据 | 处置 | 禁止路径 |
| --- | --- | --- | --- |
| 缺失 | 目标实例只读清单确认无该库名（已排除查询跳过、筛选过窄与未刷新），本栈也无对应声明，归属无争议 | 按目标引擎字符集分支新建 `ALIYUN::RDS::Database`；库名与描述规则按创建专题核对，不照抄源端字符集 | 把源库声明当导入；未确认缺失就补建 |
| 同名且字符集一致 | 目标已有同名库，`CharacterSetName` 与按目标分支确定的待迁取值逐字一致 | 不重复声明创建资源，保留既有库；需要引用该库时按下文改绑下游引用；描述确需调整时，同栈管理的库按创建专题更新 `DBDescription`，栈外库先核实归属再走官方路径 | 用同名新建「导入」「补齐资源」或对齐字符集 |
| 同名但字符集不一致 | 目标已有同名库，字符集与待迁配置不同 | 不承诺原地改配：`CharacterSetName` 不可更新，本资源不承担字符集变更；默认保持既有库不动，先核实归属、维护方与业务影响，转经核实的变更流程按官方路径处理；或经业务确认改用其他库名新建，数据搬迁与切换按官方方案核实 | 承诺原地改 `CharacterSetName`；为消冲突改绑 `DBInstanceId`、`DBName` 或 `CharacterSetName`；新建同名声明去「对齐」或「覆盖」 |
| 归属或状态不明 | 读不到归属/维护方，或 `DBStatus` 为 `Creating`、`Deleting` 等瞬时态，或清单为空但存疑 | 先暂停建库声明：刷新重查、对照栈资源清单或经控制台复核，确认后再回到上面三行；不默认缺失，也不默认栈外可接管 | 把筛选未命中、旧清单或瞬时状态当最终结论；在不明状态下新建、改绑或声明接管 |

补充判据：

- 「缺失」以目标侧只读查询为准；同名库字符集一致但描述不同不构成重复建库理由——`DBDescription` 是唯一允许更新项，且须在本栈可管理路径中核对。
- 本栈已有绑定同一「实例 + 库名」的 Database 资源且绑定值一致时不重复声明；需改绑三项不可更新字段时按创建专题「栈更新变更排查」处理。拟移除或替换本栈声明来消冲突时，先按 ROS 栈更新语义与该资源官方定义核实云端删除后果（含 `DeletionPolicy`），确认既有库不被删改后再决定保留声明还是改绑下游；不推断替换、重建、回滚或云端结果。
- **不声明则改绑下游**：不新建或移除声明后，原读该资源 `Fn::GetAtt` 的输出与授权引用失效，改绑调用方给出的库名参数或目标侧清单，并与被引用资源同处有效分支。
- **变更入口**：`CharacterSetName` 不可更新只说明 ROS 侧不能原地改配；既有库改字符集按引擎核实后再决策，入口见 [创建 RDS 数据库与变更排查](knowledge://clouds/aliyun/products/rds/database-creation-change.md) 的「既有库字符集变更的官方入口」。
- 同名库的账号授权落地与既有授权保护另按 [迁移授权配置并保护既有授权](knowledge://clouds/aliyun/products/rds/privilege-migration.md) 核对，不在建库资源上改授权。
- 栈外既有库默认保持不动。纳管既有资源须走 ROS 资源导入流程：导入与更改集结合使用，待导入资源必须设置 `DeletionPolicy`，官方建议设为 `Retain` 以防误删；可导入类型以官方清单为准，未列出或未核实前按栈外既有库处置，不默认支持。 [资源导入概述](https://help.aliyun.com/zh/ros/user-guide/overview-6) · [支持偏差检测和资源导入的资源类型](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import)

## 不能推断的结论

- **声明不等于导入或接管**：建库声明只在目标实例执行创建，不读回既有库，不证明栈外库归本栈。
- **移除声明不等于删库**：模板里没有某条建库声明，不证明云上无该库；栈外库不归本栈管理。删除栈内 Database 资源的云端后果按上文补充判据核实，不据模板增删推断。
- **只读信息不等于迁移完成**：清单、模板声明与 `Fn::GetAtt` 输出都不证明数据已搬迁或业务可用。 [云数据库 RDS](https://help.aliyun.com/zh/rds/)

## 迁移前后核对项

迁移前：

1. 源、目标实例 ID 分别明确绑定，参数名与下游引用不串用，不误用另一资源的输入；`Properties` 用 Database 官方属性名，不借用数据源、账号或授权资源的输入；源/目标查询不混用，实例级结论不用库级清单推断。
2. 源端只读基线已记录（库名、字符集、状态、描述与账号权限线索），需要时已刷新。
3. 目标现状已由绑定目标实例的只读查询核对（与源端查询分开声明）；每个待迁库已归入分流之一，栈外库的归属与维护方已核实。
4. 同名库的归属、状态、字符集三项均已核实；不明项已复查，未默认缺失或可接管。
5. 新建库的字符集按目标引擎分支选定，库名满足官方长度与大小写规则、在目标实例内唯一，描述规则按创建专题核对。
6. 建库资源与消费其 `DBName` 返回值的输出同处一个有效分支；库名输出读 `Fn::GetAtt` 的 `DBName`，只读清单顶层返回是 `DBNames`/`Databases`，不用输入参数、逻辑 ID 或另一资源返回顶替。
7. 变更前保留只读清单、归属确认与变更批准；既有同名库未被重复声明，也未为「对齐字符集」改绑不可更新字段，不因消冲突删除、覆盖或接管既有库；移除或替换本栈声明前已核实删除后果。

迁移后：

8. 重查目标实际库名、字符集与状态：绑定目标实例的数据源设 `RefreshOptions: Always` 并更新栈后重读，或经控制台复核，不用声明或输出代替。
9. 栈外既有库仍在且未被覆盖、删除或改字符集；描述更新只发生在本栈管理的资源上且符合官方规则，确需变更的按官方路径执行并记录结果。
10. 源端配置未被改写；账号授权落地另按 [迁移授权配置并保护既有授权](knowledge://clouds/aliyun/products/rds/privilege-migration.md) 核对，源实例能否释放另按 [配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md) 决策。
11. 配置落地不等于数据迁移完成，数据搬迁与切换验证按官方 RDS 迁移方案另行执行。

## 易错边界

- 把新建声明当导入或字符集对齐手段；同名同字符集仍重复声明，同名异字符集新建「覆盖」或承诺原地改配，或改绑三项不可更新字段消冲突。
- 归属或状态不明就按缺失新建，把 `Creating`、`Deleting` 瞬时状态当最终配置，或用创建型资源试探云端结果。
- 用源端清单判目标「缺失」，源/目标共用一个数据源或参数，用 `DBNames` 判字符集，或沿用默认不刷新的旧清单做迁移后核对。
- 报输入参数或返回属性错误时按创建专题排查：核对调用方明确绑定、参数命名与下游引用，分清创建型返回 `DBInstanceId`/`DBName` 与只读数据源返回 `DBNames`/`Databases`。
