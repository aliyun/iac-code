# PolarDB-X 数据库创建与查询操作决策

本页处理 PolarDB-X 1.0（DRDS）路径的数据库对象层复用、同栈创建、创建后查询与依赖；当前 PolarDB-X（2.0）用 `ALIYUN::PolarDBX::Database` 建库，其模式选择、必填输入与返回属性见[建库模式与账号授权选型](knowledge://clouds/aliyun/products/polardbx/database-mode-selection.md)。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)；字段类型、枚举与返回属性见 [PolarDB-X 数据库能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。官方资源文档：[`ALIYUN::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)、[`DATASOURCE::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)。

## 决策顺序

先按业务诉求定位对象层动作，再核对依赖与取值来源。字段类型、枚举、长度与返回属性见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)；既有库变更可行性见[数据库配置变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)。

层级判断、资源选择、变更可行性与拆分选型的路由见[产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。本页补充三条对象层结论：

- **复用既有数据库**：数据库已由其他栈或控制台管理、本栈只需读取属性时，仅声明 `DATASOURCE::DRDS::DrdsDB` 并传入已知 `DrdsDatabaseName`，不要为查询而重复创建数据库；栈更新后是否要最新库属性见[只读查询刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)。
- **同栈创建**：数据库生命周期由本栈管理或调用方明确要求创建/创建时配置时，声明 `ALIYUN::DRDS::DrdsDB`，由调用方提供已存在的 `DrdsInstanceId` 与确定的库名；拆分方式未定时见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)。
- **创建后查询 / 只创建不查询**：本栈创建且调用方要求输出属性或下游确需属性时，先创建、再按同一库名查询并让查询等待创建完成（`ALIYUN::DRDS::DrdsDB` 没有可引用返回属性；`ALIYUN::PolarDBX::Database` 有返回属性，直接 `Fn::GetAtt` 读取，不为读库名追加数据源）；无数据库属性需求时不默认追加数据源，产品能力验证也不是追加查询的理由。

## 依赖与对象标识

- 创建侧必须已有可用实例：`DrdsInstanceId` 指向 PolarDB-X/DRDS 实例；实例不存在或 ID 错误时，数据库资源无法补救。
- **只读既有对象不等于接管**：需求要求只读既有库、不接管生命周期时，用 `DATASOURCE::DRDS::DrdsDB` 查询，不要改用 `ALIYUN::DRDS::DrdsDB`，也不是 ROS 资源导入/接管功能。
- 查询侧必须已有已知库名：`DrdsDatabaseName` 是数据库名。同栈创建后查询时，应与创建侧 `DbName` 引用同一参数或同一可核实来源，避免两处手写漂移。
- 同栈创建后查询必须显式 `DependsOn` 或使用等效引用依赖；库名相同本身不保证执行顺序。
- 复用既有实例、账号或 RDS/PolarDB 存储时直接复用其 ID；需要同栈创建时，先选用对应前置资源并建立依赖。DrdsDB 不创建或授权这些对象；实例级账号的新建与库权限声明由 `ALIYUN::DRDS::Account` 承担，前提与逐项变更判定见[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)。同栈新建底层 RDS 还是复用已就绪 RDS，决定建库时序标志 `DbInstanceIsCreating` 的取值，见[建库时序标志取值](knowledge://clouds/aliyun/products/polardbx/database-creation-timing.md)。
- `Password` 等敏感值经输入传入，不在模板、输出或文档中硬编码明文。

## 查询输出与刷新

- 数据库属性只从 `DATASOURCE::DRDS::DrdsDB` 获取，经 `Fn::GetAtt` 读已核实返回属性，不回显输入参数；DRDS 建库资源没有可引用返回属性。清单与官方语义见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)，属性名与直觉冲突时按官方释义处理，见[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)。
- 输出属性的类型与完整语义以官方文档为准，需要类型转换、数值运算或业务判断时不按属性名推断。
- `RefreshOptions` 只在调用方要求刷新控制时写入：指定取值时按指定值写入并保持引用关系，仅点名未给值时按外部输入参数化。默认 `Never` 在栈更新时不重查，取值判定与更新后输出复核见[只读查询刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)。

## 排错顺序

DrdsDB 常见故障与配置排查统一见[DrdsDB 常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/drdsdb-troubleshooting.md)：输出误绑定判定（`Schema`/`InstRole`/`DrdsDatabaseName` 用途与访问地址来源）、输入参数问题、类型或输出错误、配置变更与刷新旧值、查询早于创建、可选字段滥用与对象标识混用。本页保留复用、同栈创建、创建后查询与依赖的操作决策。
