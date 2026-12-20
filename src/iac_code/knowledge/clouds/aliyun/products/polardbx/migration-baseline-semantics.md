# PolarDB-X 既有库迁移前的只读基线与返回属性语义核对

本页面向准备迁移既有 PolarDB-X 1.0（DRDS）数据库配置、先只读查询现状的用户：用 `DATASOURCE::DRDS::DrdsDB` 建立迁移前基线时，按官方释义而不是字段名理解返回属性，并划清查询结果证明不了什么。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)；输入、类型与返回属性清单见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。释义依据 [`DATASOURCE::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)的返回值一节。

## 何时采用

- 迁移、重建或另行建库前，先只读记录现状（库名、拆分模式、数据库类型、实例角色、Schema ID、创建时间）作为对照基线。
- 已有查询结果，但字段名与理解不一致（例如把 `SplitMode` 当拆分方式），要判定按哪套释义记录基线。
- 需要在不改动既有库的前提下取证：查询不创建、不修改、不删除数据库，也不接管其生命周期；迁移动作本身不由该资源执行。
- 不适用于新库拆分选型（见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)）、栈更新后是否重查（见[刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)）、产品/实例形态升级（见[产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)）。

## 依赖与前提

- 库已存在且库名已知：数据源必填输入只有 `DrdsDatabaseName`，没有实例 ID 输入；官方返回值一节的 6 个已核实返回属性中也没有实例 ID，查询结果不能确认该库属于哪个实例。所属实例须在基线中由调用方另行注明（向控制台或管理该库的栈确认），不能用 `Schema` 或 `InstRole` 代替；迁移目标实例的前提由库的管理方或实例侧资料确认，不靠库名推断。
- 基线值经 `Fn::GetAtt` 读返回属性，不用输入参数回显；输入 `DrdsDatabaseName` 与同名返回属性一个是查询条件、一个是查询结果。
- 基线时效取决于查询时点与刷新策略：默认 `RefreshOptions=Never` 时栈更新不重查，输出沿用上一次查询结果。要确认现状按[刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)复核，别把旧快照当当前状态。
- 迁移目标侧前提（实例、账号与授权、底层存储）不由数据源提供，也不由本页判定；既有垂直拆分库迁入模板前的逐实例逐库核对见[既有垂直拆分库迁入前核对](knowledge://clouds/aliyun/products/polardbx/vertical-db-migration-readiness.md)。
- **不用创建资源接管既有库**：`ALIYUN::DRDS::DrdsDB` 只在已有实例上新建数据库，不导入或接管既有对象；库名相同不代表同一对象，同名重建按核对项 5、6 以 `Schema` 与 `CreateTime` 区分，避免把新建库当成既有库的保护或迁移结果。只读基线只声明 `DATASOURCE::DRDS::DrdsDB`，不为“保护既有库”把既有库写进建库资源属性。

## 官方释义：两个反直觉字段

- 迁移基线以数据源官方返回值一节的逐属性释义为准：`StorageType`＝数据库拆分模式、`SplitMode`＝数据库类型，与字段名直觉相反。其他官方摘录不构成反证：资源目录/能力页摘要只列出已收录的返回属性名，不展示语义对照；官方拆分专题摘录即使用 `SplitMode` 谈“了解实际拆分情况”、变更专题摘录只判定属性不可原地更新，也未给出相反的逐属性释义。措辞不一致时按返回值一节记录基线并保留差异，不引入第三种解释。把 `SplitMode` 读成拆分方式、把 `StorageType` 读成存储介质都是误读，二者不可互换，迁移基线里必须分列两栏。本产品各专题已按同一释义表述；其余返回属性的一句话释义见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。
- 官方摘录只给出一句话释义，未给出各返回属性的类型、取值集合、格式与时区。需要类型转换、数值比较或完整语义时查[官方返回值说明](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)，不据属性名推断：不把 `InstRole` 猜成主备或读写角色，也不假定 `CreateTime` 的格式与时区。
- 创建资源的 `Type`（`HORIZONTAL`/`VERTICAL`）与 `DbInstType`（`RDS`/`POLARDB`）是创建侧输入枚举，不是数据源返回值的取值白名单；官方摘录未给出 `StorageType`、`SplitMode` 的返回取值，不能把查询值直接回填创建属性，也不能假设两侧取值一致。
- `Schema` 是系统为拆分后数据库分配的 Schema ID，不是库名，也不是 `DrdsInstanceId` 或底层 RDS 实例 ID；`InstRole` 描述角色，不表达实例规格或产品版本。下游把这些返回值当库名、实例标识或连接信息时的绑定判定与取值来源见[DrdsDB 常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md)。

## 迁移前只读基线核对项

逐项记录原样取值，不改写成本地术语，并注明查询时点：

1. **库名**：返回属性 `DrdsDatabaseName`（官方释义：数据库名称）与待迁移库一致；同栈创建后查询时与创建侧 `DbName` 同源。
2. **拆分模式**：`StorageType`（官方释义：数据库拆分模式），保留原始取值字符串，作为迁移后拆分模式的对照项。
3. **数据库类型**：`SplitMode`（官方释义：数据库类型），与第 2 项分开记录，避免两栏互换而误判迁移基线。
4. **实例角色**：`InstRole`（官方释义：实例角色），记录查询时的角色；角色对迁移窗口与读写切换的影响属实例侧判断，官方摘录未给出取值含义，需查实例侧资料。
5. **Schema ID**：`Schema`（官方释义：系统为拆分后的数据库分配的 Schema ID），用于与迁移后系统分配的 Schema 对照，不当作库名使用。
6. **创建时间**：`CreateTime`（官方释义：数据库创建时间），确认对象是预期的既有库，识别同名重建或换库；跨格式或跨时区比较前先核对官方说明。
7. **基线时效**：注明本次查询是否发生在最近一次栈更新之后、`RefreshOptions` 是 `Never` 还是 `Always`；`Never` 下的输出可能是上一次查询快照。该属性参数化时以本次实际传入的取值为准，不按模板默认值或字面量推断。

## 查询结果不能证明什么

- **不能证明可原地更新**：`ALIYUN::DRDS::DrdsDB` 官方属性表全部 10 个属性“允许更新”均为“否”，查到现状不等于能改现状；变更诉求按[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)判定并先定替代路径。
- **不能证明无损迁移或迁移可行**：数据源只读属性，不校验数据一致性、兼容性、停机窗口或迁移步骤；这些不在 ROS 资源正文中，需按官方数据库管理/迁移资料与目标环境核实（可从 [PolarDB-X 产品说明](https://help.aliyun.com/zh/polardb/polardb-for-xscale/what-is-polardb-for-xscale/) 进入）。
- **不能把产品层“无损升级”当库迁移结论**：标准版原地升级企业版是实例/版本层能力，见[产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)，与库配置迁移不是同一件事。
- **不能证明拆分设计合理**：数据源不校验拆分设计、账号授权与实例数量上限，新库设计见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)。

## 发现语义冲突时的处理步骤

1. **先停推断**：把冲突写成“属性名＋本地或他处释义＋官方释义”三元组，定位哪一栏被误读（典型是把 `SplitMode` 当拆分模式）。
2. **以官方释义为准**：统一为 `StorageType`＝数据库拆分模式、`SplitMode`＝数据库类型，据此重记基线；本地专题与官方冲突时保留差异并按官方记录，不引入第三种解释。
3. **核对目标环境**：仅当目标环境实际返回值或 schema 与官方释义冲突时，查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)或实时 `GetResourceType`；保留差异与未核实点，资料入口见[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)。隔离环境无法联网时，按已核实的官方释义记录基线并把冲突列为未核实点，只读查询与基线记录可继续，但这不等于冲突已消解，第 4 步仍适用。
4. **冲突未消解不推进变更**：不按误读基线选迁移或替代路径，也不据字段名改绑其他属性；记录未核实点，回到[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)决定路径。
5. **修正后复核输出**：确认输出仍 `Fn::GetAtt` 该数据源返回属性、不是回显输入参数，并按[刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)与库侧实际值逐项比对。

## 容易踩什么坑

- **按名猜义**：把 `StorageType` 当存储介质、`SplitMode` 当拆分方式或互换二者，基线从一开始就错。
- **把查询当验收**：查询成功只说明库存在且属性可读，不代表可原地更新、可无损迁移或迁移方案已验证。
- **用旧快照当现状**：默认 `Never` 下栈更新不重查，基线要注明时效。
- **对象标识混用**：`Schema`、`InstRole` 不是库名或实例 ID，不能互相替代。
- **把输入枚举当返回取值**：官方摘录未给出返回属性取值集合，创建侧枚举不能反过来当返回值的校验白名单。
- **为“验证能力”追加查询**：无基线或下游取值需求时不追加数据源。
