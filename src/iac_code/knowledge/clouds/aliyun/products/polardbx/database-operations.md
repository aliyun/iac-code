# PolarDB-X 数据库创建与查询操作决策

本页回答何时复用既有 PolarDB-X 1.0（DRDS）数据库、何时同栈创建，以及创建与查询如何衔接。字段能力、枚举与 Schema 边界见 [PolarDB-X 数据库能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)；官方资源文档：[`ALIYUN::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)、[`DATASOURCE::DRDS::DrdsDB`](https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb)。

## 何时采用

- **复用已有数据库**：数据库已由其他栈或控制台管理，本栈只需要读取属性时，只声明 `DATASOURCE::DRDS::DrdsDB` 并传入已知 `DrdsDatabaseName`。不要为了查询而重复创建数据库，也不要为无关的创建资源添加依赖。
- **同栈创建数据库**：数据库生命周期由本栈管理时，声明 `ALIYUN::DRDS::DrdsDB`，并由调用方提供已存在的 `DrdsInstanceId` 和确定的库名。
- **创建后查询**：本栈创建数据库且需要输出或复用其属性时，同时使用两个资源：先创建，再按同一库名查询。查询输出应来自数据源的已核实返回属性。
- **只创建不查询**：任务不需要数据库属性时，不要默认追加数据源资源；查询能力只在任务要求或后续资源确需属性时引入。
- **复用底层实例或存储**：已有实例、账号、RDS/PolarDB 存储直接复用其 ID；需要同栈创建时，先选用对应前置资源并建立依赖，再创建数据库。`ALIYUN::DRDS::DrdsDB` 本身不承担这些对象的创建。

## 依赖什么

- 创建侧需要可用且已存在的实例 ID：`DrdsInstanceId` 指向 DRDS / PolarDB-X 1.0 实例；实例不存在或 ID 错误时，数据库资源无法补救。
- 查询侧需要已存在且库名已知的数据库：`DrdsDatabaseName` 是数据库名。同栈场景应与创建侧 `DbName` 引用同一参数或同一可核实来源，避免两处手写后漂移。
- 同栈创建后查询时，必须让查询资源等待创建完成，例如显式 `DependsOn` 或等效引用依赖；只把库名写成相同并不能保证执行顺序。
- 涉及拆分、底层存储或账号时，还要满足对应实例、数据库和账号权限前提。这些前提由调用方或既有资源满足，数据库资源不会自动创建或授权。
- `Password` 等敏感值应经启用 `NoEcho` 的模板参数传入，不在模板、输出或文档中硬编码明文；这是模板安全实践，不是官方资源字段的额外校验规则。

## 查询输出与刷新

- 数据库属性只从 `DATASOURCE::DRDS::DrdsDB` 获取；可用输出清单与创建资源的返回值边界见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。
- 输出属性的类型与完整语义以官方文档为准；需要类型转换、数值运算或业务判断时，不要根据属性名推断。
- `RefreshOptions` 只在任务明确要求刷新控制时写入；任务指定取值时按指定值写入并保持引用关系不变。允许值与未确认语义见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。

## 容易踩什么坑

- **查询早于创建**：同栈场景缺少依赖时，查询可能在数据库尚未可用时执行。排错时先确认创建资源成功，再确认依赖关系和两侧库名一致。
- **从错误资源取属性**：把数据源返回属性套到创建资源，或试图从创建资源输出库名，都会引用未核实属性。
- **可选字段滥用**：`RefreshOptions`、拆分字段、编码、账号和密码只在任务要求或官方条件必填时写入，不要为了“更完整”而主动补齐可选默认值。
- **对象标识混用**：实例 ID、库名和底层 RDS 实例 ID 分别服务不同字段；填写前先确认对象类型，不靠参数名猜测。
- 本页只覆盖数据库对象的编排决策；实例、账号和底层存储的完整生命周期不在本页推断，相关前提以官方资源定义为准。
