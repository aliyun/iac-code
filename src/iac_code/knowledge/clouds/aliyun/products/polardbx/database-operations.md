# PolarDB-X 数据库创建与查询操作决策

本页处理数据库对象层的复用、同栈创建、创建后查询、依赖与参数表达。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)；字段类型、枚举与返回属性见 [PolarDB-X 数据库能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。官方资源文档：[`ALIYUN::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)、[`DATASOURCE::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)。

## 决策顺序

调用方已逐项写明绑定、命名、类型与元数据时，按其约定直接执行并逐项回读模板；调用方写出的命名规则本身（如“按逻辑 ID 拼接属性原名”）即视为已写明，不是读本页的理由。本页用于约定缺失、依赖设计或排错。调用方已写明在既有实例上建库、字段与创建后查询顺序时，产品形态专题不再是前置：直接核对创建时条件字段（见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)）与依赖（见下方“依赖与对象标识”），写模板并回读；仅当出现既有库变更诉求时转[数据库配置变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)。只需某属性的官方枚举、类型、长度或返回属性时，[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)即终点，点名覆盖官方完整枚举的 `AllowedValues` 规则已在该页写全，不需要为确认它转读本页。此时不为通用骨架、默认最佳实践或参数语法读取 ROS 专题，也不让 `Label`、`AssociationProperty` 等建议覆盖“只写指定字段”的调用方约束；仅本页未覆盖的模板结构或参数语法问题才查通用规范。

层级判断、资源选择、变更可行性与拆分选型的路由见[产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。本页补充三条对象层结论：

- **复用既有数据库**：数据库已由其他栈或控制台管理、本栈只需读取属性时，仅声明 `DATASOURCE::DRDS::DrdsDB` 并传入已知 `DrdsDatabaseName`，不要为查询而重复创建数据库；栈更新后是否要最新库属性见[只读查询刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)。
- **同栈创建**：数据库生命周期由本栈管理或调用方明确要求创建/创建时配置时，声明 `ALIYUN::DRDS::DrdsDB`，由调用方提供已存在的 `DrdsInstanceId` 与确定的库名；拆分方式未定时见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)。
- **创建后查询 / 只创建不查询**：本栈创建且调用方要求输出属性或下游确需属性时，先创建、再按同一库名查询并让查询等待创建完成（创建资源没有可引用返回属性）；无数据库属性需求时不默认追加数据源，产品能力验证也不是追加查询的理由。

## 依赖与对象标识

- 创建侧必须已有可用实例：`DrdsInstanceId` 指向 PolarDB-X/DRDS 实例；实例不存在或 ID 错误时，数据库资源无法补救。
- **业务标识符即逻辑 ID**：调用方把某业务名称映射到 DrdsDB 且要求只读既有对象、不接管生命周期时，该名称是资源逻辑 ID，不是 ROS 资源导入/接管功能；只读查询用 `DATASOURCE::DRDS::DrdsDB`，不要据此改用 `ALIYUN::DRDS::DrdsDB` 或搜索“导入”类功能。
- 查询侧必须已有已知库名：`DrdsDatabaseName` 是数据库名。同栈创建后查询时，应与创建侧 `DbName` 引用同一参数或同一可核实来源，避免两处手写漂移。
- 同栈创建后查询必须显式 `DependsOn` 或使用等效引用依赖；库名相同本身不保证执行顺序。
- 复用既有实例、账号或 RDS/PolarDB 存储时直接复用其 ID；需要同栈创建时，先选用对应前置资源并建立依赖。DrdsDB 不创建或授权这些对象。
- `Password` 等敏感值应经模板参数传入，不在模板、输出或文档中硬编码明文；是否启用 `NoEcho` 按调用方明确要求执行。

## 参数表达

把外部输入暴露为模板参数时，逐项核对绑定、类型与元数据（参数键完整定义见 [ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）：

- **逐属性绑定**：每个资源属性的 `Ref` 指向与之一一对应的输入参数；创建侧库名是 `DbName`，数据源查询条件是 `DrdsDatabaseName`，两者不能互相替代。不要借用另一资源的输入参数，也不要把业务/生命周期开关参数当作属性取值来源；开关只用于 `Condition` 或输出条件。
- **可选属性点名即输入**：调用方写明“另传属性”但未给取值时，该属性仍按外部输入处理：建立一一对应参数，用资源逻辑 ID+属性原名命名，类型按资源定义；需求要求无默认值时不加 `Default`。只有调用方给出固定取值，或官方默认值已核实且任务允许使用默认，才写字面量。该规则不改变官方可选性、默认值或刷新语义；不因 schema 可选省略点名属性，也不为寻找默认值或相似写法转读在线资料或其他产品页面。
- **显式绑定优先**：调用方写明“某标识符对应某产品的某资源”时，该标识符就是资源逻辑 ID，不是输出名或跨栈导出名；资源逻辑 ID、按逻辑 ID 派生的参数名和下游 `Ref`/`Fn::GetAtt` 引用目标都保持该显式绑定，不要整体改名。模板内部引用能解析不等于符合显式绑定。
- **类型遵循资源定义**：`InstDbName`、`RdsInstance` 对应 `Json` 参数；`DbInstanceIsCreating` 对应 `Boolean`；字符串字段对应 `String`。Json 列表内容仍须按官方结构逐项自查。调用方点名专用参数承载某属性时，参数类型取所绑属性的官方类型（如 `RefreshOptions` 为 String）；通用的类型/NoEcho 规则只作用于实际为该类型的参数，不据此把专用参数改成 Json。
- **无默认值表达必填输入**：调用方要求“无默认值的必填参数”时，检查参数没有 `Default` 且资源属性 `Ref` 指向该参数；“必填”本身不是添加 `Required` 的依据。官方参数语法说明 `Required` 仅在前端体现效果，不影响验证；只有调用方点名该元数据时才写。
- **只写调用方要求的参数键**：参数定义除 `Type` 外的 `NoEcho`、`AllowedValues`、`Default`、`Required`、`Description` 等键，都要能在调用方需求中找到明确依据；找不到就不添加。调用方说明参数用途或取值含义，不等于点名 `Description`；除非逐项要求，不写该键。资源 schema 枚举与列表长度仍由资源层校验，未被点名时省略参数级镜像不会丢失产品约束；被点名的限制按下方两条写入。
- **`AllowedValues` 只用于调用方点名的取值限制**：调用方为具体参数逐字列出允许取值时才写；泛泛写“指定的取值限制使用 `AllowedValues`”而未点名参数或取值，不构成任何参数级限制。未被点名的参数不自动镜像资源定义里的官方枚举。
- **点名“覆盖官方完整枚举”即显式限制**：调用方要求某入口参数覆盖某属性的官方完整枚举时，这就是该参数的取值限制，按[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)已核实的该属性枚举逐项写入 `AllowedValues`，不增删、不改写取值，也不因“资源层会校验”而省略；调用方指定排列顺序（如 ASCII 升序）时按其要求排列，未指定时保持官方文档顺序。该限制只作用于被点名的参数，参数类型仍取所绑属性的官方类型（如 `RefreshOptions` 为 String），不因写了枚举改用其他类型。
- **`NoEcho` 按明确要求且注意类型边界**：官方参数语法声明只有 String 参数支持 `NoEcho`。`Password` 为 String，可用；在 `InstDbName`、`RdsInstance` 对应的 `Json` 参数上设置属于官方声明范围之外的用法，是否生效或报错以目标环境为准。调用方明确要求时按约定写入，但不扩散到其他参数。

## 查询输出与刷新

- 数据库属性只从 `DATASOURCE::DRDS::DrdsDB` 获取；可用输出清单与创建资源的返回值边界见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。
- 输出属性的类型与完整语义以官方文档为准；需要类型转换、数值运算或业务判断时，不要根据属性名推断。
- `RefreshOptions` 只在任务明确要求刷新控制时写入；任务指定取值时按指定值写入并保持引用关系不变，仅点名而未给值时按上节“可选属性点名即输入”参数化。枚举与默认值见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)；默认 `Never` 在栈更新时不重新查询，需要最新库属性时是否显式 `Always` 的判定与输出复核见[只读查询刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)。

## 排错顺序

- **变更类诉求**：要求修改既有库的拆分方式、挂载 RDS 实例、存储类型、库名、编码、账号或密码时，先按[PolarDB-X DrdsDB 数据库配置变更可行性与提交前排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)逐项核对“允许更新”；官方属性表全部属性均为“否”，命中后先决定替代路径，不把改模板属性当作生效路径，也不臆测报错或替换行为。
- **输入参数类错误**：先核对调用方显式资源逻辑 ID 与派生参数名，再逐个资源检查每个 `Ref` 绑定的属性；数据源 `DrdsDatabaseName` 只绑库名，创建资源 `DrdsInstanceId` 只绑实例 ID，`RefreshOptions` 只属于数据源。检查是否误用另一资源的输入、是否误加未要求的 `Required`/`Description`/`AllowedValues`，以及下游引用是否仍指向原逻辑 ID。被点名覆盖官方完整枚举的参数反向核对：`AllowedValues` 是否漏写、取值集合是否与官方枚举完全一致、排列顺序是否符合调用方要求。
- **类型或输出错误**：创建与只读查询支持的返回属性不同。创建资源没有 `Fn::GetAtt` 返回属性；库属性只来自数据源的已核实返回属性，并经 `Fn::GetAtt` 读取，不回显输入参数。
- **栈更新后输出仍是旧值**：库侧已变而数据源输出未变时，先核对 `RefreshOptions` 是否仍为默认 `Never`；需要最新值时显式改 `Always` 再更新栈，并按[只读查询刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)的步骤复核，不臆测报错行为。
- **查询早于创建**：先确认创建资源成功，再确认 `DependsOn` 或等效依赖和两侧库名一致。
- **可选字段滥用**：`RefreshOptions`、拆分字段、编码、账号和密码只在调用方要求或官方条件必填时写入，不为了“更完整”而补齐可选默认值。
- **对象标识混用**：实例 ID、库名和底层 RDS 实例 ID 分别服务不同字段；填写前先确认对象类型，不靠参数名猜测。
