# PolarDB-X 数据库拆分方式选型（水平 / 垂直）

本页面向已有 PolarDB-X 1.0（DRDS）实例、需要为新库决定拆分方式的用户，说明 `ALIYUN::DRDS::DrdsDB` 在水平拆分与垂直拆分下的判别条件、字段组合、数量上限与误配检查，依据 [`ALIYUN::DRDS::DrdsDB` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)；产品形态与数据库对象操作的前置判断见 [PolarDB-X 产品形态选择与数据库操作前置判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)；字段与返回边界见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)；创建与查询衔接见[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。

本页用于拆分方式未定、字段互斥或账号与数量约束检查；字段类型与列表结构见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)。

## 何时选哪种拆分

本页只处理已有实例上的数据库对象拆分。若需求仍是产品/实例形态选择或升级，先读[产品形态选择与数据库操作前置判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)。

`Type` 决定新库的拆分方式，官方允许值为 `HORIZONTAL` 与 `VERTICAL`。先定业务场景再填字段，两种场景的专属字段不要混用：

- **大表分库分表 → 水平拆分**：单表数据量或写入吞吐超出单库承载，需要把同一业务的数据横向切分到多个底层 RDS 实例，以扩展容量与吞吐。字段组合：`Type=HORIZONTAL` + `RdsInstance`（挂载的 RDS 实例 ID 列表，最多 5 个 RDS 实例）。`RdsInstance` 仅水平拆分使用；`InstDbName` 与 `AccountName` 是垂直拆分场景字段，此场景不填。
- **汇聚多个既有 RDS 库 → 垂直拆分**：多个既有 RDS 实例上已按业务拆好库（如用户库、订单库），希望汇聚为一个 PolarDB-X 逻辑库统一访问。字段组合：`Type=VERTICAL` + `InstDbName`（描述各 RDS 实例及其待拆库列表，最多 5 个 RDS 实例）+ `AccountName`（仅垂直拆分使用）。此场景改用 `InstDbName`，不要再填 `RdsInstance`。

两种场景都必须传入已存在的 `DrdsInstanceId`；底层存储类型（`DbInstType`）等通用边界见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)，建库时序标志 `DbInstanceIsCreating` 按底层 RDS 创建状态分场景取值见[建库时序标志取值](knowledge://clouds/aliyun/products/polardbx/database-creation-timing.md)。

## 垂直拆分的 InstDbName 结构与账号前提

`InstDbName` 为列表，每项对应一个 RDS 实例，项内两个子字段均必填（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583)）：

- `DbInstanceId`（String，必填）：需要垂直拆分的 RDS 实例 ID。
- `ShardDbName`（List，必填）：该实例中需要垂直拆分的数据库名列表，单实例最多 5 个库。

最短局部片段（占位符示意列表项结构，非完整模板）：

```json
"InstDbName": [
  {"DbInstanceId": "<RDS实例ID>", "ShardDbName": ["<待拆分库名>"]}
]
```

数量与账号约束：

- `InstDbName` 最多 5 项，即最多 5 个 RDS 实例；`RdsInstance` 同样最多 5 个实例。按资源 schema，这两个列表提供时长度为 1–5，不接受空列表。
- `AccountName` 须为对所有相关 RDS 实例上的相应数据库均具备访问权限的账号；授权在 RDS 侧预先完成，`ALIYUN::DRDS::DrdsDB` 不负责创建账号或授权；既有垂直拆分库迁入模板前的逐实例逐库权限与清单核对见[既有垂直拆分库迁入前核对](knowledge://clouds/aliyun/products/polardbx/vertical-db-migration-readiness.md)。`Password` 的安全传入方式见[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。

## 可检查的误配提示

设计或复核模板时逐项检查：

1. **垂直拆分误填 `RdsInstance`**：`Type=VERTICAL` 时出现 `RdsInstance` 即为误配；该字段仅水平拆分使用，垂直拆分改用 `InstDbName`。
2. **`InstDbName` 项内漏写必填子字段**：每项必须同时含 `DbInstanceId` 与 `ShardDbName`，只写其一不完整；把 `InstDbName` 写成实例 ID 字符串列表，同样不符合官方的列表项结构。列表整体经 Json 参数传入时，先按官方结构逐项自查，不要把列表当作不透明黑盒。
3. **超出数量上限**：`RdsInstance` 超过 5 个实例、`InstDbName` 超过 5 项、或某项 `ShardDbName` 超过 5 个库，均超出官方上限。
4. **账号权限前提未满足**：垂直拆分未提供 `AccountName`，或该账号对部分相关 RDS 数据库无访问权限，建库前提不成立；先在 RDS 侧核对授权，再提交模板。
5. **水平拆分带入垂直专用字段**：`Type=HORIZONTAL` 时不填 `InstDbName` 与 `AccountName`。
6. **未显式声明 `Type` 就套用字段组合**：`Type` 在资源 schema 中标为可选，官方摘要未给出省略时的默认拆分方式。既然两种场景的专属字段互斥，设计时应显式写出 `Type`，再让 `RdsInstance` 或 `InstDbName`＋`AccountName` 与该取值一致；不要依赖未确认的默认值来推断字段是否生效，默认行为需查官方资源定义或目标环境 `GetResourceType`。
7. **把产品形态词当拆分取值**：`HORIZONTAL` 与 `VERTICAL` 是数据库对象拆分方式；透明分布式等产品形态词不是 `Type` 的取值，分界见[产品形态选择与数据库操作前置判断](knowledge://clouds/aliyun/products/polardbx/product-form-decisions.md)。

## 与已建库变更的关系

本页字段组合只服务新库创建。已建库后想改拆分方式或增减挂载实例时，官方属性表 `Type`、`RdsInstance`、`InstDbName` 的允许更新均为“否”，不能靠改这些属性原地生效；判定与替代路径见[PolarDB-X DrdsDB 数据库配置变更可行性与提交前排查](knowledge://clouds/aliyun/products/polardbx/database-update-decisions.md)。

## 与只读查询的关系

- 拆分方式是新库的设计输入；了解已有库的实际拆分情况，用 `DATASOURCE::DRDS::DrdsDB` 按库名查询。按官方释义，数据库拆分模式对应返回属性 `StorageType`，`SplitMode` 的释义是数据库类型，不要按字段名把 `SplitMode` 当拆分方式；官方摘录未给出这两个返回属性的取值集合，`Type` 的 `HORIZONTAL`/`VERTICAL` 不是返回取值白名单。清单见[能力与 Schema 边界](knowledge://clouds/aliyun/products/polardbx/capabilities.md)，迁移前按官方释义记录基线见[迁移前只读基线核对](knowledge://clouds/aliyun/products/polardbx/migration-baseline-semantics.md)。
- 数据源不改变也不校验拆分设计；两类资源的用途区分与复用决策见[产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。
