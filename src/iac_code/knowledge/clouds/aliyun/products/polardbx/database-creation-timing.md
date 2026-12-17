# PolarDB-X 建库时序标志取值：底层 RDS 创建中与已就绪

本页面向已确定在既有 PolarDB-X 1.0（DRDS）实例上用 `ALIYUN::DRDS::DrdsDB` 建库、需要给 `DbInstanceIsCreating` 定值的用户：按建库所涉底层 RDS 的实际创建状态分场景取 `true`/`false`，并明确该标志建库后不可经栈更新改值。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。判定依据 [`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) 属性表；字段类型、枚举与参数绑定规则见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。

## 何时采用

- 底层 RDS 由本栈同栈新建并在其创建过程中挂载建库，或复用已就绪 RDS，需要决定 `DbInstanceIsCreating` 传什么。
- 复核模板时怀疑“已就绪也置 `true`”“创建中省略或置 `false`”“建库后再改标志”等误判。
- 不适用：只读查询既有库用 `DATASOURCE::DRDS::DrdsDB`、实例级账号用 `ALIYUN::DRDS::Account`，两者都没有该属性；产品/实例形态选择与升级见[产品形态分层判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)。

## 官方判定

- **语义与取值**：`DbInstanceIsCreating` 为 Boolean，取值 `true`、`false`，官方释义是“建库所涉及的 RDS 是否正在创建中”。它描述建库时底层 RDS 的实际状态，不是 DRDS 实例状态、数据库自身状态，也不是“是否由本栈管理”的形式开关或升级/迁移开关。
- **可选但不可更新**：属性表“必须”为否、“允许更新”为否。schema 可选只说明字段可以不写，不说明本场景可以省略，更不说明建库后能改。
- **默认值未给出**：官方摘录未给该属性默认值，不按“可选即有默认”推断省略后的行为；按场景显式写值，默认行为需查官方资源定义或目标环境 `GetResourceType`。
- **不创建存储**：`ALIYUN::DRDS::DrdsDB` 只在已有实例上建库，底层 RDS 由对应存储资源或既有实例提供；该标志不替代存储存在性判断，也不是创建、等待或重试开关。

## 分场景取值

| 建库场景 | 建库发起时底层 RDS 状态 | `DbInstanceIsCreating` |
| --- | --- | --- |
| 同栈新建底层 RDS，并在其创建过程中挂载建库 | 仍在创建中 | `true` |
| 复用已就绪 RDS：栈外既有实例，或本栈已创建完成的实例 | 已就绪、不在创建中 | `false` |
| 底层 RDS 状态未核实 | 未知 | 先核实状态再定值，不猜默认、不用标志兜底 |

- **看状态而非归属**：同栈创建但已就绪的 RDS 取 `false`；栈外正在创建中的 RDS 取 `true`。判断依据是建库发起时 RDS 是否仍在创建，不是它由谁创建。
- **创建中不要省略**：同栈新建且建库时仍在创建中，应显式传入 `true`；省略会落入未核实的默认行为。
- **已就绪不要置 `true`**：复用已就绪 RDS 时不存在“正在创建中”，不要因为“新建数据库”就置 `true`。
- **多实例状态不一致**：该属性是资源级单一 Boolean，不是逐实例列表，一次建库只有一个取值；`RdsInstance`、`InstDbName` 最多 5 个实例，部分创建中、部分已就绪时如何取值官方摘录未说明，先核实实际状态，必要时查官方定义或目标环境，不在本地推断混合场景规则。
- **取值判定与取值来源分开**：上表判定该属性应生效的取值，取值从哪来仍按调用方的绑定要求。调用方把该属性点名为外部输入而未给固定值时，建立一一对应的 Boolean 参数、属性 `Ref` 该参数，由调用方按场景传入 `true`/`false`；不因场景已可判定就在属性处写死字面量，也不借用另一资源或业务开关的输入。只有调用方给出固定取值时才写字面量；官方未给默认值，不自行补 `Default`。未点名且当前场景不要求时不补齐。绑定、命名与参数键规则见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。

## 与拆分场景的交叉前提

- **垂直拆分以既有库为前提**：`Type=VERTICAL` 经 `InstDbName` 挂载底层 RDS，按[官方属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)释义，子字段 `ShardDbName` 是“RDS 实例中需要垂直拆分的数据库列表”，`AccountName` 须是已对这些库具备访问权限的账号。被挂载的 RDS 实例及其库须已存在，该场景底层 RDS 已就绪，`DbInstanceIsCreating` 按已就绪取 `false`；不要因为“新建 PolarDB-X 逻辑库”而置 `true`。官方摘录未给出“垂直拆分＋底层 RDS 仍在创建中”的组合规则，遇到该组合先核实实际状态再定值。字段组合与账号前提见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)。
- **水平拆分才常见创建中场景**：`Type=HORIZONTAL` 经 `RdsInstance` 挂载 RDS 实例 ID，既可能复用已就绪实例（`false`），也可能挂载同栈新建、建库发起时仍在创建中的实例（`true`）；仍按建库发起时的实际状态定值，不按“水平拆分”一律置 `true`。
- **不放宽挂载字段约束**：取 `true` 或 `false` 都不免除按拆分场景传入 `RdsInstance` 或 `InstDbName`，也不改变官方数量上限；时序标志与挂载字段是各自独立的输入，不能互相替代。

## 依赖与生效条件

- **实例先存在**：仍须传入已存在的 `DrdsInstanceId`；该标志不创建实例，也不改变这一前提。
- **存储先存在或同栈创建**：水平拆分把 RDS 实例 ID 放入 `RdsInstance`（1–5 个），垂直拆分放入 `InstDbName`（每项含 `DbInstanceId` 与 `ShardDbName`）；字段组合与互斥见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)。
- **标志不是依赖表达**：官方摘录未说明该标志是否影响 ROS 的等待或校验行为，不要据此认为置 `true` 就会等待存储就绪；同栈创建仍需引用存储资源或显式依赖，依赖表达见[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。
- **与存储类型是两个输入**：`DbInstType`（`RDS`、`POLARDB`）说明挂载的存储类型，`DbInstanceIsCreating` 说明创建时序，二者不能互相替代。官方释义只提到 RDS，`POLARDB` 存储类型下该标志是否适用、语义是否相同，摘录未说明，需查官方定义或目标环境。
- **类型按官方 Boolean**：参数化时对应 Boolean 参数，取值按底层 RDS 实际创建状态判定，不由业务/生命周期开关参数替代，也不借用另一资源的输入；摘录未说明字符串写法是否被接受，不据此推断。绑定与参数键规则见能力页。
- **建库结果不靠标志回读**：建库资源没有 `Fn::GetAtt` 返回属性；要确认库已建成或读取库属性，按同一库名用 `DATASOURCE::DRDS::DrdsDB` 查询并建立依赖，见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。

## 建库后能否改标志

- 不能。官方属性表 `DbInstanceIsCreating` 允许更新为“否”：建库完成后把 `true` 改成 `false`（或反向）再提交栈更新，不是本资源的原地更新路径。它是建库时的设计输入，不是重新挂载存储或重放建库的操作开关。
- **换表达不改判定**：把取值改成参数默认值、字面量或另一个参数，改的仍是同一个属性，不因表达方式不同而获得原地更新能力。
- 该资源全部 10 个属性的允许更新均为“否”，逐项判定、替代路径与提交前排查见[变更可行性排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)。
- 数据源 `RefreshOptions=Always` 只影响只读查询刷新，不改标志、不改库配置，见[刷新策略与输出复核](knowledge://clouds/aliyun/products/polardbx/datasource-refresh-decisions.md)。
- 官方摘录未给出提交后的具体报错、替换或重建行为；排查先看栈事件与资源状态，不预写未核实行为。需要不同状态组合时在建库前定值。

## 容易踩什么坑

1. **已就绪也置 `true`**：把“新建数据库”误当“底层 RDS 正在创建”；应按 RDS 实际状态取 `false`。
2. **创建中省略或置 `false`**：schema 可选与未给默认值都不支持“省略后按默认生效”的假设，应显式 `true`。
3. **建库后改标志**：允许更新为“否”，改模板不等于生效，也不能借数据源刷新绕过。
4. **对象混淆**：把标志理解为 DRDS 实例或数据库自身的创建状态，或当产品升级/库迁移开关；它只指向建库所涉底层 RDS。

## 未决边界与查询入口

默认值与省略行为、标志与实际状态不一致时的校验或报错、`POLARDB` 场景适用性、多实例状态不一致时的取值、垂直拆分与创建中 RDS 的组合规则、字符串写法是否被接受：官方摘录未给出，查 [`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583) 或目标环境 `GetResourceType`。隔离环境联网可能失败；按[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)的核对顺序处理并记录未核实点，不改写已核实结论。

返回 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。
