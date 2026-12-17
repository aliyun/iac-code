# PolarDB-X 数据库创建与查询操作决策

本页处理数据库对象层的复用、同栈创建、创建后查询、依赖与参数表达。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)；字段类型、枚举与返回属性见 [PolarDB-X 数据库能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。官方资源文档：[`ALIYUN::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)、[`DATASOURCE::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)。

## 决策顺序

先按调用方诉求定位对象层动作，再核对依赖与参数表达。字段类型、枚举、长度与返回属性见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)；既有库变更可行性见[数据库配置变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)。

层级判断、资源选择、变更可行性与拆分选型的路由见[产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。本页补充三条对象层结论：

- **复用既有数据库**：数据库已由其他栈或控制台管理、本栈只需读取属性时，仅声明 `DATASOURCE::DRDS::DrdsDB` 并传入已知 `DrdsDatabaseName`，不要为查询而重复创建数据库；栈更新后是否要最新库属性见[只读查询刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)。
- **同栈创建**：数据库生命周期由本栈管理或调用方明确要求创建/创建时配置时，声明 `ALIYUN::DRDS::DrdsDB`，由调用方提供已存在的 `DrdsInstanceId` 与确定的库名；拆分方式未定时见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)。
- **创建后查询 / 只创建不查询**：本栈创建且调用方要求输出属性或下游确需属性时，先创建、再按同一库名查询并让查询等待创建完成（建库资源没有可引用返回属性）；无数据库属性需求时不默认追加数据源，产品能力验证也不是追加查询的理由。

## 依赖与对象标识

- 创建侧必须已有可用实例：`DrdsInstanceId` 指向 PolarDB-X/DRDS 实例；实例不存在或 ID 错误时，数据库资源无法补救。
- **业务标识符即逻辑 ID**：调用方把某业务名称映射到 DrdsDB 且要求只读既有对象、不接管生命周期时，该名称是资源逻辑 ID，不是 ROS 资源导入/接管功能；只读查询用 `DATASOURCE::DRDS::DrdsDB`，不要据此改用 `ALIYUN::DRDS::DrdsDB` 或搜索“导入”类功能。
- 查询侧必须已有已知库名：`DrdsDatabaseName` 是数据库名。同栈创建后查询时，应与创建侧 `DbName` 引用同一参数或同一可核实来源，避免两处手写漂移。
- 同栈创建后查询必须显式 `DependsOn` 或使用等效引用依赖；库名相同本身不保证执行顺序。
- 复用既有实例、账号或 RDS/PolarDB 存储时直接复用其 ID；需要同栈创建时，先选用对应前置资源并建立依赖。DrdsDB 不创建或授权这些对象；实例级账号的新建与库权限声明由 `ALIYUN::DRDS::Account` 承担，前提与逐项变更判定见[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)。同栈新建底层 RDS 还是复用已就绪 RDS，决定建库时序标志 `DbInstanceIsCreating` 的取值，见[建库时序标志取值](knowledge://clouds/aliyun/products/polardbx/database-creation-timing.md)。
- `Password` 等敏感值应经模板参数传入，不在模板、输出或文档中硬编码明文；是否启用 `NoEcho` 按调用方明确要求执行。

## 参数表达

绑定、命名、类型、参数键与 `AllowedValues`/`NoEcho` 的完整规则见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)，本页不重复；参数键定义见 [ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。对象层只需额外确认：

- 创建侧库名 `DbName` 与数据源查询条件 `DrdsDatabaseName` 是两个字段，同栈创建后查询时引用同一参数或同一可核实来源，不两处手写。
- 调用方点名的属性一律按外部输入参数化，不因 schema 可选而省略，也不为“更完整”补齐未点名的可选默认值。
- 调用方逐项指定的资源类型、逻辑 ID、字段绑定、输出表达式、条件与参数元数据原样保留，不新增未点名的元数据键。
- **离线定稿，不重复查阅**：绑定与参数键语义已在能力页按官方语法核实，据此即可定稿；不必转读跨产品通用模板风格页复核同一结论，也不必全库检索模板骨架或同名资源页，边界见[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)。模板自身的 JSON 解析与逐项约束回读照常执行。

## 查询输出与刷新

- 数据库属性只从 `DATASOURCE::DRDS::DrdsDB` 获取，经 `Fn::GetAtt` 读已核实返回属性，不回显输入参数；建库资源没有可引用返回属性。清单与官方语义见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)，属性名与直觉冲突时按官方释义处理，见[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)。
- 输出属性的类型与完整语义以官方文档为准，需要类型转换、数值运算或业务判断时不按属性名推断。
- `RefreshOptions` 只在调用方要求刷新控制时写入：指定取值时按指定值写入并保持引用关系，仅点名未给值时按外部输入参数化。默认 `Never` 在栈更新时不重查，取值判定与更新后输出复核见[只读查询刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)。

## 排错顺序

- **变更类诉求**：要求修改既有库的拆分方式、挂载 RDS 实例、存储类型、库名、编码、账号或密码时，先按[PolarDB-X DrdsDB 数据库配置变更可行性与提交前排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)逐项核对“允许更新”；官方属性表全部属性均为“否”，命中后先决定替代路径，不把改模板属性当作生效路径，也不臆测报错或替换行为。
- **输入参数类错误**：先核对调用方显式资源逻辑 ID 与派生参数名，再逐个资源检查每个 `Ref` 绑定的属性；数据源 `DrdsDatabaseName` 只绑库名，创建资源 `DrdsInstanceId` 只绑实例 ID，`RefreshOptions` 只属于数据源。检查是否误用另一资源的输入、是否误加未要求的 `Required`/`Description`/`AllowedValues`，以及下游引用是否仍指向原逻辑 ID。被点名覆盖官方完整枚举的参数按[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)反向核对取值集合与排列顺序。
- **类型或输出错误**：创建与只读查询支持的返回属性不同，不同创建资源之间也不同。`ALIYUN::DRDS::DrdsDB` 没有 `Fn::GetAtt` 返回属性，库属性只来自数据源的已核实返回属性，并经 `Fn::GetAtt` 读取，不回显输入参数。同为创建资源的 `ALIYUN::DRDS::Account` 官方提供 `Fn::GetAtt` 返回（账号名、访问地址、账号类型等），账号侧输出与变更判定见[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)，不要把建库资源的“无返回属性”结论套到账号资源。返回属性释义与字段名直觉冲突时以官方释义为准，不改绑其他属性，见[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)。
- **栈更新后输出仍是旧值**：库侧已变而数据源输出未变时，先核对 `RefreshOptions` 是否仍为默认 `Never`；需要最新值时显式改 `Always` 再更新栈，并按[只读查询刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)的步骤复核，不臆测报错行为。
- **查询早于创建**：先确认创建资源成功，并核对 `DependsOn` 或等效依赖与两侧库名一致。
- **可选字段滥用**：`RefreshOptions`、拆分字段、编码、账号和密码只在调用方要求或官方条件必填时写入，不为了“更完整”而补齐可选默认值。
- **对象标识混用**：实例 ID、库名和底层 RDS 实例 ID 分别服务不同字段；填写前先确认对象类型，不靠参数名猜测。
