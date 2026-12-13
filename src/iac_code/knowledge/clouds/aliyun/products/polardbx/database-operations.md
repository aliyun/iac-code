# PolarDB-X 数据库创建与查询操作决策

本页回答何时复用既有 PolarDB-X 1.0（DRDS）数据库、何时同栈创建，以及创建与查询如何衔接。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)；新建库的水平/垂直拆分选型见 [PolarDB-X 数据库拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)；字段能力、枚举与 Schema 边界见 [PolarDB-X 数据库能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)；官方资源文档：[`ALIYUN::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)、[`DATASOURCE::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)。

## 何时采用

- **复用已有数据库**：数据库已由其他栈或控制台管理，本栈只需要读取属性时，只声明 `DATASOURCE::DRDS::DrdsDB` 并传入已知 `DrdsDatabaseName`。不要为了查询而重复创建数据库，也不要为无关的创建资源添加依赖。
- **同栈创建数据库**：数据库生命周期由本栈管理时，声明 `ALIYUN::DRDS::DrdsDB`，并由调用方提供已存在的 `DrdsInstanceId` 和确定的库名。
- **创建后查询**：本栈创建数据库且需要输出或复用其属性时，同时使用两个资源：先创建，再按同一库名查询。查询输出应来自数据源的已核实返回属性。
- **只创建不查询**：任务不需要数据库属性时，不要默认追加数据源资源；查询能力只在任务要求或后续资源确需属性时引入。
- **复用底层实例或存储**：已有实例、账号、RDS/PolarDB 存储直接复用其 ID；需要同栈创建时，先选用对应前置资源并建立依赖，再创建数据库。`ALIYUN::DRDS::DrdsDB` 本身不承担这些对象的创建。
- **新建库先定拆分方式**：大表分库分表选水平拆分，汇聚多个既有 RDS 库选垂直拆分；字段组合、数量上限与账号前提见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)，本页不重复字段细节。

## 依赖什么

- 创建侧需要可用且已存在的实例 ID：`DrdsInstanceId` 指向 DRDS / PolarDB-X 1.0 实例；实例不存在或 ID 错误时，数据库资源无法补救。
- 查询侧需要已存在且库名已知的数据库：`DrdsDatabaseName` 是数据库名。同栈场景应与创建侧 `DbName` 引用同一参数或同一可核实来源，避免两处手写后漂移。
- 同栈创建后查询时，必须让查询资源等待创建完成，例如显式 `DependsOn` 或等效引用依赖；只把库名写成相同并不能保证执行顺序。
- 涉及拆分、底层存储或账号时，还要满足对应实例、数据库和账号权限前提。这些前提由调用方或既有资源满足，数据库资源不会自动创建或授权；拆分场景的具体前提与误配检查见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)。
- `Password` 等敏感值应经启用 `NoEcho` 的模板参数传入，不在模板、输出或文档中硬编码明文；这是模板安全实践，不是官方资源字段的额外校验规则。

## 创建参数的绑定、必填与敏感值表达

把库名、拆分字段、账号密码等外部输入暴露为模板参数时，逐项核对绑定、类型与必填表达（参数键的完整定义见 [ROS 模板参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）：

- **逐属性核对绑定**：外部输入逐项引用时，每个资源属性的 `Ref` 应指向与它一一对应的输入参数，逐项回读确认没有错位，也不要借用另一资源的输入。创建侧库名是 `DbName`；`DATASOURCE::DRDS::DrdsDB` 的 `DrdsDatabaseName` 是查询条件，不是创建输入，两者不能互相替代。
- **显式绑定优先于派生命名**：调用方需求中“某标识符对应某产品的某资源”这类语句是对资源逻辑 ID 的显式绑定：该标识符就是这个资源的逻辑 ID，不是输出名或跨栈导出名，也不应被资源类型短名替代。资源逻辑 ID、按逻辑 ID 拼接派生的参数名，以及下游 `Ref`/`Fn::GetAtt` 的引用目标都必须与该显式绑定保持一致，不要整体改名。模板内部处处自洽（引用都能解析）不代表符合显式绑定；逻辑 ID 偏离调用方命名会同时造成输入参数、输出引用与资源属性核对失败。
- **类型遵循资源定义**：`InstDbName`、`RdsInstance` 是列表，对应参数用 `Json`；`DbInstanceIsCreating` 是布尔，对应参数用 `Boolean`；其余字符串字段用 `String`。不要把所有输入一律写成 `String`；`Json` 列表的内容仍须按官方结构自查（见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)）。
- **必填靠省略 `Default` 表达**：按官方参数语法，创建资源栈时未传值且参数没有默认值，ROS 会直接报错，这就是“无默认值的必填参数”的正确表达。`Required` 属性官方明确“仅在前端体现效果，并不影响参数的验证”，不要把写 `Required: true` 当作必填校验手段。资源属性的必填性（数据源 `DrdsDatabaseName` 必填、`RefreshOptions` 可选）与模板参数的必填性是两层约束：参数是否必填由调用方的输入要求决定，不从属性可选性反推参数元数据。
- **只写调用方要求的参数字段**：调用方逐项给定参数要求时，参数定义只写被要求的字段；`Required`、`Description` 等仅控制台展示的元数据未被要求时不添加。是否写入取决于调用方的明确要求。
- **`AllowedValues` 的判据是调用方逐项列举取值**：只有调用方在需求文字中为某个具体参数逐字列出允许取值（如写明“该参数仅允许取值 A、B”）时，才构成“指定的取值限制”，才在该参数上写 `AllowedValues`。调用方仅泛泛写“对指定的取值限制使用 `AllowedValues`”而未逐项列举取值时，这只是写法约定，视为未指定任何参数级取值限制，所有参数都不写；不要把“指定的”解释成“资源定义里规定的”，也不要把“类型遵循资源定义”当作镜像枚举的授权。资源 schema 自带的官方枚举（如 `Type`、`DbInstType` 的允许值，见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)）与列表长度约束属于资源层校验，由 ROS 在资源属性处按资源定义执行；参数级 `AllowedValues` 是叠加在资源校验之上的额外校验层，多写会改变输入契约，需求同时要求“只用要求的字段、不另加元数据”时，每个未被要求的参数键都算违约。
- **交付前逐参数自查**：写完模板后，对每个参数列出除 `Type` 外的全部键（如 `NoEcho`、`AllowedValues`、`Default`、`Required`），为每个键在调用方需求中找到对应的原文语句；找不到对应原文的键一律删除。需求语句含糊时按不额外加键的最小解释执行——资源 schema 的枚举与必填校验仍在资源层生效，省略参数级镜像不会丢失产品约束。`NoEcho` 同理只写在调用方明确点名的参数上（含明确要求的 Json 参数与密码类参数），不扩散到其他参数。
- **`NoEcho` 的官方支持范围是 String 参数**：官方参数语法明确“只有 String 类型的参数支持 NoEcho 属性”。`Password` 为 String，可用 `NoEcho` 隐藏；在 `InstDbName`、`RdsInstance` 对应的 `Json` 参数上设置 `NoEcho` 属于官方声明支持范围之外的用法，是否隐藏、是否报错以目标环境校验为准，不要假定其必然生效或必然非法。调用方对参数键值有明确约定时按约定写入，并保留该边界意识。

## 查询输出与刷新

- 数据库属性只从 `DATASOURCE::DRDS::DrdsDB` 获取；可用输出清单与创建资源的返回值边界见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。
- 输出属性的类型与完整语义以官方文档为准；需要类型转换、数值运算或业务判断时，不要根据属性名推断。
- `RefreshOptions` 只在任务明确要求刷新控制时写入；任务指定取值时按指定值写入并保持引用关系不变。允许值与未确认语义见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。

## 容易踩什么坑

- **查询早于创建**：同栈场景缺少依赖时，查询可能在数据库尚未可用时执行。排错时先确认创建资源成功，再确认依赖关系和两侧库名一致。
- **从错误资源取属性**：创建资源没有可引用的返回属性，库属性只能来自数据源；把数据源返回属性套到创建资源或试图从创建资源输出库名都会失败，边界见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。
- **可选字段滥用**：`RefreshOptions`、拆分字段、编码、账号和密码只在任务要求或官方条件必填时写入，不要为了“更完整”而主动补齐可选默认值。
- **输入绑定串资源**：出现输入参数类报错时，先按上文“显式绑定优先于派生命名”核对逻辑 ID 与派生参数名是否符合调用方显式绑定，再逐个资源核对每个 `Ref` 实际绑定的属性：数据源的 `DrdsDatabaseName` 只绑库名输入，创建资源的 `DrdsInstanceId` 只绑实例 ID，`RefreshOptions` 只属于数据源；检查是否把另一资源的输入参数误绑到本资源，以及输出是否经 `Fn::GetAtt` 读取数据源返回属性，而不是回显输入参数。
- **多余参数元数据**：调用方未要求的参数字段不要添加——包括仅前端展示的 `Required`、`Description`，以及未逐项列举取值的参数级 `AllowedValues`。把资源 schema 枚举当作“指定的取值限制”镜像进参数，是此类违约的常见来源；即使写入的取值与官方定义一致，也改变了输入契约。交付前按上文“交付前逐参数自查”为每个参数键找到需求原文。
- **对象标识混用**：实例 ID、库名和底层 RDS 实例 ID 分别服务不同字段；填写前先确认对象类型，不靠参数名猜测。
- 本页只覆盖数据库对象的编排决策；实例、账号和底层存储的完整生命周期不在本页推断，相关前提以官方资源定义为准。
